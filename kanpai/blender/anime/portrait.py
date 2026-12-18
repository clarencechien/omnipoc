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
    Lead=0xFFBC93, Senior=0xF9BD96, Bob=0xFFD1AC, Junior=0xFFC39C, Pony=0xFFD0AA, Host=0xE89F72
)
for who, skin in SKIN.items():
    CAST[who] = (*CAST[who][:3], skin)
CAST["Lead"] = (0x283552, 0x201F32, 0x505068, SKIN["Lead"])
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
    (-0.212, 0.018, 0.023, -0.094),
    (-0.205, 0.055, 0.059, -0.075),
    (-0.190, 0.083, 0.086, -0.061),
    (-0.163, 0.111, 0.117, -0.041),
    (-0.125, 0.139, 0.144, -0.024),
    (-0.083, 0.158, 0.163, -0.01),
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
    return 0.023 * exp(-((x / 0.021) ** 2) - ((z + 0.075) / 0.026) ** 2) + 0.012 * exp(
        -((x / 0.016) ** 2) - ((z + 0.045) / 0.056) ** 2
    )


def front(x, z):
    w, d, y = profile(z)

    def bump(at, h, dx, dz):
        return exp(-(((abs(x) - at) / dx) ** 2) - ((z - h) / dz) ** 2)

    bone = 0.009 * bump(0.1, -0.084, 0.046, 0.041) + 0.005 * bump(0.069, 0.032, 0.054, 0.022)
    socket = 0.007 * bump(0.068, -0.019, 0.047, 0.026)
    lips = 0.004 * bump(0.017, -0.128, 0.029, 0.022) + 0.005 * bump(0, -0.18, 0.048, 0.018)
    return y - d * max(0, 1 - (x / w) ** 2) ** 0.413 - nose(x, z) - bone + socket - lips


def pt(x, z, depth=0.002):
    return (x, front(x, z) - depth, z)


