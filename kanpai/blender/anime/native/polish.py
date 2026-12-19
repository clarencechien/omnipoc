"""Final allowances on evaluated geometry, plus cloth deflection at the jaw."""

import bpy, numpy as np, json, sys
from mathutils.bvhtree import BVHTree
from pathlib import Path

D = Path(__file__).resolve().parent
sys.path[:0] = [
    str(D),
    *(str(D.parent / q) for q in ("cycles", "hero", "ensemble", "reel")),
    str(D.parent),
]
from cloth720 import coords, write, skin_pose
from bind import bind_skin
from stagecraft import name, points
from groom720 import smooth
from verify import coords as evaluated


def scarf(s):
    # Solve the visible winding against the lower face. Spread deflection over
    # the front of the roll so it does not form a flat contact plane.
    neck = next(
        o
        for o in s.objects["Lead.Spine"].children
        if name(o) == "Cashmere" and len(o.data.vertices) == 88 * 28
    )
    face = s.objects["New sculpt"]
    rest = points(face.data)
    faces = [p.vertices[:] for p in face.data.polygons if rest[p.vertices[0], 2] < -105]
    panel = [p.vertices[:] for p in neck.data.polygons]
    x = coords(neck)
    samples = []
    for i, v in enumerate(x):
        s.frame_set(i + 1)
        dg = bpy.context.evaluated_depsgraph_get()
        m = np.array(neck.matrix_world.inverted() @ face.matrix_world)
        jaw = BVHTree.FromPolygons(evaluated(face, dg) @ m[:3, :3].T + m[:3, 3], faces)
        w = smooth((v[:, 2] - 0.41) / 0.067) * (0.92 - 0.35 * v[:, 1])

        def hit(d):
            p = v.copy()
            p[:, 2] -= w * d
            return jaw.overlap(BVHTree.FromPolygons(p, panel))

        loss = 0
        if hit(0):
            for step in range(1, 29):
                loss = 0.002 * step
                if not hit(loss):
                    break
        samples.append(loss + 0.005)
    f = np.arange(len(x))
    amp = np.max(np.array(samples)[None, :] - 0.00024 * (f[:, None] - f[None, :]) ** 2, axis=1)
    print("SCARF", round(amp.max() * 1000, 1), "mm", flush=True)
    x[:, :, 2] -= amp[:, None] * smooth((x[:, :, 2] - 0.41) / 0.067) * (0.92 - 0.35 * x[:, :, 1])
    write(neck, x)


def rounded(out, rig, key, mat):
    # Rotate each contour continuously from the anatomical armhole normal
    # into the humerus frame. Keep the seam ring and the elbow untouched.
    seed = out[:, 0]
    start = seed.mean(1)
    end = out[:, 9].mean(1)
    axis = end - out[:, 8].mean(1)

    def unit(x):
        return x / np.maximum(1e-9, np.linalg.norm(x, axis=-1, keepdims=True))

    axis = unit(axis)
    radial = seed - start[:, None]
    norm = unit(np.cross(radial, np.roll(radial, -1, axis=1)).sum(1))
    shoulder = mat[:, :3, 0] * (1 if key == ".L" else -1)
    norm *= np.sign((shoulder * norm).sum(1))[:, None]
    B = unit(np.cross(norm, axis))
    angle = np.arccos((norm * axis).sum(1).clip(-1, 1))

    def turn(p, a):
        q = B[:, None, :]
        c = np.cos(a)[:, None, None]
        sn = np.sin(a)[:, None, None]
        return p * c + np.cross(q, p) * sn + q * np.sum(q * p, axis=-1, keepdims=True) * (1 - c)

    vec = unit(radial - norm[:, None] * (radial * norm[:, None]).sum(-1, keepdims=True))
    target = turn(vec, angle)
    last = out[:, 9] - end[:, None]
    # Use the nearest angular correspondence along the whole take.
    pairs = np.arange(18)
    best = max(
        [np.roll(pairs[::d], k) for d in (-1, 1) for k in range(18)],
        key=lambda z: np.sum(target * last[:, z]),
    )
    out[:, 9:] = out[:, 9:, best]
    last = out[:, 9] - end[:, None]
    for j in range(1, 9):
        t = j / 9
        mid = (
            start * (1 - t) ** 3
            + 3 * (start + norm * 0.072) * t * (1 - t) ** 2
            + 3 * (end - axis * 0.046) * (1 - t) * t * t
            + end * t**3
        )
        u = smooth(np.array(t))
        r = turn(radial * (1 - u) + turn(last, -angle) * u, angle * u)
        out[:, j] = mid[:, None] + r + unit(r) * (0.006 * np.sin(np.pi * t))
    return out, best


