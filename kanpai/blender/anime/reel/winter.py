"""Refit the neck wrap; leave the articulated scarf tails on their original attachment."""

import numpy as np
import bpy
from dynamics3d import family, bake
from cast3d import coordinates
from mathutils.bvhtree import BVHTree


def adjust(sc):
    sc.frame_set(1)
    chest = sc.objects["Lead.Spine"]
    wrap = [o for o in chest.children if family(o) == "Cashmere" and not o.data.shape_keys]
    chin = sc.objects["New sculpt"]
    # Conservative inclined support plane for the entire jaw, then a smooth
    # anticipation envelope so the collar starts yielding before each nod.
    plane = []
    for frame in range(1, sc.frame_end + 1):
        sc.frame_set(frame)
        m = np.array(chest.matrix_world.inverted() @ chin.matrix_world)
        q = (
            coordinates(chin.evaluated_get(bpy.context.evaluated_depsgraph_get()).data)
            @ m[:3, :3].T
            + m[:3, 3]
        )
        plane.append((q[:, 2] - 0.29 * q[:, 1]).min() - 0.005)
    ids = np.arange(len(plane))
    plane = np.min(np.array(plane)[None, :] + 0.00023 * (ids[:, None] - ids[None, :]) ** 2, axis=1)
    sc.frame_set(1)
    for o in wrap:
        m = np.array(chest.matrix_world.inverted() @ o.matrix_world)
        v = coordinates(o.data) @ m[:3, :3].T + m[:3, 3]
        v[:, 1] *= 0.945
        v[:, 0] *= 0.937
        seq = []
        for limit in plane:
            pt = v.copy()
            weight = np.clip((pt[:, 2] - 0.397) / 0.206, 0, 1)
            ceiling = limit + 0.29 * pt[:, 1]
            pt[:, 2] -= weight * (0.603 - ceiling)
            pt[:, 2] = np.minimum(pt[:, 2], ceiling)
            seq.append((pt - m[:3, 3]) @ np.linalg.inv(m[:3, :3]).T)
        bake(o, np.asarray(seq), "Jaw clearance")
    return wrap


def test(sc, wrap):
    sc.frame_set(1)
    chin = sc.objects["New sculpt"]
    triangles = [p.vertices[:] for p in chin.data.polygons]
    v = coordinates(chin.data)
    lower = [face for face in triangles if v[face[0], 2] < -128]

    def geometry(o, dg):
        pos = np.array(sc.objects["Lead.Spine"].matrix_world.inverted() @ o.matrix_world)
        return coordinates(o.evaluated_get(dg).data) @ pos[:3, :3].T + pos[:3, 3]

    dg = bpy.context.evaluated_depsgraph_get()
    faces = [[p.vertices[:] for p in o.data.polygons] for o in wrap]
    hits = []
    for f in range(1, sc.frame_end + 1):
        sc.frame_set(f)
        tree = BVHTree.FromPolygons(geometry(chin, bpy.context.evaluated_depsgraph_get()), lower)
        objects = [
            BVHTree.FromPolygons(geometry(o, bpy.context.evaluated_depsgraph_get()), fcs)
            for o, fcs in zip(wrap, faces)
        ]
        if any(tree.overlap(o) for o in objects):
            hits.append(f)
    print("Winter jaw contacts", hits, flush=True)
    return hits
