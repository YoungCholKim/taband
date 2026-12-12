"""Song processing jobs stored on disk under ``data/jobs/<id>/``.

Layout of a job folder::

    meta.json              status, stems, beat grid
    input.<ext>            the uploaded song
    stems/<name>.wav       separated stems (analysis copies)
    audio/backing_<name>.mp3   everything except <name>  (what you play along to)
    audio/stem_<name>.mp3      <name> alone              (optional guide track)
    audio/original.mp3
    tabs/<instrument>.json     transcribed or user-supplied tab
    chords.json            chord symbols per beat (shared by every instrument)
    lyrics.auto.json       words recognised in the vocal stem (with times)
    lyrics.custom.json     lyrics typed by the user
"""

import json
import os
import queue
import shutil
import threading
import time
import traceback
import uuid

import numpy as np

from . import lyrics as lyrics_mod
from . import separation, transcribe
from .tabformat import parse_tab, to_text

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.environ.get("TABAND_DATA", os.path.join(BASE_DIR, "data"))
JOBS_DIR = os.path.join(DATA_DIR, "jobs")

# instrument the user plays -> (preferred stem, fallback stem, tab kind)
INSTRUMENTS = {
    "bass": ("bass", None, "bass"),
    "guitar": ("guitar", "other", "guitar"),
    "drums": ("drums", None, "drums"),
    "piano": ("piano", "other", "guitar"),
    "vocals": ("vocals", None, "vocals"),
    "other": ("other", None, "guitar"),
}

AUDIO_EXT = "mp3"


def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def job_dir(job_id):
    if not job_id or any(c not in "0123456789abcdef" for c in job_id):
        raise KeyError(job_id)
    return os.path.join(JOBS_DIR, job_id)


def read_meta(job_id):
    path = os.path.join(job_dir(job_id), "meta.json")
    if not os.path.exists(path):
        raise KeyError(job_id)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def write_meta(job_id, meta):
    path = os.path.join(job_dir(job_id), "meta.json")
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False)
    os.replace(tmp, path)


def list_jobs():
    if not os.path.isdir(JOBS_DIR):
        return []
    out = []
    for jid in os.listdir(JOBS_DIR):
        try:
            m = read_meta(jid)
        except (KeyError, ValueError, OSError):
            continue
        out.append({k: m.get(k) for k in ("id", "title", "status", "created", "instrument", "progress", "memo")})
    return sorted(out, key=lambda m: m["created"] or "", reverse=True)


def delete_job(job_id):
    shutil.rmtree(job_dir(job_id), ignore_errors=True)


def stem_for(meta, instrument):
    if instrument not in INSTRUMENTS:
        raise ValueError(f"unknown instrument {instrument}")
    pref, fallback, kind = INSTRUMENTS[instrument]
    stems = meta.get("stems", [])
    if pref in stems:
        return pref, kind
    if fallback and fallback in stems:
        return fallback, kind
    raise ValueError(f"'{instrument}' is not available with separator {meta.get('method')}")


def stem_levels(job_id):
    """Loudness (dBFS, RMS) of each separated stem, cached in meta. Lets the player say when the
    part you picked came out (nearly) empty, e.g. guitar that the separator put in "other"."""
    meta = read_meta(job_id)
    if meta.get("stem_levels"):
        return meta["stem_levels"]
    import soundfile as sf

    levels = {}
    for name in meta.get("stems", []):
        try:
            data, _ = sf.read(os.path.join(job_dir(job_id), "stems", name + ".wav"), dtype="float32", always_2d=True)
        except (OSError, RuntimeError):
            continue
        rms = float(np.sqrt(np.mean(np.square(data, dtype=np.float64)))) if data.size else 0.0
        levels[name] = round(20 * np.log10(max(rms, 1e-9)), 1)
    if levels:
        _update(job_id, stem_levels=levels)
    return levels


def available_instruments(meta):
    levels = {}
    if meta.get("status") == "done":
        try:
            levels = stem_levels(meta["id"])
        except (KeyError, OSError):
            pass
    out = []
    for name in INSTRUMENTS:
        try:
            stem, kind = stem_for(meta, name)
            out.append({"name": name, "stem": stem, "tab_kind": kind, "level_db": levels.get(stem)})
        except ValueError:
            pass
    return out


