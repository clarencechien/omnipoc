from math import sin, cos, pi, radians
from random import Random

from mathutils import Vector
from model import obj, ball, box, cyl, rod, rotate, key, move, INK
from craft import strip, disc, hoop
from cast import CAST
from sets import tint


def dolly(scene, first, last, lens):
    cam = scene.camera
    cam.animation_data_clear()
    cam.data.animation_data_clear()
    cam.rotation_mode = "QUATERNION"
    for k, (at, look) in enumerate([first, last]):
        move(cam, k, at)
        key(cam, k, "rotation_quaternion", (Vector(look) - Vector(at)).to_track_quat("-Z", "Y"))
        cam.data.lens = lens[k]
        cam.data.keyframe_insert("lens", frame=1 if k == 0 else scene.frame_end)


def finish(scene, actors):
    if scene.name == "28d":
        dolly(
            scene,
            ((0.066, -3.48, 1.45), (0.065, 0.34, 1.38)),
            ((0.066, -3.4, 1.51), (0.065, 0.34, 1.41)),
            (38.5, 39),
        )
    if scene.name == "11":
        dolly(
            scene,
            ((0, -3.15, 2.06), (0, 0.31, 1.115)),
            ((0, -2.89, 1.948), (0, 0.34, 1.098)),
            (33, 34.5),
        )
    if scene.name == "19":
        dolly(
            scene,
            ((-0.05, -4.25, 2.15), (0, -0.12, 1.046)),
            ((0.125, -4.06, 2.14), (0, -0.15, 1.046)),
            (33, 34),
        )
    for a in actors:
        details(a, scene)
    if scene.name in ("11", "28d"):
        interior(scene)
    if scene.name == "19":
        studio(scene)
    if scene.name == "30b":
        embankment(scene)


def details(a, scene):
    p = a.mount["Spine"]
    who = a.who
    fabric = CAST[who][0]
    for child in p.children:
        if child.name.startswith("Tailoring"):
            for v in child.data.vertices:
                x, y, z = v.co
                f = 1 + 0.025 * sin(57 * z + 24 * x) + 0.016 * cos(88 * y + 42 * z)
                v.co.xy = x * f, y * f
    if scene.name == "28d":
        # Stagger the row and bring the party closer together.
        a.root.location.x = (a.index - 2.5) * 0.488 + 0.065
        a.root.location.y = [0.338, 0.363, 0.375, 0.319, 0.342, 0.356][a.index]
        a.root.rotation_euler.z = radians([11, 6, 4, -4, -7, -10][a.index])
    if who == "Pony":
        for j in range(5):
            hoop(
                p, (0, 0, 0.457 + j * 0.01), 0.116 - j * 0.007, 0.01, 0xE47E1D, "Knit"
            ).scale.y = 0.84


