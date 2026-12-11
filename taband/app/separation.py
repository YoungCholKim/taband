"""Split a song into instrument stems.

* Preferred: Demucs (``pip install demucs``). ``htdemucs_6s`` gives
  drums / bass / guitar / piano / vocals / other.
* Fallback: librosa harmonic/percussive separation plus a low-frequency split.
  It only yields drums / bass / other, is much rougher, but needs no PyTorch.

Every backend returns ``{stem_name: np.ndarray(shape=(channels, samples))}``
at the returned sample rate.
"""

import glob
import importlib.util
import os
import re
import subprocess
import sys

import numpy as np

DEMUCS_MODEL = os.environ.get("TABAND_DEMUCS_MODEL", "htdemucs_6s")


def demucs_available():
    return importlib.util.find_spec("demucs") is not None and importlib.util.find_spec("torch") is not None


def load_audio(path, sr=44100):
    import librosa

    y, sr = librosa.load(path, sr=sr, mono=False)
    if y.ndim == 1:
        y = np.stack([y, y])
    return y.astype(np.float32), sr


def separate(path, workdir, progress=lambda p, msg: None, method="auto"):
    """Return (stems, sr, method_used)."""
    if method in ("auto", "demucs") and demucs_available():
        try:
            stems, sr = _separate_demucs(path, workdir, progress)
            return stems, sr, "demucs:" + DEMUCS_MODEL
        except Exception as exc:  # fall back rather than failing the whole job
            if method == "demucs":
                raise
            progress(None, f"Demucs failed ({exc}); using built-in separator")
    stems, sr = _separate_hpss(path, progress)
    return stems, sr, "hpss"


def _separate_demucs(path, workdir, progress):
    out = os.path.join(workdir, "demucs_out")
    os.makedirs(out, exist_ok=True)
    cmd = [sys.executable, "-m", "demucs", "-n", DEMUCS_MODEL, "-o", out,
           "--filename", "{stem}.{ext}", path]
    device = os.environ.get("TABAND_DEVICE")
    if device:
        cmd[3:3] = ["-d", device]
    progress(0.05, f"Separating stems with Demucs ({DEMUCS_MODEL})")
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    buf = b""
    tail = []
    while True:
        chunk = proc.stdout.read(256)
        if not chunk:
            break
        buf = (buf + chunk)[-4096:]
        text = buf.decode("utf-8", "ignore")
        tail = text.splitlines()[-5:]
        pct = re.findall(r"(\d{1,3})%\|", text)
        if pct:
            progress(0.05 + 0.6 * min(int(pct[-1]), 100) / 100.0, "Separating stems with Demucs")
    if proc.wait() != 0:
        raise RuntimeError("demucs exited with an error: " + " / ".join(tail))

    import soundfile as sf

    stems = {}
    sr = 44100
    for f in glob.glob(os.path.join(out, "**", "*.wav"), recursive=True):
        name = os.path.splitext(os.path.basename(f))[0]
        data, sr = sf.read(f, dtype="float32", always_2d=True)
        stems[name] = data.T
    if not stems:
        raise RuntimeError("demucs produced no stems")
    return stems, sr


def _separate_hpss(path, progress):
    import librosa

    progress(0.05, "Loading audio")
    y, sr = load_audio(path)
    progress(0.15, "Separating (built-in harmonic/percussive splitter)")
    n_fft, hop = 4096, 1024
    specs = [librosa.stft(ch, n_fft=n_fft, hop_length=hop) for ch in y]
    mag = np.mean([np.abs(s) for s in specs], axis=0)
    h_mag, p_mag = librosa.decompose.hpss(mag, kernel_size=(31, 31), power=2.0)
    denom = h_mag ** 2 + p_mag ** 2 + 1e-10
    mask_p = (p_mag ** 2) / denom
    mask_h = 1.0 - mask_p

    freqs = librosa.fft_frequencies(sr=sr, n_fft=n_fft)
    # low band = bass guitar territory, smooth crossover 160..320 Hz
    low = np.clip((320.0 - freqs) / 160.0, 0.0, 1.0)[:, None]
    # kick drum energy below ~120 Hz that HPSS labels "harmonic" stays with bass;
    # keep the drum mask but let very low sustained energy go to bass
    masks = {
        "drums": mask_p,
        "bass": mask_h * low,
        "other": mask_h * (1.0 - low),
    }
    progress(0.4, "Rendering stems")
    length = y.shape[1]
    stems = {}
    for name, m in masks.items():
        chans = [librosa.istft(s * m, hop_length=hop, length=length) for s in specs]
        stems[name] = np.stack(chans).astype(np.float32)
    return stems, sr
