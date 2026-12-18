from math import sin, cos, pi, radians
from random import Random

from mathutils import Vector
from model import obj, ball, box, cyl, rod, rotate, key, move, INK
from craft import strip, disc, hoop, surface
from cast import CAST, limb
from sets import tint


def sleeves(a, name, c, r, cuff=None):
    if name.startswith(("Shin", "Thigh")):
        return limb(a, name, c, r, cuff)
    p = a.mount[name]
    L = a.lengths[name]
    n = 28
    rings = []
    lower = name.startswith("Cuff")
    for t, w in [
        (-0.13, 0.24),
        (-0.09, 0.73),
        (0, 1),
        (0.26, 0.97),
        (0.54, 0.94),
        (0.66, 0.856),
        (0.71, 0.94),
        (0.75, 0.96),
        (0.79, 0.81),
        (0.84, 0.91),
        (0.92, 0.94),
        (0.96, 0.81),
        (1, 0.76),
        (1.04, 0.38),
    ]:
        row = []
        for j in range(n):
            u = 2 * pi * j / n
            crease = sin(3 * u + t * 6) + 0.64 * sin(5 * u - t * 4)
            rad = r * w * (1 + 0.037 * crease) * (1.03 if not lower else 0.92)
            row.append((rad * cos(u), rad * sin(u), L * t + 0.005 * crease))
        rings.append(row)
    surface(p, "Wool", rings, c)
    if lower:
        disc(
            p,
            "Cufflinks",
            cuff,
            [(L - 0.045, 0.87 * r), (L - 0.006, 0.82 * r), (L + 0.005, 0.68 * r)],
        )
        ball(p, (0.79 * r, 0, L - 0.023), (0.009, 0.019, 0.019), 0xE6BB75, "Stud")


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
    if who in ("Junior", "Bob", "Pony"):
        for i in (-1, 1):
            for j in range(3):
                z = 0.066 * j + 0.053
                strip(
                    p,
                    fabric,
                    [
                        (i * 0.177, -0.049, z - 0.027, 0.002),
                        (i * 0.129, -0.103, z - 0.015, 0.008),
                        (i * 0.079, -0.127, z - 0.033, 0.006),
                        (i * 0.037, -0.13, z - 0.029, 0.001),
                    ],
                    name="Knit",
                )
    if who in ("Senior", "Lead"):
        for i in (-1, 1):
            strip(
                p,
                0x4B4961 if who == "Lead" else 0xA58A76,
                [(i * 0.143, -0.133, 0.363), (i * 0.068, -0.152, 0.274), (0.001, -0.163, 0.183)],
                0.002,
            )
        for j in range(5):
            z = 0.246 + 0.028 * j
            strip(
                p,
                0xDA7A51 if who == "Lead" else 0x67A69B,
                [(-0.02, -0.168, z - 0.005), (0.02, -0.168, z + 0.013)],
                0.002,
            )
    if who == "Pony":
        for j in range(5):
            hoop(p, (0, 0, 0.457 + j * 0.01), 0.116 - j * 0.007, 0.01, 0xE47E1D, "Knit").scale.y = (
                0.84
            )
    for i in (-1, 1):
        ball(p, (i * 0.182, 0, 0.398), (0.15, 0.146, 0.149), fabric, "Wool")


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
    for j in range(18):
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
    for j in range(510):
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


def acting(original):
    from mathutils import Matrix, Euler

    def sample(a, s):
        pose = original(a, s)
        t = (s.frame_current - 1) / (s.frame_end - 1)
        i = a.index
        if s.name == "28d":
            laugh = sin(pi * t)
            lean = [0.087, 0.079, 0.078, -0.071, -0.064, -0.104][i]
            body = pose["Spine"]
            delta = (
                Euler((0.093 * laugh, 0.51 * lean * (0.55 + laugh), 0.081 * sin(3 * t + i)))
                .to_matrix()
                .to_4x4()
            )
            pose["Spine"] = body @ delta
            pose["Head"] @= (
                Euler(
                    (
                        -0.105 * laugh + 0.061 * sin(11 * t + i),
                        lean * 0.55 + 0.04 * cos(9 * t + i),
                        -0.22 * lean,
                    )
                )
                .to_matrix()
                .to_4x4()
            )
            side = 1 if i < 3 else -1
            free = "Hand" + (".L" if side == 1 else ".R")
            elbow = "Elbow" + free[-2:]
            anchor = "Hand" + (".R" if side == 1 else ".L")
            # Relax the free arm behind a neighbour, or tuck a hand in a pocket.
            if i in (0, 2, 4):
                pose[free].translation = (side * 0.392, 0.225, 0.37 + 0.037 * laugh)
                pose[elbow].translation = (side * 0.209, 0.249, 0.314)
            else:
                pose[free].translation = (side * 0.134, -0.172, 0.018)
                pose[elbow].translation = (side * 0.225, 0.041, 0.188)
            wrist = pose[anchor]
            wrist.translation.z += [0.047, 0.098, 0.063, 0.012, 0.111, 0.055][i] * laugh
            wrist.translation.x += side * 0.035
            wrist.translation.y -= 0.066 * laugh
            wrist = delta.inverted() @ wrist
            wrist.translation.x -= side * 0.04 * laugh
            # Compose the raised mugs in the gaps between faces.
            view_x = [-0.418, -0.26, -0.144, 0.137, 0.267, 0.411][i]
            world = a.root.matrix_world @ pose["Spine"]
            mug = world @ wrist @ Vector((0, -0.118, 0))
            mug.x = 0.066 + view_x * (mug.y + 3.44) * 0.928
            wrist.translation = world.inverted() @ mug - wrist.to_3x3() @ Vector((0, -0.118, 0))
            # Show fingers on the handle, keeping the wrist aligned with the mug.
            center = wrist @ Vector((0, -0.118, 0))
            wrist @= Matrix.Rotation(-side * 0.48, 4, "Z")
            wrist.translation = center - wrist.to_3x3() @ Vector((0, -0.118, 0))
            pose[anchor] = wrist
        elif s.name == "19":
            pose["Head"] @= Matrix.Rotation(-0.27 if i < 2 else 0.24, 4, "Z")
        elif s.name == "11":
            pose["Head"] @= Matrix.Rotation(-0.13 * sin(pi * t), 4, "X")
            who = a.who
            offset = {"Pony": -0.169, "Bob": 0.169, "Junior": 0.084, "Senior": -0.084}.get(who, 0)
            if offset:
                body = pose["Spine"]
                delta = Matrix.Rotation(offset, 4, "Y")
                pose["Spine"] = body @ delta
                for k in ("Hand.L", "Hand.R"):
                    pose[k] = delta.inverted() @ pose[k]
                pose["Head"] @= Matrix.Rotation(-offset * 0.67, 4, "Y")
        return pose

    return sample