def eye(h, i, a, scene):
    who = a.who
    cute = who in ("Bob", "Pony")
    senior = who == "Senior"
    tracks = a.expression
    x0 = 0.071
    z0 = -0.026 if cute else -0.02
    w = 0.044 if cute else 0.040
    ht = {
        "Bob": 0.032,
        "Pony": 0.029,
        "Senior": 0.020,
        "Lead": 0.025,
        "Junior": 0.025,
        "Host": 0.018,
    }[who]
    slant = {
        "Bob": -0.003,
        "Pony": 0.005,
        "Junior": 0.002,
        "Lead": 0.004,
        "Host": 0.002,
        "Senior": -0.005,
    }[who]

    def coord(t, z, d=0.004):
        x = i * (x0 + w * t)
        return (x, front(x, z0) - d - 0.007 * (1 - t * t), z)

    pivot = obj("Lid pivot", (0, 0, z0), h)
    shut = obj("Smile crease", (0, 0, z0), h)
    over = lambda t: slant * t + ht * (1 - t * t) ** 0.72
    under = lambda t: slant * t - 0.68 * ht * (1 - t * t) ** 0.84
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
    line(
        pivot,
        INK,
        [
            (
                *coord(t, over(t), 0.011),
                (0.002 + 0.003 * (t + 1) / 2) * (0.85 if not cute else 1.12),
            )
            for t in (-1, -0.7, -0.3, 0.15, 0.57, 0.85, 1)
        ]
        + [(*coord(1.13, 0.007 + slant, 0.009), 0.0002)],
    )
    line(
        pivot,
        0x603234,
        [
            (*coord(t, under(t), 0.011), 0.0019 if t > 0.25 else 0.0011)
            for t in (-0.9, -0.4, 0, 0.45, 0.8, 1)
        ],
    )
    if cute:
        for t in (0.74, 0.94):
            line(
                pivot,
                INK,
                [
                    (*coord(t, over(t), 0.01), 0.003),
                    (*coord(t + 0.28, over(t) + 0.014, 0.01), 0.0002),
                ],
            )
    line(
        shut,
        INK,
        [
            (
                *coord(t, slant * t + 0.014 - 0.021 * t * t, 0.006),
                0.001 + (0.0048 if cute else 0.004) * (1 - t * t),
            )
            for t in (-1, -0.72, -0.39, 0.1, 0.53, 0.86, 1)
        ],
    )
    color = 0x95553F if senior or who == "Host" else 0xB86E59
    line(
        h,
        color,
        [
            (
                *pt(i * (x0 + w * t), z0 + 0.015 + ht * (1 - t * t) * 0.9),
                0.0014 if abs(t) < 0.6 else 0.0004,
            )
            for t in (-0.9, -0.5, 0, 0.5, 0.94)
        ],
    )
    if senior or who in ("Host", "Lead"):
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
    tilt = -0.005 if who in ("Lead", "Pony") else -0.003
    line(
        brow,
        0x897166 if senior else CAST[who][1],
        [
            (*pt(i * x, z + tilt * (x - 0.079) * 25, 0.006), r * (0.74 if cute else 1))
            for x, z, r in [
                (0.028, 0.037, 0.002),
                (0.047, 0.041, 0.006),
                (0.09, 0.045, 0.005),
                (0.115, 0.042, 0.004),
                (0.131, 0.032, 0.0004),
            ]
        ],
    )
    # The eyes acquire a target just before the head moves. Translate on the facial
    # tangent so the catchlights do not vanish into the cheek in a side view.
    for f, (smile, jaw, dx, dy, raise_brow, aperture) in enumerate(tracks, 1):
        t = (f - 1) / (scene.frame_end - 1)
        drift = 0.0021 * sin(13 * t + 1.8 * a.index) + i * 0.0011 * sin(6 * t)
        x = dx * w + drift
        x += 0.0016 * ease(t, 0.488, 0.508) - 0.0017 * ease(t, 0.622, 0.654)
        move(gaze, t, (x, 0.435 * x * i - 0.001, dy * ht))
        aperture *= 1 - 0.065 * smile * (1 + i * sin(t * 9 + a.index))
        open_eye = ease(aperture, 0.025, 0.23)
        key(pivot, t, "scale", (1, 0.78 + 0.22 * open_eye, max(0.002, aperture)))
        move(pivot, t, (0, 0, z0 + (0.014 * smile - 0.01) * (1 - aperture)))
        move(shut, t, (0, 0, z0 - 0.015 * (1 - smile)))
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
        frame = 0x835640 if senior else 0x211E32

        def rim(t, offset=0):
            def curve(v):
                return v if senior else copysign(abs(v) ** 0.51, v)

            x = 0.074 + 0.061 * curve(cos(t))
            return (i * x, -0.197 + 0.31 * (x - 0.077) - offset, z0 + 0.049 * curve(sin(t)))

        strip(
            h,
            frame,
            [rim(pi * k / 24) for k in range(49)],
            0.003 if senior else 0.0045,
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
            [(i * 0.141, -0.179, -0.012), (i * 0.161, -0.137, -0.004), (i * 0.175, -0.002, 0.003)],
            "Rim",
            0.0048,
        )
        ball(h, (i * 0.137, -0.179, -0.01), (0.012, 0.014, 0.012), 0xFBC578, "Stud")


