"""The proprietor's indigo wrap, rolled sleeves and undyed duck apron."""

from math import pi
import numpy as np
from mathutils.bvhtree import BVHTree
from actor import side
from shapes import vec, grid, sample, smooth, gauss, weight, unit, ball
from needle import cloth, ring, closed, facing, piping, section, angles, rows
from lasts import join

# height, half width, front, back
WRAP = [
    (206, 53, 56, -56),
    (217, 61, 64, -61),
    (234, 78, 69, -65),
    (246, 105, 73, -69),
    (266, 149, 82, -76),
    (289, 160, 92, -83),
    (317, 143, 105, -91),
    (342, 126, 114, -92),
    (389, 118, 119, -89),
    (423, 118, 121, -82),
    (443, 121, 122, -78),
    (456, 124, 121, -77),
    (468, 122, 119, -74),
    (485, 105, 106, -63),
    (507, 108, 104, -72),
    (535, 118, 109, -82),
    (575, 129, 119, -91),
    (598, 132, 120, -94),
]
APRON = [
    (478, 109, 111, -65),
    (487, 110, 110, -67),
    (506, 113, 113, -75),
    (527, 121, 118, -84),
    (551, 131, 126, -91),
    (599, 139, 136, -101),
    (633, 143, 133, -92),
    (667, 144, 123, -79),
    (712, 146, 116, -78),
    (743, 149, 114, -78),
]


def project(table, x, v, back=False):
    w, f, b = sample(table, v)
    return (f + b) / 2 + (-1 if back else 1) * (f - b) * 0.5 * weight(1 - (x / w) ** 2) ** 0.369


def cross(a, cloth_band, panels, indices):
    for s in (-1, 1):
        # At the crossing, the outer left collar covers the right.
        v = 211.1 + (271.8 if s > 0 else 132.9) * rows(66)
        u = np.linspace(-1, 1, 26)[None]
        (x0,) = sample(
            [
                (210, 48.2),
                (239, 49.6),
                (267, 38.4),
                (290, 25.16),
                (326, 2.21),
                (397, -42.3),
                (460, -74.23),
                (481, -83.2),
                (499, -86.33),
            ],
            v,
        )
        width = 8.92 + 10.121 * smooth((v - 210) / 55.0)
        if s < 0:
            width *= 1 - 0.61 * smooth((v - 299) / 43)
        x = s * (x0 + u * width)
        d = (
            project(WRAP, x, v)
            + 3.135
            + 1.11 * smooth((v - 221.0) / 51.0)
            + (1.56 + 2.26 * s) * gauss(v - 327, 30)
            + 1.211 * np.cos(u * 1.57)
        )
        if s < 0:
            d -= 18.6 * smooth((v - 309) / 17)
        else:
            d -= 15.0 * smooth((v - 456.0) / 26.0)
        q = vec(x, d, v + 4.1 * gauss(v - 210.7, 32.4))
        indices.extend((np.asarray(grid(*q.shape[:2], loop=False)) + len(panels)).tolist())
        panels.extend(q.reshape(-1, 3))
        facing(a, "Wrap collar" + side(s), q, cloth_band, a.torso, 1, 3.61, loop=False, flip=s > 0)
        for j in [1, -2]:
            piping(a, "Lockstitch", q[:, j], 0.718, cloth_band, a.torso)


