"""Six reusable character designs. All measurements in metres."""

from math import sin, cos, pi, radians, sqrt
from model import obj, ball, cyl, box, rotate, move, turn, key, ZERO
from craft import lathe, strip, hoop, patch, disc, surface
from rig import SIDES

DARK = 0x271C2B
CREAM = 0xFFF4DA
RUST = 0xB73532
PANTS = 0x28304A
CAST = {
    # fabric, hair, light on hair, complexion
    "Lead": (0x27365C, 0x211D2C, 0x40354A, 0xF3AD80),
    "Senior": (0x68606A, 0xC5B9AB, 0xEEE2CE, 0xEBA578),
    "Pony": (0xF5A11D, 0x632D27, 0x904535, 0xFFD0AB),
    "Junior": (0xFFF5DB, 0x773A27, 0xAF6034, 0xFAC096),
    "Host": (0x263554, 0x343047, 0x625160, 0xD98859),
    "Bob": (0xDFB57C, 0x252031, 0x483547, 0xFFC3A0),
}


def hairdo(h, who, c, light):
    # The varying hairline uncovers the face and wraps around the nape.
    bob = who == "Bob"
    rings = []
    for j in range(13):
        t = j / 12
        ring = []
        for k in range(44):
            a = k * pi / 22
            front = max(0, -sin(a))
            phi = (2.49 - (1.18 if who == "Host" else 1.42) * front**3.4) * (1 - t) + 0.015
            z = 0.047 + 0.218 * cos(phi)
            r = sin(phi)
            if bob:
                z -= 0.108 * (1 - t) ** 4 * (1 - front**4)
                r = max(r, 0.965 - 0.015 * cos(5 * a)) if phi > 1.57 else r
            ring.append((0.218 * r * cos(a), 0.026 + 0.206 * r * sin(a), z))
        rings.append(ring)
    surface(h, "Coiffure", rings, c)
    if who == "Host":
        ball(h, (0, 0.018, 0.136), (0.383, 0.357, 0.242), c)
        lathe(
            h,
            "Hachimaki",
            CREAM,
            [
                (0.049, 0.205, 0.19, 0.01),
                (0.055, 0.222, 0.21, 0.012),
                (0.119, 0.218, 0.204, 0.015),
                (0.129, 0.2, 0.18, 0.015),
            ],
        )
        hoop(h, (0, 0.012, 0.071), 0.214, 0.004, 0xCABBAB).scale.y = 0.97
        for i in (-1, 1):
            strip(
                h,
                CREAM,
                [
                    (0, 0.18, 0.08, 0.035),
                    (i * 0.094, 0.22, 0.1, 0.028),
                    (i * 0.15, 0.22, 0.04, 0.018),
                    (i * 0.188, 0.207, 0.037, 0.002),
                ],
            )
        return
    for i in (-1, 1):
        grey = who == "Lead"
        side = 0x95929A if grey else c
        strip(
            h,
            side,
            [
                (i * 0.153, -0.074, 0.134, 0.048),
                (i * 0.182, -0.071, 0.085, 0.029),
                (i * 0.185, -0.076, -0.025, 0.007),
            ],
        )
        if grey:
            strip(
                h,
                0xD1C9BF,
                [(i * 0.167, -0.105, 0.103), (i * 0.183, -0.101, 0.065), (i * 0.19, -0.087, 0.026)],
                0.004,
            )
    if who == "Pony":
        q = obj("Ponytail", (0, 0.193, 0.126), h)
        ball(q, ZERO, (0.149, 0.161, 0.136), RUST)
        strip(
            q,
            c,
            [
                (0, 0, 0, 0.048),
                (0, 0.083, 0.068, 0.074),
                (0.019, 0.139, 0.027, 0.085),
                (0.039, 0.156, -0.116, 0.071),
                (0.082, 0.143, -0.232, 0.034),
                (0.125, 0.136, -0.259, 0.002),
            ],
            n=14,
        )
        for i in range(5):
            strip(
                q,
                light,
                [
                    (0.024 * i - 0.045, 0.13, 0.094, 0.001),
                    (0.024 * i - 0.022, 0.199, 0.052, 0.005),
                    (0.022 * i - 0.006, 0.224, -0.096, 0.004),
                    (0.07, 0.19, -0.2, 0.001),
                ],
            )
        for j in range(15):
            turn(q, j / 14, x=6 * sin(j * 1.6), y=9 * sin(j * 1.2))
    if bob:
        for side in (-1, 1):
            for j in range(4):
                x = 0.132 + 0.021 * j
                strip(
                    h,
                    c,
                    [
                        (side * x * 0.78, -0.09, 0.17, 0.028),
                        (side * x, -0.143 + 0.026 * j, 0.05, 0.033),
                        (side * x * 1.03, -0.14 + 0.023 * j, -0.108, 0.031),
                        (side * x, -0.12 + 0.023 * j, -0.204, 0.011),
                    ],
                )
        for j in range(10):
            x = (j - 4.5) * 0.029
            strip(
                h,
                c,
                [
                    (x * 0.75, -0.091, 0.19, 0.033),
                    (x, -0.15, 0.137, 0.032),
                    (x - 0.008, -0.181 + 0.026 * (x / 0.13) ** 2, 0.079 + 0.005 * cos(j), 0.013),
                ],
            )
    else:
        # Chunky, swept fringe with a distinct outline for each hairstyle.
        for j in range(8):
            x = (j - 3.5) * 0.043
            z = [0.07, 0.092, 0.115, 0.095, 0.072, 0.064, 0.097, 0.046][j]
            if who == "Senior":
                z = 0.133 - 0.055 * abs(x / 0.16)
            if who == "Junior":
                z -= 0.015
            d = 0.045 if j < 5 else -0.031
            strip(
                h,
                c,
                [
                    (x * 0.52 + d, -0.01, 0.19, 0.055),
                    (x * 0.83 + d, -0.098, 0.191 + 0.018 * sin(j), 0.055),
                    (x, -0.157 + 0.027 * (x / 0.16) ** 2, 0.141, 0.038),
                    (x - d * 0.82, -0.183 + 0.048 * (x / 0.16) ** 2, z, 0.002),
                ],
                n=11,
            )
            if j in (1, 3, 5, 7):
                strip(
                    h,
                    light,
                    [
                        (x * 0.62 + d, -0.07, 0.249, 0.001),
                        (x * 0.8 + d, -0.139, 0.218, 0.005),
                        (x, -0.189 + 0.029 * (x / 0.16) ** 2, 0.156, 0.001),
                    ],
                )
        if who in ("Lead", "Junior", "Senior"):
            for j in range(6):
                x = (j - 2.5) * 0.047
                dz = 0.024 if who == "Junior" else 0.001
                strip(
                    h,
                    c,
                    [
                        (x * 0.67, 0.005, 0.179, 0.057),
                        (x, -0.03, 0.223 + 0.014 * cos(j), 0.052),
                        (x + 0.041, -0.028, 0.25 + dz + 0.012 * sin(j * 4), 0.023),
                        (x + 0.067, -0.022, 0.23 + dz, 0.004),
                    ],
                    n=10,
                )
    for j in range(16):
        a = j * pi / 15
        strip(
            h,
            light,
            [
                (0.102 * cos(a), 0.018 + 0.10 * sin(a), 0.231, 0.001),
                (0.204 * cos(a), 0.024 + 0.195 * sin(a), 0.122, 0.004),
                (0.219 * cos(a), 0.026 + 0.207 * sin(a), 0.035, 0.002),
                (0.199 * cos(a), 0.025 + 0.197 * sin(a), -0.043, 0.001),
            ],
        )