def interior(s):
    rng = Random(431)
    for o in list(s.objects):
        if o.type != "MESH" or o.parent:
            continue
        x, y, z = o.location
        if abs(y - 2.817) < 0.002 or abs(y - 1.568) < 0.003:
            o.hide_render = True
            o.hide_set(True)
        if abs(z + 0.05) < 0.002:
            o.name = "Floor"
        if abs(y - 2.87) < 0.002:
            tint(o, 0x192B54)
        if o.name.startswith("Noren"):
            tint(o, 0x292A48)
    for j in range(11):
        x = 0.5 + j * 0.288
        h = rng.uniform(0.49, 1.1)
        box(
            None,
            (x, 2.818, 0.966 + h * 0.5),
            (0.278, 0.009, h),
            0x15254B if j % 2 else 0x1A3159,
            "Skyline",
        )
        for k in range(7):
            for v in (-1, 1):
                if k * 0.126 + 0.082 < h and rng.random() < 0.67:
                    box(
                        None,
                        (x + 0.068 * v, 2.808, 1.027 + k * 0.126),
                        (0.066, 0.008, 0.048),
                        rng.choice([0xFFA446, 0xFFCC6A, 0x4793BE, 0x8BA6D2, 0x285077]),
                        "Window",
                    )
    # Warm pin lights draped over the bar and reflected in the windows.
    for j in range(57):
        x = -3.6 + 0.132 * j
        z = 2.023 + 0.22 * cos(x * 2.6)
        r = 0.017 + 0.015 * rng.random()
        ball(None, (x, 2.652, z), (r,) * 3, 0xFFD16E, "Festoon")
        if j % 3 == 0:
            ball(None, (x + 0.024, 2.66, z - 0.062), (0.012,) * 3, 0xFFE9A1, "Festoon")
    for j in range(12):
        x = -3.37 + 0.575 * j
        z = 2.34 + 0.12 * cos(j * 0.95)
        ball(None, (x, 1.831, z), (0.066,) * 3, 0xFECD7E, "Bulb")
        cyl(None, (x, 1.831, z + 0.046), 0.026, 0.043, INK)
        rod(None, (x, 1.831, z + 0.058), (x, 1.831, 2.89), 0.006, INK)
    for k in range(3):
        z = 1.32 + 0.48 * k
        box(None, (-2.28, 2.733, z), (2.23, 0.01, 0.015), 0xFFB862, "Light")
    for j in range(16):
        box(
            None,
            (-3.949 + j * 0.167, 1.172, 0.456),
            (0.155, 0.03, 0.84),
            rng.choice([0x823E2D, 0x6C302B, 0x944735]),
            "Plank",
        )
    # Scalloped noren with a stylised white ume blossom crest.
    for j in range(5):
        x = -1.055 + 0.29 * j
        for k in range(5):
            a = k * pi * 0.4
            rotate(
                ball(
                    None,
                    (x + 0.034 * sin(a), 2.641, 1.825 + 0.034 * cos(a)),
                    (0.03, 0.012, 0.042),
                    0xFFE49D,
                ),
                y=k * 72,
            )
        for u in (-1, 1):
            box(None, (x + u * 0.117, 2.67, 1.974), (0.004, 0.009, 0.537), 0xCD7550)
    for j in range(19):
        box(
            None,
            (-4.18 + j * 0.455, 2.896, 2.60),
            (0.44, 0.047, 0.45),
            0x9D5437 if j % 2 else 0x964A32,
            "Plank",
        )
    if s.name == "11":
        for x in (-0.305, 0.305):
            dish = obj("Aizome", (x, -0.302, 0.724))
            disc(
                dish,
                "Ceramic",
                0x244765,
                [(0.002, 0.069), (0.033, 0.098), (0.046, 0.104), (0.037, 0.091), (0.014, 0.041)],
            )
            hoop(dish, (0, 0, 0.046), 0.103, 0.003, 0xEFE3CD)
            for k in range(13):
                angle = k * 2.4
                piece = ball(
                    dish,
                    (0.061 * sin(angle), 0.062 * cos(angle), 0.041 + 0.013 * sin(k)),
                    (0.074, 0.025, 0.019),
                    rng.choice([0x76912E, 0xA6C24A, 0xCDD769]),
                )
                rotate(piece, z=angle * 55)
        for x in (-0.886, 0.846):
            p = obj("Karaage", (x, 0.034, 0.723))
            disc(
                p,
                "Bowl",
                0x264459,
                [(0.002, 0.085), (0.049, 0.128), (0.079, 0.147), (0.073, 0.14), (0.019, 0.073)],
            )
            hoop(p, (0, 0, 0.079), 0.144, 0.003, 0xC9AC7D)
            for j in range(11):
                a = j * 2.4
                ball(
                    p,
                    (0.079 * sin(a), 0.072 * cos(a), 0.078 + 0.024 * sin(j * 6)),
                    (0.083, 0.076, 0.077),
                    rng.choice([0xDE7127, 0xF39F48, 0xD47637, 0x67A035]),
                )
            ball(p, (0, 0, 0.111), (0.112, 0.084, 0.063), 0xEEAE44)
        for j in range(2):
            x = (-1) ** j * 1.088
            cyl(None, (x, 0.465, 0.795), 0.051, 0.146, 0x572823)
            cyl(None, (x, 0.465, 0.878), 0.054, 0.03, 0xB72934)