def rolled(a, s, indigo, trim):
    tag = side(s)
    guide = [
        (264, 145, -8, 3, 10),
        (268, 149, -7, 11, 24),
        (277, 148, -7, 18, 32),
        (290, 147, -8, 28, 43),
        (322, 146, -6, 40, 53),
        (357, 151, -5, 48, 59),
        (386, 162, -3, 50, 60),
        (399, 165, -3, 47, 55),
        (415, 171, 0, 44, 52),
        (434, 178, 3, 39, 43),
    ]
    v = 264 + 170 * rows(51)
    p = angles(72)
    u, f = np.sin(p), np.cos(p)
    x, d, w, r = sample(guide, v)

    def arm(q):
        return a.sleeve(q, s)

    crease = gauss(v - 408, 47) * (
        0.832 * np.sin(9 * p - 0.03 * v) + 1.172 * np.sin(6 * p - 0.05 * v + s)
    )
    off = crease + 1.88 * gauss(v - 386.0 - 16 * f, 23) * np.sin(0.166 * v + np.cos(2 * p))
    q = vec(s * (x + (w + off) * u), d + (r + off) * f, v - u * w * 0.173)
    from armscye import prepare, overcast

    q, skin = prepare(a, s, q)
    facing(a, "Indigo sleeve" + tag, q, indigo, skin, 1, 1.98, flip=s > 0, sim=True)
    overcast(a, s, q, indigo)
    from armscye import dart

    dart(a, s, q, skin, 64, trim)
    # Turn a strip back on itself instead of capping a cylinder.
    k = rows(32)
    w, v = sample(
        [
            (0, 39, 447),
            (0.08, 48, 447),
            (0.147, 51, 443),
            (0.28, 51.56, 434),
            (0.41, 51.7, 413),
            (0.508, 49.8, 404),
            (0.601, 45, 400),
            (0.71, 40, 401),
            (0.881, 37, 418),
            (1.0, 38.4, 443),
        ],
        k,
    )
    slope = 1.643 * np.sin(3 * p + 1.1 * s)
    q = vec(
        s * (164.34 + (v - 395.0) * 0.338 + (w + 0.56 * np.sin(4 * p)) * u),
        (w * 1.197 + 0.93 * np.sin(5 * p)) * f,
        v - 0.361 * w * u + slope,
    )
    ring(a, "Kitchen cuff" + tag, q, trim, arm)
    # Fold back along the inside of the rolled cotton. A filled cap
    # would intersect the arm whenever the wrist turned palm-up.
    q1 = q[-1:]
    q2 = q[5:6]
    inside = q1 * (1.0 - k[..., None]) + q2 * k[..., None]
    facing(a, "Inside turn-up" + tag, inside, indigo, arm, 1, 0.83, flip=s < 0)
    piping(a, "Turn-up", join(q[18]), 0.847, indigo, arm, axis=(0, 0, 1))


def fitted_brace(q, wrap):
    # Trace back towards the axis of the torso. The rays fan upward over the shoulder,
    # and meet the cuff line vertically without folding the strap back.
    x, d, v = q.reshape(-1, 3).T
    z = v + (315.0 - v) * smooth((315.0 - v) / 68)
    start = vec(x, np.zeros_like(x), z)
    axis = unit(q.reshape(-1, 3) - start)
    for i, (p, ray) in enumerate(zip(start, axis)):
        hit = wrap.ray_cast(p + ray * 241.0, -ray)
        if hit[0] is None:
            continue
        dist = 5.125 + 1.316 * gauss(v[i] - 427, 37) - 9.61 * smooth((v[i] - 471) / 14)
        start[i] = np.array(hit[0]) + ray * dist
    t = start.reshape(q.shape)
    for j in range(2):
        t[1:-1] = t[1:-1] * 0.523 + 0.2385 * (t[:-2] + t[2:])
    return t


