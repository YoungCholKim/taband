"""Read and write TaBand ASCII tabs as a structured grid.

One character column = one 16th-note step. A multi-digit fret such as ``12``
starts on its step and swallows the following column(s), exactly like the
original CLI parser (``tab_parser.py``) expects.

The structured form, used by the web player, is::

    {
      "kind": "bass" | "guitar" | "drums" | "mixed",
      "total_steps": int,
      "measure_starts": [0, 16, 32, ...],
      "tracks": [{"name": "G", "type": "string", "cells": ["3", None, ...]}, ...]
    }
"""

import re

BASS_STRINGS = ["G", "D", "A", "E"]               # high -> low
GUITAR_STRINGS = ["e", "B", "G", "D", "A", "E"]   # high -> low
DRUM_ORDER = ["CC", "RC", "HH", "T1", "T2", "SD", "T3", "FT", "BD"]

# MIDI pitches of the open strings
BASS_TUNING = {"G": 43, "D": 38, "A": 33, "E": 28}
GUITAR_TUNING = {"e": 64, "B": 59, "G": 55, "D": 50, "A": 45, "E": 40}

STRING_NAMES = {"e", "B", "G", "D", "A", "E"}
DRUM_HIT_CHARS = set("xXoOfgbd#")

_LINE_RE = re.compile(r"^([A-Za-z0-9_ ]{1,8})\|(.*?)\|?(?:\s*\(?[xX\*](\d+)\)?)?\s*$")


def _split_measures(pattern):
    """Return (flat_pattern, measure_lengths)."""
    parts = pattern.split("|")
    parts = [p for p in parts if p != ""] or [""]
    return "".join(parts), [len(p) for p in parts]


def _string_cells(pattern):
    cells = []
    i = 0
    while i < len(pattern):
        ch = pattern[i]
        if ch.isdigit():
            j = i + 1
            while j < len(pattern) and (pattern[j].isdigit() or pattern[j] in "sShpb/\\~"):
                # keep two-digit frets and a technique suffix (5s, 7h, ...)
                if not pattern[j].isdigit() and j > i + 2:
                    break
                j += 1
            token = pattern[i:j]
            cells.append(token)
            cells.extend([None] * (j - i - 1))
            i = j
        else:
            cells.append(None)
            i += 1
    return cells


def _drum_cells(pattern):
    return [ch if ch in DRUM_HIT_CHARS else None for ch in pattern]


def parse_tab(text):
    """Parse tab text into the structured dict described in the module docstring."""
    tracks = {}
    order = []
    measure_starts = []
    system_offset = 0
    system_first = None
    system_len = 0

    def close_system():
        nonlocal system_offset, system_first, system_len
        system_offset += system_len
        system_first = None
        system_len = 0

    # Pre-pass: (name, match) per line, None for blank lines. Guitar tabs often
    # label the high string "E" too; an "E" directly followed by "B" is high e.
    rows = []
    for raw in text.splitlines():
        if not raw.strip():
            rows.append(None)
            continue
        m = _LINE_RE.match(raw.strip())
        if m:
            raw_name = m.group(1).strip()
            rows.append([raw_name if raw_name in STRING_NAMES else raw_name.upper(), m])
    named = [r for r in rows if r is not None]
    for a, b in zip(named, named[1:]):
        if a[0] == "E" and b[0] == "B":
            a[0] = "e"

    for row in rows:
        if row is None:
            if system_first is not None:
                close_system()
            continue
        name, m = row
        mult = int(m.group(3)) if m.group(3) else 1
        flat, lengths = _split_measures(m.group(2))
        flat *= mult
        lengths = lengths * mult

        # A repeated track name inside the same system starts a new system.
        if system_first is not None and name in tracks and len(tracks[name]["cells"]) >= system_offset + system_len:
            close_system()

        if system_first is None:
            system_first = name
            system_len = len(flat)
            pos = system_offset
            for ln in lengths:
                measure_starts.append(pos)
                pos += ln

        if name not in tracks:
            kind = "string" if name in STRING_NAMES else "drum"
            tracks[name] = {"name": name, "type": kind, "cells": []}
            order.append(name)
        cells = _string_cells(flat) if tracks[name]["type"] == "string" else _drum_cells(flat)
        track_cells = tracks[name]["cells"]
        if len(track_cells) < system_offset:
            track_cells.extend([None] * (system_offset - len(track_cells)))
        track_cells.extend(cells)
        system_len = max(system_len, len(cells))

    if system_first is not None:
        close_system()

    total = max((len(t["cells"]) for t in tracks.values()), default=0)
    for t in tracks.values():
        t["cells"].extend([None] * (total - len(t["cells"])))

    string_names = [n for n in order if tracks[n]["type"] == "string"]
    drum_names = [n for n in order if tracks[n]["type"] == "drum"]
    if string_names and drum_names:
        kind = "mixed"
    elif drum_names:
        kind = "drums"
    elif "e" in string_names or "B" in string_names or len(string_names) > 4:
        kind = "guitar"
    else:
        kind = "bass"

    measure_starts = sorted(set(s for s in measure_starts if s < total)) or [0]
    return {
        "kind": kind,
        "total_steps": total,
        "measure_starts": measure_starts,
        "tracks": [tracks[n] for n in order],
    }


