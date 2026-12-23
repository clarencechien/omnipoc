"""The six design-sheet costumes, from collar through to footwear."""

import numpy as np
from math import pi
from shapes import vec, col, mix, ball, weight, smooth, gauss, grid, sample, material
from needle import section, facing, medallion, ring, piping, angles, rows, ribbing, cloth
from actor import bind, side


def neckline(a):
    c = a.block
    top, base = c.pivot[2] - 13, c.nape[2]
    x = c.neck
    # A continuous trapezius, clavicle and neck. The sloping yoke widens
    # laterally before the chest spreads forward under the opening.
    t = rows(61)
    alpha = angles(84)
    w, v, front, back, disp = sample(
        [
            (0, x * 0.75, top, x * 0.73, -x * 0.8, 0),
            (0.224, x * 0.98, top + (base - top) * 0.372, x * 0.99, -x * 1.05, 0),
            (0.484, x, base - x * 0.75, x * 1.06, -x * 1.02, 0),
            (0.568, x * 1.09, base - x * 0.39, x * 1.18, -x * 1.1, 0.1 * x),
            (0.671, x * 1.47, base - 0.012 * x, x * 1.36, -x * 1.22, 0.31 * x),
            (0.773, x * 2.136, base + 0.208 * x, x * 1.69, -x * 1.381, 0.746 * x),
            (0.896, x * 2.44, base + 0.482 * x, x * 1.969, -x * 1.576, x * 1.04),
            (1, x * 2.78, base + x * 1.71, x * 1.91, -x * 1.645, x * 0.81),
        ],
        t,
    )
    if a.senior or a.host:
        w = w * (1 - 0.257 * smooth((t - 0.56) / 0.38))
        back = back * (1 - 0.166 * smooth((t - 0.55) / 0.36))
        front = front * (1 - 0.129 * smooth((t - 0.55) / 0.38))
    mid = c.ear + (c.nape[1] - c.ear) * smooth(t / 0.6)
    co = np.cos(alpha)
    r = v + disp * (np.maximum(0, co) ** 1.771 + 0.17 * np.maximum(0, -co))
    q = section(alpha, r, w, front + mid, back + mid)
    # Clavicular ridge, the hollow between the heads of the SCM and
    # a softer attachment behind the ear.
    inner = gauss(alpha, 0.302)
    ridge = gauss(np.abs(alpha) - 0.51 - (0.63 - t) * 0.9, 0.119) * gauss(t - 0.474, 0.212)
    q[..., 1] += x * (0.046 * ridge - 0.078 * inner * gauss(t - 0.72, 0.109))
    q[..., 1] += x * 0.054 * gauss(t - 0.753 - 0.021 * np.sin(5 * alpha), 0.047) * gauss(alpha, 0.93)
    q[..., 0] *= 1 + 0.046 * ridge
    if not a.male:
        # Keep the SCM broad where it meets the jaw and let the trapezius
        # turn gradually into the yoke. Do not resize the jewellery.
        q[..., 0] *= 1.0 + 0.089 * gauss(t - 0.359, 0.228)
        # Round the transition into the shoulders. This correction
        # vanishes above the pearl strand and the fitted neck binding.
        neck_curve = smooth((0.661 - t) / 0.071)
        q[..., 0] *= 1.0 + neck_curve * (
            0.062 * gauss(t - 0.54, 0.088) - 0.035 * gauss(t - 0.374, 0.112)
        )
        q[..., 1] += (
            x
            * neck_curve
            * (
                0.046 * gauss(abs(alpha) - 0.61 - (0.56 - t) * 0.9, 0.184) * gauss(t - 0.536, 0.164)
                - 0.048 * inner * gauss(t - 0.54, 0.109)
            )
        )
        q[..., 1] += 1.56 * gauss(t - 0.285, 0.322) * np.cos(alpha) * np.sin(alpha) ** 2
    u = np.broadcast_to(t, q.shape[:2]).ravel()
    torso = a.torso(q)
    neck = smooth((0.851 - u) / 0.364)
    groups = {n: w * (1 - neck) for n, w in torso.items()}
    rot = smooth((0.414 - u) / 0.332)
    groups.update(Neck=neck * (1 - rot), Skull=neck * rot)
    paint = mix(a.tint, col("e38558"), 0.474 * gauss(t - 0.251, 0.173) + 0.074 * gauss(alpha, 0.366))
    ob = a.panel("Throat and collarbones", q, a.skin, paint, sub=1, flip=True)
    bind(ob, a.rig, groups)
    a.collar_surface = q