def portrait(a, scene):
    who = a.who
    shirt, hair, light, skin = CAST[who]
    h = a.mount["Head"]
    senior = who == "Senior"
    cute = who in ("Bob", "Pony")
    lathe(
        h,
        "Face",
        skin,
        [
            (-0.199, 0.035, 0.053, -0.026),
            (-0.19, 0.084, 0.089, -0.03),
            (-0.157, 0.143, 0.124, -0.025),
            (-0.11, 0.18, 0.151, -0.016),
            (-0.064, 0.196, 0.172, -0.007),
            (0.015, 0.2, 0.18),
            (0.086, 0.197, 0.168),
            (0.14, 0.184, 0.152),
            (0.182, 0.145, 0.134),
            (0.211, 0.076, 0.07),
        ],
        40,
    )
    hairdo(h, who, hair, light)
    stage = scene.name
    joyful = stage in ("11", "28d")
    for i in (-1, 1):
        ball(h, (i * 0.195, -0.004, -0.044), (0.062, 0.047, 0.096), skin, "Ear")
        ball(h, (i * 0.202, -0.025, -0.044), (0.029, 0.013, 0.051), 0xD47858)
        if cute:
            ball(h, (i * 0.207, -0.025, -0.091), (0.021,) * 3, CREAM)
        cheek = rotate(obj("Cheek", (i * 0.122, -0.14, -0.076), h), z=i * 37)
        ball(cheek, ZERO, (0.062, 0.013, 0.025), 0xF38771 if cute else 0xE98B64)
        for j in range(3):
            strip(
                cheek,
                0xCE6B54,
                [(0.012 * j - 0.013, -0.009, -0.006), (0.012 * j - 0.008, -0.009, 0.006)],
                0.0013,
            )
        eye = rotate(obj("Eye socket", (i * 0.078, -0.17, -0.02), h), z=i * 19)
        opened = obj("Blink", ZERO, eye)
        closed = obj("Smile eyes", ZERO, eye)
        ball(opened, ZERO, (0.058 if cute else 0.049, 0.024, 0.059), 0xFFF6E4)
        ball(opened, (-i * 0.004, -0.013, -0.001), (0.04, 0.018, 0.056), DARK)
        ball(opened, (-0.01, -0.022, 0.011), (0.012, 0.008, 0.016), 0xFFFFFF)
        strip(
            opened,
            DARK,
            [
                (-i * 0.028, -0.009, 0.013, 0.002),
                (0, -0.011, 0.029, 0.005),
                (i * 0.034, -0.003, 0.018, 0.002),
            ],
        )
        strip(
            closed,
            DARK,
            [
                (-0.033, -0.005, -0.009, 0.003),
                (-0.015, -0.011, 0.006, 0.006),
                (0.004, -0.013, 0.008, 0.007),
                (0.022, -0.007, 0.003, 0.005),
                (0.033, 0, -0.008, 0.002),
            ],
        )
        brow = obj("Brow", (0, 0, 0.066), eye)
        strip(
            brow,
            hair if not senior else 0x857166,
            [
                (-i * 0.042, -0.007, -0.005, 0.005),
                (0, -0.009, 0.005, 0.009),
                (i * 0.038, -0.003, -0.002, 0.002),
            ],
        )
        for j in range(7):
            move(
                brow, j / 6, (0, 0, 0.061 + 0.007 * sin(j * 2 + a.index) + (0.01 if joyful else 0))
            )
        blink = 0.16 + 0.096 * a.index
        close = 0.33 + 0.03 * a.index if stage == "11" else 0.42 + 0.03 * a.index
        poses = [
            (0, 1),
            (blink - 0.025, 1),
            (blink, 0),
            (blink + 0.027, 1),
            (0.86, 1),
            (0.88, 0),
            (0.91, 1),
            (1, 1),
        ]
        if joyful:
            poses = [(0, 1), (close - 0.035, 1), (close, 0), (0.78, 0), (0.81, 1), (1, 1)]
        for t, f in poses:
            key(opened, t, "scale", (1, 0.15 + 0.85 * f, 0.01 + 0.99 * f))
            key(closed, t, "scale", (1 - 0.999 * f,) * 3)
        if who in ("Lead", "Senior"):
            if senior:
                points = [
                    (0.058 * cos(j * pi / 12), -0.047, 0.053 * sin(j * pi / 12)) for j in range(25)
                ]
            else:
                points = [
                    (
                        0.066 * (1 if cos(j * pi / 16) >= 0 else -1) * sqrt(abs(cos(j * pi / 16))),
                        -0.047,
                        0.048 * (1 if sin(j * pi / 16) >= 0 else -1) * sqrt(abs(sin(j * pi / 16))),
                    )
                    for j in range(33)
                ]
            strip(
                eye,
                0x554339 if senior else 0x1C2032,
                points,
                0.0048 if senior else 0.0075,
                "Rim",
                steps=1,
            )
            strip(
                h,
                DARK,
                [(i * 0.157, -0.193, -0.006), (i * 0.195, -0.126, 0.004), (i * 0.204, 0, 0.003)],
                0.0055,
            )
            strip(
                eye,
                CREAM,
                [(i * 0.044, -0.054, 0.03, 0.001), (i * 0.056, -0.054, 0.018, 0.003)],
                steps=1,
            )
        if senior:
            for n in (0, 1):
                strip(
                    eye,
                    0xBB6953,
                    [(i * 0.052, 0, -0.023 - 0.011 * n), (i * 0.074, 0.006, -0.016 - 0.015 * n)],
                    0.002,
                )
    if who in ("Lead", "Senior"):
        strip(
            h, DARK, [(-0.034, -0.213, -0.016), (0, -0.219, -0.011), (0.034, -0.213, -0.016)], 0.006
        )
    ball(h, (0, -0.18, -0.055), (0.042, 0.042, 0.04), 0xE89466, "Nose")
    mouth = obj("Laugh", (0, -0.17, -0.112), h)
    # Project the smile onto a gently curved plane.
    for tone, top, base, wide, depth in [
        (0x602135, 0.016, -0.045, 0.061, -0.011),
        (CREAM, 0.013, -0.002, 0.051, -0.014),
        (0xEE7169, -0.027, -0.041, 0.031, -0.015),
    ]:
        pts = []
        for k in range(15):
            x = (k - 7) / 7
            pts.append(
                (
                    x * wide,
                    depth + 0.006 * x * x,
                    top + (0.011 if tone != 0xEE7169 else -0.006) * x * x,
                )
            )
        for k in range(14, -1, -1):
            x = (k - 7) / 7
            pts.append(
                (
                    x * wide,
                    depth + 0.006 * x * x,
                    base + (0.071 if tone == 0x602135 else 0.016) * x * x,
                )
            )
        patch(mouth, tone, list(reversed(pts)), "Smile")
    for j in range(19):
        t = j / 18
        openness = 0.32 + 0.12 * sin(2 * j + a.index)
        if joyful:
            openness = 0.36 + (0.63 + 0.14 * sin(j * 2.3 + a.index)) * sin(t * pi)
        elif cute:
            openness = 0.43 + 0.23 * sin(j * 1.9)
        key(mouth, t, "scale", (0.7 + openness * 0.35, 1, openness))
    if who == "Lead":
        for j in range(13):
            x = (j - 6) * 0.011
            z = -0.171 + 0.022 * (x / 0.069) ** 2 + 0.006 * (j % 2)
            y = -0.143 + 0.012 * (x / 0.069) ** 2 + 0.003 * (j % 2)
            strip(
                h, 0x865243, [(x, y, z, 0.001), (x + 0.003, y - 0.004, z + 0.009, 0.0018)], steps=1
            )


