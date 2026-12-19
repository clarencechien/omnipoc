"""Continuous perioral topology, muscle fields and a recessed oral cavity."""

import numpy as np
from craft import mesh
from voice import SCORE, BOUNDS, controls


def sculpt(a, s, h, rows, skin, front):
    track = list(controls(a, s))
    # Localised fields represent paired facial muscle contractions. Control
    # values are shared by the skin, oral lining, teeth and tongue.
    grid = np.asarray(rows)
    m, n = grid.shape[:2]
    lo, hi = [np.argmin(abs(grid[:, 0, 2] - z)) for z in (-0.18, -0.093)]
    if (hi - lo) % 2:
        hi += 1
    side = 16

    def idx(i, j):
        return i * n + j % n

    bottom = [idx(lo, j) for j in range(-side, side)]
    right = [idx(i, side) for i in range(lo, hi)]
    top = [idx(hi, j) for j in range(side, -side, -1)]
    left = [idx(i, -side) for i in range(hi, lo, -1)]
    border = np.roll(bottom + right + top + left, -len(bottom) - len(right) // 2)
    # Border starts at the right commissure and advances counter-clockwise.
    count = len(border)
    u = np.arange(count) * 2 * np.pi / count
    x = np.cos(u)
    v = np.sin(u)
    upper = v >= 0
    lip_x = {
        "Lead": 0.057,
        "Bob": 0.033,
        "Junior": 0.039,
        "Pony": 0.034,
        "Host": 0.043,
        "Senior": 0.037,
    }[a.who]
    # Give each character a different mandible, midface volume and chin.
    X, Y, Z = grid.transpose(2, 0, 1)
    jaw = {
        "Lead": 0.04,
        "Bob": -0.057,
        "Junior": -0.015,
        "Pony": -0.072,
        "Host": 0.104,
        "Senior": 0.062,
    }[a.who]
    X *= 1 + jaw * np.exp(-(((Z + 0.161) / 0.052) ** 2))
    face = grid.reshape(-1, 3)
    faces = [
        (idx(i, j), idx(i, j + 1), idx(i + 1, j + 1), idx(i + 1, j))
        for i in range(m - 1)
        for j in range(-n // 2, n // 2)
        if not (lo <= i < hi and -side <= j < side)
    ]
    faces.extend([tuple(reversed(range(n))), tuple(range(n * (m - 1), n * m))])
    used = np.unique(np.concatenate([np.array(f) for f in faces]))
    remap = np.zeros(len(face), int)
    remap[used] = np.arange(len(used))
    faces = [remap[list(f)].tolist() for f in faces]
    border = remap[border]
    base = face[used]
    outer = base[border]
    rim_z = (
        -0.125 - 0.001 * x * x + 0.00086 * v + 0.0011 * np.exp(-(((abs(x) - 0.31) / 0.2) ** 2)) * v
    )
    rim_x = lip_x * x
    rim = np.column_stack((rim_x, [front(i, j) - 0.002 for i, j in zip(rim_x, rim_z)], rim_z))
    # Bridge cheek to lips with quad loops. Leave an actual aperture in the skin.
    loops = []
    color = np.zeros(len(base))
    previous = border
    steps = [0.11, 0.23, 0.36, 0.49, 0.625, 0.75, 0.838, 0.9, 0.947, 0.983, 1.0]
    for t in steps:
        points = (1 - t) * outer + t * rim
        for q in points:
            q[1] = front(q[0], q[2])
        projection = 0.0015 * t + 0.0054 * np.exp(-(((t - 0.93) / 0.074) ** 2))
        points[:, 1] -= projection * (0.38 + 0.62 * abs(v))
        loops.append(points)
        color = np.r_[
            color, np.full(count, np.clip((t - 0.84) * 6.6, 0, 1)) * (0.55 + 0.45 * abs(v))
        ]
        nextrow = np.arange(count) + len(base) + (len(loops) - 1) * count
        faces.extend(zip(previous, np.roll(previous, -1), np.roll(nextrow, -1), nextrow))
        previous = nextrow
    skin_pts = np.vstack([base, *loops])
    head = mesh(h, "Face", skin_pts, faces, skin)
    head["lip_vertices"] = count
    attr = head.data.attributes.new(name="Vermilion", type="FLOAT", domain="POINT")
    attr.data.foreach_set("value", color.astype("f"))
    head.shape_key_add(name="Basis")
    X, Y, Z = skin_pts.T
    influence = np.clip((-Y - 0.05) / 0.065, 0, 1)
    weight = np.r_[np.zeros(len(base)), np.repeat(np.array(steps) ** 1.26, count)]

    # Chin follows the hinge behind the jaw. The last ring is controlled by
    # the lip sphincter and jaw in combination, without double transforms.
    def contraction(key):
        au = key[:4]
        d = np.zeros_like(skin_pts)
        side = 1 if key.endswith(".L") else -1

        def field(cx, cz, wx, wz):
            return influence * np.exp(-(((side * X - cx) / wx) ** 2) - ((Z - cz) / wz) ** 2)

        def pull(cx, cz, wx, wz, vector):
            d[:] += field(cx, cz, wx, wz)[:, None] * np.array(vector)

        if au == "AU26":
            f = np.clip((-Z - 0.093) / 0.088, 0, 1) * influence
            d[:, 2] -= 0.019 * f
            d[:, 1] += 0.008 * f
        # Centres in head coordinates, direction toward the contracting origin.
        elif au == "AU01":
            pull(0.035, 0.048, 0.034, 0.041, (0, -0.002, 0.012))
        elif au == "AU02":
            pull(0.102, 0.044, 0.045, 0.04, (0.002 * side, -0.002, 0.009))
        elif au == "AU04":
            pull(0, 0.027, 0.042, 0.038, (0, -0.003, -0.008))
        elif au == "AU06":
            pull(0.104, -0.081, 0.045, 0.034, (0.003 * side, -0.008, 0.009))
        elif au == "AU07":
            pull(0.068, -0.052, 0.044, 0.016, (0, -0.003, 0.005))
        elif au == "AU09":
            pull(0.024, -0.076, 0.016, 0.023, (0.002 * side, -0.002, 0.003))
        elif au == "AU10":
            pull(0, -0.105, 0.035, 0.022, (0, -0.002, 0.004))
        elif au == "AU12":
            pull(0.059, -0.113, 0.04, 0.026, (0.008 * side, -0.003, 0.011))
        elif au == "AU14":
            pull(0.067, -0.111, 0.016, 0.014, (0.002 * side, 0.005, 0.001))
        elif au == "AU15":
            pull(0.049, -0.132, 0.03, 0.02, (0, 0, -0.005))
        elif au == "AU17":
            pull(0, -0.173, 0.035, 0.019, (0, -0.004, 0.003))
        elif au == "AU18":
            pull(0, -0.13, 0.043, 0.03, (0, -0.008, 0))
        lip = np.zeros_like(rim)
        dx, dy, dz = lip.T
        if au == "AU26":
            dz[:] = np.minimum(v, 0) * 0.036 - 0.002 * abs(v)
            dy[:] = -0.51 * dz
        if au == "AU20":
            dx[:] = 0.014 * x
        if au == "AU18":
            dx[:] = -0.0195 * x
            dy[:] = -0.009 * (0.67 + 0.33 * abs(v))
            dz[:] = -0.003 * x * x
        if au == "AU24":
            dz[:] = -0.00086 * v - 0.0011 * np.exp(-(((abs(x) - 0.31) / 0.2) ** 2)) * v
        if au == "AU10":
            dz[:] = 0.008 * np.maximum(v, 0)
        if au == "AU16":
            dz[:] = 0.005 * np.minimum(v, 0)
        if au in ("AU12", "AU15", "AU14"):
            hemi = np.maximum(side * x, 0)
            if au == "AU12":
                dx[:] = 0.016 * side * hemi
                dz[:] = 0.019 * hemi**2.45
                dy[:] = 0.006 * hemi
            if au == "AU14":
                dy[:] = 0.003 * hemi**3
            if au == "AU15":
                dz[:] = -0.009 * hemi
        if au in ("AU10", "AU12", "AU14", "AU15", "AU16", "AU18", "AU20", "AU24", "AU26"):
            d *= 1 - weight[:, None]
            d[len(base) :] += np.tile(lip, (len(steps), 1)) * weight[len(base) :, None]
        return d

    def inside(ring, part):
        top = ring[: count // 2 + 1]
        bottom = ring[np.arange(count // 2 + 1) * -1]
        levels = {
            "Mouth": [0, 0.22, 0.48, 0.78, 1],
            "Teeth": [0.001, 0.15, 0.326],
            "Tongue": [0.681, 0.836, 1],
        }[part]
        rows = []
        for k, t in enumerate(levels):
            pts = (1 - t) * top + t * bottom
            u = np.linspace(0, np.pi, len(pts))
            arch = np.sin(u)
            if part == "Mouth":
                pts[:, 1] += 0.0002 + 0.015 * arch * np.sin(t * np.pi)
            elif part == "Teeth":
                pts[:, 1] += 0.001 + 0.0027 * arch
                pts[:, 2] += (
                    0.011 * (1 - arch) ** 2 + 0.003 * np.cos(16 * u) ** 8
                ) * t + 0.002 * np.cos(4 * u) * arch * t
            else:
                pts[:, 1] += 0.0023 + 0.0021 * arch
            rows.append(pts)
        return np.vstack(rows)

    inner = []
    for name, tone in [("Mouth", 0x501B2D), ("Teeth", 0xFFEFDF), ("Tongue", 0xDC6875)]:
        pts = inside(skin_pts[-count:], name)
        k = count // 2 + 1
        quads = [(j, j + 1, j + k + 1, j + k) for j in range(len(pts) - k) if (j + 1) % k]
        ob = mesh(h, name, pts, quads, tone)
        ob.shape_key_add(name="Basis")
        inner.append(ob)
    for name in track[0]:
        target = skin_pts + contraction(name)
        block = head.shape_key_add(name=name, from_mix=False)
        block.data.foreach_set("co", target.astype("f").ravel())
        for j, val in enumerate(track, 1):
            block.value = val[name]
            block.keyframe_insert("value", frame=j)
        if np.allclose(target[-count:], skin_pts[-count:]):
            continue
        for ob in inner:
            b = ob.shape_key_add(name=name, from_mix=False)
            b.data.foreach_set(
                "co", inside(target[-count:], ob.name.split(".")[0]).astype("f").ravel()
            )
            driver = b.driver_add("value").driver
            driver.type = "AVERAGE"
            var = driver.variables.new()
            var.type = "SINGLE_PROP"
            var.targets[0].id_type = "KEY"
            var.targets[0].id = head.data.shape_keys
            var.targets[0].data_path = block.path_from_id("value")
    import tissue

    tissue.bake(a, h, head, skin_pts, track, front)
    if a.who == "Lead":
        start, end = BOUNDS[s.name]
        for t, word, vis in SCORE[s.name]:
            f = round(t * 25 * s.frame_end / (end - start)) + 1
            s.timeline_markers.new(word + " / " + vis, frame=f)