def smile(h, a):
    # Coordinate the corners, jaw and interior artwork. A closed lip is a line.
    wide = {
        "Lead": 0.060,
        "Junior": 0.063,
        "Senior": 0.061,
        "Pony": 0.054,
        "Bob": 0.051,
        "Host": 0.066,
    }[a.who]
    pitch = {
        "Lead": 0.86,
        "Senior": 0.78,
        "Junior": 1.05,
        "Host": 1.06,
        "Pony": 0.98,
        "Bob": 0.88,
    }[a.who]
    for part, c, offset in [
        ("Mouth", 0x5C1D2E, 0.004),
        ("Teeth", 0xFFF6DE, 0.0057),
        ("Tongue", 0xEC7A78, 0.007),
        ("Lip", 0xDF826A, 0.0048),
    ]:

        def shape(t, f, spread=0, jaw=0, asym=0):
            u = t * {"Mouth": 1, "Teeth": 0.912, "Tongue": 0.677, "Lip": 0.87}[part]
            jaw *= pitch
            x = wide * (0.633 + 0.35 * spread - 0.032 * jaw) * u
            top = -0.127 + (0.002 + 0.016 * spread) * u * u + 0.012 * jaw + 0.008 * asym * u
            bot = top - (1 - u * u) ** 0.82 * (0.0037 + 0.050 * jaw)
            z = top if f else bot
            if part == "Teeth":
                z = top - 0.0015 - 0.014 * jaw * (1 - t * t) ** 0.68 * (1 - f)
            if part == "Tongue":
                z = bot + 0.001 + 0.017 * jaw * (1 - t * t) * f
            if part == "Lip":
                z = bot - (1 - f) * 0.004 * (1 - t * t)
            return pt(x, z, offset + 0.0015 * (1 - t * t))

        m = ribbon(h, c, part, lambda t, f: shape(t, f), 28)
        m.shape_key_add(name="Rest")
        keys = []
        for name, params in [("Smile", (1, 0, 0)), ("Laugh", (0, 1, 0)), ("Corner", (0, 0, 1))]:
            b = m.shape_key_add(name=name, from_mix=False)
            b.slider_min = -1
            for k, v in enumerate(b.data):
                v.co = shape((k // 2) / 14 - 1, k % 2, *params)
            keys.append(b)
        for f, (s, j, x, y, brow, lids) in enumerate(a.expression, 1):
            for b, value in zip(keys, (s, j, 0.46 * sin(0.055 * f + a.index) + x)):
                b.value = value
                b.keyframe_insert("value", frame=f)
    line(
        h,
        0xC8795C,
        [
            (*pt(x, -0.18 + 0.001 * abs(x) / 0.018), r)
            for x, r in [(-0.018, 0.0002), (0, 0.0016), (0.018, 0.0002)]
        ],
    )


def jaw_and_cheeks(face, a):
    face.shape_key_add(name="Basis")
    jaw = face.shape_key_add(name="Jaw drop", from_mix=False)
    cheeks = face.shape_key_add(name="Cheeks", from_mix=False)
    for v in jaw.data:
        w = ease(-v.co.z, 0.14, 0.21)
        v.co.z -= 0.009 * w
        v.co.y += 0.004 * w
    for v in cheeks.data:
        x, y, z = v.co
        weight = exp(-(((abs(x) - 0.109) / 0.041) ** 2) - ((z + 0.081) / 0.033) ** 2) * ease(
            -y, 0.045, 0.101
        )
        v.co.z += 0.005 * weight
        v.co.y -= 0.004 * weight
    flex = []
    for i, side in [(-1, "R"), (1, "L")]:
        arch = face.shape_key_add(name="Brow lift." + side, from_mix=False)
        cheek = face.shape_key_add(name="Squint." + side, from_mix=False)
        corner = face.shape_key_add(name="Dimple." + side, from_mix=False)
        for k, v in enumerate(arch.data):
            x, y, z = v.co
            if y > -0.064 or x * i < 0:
                continue
            v.co.z += 0.008 * exp(-(((abs(x) - 0.074) / 0.048) ** 2) - ((z - 0.044) / 0.029) ** 2)
            cheek.data[k].co.y -= 0.004 * exp(
                -(((abs(x) - 0.087) / 0.052) ** 2) - ((z + 0.054) / 0.021) ** 2
            )
            corner.data[k].co.y += 0.005 * exp(
                -(((abs(x) - 0.066) / 0.016) ** 2) - ((z + 0.112) / 0.015) ** 2
            )
        flex.append((i, arch, cheek, corner))
    for f, (smile, j, dx, dy, lift, lids) in enumerate(a.expression, 1):
        pairs = [(jaw, j), (cheeks, smile)]
        for i, arch, cheek, corner in flex:
            pairs.extend(
                [
                    (arch, lift * (0.86 + i * dx * 0.5)),
                    (cheek, (1 - lids) * (0.63 + 0.31 * smile)),
                    (corner, smile * (0.76 + i * 0.24 * sin(0.055 * f + a.index))),
                ]
            )
        for block, value in pairs:
            block.value = value
            block.keyframe_insert("value", frame=f)


def portrait(a, scene):
    who = a.who
    h = obj("Portrait", (0, -0.016, -0.014), a.mount["Head"])
    h.scale = (
        {"Lead": 0.872, "Junior": 0.845, "Pony": 0.81, "Bob": 0.82, "Senior": 0.878, "Host": 0.95}[
            who
        ],
        0.87,
        0.87,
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
    jaw_and_cheeks(surface(h, "Face", rows, skin), a)
    for i in (-1, 1):
        eye(h, i, a, scene)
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
        for k in range(3):
            x = 0.092 + 0.009 * k
            line(
                h,
                0xED9A83,
                [
                    pt(i * x, -0.082 + k * 0.002, 0.006),
                    pt(i * (x + 0.006), -0.073 + k * 0.002, 0.006),
                ],
                r=0.0011,
            )
        line(
            h,
            0xA94D41,
            [
                (*pt(i * x, z), r)
                for x, z, r in [
                    (0.006, -0.094, 0.0003),
                    (0.012, -0.091, 0.0018),
                    (0.019, -0.092, 0.0002),
                ]
            ],
        )
    if who in ("Lead", "Senior"):
        line(
            h,
            0x322335,
            [(-0.016, -0.216, -0.021), (0, -0.215, -0.016), (0.016, -0.216, -0.021)],
            "Rim",
            0.004,
        )
    if who == "Lead":
        for j in range(-6, 7):
            x = j * 0.009
            z = -0.19 + 0.012 * (x / 0.055) ** 2 + 0.006 * (j % 2)
            line(h, 0xB17667, [pt(x, z), pt(x + 0.002, z + 0.005)], r=0.00097)
    smile(h, a)
    hair_root = obj("Hair follow", ZERO, h)
    locks = []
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
            b = (2.53 - 1.55 * face**3.5) * (1 - t) + 0.02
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
        ztip = rng.uniform(-0.143, -0.103) if not bob else rng.uniform(-0.26, -0.199)
        path = []
        for b, z, r, w in [
            (0, 0.242, 0.09, 0.034),
            (0.08, 0.143, 0.163, 0.036),
            (0.14, 0.038, 0.19, 0.026),
            (0.2, -0.059, 0.184, 0.022),
            (0.31, ztip, 0.184 if bob else 0.154, 0.001),
        ]:
            theta = a + (shift + b * 0.34) * sin(a)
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
            side = 0x6C6670 if who == "Lead" and j in (1, 2) else c
            path = [
                (i * 0.101, -0.068, 0.184, 0.044),
                (i * x, -0.123 + 0.021 * j, 0.116, 0.032),
                (i * (x + 0.009), -0.122 + 0.021 * j, 0.026, 0.023),
                (i * (x + 0.016), -0.103 + 0.021 * j, z * 0.69, 0.013),
                (i * (x - 0.014), -0.107 + 0.021 * j, z, 0.001),
            ]
            lock(path, side, j % 2 == 0)
    split = {"Lead": 0.043, "Junior": -0.054, "Pony": -0.043, "Senior": -0.082, "Bob": 0.016}[who]
    for j in range(13):
        x = (j - 6) * 0.026 + rng.uniform(-0.006, 0.006)
        u = x / 0.16
        side = 1 if x > split else -1
        z = {"Pony": 0.038, "Junior": 0.032, "Lead": 0.066, "Senior": 0.112, "Bob": 0.053}[who]
        z += rng.uniform(-0.026, 0.026) - abs(u) ** 3 * 0.046
        v = rng.uniform(0.003, 0.039) if who in ("Junior", "Lead") else 0.004
        root = split * 0.77 + x * 0.48
        sweep = 0.012 if bob else (0.027 if who == "Senior" else 0.049 + rng.uniform(-0.02, 0.019))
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
    # Loose flyaways break up the outline.
    for j in range(6):
        x = rng.uniform(-0.163, 0.161)
        side = 1 if x > split else -1
        z = 0.258 - 0.036 * (x / 0.16) ** 2
        dz = rng.uniform(0.012, 0.05) if who in ("Junior", "Lead") else 0.008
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
        z = rng.uniform(0.032, 0.088) + (0.04 if who == "Senior" else 0.0)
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