def torso(a):
    p = a.mount["Spine"]
    who = a.who
    shirt, _, _, skin = CAST[who]
    female = who in ("Bob", "Pony")
    formal = who in ("Lead", "Senior")
    waist = 0.174 if female else 0.186
    lathe(
        p,
        "Tailoring",
        shirt,
        [
            (-0.071, waist - 0.013, 0.127),
            (-0.054, waist + 0.014, 0.141),
            (0.03, waist + 0.01, 0.142),
            (0.16, waist - 0.008, 0.126),
            (0.32, 0.199, 0.146),
            (0.39, 0.222, 0.144),
            (0.432, 0.218, 0.12),
            (0.457, 0.177, 0.105),
            (0.484, 0.095, 0.082),
            (0.487, 0.044, 0.053),
        ],
    )
    cyl(p, (0, 0, 0.505), 0.071, 0.149, skin, "Neck")
    if female:
        hoop(p, (0, 0, 0.469), 0.105, 0.018, shirt).scale.y = 0.84
        if who == "Pony":
            for j in range(3):
                hoop(p, (0, 0, 0.453 + j * 0.012), 0.115 - j * 0.007, 0.006, 0xD77917).scale.y = (
                    0.85
                )
        else:
            strip(
                p,
                CREAM,
                [
                    (-0.087, -0.106, 0.458),
                    (-0.057, -0.149, 0.364),
                    (0, -0.161, 0.307),
                    (0.057, -0.149, 0.364),
                    (0.087, -0.106, 0.458),
                ],
                0.005,
            )
            ball(p, (0, -0.154, 0.303), (0.028, 0.014, 0.036), 0x528585)
    else:
        cloth = 0xF8ECE2 if who != "Host" else 0x41466A
        patch(
            p,
            cloth,
            [
                (-0.113, -0.144, 0.45),
                (0, -0.16, 0.228),
                (0.113, -0.144, 0.45),
                (0.065, -0.123, 0.48),
                (-0.065, -0.123, 0.48),
            ],
        )
        for i in (-1, 1):
            patch(
                p,
                CREAM if who != "Host" else 0x78788E,
                [
                    (0, -0.154, 0.435),
                    (i * 0.086, -0.112, 0.489),
                    (i * 0.104, -0.153, 0.455),
                    (i * 0.057, -0.162, 0.374),
                ],
            )
            if formal:
                patch(
                    p,
                    0x394875 if who == "Lead" else 0x857978,
                    [
                        (i * 0.095, -0.105, 0.485),
                        (i * 0.155, -0.107, 0.399),
                        (i * 0.117, -0.13, 0.385),
                        (i * 0.146, -0.13, 0.362),
                        (0, -0.158, 0.18),
                    ],
                )
        if who == "Junior":
            for j in range(5):
                ball(p, (0, -0.158, 0.355 - 0.062 * j), (0.014, 0.013, 0.014), 0x9E7D62)
            patch(
                p,
                0xDDD6BA,
                [
                    (0.061, -0.154, 0.329),
                    (0.137, -0.121, 0.329),
                    (0.133, -0.119, 0.263),
                    (0.094, -0.143, 0.248),
                    (0.061, -0.154, 0.264),
                ],
            )
        if formal:
            tie = 0x992138 if who == "Lead" else 0x176562
            ball(p, (0, -0.155, 0.410), (0.052, 0.043, 0.053), tie)
            patch(
                p,
                tie,
                [
                    (-0.016, -0.159, 0.396),
                    (-0.032, -0.164, 0.257),
                    (0, -0.165, 0.216),
                    (0.032, -0.164, 0.257),
                    (0.016, -0.159, 0.396),
                ],
            )
            for z in (0.16, 0.086, 0.014):
                ball(p, (0, -0.139, z), (0.022, 0.012, 0.022), 0xDAB674)
            patch(
                p,
                CREAM,
                [
                    (0.083, -0.144, 0.324),
                    (0.109, -0.144, 0.353),
                    (0.118, -0.136, 0.343),
                    (0.135, -0.139, 0.359),
                    (0.15, -0.126, 0.324),
                ],
            )
        if who == "Host":
            lathe(p, "Apron belt", CREAM, [(0.027, 0.208, 0.15), (0.094, 0.198, 0.147)])
            patch(
                p,
                CREAM,
                [
                    (-0.17, -0.152, 0.035),
                    (-0.174, -0.17, -0.30),
                    (0.177, -0.17, -0.30),
                    (0.17, -0.152, 0.035),
                ],
            )
    if who not in ("Host", "Pony"):
        for i in (-1, 1):
            strip(
                p,
                shirt if formal else 0xBDA183,
                [(i * 0.086, -0.125, 0.085), (i * 0.16, -0.087, 0.099)],
                0.006,
            )


