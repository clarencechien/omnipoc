"""Bake torso motion and position-based fabric dynamics into local Blender shape keys."""

from math import pi
import numpy as np
from forms import S, grid, spline
from performance import arc


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def arms(cut, u):
    # Upward clavicle rotation and protraction measured on the two sides. A raised
    # glass loads the right shoulder. Desk work starts with both scapulae forward.
    def a(*points):
        return arc(u, *points)

    if cut == "11":
        return (
            a((0, 2), (0.55, 7), (0.74, 10), (1, 36)),
            4 + 6 * np.sin(pi * u),
            a((0, 7), (0.65, 12), (1, 46)),
            6,
        )
    if cut == "19":
        return (
            a((0, 17), (0.25, 23), (0.61, -1), (1, 4)),
            a((0, 12), (0.56, -6), (0.89, 5)),
            a((0, 44), (0.63, 13)),
            a((0, 34), (0.45, 0)),
        )
    if cut == "28d":
        return (
            a((0, 49), (0.41, 72), (0.62, 77), (1, 59)),
            7 + 5 * np.sin(pi * u),
            52 + 9 * np.sin(pi * u),
            4,
        )
    cycle = np.sin(2 * pi * u * 1.06 + 0.28)
    return (cycle * 11 + 5, -cycle * 12 + 4, cycle * 26, -cycle * 26)


def shoulder(points, cut, u):
    x, y, z = points.T
    left, right, fwd, back = arms(cut, u)
    lift = np.where(x < 0, left, right)
    reach = np.where(x < 0, fwd, back)
    a = np.abs(x)
    w = smooth((a - 108) / 254) * smooth((z + 711) / 276)
    delta = np.zeros_like(points)
    delta[:, 2] = w * lift
    delta[:, 1] = -w * reach
    delta[:, 0] = -np.sign(x) * w * (lift**2 + reach**2) / 610
    return points + delta


def remesh(ob, ncols, nrows):
    """Densify meridians without altering the shoulder seam or the tie anchor."""
    old = np.array([v.co[:] for v in ob.data.vertices]).reshape(-1, ncols, 3)
    if ob.name == "Loose blade":
        old = old[:, ::4, :]
    pts = np.stack([spline(line, nrows) for line in old.transpose(1, 0, 2)], axis=1)
    rows, cols = pts.shape[:2]
    data = ob.data
    data.clear_geometry()
    data.from_pydata(pts.reshape(-1, 3).tolist(), [], grid(rows, cols))
    data.polygons.foreach_set("use_smooth", np.ones(len(data.polygons), bool))
    data.update()
    ob.modifiers["Finish"].levels = ob.modifiers["Finish"].render_levels = 1
    return pts.reshape(-1, 3), rows, cols


def constraints(rows, cols, loop):
    ids = np.arange(rows * cols).reshape(rows, cols)
    # Structural, shear and two-edge bending constraints.
    links = []
    for dy, dx, k in [
        (1, 0, 0.98),
        (0, 1, 0.98),
        (1, 1, 0.54),
        (1, -1, 0.54),
        (2, 0, 0.28),
        (0, 2, 0.28),
    ]:
        a = ids[: rows - dy]
        b = np.roll(ids[dy:], -dx, axis=1)
        if not loop and dx:
            valid = slice(0, -dx) if dx > 0 else slice(-dx, None)
            a, b = a[:, valid], b[:, valid]
        links.append((a.ravel(), b.ravel(), np.full(a.size, k)))
    i, j, k = map(np.concatenate, zip(*links))
    return i, j, k


def bake(ob, sequence):
    ob.shape_key_add(name="Basis")
    for f, points in enumerate(sequence, 1):
        b = ob.shape_key_add(name=f"Drape {f:02}", from_mix=False)
        b.data.foreach_set("co", points.astype("f").ravel())
        for tick in (-1, 0, 1):
            b.value = float(tick == 0)
            b.keyframe_insert("value", frame=f + tick)
    for fc in ob.data.shape_keys.animation_data.action.fcurves:
        for k in fc.keyframe_points:
            k.interpolation = "LINEAR"


