"""Build a standalone viewer for the actual arm cross-sections, in millimetres."""

import argparse
import json
from pathlib import Path

import numpy as np


def area(poly):
    p = np.array(poly, dtype=float)
    if p.ndim != 2 or p.shape[0] < 3 or p.shape[1] != 2 or not np.isfinite(p).all():
        raise ValueError("Invalid contour")
    x, y = p.T
    return abs(x @ np.roll(y, 1) - y @ np.roll(x, 1)) * 0.5


def load(folder):
    def read(name):
        return json.loads((folder / name).read_text())

    lab = read("gnm-arms.json")
    test = read("kanpai-twist.json")
    loops = read("wrist-loops.json")
    if not (len(loops) == 6 and set(loops) == set(lab["characters"]) == set(test["skin"])):
        raise ValueError("Mismatched cast")
    if test["fractions_from_elbow"] != [0.90, 0.95, 1.0]:
        raise ValueError("Unexpected samples")
    for key, record in test["skin"].items():
        for side in ("L", "R"):
            case = record[side]
            if (
                lab["isolated_template_forearm_roll"][side]["test_roll_deg"][1]
                != case["test_roll_deg"]
            ):
                raise ValueError("Angle mismatch")
            family = loops[key][side]
            rest = np.array([area(poly) for poly in family["rest"]])
            if not np.allclose(rest, case["neutral_mm2"], atol=0.08, rtol=0):
                raise ValueError("Wrong rest curve")
            for name, cells in case["retained_area_pct"].items():
                measured = np.array([area(poly) for poly in family[name]]) / rest * 100
                if not np.allclose(measured, cells, atol=0.014, rtol=0):
                    raise ValueError("Review and skinning test disagree")
    return dict(lab=lab, results=test["skin"], loops=loops)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("work", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = load(args.work)
    page = Path(__file__).with_suffix(".template").read_text()
    serialized = json.dumps(data, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
    args.output.write_text(page.replace("__SERIES__", serialized))
    print(args.output, args.output.stat().st_size)