def limb(a, name, c, r, cuff=None):
    p = a.mount[name]
    length = a.lengths[name]
    rows = [
        (-0.72, 0.40),
        (-0.56, 0.73),
        (-0.27, 0.975),
        (0, 1),
        (0.49 * length / r, 0.925),
        (0.83 * length / r, 0.827),
        (0.94 * length / r, 0.75),
        (length / r, 0.65),
        (length / r + 0.3, 0.39),
    ]
    disc(p, name, c, [(z * r, w * r) for z, w in rows], 16)
    if cuff:
        disc(
            p,
            "Wristband",
            cuff,
            [
                (length - 0.075, 0.79 * r),
                (length - 0.073, 0.854 * r),
                (length - 0.042, 0.852 * r),
                (length - 0.04, 0.73 * r),
            ],
            18,
        )
        hoop(p, (0, 0, length - 0.071), r * 0.814, r * 0.063, c)
    else:
        hoop(p, (0, 0, length * 0.80), r * 0.816, r * 0.04, c)


def beer(hand):
    # Handle centre lies at the wrist target. Keep the rim radius at 64 mm.
    p = obj("Mug", (0, -0.118, 0), hand)
    pale = 0xFFF7CA
    glass = 0xD1EBED
    disc(p, "Lager", 0xF69A12, [(-0.084, 0.055), (-0.08, 0.060), (-0.036, 0.061), (0.068, 0.061)])
    disc(
        p, "Glass foot", glass, [(-0.095, 0.055), (-0.091, 0.063), (-0.079, 0.063), (-0.077, 0.057)]
    )
    disc(
        p,
        "Foam",
        pale,
        [(0.042, 0.061), (0.051, 0.063), (0.086, 0.063), (0.092, 0.06), (0.099, 0.036)],
    )
    hoop(p, (0, 0, 0.084), 0.061, 0.003, 0xFFFFFF)
    hoop(p, (0, 0, -0.072), 0.059, 0.003, 0xF8C43C)
    for j in range(10):
        t = j * 0.6283
        x, y = cos(t), sin(t)
        ball(p, (x * 0.043, y * 0.043, 0.089), (0.034, 0.035, 0.024 + 0.012 * sin(j * 7)), pale)
        strip(
            p,
            0xFFCD45,
            [(0.060 * x, 0.060 * y, -0.07), (0.061 * x, 0.061 * y, 0.047)],
            0.0025,
            steps=1,
        )
        for k in range(2):
            ball(
                p,
                (x * 0.061, y * 0.061, -0.067 + 0.10 * ((j * 0.431 + k * 0.68) % 1)),
                (0.007,) * 3,
                0xFFF4A8,
            )
    for i in (-1, 1):
        strip(
            p,
            0xFFF5D2,
            [
                (i * 0.048, -0.038, -0.061, 0.001),
                (i * 0.048, -0.038, 0.003, 0.003),
                (i * 0.048, -0.038, 0.046, 0.002),
            ],
        )
    strip(
        p,
        glass,
        [
            (0, 0.05, -0.064),
            (0, 0.106, -0.064),
            (0, 0.118, -0.044),
            (0, 0.118, 0.049),
            (0, 0.105, 0.066),
            (0, 0.05, 0.066),
        ],
        0.011,
        "Handle",
    )