def build_tab(kind, events, total_steps, steps_per_measure=16, measure_starts=None):
    """Build the structured tab from transcribed events.

    ``events`` for string instruments: list of (step, string_name, fret)
    ``events`` for drums: list of (step, track_name, char)
    ``measure_starts``: bar lines from detected downbeats; default every 16 steps.
    """
    if kind == "bass":
        names = BASS_STRINGS
    elif kind == "guitar":
        names = GUITAR_STRINGS
    else:
        used = {e[1] for e in events}
        names = [n for n in DRUM_ORDER if n in used] or ["HH", "SD", "BD"]

    total = max(total_steps, 1)
    if measure_starts:
        measure_starts = sorted({int(m) for m in measure_starts if 0 <= m < total} | {0})
    else:
        total = ((total + steps_per_measure - 1) // steps_per_measure) * steps_per_measure
        measure_starts = list(range(0, total, steps_per_measure))
    grid = {n: [None] * total for n in names}
    busy_until = {n: 0 for n in names}
    for step, name, val in sorted(events):
        if name not in grid or not 0 <= step < total or step < busy_until[name]:
            continue
        token = str(val)
        grid[name][step] = token
        busy_until[name] = step + len(token)
    tracks = [{"name": n, "type": "drum" if kind == "drums" else "string", "cells": grid[n]} for n in names]
    return {
        "kind": kind,
        "total_steps": total,
        "measure_starts": measure_starts,
        "tracks": tracks,
    }


def to_text(tab, measures_per_line=4, steps_per_measure=16):
    """Render the structured tab back to ASCII text (compatible with the CLI player for bass/drums)."""
    total = tab["total_steps"]
    starts = tab.get("measure_starts") or list(range(0, total, steps_per_measure))
    bounds = starts + [total]
    measures = [(bounds[i], bounds[i + 1]) for i in range(len(starts)) if bounds[i + 1] > bounds[i]]
    width = max((len(t["name"]) for t in tab["tracks"]), default=1)
    out = []
    for li in range(0, len(measures), measures_per_line):
        chunk = measures[li:li + measures_per_line]
        for t in tab["tracks"]:
            cells = t["cells"]
            row = []
            for a, b in chunk:
                seg = []
                skip = 0
                for s in range(a, b):
                    if skip:
                        skip -= 1
                        continue
                    c = cells[s]
                    if c is None:
                        seg.append("-")
                    else:
                        seg.append(c)
                        skip = len(c) - 1
                row.append("".join(seg))
            out.append(t["name"].ljust(width) + "|" + "|".join(row) + "|")
        out.append("")
    return "\n".join(out).rstrip() + "\n"
