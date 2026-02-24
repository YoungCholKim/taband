# TaBand - ASCII Drum & Bass Tab Player for Guitarists

[English](README.md) | [한국어](README.ko.md)

A Python-based CLI application that reads raw ASCII text tabs and perfectly plays them back using low-latency audio. Synthesizes concurrent drum and 4-string bass guitar tracks dynamically with full support for precise tempo control, repeat multipliers, and custom sample kits.

## Features
- **Concurrent Drum & Bass Synthesis**: Plays back multi-track ASCII tabs simultaneously.
- **Auto-Generated Instruments**: Synthesizes 100 actual bass pitches (4 strings x 25 frets) and default drum sounds on the fly if you don't have samples.
- **Complex Tab Parsing**: Supports chaining multiple horizontal measures (`|...|...|`), custom time signatures (like 5/4), and repeat multipliers (e.g. `x4`).
- **Slap Bass Support**: Distinguishes normal bass notes from slap notes (using the `s` suffix).
- **Interactive Menu**: Easily select target `.tab` files, BPM, and Drum/Bass mixing volumes.
- **Custom Drum Kit Auto-Standardization**: Automatically parses and standardizes downloaded third-party sample packs.

## Installation

1. **Prerequisites**: Ensure you have Python 3.9+ installed.
2. **Install Requirements**:
   ```bash
   pip install -r requirements.txt
   ```
   *(Only `pygame` is required for low-latency multi-channel audio synthesis).*

## Usage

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

## Writing Tabs

Tabs are placed inside the `tabs/` directory. The parser evaluates the horizontal text alignment, so spaces padding fret numbers maintain strict 16th-note timing.

### Drum Tracks
Common supported abbreviations: `HH` (Hi-Hat), `SD` (Snare Drum), `BD` (Bass Drum), `CC` (Crash), `RC` (Ride), `T1/2/3` (Toms).
- `x` or `o`: Standard hit
- `-`: Rest

Note: On Hi-Hat tracks (`HH`), an `o` is automatically parsed as an Open Hi-Hat.

### Bass Tracks
Supported strings: `G`, `D`, `A`, `E`.
- `0`-`24`: Fret number to generate exact pitch.
- `s`: Appended to a fret (e.g., `5s`) toggles slap bass tone.

### Structure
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

## Using Third-Party Drum Kits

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