def pearls(a):
    # Fitted on the actual skin surface so the strand does not disappear
    # inside the trapezius as it comes round to the side.
    skin = a.collar_surface
    t = np.linspace(-pi, pi, skin.shape[1], endpoint=False)
    c = np.cos(t)
    index = np.arange(len(c))
    arc = (0.649 + 0.0706 * c + 0.0115 * c**2) * (len(skin) - 1)
    lo = np.floor(arc).astype(int)
    q = mix(skin[lo, index], skin[lo + 1, index], arc - lo) + vec(
        2.46 * np.sin(t), 2.41 * np.cos(t), -2.01
    )
    q = np.vstack((q, q[0]))
    mat = material("Silk cord", "d69e73", 0.57, 0.277)
    pearl = material("Akoya", "fff1ef", 0.221, 0.367, metal=0.137, coat=0.389, sss=0.065)
    piping(a, "Thread", q, 0.837, mat, a.torso, axis=(0, 0, 1))
    # Equal arclength intervals maintain the spacing at the back of the neck.
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    n = 36
    vs = []
    faces = []
    for t1 in np.arange(n) * d[-1] / n:
        center = np.array([np.interp(t1, d, y) for y in q.T])
        r = 3.135 + 0.322 * np.cos(t1 * 2 * pi / d[-1])
        p = ball(center, [r, r, r], 11, 14)
        faces.extend([[x + len(vs) for x in f] for f in grid(11, 14, caps=True)])
        vs.extend(p.reshape(-1, 3))
    pts = np.array(vs)
    ob = a.mesh("Matched pearls", pts, faces, pearl, sub=1)
    bind(ob, a.rig, a.torso(pts))


