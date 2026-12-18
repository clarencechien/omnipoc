"""Additional set dressing on top of the original four stages."""

from math import sin, cos, pi, sqrt
from random import Random
from model import obj, box, ball, cyl, rotate, rod, move, turn, key, ZERO, WOOD, IVORY, INK
from craft import strip, hoop, disc, pigment


def tint(o, color):
    o.material_slots[0].link = "OBJECT"
    o.material_slots[0].material = pigment(color)


def lanterns(scene):
    for root in list(scene.objects):
        if not root.name.startswith("Chochin"):
            continue
        office = scene.name == "19"
        r = 0.181 if office else 0.204
        for child in root.children:
            if child.name.startswith("Cylinder") and child.scale.z < 0.01:
                child.hide_render = True
                child.hide_set(True)
        for k in range(-7, 8):
            z = r * k * 0.148
            rr = r * sqrt(1 - (z / (1.375 * r)) ** 2)
            hoop(root, (0, 0, z), rr, 0.003, 0xC7A18A if office else 0x8B2D25)
        if office:
            ball(root, (0, -0.19, -0.093), (0.044, 0.024, 0.012), 0x58DEE8)
            for i in (-1, 1):
                arm = obj("Spirit wing", (i * 0.156, 0, 0), root)
                ball(arm, (i * 0.054, 0, 0), (0.139, 0.067, 0.053), 0xFDF2DD)
                for k in range(17):
                    turn(arm, k / 16, y=i * (16 + 31 * sin(k * pi * 0.5)))
        else:
            for child in root.children:
                if child.name.startswith("Oval"):
                    tint(child, 0xFF4F1A)
            hoop(root, (0, -r, 0.005), 0.067, 0.011, 0xFFE89A).rotation_euler.x = pi / 2


def timber(x, y, w, d, rng):
    # Plank and grain detail in the table plane.
    for j in range(10):
        t = y - d / 2 + d * (j + 0.5) / 10
        c = rng.choice([0xB56539, 0xA95835, 0xAC5C39, 0xB26440])
        box(None, (x, t, 0.718), (w - 0.001, d / 10 - 0.002, 0.006), c, "Cherry")
        for _ in range(4):
            x0 = x + rng.uniform(-w * 0.46, w * 0.15)
            z = t + rng.uniform(-0.033, 0.033)
            strip(
                None,
                0x96472D,
                [
                    (x0, z, 0.721, 0.0002),
                    (x0 + 0.084, z + 0.002, 0.721, 0.0012),
                    (x0 + rng.uniform(0.21, 0.31), z - 0.002, 0.721, 0.001),
                    (x0 + 0.33, z, 0.721, 0.0002),
                ],
                n=4,
                steps=1,
            )


