"""Beat grid detection and automatic tab transcription.

The song is laid on a 16th-note grid derived from detected beats, so the tab
follows tempo drift in live recordings. Transcription is approximate; users can
replace it with their own ``.tab`` file in the web player.

Open-source engines are used when installed (``python install_engines.py``),
each with a built-in fallback:

* beats / downbeats: Beat This! (CPJKU, MIT)          -> librosa beat tracker
* chords (guitar, keys, other): Basic Pitch (Spotify, Apache-2.0) -> pYIN
* bass: pYIN + onsets (scored best on monophonic lines in our tests)
* string / fret choice: tuttut HMM fingering (MIT)    -> greedy hand-position search
"""

import importlib.util
import logging
import os
import threading

import numpy as np

from .tabformat import BASS_STRINGS, BASS_TUNING, GUITAR_STRINGS, GUITAR_TUNING, build_tab

ANALYSIS_SR = 22050
log = logging.getLogger("taband")


def _has(mod):
    try:
        return importlib.util.find_spec(mod) is not None
    except (ImportError, ValueError):
        return False


def available_engines():
    return {
        "beat_this": _has("beat_this") and _has("torch"),
        "basic_pitch": _has("basic_pitch"),
        "tuttut": _has("tuttut") and _has("pretty_midi"),
    }


def _mono(stem):
    return stem.mean(axis=0) if stem.ndim == 2 else stem


def _resample(y, sr, target):
    import librosa

    return y if sr == target else librosa.resample(y, orig_sr=sr, target_sr=target)


# --------------------------------------------------------------------------- grid
_BEAT_MODEL = None
_BEAT_LOCK = threading.Lock()


def _beat_this(mix, sr):
    """Beats and downbeats (seconds) from the Beat This! model."""
    global _BEAT_MODEL
    from beat_this.inference import Audio2Beats

    with _BEAT_LOCK:
        if _BEAT_MODEL is None:
            device = os.environ.get("TABAND_DEVICE") or "cpu"  # e.g. "cuda", same as Demucs
            _BEAT_MODEL = Audio2Beats(checkpoint_path="final0", device=device, dbn=False)
        beats, downbeats = _BEAT_MODEL(_mono(mix).astype(np.float32), sr)
    return np.asarray(beats, dtype=float), np.asarray(downbeats, dtype=float)


def _grid_from_beats(beats, downbeats, duration, engine):
    """16th-note grid plus bar lines from beat and downbeat times."""
    period = float(np.median(np.diff(beats)))
    db_idx = sorted({int(np.argmin(np.abs(beats - d))) for d in downbeats})
    per_bar = int(np.median(np.diff(db_idx))) if len(db_idx) > 1 else 4
    per_bar = per_bar if 2 <= per_bar <= 12 else 4

    # extend backwards to cover the intro, keeping whole bars before the first downbeat
    pre = []
    t = beats[0] - period
    while t > -period * 0.5:
        pre.insert(0, t)
        t -= period
    first_db = (db_idx[0] if db_idx else 0) + len(pre)
    while first_db % per_bar:
        pre.insert(0, (pre[0] if pre else beats[0]) - period)
        first_db += 1
    shift = len(pre)
    beats = list(pre) + list(beats)
    db_idx = [i + shift for i in db_idx] or [first_db]
    db_idx = sorted(set(range(first_db % per_bar, db_idx[0], per_bar)) | set(db_idx))
    # extend forwards to the end of the song and a full bar
    while beats[-1] < duration or (len(beats) - 1 - db_idx[-1]) % per_bar:
        beats.append(beats[-1] + period)
        if (len(beats) - 1 - db_idx[-1]) == per_bar:
            db_idx.append(len(beats) - 1)
    beats = np.asarray(beats)

    steps = []
    for a, b in zip(beats[:-1], beats[1:]):
        steps.extend(a + (b - a) * k / 4.0 for k in range(4))
    steps.append(beats[-1])
    measure_starts = sorted({4 * i for i in db_idx if 4 * i < len(steps) - 1} | {0})
    return {
        "bpm": round(60.0 / period, 2),
        "step_times": [round(float(x), 4) for x in steps],
        "steps_per_measure": 4 * per_bar,
        "measure_starts": measure_starts,
        "duration": round(duration, 3),
        "beat_engine": engine,
    }


