"""Draft flat panels from the fitted block, sew the two layers and bake on the rig."""

import ctypes as C
import os
import numpy as np

solve = C.CDLL(os.environ["KANPAI_CLOTH"]).solve
solve.argtypes = [C.c_int] * 4 + [C.c_double] + [C.c_void_p] * 7
solve.restype = None
patterns = {}


def profile(s, who, q, ct, st):
    # Graded neck to shoulder drop, waist suppression, and eased shirt front.
    slope, chest, waist, hip = {
        "Junior": (0.008, 1.05, 1.045, 0.975),
        "Lead": (0.012, 1.063, 1.042, 0.951),
        "Senior": (0.009, 1.023, 1.014, 0.978),
        "Host": (0.006, 1.027, 0.988, 1.018),
        "Bob": (-0.006, 0.984, 0.93, 0.956),
        "Pony": (-0.005, 0.962, 0.955, 0.94),
    }[who]

    def row(a):
        return np.array(a)[None, :, None]

    female = who in ("Bob", "Pony")
    q[..., 0] *= row([hip, hip, (hip + waist) / 2, waist, chest, chest, chest, 0.99, 1, 1])
    q[..., 2] += slope * abs(ct) ** 1.4 * row([0, 0, 0, 0, 0.21, 0.83, 1, 0.8, 0.1, 0])
    # Move the shoulder forward with the head of the humerus.
    q[..., 1] -= 0.009 * ct**2 * row([0, 0, 0, 0, 0.1, 0.72, 1, 0.62, 0.16, 0])
    if female:
        q[..., 1] -= np.maximum(0, -st) ** 2 * row([0, 0, 0, -0.004, 0.009, 0.003, 0, 0, 0, 0])
        q[..., 2] += row([0.021, 0.019, 0.007, 0, 0, 0, 0, 0, 0, 0])
        if s.name == "28d":
            q[:, :3, :, 0] = ct * row([0.134, 0.134, 0.135])
            q[:, :3, :, 1] = st * row([0.095, 0.096, 0.098])
            q[:, :3, :, 2] = row([0.035, 0.062, 0.080])
    elif who != "Host":
        q[..., 1] += st * row([0.004, 0.004, 0.003, 0.002, 0.005, 0.007, 0, 0, 0, 0])


def draft(kind, block, panels):
    # Grade a single paper pattern for the whole shot, with a straight grain line.
    # Measure each horizontal station and the grain lengths on the moving block.
    _, h, w, _ = block.shape
    count = w // panels
    arc = np.median(np.linalg.norm(np.roll(block, -1, axis=2) - block, axis=-1), axis=0)
    vertical = np.median(np.linalg.norm(np.diff(block, axis=1), axis=-1), axis=0)
    ids = []
    xy = []
    pieces = []
    for k in range(panels):
        j = (np.arange(count + 1) + k * count) % w
        ids.append((np.arange(h)[:, None] * w + j).ravel())
        v = np.linspace(-0.5, 0.5, count + 1)
        width = arc[:, j[:-1]].sum(1)
        height = np.r_[0, np.cumsum(np.median(vertical[:, j], axis=1))]
        width[1:-1] = 0.18 * width[:-2] + 0.64 * width[1:-1] + 0.18 * width[2:]
        x = width[:, None] * v
        y = np.broadcast_to(height[:, None], x.shape).copy()
        if kind == "body":
            # Front and back halves meet at the centre line and underarm.
            inside = v * (-1 if k % 2 else 1) + 0.5
            x += width[:, None] * (0.5 if k % 2 else -0.5)
            y[-3:] -= np.array([0.008, 0.014, 0.023])[:, None] * inside**2
        if kind.startswith("arm"):
            y[:8] += 0.037 * (2 * v) ** 2 * np.linspace(1, 0, 8)[:, None]
        if kind.startswith("leg"):
            y[:6] -= 0.031 * (v + 0.5) * np.linspace(1, 0, 6)[:, None]
        cut = np.stack((x, y), axis=-1)
        xy.append(cut.reshape(-1, 2))
        pieces.append(
            (1000 * np.concatenate((cut[:, 0], cut[-1, 1:], cut[-2::-1, -1], cut[0, -2:0:-1])))
            .round(2)
            .tolist()
        )
    return np.concatenate(ids), np.concatenate(xy), pieces