def hand_model(a, i, scene, skin):
    p = a.mount["Hand" + SIDES[i]]
    holding = i in a.grip
    typing = scene.name == "19" and a.who not in ("Bob", "Pony")
    q = obj("Glove", ZERO, p)
    if holding:
        beer(p)
        ball(q, (i * 0.021, 0.006, 0), (0.061, 0.071, 0.109), skin, "Palm")
        for j in range(4):
            z = 0.036 - 0.0235 * j
            strip(
                q,
                skin,
                [
                    (i * 0.022, -0.008, z, 0.015),
                    (0, -0.023, z, 0.014),
                    (-i * 0.021, -0.014, z, 0.013),
                    (-i * 0.022, 0.003, z, 0.011),
                    (-i * 0.016, 0.011, z, 0.006),
                ],
                name="Grip",
            )
        strip(
            q,
            skin,
            [
                (i * 0.028, 0.003, 0.017, 0.021),
                (i * 0.017, -0.019, 0.046, 0.018),
                (-i * 0.015, -0.026, 0.033, 0.012),
            ],
            name="Thumb",
        )
    else:
        ball(q, ZERO, (0.086, 0.064, 0.11), skin, "Palm")
        for j in range(4):
            x = (j - 1.5) * 0.019 * i
            f = (0.054, 0.068, 0.062, 0.042)[j]
            strip(
                q,
                skin,
                [
                    (x, 0, 0.027, 0.013),
                    (x * 1.1, -0.004, f, 0.012),
                    (x * 1.22, -0.017, 0.031 + f, 0.009),
                    (x * 1.22, -0.017, 0.039 + f, 0.003),
                ],
                name="Digit",
            )
        strip(
            q,
            skin,
            [
                (-i * 0.026, -0.007, 0, 0.021),
                (-i * 0.05, -0.017, 0.016, 0.014),
                (-i * 0.054, -0.021, 0.038, 0.009),
            ],
        )
        if typing:
            q.rotation_euler.x = radians(106)
        elif scene.name == "19" and i == 1:
            for j in range(11):
                turn(q, j / 10, y=15 * sin(j * 2.27), z=-45)
        else:
            q.rotation_euler.x = radians(174 if not a.seated else 98)