# ------------------------------------------------------------------- processing
class Worker:
    def __init__(self):
        self.q = queue.Queue()
        self.locks = {}
        self.locks_guard = threading.Lock()
        threading.Thread(target=self._run, daemon=True).start()

    def lock(self, key):
        with self.locks_guard:
            return self.locks.setdefault(key, threading.Lock())

    def submit(self, src_path, filename, instrument, method="auto"):
        job_id = uuid.uuid4().hex[:16]
        d = job_dir(job_id)
        os.makedirs(d)
        ext = os.path.splitext(filename)[1].lower() or ".mp3"
        dst = os.path.join(d, "input" + ext)
        shutil.move(src_path, dst)
        meta = {
            "id": job_id,
            "title": os.path.splitext(os.path.basename(filename))[0],
            "created": _now(),
            "instrument": instrument,
            "status": "queued",
            "progress": 0.0,
            "message": "Waiting in queue",
            "input": os.path.basename(dst),
            "method_requested": method,
        }
        write_meta(job_id, meta)
        self.q.put(job_id)
        return job_id

    def resume_pending(self):
        for j in list_jobs():
            if j["status"] in ("queued", "processing"):
                self.q.put(j["id"])

    def _run(self):
        while True:
            job_id = self.q.get()
            try:
                process_job(job_id)
            except Exception:  # recorded in meta by process_job
                traceback.print_exc()


# The worker (progress updates) and the API (title / memo edits) both rewrite
# meta.json; one lock keeps either from losing the other's change.
_META_LOCK = threading.Lock()

TITLE_MAX = 120
MEMO_MAX = 5000


def _update(job_id, **kw):
    with _META_LOCK:
        meta = read_meta(job_id)
        meta.update(kw)
        write_meta(job_id, meta)
        return meta


def update_info(job_id, title=None, memo=None):
    """Rename a song and/or change its memo."""
    kw = {}
    if title is not None:
        title = " ".join(title.split())[:TITLE_MAX]
        if not title:
            raise ValueError("Title can't be empty.")
        kw["title"] = title
    if memo is not None:
        kw["memo"] = memo.replace("\r\n", "\n").strip()[:MEMO_MAX]
    return _update(job_id, **kw)


def _write_audio(path, data, sr):
    import soundfile as sf

    if AUDIO_EXT == "mp3":
        sf.write(path, data.T, sr, format="MP3")
    else:
        sf.write(path, data.T, sr, subtype="PCM_16")


def process_job(job_id):
    import soundfile as sf

    d = job_dir(job_id)
    meta = _update(job_id, status="processing", progress=0.01, message="Starting")

    def progress(p, msg):
        kw = {"message": msg}
        if p is not None:
            kw["progress"] = round(p, 3)
        _update(job_id, **kw)

    try:
        src = os.path.join(d, meta["input"])
        stems, sr, method = separation.separate(src, d, progress, meta.get("method_requested", "auto"))
        progress(0.7, "Saving stems")
        os.makedirs(os.path.join(d, "stems"), exist_ok=True)
        os.makedirs(os.path.join(d, "audio"), exist_ok=True)
        length = min(s.shape[1] for s in stems.values())
        stems = {k: v[:, :length] for k, v in stems.items()}
        mix = sum(stems.values())

        # One shared gain keeps backing and guide tracks at matching levels. Backing
        # tracks are built one at a time so long songs don't need every mix in memory.
        peak = float(np.max(np.abs(mix)))
        for s in stems.values():
            peak = max(peak, float(np.max(np.abs(mix - s))))
        gain = 0.98 / peak if peak > 0.98 else 1.0

        for name, s in stems.items():
            sf.write(os.path.join(d, "stems", name + ".wav"), s.T, sr, subtype="PCM_16")
            _write_audio(os.path.join(d, "audio", f"stem_{name}.{AUDIO_EXT}"), s * gain, sr)
            _write_audio(os.path.join(d, "audio", f"backing_{name}.{AUDIO_EXT}"), (mix - s) * gain, sr)
        _write_audio(os.path.join(d, "audio", f"original.{AUDIO_EXT}"), mix * gain, sr)

        progress(0.8, "Detecting beats")
        low = [(stems[n], sr) for n in ("drums", "bass") if n in stems]
        grid = transcribe.beat_grid(mix, sr, low_stems=low)
        meta = _update(job_id, stems=sorted(stems), sr=sr, method=method, grid=grid,
                       audio_ext=AUDIO_EXT)

        progress(0.85, "Transcribing tab")
        try:
            get_tab(job_id, meta["instrument"])
        except ValueError as exc:  # instrument not separable with this method
            progress(None, str(exc))
        if meta["instrument"] == "vocals" and lyrics_mod.available():
            progress(0.88, "Writing down lyrics")
            try:
                get_lyrics(job_id)
            except Exception:
                traceback.print_exc()
        progress(0.93, "Finding chords")
        try:
            get_chords(job_id)
        except Exception:  # chords are a bonus; never fail the song over them
            traceback.print_exc()
        _update(job_id, status="done", progress=1.0, message="Ready")
    except Exception as exc:
        traceback.print_exc()
        _update(job_id, status="error", message=f"{type(exc).__name__}: {exc}")
        raise


