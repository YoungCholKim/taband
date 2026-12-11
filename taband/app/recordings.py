"""Takes recorded in the browser while playing along.

Each take lives in ``jobs/<job>/recordings/<take>/`` with ``meta.json`` and up to
two audio files: ``mix`` (your playing + the band, as heard) and ``mic`` (your
playing only). Browser uploads (WebM/Opus or MP4/AAC) are converted to MP3 with
ffmpeg when it is installed, so they play and share everywhere.
"""

import json
import os
import shutil
import subprocess
import time
import uuid

from .jobs import job_dir

KINDS = ("mix", "mic")
UPLOAD_EXT = {".webm", ".ogg", ".m4a", ".mp4", ".wav", ".mp3"}
MAX_TAKE_MB = int(os.environ.get("TABAND_MAX_TAKE_MB", "200"))


def _root(job_id):
    return os.path.join(job_dir(job_id), "recordings")


def _take_dir(job_id, take_id):
    if not take_id.isalnum():
        raise KeyError(take_id)
    return os.path.join(_root(job_id), take_id)


def _read(job_id, take_id):
    try:
        with open(os.path.join(_take_dir(job_id, take_id), "meta.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        raise KeyError(take_id)


def _write(job_id, meta):
    path = os.path.join(_take_dir(job_id, meta["id"]), "meta.json")
    with open(path + ".tmp", "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    os.replace(path + ".tmp", path)


def list_takes(job_id):
    root = _root(job_id)
    if not os.path.isdir(root):
        return []
    takes = []
    for take_id in os.listdir(root):
        try:
            takes.append(_read(job_id, take_id))
        except KeyError:
            continue
    takes.sort(key=lambda m: m.get("created", ""), reverse=True)
    return takes


def _to_mp3(src):
    """Convert to MP3 next to ``src``; return the new path, or ``src`` if not possible."""
    if not shutil.which("ffmpeg"):
        return src
    dst = os.path.splitext(src)[0] + ".mp3"
    if dst == src:
        return src
    try:
        subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", src, "-vn",
                       "-c:a", "libmp3lame", "-q:a", "2", dst], check=True, timeout=600)
    except (subprocess.SubprocessError, OSError):
        if os.path.exists(dst):
            os.remove(dst)
        return src
    os.remove(src)
    return dst


def add_take(job_id, files, instrument="", start=0.0, duration=0.0):
    """``files`` maps kind -> (filename, readable file object)."""
    take_id = uuid.uuid4().hex[:12]
    folder = _take_dir(job_id, take_id)
    os.makedirs(folder)
    number = 1 + max((t.get("number", 0) for t in list_takes(job_id)), default=0)
    stored = {}
    try:
        for kind, (filename, fobj) in files.items():
            if kind not in KINDS:
                continue
            ext = os.path.splitext(filename or "")[1].lower()
            if ext not in UPLOAD_EXT:
                ext = ".webm"
            path = os.path.join(folder, kind + ext)
            size = 0
            with open(path, "wb") as out:
                while chunk := fobj.read(1 << 20):
                    size += len(chunk)
                    if size > MAX_TAKE_MB << 20:
                        raise ValueError(f"Recording larger than {MAX_TAKE_MB} MB")
                    out.write(chunk)
            if size == 0:
                os.remove(path)
                continue
            stored[kind] = os.path.basename(_to_mp3(path))
        if not stored:
            raise ValueError("empty recording")
    except Exception:
        shutil.rmtree(folder, ignore_errors=True)
        raise
    meta = {
        "id": take_id,
        "number": number,
        "name": "",
        "created": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "instrument": instrument,
        "start": round(float(start), 3),
        "duration": round(float(duration), 2),
        "files": stored,
    }
    _write(job_id, meta)
    return meta


def rename_take(job_id, take_id, name):
    meta = _read(job_id, take_id)
    meta["name"] = name.strip()[:80]
    _write(job_id, meta)
    return meta


def take_file(job_id, take_id, kind):
    meta = _read(job_id, take_id)
    name = meta["files"].get(kind)
    if not name:
        raise KeyError(kind)
    return os.path.join(_take_dir(job_id, take_id), name), meta


def delete_take(job_id, take_id):
    _read(job_id, take_id)
    shutil.rmtree(_take_dir(job_id, take_id))