def beat_grid(mix, sr, low_stems=None):
    """Return dict(bpm, step_times, steps_per_measure, measure_starts, duration, beat_engine).

    ``low_stems``: list of (stem, sr) used to guess which beat is the downbeat
    when the Beat This! model is not installed.
    """
    import librosa

    duration = mix.shape[-1] / sr
    if available_engines()["beat_this"]:
        try:
            beats, downbeats = _beat_this(mix, sr)
            if len(beats) >= 4:
                return _grid_from_beats(beats, downbeats, duration, "beat-this")
        except Exception as exc:  # weights not downloadable, old torch, ...
            log.warning("Beat This! failed, using librosa: %s", exc)

    y = _resample(_mono(mix), sr, ANALYSIS_SR)
    tempo, beats = librosa.beat.beat_track(y=y, sr=ANALYSIS_SR, units="time", trim=False)
    tempo = float(np.atleast_1d(tempo)[0]) if np.size(tempo) else 120.0
    beats = np.asarray(beats, dtype=float)
    if len(beats) < 4:
        period = 60.0 / (tempo or 120.0)
        beats = np.arange(0.0, max(duration, period * 4), period)

    # downbeat phase: the beat position (mod 4) with the strongest low-end onsets
    phase = 0
    if low_stems:
        env_sum = None
        for stem, ssr in low_stems:
            ly = _resample(_mono(stem), ssr, ANALYSIS_SR)
            env = librosa.onset.onset_strength(y=ly, sr=ANALYSIS_SR, fmax=200, n_mels=32)
            env_sum = env if env_sum is None else env_sum[: len(env)] + env[: len(env_sum)]
        frames = librosa.time_to_frames(beats, sr=ANALYSIS_SR)
        frames = np.clip(frames, 0, len(env_sum) - 1)
        strength = env_sum[frames]
        scores = np.array([strength[p::4].mean() if len(strength[p::4]) else 0 for p in range(4)])
        # Beats 1 and 3 often score alike; songs usually enter on a downbeat, so
        # favour the phase of the first clearly audible beat.
        rms = librosa.feature.rms(y=y, hop_length=512)[0]
        loud = np.nonzero(rms > 0.25 * np.percentile(rms, 95))[0]
        if len(loud):
            t_in = librosa.frames_to_time(loud[0], sr=ANALYSIS_SR, hop_length=512)
            first_idx = int(np.argmin(np.abs(beats - t_in)))
            scores[first_idx % 4] += 0.3 * scores.max()
        phase = int(np.argmax(scores))

    # assume 4/4: every 4th beat from the chosen phase is a downbeat
    beats = beats[phase:] if phase < len(beats) - 4 else beats
    return _grid_from_beats(beats, beats[::4], duration, "librosa")


def _time_to_step(times, step_times):
    st = np.asarray(step_times)
    idx = np.searchsorted(st, times)
    idx = np.clip(idx, 1, len(st) - 1)
    left = st[idx - 1]
    right = st[idx]
    return np.where(np.abs(times - left) <= np.abs(right - times), idx - 1, idx)


# ------------------------------------------------------------------ pitched parts
def _notes_basic_pitch(path_wav, step_times, lo, hi):
    """Polyphonic notes (chords) with Spotify's Basic Pitch, quantised to the grid."""
    import librosa
    # basic-pitch logs a warning for every model format it can't load (CoreML, TFLite,
    # TensorFlow); TaBand uses its ONNX model, so keep those out of the console.
    root = logging.getLogger()
    level = root.level
    root.setLevel(logging.ERROR)
    try:
        from basic_pitch import ICASSP_2022_MODEL_PATH
        from basic_pitch.inference import predict
    finally:
        root.setLevel(level)

    _, _, note_events = predict(
        path_wav, ICASSP_2022_MODEL_PATH,
        minimum_frequency=float(librosa.midi_to_hz(lo - 1)),
        maximum_frequency=float(librosa.midi_to_hz(hi + 1)),
    )
    if not note_events:
        return []
    starts = np.array([float(ev[0]) for ev in note_events])
    steps = _time_to_step(starts, step_times)
    by_step = {}
    for s, ev in zip(steps, note_events):
        by_step.setdefault(int(s), []).append((float(ev[3]), int(ev[2])))
    notes = []
    for s, cands in by_step.items():
        # at most 6 notes per step, loudest first
        for _, pitch in sorted(cands, reverse=True)[:6]:
            notes.append((s, pitch))
    return sorted(set(notes))


