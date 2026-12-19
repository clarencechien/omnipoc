"""Frame-accurate cut list. Keep data/shots_v2.json as the storyboard."""

from pathlib import Path
import json

DATA = Path(__file__).resolve().parents[2] / "data" / "shots_v2.json"


def cuts(fps=25):
    shots = json.loads(DATA.read_text(encoding="utf8"))
    assert [s["id"] for s in shots] == list(range(1, 31))
    # edit_v2_1080.py retimed the opening and splits the last three shots.
    ends = {1: 9.5, 2: 15.5}
    parts = {
        28: [("11", 5.1), ("12", 4.7), ("13", 4.2), ("28", 6.5)],
        29: [("29", 6), ("alley", 2.4)],
        30: [("exit", 3), ("walk", 6), ("alley", 3.2)],
    }
    start = 0
    for s in shots:
        n = s["id"]
        end = ends.get(n, s["end"])
        seq = parts.get(n, [(f"{n:02}", end - start)])
        for j, (stage, seconds) in enumerate(seq):
            name = f"{n:02}" + (chr(97 + j) if len(seq) > 1 else "")
            stop = round(start + seconds, 2)
            # Round absolute boundaries, never individual clip durations.
            first = (round(start * 100) * fps + 50) // 100
            last = (round(stop * 100) * fps + 50) // 100
            yield dict(
                cut=name,
                stage=stage,
                start=start,
                end=stop,
                first=first + 1,
                last=last,
                frames=last - first,
                desc=s["desc"],
            )
            start = stop
        assert start == end
    assert start == 197.6
