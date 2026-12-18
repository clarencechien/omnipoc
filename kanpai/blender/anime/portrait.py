"""Curved facial drawings, articulated expressions, and layered hair in head space."""

from performance import phrase, ease
import dynamics
import numpy as np
from math import pi, sin, cos, sqrt, exp, copysign
from random import Random
from model import obj, ball, rotate, move, key, ZERO
from craft import strip, lathe, hoop, surface, mesh
from cast import CAST, CREAM, RUST

INK = 0x271829
SKIN = dict(
    Lead=0xF3B48A, Senior=0xF9BD96, Bob=0xFFD1AC, Junior=0xFFC39C, Pony=0xFFD0AA, Host=0xE89F72
)
for who, skin in SKIN.items():
    CAST[who] = (*CAST[who][:3], skin)
CAST["Lead"] = (0x283552, 0x32201B, 0x64403A, SKIN["Lead"])
CAST["Bob"] = (0xC99374, 0x292035, 0x574058, SKIN["Bob"])
CAST["Pony"] = (0xF3A02D, 0x62272A, 0xA95637, SKIN["Pony"])
CAST["Junior"] = (0xFFF1D9, 0x632A20, 0xAE5832, SKIN["Junior"])
CAST["Senior"] = (0x756372, 0xC5B7AE, 0xFFF4D8, SKIN["Senior"])


def line(p, c, points, name="Ink", r=0.002):
    return strip(p, c, points, r, name, n=6, steps=3)


def ribbon(p, c, name, fn, n=22):
    verts = [fn(2 * k / n - 1, i) for k in range(n + 1) for i in (0, 1)]
    return mesh(p, name, verts, [(j, j + 2, j + 3, j + 1) for j in range(0, 2 * n, 2)], c)


# Facial planes change at the cheek, jaw and chin. The nose is part of the face.
PROFILE = [
    (-0.219, 0.015, 0.021, -0.104),
    (-0.214, 0.056, 0.051, -0.088),
    (-0.198, 0.089, 0.094, -0.055),
    (-0.163, 0.126, 0.127, -0.032),
    (-0.125, 0.144, 0.146, -0.021),
    (-0.083, 0.156, 0.162, -0.007),
    (-0.048, 0.164, 0.177, 0.002),
    (0.015, 0.163, 0.181, 0.007),
    (0.065, 0.164, 0.179, 0.009),
    (0.116, 0.159, 0.164, 0.014),
    (0.165, 0.138, 0.141, 0.017),
    (0.204, 0.086, 0.087, 0.018),
    (0.224, 0.024, 0.029, 0.018),
]


def profile(z):
    for i, ((z0, *a), (z1, *b)) in enumerate(zip(PROFILE, PROFILE[1:])):
        if z <= z1:
            t = (z - z0) / (z1 - z0)
            za, *before = PROFILE[max(0, i - 1)]
            zb, *after = PROFILE[min(len(PROFILE) - 1, i + 2)]
            return tuple(
                x
                + (y - x) * t * t * (3 - 2 * t)
                + (z1 - z0)
                * t
                * (1 - t)
                * ((y - u) / (z1 - za) * (1 - t) - (v - x) / (zb - z0) * t)
                for x, y, u, v in zip(a, b, before, after)
            )
    return PROFILE[-1][1:]


def nose(x, z):
    # Bridge, lobule, lateral cartilages and paired alar sulci.
    def lobe(cx, cz, wx, wz):
        return exp(-(((abs(x) - cx) / wx) ** 2) - ((z - cz) / wz) ** 2)

    return (
        0.021 * lobe(0, -0.028, 0.023, 0.061)
        + 0.046 * lobe(0, -0.069, 0.030, 0.026)
        + 0.027 * lobe(0.029, -0.076, 0.014, 0.016)
        - 0.006 * lobe(0.044, -0.079, 0.008, 0.012)
        + 0.006 * lobe(0, -0.089, 0.009, 0.009)
    )


