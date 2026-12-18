"""Curved facial drawings, articulated expressions, and layered hair in head space."""

from math import pi, sin, cos, sqrt, exp, copysign
from random import Random
from model import obj, ball, rotate, move, turn, key, ZERO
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
    (-0.218, 0.012, 0.021, -0.091),
    (-0.209, 0.046, 0.055, -0.076),
    (-0.194, 0.076, 0.084, -0.060),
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
    for (z0, w0, d0, y0), (z1, w1, d1, y1) in zip(PROFILE, PROFILE[1:]):
        if z <= z1:
            t = (z - z0) / (z1 - z0)
            return w0 + t * (w1 - w0), d0 + t * (d1 - d0), y0 + t * (y1 - y0)
    return PROFILE[-1][1:]


def nose(x, z):
    return 0.032 * exp(-((x / 0.017) ** 2) - ((z + 0.075) / 0.026) ** 2) + 0.015 * exp(
        -((x / 0.016) ** 2) - ((z + 0.045) / 0.056) ** 2
    )


def front(x, z):
    w, d, y = profile(z)
    return y - d * max(0, 1 - (x / w) ** 2) ** 0.39 - nose(x, z)


def pt(x, z, depth=0.002):
    return (x, front(x, z) - depth, z)


def eye(h, i, a, scene):
    who = a.who
    cute = who in ("Bob", "Pony")
    senior = who == "Senior"
    joyful = scene.name in ("11", "28d")
    x0 = 0.071
    z0 = -0.026 if cute else -0.02
    w = 0.045 if cute else 0.041
    ht = {
        "Bob": 0.032,
        "Pony": 0.029,
        "Senior": 0.019,
        "Lead": 0.021,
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
        return (x, front(x, z0) - d - 0.004 * (1 - t * t), z)

    pivot = obj("Lid pivot", (0, 0, z0), h)
    shut = obj("Smile crease", (0, 0, z0), h)
    over = lambda t: slant * t + ht * (1 - t * t) ** 0.72
    under = lambda t: slant * t - 0.68 * ht * (1 - t * t) ** 0.84
    ribbon(pivot, 0xFFFAE9, "Sclera", lambda t, f: coord(t, (over if f else under)(t)))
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
            return coord(u, max(under(u), min(over(u), v)), 0.006 + j * 0.001)

        ribbon(pivot, c, "Iris", layer)
    for k in [1, -1]:
        t = -0.1 - i * 0.276 * k
        ball(
            pivot,
            coord(t, ht * (0.46 if k == 1 else -0.31), 0.011),
            (0.014, 0.005, 0.014) if k == 1 else (0.006, 0.004, 0.006),
            0xFFFCF5,
            "Glimmer",
        )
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
        + [(*coord(1.26, 0.012 + slant, 0.009), 0.0002)],
    )
    line(
        pivot,
        0x603234,
        [
            (*coord(t, under(t), 0.008), 0.0015 if t > 0.25 else 0.0005)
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
    for k in range(9):
        move(brow, k / 8, (0, 0, 0.006 * sin(k * 1.6 + a.index) + 0.011 * sin(k * pi / 8) * joyful))
    tilt = 0.006 if who in ("Lead", "Pony") else -0.003
    line(
        brow,
        0x897166 if senior else CAST[who][1],
        [
            (*pt(i * x, z + tilt * (x - 0.079) * 25, 0.006), r * (0.74 if cute else 1))
            for x, z, r in [
                (0.028, 0.028, 0.003),
                (0.047, 0.032, 0.007),
                (0.09, 0.044, 0.006),
                (0.115, 0.042, 0.004),
                (0.131, 0.032, 0.0004),
            ]
        ],
    )
    blink = 0.12 + 0.044 * a.index
    close = 0.35 + 0.019 * a.index if scene.name == "11" else 0.46 + 0.023 * a.index
    poses = [(0, 1), (blink - 0.024, 1), (blink, 0), (blink + 0.025, 1)]
    if joyful:
        end = 0.74 + 0.031 * a.index
        poses.extend([(close - 0.053, 1), (close, 0), (end, 0), (end + 0.047, 1)])
    else:
        b = 0.72 + 0.027 * a.index
        poses.extend([(b - 0.022, 1), (b, 0), (b + 0.024, 1)])
    for t, f in poses + [(1, 1)]:
        key(pivot, t, "scale", (1, 1 if f else 0.91, 1 if f else 0.001))
        key(shut, t, "scale", (1, 0.9 if f else 1, 0.001 if f else 1))
    if who in ("Lead", "Senior"):
        frame = 0x835640 if senior else 0x211E32

        def rim(t, offset=0):
            def curve(v):
                return v if senior else copysign(abs(v) ** 0.51, v)

            x = 0.077 + 0.064 * curve(cos(t))
            return (i * x, -0.212 + 0.21 * (x - 0.077) - offset, z0 + 0.049 * curve(sin(t)))

        strip(
            h,
            frame,
            [rim(pi * k / 24) for k in range(49)],
            0.0034 if senior else 0.0053,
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
            [(i * 0.141, -0.199, -0.012), (i * 0.162, -0.15, -0.004), (i * 0.175, -0.002, 0.003)],
            "Rim",
            0.0048,
        )
        ball(h, (i * 0.148, -0.194, -0.01), (0.012, 0.014, 0.012), 0xFBC578, "Stud")


def smile(h, a, joyful):
    # Shape keys keep each painted layer on the jaw as the smile opens.
    who = a.who
    wide = {
        "Lead": 0.060,
        "Junior": 0.062,
        "Senior": 0.059,
        "Pony": 0.049,
        "Bob": 0.051,
        "Host": 0.065,
    }[who]
    for part, c, offset in [
        ("Mouth", 0x65202E, 0.003),
        ("Teeth", 0xFFF4DA, 0.005),
        ("Tongue", 0xD85A59, 0.006),
    ]:

        def shape(t, f, k):
            u = t * {"Mouth": 1, "Teeth": 0.91, "Tongue": 0.665}[part]
            x = wide * (0.79 + 0.25 * k) * u
            top = -0.125 + 0.014 * u * u + 0.017 * k
            bot = top - (1 - u * u) ** 1.18 * (0.004 + 0.054 * k)
            z = top if f else bot
            if part == "Teeth":
                z = top - 0.001 - 0.014 * k * (1 - t * t) ** 0.65 * (1 - f)
            if part == "Tongue":
                z = bot + 0.001 + 0.015 * k * (1 - t * t) * f
            return pt(x, z, offset)

        m = ribbon(h, c, part, lambda t, f: shape(t, f, 0), 28)
        m.shape_key_add(name="Rest")
        laugh = m.shape_key_add(name="Laugh")
        for k, v in enumerate(laugh.data):
            v.co = shape((k // 2) / 14 - 1, k % 2, 1)
        for j in range(23):
            t = j / 22
            v = 0.1 + 0.06 * sin(j * 1.7 + a.index)
            if joyful:
                v += 0.78 * max(0, sin((t - 0.085 + 0.023 * a.index) * pi)) ** 0.82 + 0.09 * sin(
                    j * 1.9 + a.index
                )
            elif who in ("Pony", "Bob"):
                v += 0.22 + 0.17 * sin(j * 0.93)
            laugh.value = max(0.03, min(v, 1))
            laugh.keyframe_insert(
                "value", frame=1 + round(t * (a.rig.users_scene[0].frame_end - 1))
            )
    line(
        h,
        0xCC7356,
        [
            (*pt(x, -0.179 - abs(x) * 0.04), r)
            for x, r in [(-0.018, 0.0002), (0, 0.0017), (0.018, 0.0002)]
        ],
    )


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
    zs = sorted(set([q[0] for q in PROFILE] + [j * 0.009 for j in range(-18, 13)]))
    rows = []
    for z in zs:
        w, d, y = profile(z)
        row = []
        for j in range(96):
            u = 2 * pi * j / 96
            x = w * sin(u)
            row.append((x, front(x, z) if cos(u) > 0 else y - d * cos(u), z))
        rows.append(row)
    surface(h, "Face", rows, skin)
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
        for k in range(4):
            x = 0.092 + 0.009 * k
            line(
                h,
                0xE88772,
                [pt(i * x, -0.082 + k * 0.002), pt(i * (x + 0.006), -0.073 + k * 0.002)],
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
            [(-0.016, -0.226, -0.021), (0, -0.228, -0.016), (0.016, -0.226, -0.021)],
            "Rim",
            0.004,
        )
    if who == "Lead":
        for j in range(-6, 7):
            x = j * 0.009
            z = -0.196 + 0.015 * (x / 0.055) ** 2 + 0.006 * (j % 2)
            line(h, 0x93534B, [pt(x, z), pt(x + 0.002, z + 0.005)], r=0.0013)
    smile(h, a, scene.name in ("11", "28d"))
    hair(h, who)


def hair(h, who):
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
            z = 0.049 + 0.221 * cos(b)
            if bob and b > 1.5:
                r = max(0.99 + 0.03 * sin(9 * a), r)
                z -= 0.106 * (1 - t) ** 5
            row.append((0.19 * r * cos(a), 0.021 + 0.196 * r * sin(a), z))
        rows.append(row)
    surface(h, "Hair", rows, c)

    def lock(path, tone=c, lift=False):
        strip(h, tone, path, name="Tress", n=10, steps=4)
        if lift:
            # A fine line and a short tapered gleam follow each lock.
            for s, color in [(-0.26, lit), (0.66, 0x83746E if who == "Senior" else 0x241727)]:
                line(
                    h,
                    color,
                    [(x + s * r, y - r * sqrt(1 - s * s), z, r * 0.058) for x, y, z, r in path],
                    "Strand",
                )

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
        line(
            h,
            lit,
            [
                (x * 1.108, y * 1.12, z, 0.001 if k != 2 else 0.002)
                for k, (x, y, z, _) in enumerate(path)
            ],
            "Strand",
        )
    if who == "Pony":
        p = obj("Ponytail", (0, 0.175, 0.154), h)
        ball(p, ZERO, (0.134, 0.111, 0.134), RUST)
        for j in range(10):
            x = (j - 4.5) * 0.014
            z = rng.uniform(-0.455, -0.33)
            strip(
                p,
                c,
                [
                    (x * 0.4, 0, 0, 0.018),
                    (x, 0.088, 0.073, 0.034),
                    (x * 1.15, 0.159, 0.041, 0.041),
                    (x * 1.3, 0.202, -0.081, 0.036),
                    (x + 0.038, 0.228, z * 0.79, 0.022),
                    (x + 0.13, 0.195, z, 0.001),
                ],
                name="Tress",
                steps=5,
            )
        for j in range(19):
            turn(p, j / 18, x=5 * sin(j * 1.7), y=8 * cos(j * 0.88))
    for i in (-1, 1):
        for j in range(5):
            x = 0.147 + 0.01 * j
            z = rng.uniform(-0.27, -0.212) if bob else rng.uniform(-0.114, -0.046)
            if who == "Pony" and j == 0:
                z = -0.221
            side = 0x999393 if who == "Lead" and j in (1, 2) else c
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
        x = (j - 6) * 0.026
        u = x / 0.16
        side = 1 if x > split else -1
        z = {"Pony": 0.038, "Junior": 0.032, "Lead": 0.066, "Senior": 0.112, "Bob": 0.053}[who]
        z += rng.uniform(-0.026, 0.026) - abs(u) ** 3 * 0.046
        v = rng.uniform(0.003, 0.039) if who in ("Junior", "Lead") else 0.004
        root = split + x * 0.5
        sweep = 0.013 if bob else 0.049
        lock(
            [
                (root, 0.021, 0.176, 0.044),
                (root, -0.048, 0.209 + v, 0.049),
                (x * 0.78 - side * sweep * 0.6, -0.144 + 0.038 * u * u, 0.191 + v, 0.043),
                (x, -0.179 + 0.075 * u * u, 0.115 + v, 0.029),
                (x + side * sweep, -0.191 + 0.106 * u * u, z, 0.0006),
            ],
            c,
            j % 3 != 2,
        )
    # Loose flyaways break up the outline.
    for j in range(11):
        x = rng.uniform(-0.163, 0.161)
        side = 1 if x > split else -1
        z = 0.258 - 0.036 * (x / 0.16) ** 2
        dz = rng.uniform(0.012, 0.082) if who in ("Junior", "Lead") else 0.008
        lock(
            [
                (x * 0.43, -0.017, 0.19, 0.033),
                (x * 0.67, -0.056, z, 0.024),
                (x + side * 0.026, -0.041, z + dz, 0.01),
                (x + side * 0.075, -0.031, z + dz * 0.5, 0.0005),
            ]
        )