def _notes_pyin(stem, sr, step_times, fmin, fmax, with_end=False):
    """Monophonic transcription: pYIN pitch + onsets, quantised to the grid.

    Returns [(step, midi)], or [(step, midi, end_step)] with ``with_end``.
    """
    import librosa

    target_sr = 11025 if fmax < 600 else 22050
    y = _resample(_mono(stem), sr, target_sr)
    peak = np.max(np.abs(y)) or 1.0
    y = y / peak
    hop = 128 if target_sr == 11025 else 256
    frame = 2048
    f0, voiced, vprob = librosa.pyin(y, fmin=fmin, fmax=fmax, sr=target_sr,
                                     frame_length=frame, hop_length=hop)
    rms = librosa.feature.rms(y=y, frame_length=frame, hop_length=hop)[0]
    n = min(len(f0), len(rms))
    f0, voiced, rms = f0[:n], voiced[:n], rms[:n]
    gate = max(0.02, 0.12 * np.percentile(rms, 95))
    midi = np.where(voiced & (rms > gate), librosa.hz_to_midi(np.nan_to_num(f0, nan=1.0)), np.nan)
    frame_times = librosa.frames_to_time(np.arange(n), sr=target_sr, hop_length=hop)

    voiced_mask = ~np.isnan(midi)
    onset_times = librosa.onset.onset_detect(y=y, sr=target_sr, hop_length=hop, units="time",
                                             backtrack=True)
    # a note also starts where pitch appears after silence or jumps by a semitone+
    starts = list(onset_times)
    for i in range(1, n):
        if voiced_mask[i] and (not voiced_mask[i - 1] or abs(midi[i] - midi[i - 1]) > 0.8):
            # require the new pitch to hold for ~50 ms to ignore glitches
            j = min(n, i + max(2, int(0.05 * target_sr / hop)))
            seg = midi[i:j]
            if np.all(~np.isnan(seg)) and np.ptp(seg) < 0.8:
                starts.append(frame_times[i])
    if not starts:
        return []
    st = np.asarray(step_times)
    onset_steps = set(_time_to_step(np.asarray(onset_times), step_times).tolist()) if len(onset_times) else set()
    cand = sorted(set(_time_to_step(np.asarray(starts), step_times).tolist()))
    cand = [c for c in cand if 0 <= c < len(st) - 1]

    notes = []
    prev_pitch, prev_end = None, -1.0
    for k, s in enumerate(cand):
        t0 = st[s] + 0.03
        t_next = st[cand[k + 1]] if k + 1 < len(cand) else t0 + 0.6
        t1 = min(t_next, t0 + 0.4)
        if t1 - t0 < 0.03:
            t1 = t0 + 0.05
        sel = (frame_times >= t0) & (frame_times < t1)
        vals = midi[sel]
        vals = vals[~np.isnan(vals)]
        if sel.sum() == 0 or len(vals) < 0.4 * sel.sum():
            continue
        m = int(round(float(np.median(vals))))
        # a "start" with the same pitch that is not a real attack is a continuation
        if m == prev_pitch and st[s] < prev_end and s not in onset_steps:
            continue
        prev_pitch = m
        voiced_run = np.nonzero(~voiced_mask & (frame_times > t0))[0]
        prev_end = frame_times[voiced_run[0]] if len(voiced_run) else frame_times[-1]
        if with_end:
            end = int(_time_to_step(np.asarray([prev_end]), step_times)[0])
            notes.append((s, m, max(s + 1, end)))
        else:
            notes.append((s, m))
    if with_end:  # a note ends where the next one starts at the latest
        notes = [(s, m, min(e, notes[k + 1][0]) if k + 1 < len(notes) else e) for k, (s, m, e) in enumerate(notes)]
    return notes