def apron(a, duck, trim, cord, wrap):
    # Straps lie on the back, over the acromion and on the chest. The
    # cloth shoulder is a smooth arc with no hard right-angle turn.
    for s in [-1, 1]:
        t = rows(99)
        y, x, d = sample(
            [
                (0, 486, 65.3, 84),
                (0.224, 357, 79, 92),
                (0.37, 277, 84, 64),
                (0.431, 246.5, 81, 42),
                (0.502, 234, 79, 0),
                (0.566, 245, 78, -39),
                (0.639, 277, 80, -66),
                (0.812, 383, 74, -78),
                (1.0, 487, 63, -56),
            ],
            t,
        )
        u = np.linspace(-1, 1, 13)[None]
        x = x + 10.23 * u + 1.22 * np.sin(12 * t + s)
        front = smooth((0.443 - t) / 0.036)
        back = smooth((t - 0.555) / 0.071)
        d = (
            d * (1 - front - back)
            + (project(WRAP, x, y) + 3.18) * front
            + (project(WRAP, x, y, True) - 2.71) * back
        )
        y = y + 4.71 * u * gauss(t - 0.502, 0.109)
        d += 0.943 * np.cos(2.484 * u) * np.cos(pi * t)
        d += np.cos(pi * t) * (1.71 * gauss(y - 464, 14) - 15.46 * smooth((y - 466) / 18))
        q = fitted_brace(vec(x * s, d, y), wrap)
        facing(a, "Brace" + side(s), q, duck, a.torso, 1, 2.84, flip=s < 0, loop=False)
        for j in (1, -2):
            piping(a, "Chain stitch", q[:, j], 0.493, cord, a.torso)
    hard = "Pelvis"

    def hang(q):
        x, _, v = q.reshape(-1, 3).T
        go = smooth((v - 493) / 153.0)
        knee = smooth((v - 685) / 153.0)
        l = smooth((x + 66) / 132)
        return dict(
            Pelvis=1 - go,
            **{
                "Thigh.L": l * (go - knee),
                "Thigh.R": (1 - l) * (go - knee),
                "Shin.L": l * knee,
                "Shin.R": (1 - l) * knee,
            },
        )

    t = rows(69)
    p = np.linspace(-2.257, 2.257, 118)[None]
    v = 493.0 + 250 * t
    w, f, b = sample(APRON, v)
    q = section(p, v, w, f, b, 0.731)
    wavy = 1.527 * np.cos(11 * p + t * 4.1) + 2.013 * np.cos(7 * p - t * 1.9) * gauss(t - 0.126, 0.086)
    q = q + vec(np.sin(p), np.cos(p), 0) * (3.26 + wavy)[..., None]
    q[..., 2] += t**2 * (3.58 * np.cos(p * 2) + 2.31 * np.sin(3 * p + 0.81))
    facing(a, "Full apron", q, duck, hang, 1, 2.09, loop=False, sim=True, parts=2)
    trim_q = q[-4:] + vec(np.sin(p), np.cos(p), 0) * 1.68
    facing(a, "Apron binding", trim_q, trim, hang, 1, 1.92, loop=False)
    piping(a, "Binding stitch", trim_q[0], 0.61, cord, hang, axis=(0, 0, 1))
    for s in [-1, 1]:
        # Squared patch pockets with a pocket bag and double stitched hem.
        u = np.linspace(0.0, 1.0, 25)[None]
        t = rows(29)
        x = (43.1 + 72.3 * u) * (1 + 0.081 * t)
        y = 564 + 102.43 * t - 4.6 * (gauss(u, 0.086) + gauss(1 - u, 0.086)) * t**6
        d = project(APRON, x, y) + 11.97 + 2.346 * np.sin(pi * u) + 1.26 * u
        q = vec(s * x, d, y)
        facing(a, "Patch pocket" + side(s), q, trim, hang, 1, 2.151, flip=s > 0, loop=False)
        for j in (0, -1, 4):
            piping(a, "Pocket stitch", q[j] + [0, 0.92, 0], 1.141 if j != 4 else 0.871, cord, hang)
        for j in (0, -1):
            piping(a, "Pocket binding", q[:, j], 0.846, duck, hang)
    p = angles(103)
    t = rows(18)
    z = 479.0 + 31.16 * t
    w, f, b = sample(APRON, z)
    belt = section(p, z, w + 4.0, f + 6.0, b - 6.0, 0.75)
    belt[..., 1] += np.cos(p) * (0.711 * np.cos(4 * pi * t) + 1.173 * np.sin(3 * pi * t))
    facing(a, "Waistband", belt, trim, hard, 1, 3.12)
    for j in [0, -1]:
        piping(a, "Rolled canvas", join(belt[j]), 1.612, duck, hard, axis=(0, 0, 1))
    for s in (-1, 1):
        t = rows(26)
        u = np.linspace(-1, 1, 21)[None]
        x = 107 * t
        z = 500 - 17.3 * t + 6.131 * u
        q = vec(s * x, project(APRON, x, z) + 11.2 + 1.4 * np.cos(2.2 * u), z)
        facing(a, "Binding tail", q, duck, hard, 1, 2.83, loop=False, flip=s < 0)
        # Loops and hanging ends are separate folded strips.
        t = rows(47)
        x = 8.0 + (18.1 + 3.92 * s) * t + 14.1 * u * (0.92 + 0.088 * t)
        z = 505.73 + (111 + 4.7 * s) * t - 2.48 * u
        d = (
            project(APRON, x, z)
            + 14.15
            + 4.3 * np.sin(t * 3.1 + 0.38 * s)
            + 1.414 * np.cos(3.61 * u + 2 * t)
        )
        q = vec(x * s, d, z)
        facing(a, "Ribbon" + side(s), q, duck, hang, 1, 2.51, loop=False, flip=s > 0, sim=True, parts=1)
        piping(a, "Tie hem", q[-3], 0.641, cord, hang)
        u = np.linspace(0, 2 * pi, 35, endpoint=False)[None]
        x = 3.4 + 46 * t
        d = (
            project(APRON, x, 503.81 + 31.1 * t)
            + 11.14
            + 8.21 * np.sin(pi * t)
            + 6.96 * np.cos(u) * (0.44 + 0.47 * t)
        )
        v = 503.81 + 28.61 * t**1.45
        q = vec(s * x - 0.733 * s * np.sin(u) * (7 + 7 * t), d, v + np.sin(u) * (10.73 + 4.46 * t))
        facing(a, "Loop" + side(s), q, trim, hard, 1, 2.151, flip=s < 0)
    for i in range(3):
        knot = ball([7.41 - 7.31 * i, 126.4, 503.7], [5.41, 17.61, 14.47], 24, 25)
        knot[..., 0] += 1.11 * np.sin(knot[..., 2] * 0.146 + i)
        closed(a, "Apron knot", knot, trim, hard)


