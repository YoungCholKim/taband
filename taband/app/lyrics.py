"""Lyrics for the vocal part: speech recognition on the vocal stem, laid under the sung notes.

Automatic lyrics use OpenAI Whisper (MIT) when installed (``python install_engines.py``).
Words come back with timestamps; each word is spread over the melody notes sung
in its time span (one syllable per note for Korean/CJK, the whole word on its
first note otherwise).

Lyrics the user types are placed the same way:
* if automatic lyrics exist, the typed words are matched against them so
  corrected words keep the recognised timing and new words are spread between;
* otherwise syllables go onto the notes in order ("_" skips a note).
"""

import difflib
import logging
import os
import re
import threading

import numpy as np

log = logging.getLogger("taband")

WHISPER_MODEL = os.environ.get("TABAND_WHISPER_MODEL", "small")
WHISPER_LANG = os.environ.get("TABAND_WHISPER_LANG") or None  # e.g. "ko"; None = auto-detect
_MODEL = None
_LOCK = threading.Lock()


def available():
    import importlib.util

    try:
        return importlib.util.find_spec("whisper") is not None and importlib.util.find_spec("torch") is not None
    except (ImportError, ValueError):
        return False


def engine_name():
    return f"whisper-{WHISPER_MODEL}"


def _model():
    global _MODEL
    if _MODEL is None:
        import whisper

        device = os.environ.get("TABAND_DEVICE") or None
        _MODEL = whisper.load_model(WHISPER_MODEL, device=device,
                                    download_root=os.environ.get("TABAND_WHISPER_DIR") or None)
        _guard_triton()
    return _MODEL


def _guard_triton():
    """On NVIDIA GPUs Whisper times words with Triton kernels, which compile C code and
    need the Python headers (python3-dev). When that fails Whisper warns and falls back
    to the CPU - and tries (and prints a compiler error) again for every phrase. Try at
    most once; after a failure, or with no headers at all, go straight to the CPU path."""
    import sysconfig
    import warnings

    import whisper.timing as wt

    orig_median, orig_dtw = wt.median_filter, wt.dtw
    headers = os.path.exists(os.path.join(sysconfig.get_paths().get("include", ""), "Python.h"))
    state = {"ok": headers}
    if not headers:
        log.info("Python headers not found (install python3-dev for faster lyric timing on GPU); "
                 "using the CPU path for word timing")

    def guarded(fn, cpu_fn):
        def call(x, *args):
            if not state["ok"] or not getattr(x, "is_cuda", False):
                return cpu_fn(x, *args)
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                out = fn(x, *args)
            if any("Triton" in str(w.message) for w in caught):
                state["ok"] = False
                log.warning("Whisper's GPU timing kernels are unavailable (install python3-dev and "
                            "the CUDA toolkit to enable them); using the CPU path from now on")
            return out
        return call

    def median_cpu(x, width):
        return orig_median(x.cpu(), width).to(x.device)

    def dtw_cpu(x):
        return wt.dtw_cpu(x.double().cpu().numpy())

    wt.median_filter = guarded(orig_median, median_cpu)
    wt.dtw = guarded(orig_dtw, dtw_cpu)


_WORDY = re.compile(r"[^\W\d_]", re.UNICODE)  # has at least one letter (drops "30", emoji, "...")


def _phrases(y, sr=16000, max_len=28.0, gap=1.2):
    """Sung stretches of the vocal stem, grouped into chunks Whisper can take in one go (< 30 s)."""
    import librosa

    # Separated vocals keep a faint bed of band bleed, so "silence" is measured against the
    # song's typical singing level (95th percentile), not against its loudest moment.
    hop = 512
    rms = librosa.feature.rms(y=y, frame_length=2048, hop_length=hop)[0]
    db = 20 * np.log10(rms / (np.percentile(rms, 95) + 1e-9) + 1e-9)
    on = db > -22
    iv, k = [], 0
    while k < len(on):
        if on[k]:
            j = k
            while j < len(on) and on[j]:
                j += 1
            iv.append((k * hop, min(len(y), j * hop + 2048)))
            k = j
        else:
            k += 1
    merged = []
    for a, b in iv:
        if b - a < 0.15 * sr:
            continue
        if merged and a - merged[-1][1] < gap * sr and b - merged[-1][0] < max_len * sr:
            merged[-1][1] = b
        else:
            merged.append([a, b])
    out = []
    for a, b in merged:  # very long stretches: cut into windows
        while b - a > max_len * sr:
            out.append((a, a + int(max_len * sr)))
            a += int(max_len * sr)
        out.append((a, b))
    return out


