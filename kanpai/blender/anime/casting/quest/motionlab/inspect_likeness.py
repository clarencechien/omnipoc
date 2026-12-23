"""Measure the two moving grooms in local head coordinates, before subdivision."""

import json
from pathlib import Path
import sys
import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
from reaction import Actor, CUTS, LikenessHead, blocking, apply, bake, gesture, Hair, roots
from portrait import PortraitHead
from studio import clear
from inspect_face import mesh_positions


def traction(head):
    # Keep the surface lock order used for binding. Average the diameter
    # at the same slice of each lock, so new rim wisps cannot bias the result.
    widths = {}
    for tag, mesh, sizes, _ in head.grooms:
        if tag == "Fringe ends":
            continue
        q = mesh_positions(mesh) * 1000
        rows = []
        offset = 0
        for n, m in sizes:
            section = q[offset : offset + n * m].reshape(n, m, 3)
            offset += n * m
            dist = np.linalg.norm(section - section.mean(1, keepdims=True), axis=-1)
            rows.append(2 * dist.max(axis=1))
        widths[tag] = np.concatenate(rows)
    return widths


def triangles(ob):
    ob.data.calc_loop_triangles()
    tr = np.empty((len(ob.data.loop_triangles), 3), "i")
    ob.data.loop_triangles.foreach_get("vertices", tr.ravel())
    return tr


def bvh(points, ids):
    used, index = np.unique(ids.ravel(), return_inverse=True)
    return BVHTree.FromPolygons(
        points[used].tolist(), index.reshape(-1, 3).tolist(), all_triangles=True
    )


def measure(work, output, who):
    clear()
    previous = Actor(who, detail=1, shot="03").setup(
        parts=("face", "groom"), head_type=PortraitHead
    )
    before = traction(previous.head)
    s = clear()
    a = Actor(who, detail=1, shot="03").setup(parts=("face", "groom"), head_type=LikenessHead)
    after = traction(a.head)
    groups = {}
    if before.keys() != after.keys():
        raise ValueError("Non-corresponding groom")
    for tag, b in before.items():
        n = after[tag]
        if b.shape != n.shape:
            raise ValueError(tag)
        large = b >= 8.0
        if large.any():
            groups[tag] = dict(
                sections=int(large.sum()),
                before_mm=round(float(b[large].mean()), 3),
                now_mm=round(float(n[large].mean()), 3),
            )
    t = blocking(work, who)
    gesture(t, work / "lab")
    apply(t, json.loads((D / "xr-curves.json").read_bytes())["actors"])
    count = roots.attach(a, work / "lab" / who)
    bake(a, t, props=False)
    hair = Hair(a, output)
    face = bpy.data.objects["Face | orbital and oral rings"]
    base = triangles(face)
    axes = a.head.axes
    meshes = [(ob, v, ix, triangles(ob)) for ob, v, ix in hair.lofts]
    lo, hi = CUTS[who]
    hits = []
    minimum = 1000000
    for frame in range(lo, hi + 1):
        s.frame_set(frame)
        g = bpy.context.evaluated_depsgraph_get()
        skin = mesh_positions(face.evaluated_get(g)) / axes
        # Exclude the scalp and rooted hair. Test only the exposed central
        # face between the upper lid and chin, including both cheeks.
        tri = skin[base].mean(axis=1)
        x, y, z = tri.T
        subset = base[(abs(x) < 80) & (y > 70) & (z >= -18) & (z < 111)]
        minimum = min(minimum, len(subset))
        surface = bvh(skin, subset)
        offset = hair.sample(frame)
        for ob, v, ix, ids in meshes:
            xyz = (v + offset[ix]) / axes
            # Broad phase triangle vs box, including long triangles that cross
            # the boundary without placing a vertex in the box.
            active = np.ones(len(ids), bool)
            for axis, low, high in ((1, 59, 199), (2, -29, 125), (0, -92, 92)):
                active &= (xyz[:, axis] >= low)[ids].any(1) & (xyz[:, axis] <= high)[ids].any(1)
            if not active.any():
                continue
            contacts = surface.overlap(bvh(xyz, ids[active]))
            if contacts:
                hits.append([frame, ob.name, len(contacts)])
    info = dict(
        source=[lo, hi],
        diameters=groups,
        locks=hair.summary["locks"],
        strands=hair.summary["strands"],
        bound=count,
        minimum_face_triangles=int(minimum),
        intersections=hits,
    )
    print("SHELLS", who, len(hits), info["diameters"], flush=True)
    return info


if __name__ == "__main__":
    work, out = sys.argv[sys.argv.index("--") + 1 :]
    dest = Path(out)
    summary = {name: measure(Path(work), dest.parent, name) for name in ("Bob", "Pony")}
    dest.write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
