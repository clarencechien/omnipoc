"""Bake the full 28d toast and inspect the six moving facial meshes on CPU.

Run with Blender in background mode, passing WORK REPORT.json [WHO ...] after --.
The checks cover facial rings, corneal lights and rigid optics, not the groom,
body or hand props. All geometric measurements are in skull-local space.
"""

import json
from pathlib import Path
import sys

D = Path(__file__).resolve().parent
sys.path[:0] = list(map(str, (D, D.parent, D.parents[1])))

from actor import Actor
from character import CharacterHead
from inspect_reaction import measure
from studio import clear
from toast_acting import acting
from xr_acting import CUTS


def inspect(work, who):
    scene = clear()
    take = acting(work, who)
    if (take.who, take.shot, take.F, take.output) != (who, "28d", 146, 146):
        raise ValueError(f"Unexpected take for {who}")
    scene.frame_end = take.F
    actor = Actor(who, detail=1, shot="28d").setup(parts=("face",), head_type=CharacterHead)
    return measure(scene, actor, take, 1, take.F, world=False, full_check=True)


def validate(who, row):
    assert row["eyes_tested"] == 292, who
    assert all(row["eyes_closed_by_side"].values()), (who, "missing closed eye")
    assert all(row["eyes_open_by_side"].values()), (who, "missing open eye")
    assert row["max_seam_mm"] < 0.001, (who, row["max_seam_at"])
    assert row["min_open_pupil_clearance_mm"] > 0, (who, row["min_clearance_at"])
    assert row["relaxed_lip_gap_mm"] is not None, (who, "missing relaxed jaw")
    assert row["relaxed_lip_gap_mm"] < 0.4, (who, row["max_relaxed_gap_at"])
    assert row["glasses_tests"] == (730 if who in ("Lead", "Senior") else 0), who
    assert not row["glasses"] and not row["lid_or_lip_issues"], who


def main():
    work, dest, *names = sys.argv[sys.argv.index("--") + 1 :]
    report = {}
    for who in names or CUTS:
        report[who] = inspect(Path(work), who)
        print("VALIDATE", who, report[who], flush=True)
    # Leave all six diagnostics available if a frame needs another fitting.
    path = Path(dest)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    for who, row in report.items():
        validate(who, row)


if __name__ == "__main__":
    main()