def scarf(a):
    b = a.mount["Spine"]
    lathe(
        b,
        "Cashmere",
        RUST,
        [
            (0.43, 0.171, 0.134),
            (0.452, 0.195, 0.15),
            (0.49, 0.194, 0.161),
            (0.562, 0.175, 0.151),
            (0.581, 0.147, 0.134),
        ],
    )
    for j in range(3):
        hoop(
            b, (0, 0, 0.45 + 0.046 * j), 0.181, 0.019, [0xAC2034, 0xD93831, 0xF14632][j]
        ).scale.y = 0.83
    anchor = obj("Knot", (0.1, 0.15, 0.495), b)
    ball(anchor, ZERO, (0.123, 0.136, 0.14), RUST)
    for j in range(7):
        p = obj("Scarf segment", ZERO if not j else (0, 0.076, 0), anchor)
        box(p, (0, 0.04, 0), (0.101, 0.092, 0.022), RUST)
        if j in (4, 5):
            box(p, (0, 0.03, 0), (0.102, 0.014, 0.024), 0xFBA34E)
        for k in range(37):
            turn(
                p,
                k / 36,
                x=(-34 if not j else 3) + 10 * sin(k * 0.82 - j * 0.75),
                y=4 * sin(k * 0.6 - j),
                z=5 * cos(k * 0.92 - j),
            )
        anchor = p
    for j in range(7):
        strip(
            anchor, RUST, [(0.015 * j - 0.045, 0.077, 0), (0.016 * j - 0.048, 0.13, -0.008)], 0.004
        )


