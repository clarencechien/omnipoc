"""Measure both visible costume seams and every lining in the original poses."""

import bpy, numpy as np, sys, json
from mathutils.bvhtree import BVHTree
from pathlib import Path

D = Path(__file__).resolve().parent
sys.path[:0] = [str(D.parent / "reel"), str(D.parent / "ensemble"), str(D.parent)]
from verify import xyz, coords
from beats import BOUNDS


def probe(s, frames):
    layers = [o for o in s.objects if "under" in o]
    pairs = [(o, s.objects[o["under"]]) for o in layers]
    faces = {}
    for pair in pairs:
        for o in pair:
            o.hide_set(False)
            faces[o] = [p.vertices[:] for p in o.data.polygons]
    actors = [s.objects["Suit " + o.name[4:]] for o in s.objects if o.type == "ARMATURE"]
    results = {}
    for f in frames:
        s.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        for o in actors:
            m = o.evaluated_get(dg).data
            assert len(m.vertices) > 3000, (o.name, len(m.vertices))

        def tree(o):
            return BVHTree.FromPolygons(xyz(o, coords(o, dg)), faces[o])

        totals = {}
        for a, b in pairs:
            hits = tree(b).overlap(tree(a))
            if hits:
                totals[b.name] = len(hits)
        results[f] = totals
        if len(frames) <= 12 or f % 25 == 0:
            print("CHECK", s.name, f, sum(totals.values()), totals, flush=True)
    return results


if __name__ == "__main__":
    work, cut, *wanted = sys.argv[sys.argv.index("--") + 1 :]
    work = Path(work)
    bpy.ops.wm.open_mainfile(
        filepath=str((work / "shots" / f"{cut}.blend").resolve()), load_ui=False
    )
    s = bpy.context.scene
    data = probe(s, list(map(int, wanted)) or range(1, s.frame_end + 1))
    (work / (cut + "-intersections.json")).write_text(json.dumps(data, indent=2))