def _fold_into_range(notes, tuning, max_fret):
    """Move notes the instrument cannot play by octaves; group by step."""
    lo = min(tuning.values())
    hi = max(tuning.values()) + max_fret
    by_step = {}
    for step, pitch in notes:
        while pitch < lo:
            pitch += 12
        while pitch > hi:
            pitch -= 12
        by_step.setdefault(step, set()).add(pitch)
    return {s: sorted(p)[: len(tuning)] for s, p in by_step.items()}


def _assign_frets_tuttut(notes, tuning, max_fret, names, step_times):
    """Playability-aware fingering with tuttut's HMM over fretboard positions."""
    import librosa
    import pretty_midi
    from tuttut.logic.tab import Tab
    from tuttut.logic.theory import Tuning

    by_step = _fold_into_range(notes, tuning, max_fret)
    if not by_step:
        return []
    st = np.asarray(step_times)
    shift = max(0.0, -float(st[0])) + 0.5       # tuttut needs non-negative times
    midi = pretty_midi.PrettyMIDI(initial_tempo=120)
    inst = pretty_midi.Instrument(program=25 if len(names) == 6 else 33)
    for s, pitches in by_step.items():
        t0 = st[s] + shift
        t1 = t0 + max(0.05, (st[min(s + 1, len(st) - 1)] - st[s]) * 0.9)
        for p in pitches:
            inst.notes.append(pretty_midi.Note(velocity=90, pitch=int(p), start=t0, end=t1))
    midi.instruments.append(inst)

    strings = [librosa.midi_to_note(tuning[n], unicode=False) for n in names]  # high -> low
    tab = Tab("taband", Tuning(strings, nfrets=max_fret), midi).tab
    events = []
    for measure in tab["measures"]:
        for ev in measure["events"]:
            if not ev.get("notes"):  # rests
                continue
            step = int(_time_to_step(np.array([float(ev["time"]) - shift]), step_times)[0])
            for note in ev["notes"]:
                name = names[int(note["string"])]
                fret = int(note["fret"])
                if tuning[name] + fret not in by_step.get(step, ()):  # sanity check
                    raise ValueError("tuttut returned an unexpected position")
                events.append((step, name, fret))
    return events


def _assign_frets(notes, tuning, max_fret):
    """Choose (string, fret) for each note, keeping the hand near one position."""
    strings = sorted(tuning.items(), key=lambda kv: kv[1])  # low -> high
    by_step = _fold_into_range(notes, tuning, max_fret)

    events = []
    hand = 3.0
    for step in sorted(by_step):
        pitches = by_step[step]
        used = set()
        frets = []
        # highest note first on the highest usable string near the hand
        for pitch in reversed(pitches):
            best = None
            for name, open_pitch in strings:
                fret = pitch - open_pitch
                if name in used or not 0 <= fret <= max_fret:
                    continue
                cost = abs(fret - hand) if fret else 1.5 + 0.1 * hand
                cost += 0.04 * fret
                if best is None or cost < best[0]:
                    best = (cost, name, fret)
            if best:
                used.add(best[1])
                frets.append(best[2])
                events.append((step, best[1], best[2]))
        fretted = [f for f in frets if f > 0]
        if fretted:
            hand = 0.6 * hand + 0.4 * (sum(fretted) / len(fretted))
    return events


POLYPHONIC = {"guitar", "piano", "other"}


