"""Intersect the animated, subdivided head and tie with the jacket in chest space."""

import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from timing import COUNT


def check():
    scene = bpy.context.scene
    chest = scene.objects["Breath"]

    def surface(name):
        ob = scene.objects[name].evaluated_get(bpy.context.evaluated_depsgraph_get())
        mat = np.array(chest.matrix_world.inverted() @ ob.matrix_world)
        p = np.empty((len(ob.data.vertices), 3), "f")
        ob.data.vertices.foreach_get("co", p.ravel())
        return ob.data, p @ mat[:3, :3].T + mat[:3, 3]

    def tree(name):
        mesh, coords = surface(name)
        return BVHTree.FromPolygons(coords, [p.vertices[:] for p in mesh.polygons])

    fixed = [
        "Collar",
        "Collar.001",
        "Lapel",
        "Lapel.001",
        "Back collar",
        "Shirt stand",
        "Four in hand",
    ]
    for name in fixed:
        ob = scene.objects[name]
        assert ob.parent == chest and not ob.animation_data, name
    frame = scene.frame_current
    try:
        layers = {n: tree(n) for n in fixed}
        ceiling = max(np.max(surface(n)[1][:, 2]) for n in fixed)
        face = surface("Face")[0]
        # This subdivision has a stable all-quad topology. Cache connectivity.
        assert len(face.loops) == len(face.polygons) * 4
        indices = np.empty((len(face.polygons), 4), dtype=np.int32)
        face.loops.foreach_get("vertex_index", indices.ravel())
        for f in range(1, COUNT + 1):
            scene.frame_set(f)
            _, coords = surface("Face")
            hits = (coords[:, 2] <= ceiling)[indices].any(axis=1)
            if hits.any():
                jaw = BVHTree.FromPolygons(coords, indices[hits].tolist())
                for name, layer in layers.items():
                    assert not jaw.overlap(layer), ("jaw", name, f)
            blade = tree("Loose blade")
            for name, layer in layers.items():
                # The hidden end of the tie must stay inside the knot.
                contact = bool(blade.overlap(layer))
                assert contact == (name == "Four in hand"), ("tie", name, f)
    finally:
        scene.frame_set(frame)
    print("Checked head clearance and tie connection on", COUNT, "frames")


if __name__ == "__main__":
    check()
