"""Install the open-source AI engines TaBand can use (all optional).

    python install_engines.py            # everything
    python install_engines.py --no-demucs

Engines and licences:
  Demucs (Meta, MIT)            stem separation: drums/bass/guitar/piano/vocals/other
  Beat This! (CPJKU, MIT)       beat + downbeat tracking -> correct bar lines
  Basic Pitch (Spotify, Apache-2.0)  polyphonic notes for guitar/keys (chords)
  tuttut (MIT)                  playable string/fret choice (HMM fingering)
  Whisper (OpenAI, MIT)         lyrics from the vocal stem, timed to the melody

Demucs and Beat This! pull in PyTorch (~1-2 GB). Model weights download on first
use from dl.fbaipublicfiles.com (Demucs), cloud.cp.jku.at (Beat This!) and
openaipublic.azureedge.net (Whisper; "small" model ~460 MB, set TABAND_WHISPER_MODEL
to tiny/base/medium/large-v3-turbo to trade speed for accuracy).
"""

import argparse
import subprocess
import sys


def pip(*args):
    cmd = [sys.executable, "-m", "pip", "install", *args]
    print("+", " ".join(cmd))
    subprocess.check_call(cmd)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-demucs", action="store_true", help="skip Demucs (and PyTorch unless Beat This! needs it)")
    ap.add_argument("--no-beat-this", action="store_true")
    ap.add_argument("--no-basic-pitch", action="store_true")
    ap.add_argument("--no-tuttut", action="store_true")
    ap.add_argument("--no-whisper", action="store_true", help="skip automatic lyrics")
    args = ap.parse_args()

    if not args.no_demucs:
        pip("demucs")
    if not args.no_beat_this:
        pip("beat-this", "einops", "rotary-embedding-torch", "soxr", "tqdm")
    if not args.no_basic_pitch:
        # basic-pitch 0.4 pins TensorFlow < 2.15.1, which has no wheels for recent
        # Pythons. Its bundled ONNX model works with onnxruntime, so install that way.
        pip("onnxruntime", "pretty_midi", "mir_eval", "scikit-learn", "resampy>=0.4.3")
        pip("--no-deps", "basic-pitch")
    if not args.no_tuttut:
        # tuttut's only extra dependency (eel) is for its own GUI, which TaBand does not use
        pip("pretty_midi")
        pip("--no-deps", "tuttut")
    if not args.no_whisper:
        pip("openai-whisper")
    print("\nDone. Restart TaBand; the home screen lists the engines it found.")


if __name__ == "__main__":
    main()
