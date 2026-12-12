"""Run with:  python -m pytest tests   (or: python tests/test_core.py)"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.tabformat import parse_tab, to_text, build_tab  # noqa: E402
from app.transcribe import _assign_frets  # noqa: E402
from app.tabformat import BASS_TUNING, GUITAR_TUNING  # noqa: E402

TABS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tabs")


def test_roundtrip_bundled_tabs():
    for name in os.listdir(TABS):
        tab = parse_tab(open(os.path.join(TABS, name), encoding="utf-8").read())
        assert tab["total_steps"] > 0
        again = parse_tab(to_text(tab))
        assert again["total_steps"] == tab["total_steps"]
        assert [t["cells"] for t in again["tracks"]] == [t["cells"] for t in tab["tracks"]]


def test_repeat_and_odd_meter():
    tab = parse_tab(open(os.path.join(TABS, "repeat_and_time_signatures.tab"), encoding="utf-8").read())
    assert tab["measure_starts"] == [0, 16, 32, 48]
    assert tab["total_steps"] == 68


def test_guitar_high_e_detected():
    tab = parse_tab("E|--0--|\nB|-1---|\nG|2----|\nD|-----|\nA|----3|\nE|-----|")
    assert tab["kind"] == "guitar"
    assert [t["name"] for t in tab["tracks"]] == ["e", "B", "G", "D", "A", "E"]


def test_multi_digit_fret_and_slap():
    tab = parse_tab("G|12--5s--|\nD|--------|\nA|--------|\nE|--------|")
    assert tab["tracks"][0]["cells"][:5] == ["12", None, None, None, "5s"]


def test_build_tab_skips_overlaps():
    tab = build_tab("bass", [(0, "A", 12), (1, "A", 3), (4, "E", 0)], 16)
    cells = {t["name"]: t["cells"] for t in tab["tracks"]}
    assert cells["A"][0] == "12" and cells["A"][1] is None
    assert cells["E"][4] == "0"


def test_fret_assignment_pitches():
    notes = [(0, 28), (4, 33), (8, 40), (12, 55)]
    for tuning, max_fret in ((BASS_TUNING, 24), (GUITAR_TUNING, 22)):
        for step, string, fret in _assign_frets(notes, tuning, max_fret):
            pitch = dict(notes)[step]
            low = min(tuning.values())
            while pitch < low:
                pitch += 12
            assert tuning[string] + fret == pitch and 0 <= fret <= max_fret


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            v()
            print("ok", k)


def test_chords_from_triads():
    try:
        import librosa  # noqa: F401  (app dependency; skip in bare environments)
    except ImportError:
        return
    import numpy as np

    from app.chords import detect

    sr, bpm = 22050, 120
    step = 60 / bpm / 4
    progression = [("C", [60, 64, 67]), ("Am", [57, 60, 64]), ("F", [53, 57, 60]), ("G", [55, 59, 62])]
    bar = int(16 * step * sr)
    t = np.arange(bar) / sr
    y = np.concatenate([
        sum(np.sin(2 * np.pi * 440 * 2 ** ((m - 69) / 12) * t) for m in notes) * 0.2
        for _, notes in progression
    ]).astype(np.float32)
    steps = [round(i * step, 4) for i in range(16 * len(progression))]
    names = [c["name"] for c in detect(y, sr, steps)]
    assert names == [name for name, _ in progression]


def test_lyrics_syllables_and_order():
    from app.lyrics import place_in_order, syllables

    assert syllables("사랑해") == ["사", "랑", "해"]
    assert syllables("밤에,") == ["밤", "에,"]
    assert syllables("beau-ti-ful") == ["beau-", "ti-", "ful"]
    assert syllables("hello") == ["hello"]
    items = place_in_order("사랑 _ 해 my love", [0, 4, 8, 12, 16, 20])
    assert [(i["step"], i["text"]) for i in items] == [(0, "사"), (4, "랑"), (12, "해"), (16, "my"), (20, "love")]


def test_lyrics_retime_keeps_recognised_timing():
    from app.lyrics import place_timed, retime

    steps = [i * 0.125 for i in range(200)]  # 8 steps per second
    auto = [{"start": 1.0, "end": 1.4, "text": "Hello"}, {"start": 1.5, "end": 2.0, "text": "world"}]
    onsets = [8, 12, 16, 40, 44, 48]
    words = retime("Hello world 사랑해", auto)
    assert words[0]["start"] == 1.0 and words[2].get("seq")
    items = place_timed(words, onsets, steps)
    assert [(i["step"], i["text"]) for i in items] == [(8, "Hello"), (12, "world"), (16, "사"), (40, "랑"), (44, "해")]