def front(x, z):
    w, d, y = profile(z)

    def bump(at, h, dx, dz):
        return exp(-(((abs(x) - at) / dx) ** 2) - ((z - h) / dz) ** 2)

    bone = 0.014 * bump(0.094, -0.065, 0.055, 0.047) + 0.010 * bump(0.069, 0.032, 0.054, 0.022)
    socket = 0.014 * bump(0.065, -0.007, 0.047, 0.032)
    lips = (
        0.009 * bump(0.017, -0.124, 0.039, 0.029)
        + 0.016 * bump(0, -0.192, 0.047, 0.023)
        + 0.003 * bump(0.008, -0.106, 0.005, 0.009)
        - 0.005 * bump(0.060, -0.108, 0.009, 0.022)
    )
    return y - d * max(0, 1 - (x / w) ** 2) ** 0.413 - nose(x, z) - bone + socket - lips


def pt(x, z, depth=0.002):
    return (x, front(x, z) - depth, z)


def eye(h, i, a, scene):
    who = a.who
    cute = who in ("Bob", "Pony")
    senior = who == "Senior"
    tracks = a.expression
    x0 = 0.064 if who != "Host" else 0.070
    z0 = -0.010 if who == "Lead" else (-0.016 if cute else -0.012)
    w = 0.035 if who == "Lead" else (0.041 if cute else 0.036)
    ht = {
        "Bob": 0.024,
        "Pony": 0.024,
        "Senior": 0.018,
        "Lead": 0.018,
        "Junior": 0.021,
        "Host": 0.018,
    }[who]
    slant = {
        "Bob": -0.003,
        "Pony": 0.005,
        "Junior": 0.002,
        "Lead": 0.002,
        "Host": 0.002,
        "Senior": -0.005,
    }[who]

    def coord(t, z, d=0.004):
        x = i * (x0 + w * t)
        return (x, front(x, z0) - d - 0.0115 * (1 - t * t) + 5.1 * z * z, z)

    pivot = obj("Lid pivot", (0, 0, z0), h)
    shut = obj("Smile crease", (0, 0, z0), h)
    over = lambda t: slant * t + ht * (1 - t * t) ** 0.72
    under = lambda t: slant * t - 0.74 * ht * (1 - t * t) ** 0.84
    # A curved eye surface bounds the iris optically. The eyelids travel over
    # the cornea, while the iris stays round in portrait space during blinks.
    points = []
    quads = []
    for col in range(37):
        t = col / 18 - 1
        for row in range(9):
            q = row / 8
            points.append(
                coord(
                    t,
                    under(t) + (over(t) - under(t)) * q,
                    0.005 + 0.0025 * (1 - t * t) * sin(pi * q),
                )
            )
            if col and row:
                j = len(points) - 1
                quads.append((j - 10, j - 1, j, j - 9))
    white = mesh(pivot, "Sclera", points, quads, 0xFFFAE9)
    white["optics"] = (i * x0, w, ht, float(who == "Lead"))
    gaze = obj("Gaze", ZERO, pivot)
    iris = 0x5D3531 if who != "Lead" else 0x254158
    # Layered limbal ring, pupil, honey crescent and paired catchlights.
    for j, (radius, hgt, z, c) in enumerate(
        [
            (0.59, 0.92, 0.12, INK),
            (0.49, 0.79, 0.08, iris),
            (0.396, 0.29, -0.30, 0xC67937 if who != "Lead" else 0x54899B),
            (0.303, 0.565, 0.22, 0x251724),
        ]
    ):

        def layer(t, f):
            u = radius * t - 0.09
            v = (z + (1 if f else -1) * hgt * sqrt(1 - t * t)) * ht
            return coord(u, max(under(u), min(over(u), v)), 0.0057 + j * 0.001)

        ribbon(gaze, c, "Iris", layer)
    for k in [1, -1]:
        t = -0.1 - i * 0.276 * k
        ball(
            gaze,
            coord(t, ht * (0.46 if k == 1 else -0.31), 0.011),
            (0.012, 0.005, 0.012) if k == 1 else (0.006, 0.004, 0.006),
            0xFFFCF5,
            "Glimmer",
        )
    # The coloured cutouts remain visible in Workbench. The film renderer
    # shades the limbus, pupil and two catchlights on the cornea instead.
    for child in gaze.children:
        child["preview_only"] = True
    # Blend a full lid from the mobile wet edge into the orbital rim.
    # The corneal margin tracks the animation while the outer loop stays put.
    for upper, arc in [(True, over), (False, under)]:

        def lid(opening, grin):
            pts = []
            for col in range(37):
                t = col / 18 - 1
                zz = arc(t) * opening + (1 - opening) * (0.014 * grin - 0.01)
                x, y, _ = coord(t, arc(t), 0.0065)
                for j in range(6):
                    q = j / 5
                    span = (1 - t * t) ** 0.55
                    ex = x + i * 0.007 * t * q
                    ez = (
                        z0
                        + zz
                        + (1 if upper else -1)
                        * q
                        * (0.005 + span * ((0.036 if upper else 0.026) - opening * 0.010))
                    )
                    ey = (
                        (1 - q) * y
                        + q * (front(ex, ez) + 0.004)
                        - (0.002 + 0.0042 * span) * sin(q * pi)
                    )
                    pts.append((ex, ey, ez))
            return np.asarray(pts)

        quads = [(k, k + 6, k + 7, k + 1) for k in range(216) if k % 6 < 5]
        base = lid(1, 0)
        ob = mesh(h, "Eyelid", base, quads, SKIN[who])
        ob.shape_key_add(name="Open")
        keys = []
        for label, grin in [("Blink", 0), ("Cheek lift", 1)]:
            keyblock = ob.shape_key_add(name=label, from_mix=False)
            keyblock.data.foreach_set("co", lid(0, grin).astype("f").ravel())
            keys.append(keyblock)
        for f, (smile, _, dx, dy, raise_brow, aperture) in enumerate(tracks, 1):
            t = (f - 1) / (scene.frame_end - 1)
            shutness = 1 - aperture * (1 - 0.065 * smile * (1 + i * sin(t * 9 + a.index)))
            for block, amount in zip(keys, (1 - smile, smile)):
                block.value = shutness * amount
                block.keyframe_insert("value", frame=f)
    line(
        pivot,
        0x422429,
        [
            (
                *coord(t, over(t), 0.008),
                (0.001 + 0.0028 * (t + 1) / 2) * (0.8 if not cute else 1.24),
            )
            for t in (-1, -0.82, -0.56, -0.22, 0.08, 0.39, 0.64, 0.84, 0.96, 1)
        ]
        + [(*coord(1.07, slant + 0.003, 0.007), 0.0002)],
    )
    line(
        pivot,
        0xCE8572,
        [
            (*coord(t, under(t), 0.007), 0.0012 if abs(t) < 0.8 else 0.0005)
            for t in (-1, -0.81, -0.5, 0, 0.45, 0.8, 1)
        ],
    )
    if cute:
        for t in (0.74, 0.86, 0.94):
            line(
                pivot,
                INK,
                [
                    (*coord(t, over(t), 0.009), 0.0017),
                    (*coord(t + 0.19, over(t) + 0.009, 0.008), 0.00016),
                ],
            )
    color = 0xBE735D
    line(
        shut,
        0x67312D,
        [
            (*coord(t, slant * t + 0.003 - 0.005 * t * t, 0.009), 0.00035 + 0.0021 * (1 - t * t))
            for t in (-1, -0.72, -0.39, 0, 0.53, 0.86, 1)
        ],
    )
    if senior or who == "Host":
        for j in range(2 if senior else 1):
            line(
                h,
                color,
                [
                    (*pt(i * x, z - 0.009 * j), r)
                    for x, z, r in [
                        (0.088, -0.056, 0.0003),
                        (0.111, -0.049, 0.0015),
                        (0.126, -0.041, 0.0005),
                    ]
                ],
            )
    brow = obj("Brow", ZERO, h)
    tilt = -0.010 if who == "Lead" else -0.004
    line(
        brow,
        0x897166 if senior else CAST[who][1],
        [
            (
                *pt(i * x, z + tilt * (x - 0.079) * 25, 0.006),
                r * (0.81 if cute else (1.43 if who == "Lead" else 1.3)),
            )
            for x, z, r in [
                (0.019, 0.037, 0.002),
                (0.032, 0.043, 0.006),
                (0.083, 0.048, 0.0055),
                (0.111, 0.042, 0.003),
                (0.131, 0.032, 0.0004),
            ]
        ],
    )
    if who == "Lead":
        follicles = Random(i + 44)
        for k in range(22):
            x = follicles.uniform(0.023, 0.094)
            z = (
                0.046
                + 0.005 * sin(x * 54 - 2.47)
                + tilt * (x - 0.079) * 25
                + follicles.uniform(-0.005, 0.002)
            )
            line(
                brow,
                0x38211D,
                [
                    (*pt(i * x, z - 0.004, 0.009), 0.0009),
                    (*pt(i * (x + 0.007), z + 0.004, 0.011), 0.0008),
                    (*pt(i * (x + 0.013), z + 0.003, 0.006), 0.00015),
                ],
                "Brow hair",
            )
    # The eyes acquire a target just before the head moves. Translate on the facial
    # tangent so the catchlights do not vanish into the cheek in a side view.
    for f, (smile, jaw, dx, dy, raise_brow, aperture) in enumerate(tracks, 1):
        t = (f - 1) / (scene.frame_end - 1)
        drift = 0.0021 * sin(13 * t + 1.8 * a.index) + i * 0.0011 * sin(6 * t)
        x = dx * w * 0.72 + drift * 0.58
        x += 0.0016 * ease(t, 0.488, 0.508) - 0.0017 * ease(t, 0.622, 0.654)
        move(gaze, t, (x, 0.435 * x * i - 0.001, dy * ht))
        aperture *= 1 - 0.065 * smile * (1 + i * sin(t * 9 + a.index))
        open_eye = ease(aperture, 0.001, 0.06)
        key(pivot, t, "scale", (1, 0.976 + 0.024 * open_eye, max(0.002, aperture)))
        move(pivot, t, (0, 0, z0 + (0.014 * smile - 0.01) * (1 - aperture)))
        move(shut, t, (0, 0, z0 + 0.014 * smile - 0.01))
        key(shut, t, "scale", (1, 0.75 + 0.25 * (1 - open_eye), 0.23 + 0.81 * smile))
        lift = 0.012 * raise_brow + 0.004 * smile + 0.0024 * sin(13 * t + a.index)
        asym = i * (0.006 * dx + 0.002 * sin(6.1 * t + a.index))
        move(brow, t, (0, -0.002, lift + asym))
        key(
            brow,
            t,
            "rotation_euler",
            (0, i * (0.091 * raise_brow + 0.041 * smile) + dx * 0.092, 0),
        )
    if who in ("Lead", "Senior"):
        frame = 0x835640 if senior else 0x4A3031

        def rim(t, offset=0):
            def curve(v):
                return v if senior else copysign(abs(v) ** 0.77, v)

            x = 0.071 + 0.059 * curve(cos(t))
            return (
                i * x,
                -0.190 + 0.31 * (x - 0.068) - offset,
                z0 - 0.001 + (0.041 if sin(t) > 0 else 0.044) * curve(sin(t)) + 0.06 * (x - 0.071),
            )

        strip(
            h,
            frame,
            [rim(pi * k / 24) for k in range(49)],
            0.0019 if senior else 0.0039,
            "Rim",
            steps=1,
        )
        line(
            h,
            0xFFDEA1,
            [(*rim(t, 0.005), r) for t, r in [(1.14, 0.0003), (0.77, 0.002), (0.43, 0.0003)]],
            "Glimmer",
        )
        line(
            h,
            frame,
            [(i * 0.129, -0.172, 0.016), (i * 0.161, -0.137, 0.015), (i * 0.175, -0.002, 0.014)],
            "Rim",
            0.0036,
        )
        # Double hinge pin, curved nose pads and fine gold lower bezel.
        if not senior:
            line(
                h,
                0xAB8062,
                [rim(pi * (1.11 + j * 0.039), 0.0034) for j in range(21)],
                "Rim",
                0.0012,
            )
        ball(h, (i * 0.014, -0.195, -0.041), (0.005, 0.011, 0.015), 0x805447, "Rim")
        ball(h, (i * 0.128, -0.172, 0.016), (0.012, 0.014, 0.012), 0xFBC578, "Stud")


