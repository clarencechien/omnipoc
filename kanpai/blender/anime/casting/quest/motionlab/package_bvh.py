"""Bundle verified animation channels, the case transform and provenance."""

import argparse
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from apply_take import load
from motion_guide import CAST, source, HERE


def package(work, rgb, dest):
    folder = work / "bvh"
    check = folder / "blender-check.json"
    expected = {shot + "-" + who for shot in CAST for who in CAST[shot]}
    result = json.loads(check.read_text())
    if (
        result.keys() != expected
        or max(r["max_position_difference_mm"] for r in result.values()) >= 0.01
    ):
        raise ValueError("Require six BVH reimport checks")
    t = load(source(work, "23", "Lead"), work)
    case = dict(
        fps=25, units="metres", up="Z", frame_start=1, world_matrices=t.case.round(9).tolist()
    )
    with ZipFile(dest, "x", compression=ZIP_DEFLATED, compresslevel=8) as z:
        z.write(HERE / "bvh-notes.md", "README.md")
        z.write(rgb / "LICENSE", "LICENSE-RGB-MoCap.txt")
        z.write(HERE.parents[2] / "stitch/LICENSE-Ultraleap.txt", "LICENSE-Apache-2.0.txt")
        z.write(check, check.name)
        z.writestr("23-case.json", json.dumps(case, allow_nan=False))
        for key in sorted(expected):
            path = folder / (key + ".bvh")
            z.write(path, path.name)
    with ZipFile(dest) as z:
        if z.testzip() is not None or len(z.namelist()) != 11:
            raise ValueError("Incomplete archive")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("rgb_source", type=Path)
    p.add_argument("target", type=Path)
    a = p.parse_args()
    package(a.work, a.rgb_source, a.target)