def izakaya(scene):
    rng = Random(50)
    for o in list(scene.objects):
        if o.type != "MESH" or o.parent:
            continue
        x, y, z = o.location
        if 2.7 < y < 3.02:
            if abs(y - 3) < 0.01:
                tint(o, 0x8F4C30)
            elif abs(y - 2.87) < 0.001 and x > 1:
                tint(o, 0x14213F)
            elif abs(y - 2.817) < 0.001:
                tint(o, rng.choice([0xFFB245, 0x70B9EA, 0x375088]))
            elif abs(y - 2.78) < 0.001 or abs(y - 2.805) < 0.001:
                o.hide_render = True
                o.hide_set(True)
            else:
                tint(o, 0x462437)
        if scene.name == "11" and abs(y) < 0.01 and 0.735 < z < 0.83:
            o.hide_render = True
            o.hide_set(True)
    # Sake shelf, striped labels, amber lamps, cloth valance.
    for j in range(3):
        z = 0.95 + j * 0.48
        box(None, (-2.35, 2.65, z), (2.29, 0.33, 0.056), 0x492033)
        box(None, (-2.35, 2.479, z - 0.005), (2.24, 0.012, 0.014), 0xF59338)
        for k in range(13):
            p = obj("Tokkuri", (-3.45 + 0.176 * k, 2.63, z + 0.027))
            s = rng.uniform(0.81, 1.06)
            p.scale = (1, 1, s)
            col = rng.choice([0x3A3142, 0x1D524D, 0x714030, 0x404568, 0x68372D])
            disc(
                p,
                "Bottle",
                col,
                [
                    (0, 0.061),
                    (0.009, 0.067),
                    (0.212, 0.067),
                    (0.236, 0.054),
                    (0.266, 0.024),
                    (0.349, 0.022),
                ],
                12,
            )
            cyl(p, (0, 0, 0.351), 0.025, 0.04, 0xE0A24C)
            cyl(p, (0, 0, 0.132), 0.068, 0.142, IVORY)
            box(p, (0, -0.069, 0.132), (0.039, 0.004, 0.107), col)
    for j in range(5):
        x = -1.055 + 0.29 * j
        box(None, (x, 2.69, 1.942), (0.271, 0.025, 0.683), 0x28304A, "Noren")
        rotate(hoop(None, (x, 2.669, 1.825), 0.077, 0.012, 0xF4C380), x=90)
        for z in (1.633, 1.671):
            box(None, (x, 2.668, z), (0.268, 0.013, 0.012), 0xC6764A)
    for i in range(9):
        x = -2.79 + i * 0.65
        z = 2.18 + 0.045 * cos(i * 1.7)
        ball(None, (x, 1.568, z), (0.082,) * 3, 0xFFE19A)
        cyl(None, (x, 1.568, z + 0.067), 0.022, 0.067, INK)
        rod(None, (x, 1.568, z + 0.1), (x, 1.568, 2.95), 0.006, INK)
    lanterns(scene)
    if scene.name == "11":
        timber(0, 0, 2.46, 1.1, rng)
        for x, y in [(-0.923, -0.28), (0.926, 0.31), (-0.52, 0.04), (0.52, -0.04), (0, -0.37)]:
            p = obj("Izakaya small plates", (x, y, 0.722))
            disc(
                p,
                "Porcelain",
                0xEAE2CB,
                [
                    (0, 0.092),
                    (0.013, 0.12),
                    (0.039, 0.144),
                    (0.043, 0.142),
                    (0.024, 0.106),
                    (0.019, 0.02),
                ],
            )
            hoop(p, (0, 0, 0.042), 0.138, 0.006, 0x305676)
            for k in (-1, 0, 1):
                food = obj("Nigiri", (k * 0.072, 0, 0.031), p)
                rotate(food, z=-14)
                ball(food, ZERO, (0.064, 0.108, 0.041), 0xFFF2C7)
                ball(food, (0, 0, 0.021), (0.065, 0.128, 0.031), 0xF4643C if y < 0 else 0xDC4539)
                for j in range(-2, 3):
                    rotate(ball(food, (0, 0.016 * j, 0.035), (0.057, 0.006, 0.004), 0xFFA469), z=26)
            for side in (-1, 1):
                rod(
                    p,
                    (-0.153, -0.17 + side * 0.008, 0.009),
                    (0.138, -0.17 + side * 0.008, 0.009),
                    0.005,
                    0x462934,
                )
    else:
        # Small dolly in for the group portrait, ending on their expressions.
        cam = scene.camera
        cam.data.lens = 38
        cam.data.keyframe_insert("lens", frame=1)
        cam.data.lens = 39.3
        cam.data.keyframe_insert("lens", frame=scene.frame_end)
        for t in (0, 1):
            move(cam, t, (0.067, -3.4, 1.61 + 0.067 * t))