def blouse_points(a, t, p):
    bob = a.who == "Bob"
    co = np.cos(p)
    sn = np.sin(p)
    f = np.maximum(0, co)
    b = np.maximum(0, -co)
    # Lay out the first ring along the neckline. At the armhole it
    # bends over the acromion instead of meeting a horizontal shelf.
    if bob:
        w, front, back, v, arc = sample(
            [
                (0, 49.5, 46.0, -34.0, 245.5, 21.0),
                (0.071, 62.7, 52, -39, 248.3, 27),
                (0.139, 65.1, 59, -41.5, 255, 26),
                (0.247, 65.8, 73, -46, 281, 17),
                (0.389, 66.6, 81.2, -49, 309, 9),
                (0.486, 65.6, 82.0, -48, 327, 5),
                (0.66, 60.1, 76.6, -45.0, 354.0, 1),
                (0.788, 57.6, 72, -41.9, 373, 0),
                (0.888, 58.4, 70.9, -41.6, 385, 0),
                (0.943, 55.5, 65.3, -39.9, 393, 0),
                (1, 50.3, 60.1, -34, 405, 0),
            ],
            t,
        )
        wave = p + 0.036 * np.sin(4 * p + 5 * t) + 0.153 * t * np.cos(3 * p + 0.8)
        folds = 0.85 * np.cos(33 * wave + 0.6 * np.sin(16 * p + 1.14)) + 0.263 * np.sin(65 * wave + 2.1)
        gather = 1.223 * folds * gauss(t - 0.151, 0.184) * (2.042 + 0.724 * np.cos(7 * p))
        sweep = p + 0.116 * t * np.sin(6 * p + 1)
        loose = (np.sin(12 * sweep + 0.78 * np.cos(8 * p)) + 0.417 * np.cos(21 * sweep + 1.1)) * (
            0.71 + 0.56 * np.sin(t * 6 + 1.2)
        )
        tuck = gauss(t - 0.895, 0.123) * (
            1.8 * np.cos(23 * p + 4.1 * np.cos(3 * p + t * 6)) + 0.87 * np.sin(15 * p - 4 * t + 1)
        )
        # Bias drapes splay out under the arm and turn in at the waistband.
        tuck += (
            3.21
            * np.sin(3 * (t - 0.77) * pi - 11 * abs(sn))
            * gauss(abs(sn) - 0.73, 0.24)
            * gauss(t - 0.752, 0.23)
        )
        off = (gather + 1.278 * loose + 1.071 * tuck) * smooth(t / 0.055) * smooth((1 - t) / 0.062)
        z = v + arc * (f**1.303 + 0.242 * b**1.6)
        q = section(p, z, w, front, back, 0.794)
        q[..., 1] += 4.7 * (gauss(abs(p) - 0.491, 0.44) - 0.369) * gauss(t - 0.415, 0.144) * f
        q[..., 2] += 1.75 * gauss(t - 0.848, 0.152) * np.sin(7 * p + t * 4.1)
    else:
        w, front, back, v, arc = sample(
            [
                (0, 41, 45, -26.0, 225, 19.1),
                (0.078, 54, 49, -31.0, 231, 20.16),
                (0.14, 69, 57, -32, 238.0, 19.14),
                (0.233, 67, 74, -35, 259, 16),
                (0.376, 65.7, 88, -34, 291, 9),
                (0.49, 61.9, 87, -28, 319, 3),
                (0.643, 55.3, 83, -23, 347, 1),
                (0.778, 53.65, 81.8, -21, 374, 0),
                (0.827, 58.47, 85.4, -25.1, 383, 0),
                (0.853, 59.11, 85.9, -25.6, 387, 0),
                (0.904, 55, 79.8, -20, 396, 0),
                (0.935, 56, 80.7, -21.5, 403, 0),
                (1, 63.8, 84, -25, 418, 0),
            ],
            t,
        )
        off = 1.541 * ribbing(p, t, 58) + 0.736 * gauss(t - 0.844, 0.069) * np.cos(12 * p + t * 7)
        z = v + arc * (f**1.52 + 0.213 * b**2)
        q = section(p, z, w, front, back, 0.852)
        q[..., 1] -= b * 7.1 * gauss(t - 0.111, 0.119)
        q[..., 1] += 4.64 * (gauss(abs(p) - 0.494, 0.426) - 0.37) * gauss(t - 0.386, 0.126) * f
        q[..., 2] += 1.43 * gauss(t - 0.84, 0.127) * np.sin(5 * p + 11 * t)
    # Ease the upper rim onto the measured clavicle surface. A
    # standard crew neck vanishes into the model on a deeper neckline.
    q += off[..., None] * vec(sn, co, 0)
    skin = a.collar_surface
    ring = (0.731 if bob else 0.699) + (0.107 if bob else 0.122) * f + (0.024 if bob else 0.019) * b
    fraction = np.minimum(0.949, ring + (0.94 if bob else 1.08) * t) * (len(skin) - 1)
    i = np.minimum(np.floor(fraction).astype(int), len(skin) - 2)
    az = (p / (2 * pi) + 0.5) * skin.shape[1]
    k = np.floor(az).astype(int) % skin.shape[1]

    def column(k):
        return mix(skin[i, k], skin[i + 1, k], fraction - i)

    body = mix(column(k), column((k + 1) % skin.shape[1]), az - np.floor(az))
    # Front binding follows the skin for the first few rows. Then flare
    # the cloth until there is room for its inner facing.
    spare = 1.64 + 1.07 * smooth(t / 0.055)
    fitted = body + vec(spare * sn, spare * co, -0.63)
    fitted[..., 2] += t * 18.13
    width = np.maximum(0.2, np.linalg.norm(q[..., :2] - [0, a.block.nape[1]], axis=-1))
    outer = np.linalg.norm(fitted[..., :2] - [0, a.block.nape[1]], axis=-1)
    dq = np.maximum(0.0, outer - width) * smooth((0.279 - t) / 0.135)
    q += vec(dq * sn, dq * co, 0)
    cut = mix(fitted, q, smooth((t - 0.012) / 0.171))
    if bob:
        # Crêpe is gathered into a much shorter bias band. The compression
        # is most visible immediately below the stitching. Let the little
        # pleats fan out into the wider vertical folds of the front panel.
        grain = (
            p
            + 0.017 * np.sin(8 * p - 0.7)
            + 0.034 * t * np.sin(3 * p + 0.164)
            + 0.149 * (t - 0.094) * np.sin(5 * p + 1.0)
        )
        ridge = 44 * grain + 0.518 * np.sin(9 * p + 3.6 * t) + 0.276 * np.sin(22 * p + 6.1 * t)
        ridges = 0.79 * np.sin(ridge) + 0.26 * np.cos(2 * ridge + 1.8) + 0.19 * np.sin(32 * p + 8 * t)
        zone = (
            smooth((t - 0.049) / 0.038)
            * gauss(t - 0.087, 0.085)
            * (1 - smooth((abs(sn) - 0.62) / 0.194))
            * f
        )
        squeeze = (1.64 + 0.458 * np.cos(5 * p + 4 * t)) * zone
        cut += (
            vec(0.32 * sn * ridges, co * (ridges + 0.267), 0.42 * np.sin(ridge + 0.64))
            * squeeze[..., None]
        )
    return cut