# ------------------------------------------------------------------------- tabs
def _tab_path(job_id, instrument, custom=False):
    return os.path.join(job_dir(job_id), "tabs", instrument + (".custom" if custom else "") + ".json")


def _load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def get_tab(job_id, instrument):
    """The user's tab if they supplied one, otherwise the (cached) auto transcription."""
    meta = read_meta(job_id)
    stem, kind = stem_for(meta, instrument)
    custom = _tab_path(job_id, instrument, custom=True)
    if os.path.exists(custom):
        return _load_json(custom)
    path = _tab_path(job_id, instrument)

    def cached():
        if not os.path.exists(path):
            return None
        doc = _load_json(path)
        # songs made before vocals had their own (melody) format are redone once
        if kind == "vocals" and doc["tab"].get("kind") != "vocals":
            return None
        return doc

    doc = cached()
    if doc:
        return doc

    import soundfile as sf

    with WORKER.lock(f"{job_id}:{instrument}"):
        doc = cached()
        if doc:
            return doc
        wav = os.path.join(job_dir(job_id), "stems", stem + ".wav")
        data, sr = sf.read(wav, dtype="float32", always_2d=True)
        data = data.T
        steps = meta["grid"]["step_times"]
        bars = meta["grid"].get("measure_starts")
        if kind == "drums":
            tab, engine = transcribe.transcribe_drums(data, sr, steps, measure_starts=bars)
        elif kind == "vocals":
            tab, engine = transcribe.transcribe_vocals(data, sr, steps, measure_starts=bars)
        else:
            tab, engine = transcribe.transcribe_pitched(kind, data, sr, steps, wav_path=wav,
                                                         instrument=instrument, measure_starts=bars)
        doc = {
            "instrument": instrument,
            "stem": stem,
            "source": "auto",
            "engine": engine,
            "offset_steps": 0,
            "tab": tab,
            "text": to_text(tab),
        }
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(doc, f)
        return doc


def set_custom_tab(job_id, instrument, text, offset_steps=0):
    meta = read_meta(job_id)
    stem, kind = stem_for(meta, instrument)
    if kind == "vocals":
        raise ValueError("Vocals use lyrics, not tab.")
    tab = parse_tab(text)
    if not tab["tracks"] or tab["total_steps"] == 0:
        raise ValueError("No tab lines found. Lines look like: G|--3--5--|")
    doc = {
        "instrument": instrument,
        "stem": stem,
        "source": "custom",
        "engine": "user",
        "offset_steps": int(offset_steps),
        "tab": tab,
        "text": text,
    }
    path = _tab_path(job_id, instrument, custom=True)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(doc, f)
    return doc


def reset_tab(job_id, instrument):
    stem_for(read_meta(job_id), instrument)  # validates the instrument
    try:
        os.remove(_tab_path(job_id, instrument, custom=True))
    except FileNotFoundError:
        pass
    return get_tab(job_id, instrument)