def office_set(scene):
    rng = Random(26)
    for o in list(scene.objects):
        if o.name.startswith("Tabletop"):
            tint(o, 0xC9915B)
        if o.name.startswith("Laptop"):
            for j in range(5):
                for k in range(10):
                    box(
                        o,
                        (-0.131 + 0.029 * k, 0.032 * j - 0.06, 0.037),
                        (0.026, 0.021, 0.004),
                        0x586783,
                        "Keycap",
                    )
            # A simple notebook logo and editor lines.
            for d in o.children:
                if d.name.startswith("Display"):
                    rotate(cyl(d, (0, 0.017, 0), 0.023, 0.004, 0xAEC9CB), x=90)
                    for j in range(7):
                        w = rng.uniform(0.08, 0.25)
                        box(
                            d,
                            (-0.128 + w / 2, -0.028, 0.072 - j * 0.023),
                            (w, 0.006, 0.009),
                            0x417183 if j % 3 else 0xE18C44,
                        )
        if o.name.startswith("Cylinder") and abs(o.location.z - 0.795) < 0.001:
            cyl(None, (*o.location.xy, 0.868), 0.048, 0.006, 0x4A271F)
            rotate(
                hoop(None, (o.location.x, o.location.y + 0.061, 0.797), 0.033, 0.008, IVORY), y=90
            )
        if o.name.startswith("Back"):
            tint(o, 0x365065)
    for j in range(7):
        box(None, (0, -1.99 + 0.54 * j, 0.72), (1.15, 0.009, 0.003), 0x925F48)
    for j in range(3):
        box(
            None,
            (-1.4 + j * 0.18, 3.721, 1.89),
            (0.146, 0.012, 0.127),
            [0xFFA729, 0xF95639, 0x42BCB9][j],
        )
        box(
            None,
            (-1.4 + j * 0.18, 3.721, 1.707),
            (0.146, 0.012, 0.127),
            [0xFFE584, 0xF48351, 0x38B9A9][j],
        )
    for j in range(6):
        box(
            None,
            (-2.37 + j * 0.115, 3.719, 1.24 + 0.051 * j),
            (0.08, 0.015, 0.22 + 0.102 * j),
            0x4D98AC,
        )
    for x, y in [(-2.15, 2.01), (2.723, 0.054), (-2.57, -1.45), (3.645, 3.073)]:
        p = obj("Rubber tree", (x, y, 0))
        disc(p, "Planter", 0xD47D4E, [(0, 0.164), (0.342, 0.234), (0.382, 0.237)])
        cyl(p, (0, 0, 0.38), 0.218, 0.022, WOOD)
        for j in range(19):
            stem = obj("Leaf", ZERO, p)
            stem.rotation_euler.z = j * 2.4
            height = 0.55 + 0.043 * j
            length = 0.39 - 0.011 * j
            rod(stem, (0, 0, 0.37), (length * 0.7, 0, height), 0.009, 0x22594D)
            rotate(
                ball(
                    stem,
                    (length * 0.77, 0, height + 0.04),
                    (0.33, 0.136, 0.035),
                    [0x318060, 0x489568, 0x1B675D][j % 3],
                ),
                y=-12 - j * 2,
            )
    for j in range(3):
        x = 0.074 * j - 0.092
        box(
            None,
            (x, -1.91, 0.725 + j * 0.006),
            (0.18, 0.229, 0.008),
            [0x3E8075, 0xFBEAD6, 0xE79C54][j],
        )
    lanterns(scene)