def finish(s, stats):
    layers = [
        o
        for o in s.objects
        if "under" in o
        and (stats.get(o["under"], [0, 0])[1] or s.name == "28d" and o["under"].startswith("Wool"))
    ]
    mats = {
        (o.parent, g.name): np.empty((s.frame_end, 4, 4))
        for o in layers
        for g in o.vertex_groups
        if o.parent.type == "ARMATURE"
    }
    matsp = {r: np.empty((s.frame_end, 4, 4)) for r, k in mats}
    if mats:
        for i in range(s.frame_end):
            s.frame_set(i + 1)
            for (rig, key), a in mats.items():
                a[i] = rig.pose.bones[key].matrix @ rig.data.bones[key].matrix_local.inverted()
            for r, m in matsp.items():
                m[i] = r.matrix_world.inverted() @ s.objects[r.name[4:] + ".Spine"].matrix_world
    for inner in layers:
        o = s.objects[inner["under"]]
        arm = name(o) == "Wool"
        if not arm and name(o) != "Tailoring":
            continue

        def load(obj):
            return skin_pose(obj, mats) if arm else coords(obj).reshape(s.frame_end, -1, 28, 3)

        def save(obj, x):
            x = x.reshape(s.frame_end, -1, 3)
            write(obj, bind_skin(obj, x, mats) if arm else x)

        q = load(o)
        p = load(inner)
        if arm and s.name == "28d":
            q, best = rounded(q, o.parent, o.vertex_groups[1].name[-2:], matsp[o.parent])
            p = p[:, :, best]
            # Match lining centerline to the new shoulder arc.
            mid = q[:, :10].mean(2, keepdims=True)
            p[:, :10] = mid + (q[:, :10] - mid) * 0.79
            save(o, q)
        faces = [face.vertices[:] for face in o.data.polygons]

        def tree(x):
            return BVHTree.FromPolygons(x.reshape(-1, 3), faces)

        def relief(x, level):
            z = x.copy()
            if arm:
                r = np.arange(30)
                v = r + level * 10.7 * np.maximum(0, 1 - r / 12)
                j = np.minimum(v.astype(int), 28)
                z = x[j] + (x[j + 1] - x[j]) * (v - j)[:, None, None]
                mid = z.mean(1, keepdims=True)
                z += np.clip(1 - r[:, None, None] / 14, 0, 1) * 0.18 * level * (mid - z)
            else:
                mid = z.mean(1, keepdims=True)
                z += (mid - z) * level * 0.22
                z[0:2, :, 2] += 0.011 * level
                z[7:, :, 2] -= 0.008 * level
            return z

        amount = []
        for a, b in zip(q, p):
            outer = tree(a)
            for level in [0, 0.12, 0.28, 0.45, 0.58, 0.68, 0.78, 0.87, 0.96, 1.0]:
                if not outer.overlap(tree(relief(b, level))):
                    break
            amount.append(level)
        i = np.arange(len(amount))
        amp = np.max(np.array(amount)[:, None] - 0.017 * (i[None, :] - i[:, None]) ** 2, axis=0)
        total = 0
        for j, (a, b) in enumerate(zip(q, p)):
            if amp[j] <= 0:
                continue
            outer = tree(a)
            for level in np.linspace(amp[j], 1, 10):
                result = relief(b, level)
                pairs = outer.overlap(tree(result))
                if not pairs:
                    break
            p[j] = result
            total += len(pairs)
        save(inner, p)
        print("SEWN", s.name, o.name, round(float(amp.max()), 3), total, flush=True)
    s.frame_set(1)


def polish(s, stats):
    if s.name == "30b":
        scarf(s)
    if s.name in ("19", "28d"):
        for o in s.objects["Lead.Spine"].children:
            if name(o) == "Shirt collar" and len(o.data.vertices) == 36:
                v = coords(o)
                if v[0, :, 2].min() < 0.32:
                    v[:, :9, 2] += 0.009
                    v[:, :9, 1] -= 0.006
                    write(o, v)
    finish(s, stats)


if __name__ == "__main__":
    root, *cuts = sys.argv[sys.argv.index("--") + 1 :]
    root = Path(root).resolve()
    bpy.context.preferences.filepaths.save_version = 0
    (root / "delivery" / "shots").mkdir(parents=True, exist_ok=True)
    for cut in cuts:
        bpy.ops.wm.open_mainfile(
            filepath=str(root / "final" / "shots" / f"{cut}.blend"), load_ui=False
        )
        s = bpy.context.scene
        polish(s, json.loads((root / (cut + "-fitting.json")).read_text()))
        bpy.ops.wm.save_as_mainfile(
            filepath=str(root / "delivery" / "shots" / f"{cut}.blend"), compress=True
        )
        print("FIXED", cut, flush=True)
