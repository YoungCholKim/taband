"""Beat grid detection and automatic tab transcription.

The song is laid on a 16th-note grid derived from detected beats, so the tab
follows tempo drift in live recordings. Transcription is approximate; users can
replace it with their own ``.tab`` file in the web player.
"""

import importlib.util

import numpy as np

from .tabformat import BASS_TUNING, GUITAR_TUNING, build_tab

ANALYSIS_SR = 22050


def _mono(stem):
    return stem.mean(axis=0) if stem.ndim == 2 else stem


def _resample(y, sr, target):
    import librosa

    return y if sr == target else librosa.resample(y, orig_sr=sr, target_sr=target)


# --------------------------------------------------------------------------- grid
def beat_grid(mix, sr, low_stems=None):
    """Return dict(bpm, step_times, steps_per_measure, first_downbeat).

    ``low_stems``: list of (stem, sr) used to guess which beat is the downbeat.
    """
    import librosa

    y = _resample(_mono(mix), sr, ANALYSIS_SR)
    duration = len(y) / ANALYSIS_SR
    tempo, beats = librosa.beat.beat_track(y=y, sr=ANALYSIS_SR, units="time", trim=False)
    tempo = float(np.atleast_1d(tempo)[0]) if np.size(tempo) else 120.0
    beats = np.asarray(beats, dtype=float)
    if len(beats) < 4:
        period = 60.0 / (tempo or 120.0)
        beats = np.arange(0.0, max(duration, period * 4), period)
    period = float(np.median(np.diff(beats)))
    bpm = 60.0 / period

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

    # prepend beats so index 0 is a downbeat and the grid covers the intro
    first = beats[phase]
    pre = []
    t = first - period
    while t > -period * 0.5:
        pre.insert(0, t)
        t -= period
    while len(pre) % 4:
        pre.insert(0, pre[0] - period if pre else first - period)
    beats = np.concatenate([pre, beats[phase:]])
    # append beats until the end of the song, then fill to a whole measure
    tail = list(beats)
    while tail[-1] < duration:
        tail.append(tail[-1] + period)
    while len(tail) % 4:
        tail.append(tail[-1] + period)
    beats = np.asarray(tail)

    steps = []
    for a, b in zip(beats[:-1], beats[1:]):
        steps.extend(a + (b - a) * k / 4.0 for k in range(4))
    steps.append(beats[-1])
    return {
        "bpm": round(bpm, 2),
        "step_times": [round(float(s), 4) for s in steps],
        "steps_per_measure": 16,
        "duration": round(duration, 3),
    }


def _time_to_step(times, step_times):
    st = np.asarray(step_times)
    idx = np.searchsorted(st, times)
    idx = np.clip(idx, 1, len(st) - 1)
    left = st[idx - 1]
    right = st[idx]
    return np.where(np.abs(times - left) <= np.abs(right - times), idx - 1, idx)


# ------------------------------------------------------------------ pitched parts
def _notes_basic_pitch(path_wav, step_times, lo, hi):
    from basic_pitch.inference import predict

    _, _, note_events = predict(path_wav)
    out = []
    for ev in note_events:
        start, pitch = float(ev[0]), int(ev[2])
        if lo - 12 <= pitch <= hi + 12:
            out.append((start, pitch))
    if not out:
        return []
    steps = _time_to_step(np.array([o[0] for o in out]), step_times)
    return sorted({(int(s), p) for s, (_, p) in zip(steps, out)})


def _notes_pyin(stem, sr, step_times, fmin, fmax):
    """Monophonic transcription: pYIN pitch + onsets, quantised to the grid."""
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
        notes.append((s, m))
        prev_pitch = m
        voiced_run = np.nonzero(~voiced_mask & (frame_times > t0))[0]
        prev_end = frame_times[voiced_run[0]] if len(voiced_run) else frame_times[-1]
    return notes


def _assign_frets(notes, tuning, max_fret):
    """Choose (string, fret) for each note, keeping the hand near one position."""
    strings = sorted(tuning.items(), key=lambda kv: kv[1])  # low -> high
    lo = strings[0][1]
    hi = strings[-1][1] + max_fret
    by_step = {}
    for step, pitch in notes:
        while pitch < lo:
            pitch += 12
        while pitch > hi:
            pitch -= 12
        by_step.setdefault(step, set()).add(pitch)

    events = []
    hand = 3.0
    for step in sorted(by_step):
        pitches = sorted(by_step[step])[: len(strings)]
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


def transcribe_pitched(kind, stem, sr, step_times, wav_path=None):
    """kind: 'bass' or 'guitar'. Returns (structured_tab, engine_name)."""
    tuning, max_fret = (BASS_TUNING, 24) if kind == "bass" else (GUITAR_TUNING, 22)
    lo = min(tuning.values())
    hi = max(tuning.values()) + max_fret
    notes = None
    engine = "pyin"
    if kind == "guitar" and wav_path and importlib.util.find_spec("basic_pitch"):
        try:
            notes = _notes_basic_pitch(wav_path, step_times, lo, hi)
            engine = "basic-pitch"
        except Exception:
            notes = None
    if notes is None:
        import librosa

        fmin = librosa.midi_to_hz(lo - 1)
        fmax = librosa.midi_to_hz(min(hi, lo + 36))
        notes = _notes_pyin(stem, sr, step_times, fmin, fmax)
    events = _assign_frets(notes, tuning, max_fret)
    return build_tab(kind, events, len(step_times) - 1), engine


# ------------------------------------------------------------------------- drums
def transcribe_drums(stem, sr, step_times):
    import librosa

    y = _resample(_mono(stem), sr, ANALYSIS_SR)
    hop = 256
    S = np.abs(librosa.stft(y, n_fft=2048, hop_length=hop))
    freqs = librosa.fft_frequencies(sr=ANALYSIS_SR, n_fft=2048)
    bands = {
        "BD": (30, 150),
        "SD": (180, 2500),
        "HH": (6000, 11000),
    }
    frame_times = librosa.frames_to_time(np.arange(S.shape[1]), sr=ANALYSIS_SR, hop_length=hop)
    events = []
    for name, (f_lo, f_hi) in bands.items():
        sel = (freqs >= f_lo) & (freqs < f_hi)
        band = np.log1p(S[sel].sum(axis=0) * 10)
        flux = np.maximum(0, np.diff(band, prepend=band[0]))
        if flux.max() <= 0:
            continue
        flux = flux / flux.max()
        thresh = {"BD": 0.22, "SD": 0.25, "HH": 0.18}[name]
        peaks = librosa.util.peak_pick(flux, pre_max=3, post_max=3, pre_avg=10, post_avg=10,
                                       delta=thresh * 0.5, wait=4)
        peaks = [p for p in peaks if flux[p] >= thresh]
        if not peaks:
            continue
        steps = _time_to_step(frame_times[peaks], step_times)
        for s in set(int(x) for x in steps):
            events.append((s, name, "o" if name != "HH" else "x"))

    return build_tab("drums", events, len(step_times) - 1), "onset-bands"