def portrait(a, scene):
    who = a.who
    h = obj("Portrait", (0, -0.016, -0.014), a.mount["Head"])
    h.scale = (
        {
            "Lead": 0.765,
            "Junior": 0.745,
            "Pony": 0.717,
            "Bob": 0.768,
            "Senior": 0.794,
            "Host": 0.853,
        }[who],
        0.778,
        0.768 if who == "Lead" else (0.744 if who != "Host" else 0.79),
    )
    skin = SKIN[who]
    zs = sorted(set([q[0] for q in PROFILE] + [j * 0.005 for j in range(-42, 45)]))
    rows = []
    for z in zs:
        w, d, y = profile(z)
        row = []
        for j in range(128):
            u = 2 * pi * j / 128
            x = w * sin(u)
            row.append((x, front(x, z) if cos(u) > 0 else y - d * cos(u), z))
        rows.append(row)
    a.expression = [phrase(a, scene, k / (scene.frame_end - 1)) for k in range(scene.frame_end)]
    if who == "Lead":
        a.expression = [
            (smile, jaw, dx, dy, raise_brow, aperture * (1 - 0.37 * smile - 0.08 * jaw))
            for smile, jaw, dx, dy, raise_brow, aperture in a.expression
        ]
    from expression import sculpt

    sculpt(a, scene, h, rows, skin, front)
    for i in (-1, 1):
        eye(h, i, a, scene)
        # Raised ear helix, antihelix and lobe in front of the concha.
        if who != "Bob":
            for q in range(2):
                line(
                    h,
                    skin if not q else 0xF5A383,
                    [
                        (
                            i * (0.168 + (0.018 - 0.007 * q) * sin(t)),
                            -0.022 - 0.002 * q,
                            -0.056 + (0.036 - 0.011 * q) * cos(t),
                            0.0031 - 0.0011 * q,
                        )
                        for t in (-0.55, 0.01, 0.74, 1.53, 2.22, 2.93, 3.21)
                    ],
                    "Helix",
                )
        ball(
            h,
            (i * 0.16, 0.028 if who == "Bob" else -0.001, -0.058),
            (0.061, 0.048, 0.093),
            skin,
            "Ear",
        )
        ball(
            h,
            (i * 0.17, 0.012 if who == "Bob" else -0.019, -0.055),
            (0.028, 0.017, 0.055),
            0xDA8066,
            "Concha",
        )
        if who in ("Pony", "Bob"):
            ball(h, (i * 0.17, -0.021, -0.101), (0.021,) * 3, 0xFFDB85, "Stud")
            if who == "Bob":
                rotate(hoop(h, (i * 0.171, -0.018, -0.124), 0.019, 0.0027, 0xFCD072, "Stud"), x=90)
        line(
            h,
            0x73362A,
            [
                (*pt(i * x, z), r)
                for x, z, r in [
                    (0.008, -0.088, 0.0012),
                    (0.018, -0.084, 0.0027),
                    (0.026, -0.087, 0.0008),
                ]
            ],
        )
    if who in ("Bob", "Pony", "Junior", "Lead"):
        spots = Random(who + " freckles")
        for k in range(60):
            x = spots.uniform(-0.117, 0.117)
            z = -0.067 - 0.014 * spots.random() - 0.009 * abs(x) / 0.117
            r = spots.uniform(0.0011, 0.0027)
            ball(h, pt(x, z, 0.0014), (r, r, r), 0xDF8C6A, "Freckle")
    if who in ("Lead", "Senior"):
        line(
            h,
            0x322335,
            [(-0.017, -0.207, 0.006), (0, -0.209, 0.012), (0.017, -0.207, 0.006)],
            "Rim",
            0.005,
        )
    hair_root = obj("Hair follow", ZERO, h)
    locks = []
    hair_root.scale = (0.965, 0.978, 0.9)
    hair(hair_root, who, locks)
    dynamics.hair(a, locks, scene.name == "30b")
    if who == "Lead":
        # Delicate flyaways at the temple and a loose lock across the part.
        for i in (-1, 1):
            for k in range(3):
                y = -0.097 + 0.017 * k
                line(
                    hair_root,
                    0xABA29C,
                    [
                        (i * 0.146, y, 0.107, 0.0006),
                        (i * 0.177, y - 0.005, 0.069, 0.0022),
                        (i * 0.18, y + 0.013, 0.009, 0.0003),
                    ],
                    "Strand",
                )


