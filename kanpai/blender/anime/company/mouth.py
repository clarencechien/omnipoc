"""Build a continuous mouth from the face grid; the aperture is a real opening."""

from math import pi
import numpy as np


def cut_face(P, grid, tint):
    rows, w = grid.shape[:2]
    assert w == 240
    top, bottom = np.searchsorted(grid[:, w // 2, 2], [181, 210])
    left, right = w // 2 - 30, w // 2 + 30
    # Trace the boundary of a rectangular excision. Remap its inner loops
    # in angle space. Keep all original outer vertices and their normals.
    ids = np.arange(rows * w).reshape(rows, w)
    border = np.r_[
        ids[top, left:right],
        ids[top:bottom, right],
        ids[bottom, right:left:-1],
        ids[bottom:top:-1, left],
    ]
    faces = []
    for j in range(rows - 1):
        for i in range(w):
            if top <= j < bottom and left <= i < right:
                continue
            a = j * w + i
            b = j * w + (i + 1) % w
            faces.append((a, b, b + w, a + w))
    faces.extend([tuple(range(w)), tuple(range((rows - 1) * w, rows * w))])
    vs = grid.reshape(-1, 3)
    paint = tint.reshape(-1, 3)
    edge = vs[border]
    x0, _, z0 = edge.T
    theta = np.arctan2((z0 - 193) / 16, x0 / 29)
    ct, st = np.cos(theta), np.sin(theta)
    half = P.width
    rim_x = half * ct
    rim_z = P.smile(24.9 * ct) + 0.38 * st
    rim_z += P.lip_bias
    key = []
    prev = border
    for t in list(np.linspace(0.95, 0.0, 19)) + [-0.03, -0.07, -0.17, -0.33, -0.58, -1.0]:
        u = max(t, 0.0)
        x = rim_x * (1 - u) + x0 * u
        z = rim_z * (1 - u) + z0 * u
        if t < 0:
            x += ct * 1.3 * t
            z -= st * 3.4 * t
        d = P.front(x, z)
        d += 0.96 * np.exp(-(((t - 0.14) / 0.14) ** 2)) * np.abs(st)
        d += min(t, 0) * 22
        # Blend the surrounding cheeks continuously into the lips.
        q = P.blend(
            P.color(P.skin_color),
            P.color("ef8a69"),
            0.43 * P.bell(np.abs(x) - 29, 16) * P.bell(z - 177, 15),
        )
        q = P.blend(q, P.color(P.lip_color), P.bell(t, 0.27) * (0.21 + 0.66 * abs(st)))
        q = P.blend(q, P.color("612322"), 1 - P.smoothstep((t + 0.04) / 0.10))
        if t < 0:
            q = P.blend(q, P.color("300e16"), P.smoothstep(-t / 0.18))
        q = P.blend(q, paint[border], P.smoothstep((u - 0.45) / 0.55))
        ids2 = np.arange(len(border)) + len(vs)
        for k in range(len(prev)):
            faces.append((prev[k - 1], prev[k], ids2[k], ids2[k - 1]))
        prev = ids2
        vs = np.concatenate((vs, np.stack((x, d, z), 1)))
        paint = np.concatenate((paint, q))
        key.append((ids2, t))
    # Deep back wall of the oral cavity.
    centre = len(vs)
    vs = np.vstack([vs, [0, 679, 194]])
    paint = np.vstack([paint, P.color("220911")])
    for k in range(len(prev)):
        faces.append((prev[k - 1], prev[k], centre))
    used = np.unique(np.fromiter((i for face in faces for i in face), dtype=int))
    mapping = np.zeros(len(vs), int)
    mapping[used] = np.arange(len(used))
    ob = P.mesh(
        "Head / oral loops", vs[used], [[mapping[i] for i in f] for f in faces], P.peach, paint[used]
    )
    ob.shape_key_add(name="Neutral")

    def add(name, delta):
        k = ob.shape_key_add(name=name)
        k.data.foreach_set(
            "co",
            np.ascontiguousarray(
                (vs + delta)[used] * [0.01, -0.01, -0.01] + [0, 6.25, 1.42], dtype="f"
            ).ravel(),
        )
        P.acting.driver(k, "value", name, P.controls, "p")

    jaw, rounding, wide = np.zeros((3, len(vs), 3))
    _, d, z = vs.T
    lower = P.smoothstep((z - 184) / 24) * P.smoothstep((d - 611) / 70)
    jaw[:, 2] = lower * 9.6
    jaw[:, 1] = -3.4 * lower
    for indices, t in key:
        u = max(t, 0)
        aperture = abs(st) ** 1.13
        drop = 4.2 + np.where(st > 0, 10.8, -8.4) * aperture
        close = P.smoothstep((0.98 - u) / 0.91)
        jaw[indices, 2] = jaw[indices, 2] * (1 - close) + close * drop
        jaw[indices, 1] = jaw[indices, 1] * (1 - close) + close * (-2.5 * aperture * (st > 0))
        rounding[indices, 0] = -ct * half * 0.61 * close
        # Follow the cheek curvature during lip compression. The cheek
        # section is not planar, especially near the smile corners.
        px = vs[indices, 0]
        pz = vs[indices, 2]
        rounding[indices, 1] = P.front(px + rounding[indices, 0], pz) - P.front(px, pz) + 3.8 * close
        rounding[indices, 2] = (3.2 * ct**2 - 0.6 * st) * close
        wide[indices, 0] = ct * 2.4 * close
        wide[indices, 2] = -(ct**2) * 1.7 * close
    jaw[-1, 2] = 4
    for name, delta in [("jaw", jaw), ("round", rounding), ("wide", wide)]:
        add(name, delta)
    # The upper arcade stays fixed to the maxilla. The lower arcade
    # and tongue travel with the jaw, behind the inner wet line.
    enamel = P.material("Warm enamel", "ffedd8", 0.43, 0.21)
    tongue = P.material("Tongue", "ce635f", 0.5, 0.19, False, 0.15)
    for upper in (True, False):
        xs = np.linspace(-21, 21, 42)
        rows = []
        for angle in np.linspace(0, 2 * pi, 16, endpoint=False):
            z = 189.6 if upper else 194.35
            r = z + 2.15 * np.sin(angle) + xs * xs * (-0.003 if upper else 0.001)
            d = 704.4 + 1.47 * np.cos(angle) - 0.014 * xs * xs
            rows.append(np.stack((xs, d, r), -1))
        ob = P.panel(
            "Upper arcade" if upper else "Lower arcade",
            np.transpose(rows, (1, 0, 2)),
            enamel,
            caps=True,
        )
        if not upper:
            P.acting.driver(ob, "location", "jaw", P.controls, "-.144*p", 2)
    tongue = P.oval("Tongue", (0, 699, 196), (15, 5, 4.8), tongue)
    P.acting.driver(tongue, "location", "jaw", P.controls, "-.54-.078*p", 2)
