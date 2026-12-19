"""Resolve occasional chin/collar intersections when the seated lead nods."""

import bpy, sys
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
from verify import coords, xyz, family


def lift(sc):
    head = sc.objects["Salaryman"]
    face = sc.objects["New sculpt"]
    clothes = [
        o
        for o in sc.objects["Lead.Spine"].children
        if family(o) in ("Shirt collar", "Lapel", "Silk") and not o.hide_render
    ]
    polys = [[p.vertices[:] for p in o.data.polygons] for o in clothes]
    rest = coords(face, bpy.context.evaluated_depsgraph_get())
    lower = [p.vertices[:] for p in face.data.polygons if rest[p.vertices[0], 2] < -111]
    samples = []
    for f in range(1, sc.frame_end + 1):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        chin = xyz(face, coords(face, dg))
        direction = np.array(head.parent.matrix_world)[:3, 2]
        trees = [BVHTree.FromPolygons(xyz(o, coords(o, dg)), fc) for o, fc in zip(clothes, polys)]
        for steps in range(0, 26):
            height = steps * 0.002
            jaw = BVHTree.FromPolygons(chin + height * direction, lower)
            if not any(jaw.overlap(t) for t in trees):
                break
        samples.append((height + 0.002 if steps else 0))
    i = np.arange(len(samples))
    profile = np.max(np.array(samples)[None, :] - 0.00015 * (i[:, None] - i[None, :]) ** 2, axis=1)
    profile = np.maximum(
        profile, np.convolve(np.pad(profile, 3, "edge"), [1 / 7] * 7, mode="valid")
    )
    print("Nod correction (mm)", np.round(profile * 1000, 1), flush=True)
    for j, h in enumerate(profile):
        head.delta_location.z = h
        head.keyframe_insert("delta_location", frame=j + 1)
    sc.frame_set(1)


if __name__ == "__main__":
    work = Path(sys.argv[sys.argv.index("--") + 1])
    path = work / "shots" / "19.blend"
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    lift(bpy.context.scene)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