def transcribe_pitched(kind, stem, sr, step_times, wav_path=None, instrument=None, measure_starts=None):
    """kind: 'bass' or 'guitar' (string layout). Returns (structured_tab, engine_name)."""
    tuning, max_fret, names = (
        (BASS_TUNING, 24, BASS_STRINGS) if kind == "bass" else (GUITAR_TUNING, 22, GUITAR_STRINGS)
    )
    lo = min(tuning.values())
    hi = max(tuning.values()) + max_fret
    eng = available_engines()
    notes = None
    used = []
    if (instrument or kind) in POLYPHONIC and wav_path and eng["basic_pitch"]:
        try:
            notes = _notes_basic_pitch(wav_path, step_times, lo, hi)
            used.append("basic-pitch")
        except Exception as exc:
            log.warning("Basic Pitch failed, using pYIN: %s", exc)
            notes = None
    if notes is None:
        import librosa

        fmin = librosa.midi_to_hz(lo - 1)
        fmax = librosa.midi_to_hz(min(hi, lo + 36))
        notes = _notes_pyin(stem, sr, step_times, fmin, fmax)
        used.append("pyin")

    events = None
    if eng["tuttut"] and notes:
        try:
            events = _assign_frets_tuttut(notes, tuning, max_fret, names, step_times)
            used.append("tuttut")
        except Exception as exc:
            log.warning("tuttut fingering failed, using built-in: %s", exc)
    if events is None:
        events = _assign_frets(notes, tuning, max_fret)
    tab = build_tab(kind, events, len(step_times) - 1, measure_starts=measure_starts)
    return tab, " + ".join(used)


# ------------------------------------------------------------------------ vocals
def transcribe_vocals(stem, sr, step_times, measure_starts=None):
    """Sung melody as notes with lengths (shown as a staff, not a tab)."""
    import librosa

    notes = _notes_pyin(stem, sr, step_times, librosa.note_to_hz("E2"), librosa.note_to_hz("C6"), with_end=True)
    total = len(step_times) - 1
    cells, durs = [None] * total, [None] * total
    for s, m, e in notes:
        if 0 <= s < total:
            cells[s] = str(m)
            durs[s] = int(max(1, min(e, total) - s))
    bars = sorted(set(b for b in (measure_starts or range(0, total, 16)) if b < total)) or [0]
    tab = {
        "kind": "vocals",
        "total_steps": total,
        "measure_starts": bars,
        "tracks": [{"name": "Vox", "type": "pitch", "cells": cells, "durations": durs}],
    }
    return tab, "pyin"


# ------------------------------------------------------------------------- drums
def transcribe_drums(stem, sr, step_times, measure_starts=None):
    """Kick / snare / hi-hat from band-wise spectral flux of the drum stem.

    Kick: rise in 30-120 Hz. Snare: strong rise of 2.5-8 kHz noise together with
    body (180-2500 Hz) - this keeps kick clicks out of the snare line. Hi-hat:
    rise in 6-11 kHz (log-compressed so soft hats count).
    """
    import librosa

    y = _resample(_mono(stem), sr, ANALYSIS_SR)
    hop = 256
    S = np.abs(librosa.stft(y, n_fft=2048, hop_length=hop))
    freqs = librosa.fft_frequencies(sr=ANALYSIS_SR, n_fft=2048)
    frame_times = librosa.frames_to_time(np.arange(S.shape[1]), sr=ANALYSIS_SR, hop_length=hop)

    def flux(lo, hi, log=False):
        band = S[(freqs >= lo) & (freqs < hi)]
        if log:
            band = np.log1p(band * 10)
        d = np.maximum(0, np.diff(band, axis=1, prepend=band[:, :1])).sum(axis=0)
        ref = np.percentile(d, 99.5) or d.max() or 1.0
        return np.clip(d / ref, 0, 1.5)

    low, body, noise = flux(30, 120), flux(180, 2500), flux(2500, 8000)
    hat = flux(6000, 11000, log=True)

    def peaks(env, thresh):
        idx = librosa.util.peak_pick(env, pre_max=3, post_max=3, pre_avg=8, post_avg=8,
                                     delta=0.05, wait=3)
        return [int(i) for i in idx if env[i] >= thresh]

    def local_max(env, i):
        return float(env[max(0, i - 2): i + 3].max())

    hits = {
        "BD": peaks(low, 0.25),
        "SD": [i for i in peaks(noise, 0.75) if local_max(body, i) >= 0.5],
        "HH": peaks(hat, 0.3),
    }
    events = []
    for name, frames in hits.items():
        if not frames:
            continue
        for s in set(int(x) for x in _time_to_step(frame_times[frames], step_times)):
            events.append((s, name, "x" if name == "HH" else "o"))
    return build_tab("drums", events, len(step_times) - 1, measure_starts=measure_starts), "onset-bands"