# ----------------------------------------------------------------------- chords
def get_chords(job_id):
    """Chord symbols for the song (cached). Steps are song-grid steps."""
    path = os.path.join(job_dir(job_id), "chords.json")
    if os.path.exists(path):
        return _load_json(path)
    import soundfile as sf

    from . import chords

    with WORKER.lock(f"{job_id}:chords"):
        if os.path.exists(path):
            return _load_json(path)
        meta = read_meta(job_id)
        stems_dir = os.path.join(job_dir(job_id), "stems")
        loaded, sr = {}, None
        for name in meta.get("stems", []):
            data, sr = sf.read(os.path.join(stems_dir, name + ".wav"), dtype="float32", always_2d=True)
            loaded[name] = data.mean(axis=1)
        harmonic_names = [n for n in loaded if n not in ("drums", "vocals", "bass")] or [n for n in loaded if n != "drums"]
        if not harmonic_names:
            raise ValueError("No harmonic parts to read chords from.")
        harmonic = sum(loaded[n] for n in harmonic_names)
        doc = {
            "engine": "chroma-hmm",
            "chords": chords.detect(harmonic, sr, meta["grid"]["step_times"], bass=loaded.get("bass")),
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(doc, f)
        return doc


# ----------------------------------------------------------------------- lyrics
def _lyrics_path(job_id, which):
    return os.path.join(job_dir(job_id), f"lyrics.{which}.json")


def _auto_lyrics(job_id, compute=True, language=None, force=False):
    path = _lyrics_path(job_id, "auto")
    if os.path.exists(path) and not force:
        return _load_json(path)
    if not compute or not lyrics_mod.available():
        return None
    import soundfile as sf

    with WORKER.lock(f"{job_id}:lyrics"):
        if os.path.exists(path) and not force:
            return _load_json(path)
        meta = read_meta(job_id)
        stem, _ = stem_for(meta, "vocals")
        data, sr = sf.read(os.path.join(job_dir(job_id), "stems", stem + ".wav"), dtype="float32", always_2d=True)
        doc = lyrics_mod.recognise(data.T, sr, language=language)
        doc["engine"] = lyrics_mod.engine_name()
        with open(path, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False)
        return doc


def get_lyrics(job_id, compute=True):
    """Lyrics laid under the vocal melody: {source, text, items: [{step, text}], ...}."""
    meta = read_meta(job_id)
    steps = meta["grid"]["step_times"]
    vocal = get_tab(job_id, "vocals")["tab"]
    onsets = [i for i, c in enumerate(vocal["tracks"][0]["cells"]) if c]
    auto = _auto_lyrics(job_id, compute)
    custom_path = _lyrics_path(job_id, "custom")
    out = {"has_auto": bool(auto and auto.get("words")), "can_auto": lyrics_mod.available(),
           "language": (auto or {}).get("language")}
    if os.path.exists(custom_path):
        text = _load_json(custom_path)["text"]
        if out["has_auto"]:
            items = lyrics_mod.place_timed(lyrics_mod.retime(text, auto["words"]), onsets, steps)
        else:
            items = lyrics_mod.place_in_order(text, onsets)
        out.update(source="custom", engine="user", text=text, items=items)
    elif auto:
        out.update(source="auto", engine=auto.get("engine"), text=auto.get("text", ""),
                   items=lyrics_mod.place_timed(auto.get("words", []), onsets, steps))
    else:
        out.update(source="none", engine=None, text="", items=[])
    return out


def set_lyrics(job_id, text):
    text = (text or "").replace("\r\n", "\n").strip()[:20000]
    path = _lyrics_path(job_id, "custom")
    if not text:
        raise ValueError("Lyrics are empty.")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"text": text}, f, ensure_ascii=False)
    return get_lyrics(job_id, compute=False)


def recognise_lyrics(job_id, language=None):
    """Run speech recognition again (e.g. with the language set by the user)."""
    if not lyrics_mod.available():
        raise ValueError("Automatic lyrics need Whisper: python install_engines.py")
    _auto_lyrics(job_id, language=language or None, force=True)
    return get_lyrics(job_id)


def reset_lyrics(job_id):
    try:
        os.remove(_lyrics_path(job_id, "custom"))
    except FileNotFoundError:
        pass
    return get_lyrics(job_id)


WORKER = Worker()