def studio(s):
    rng = Random(231)
    for o in list(s.objects):
        if o.type != "MESH":
            continue
        x, y, z = o.location
        if z < -0.018 and o.scale.x > 9:
            o.name = "Tatami"
            tint(o, 0x748699)
        if x > 4.91 and z > 0.78:
            if abs(x - 4.929) < 0.003:
                o.name = "Window"
            if abs(x - 5.1) < 0.01:
                o.name = "Paper"
        if abs(y - 3.719) < 0.005:
            o.location.y -= 0.036
    for j in range(7):
        x = -2.85 + j * 0.46
        for k in range(2):
            box(None, (x, 3.685, 1.77 + k * 0.11), (0.183, 0.015, 0.014), 0x485974)
        box(None, (x, 3.685, 1.68), (0.28, 0.015, 0.006), 0x7596A4)
    for j in range(3):
        a = -2.24 + 1.31 * j
        for k in range(3):
            box(
                None,
                (a, 3.704, 2.087 - k * 0.085),
                (0.532 - 0.086 * k, 0.01, 0.016),
                0xBDA187 if k == 0 else 0x7798AC,
            )
    for j in range(22):
        y = -3.8 + 0.35 * j
        box(None, (4.748, y, 2.898), (0.09, 0.046, 0.47), 0x566C7D)
    # Shelves carry files, alternating spine colour and labels.
    for j in range(3):
        z = 0.08 + 0.565 * j
        box(None, (1.376, 3.58, z), (1.12, 0.585, 0.036), 0x935235, "Plank")
        if j == 2:
            break
        for k in range(8):
            x = 0.929 + 0.124 * k
            box(
                None,
                (x, 3.51, z + 0.247),
                (0.112, 0.354, 0.432),
                rng.choice([0x2C5969, 0xCEE3CD, 0xC36A36, 0xF6C581]),
            )
            box(None, (x, 3.326, z + 0.292), (0.065, 0.006, 0.186), 0xEAE5D2)
            box(None, (x, 3.321, z + 0.333), (0.04, 0.003, 0.013), INK)
    for x in (0.822, 1.937):
        box(None, (x, 3.58, 0.569), (0.042, 0.585, 1.209), 0x925B3C, "Plank")
    for j in range(2):
        for k in range(4):
            x = -0.294 + j * 0.615
            y = -1.83 + j * 0.81
            rotate(
                box(
                    None,
                    (x, y, 0.725 + k * 0.005),
                    (0.215, 0.256, 0.004),
                    0xFFFFDB if k else 0x276774,
                ),
                z=8 - k,
            )
            for r in range(4):
                box(
                    None,
                    (x, y + 0.076 - r * 0.032, 0.744),
                    (0.146 - 0.018 * r, 0.004, 0.001),
                    0x798596,
                )
        rod(None, (x - 0.109, y, 0.753), (x - 0.138, y + 0.157, 0.754), 0.006, 0x123648)
    for j in range(22):
        y = -4.0 + j * 0.36
        for k in range(3):
            box(None, (4.762, y, 2.526 - k * 0.087), (0.09, 0.36, 0.021), 0xFFF8DA)


def embankment(s):
    rng = Random(2077)
    for o in list(s.objects):
        if o.type != "MESH":
            continue
        x, y, z = o.location
        if (
            o.name.startswith("Shadow")
            or -0.213 < z < -0.17
            or abs(z - 0.001) < 0.0001
            and o.scale.y > 5
        ):
            o.hide_render = True
            o.hide_set(True)
        elif abs(z + 0.24) < 0.003:
            o.name = "River"
        elif abs(z + 0.071) < 0.003:
            o.name = "Bank"
        elif abs(z - 3.085) < 0.004 and o.scale.x > 0.21:
            o.name = "Lamp"
        elif y > 11 and o.scale.x > 1:
            o.name = "Skyline"
        elif o.name.startswith("Snow"):
            o.scale *= 0.65
    for j in range(-12, 18):
        x = -6.0 + j * 1.56
        y = 12.6
        h = rng.uniform(0.68, 1.95)
        box(
            None,
            (x, y, h * 0.5 - 0.22),
            (1.47, 0.45, h),
            rng.choice([0x372D4B, 0x20335B, 0x1E2E51]),
            "Skyline",
        )
        for k in range(5):
            for i in range(4):
                if i * 0.3 + 0.26 < h:
                    box(
                        None,
                        (x - 0.52 + k * 0.26, 12.352, 0.033 + i * 0.3),
                        (0.131, 0.031, 0.159),
                        rng.choice([0xFFB654, 0xBC6A31, 0x476590, 0x315387]),
                        "Window",
                    )
        box(None, (x, 12.36, h - 0.206), (1.55, 0.41, 0.074), 0x8493B7)
        box(None, (x, 12.34, 0.04), (1.51, 0.035, 0.048), 0xF2A047, "Window")
        for k in (0, 1):
            xx = x + 0.73 * k
            rod(None, (xx, 11.95, -0.128), (xx, 11.95, 0.96), 0.031, INK)
            for i in range(3):
                ball(
                    None,
                    (xx + 0.16 * cos(i * 2), 11.95 + 0.13 * sin(i * 2), 0.81 + 0.14 * i),
                    (0.57, 0.42, 0.44),
                    0x142448,
                )
    for j in range(112):
        x = -6.0 + j * 0.216
        h = rng.uniform(0.038, 0.135)
        ball(None, (x, 1.89, 0.003), (0.415, rng.uniform(0.25, 0.56), h * 2), 0xA9C3EA, "Snowbank")
        if j % 5 == 1:
            for k in range(9):
                xx = x + rng.uniform(-0.14, 0.14)
                z = rng.uniform(0.095, 0.29)
                strip(
                    None,
                    0x554955,
                    [
                        (x, 1.738, 0.017, 0.005),
                        (xx, 1.713, z, 0.003),
                        (xx + 0.04, 1.716, z + 0.04, 0.001),
                    ],
                    steps=2,
                )
    for k in range(120):
        x = -16.0 + k * 0.24
        z = 0.51 + 0.121 * sin(x * 0.8)
        r = 0.022 + 0.045 * rng.random()
        ball(None, (x, 10.15, z), (r,) * 3, 0xFFB645 if k % 4 else 0x60C1FF, "Festoon")
    for j in range(670):
        x = rng.uniform(-5, 14)
        y = rng.uniform(-2.5, 8)
        z = rng.uniform(0, 8.4)
        r = rng.uniform(0.006, 0.023)
        o = ball(None, (x, y, z), (r,) * 3, 0xFFFFFE, "Snow")
        for k in range(5):
            move(o, k / 4, (x + 0.3 * k + 0.15 * sin(k + j), y, z - 1.247 * k))
    dolly(
        s,
        ((-5.94, -2.38, 1.26), (-2.14, 0.19, 1.197)),
        ((-0.407, -2.86, 1.36), (4.31, 0.23, 1.33)),
        (31, 32),
    )


