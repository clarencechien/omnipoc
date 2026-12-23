"""Bundle verified animation channels, the case transform and provenance."""

import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from apply_take import load, source_digest
from motion_guide import CAST, source, HERE


def package(work, rgb, dest):
    folder = work / "bvh"
    check = folder / "blender-check.json"
    expected = {shot + "-" + who for shot in CAST for who in CAST[shot]}
    result = json.loads(check.read_text())
    if result.keys() != expected:
        raise ValueError("Require six BVH reimport checks")
    t = None
    for key in sorted(expected):
        path = folder / (key + ".bvh")
        take = load(source(work, *key.split("-")), work)
        row = result[key]
        if (
            not all(
                0 <= row[field] < 0.01
                for field in (
                    "max_position_difference_mm",
                    "max_rotation_difference_deg",
                    "max_wrist_rotation_difference_deg",
                    "max_fingertip_difference_mm",
                )
            )
            or row["take"] != source_digest(take)
            or row["sha256"] != hashlib.sha256(path.read_bytes()).hexdigest()
        ):
            raise ValueError(f"Recheck the file and motion for {key}")
        if key == "23-Lead":
            t = take
    case = dict(
        fps=25, units="metres", up="Z", frame_start=1, world_matrices=t.case.round(9).tolist()
    )
    notes = (HERE / "bvh-notes.md").read_text()
    layers = work / "motion-layers.json"
    if layers.exists():
        records = json.loads(layers.read_text())["takes"]
        if records.keys() != expected or any(
            records[k]["take"] != result[k]["take"] for k in expected
        ):
            raise ValueError("These are not the motions in the layered walk study")
        notes = notes.replace("走路試演", "走路試演　分層版", 1)
        notes = notes.replace(
            "## 匯入",
            "分層版保留 MotionBricks 混合版的上半身，骨盆與腿用收步和 IK 校正。只平滑放鬆的手腕。提包抓點和揮手角度維持原樣。六段都用這套處理，包含第 23 鏡的備選動作。\n\n## 匯入",
        )
    with ZipFile(dest, "x", compression=ZIP_DEFLATED, compresslevel=8) as z:
        z.writestr("README.md", notes)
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