def solve(ob, points, r, c, cut, transforms, mode):
    a, b, k = constraints(r, c, mode != "scarf")
    rest = np.linalg.norm(points[b] - points[a], axis=1)
    ids = np.arange(len(points))
    x, y, z = points.T
    # Material coordinates, not deformed screen positions.
    if mode == "coat":
        movable = smooth((abs(x) - 128) / 155) * smooth((-z - 265) / 156)
        support = np.column_stack((x / 440, (y - 22) / 190, np.full(len(x), 0.21)))
        support /= np.linalg.norm(support, axis=1)[:, None]
        follow = 0.19
    else:
        movable = smooth((-z - 468) / 111) if mode == "tie" else smooth((ids // c) / 4)
        support = np.tile([0.0, -1.0, 0.0], (len(points), 1))
        follow = 0.036 if mode == "tie" else 0.046
    inv = movable[:, None]
    degree = np.bincount(np.r_[a, b], weights=np.r_[k, k], minlength=len(points)).clip(1)
    invsum = (movable[a] + movable[b]).clip(0.001)
    dt = 1 / (25 * 4)
    motion = []
    p = last = prev_goal = None
    span = len(transforms) - 1
    for frame, M in enumerate(transforms):
        u = frame / span
        goal = shoulder(points, cut, u) if mode == "coat" else points
        R, offset = M[:3, :3], M[:3, 3]
        goal_world = goal @ R.T + offset
        normal = support @ R.T
        if frame == 0:
            p = last = prev_goal = goal_world
        for sub in range(16 if frame == 0 else 4):
            target = prev_goal + (goal_world - prev_goal) * min(1, (sub + 1) / 4)
            v = (p - last) * 0.923
            last = p
            wind = -2.5 * np.sin(5 * u + 0.4) if cut == "30b" and mode == "scarf" else 0.0
            p = p + v + np.array([wind, -0.012, -9.81 / S * dt * dt])
            p = target + inv * (p - target) * (1 - follow)
            for step in range(4):
                d = p[b] - p[a]
                shift = (
                    d * ((1 - rest / np.linalg.norm(d, axis=1).clip(0.0001)) * k / invsum)[:, None]
                )
                dv = np.stack(
                    [
                        np.bincount(a, weights=w, minlength=len(points))
                        - np.bincount(b, weights=w, minlength=len(points))
                        for w in shift.T
                    ],
                    axis=1,
                )
                p += inv * dv * (1.35 / degree[:, None])
                # Unilateral support on the moving padded torso or the placket.
                depth = ((p - target) * normal).sum(axis=1)
                p += normal * np.maximum(-depth - (4 if mode == "coat" else 7), 0)[:, None]
                p[movable == 0] = target[movable == 0]
        prev_goal = goal_world
        motion.append((p - offset) @ R)
    motion = np.array(motion)
    assert np.isfinite(motion).all()
    error = np.max(np.linalg.norm(motion - points, axis=2))
    print(
        "Baked",
        ob.name,
        len(points),
        "vertices, maximum motion in mm",
        round(error * S * 1000, 2),
        flush=True,
    )
    bake(ob, motion)


def simulate(sc, cut):
    targets = [("Blazer", "coat", 72, 23), ("Loose blade", "tie", 128, 15)]
    if cut == "30b":
        targets.append(("Scarf end", "scarf", 13, 14))
    transforms = {name: [] for name, *_ in targets}
    for f in range(1, sc.frame_end + 1):
        sc.frame_set(f)
        for name in transforms:
            transforms[name].append(np.array(sc.objects[name].matrix_world) / S)
    for name, mode, c, r in targets:
        ob = sc.objects[name]
        if mode == "scarf":
            points = np.array([v.co[:] for v in ob.data.vertices])
        else:
            points, r, c = remesh(ob, c, r)
        solve(ob, points, r, c, cut, transforms[name], mode)
    # Keep embroidery attached to the moving lapels.
    for prefix in ("Lapel", "Pick stitch", "Gorge seam"):
        for suffix in ("", ".001"):
            ob = sc.objects[prefix + suffix]
            base = np.array([v.co[:] for v in ob.data.vertices])
            bake(ob, [shoulder(base, cut, i / (sc.frame_end - 1)) for i in range(sc.frame_end)])
    sc.frame_set(1)