def women(a):
    bob = a.who == "Bob"
    fabric = (
        cloth("Peach crêpe", "d98072", "silk") if bob else cloth("Saffron knit", "e79600", "jersey")
    )
    trim = cloth("Smocking", "dd8271", "silk") if bob else cloth("Rib trim", "dd9000", "jersey")
    # 296 circumferential samples preserve the narrow knit valleys.
    p = angles(208 if bob else 296)
    t = rows(74)
    shirt = blouse_points(a, t, p)
    facing(
        a,
        "Gathered blouse" if bob else "Cardigan",
        shirt,
        fabric,
        a.torso,
        sub=1 if bob else 0,
        thickness=0.961,
        sim=True,
    )
    # Fold-over binding lies across the same neckline as the body panel.
    t = rows(10)
    q = blouse_points(a, t * (0.055 if bob else 0.071), p)
    radial = vec(np.sin(p), np.cos(p), 0)
    edge = (
        (1.151 if bob else 1.13)
        + (0.286 if bob else 0.654) * ribbing(p, t, 77 if bob else 69)
        + 0.471 * (gauss(t, 0.17) + gauss(1 - t, 0.19))
    )
    q = q + radial * edge[..., None]
    q[..., 2] -= 0.69 + 0.24 * np.sin(t * pi)
    facing(a, "Bound neckline", q, trim, a.torso, 1, 1.173 if bob else 1.11)
    for j in (0, -1):
        q0 = q[j]
        piping(
            a,
            "Edge stitch",
            np.vstack((q0, q0[:1])),
            0.426 if bob else 0.587,
            trim,
            a.torso,
            axis=(0, 0, 1),
        )
    if bob:
        # Two narrow rows of matching topstitch on the bias binding.
        thread = material("Silk topstitch", "ec9d89", 0.61, 0.19, sheen=0.39)
        for j in [2, -3]:
            line = q[j] + radial[0] * 0.273 - [0, 0, 0.071]
            piping(
                a,
                "Binding pick stitch",
                np.vstack((line, line[:1])),
                0.224,
                thread,
                a.torso,
                axis=(0, 0, 1),
            )
        pearls(a)
    else:
        # Knit placket rests on the body. Each button has a separate rim,
        # inset pair of holes and local normal, including at the fold.
        t = rows(106)
        u = np.linspace(-1, 1, 15)[None]
        q = blouse_points(a, 0.051 + 0.949 * t, np.zeros_like(u))
        q[..., 0] += u * 6.85
        q[..., 1] += 1.094 + 1.13 * np.cos(1.44 * u) ** 2 + 0.158 * np.cos(16 * u)
        q[..., 2] -= 14.6 * smooth((t - 0.914) / 0.086) * np.maximum(0, 1 - abs(u))
        facing(a, "Button stand", q, trim, a.torso, 1, 1.246, loop=False)
        for j in (0, -1):
            piping(a, "Chain stitch", q[:, j], 0.421, trim, a.torso, axis=(1, 0, 0))
        ivory = material("Horn button", "ffe29c", 0.253, 0.287, metal=0.12, coat=0.217)
        gold = material("Gilt button rim", "fcc04c", 0.272, 0.448, metal=0.74)
        bore = material("Button recess", "b35e1d", 0.7, 0.093)
        for z in [258.2, 285, 319, 353, 390]:
            d = np.interp(z, q[:, 7, 2], q[:, 7, 1])
            medallion(
                a, "Pearl snap", (0, d + 1.335, z), 5.44, 2.31, ivory, a.torso, rim=gold, hole=bore
            )
    for s in [-1, 1]:
        sleeve(a, s, fabric, trim)