def drape(s, who, kind, core, normal, lining, coat, stats):
    f, h, w, _ = core.shape
    panels = 4 if kind in ("body", "skirt") else 2
    rows = []
    ids, inner, a = draft(kind, lining, panels)
    _, outer, b = draft(kind, coat, panels)
    patterns.setdefault(who, {})[kind] = dict(lining=a, outer=b)
    n = len(ids)
    grid = np.arange(n).reshape(panels, h, -1)
    seams = np.stack((grid[:, :, -1], np.roll(grid[:, :, 0], -1, axis=0)), -1).reshape(-1, 2)
    for off, pattern in [(0, inner), (n, outer)]:
        # Warp, weft, bias and weak long links opposing folding.
        for di, dj, r in [
            (1, 0, 0.53),
            (0, 1, 0.61),
            (1, 1, 0.22),
            (1, -1, 0.22),
            (2, 0, 0.073),
            (0, 2, 0.047),
        ]:
            p = grid[:, : h - di, max(-dj, 0) : grid.shape[2] - max(dj, 0)].ravel()
            q = p + di * grid.shape[2] + dj
            d = np.linalg.norm(pattern[p] - pattern[q], axis=1)
            rows.append(np.stack((p + off, q + off, d, np.full_like(d, r)), -1))
    links = np.concatenate(rows)
    normal = normal / np.maximum(1e-10, np.linalg.norm(normal, axis=-1, keepdims=True))

    def gather(q):
        return q.reshape(f, -1, 3)[:, ids]

    # Smoothing the sleeve head and the trouser fork changes the shape of
    # their local support. Impose the new seam on the two guide surfaces.
    if kind.startswith(("arm", "leg")):
        k = 8 if kind.startswith("arm") else 3
        core[:, :k] = coat[:, :k] - 0.010 * normal[:, :k]
        lining[:, :k] = coat[:, :k] - 0.005 * normal[:, :k]
    data = np.ascontiguousarray(np.concatenate((gather(lining), gather(coat)), 1), dtype="d")
    before = data[:, n:].copy()
    travel = np.full(h, 0.010)
    if kind == "body":
        travel[:] = [0.012, 0.009, 0.008, 0.006, 0.006, 0.005, 0.004, 0.003, 0.002, 0.001]
    elif kind == "skirt":
        travel = np.linspace(0, 0.038, h)
    else:
        travel[:5] = [0, 0.001, 0.002, 0.004, 0.006]
        travel[-2:] = 0.002
    contacts = np.zeros(1)
    args = [
        np.ascontiguousarray(t, dtype="i" if i == 1 else "d")
        for i, t in enumerate(
            [links, seams, travel[ids // w], gather(core), gather(normal), data, contacts]
        )
    ]
    solve(
        f, n, len(links), len(seams), s.render.fps / s.render.fps_base, *[q.ctypes.data for q in args]
    )
    assert np.isfinite(data).all()
    lining.reshape(f, -1, 3)[:, ids] = data[:, :n]
    coat.reshape(f, -1, 3)[:, ids] = data[:, n:]
    gap = np.sum((coat - lining) * normal, -1)
    assert gap.min() > 0.002599
    stats.setdefault("fabric", {})[kind] = dict(
        panels=2 * panels,
        stitched_pairs=2 * len(seams),
        constraints=len(links),
        contact_projections=int(contacts[0]),
        gap_mm=round(1000 * float(gap.min()), 3),
        rms_mm=round(1000 * float(np.mean(np.sum((data[:, n:] - before) ** 2, -1))) ** 0.5, 3),
    )


def sleeve(s, who, coat, radial, u, phi, bend):
    from frame import gauss, sigmoid

    ease = (0.0042 if who in ("Lead", "Senior", "Host") else 0.002) * gauss(u - 6, 4)
    if who == "Bob":
        ease += 0.022 * gauss(u - 14.5, 4.9) + 0.003 * gauss(u - 8, 5) - 0.028 * gauss(u - 20.7, 1.6)
        ease = ease + 0.006 * np.cos(7 * phi + 0.21 * u) * gauss(u - 17, 5)
        if s.name == "28d":
            ease = ease + 0.011 * gauss(u - 5, 2.75) + 0.010 * gauss(u - 16.8, 2.4)
            ease += 0.008 * np.cos(6 * phi - 0.13 * u) * (gauss(u - 6, 2.9) + gauss(u - 17, 3.1))
    if s.name == "28d":
        # Small raised sleeve seam, then the break into the upper arm.
        ease = ease + 0.0037 * gauss(u - 2.0, 0.7) - 0.002 * gauss(u - 3.15, 0.59)
    if who == "Pony":
        ease = ease + 0.0065 * gauss(u - 19, 6) * (
            1 + 1.6 * np.cos(1.88 * u + 0.73 * np.cos(phi) + 0.26 * bend)
        )
    coat += radial * (ease * sigmoid(u / 4))[..., None]


def leg(s, who, side, core, radial, lining, coat, stats, u, obj, skin, pose, trunk):
    from stagecraft import assign
    from frame import sigmoid, gauss, weave

    if s.name == "28d" and who == "Bob":
        # Exposed calves below the skirt. These surfaces are skin, not trousers.
        mid = coat.mean(2, keepdims=True)
        rad = np.interp(
            u,
            [0, 6, 12, 14, 16, 19, 21, 24, 27, 29],
            [0.064, 0.066, 0.05, 0.044, 0.044, 0.049, 0.047, 0.038, 0.029, 0.028],
        )
        coat[:] = mid + radial * rad[..., None]
        coat[..., 1] += 0.007 * gauss(u - 20, 3)
        core[:] = coat
        lining[:] = coat - 0.003 * radial
        stocking = skin.copy()
        bs = stocking.node_tree.nodes["Principled BSDF"]
        bs.inputs["Emission Color"].default_value = (0.812, 0.425, 0.216, 1.0)
        bs.inputs["Emission Strength"].default_value = 0.079
        assign(obj, stocking)
        return
    if who == "Pony":
        assign(obj, weave("Espresso trouser", (0.058, 0.038, 0.029), 0.106))
        if s.name == "28d":
            ease = (
                0.014 * sigmoid((u - 3) / 6)
                + 0.012 * sigmoid((u - 7) / 6)
                + 0.018 * sigmoid((u - 17) / 11)
            )
            ease = ease + 0.004 * gauss(radial[..., 0], 0.21) * np.abs(radial[..., 1]) ** 3
            for layer in (coat, lining):
                layer += radial * ease[..., None]
                layer[..., 2] += 0.007 * sigmoid((u - 21) / 8)
            order = rise(side, pose, trunk, coat, lining, core, radial)
    drape(s, who, "leg" + side, core, radial, lining, coat, stats)
    if who == "Pony" and s.name == "28d":
        fronts[side] = (coat[:, :, order], obj)


def rise(side, pose, trunk, coat, lining, core, radial):
    """Continue each trouser leg into half the waistband with a curved fly seam."""
    from palms import transform, unit
    from frame import sigmoid

    sign = 1 if side == ".L" else -1
    n = 9
    # Follow the original order of the radial samples, including mirrored legs.
    v = radial[0, n]
    direction = np.sign(np.cross(v[0], v[1])[2]) * sign
    start = np.argmin(v[:, 1])
    a = ((np.arange(18) - start) * direction + 3) % 18 - 3
    theta = np.clip(a, 0, 12) * np.pi / 12
    t = np.arange(n)[None, :, None]
    width = np.interp(t, [0, 1, 2, 3, 5, 8], [0.155, 0.161, 0.173, 0.179, 0.182, 0.181])
    depth = np.interp(t, [0, 1, 2, 3, 6, 8], [0.114, 0.12, 0.129, 0.137, 0.139, 0.128])
    dx = width * np.sin(theta) * sign
    dy = depth * np.where(a < 0, -1 - a / 3, np.where(a > 12, 1 - (a - 12) / 3, -np.cos(theta)))
    waist = trunk[:, 1].mean(1)
    target = np.stack([dx, dy, np.broadcast_to(0.068 - t * 0.034, dx.shape)], -1) + np.zeros(
        (len(coat), 1, 1, 1)
    )
    target[..., :2] += waist[:, None, None, :2]
    target = transform(pose["root"], target.reshape(len(coat), -1, 3)).reshape(target.shape)
    k = sigmoid((t - 1.3) / 7.7)[..., None]
    coat[:, :n] = target * (1 - k) + coat[:, :n] * k
    radial[:, :n] = unit(coat[:, :n] - coat[:, :n].mean(2, keepdims=True))
    lining[:, :n] = coat[:, :n] - 0.005 * radial[:, :n]
    core[:, :n] = coat[:, :n] - 0.012 * radial[:, :n]
    return np.argsort(a % 18)


fronts = {}


def close_rise(r):
    """Join the fly, seat and inseam, leaving two independent hems and one waist."""
    from forms import mesh, grid
    from character import keyshape
    from frame import hide
    import bmesh

    # Each half runs from centre front to centre back (0..12), then across
    # the inside leg (13..17). Sew across the saddle at the fork row.
    left, right = [fronts.pop(side) for side in (".L", ".R")]
    for _, o in [left, right]:
        hide(o)
    q = np.stack([left[0], right[0]], axis=1)
    idx = np.arange(2 * 30 * 18).reshape(2, 30, 18)
    fork = 5
    for j in [0, 12]:
        q[:, 0, :fork, j] = q[:, :, :fork, j].mean(1)
        idx[1, :fork, j] = idx[0, :fork, j]
    for j in [0, 12, 13, 14, 15, 16, 17]:
        q[:, 0, fork, j] = q[:, :, fork, j].mean(1)
        idx[1, fork, j] = idx[0, fork, j]
    faces = []
    for k in range(2):
        parts = np.asarray(grid(30, 18, True, k == 0)).reshape(29, 18, 4)
        for t, row in enumerate(parts):
            faces.extend(idx[k].ravel()[row[: 12 if t < fork else 18]])
    kept, faces = np.unique(np.array(faces), return_inverse=True)
    xyz = q.reshape(len(q), -1, 3)[:, kept]
    obj = mesh(
        "Joined fly and inseam", r, xyz[0], faces.reshape(-1, 4).tolist(), left[1].active_material, 2
    )
    keyshape(obj, xyz)
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    assert all(e.is_boundary or e.is_contiguous for e in bm.edges)
    assert sum(e.is_boundary for e in bm.edges) == 2 * 18 + 24
    bm.free()
