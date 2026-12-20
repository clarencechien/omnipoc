"""Compare the lead jaw with evaluated, post-subdivision clothes on every source pose."""

from pathlib import Path
import bpy, numpy as np, sys, json
from mathutils.bvhtree import BVHTree

D = Path(__file__).resolve().parent
sys.path[:0] = [str(D.parent / "hero"), str(D.parent / "cycles")]
from stagecraft import points, name


def audit(s):
    head = s.objects["New sculpt"]
    items = [
        o
        for o in s.objects["Lead.Spine"].children
        if name(o) in ("Shirt collar", "Lapel", "Silk", "Cashmere", "Rolled lapel", "Collar point") and not o.hide_render
    ]
    faces = {}
    hits = {}

    def tree(o, dg):
        ob = o.evaluated_get(dg)
        p = points(ob.data)
        m = np.asarray(ob.matrix_world)
        # Angle-limited bevels on the animated facings change their
        # tessellation. Never reuse the previous frame's indices for them.
        if o not in faces or any(m.type == "BEVEL" for m in o.modifiers):
            polys = [q.vertices[:] for q in ob.data.polygons]
            if o == head:
                polys = [q for q in polys if min(p[k, 2] for k in q) < -90]
            faces[o] = polys
        return BVHTree.FromPolygons(p @ m[:3, :3].T + m[:3, 3], faces[o])

    for i in range(s.frame_end):
        s.frame_set(i + 1)
        dg = bpy.context.evaluated_depsgraph_get()
        jaw = tree(head, dg)
        for o in items:
            pairs = jaw.overlap(tree(o, dg))
            if pairs:
                hits.setdefault(o.name, {})[i + 1] = len(pairs)
    print("LOWER FACE", s.name, {k: len(x) for k, x in hits.items()}, flush=True)
    return hits


if __name__ == "__main__":
    root, *cuts = sys.argv[sys.argv.index("--") + 1 :]
    root = Path(root).resolve()
    for cut in cuts:
        bpy.ops.wm.open_mainfile(filepath=str(root / "shots" / f"{cut}.blend"), load_ui=False)
        (root / (cut + "-jaw.json")).write_text(json.dumps(audit(bpy.context.scene)))
