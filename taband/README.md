# TaBand - Play along with the band, minus your part

[English](README.md) | [한국어](README.ko.md)

**Give it an MP3 → it splits the song into instruments → mutes the one you play and plays the rest → shows your part as tab.**
Runs in a web browser, on phones (PWA) and on the desktop (native window). The original ASCII tab CLI player (`main.py`) is still included.

## Play-along app (web · mobile · desktop)

### Features
- **Stem separation** with [Demucs](https://github.com/facebookresearch/demucs) when installed: drums / bass / guitar / piano / vocals / other. Without it a built-in splitter is used (drums / bass / rest, rough).
- **Mute your part**: plays everything except the instrument you pick. The "My part" slider can blend the original part back in as a guide, and one tap switches between **Band only / Original / My part only** — the last one to check what your part should sound like.
- **Automatic tab**: guitar (6-string), bass (4-string), drum and vocal-melody tabs on a 16th-note grid that follows the detected beat; a cursor tracks playback.
- **Vocals: melody + lyrics instead of tab**: the sung melody is shown on a staff with the lyrics under the notes; the syllable being sung lights up. Lyrics are recognised automatically (Whisper; each sung phrase in its own language, so Korean verses with an English hook work) or typed in — corrected words keep the recognised timing, new ones go onto the following notes.
- **Chord symbols** (C, Am, G7 …) above the tab for every part, detected from the harmonic stems.
- **Standard notation**: tick *Notation* to show a staff above the tab, note for note in the same columns (rendered with [VexFlow](https://github.com/vexflow/vexflow), MIT, bundled for offline use).
- **Practice tools**: speed 50–125% (pitch preserved), A–B loop, click the tab to seek, auto-scroll, switch parts while playing.
- **Bring your own tab**: auto transcription is approximate — paste or load your own tab and nudge the sync with ◀ ▶. Download any tab as a `.tab` file.
- **Record yourself**: ● Record plays the band and records you through the microphone; stopping saves the take with the song. Listen to or download it *with the band* or *you only* (saved as MP3 when ffmpeg is installed).
- Korean / English UI, light / dark mode switch (follows the system until you pick one), phone layout.

### Install
Python 3.9+ and [ffmpeg](https://ffmpeg.org/) (for non-MP3 formats and Demucs), then:

```bash
pip install -r requirements-web.txt   # core (FastAPI, librosa, ...)
python install_engines.py             # recommended: open-source AI engines (pulls PyTorch, 1-2 GB)
pip install pywebview                 # optional: native desktop window
```

### Open-source transcription engines
`python install_engines.py` installs these; each falls back to a built-in method when missing.

| Engine | Job | Licence | Fallback |
|---|---|---|---|
| [Demucs](https://github.com/facebookresearch/demucs) | stem separation (6 stems) | MIT | built-in splitter (3 stems) |
| [Beat This!](https://github.com/CPJKU/beat_this) | beats + downbeats → real bar lines, 3/4 and 6/8 | MIT | librosa (assumes 4/4) |
| [Basic Pitch](https://github.com/spotify/basic-pitch) | polyphonic notes (guitar/keys chords) | Apache-2.0 | pYIN (single notes) |
| [tuttut](https://github.com/natecdr/tuttut) | playable string/fret choice (HMM) | MIT | built-in hand-position search |
| [Whisper](https://github.com/openai/whisper) | lyrics from the vocal stem, word timing → notes | MIT | type the lyrics yourself |

Lyrics settings: `TABAND_WHISPER_MODEL` (default `small`; `medium` or `large-v3-turbo` are more accurate on singing but slower), `TABAND_WHISPER_LANG` (e.g. `ko`) to force one language. The lyrics window can also re-run recognition with a chosen language. On NVIDIA GPUs, Whisper's faster word-timing kernels need the Python headers (`sudo apt install python3-dev`, or `python3.12-dev` to match your Python); without them TaBand quietly uses the CPU path for that step.

Chords use a built-in chroma-template + HMM recogniser (no extra download).

Bass uses pYIN because it beat Basic Pitch on single-note lines in our tests. Drums use the built-in band-onset detector; the public ADTOF drum model was left out because it has no stated licence.

### Run
| Where | Command | Notes |
|---|---|---|
| Desktop | `python desktop.py` (Windows: `run_desktop.bat`) | Native window; falls back to the browser without pywebview. |
| Web browser | `python serve.py --open` (Windows: `run_web.bat`, macOS/Linux: `./run_web.sh`) | http://127.0.0.1:8000 |
| Phone / tablet | `python serve.py --lan` on your PC | Open the printed `http://192.168.x.x:8000` on a phone on the same Wi-Fi |
| Server | `docker build --build-arg WITH_AI=1 -t taband . && docker run -p 8000:8000 -v taband-data:/data taband` | Put it behind an HTTPS reverse proxy to use it anywhere |

**Install on a phone like an app**: open the HTTPS address (or localhost) and choose "Add to Home Screen" (Android Chrome, iOS Safari). Separation is heavy, so it runs on the PC/server; the phone plays audio and shows the tab.

### How to use
1. Drop an MP3, choose the instrument you play, press **Separate & make tab**.
2. When processing finishes the player opens. Press ▶: the band plays without your instrument and a cursor moves over the tab.
3. Switch parts any time with the instrument buttons (separation runs only once).
4. If the tab is off, use **Use my tab / edit** to paste your own.
5. Press **● Record** to record a take; replay or download it from **Takes**. Headphones keep the band out of the mic.

Keys: `Space` play/pause, `←`/`→` ±5 s, `L` A–B loop.

### Notes / limits
- Auto transcription is a practice draft: fairly accurate for single-note lines such as bass, rough for guitar chords and drums.
- Bar lines come from Beat This!'s detected downbeats when installed; otherwise they are guessed from the song's first entry and low-end accents (assuming 4/4). Shift your own tab's start if needed.
- Uploads and stems are stored in `data/jobs/` (change with `TABAND_DATA`). Use copyrighted recordings for personal practice only.
- Browsers only allow microphone recording on HTTPS or `localhost`; from other devices use an HTTPS address (e.g. `tailscale serve`). Input latency can make you sound a few tens of ms late in the *with band* file.
- Environment variables: `TABAND_DEMUCS_MODEL` (default `htdemucs_6s`), `TABAND_DEVICE` (`cpu`/`cuda`/`mps`), `TABAND_MAX_UPLOAD_MB` (default 1024, 0 = no limit; also `--max-upload-mb` on `serve.py`/`desktop.py`).

---

## Classic CLI tab player (ASCII Drum & Bass Tab Player)

A Python-based CLI application that reads raw ASCII text tabs and perfectly plays them back using low-latency audio. Synthesizes concurrent drum and 4-string bass guitar tracks dynamically with full support for precise tempo control, repeat multipliers, and custom sample kits.

### Features
- **Concurrent Drum & Bass Synthesis**: Plays back multi-track ASCII tabs simultaneously.
- **Auto-Generated Instruments**: Synthesizes 100 actual bass pitches (4 strings x 25 frets) and default drum sounds on the fly if you don't have samples.
- **Complex Tab Parsing**: Supports chaining multiple horizontal measures (`|...|...|`), custom time signatures (like 5/4), and repeat multipliers (e.g. `x4`).
- **Slap Bass Support**: Distinguishes normal bass notes from slap notes (using the `s` suffix).
- **Interactive Menu**: Easily select target `.tab` files, BPM, and Drum/Bass mixing volumes.
- **Custom Drum Kit Auto-Standardization**: Automatically parses and standardizes downloaded third-party sample packs.

### Installation

1. **Prerequisites**: Ensure you have Python 3.9+ installed.
2. **Install Requirements**:
   ```bash
   pip install -r requirements.txt
   ```
   *(Only `pygame` is required for low-latency multi-channel audio synthesis).*

### Usage

Simply run the provided batch script or the Python main file:

```bash
python main.py
# or Windows
run_player.bat
```

The application will launch an interactive menu prompting you to:
1. Select a loaded `.tab` file from the `tabs/` directory.
2. Select an active Drum Kit.
3. Set your target BPM.
4. Set the audio mix between Drums and Bass.

### Writing Tabs

Tabs are placed inside the `tabs/` directory. The parser evaluates the horizontal text alignment, so spaces padding fret numbers maintain strict 16th-note timing.

#### Drum Tracks
Common supported abbreviations: `HH` (Hi-Hat), `SD` (Snare Drum), `BD` (Bass Drum), `CC` (Crash), `RC` (Ride), `T1/2/3` (Toms).
- `x` or `o`: Standard hit
- `-`: Rest

Note: On Hi-Hat tracks (`HH`), an `o` is automatically parsed as an Open Hi-Hat.

#### Bass Tracks
Supported strings: `G`, `D`, `A`, `E`.
- `0`-`24`: Fret number to generate exact pitch.
- `s`: Appended to a fret (e.g., `5s`) toggles slap bass tone.

#### Structure
Use `|` to separate measures, and append `xN` to the end of a line to repeat it `N` times.

**Example `tabs/my_song.tab`**:
```text
CC|X---------------|----------------|
HH|x-x-x-x-x-x-x-x-|x-x-x-x-x-x-x-x-| x2
SD|----o-------o---|----o--o-o-oooo-|
BD|o-------o-------|o-------o-------|
G |----------------|----------------|
D |----------------|----------------|
A |----------------|7-7-7-7-7-7-7-7-|
E |0-0-0-0-0-0-0-0-|----------------|
```

### Using Third-Party Drum Kits

You can use downloaded acoustic/electronic sample packs instead of the synthesized defaults.
Due to licensing, these are not included in the repository.

1. Download a drum kit sample pack (containing `.wav` one-shots).
2. Create a folder named `Drum Kits` in the project root if it doesn't exist.
3. Extract your downloaded kit into its own folder (e.g., `Drum Kits / My Rock Kit /`).
4. Run the cleanup utility:
   ```bash
   python prepare_kits.py
   ```
   *This tool will scan your custom folder, automatically identify which sample is the kick, snare, open hi-hat, etc., rename them systematically (`kick.wav`, `snare.wav`), and delete redundant files.*
5. Run `main.py`. Your new kit will automatically appear in the Interactive Menu!