def pub(a):
    indigo = cloth("Indigo", "28243b", "linen")
    dark = cloth("Rolled indigo", "312e47", "linen")
    duck = cloth("Duck", "d6ae8b", "linen")
    trim = cloth("Canvas", "d8b18f", "linen")
    cord = cloth("Twill", "be8c60")
    panels = []
    indices = []
    for s in (-1, 1):
        t = rows(84)
        v = 210.4 + 387.6 * t
        w, f, b = sample(WRAP, v)
        (opening,) = sample(
            [(208, 49.0), (239, 48.6), (271, 32.7), (312, 3.41), (362, -20), (452, -28), (594, -22)], v
        )
        phi = np.arcsin(opening / w)
        p = phi + (pi - phi) * np.linspace(0.0, 1.0, 73)[None]
        q = section(p, v, w, f, b, 0.758)
        q[..., 0] *= s
        q[..., 2] += 19.8 * np.maximum(np.cos(p), 0) ** 4 * gauss(v - 210.0, 37)
        gather = gauss(v - 463, 31.8) * (
            2.67 * np.sin(21 * p + 0.038 * v) + 1.7 * np.cos(7 * p - 0.064 * v)
        )
        gather += gauss(v - 362.0 - 54 * np.sin(p), 33) * 1.97 * np.sin(18 * p + v * 0.036)
        q += vec(s * np.sin(p), np.cos(p), 0) * (gather + 1.022 * s * gauss(p, 0.51))[..., None]
        q[..., :2] *= (1.0 - 0.132 * smooth((v - 465.0) / 45.0))[..., None]
        indices.extend((np.asarray(grid(*q.shape[:2], loop=False)) + len(panels)).tolist())
        panels.extend(q.reshape(-1, 3))
        facing(a, "Jinbei" + side(s), q, indigo, a.torso, 1, 2.09, flip=s > 0, loop=False, sim=True)
        rolled(a, s, indigo, dark)
    cross(a, dark, panels, indices)
    apron(a, duck, trim, cord, BVHTree.FromPolygons(panels, indices))
