"""Fit the scarf to the animated shoulders, including jacket subdivision and lapels."""

import sys, json, bpy, numpy as np
from mathutils.bvhtree import BVHTree
from pathlib import Path

D = Path(__file__).resolve().parent
sys.path[:0] = [
    str(D),
    *(str(D.parent / q) for q in ("cycles", "hero", "ensemble", "reel")),
    str(D.parent),
]
from cloth720 import coords, write
from stagecraft import name, points
from groom720 import smooth


def fit(s, output, verify_only=False):
    parent = s.objects["Lead.Spine"]
    wrap = next(
        o for o in parent.children if name(o) == "Cashmere" and len(o.data.vertices) == 88 * 28
    )
    shapes = [s.objects["Suit Lead"]] + [
        o for o in parent.children if name(o) == "Lapel" and not o.hide_render
    ]
    seq = coords(wrap)

    def evaluated(obj, dg):
        ob = obj.evaluated_get(dg)
        m = np.array(wrap.matrix_world.inverted() @ ob.matrix_world)
        return points(ob.data) @ m[:3, :3].T + m[:3, 3], [p.vertices[:] for p in ob.data.polygons]

    def obstacles(dg):
        # Only include polygons which can reach the lower edge.
        pts = []
        faces = []
        for o in shapes:
            p, polys = evaluated(o, dg)
            for poly in polys:
                if any(p[k, 2] > 0.32 for k in poly):
                    faces.append(tuple(k + len(pts) for k in poly))
            pts.extend(p.tolist())
        return BVHTree.FromPolygons(pts, faces)

    if not verify_only:
        shape_wrap(s, wrap, seq, obstacles)
    hits = {}
    for i in range(len(seq)):
        s.frame_set(i + 1)
        dg = bpy.context.evaluated_depsgraph_get()
        pairs = obstacles(dg).overlap(BVHTree.FromPolygons(*evaluated(wrap, dg)))
        if pairs:
            hits[i + 1] = len(pairs)
    print("SCARF", len(seq), len(hits), sum(hits.values()), flush=True)
    (output / "scarf.json").write_text(json.dumps(hits))
    s.frame_set(1)


def shape_wrap(s, wrap, seq, obstacles):
    # Lift at the shoulders, then project horizontally outwards. A vertical
    # projection alone inverts the bottom pleat at the clavicle.
    v = seq.reshape(-1, 28, 88, 3)
    angle = np.arange(88) * 2 * np.pi / 88
    h = np.linspace(0, 1, 28)[:, None]
    side = np.cos(angle) ** 2
    v[:, :, :, 2] += (0.032 * side + 0.009 * np.sin(angle * 2) ** 2) * smooth((0.8 - h) / 0.65)
    r = np.linalg.norm(v[:, :, :, :2], axis=3)
    direction = v[:, :, :, :2] / r[:, :, :, None]
    target = r.copy()
    for i, p in enumerate(v):
        s.frame_set(i + 1)
        dg = bpy.context.evaluated_depsgraph_get()
        tree = obstacles(dg)
        for j, row in enumerate(p):
            for k, (x, y, z) in enumerate(row):
                a, b = direction[i, j, k]
                point, n, f, d = tree.ray_cast((a * 0.29, b * 0.29, z), (-a, -b, 0), 0.255)
                if point:
                    target[i, j, k] = max(target[i, j, k], 0.29 - d + 0.014)
    # Maintain a broad, continuous front around the pointed lapels. A soft
    # envelope decays across adjacent poses and towards the inner neckline.
    target[:, 0] = np.maximum(target[:, 0], 0.151 + 0.035 * side)
    target[:, 1:9] = np.maximum(target[:, 1:9], 0.175 + 0.026 * side)
    for shift in range(7):
        initial = target.copy()
        for dim, loss in [(2, 0.005), (1, 0.008), (0, 0.001)]:
            for j in (-1, 1):
                idx = np.arange(target.shape[dim]) + j
                a = np.take(initial, idx, axis=dim, mode="wrap" if dim == 2 else "clip")
                target = np.maximum(target, a - loss)
    target = (np.roll(target, 1, 2) + 2 * target + np.roll(target, -1, 2)) / 4
    target = (
        np.pad(target, ((0, 0), (1, 0), (0, 0)), "edge")[:, :-1]
        + 2 * target
        + np.pad(target, ((0, 0), (0, 1), (0, 0)), "edge")[:, 1:]
    ) / 4
    v[:, :, :, :2] = direction * target[:, :, :, None]
    write(wrap, seq)


if __name__ == "__main__":
    src, dst, *flags = sys.argv[sys.argv.index("--") + 1 :]
    src, dst = Path(src), Path(dst)
    verify = "--verify" in flags
    (dst / "shots").mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(src.resolve() / "shots" / "30b.blend"), load_ui=False)
    fit(bpy.context.scene, dst, verify)
    if not verify:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(
            filepath=str(dst.resolve() / "shots" / "30b.blend"), compress=True
        )
