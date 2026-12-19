"""Measure penetration in eight representative final poses. No rendering required."""

import sys, json, ctypes as C
from pathlib import Path
import bpy, numpy as np
from mathutils.bvhtree import BVHTree

D = Path(__file__).resolve().parent
sys.path[:0] = [
    str(D),
    str(D.parent / "hero"),
    str(D.parent / "reel"),
    str(D.parent / "ensemble"),
    str(D.parent),
]
from fibers import Groom
from verify import coords, xyz
from beats import BOUNDS


def survey(root, cut, frames):
    bpy.ops.wm.open_mainfile(filepath=str(source / "shots" / (cut + ".blend")), load_ui=False)
    s = bpy.context.scene
    lib = C.CDLL(str((root / "contact.so").resolve()))
    g = Groom(s.objects["Combed Lead"], lib, 6)
    layers = [o for o in s.objects if "under" in o]
    for o in layers:
        o.hide_set(False)
    result = {}
    for f in frames:
        a, b = BOUNDS[cut]
        s.frame_set(1 + round((f - 1) * s.frame_end / (b - a)))
        dg = bpy.context.evaluated_depsgraph_get()
        record = {}
        g.set(dg, s.frame_current, record)
        count = {}
        for o in layers:
            cloth = s.objects[o["under"]]

            def bvh(o):
                return BVHTree.FromPolygons(
                    xyz(o, coords(o, dg)), [p.vertices[:] for p in o.data.polygons]
                )

            count[cloth.name] = len(bvh(o).overlap(bvh(cloth)))
        record["lining_face_pairs"] = count
        result[f] = record
        print(
            "PROBE",
            cut,
            f,
            record["before"][:2],
            record["after"][:2],
            sum(count.values()),
            flush=True,
        )
    return result


if __name__ == "__main__":
    work = Path(sys.argv[sys.argv.index("--") + 1])
    source = (
        Path(sys.argv[sys.argv.index("--") + 2]) if len(sys.argv) > sys.argv.index("--") + 2 else D
    )
    data = {
        cut: survey(work, cut, frames)
        for cut, frames in {
            "11": [13, 54],
            "19": [35, 64],
            "28d": [64, 83],
            "30b": [105, 129],
        }.items()
    }
    (work / "residual.json").write_text(json.dumps(data, indent=2) + "\n")