def sleeve(a, s, material, trim):
    bob = a.who == "Bob"
    if bob:
        guide = [
            (246, 68.0, -4.0, 2.0, 3.0),
            (249, 70, -3.0, 9.4, 12.0),
            (255, 73, -4, 13, 21),
            (265, 75, -4, 17, 26),
            (284, 78, -6, 21, 31),
            (310, 83, -8, 23, 34),
            (346, 89, -10, 27, 37),
            (374, 96, -9, 33.5, 42),
            (390, 98, -6, 39.76, 44),
            (403, 99, -4, 38.7, 43),
            (415, 100.5, -2, 33.0, 36),
            (427, 102.0, -1.0, 20, 23),
        ]
        cuff = [
            (423, 101.4, -1.61, 21.7, 23.5),
            (425, 101.77, -1.7, 21.8, 23.2),
            (443, 106, 2, 20, 21),
            (445, 106.4, 2.3, 20.2, 21.4),
        ]
    else:
        guide = [
            (234, 64, 7, 2, 3),
            (237, 66, 7, 11, 14),
            (247, 71, 7, 17, 22),
            (266, 76, 4, 21, 26),
            (287, 79, 3, 22, 27),
            (318, 81, 2, 21, 25),
            (335, 82, 2, 21.5, 25),
            (349, 84, 1, 23, 25.4),
            (356, 88, 1, 26.21, 30),
            (361, 89, 1, 25.7, 30),
            (372, 91, 1, 21.8, 24.0),
            (381, 91, 1, 28.3, 31.8),
            (388, 91, 1, 27.67, 31),
            (394, 92, 2, 21.57, 23.93),
            (401, 95, 4, 27.3, 29.5),
            (407, 95, 5, 25.1, 25.4),
            (416, 96, 6, 18.34, 20),
        ]
        cuff = [
            (411, 96, 5.7, 20.3, 21.2),
            (414, 96, 6, 20, 21),
            (423, 97, 7, 19.55, 20.16),
            (439, 100.0, 8, 19.39, 20.7),
            (441, 100.4, 8.4, 19.55, 21.1),
        ]

    def surface(table, trimming):
        p = angles(120 if bob else 160)
        t = rows(17 if trimming else 77)
        v = table[0][0] + (table[-1][0] - table[0][0]) * t
        x, d, w, r = sample(table, v)
        if not trimming:
            envelope = gauss(t - 0.139, 0.104)
            w = w + (0.755 if bob else 1.813) * envelope
            r = r + (1.44 if bob else 1.67) * envelope
        f = np.cos(p)
        u = np.sin(p)
        offset = -w * u * weight(0.194 * t + 0.022)
        if trimming:
            off = ribbing(p, t, 29 if bob else 34) * (0.553 if bob else 0.619) + 0.284 * np.cos(
                2 * pi * t
            )
            offset = -w * u * 0.194
        elif bob:
            phi = p + 0.267 * t + 0.25 * np.sin(p * 2 + 1.8 * t)
            off = gauss(t - 0.893, 0.133) * (
                2.016 * np.cos(13 * phi + s * 0.831) + 1.31 * np.cos(9 * p + 4 * t + 0.5)
            )
            off += gauss(t - 0.113, 0.235) * (
                0.94 * np.sin(13 * p + s * 0.46) + 0.867 * np.cos(8 * phi)
            )
            off += 0.934 * np.sin(6 * phi - 0.534 * s) * np.sin(t * pi)
            offset += 1.73 * gauss(t - 0.93, 0.112) * np.cos(4 * p + 1)
        else:
            off = 1.291 * ribbing(p, t, 30) + 0.511 * np.sin(6 * p + s * t) * np.sin(pi * t)
            offset += gauss(t - 0.821, 0.194) * (
                3.51 * np.sin(p + 1.7 * s + t * 18) + 1.96 * np.sin(2 * p + 3.51 * s + t * 14)
            )
        q = vec(s * (x + (w + off) * u), d + (r + off) * f, v + offset)
        # Optional extra cloth below the elbow. Alter the paper pattern
        # before cutting, skinning and sewing the return and both cuffs.
        extension = getattr(a, "cuff_drop_m", 0.0)
        if extension:
            forearm = (a.block.wrist - a.block.elbow) * np.array([s, 1.0, 1.0])
            advance = extension / a.scale / np.linalg.norm(forearm)
            ease = 1.0 if trimming else smooth((t - 0.425) / 0.558)[..., None]
            q += (advance * ease) * forearm
        return q

    def arm(q):
        return a.sleeve(q, s)

    from armscye import prepare, overcast

    q, skin = prepare(a, s, surface(guide, False))
    facing(
        a,
        "Lantern" + side(s) if bob else "Bunched sleeve" + side(s),
        q,
        material,
        skin,
        sub=int(bob),
        thickness=0.91,
        flip=s > 0,
        sim=True,
    )
    overcast(a, s, q, material)
    # Hem is turned in towards the wrist; the inner lip finishes just
    # above the wrist bones instead of leaving an open cylinder.
    end = q[-1]
    q = surface(cuff, True)
    if hasattr(a, "shape_band"):
        q = a.shape_band(a, s, q)
    facing(a, "Smocked cuff" + side(s), q, trim, arm, sub=1, thickness=1.31, flip=s > 0)
    for j in (0, -1):
        edge = np.concatenate((q[j], q[j, :1]))
        piping(a, "Fold", edge, 0.823, trim, arm, axis=(0, 0, 1))
    center = q[-1].mean(0)
    inside = center + (q[-1] - center) * [0.902, 0.899, 0.971] - [0, 0, 1.749]
    hem = np.stack(
        (
            q[-1],
            0.589 * q[-1] + 0.411 * inside + [0, 0, 0.564],
            inside,
            inside - [0, 0, 4.2],
            end + (end.mean(0) - end) * 0.042,
            end + (end.mean(0) - end) * 0.039 - [0, 0, 4.53],
        )
    )
    facing(a, "Cuff return" + side(s), hem, trim, arm, 1, 1.21, flip=s > 0)


def dress(a):
    neckline(a)
    if not a.male:
        women(a)
    elif a.suit:
        from tailor import Tailor

        Tailor(a).dress()
    elif a.host:
        from izakaya import pub

        pub(a)
    from trousers import dress_bottom

    dress_bottom(a)