def dress(a, scene):
    torso(a)
    portrait(a, scene)
    shirt, _, _, skin = CAST[a.who]
    for i, s in SIDES.items():
        cloth = CREAM if a.who == "Senior" else shirt
        limb(a, "Sleeve" + s, cloth, 0.077)
        limb(a, "Cuff" + s, cloth, 0.066, CREAM if a.who == "Lead" else cloth)
        ball(a.mount["Elbow" + s], ZERO, (0.137,) * 3, cloth)
        hand_model(a, i, scene, skin)
        limb(a, "Thigh" + s, PANTS, 0.094)
        limb(a, "Shin" + s, PANTS, 0.08)
        shoe = a.mount["Foot" + s]
        ball(shoe, (0, -0.051, -0.018), (0.149, 0.284, 0.121), 0x392737, "Oxford")
        ball(shoe, (0, -0.051, -0.062), (0.154, 0.288, 0.053), 0x171624, "Sole")
        for j in range(3):
            strip(
                shoe,
                0x84624E,
                [(-0.035, -0.044 - j * 0.021, 0.028), (0.035, -0.044 - j * 0.021, 0.03)],
                0.003,
            )
    if scene.name == "30b":
        scarf(a)
    if scene.name == "28d":
        scale = {
            "Bob": 0.938,
            "Junior": 1.019,
            "Senior": 0.976,
            "Lead": 1.036,
            "Pony": 0.944,
            "Host": 0.99,
        }[a.who]
        a.root.scale = (1, 1, scale)