def riverside(scene, actor):
    rng = Random(25)
    scene.world.color = (0.014, 0.032, 0.10)
    for o in list(scene.objects):
        if o.type != "MESH" or o.parent:
            continue
        x, y, z = o.location
        if o.name.startswith("Snow"):
            tint(o, 0xF9F9FF)
            o.scale *= rng.uniform(0.41, 1.04)
        elif abs(z + 0.071) < 0.01:
            tint(o, 0x99B5D8)
            o.scale.x = 80
            o.scale.y = 10
            o.location.y = -3
        elif abs(z + 0.24) < 0.01:
            tint(o, 0x14345C)
            o.scale.x = 100
        elif y > 11:
            if o.scale.x > 1:
                tint(o, rng.choice([0x23375A, 0x1D335B, 0x1F284A, 0x2E4664]))
            else:
                tint(o, rng.choice([0xFFC764, 0xFFEAAC, 0x5BA6D6, 0x33557D]))
        elif 0.4 < z < 1 and abs(y - 1.9) < 0.03 and o.scale.z > 4:
            o.scale.z = 70
    for i in range(10, 27):
        cyl(None, (i * 1.4, 1.9, 0.491), 0.035, 0.982, INK)
    rod(None, (-12, 1.9, 0.948), (37, 1.9, 0.948), 0.017, 0xD1E7FF)
    for x in (-7, -2, 4, 9, 15, 21):
        p = obj("Riverside lamps", (x, 1.591, 0))
        if x > 9:
            cyl(p, (0, 0, 1.49), 0.061, 2.98, INK)
            cyl(p, (0, 0, 3.085), 0.152, 0.312, IVORY)
        disc(
            p,
            "Base",
            0x12213F,
            [(0, 0.139), (0.074, 0.137), (0.091, 0.111), (0.27, 0.11), (0.33, 0.071)],
        )
        disc(p, "Hat", 0x17233D, [(3.25, 0.223), (3.28, 0.226), (3.39, 0.066), (3.457, 0.028)])
        for k in range(5):
            rod(
                p,
                (0.155 * cos(k * 1.257), 0.155 * sin(k * 1.257), 2.93),
                (0.155 * cos(k * 1.257), 0.155 * sin(k * 1.257), 3.26),
                0.009,
                INK,
            )
        hoop(p, (0, 0, 2.938), 0.157, 0.018, INK)
        for j in range(4):
            ball(
                p,
                (j * 0.247 - 0.283, 0.16, 0.025),
                (0.68, 0.57, 0.205 + rng.random() * 0.17),
                0xACC9EB,
            )
    for j in range(36):
        x = -6 + j * 1.36
        h = rng.uniform(3.1, 7.75)
        box(None, (x, 14, h / 2 - 1), (1.29, 1, h), 0x162F51 if j % 3 else 0x182845)
        for k in range(7):
            for i in (-1, 0, 1):
                box(
                    None,
                    (x + i * 0.32, 13.475, h - 1.32 - k * 0.38),
                    (0.152, 0.057, 0.196),
                    rng.choice([0x5681AA, 0xFDBD6C, 0xFFEAA8, 0x23425B]),
                )
    for j in range(440):
        x = rng.uniform(-6, 29)
        y = rng.uniform(2.1, 11.44)
        c = rng.choice([0x42769D, 0x648AB3, 0x284C77, 0x0E2851, 0x173F60])
        if (x % 3.9) < 0.7:
            c = rng.choice([0xFFC573, 0x81C0D9, 0xE99456])
        box(None, (x, y, -0.191), (rng.uniform(0.07, 0.61), rng.uniform(0.016, 0.096), 0.012), c)
    for j in range(46):
        box(None, (-5 + j * 0.66, 0, 0.001), (0.006, 7.96, 0.003), 0x819EC8)
    for j in range(12):
        # Footprints appear when the moving foot lands.
        f = 1 + round(j * (scene.frame_end - 1) / 12)
        print_obj = ball(
            None,
            (-2.73 + 6.29 / 12 * (j + 0.5) + 0.051, (-1) ** j * 0.104, 0.001),
            (0.262, 0.12, 0.002),
            0x728DAF,
        )
        dims = tuple(print_obj.scale)
        key(print_obj, max(0, (f - 2) / (scene.frame_end - 1)), "scale", ZERO)
        key(print_obj, f / (scene.frame_end - 1), "scale", dims)
    for i in range(3):
        ball(
            actor.root,
            (0, 0.023, 0.003 + i * 0.001),
            (0.57 - 0.11 * i, 0.93 - 0.18 * i, 0.001),
            [0x91AACF, 0x889FC3, 0x8198BC][i],
            "Shadow",
        )
    # Leave room around the soles throughout the tracking shot.
    scene.camera.data.lens = 32