def hair(h, who, locks):
    _, c, lit, _ = CAST[who]
    bob = who == "Bob"
    rng = Random(who)
    rows = []
    for k in range(20):
        t = k / 19
        row = []
        for j in range(64):
            a = j * pi / 32
            face = max(0, -sin(a))
            b = (2.45 - 1.47 * face**2.9) * (1 - t) + 0.02
            r = sin(b)
            z = 0.049 + 0.232 * cos(b)
            if bob and b > 1.5:
                r = max(0.99 + 0.03 * sin(9 * a), r)
                z -= 0.106 * (1 - t) ** 5
            row.append((0.194 * r * cos(a), 0.014 + 0.201 * r * sin(a), z))
        rows.append(row)
    surface(h, "Hair", rows, c)
    # Fill the crown beneath the individual sweeps in profile.
    ball(h, (0, 0.007, 0.187), (0.281, 0.286, 0.186), c, "Hair")

    def lock(path, tone=c, lift=False, parent=h, softness=None):
        # Vary width and sweep so the part reads as overlapping locks. The
        # shader follows each ring's angular and longitudinal coordinates.
        if lift:
            path = [
                (x, y, z, r * (1 + 0.16 * sin(k * 2.5))) for k, (x, y, z, r) in enumerate(path)
            ]
        o = strip(parent, tone, path, name="Tress", n=10, steps=5)
        # Comb each cross section into a blade lying on the skull. Keep
        # the tapered sides broad and gently flute the exposed surface.
        pts = np.array([v.co[:] for v in o.data.vertices]).reshape(-1, 10, 3)
        axis = pts.mean(axis=1, keepdims=True)
        strands = pts - axis
        normal = axis - np.array([0, 0.013, 0.045])
        tangent = np.gradient(axis, axis=0)
        tangent /= np.maximum(1.0e-8, np.linalg.norm(tangent, axis=2, keepdims=True))
        normal -= (normal * tangent).sum(2, keepdims=True) * tangent
        normal /= np.maximum(1.0e-8, np.linalg.norm(normal, axis=2, keepdims=True))
        across = (strands * normal).sum(2, keepdims=True) * normal
        comb = axis + 1.16 * (strands - across) + 0.49 * across
        o.data.vertices.foreach_set("co", comb.astype("f").ravel())
        o.data.update()
        if softness is None:
            softness = rng.uniform(0.71, 1.13)
        delta = np.array(parent.location) if parent != h else np.zeros(3)
        locks.append((o, delta + path[0][:3], delta + path[-1][:3], softness))

    if who == "Host":
        lathe(
            h,
            "Hachimaki",
            CREAM,
            [
                (0.054, 0.182, 0.191, 0.008),
                (0.062, 0.199, 0.213, 0.014),
                (0.128, 0.192, 0.204, 0.018),
                (0.167, 0.171, 0.182, 0.023),
                (0.19, 0.147, 0.158, 0.025),
            ],
        )
        for j in range(3):
            hoop(h, (0, 0.016, 0.073 + j * 0.022), 0.199 - j * 0.003, 0.003, 0xD6B28E).scale.y = (
                1.064
            )
        for i in (-1, 1):
            lock(
                [
                    (i * 0.099, 0.096, 0.114, 0.035),
                    (i * 0.213, 0.127, 0.079, 0.027),
                    (i * 0.25, 0.114, 0.016, 0.013),
                    (i * 0.273, 0.117, 0.006, 0.001),
                ],
                CREAM,
            )
        for j in range(8):
            x = 0.033 * (j - 3.5)
            lock(
                [
                    (x, -0.006, 0.183, 0.043),
                    (x, -0.017, 0.257, 0.032),
                    (x + 0.049, 0.008, 0.278 + 0.018 * cos(j), 0.001),
                ]
            )
        return
    # Curved silhouette at the nape and around the ears.
    for j in range(25):
        a = j * pi / 24
        shift = rng.uniform(-0.07, 0.07)
        ztip = rng.uniform(-0.166, -0.105) if not bob else rng.uniform(-0.26, -0.199)
        if who in ("Lead", "Junior", "Senior"):
            ztip += 0.077 * abs(cos(a)) ** 3
        path = []
        for b, z, r, w in [
            (0, 0.242, 0.09, 0.034),
            (0.08, 0.186, 0.157, 0.036),
            (0.14, 0.038, 0.19, 0.026),
            (0.2, -0.045, 0.184 if bob else 0.165, 0.022),
            (0.31, ztip, 0.184 if bob else 0.116, 0.001),
        ]:
            theta = a + (shift + b * 0.65 + 0.15 * cos(10 * b + 3 * a)) * sin(a)
            path.append((r * cos(theta), 0.021 + r * sin(theta), z, w))
        lock(path)
    if who == "Pony":
        p = obj("Ponytail", (0, 0.175, 0.154), h)
        ball(p, ZERO, (0.134, 0.111, 0.134), RUST)
        for j in range(10):
            x = (j - 4.5) * 0.014
            z = rng.uniform(-0.455, -0.33)
            lock(
                [
                    (x * 0.4, 0, 0, 0.018),
                    (x, 0.088, 0.073, 0.034),
                    (x * 1.15, 0.159, 0.041, 0.041),
                    (x * 1.3, 0.202, -0.081, 0.036),
                    (x + 0.038, 0.228, z * 0.79, 0.022),
                    (x + 0.13, 0.195, z, 0.001),
                ],
                parent=p,
                softness=1.19,
            )

    for i in (-1, 1):
        for j in range(5):
            x = 0.147 + 0.01 * j
            z = rng.uniform(-0.27, -0.212) if bob else rng.uniform(-0.114, -0.046)
            if who == "Pony" and j == 0:
                z = -0.221
            side = 0x543633 if who == "Lead" and j == 2 else c
            if who in ("Lead", "Senior", "Junior"):
                z += 0.049 if j > 1 else 0.014
            path = [
                (i * 0.101, -0.068, 0.184, 0.044),
                (i * x, -0.123 + 0.021 * j, 0.116, 0.032),
                (i * (x + 0.009), -0.121 + 0.026 * j, 0.043, 0.024),
                (i * (x + 0.006), -0.098 + 0.026 * j, z * 0.53, 0.013),
                (i * (x - 0.001), -0.074 + 0.028 * j, z, 0.001),
            ]
            lock(path, side, j % 2 == 0)
    split = {"Lead": 0.043, "Junior": -0.054, "Pony": -0.043, "Senior": -0.082, "Bob": 0.016}[who]
    for j in range(0 if who == "Lead" else 13):
        x = (j - 6) * 0.026 + rng.uniform(-0.006, 0.006)
        u = x / 0.16
        side = 1 if x > split else -1
        z = {"Pony": 0.038, "Junior": 0.032, "Lead": 0.066, "Senior": 0.112, "Bob": 0.053}[who]
        z += rng.uniform(-0.026, 0.026) - abs(u) ** 3 * 0.046
        v = rng.uniform(0.003, 0.039) if who in ("Junior", "Lead") else 0.004
        if who in ("Lead", "Junior", "Senior"):
            z += dict(Lead=0.023, Junior=0.001, Senior=0.013)[who] * (1 - abs(u))
        root = split * 0.77 + x * 0.48
        sweep = (
            0.012 if bob else (0.027 if who == "Senior" else 0.059 + rng.uniform(-0.016, 0.021))
        )
        lock(
            [
                (root, 0.021, 0.176, 0.044),
                (root, -0.048, 0.209 + v, 0.049),
                (x * 0.76 - side * sweep * 0.69, -0.144 + 0.038 * u * u, 0.191 + v, 0.043),
                (x, -0.179 + 0.075 * u * u, 0.12 + v, rng.uniform(0.021, 0.036)),
                (x + side * sweep, -0.191 + 0.106 * u * u, z, 0.0006),
            ],
            c,
            j % 3 != 2,
        )
    if who == "Lead":
        # Sculpt the crest over the part, with a shorter upsweep at the right temple.
        for j in range(13):
            t = j / 12
            lock(
                [
                    (0.084 - 0.035 * t, -0.041, 0.175, 0.038),
                    (0.065 - 0.059 * t, -0.114, 0.183 + 0.034 * t, 0.046),
                    (0.027 - 0.049 * t, -0.163, 0.21 + 0.031 * t, 0.043),
                    (-0.054 - 0.032 * t, -0.174 + 0.056 * t, 0.198 + 0.011 * t, 0.044),
                    (-0.102 - 0.028 * t, -0.151 + 0.043 * t, 0.12 + 0.061 * t, 0.046),
                    (-0.14 - 0.032 * t, -0.118 + 0.064 * t, 0.077 + 0.057 * t, 0.035),
                    (-0.142 - 0.046 * t, -0.119 + 0.073 * t, 0.032 + 0.118 * t, 0.002),
                ],
                c,
                False,
                softness=0.81,
            )
        for j in range(8):
            t = j / 7
            lock(
                [
                    (0.052, 0.03, 0.178, 0.043),
                    (0.07, -0.093, 0.174, 0.048),
                    (0.098 + 0.028 * t, -0.124 + 0.059 * t, 0.162 + 0.021 * t, 0.043),
                    (0.145 + 0.035 * t, -0.10 + 0.064 * t, 0.109 + 0.011 * t, 0.039),
                    (0.161 + 0.01 * t, -0.061 + 0.053 * t, 0.058 + 0.011 * t, 0.016),
                    (0.16 + 0.019 * t, -0.02 + 0.059 * t, 0.012 + 0.061 * t, 0.001),
                ]
            )
        return
    if who == "Senior":
        for k in range(9):
            w = k / 8
            lock(
                [
                    (-0.126, -0.048, 0.174, 0.022),
                    (-0.091, -0.105, 0.208 - w * 0.048, 0.028),
                    (0.039, -0.154, 0.196 - w * 0.052, 0.024),
                    (0.135, -0.089, 0.151 - w * 0.034, 0.019),
                    (0.17, -0.036, 0.093 - w * 0.023, 0.0002),
                ],
                c,
                False,
                softness=0.67,
            )
    # Loose flyaways break up the outline.
    for j in range(3):
        x = rng.uniform(-0.163, 0.161)
        side = 1 if x > split else -1
        z = 0.258 - 0.036 * (x / 0.16) ** 2
        dz = rng.uniform(0.004, 0.018) if who in ("Junior", "Lead") else 0.008
        lock(
            [
                (x * 0.43, -0.017, 0.19, 0.033),
                (x * 0.67, -0.056, z, 0.019),
                (x + side * 0.026, -0.041, z + dz, 0.004),
                (x + side * 0.052, -0.031, z + dz * 0.5, 0.0005),
            ]
        )
    # Wisps breaking free from the fringe and the part.
    for j in range(16):
        x = rng.uniform(-0.148, 0.148)
        side = 1 if x > split else -1
        z = rng.uniform(0.064, 0.097) + (0.04 if who == "Senior" else 0.0)
        lock(
            [
                (split * 0.66, -0.073, 0.218, 0.005),
                (x * 0.53, -0.163, 0.204 + rng.uniform(-0.013, 0.03), 0.004),
                (x, -0.212 + 0.078 * (x / 0.16) ** 2, 0.125, 0.0017),
                (
                    x + side * rng.uniform(0.02, 0.064),
                    -0.201 + 0.102 * (x / 0.16) ** 2,
                    z,
                    0.00014,
                ),
            ],
            lit if j % 6 == 0 else c,
            softness=1.14,
        )
