"""Chord symbols (C, Am, G7 ...) for the whole song, one decision per beat.

Pitch-class energy (CQT chroma) is taken from the harmonic stems only (drums and
vocals left out, so the melody doesn't bend the chord), compared with chord
templates, weighted by the bass stem's lowest note, and smoothed with a Viterbi
pass so chords don't flicker. This is the classic template + HMM recogniser
(see librosa's chord-recognition example); it needs no extra models.
"""

import numpy as np

ANALYSIS_SR = 22050
HOP = 512
NOTE_NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]

# quality -> (intervals, suffix, prior weight)
QUALITIES = [
    ((0, 4, 7), "", 1.0),
    ((0, 3, 7), "m", 1.0),
    ((0, 4, 7, 10), "7", 0.94),
    ((0, 3, 7, 10), "m7", 0.94),
]


def _templates():
    names, mats, prior = [], [], []
    for ivs, suffix, w in QUALITIES:
        for root in range(12):
            v = np.zeros(12)
            for i in ivs:
                v[(root + i) % 12] = 1.0
            v[root] += 0.5  # the root usually rings strongest
            mats.append(v / np.linalg.norm(v))
            names.append(NOTE_NAMES[root] + suffix)
            prior.append(w)
    return names, np.array(mats), np.array(prior)


def _beat_chroma(y, sr, frames_per_beat_edges, fmin=None, n_octaves=7):
    import librosa

    kw = {"fmin": fmin, "n_octaves": n_octaves} if fmin else {}
    chroma = librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=HOP, bins_per_octave=36, **kw)
    out = np.zeros((12, len(frames_per_beat_edges) - 1))
    for k in range(len(frames_per_beat_edges) - 1):
        a, b = frames_per_beat_edges[k], max(frames_per_beat_edges[k + 1], frames_per_beat_edges[k] + 1)
        seg = chroma[:, a:b]
        if seg.size:
            out[:, k] = np.median(seg, axis=1)
    return out


def detect(harmonic, sr, step_times, bass=None, steps_per_beat=4):
    """Return [{"step": s, "name": "Am"}, ...] at every chord change ("N" = no chord)."""
    import librosa

    y = librosa.resample(harmonic, orig_sr=sr, target_sr=ANALYSIS_SR) if sr != ANALYSIS_SR else harmonic
    beat_steps = list(range(0, len(step_times), steps_per_beat))
    if len(beat_steps) < 2:
        return []
    times = [step_times[s] for s in beat_steps] + [step_times[-1] + (step_times[-1] - step_times[-2]) * steps_per_beat]
    edges = librosa.time_to_frames(times, sr=ANALYSIS_SR, hop_length=HOP)
    n_frames = 1 + len(y) // HOP
    edges = np.clip(edges, 0, n_frames)

    chroma = _beat_chroma(y, ANALYSIS_SR, edges)
    rms = librosa.feature.rms(y=y, hop_length=HOP)[0]
    energy = np.array([rms[a:max(b, a + 1)].mean() if a < len(rms) else 0.0 for a, b in zip(edges[:-1], edges[1:])])

    bass_c = None
    if bass is not None:
        yb = librosa.resample(bass, orig_sr=sr, target_sr=ANALYSIS_SR) if sr != ANALYSIS_SR else bass
        yb = yb[: len(y)] if len(yb) >= len(y) else np.pad(yb, (0, len(y) - len(yb)))
        bass_c = _beat_chroma(yb, ANALYSIS_SR, edges, fmin=librosa.note_to_hz("E1"), n_octaves=3)

    names, T, prior = _templates()
    norm = np.linalg.norm(chroma, axis=0, keepdims=True)
    c = chroma / np.maximum(norm, 1e-9)
    score = (T @ c) * prior[:, None]  # (n_chords, n_beats), cosine similarity
    if bass_c is not None:
        bmax = bass_c.max(axis=0, keepdims=True)
        bn = bass_c / np.maximum(bmax, 1e-9)
        roots = np.array([NOTE_NAMES.index(n.rstrip("7").rstrip("m")) for n in names])
        score = score + 0.15 * bn[roots] * (bmax > 1e-6)

    # "N" (no chord) wins when the harmonic part is (nearly) silent
    loud = np.percentile(energy, 90) if energy.size else 0.0
    quiet = (energy < 0.1 * max(loud, 1e-9)) | (energy < 1e-3)
    n_score = np.where(quiet, 2.0, 0.55)
    score = np.vstack([score, n_score[None, :]])
    names = names + ["N"]

    prob = np.exp(18.0 * (score - score.max(axis=0, keepdims=True)))
    prob /= prob.sum(axis=0, keepdims=True)
    trans = librosa.sequence.transition_loop(len(names), 0.85)
    path = librosa.sequence.viterbi(prob, trans)

    out, prev = [], None
    for k, idx in enumerate(path):
        name = names[idx]
        if name != prev:
            out.append({"step": beat_steps[k], "name": name})
            prev = name
    return out