def _detect(model, chunk):
    import whisper

    mel = whisper.log_mel_spectrogram(whisper.pad_or_trim(chunk), model.dims.n_mels).to(model.device)
    _, probs = model.detect_language(mel)
    return probs


def recognise(vocal, sr, language=None):
    """Words with times from the vocal stem: {"language", "text", "words": [{start, end, text}]}.

    The stem is cut into sung phrases and each is recognised on its own, so songs that
    switch language (Korean verses, English hook) get each part in its own language.
    Pass ``language`` (e.g. "ko") to force one language for the whole song.
    """
    import librosa

    y = vocal.mean(axis=0) if vocal.ndim == 2 else vocal
    y = librosa.resample(y.astype(np.float32), orig_sr=sr, target_sr=16000) if sr != 16000 else y.astype(np.float32)
    peak = float(np.max(np.abs(y))) or 1.0
    y = (y / peak * 0.9).astype(np.float32)
    pad = int(0.25 * 16000)
    words, lines, langs = [], [], {}
    with _LOCK:
        model = _model()
        fp16 = str(getattr(model, "device", "cpu")) != "cpu"
        chunks = _phrases(y)
        forced = language or WHISPER_LANG
        detected = []
        for a, b in chunks:
            a0 = max(0, a - pad)
            chunk = y[a0:b + pad]
            if forced:
                detected.append((a0, chunk, forced))
                continue
            probs = _detect(model, chunk)
            detected.append((a0, chunk, probs))
        # unsure chunks (short, mumbled) follow the song's main language
        total = {}
        for _, chunk, p in detected:
            if isinstance(p, dict):
                for k, v in p.items():
                    total[k] = total.get(k, 0.0) + v * len(chunk)
        main = max(total, key=total.get) if total else forced
        for a0, chunk, p in detected:
            if isinstance(p, dict):
                best = max(p, key=p.get)
                lang = best if p[best] >= 0.6 else main
            else:
                lang = p
            result = model.transcribe(chunk, language=lang, word_timestamps=True,
                                      condition_on_previous_text=False, fp16=fp16, verbose=None)
            for seg in result.get("segments", []):
                # skip what is most likely hallucinated text over instrumental parts
                if seg.get("no_speech_prob", 0) > 0.6 and seg.get("avg_logprob", 0) < -1.0:
                    continue
                if seg.get("avg_logprob", 0) < -1.2 or seg.get("compression_ratio", 0) > 2.4:
                    continue  # too unsure, or a repetition loop
                seg_words = [w for w in seg.get("words", []) if _WORDY.search(w.get("word", ""))]
                if not seg_words:
                    continue
                lines.append(" ".join(w["word"].strip() for w in seg_words))
                langs[lang] = langs.get(lang, 0) + len(seg_words)
                off = a0 / 16000
                for w in seg_words:
                    words.append({"start": round(off + float(w["start"]), 3), "end": round(off + float(w["end"]), 3),
                                  "text": w["word"].strip()})
    language = max(langs, key=langs.get) if langs else main
    return {"language": language, "languages": sorted(langs), "text": "\n".join(lines), "words": words}


# ---------------------------------------------------------------------- placing
_CJK = re.compile(r"[ᄀ-ᇿ぀-ヿ㄰-㆏㐀-鿿가-힯]")
_PUNCT = re.compile(r"^[^\w]+$", re.UNICODE)