def coverage(s):
    """Cut on the gesture. Keep the two single-frame transitions constant."""
    marks = {
        "28d": [
            (1, (-0.028, -3.47, 1.39), (0.064, 0.34, 1.352), 37),
            (80, (0.07, -3.244, 1.48), (0.064, 0.34, 1.397), 37),
            (81, (0.116, -1.56, 1.505), (-0.145, 0.30, 1.572), 42),
            (111, (-0.087, -1.522, 1.57), (-0.16, 0.286, 1.59), 44),
            (112, (0.07, -3.264, 1.49), (0.064, 0.34, 1.397), 37),
            (162, (0.078, -3.488, 1.477), (0.066, 0.34, 1.382), 38),
        ],
        "11": [
            (1, (0.151, -1.19, 1.282), (0.006, 0.69, 1.226), 41),
            (32, (-0.047, -1.116, 1.337), (0, 0.55, 1.216), 41),
            (33, (-0.059, -3.05, 2.017), (0, 0.30, 1.135), 34),
            (64, (0, -2.743, 1.974), (0, 0.35, 1.106), 35.7),
            (99, (0.08, -2.76, 1.946), (0, 0.27, 1.124), 35),
            (100, (-0.45, -1.08, 1.51), (-0.061, 0.49, 1.25), 53),
            (127, (-0.296, -1.095, 1.422), (-0.05, 0.503, 1.268), 54),
        ],
        "19": [
            (1, (-0.205, -4.31, 2.17), (0, -0.15, 1.05), 34),
            (47, (0.038, -4.134, 2.066), (0, -0.14, 1.083), 34),
            (48, (-1.063, -1.769, 1.293), (0.749, -1.37, 1.201), 53),
            (85, (-1.095, -2.061, 1.363), (0.798, -1.35, 1.213), 59),
            (86, (0.072, -4.026, 2.103), (0, -0.106, 1.06), 34),
            (118, (0.155, -4.107, 2.153), (0, -0.106, 1.06), 34),
        ],
        "30b": [
            (1, (-6.039, -2.353, 1.15), (-2.155, 0.178, 1.116), 30),
            (55, (-2.75, -3.697, 1.219), (0.12, 0.168, 1.13), 32),
            (56, (1.269, -0.556, 1.53), (-0.228, 0.14, 1.57), 47),
            (111, (3.832, -0.55, 1.526), (2.115, 0.144, 1.56), 52),
            (112, (-1.51, -3.67, 1.395), (2.645, 0.186, 1.143), 33),
            (150, (-0.51, -3.257, 1.357), (4.16, 0.188, 1.16), 32),
        ],
    }
    if s.name not in marks:
        return
    cam = s.camera
    cam.animation_data_clear()
    cam.data.animation_data_clear()
    cam.rotation_mode = "QUATERNION"
    points = marks[s.name]
    for f, at, aim, lens in points:
        cam.location = at
        cam.rotation_quaternion = (Vector(aim) - Vector(at)).to_track_quat("-Z", "Y")
        cam.data.lens = lens
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_quaternion", frame=f)
        cam.data.keyframe_insert("lens", frame=f)
    for owner in (cam, cam.data):
        for fc in owner.animation_data.action.fcurves:
            for j, k in enumerate(fc.keyframe_points[:-1]):
                if points[j + 1][0] == points[j][0] + 1:
                    k.interpolation = "CONSTANT"
                else:
                    k.interpolation = "LINEAR"
