"""Collate measurements from the final animation and all exposed fibres."""

import json, sys
from pathlib import Path
import numpy as np

D = Path(__file__).resolve().parent
sys.path[:0] = [str(D.parent / "ensemble")]
from beats import BOUNDS


def summarize(root, out):
    report = {}
    for cut, (a, b) in BOUNDS.items():
        cloth = json.loads((root / (cut + ".json")).read_text())
        joints = json.loads((root / (cut + "-joints.json")).read_text())
        assert not joints["face"]["jaw_hits"] and joints["shoulder_seams_mm"] < 0.01
        assert joints["active_armature_modifiers"] == 8 * joints["face"]["cast"]
        for name, side in joints["sides"].items():
            assert side["join_mm"] < 0.01 and max(side["length_range_mm"]) < 0.02, (cut, name, side)
            assert side["degrees"]["elbow"][1] < 155 and side["degrees"]["knee"][1] < 135
            assert side["degrees"].get("palm_axis", [0, 0])[1] < 50
        info = {}
        for f in range(1, b - a + 1):
            values = json.loads((root / "frames" / cut / f"{f:04}.json").read_text())
            assert len(values) == joints["face"]["cast"]
            for name, (count, hits) in values.items():
                record = info.setdefault(name, dict(count=count, iterations=[0] * 3))
                assert count == record["count"] and sum(hits) > 0
                record["iterations"] = [x + y for x, y in zip(record["iterations"], hits)]
        report[cut] = dict(frames=b - a, rig=joints, cloth=cloth, fibers=info)
    out.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    summarize(*map(Path, sys.argv[1:]))