def syllables(word):
    """Korean / Japanese / Chinese: one character per note. Others: split at '-' only."""
    if _CJK.search(word):
        out = []
        for ch in word:
            if _CJK.match(ch) or not out:
                out.append(ch)
            else:
                out[-1] += ch  # punctuation / latin stays with the previous syllable
        return out
    parts = [p for p in word.split("-") if p]
    return [p + "-" for p in parts[:-1]] + parts[-1:] if parts else [word]


def _step_of(t, step_times):
    st = np.asarray(step_times)
    i = int(np.searchsorted(st, t))
    if i <= 0:
        return 0
    if i >= len(st):
        return len(st) - 1
    return i - 1 if t - st[i - 1] <= st[i] - t else i


def place_timed(words, onsets, step_times):
    """Words -> [{step, text}] under the melody notes.

    Words with start/end seconds go onto the notes sung in that span. Words marked
    ``seq`` (typed words with no recognised counterpart) take the next notes in order,
    one syllable per note, up to where the next timed word starts.
    """
    items, used = [], -1
    onsets = sorted(onsets)
    starts = [_step_of(w["start"], step_times) if not w.get("seq") else None for w in words]

    def put(cand, sy, fallback):
        nonlocal used
        if not cand:
            step = max(fallback, used + 1)
            items.append({"step": step, "text": "".join(sy)})
            used = step
            return
        for i, syl in enumerate(sy):
            if i < len(cand):
                items.append({"step": cand[i], "text": syl})
                used = cand[i]
            else:
                items[-1]["text"] += syl

    k = 0
    while k < len(words):
        w = words[k]
        if not w.get("seq"):
            s0 = starts[k]
            s1 = max(s0, _step_of(w["end"], step_times))
            put([s for s in onsets if s > used and s0 - 2 <= s <= s1], syllables(w["text"]), s0)
            k += 1
            continue
        j = k
        while j < len(words) and words[j].get("seq"):
            j += 1
        limit = starts[j] - 2 if j < len(words) else float("inf")
        free = [s for s in onsets if used < s < limit]
        run = [syllables(x["text"]) for x in words[k:j]]
        n_syl = sum(len(r) for r in run)
        pos = 0
        for sy in run:
            take = free[pos:pos + len(sy)] if pos < len(free) else []
            if pos + len(sy) > len(free) and n_syl > len(free):  # not enough notes: share the last one
                take = free[pos:]
            put(take, sy, used + 1)
            pos += len(sy)
        k = j
    return items


def place_in_order(text, onsets):
    """Typed lyrics without timing: one syllable per note, in order. '_' skips a note."""
    items = []
    notes = iter(sorted(onsets))
    for word in text.split():
        for syl in (["_"] if set(word) == {"_"} else syllables(word)):
            step = next(notes, None)
            if step is None:
                return items
            if syl != "_":
                items.append({"step": step, "text": syl})
    return items


def _norm(w):
    return re.sub(r"[^\w]", "", w.lower())


def retime(text, auto_words):
    """Give typed words the timing of the matching recognised words; new words are marked ``seq``."""
    typed = text.split()
    if not typed:
        return []
    auto = auto_words or []
    out = [None] * len(typed)
    sm = difflib.SequenceMatcher(a=[_norm(w["text"]) for w in auto], b=[_norm(w) for w in typed], autojunk=False)
    for tag, a0, a1, b0, b1 in sm.get_opcodes():
        if tag == "equal":
            for k in range(b1 - b0):
                out[b0 + k] = {"start": auto[a0 + k]["start"], "end": auto[a0 + k]["end"], "text": typed[b0 + k]}
        elif tag == "replace" and a1 > a0:
            # spread the typed words over the time the replaced words took
            t0, t1 = auto[a0]["start"], auto[a1 - 1]["end"]
            n = b1 - b0
            for k in range(n):
                out[b0 + k] = {"start": t0 + (t1 - t0) * k / n, "end": t0 + (t1 - t0) * (k + 1) / n, "text": typed[b0 + k]}
    # typed words with no counterpart go onto the following notes in order
    for k, w in enumerate(out):
        if w is None:
            out[k] = {"text": typed[k], "seq": True}
    return out
