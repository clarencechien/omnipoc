"""Office set and its seven beats. The shared desk runs along Y."""

from math import pi, sin
from mathutils import Euler, Vector
from model import (
    Actor,
    GOLD,
    ICE,
    INK,
    IVORY,
    NIGHT,
    OAK,
    PAPER,
    RED,
    SKIN,
    SLATE,
    STEEL,
    TEAL,
    WHITE,
    WOOD,
    ZERO,
    ball,
    box,
    camera,
    cyl,
    key,
    lantern,
    link,
    move,
    obj,
    rad,
    rod,
    rotate,
    size,
    stool,
    table,
    turn,
)


def machine(x, y, z, yaw, laptop=False):
    p = rotate(obj("Laptop" if laptop else "Desktop", (x, y, z)), z=yaw)
    w = 0.352 if laptop else 0.56
    h = w * 0.61
    box(p, (0, 0, 0.014), (w, 0.227, 0.028), SLATE)
    for j in range(5):
        box(p, (0, 0.032 * j - 0.061, 0.031), (w * 0.85, 0.023, 0.01), INK)
    if not laptop:
        box(p, (0, 0.176, 0.145), (0.067, 0.064, 0.231), STEEL)
    q = rotate(obj("Display", (0, 0.123, h / 2 + (0.035 if laptop else 0.172)), p), x=-9)
    box(q, ZERO, (w, 0.032, h), INK)
    return box(q, (0, -0.021, 0), (w - 0.035, 0.01, h - 0.04), ICE, "Screen")


def assistant(at):
    q = lantern(None, at, 0.181, PAPER)
    ball(q, (0, -0.135, 0), (0.278, 0.14, 0.197), INK)
    for i in [-1, 1]:
        ball(q, (i * 0.055, -0.204, 0), (0.036, 0.019, 0.079), 0x34EFFF)
    cyl(q, (0, 0, -0.311), 0.018, 0.139, RED)
    for k in range(9):
        move(q, k / 8, (at[0], at[1], at[2] + 0.043 * sin(k * pi / 2)))
    return q


def office(stage):
    night = stage in ("04", "06")
    box(None, (0, 0, -0.04), (10, 8, 0.08), SLATE)
    box(None, (0, 4, 1.55), (10, 0.09, 3.1), IVORY)
    box(None, (-5, 0, 1.55), (0.09, 8, 3.1), PAPER)
    box(None, (-4, 3.921, 1.111), (1, 0.081, 2.222), WOOD)
    box(None, (-4, 3.864, 1.589), (0.613, 0.053, 0.587), ICE)
    box(None, (-1.2, 3.827, 1.579), (3.844, 0.095, 1.534), SLATE)
    box(None, (-1.2, 3.759, 1.579), (3.776, 0.052, 1.461), WHITE)
    box(None, (-1.2, 3.684, 0.816), (3.86, 0.164, 0.051), STEEL)
    for x in (-2.89, 0.49):
        cyl(None, (x, 3.83, 0.411), 0.026, 0.814, SLATE)
        box(None, (x, 3.83, 0.036), (0.083, 0.592, 0.072), SLATE)
    box(None, (2.47, 3.64, 0.556), (0.471, 0.48, 1.112), PAPER)
    cyl(None, (2.47, 3.64, 1.336), 0.18, 0.45, TEAL)
    box(None, (2.47, 3.381, 0.831), (0.294, 0.079, 0.331), SLATE)
    for i in range(4):
        y = -2.466 + 1.55 * i
        table(-4.47, y, 0.75, 1.36)
        stool(-3.74, y, True, -90)
        machine(-4.535, y, 0.72, 90)
    table(0, -0.35, 1.16, 3.65)
    for i in (-1, 1):
        for j in range(3):
            stool(i * 0.894, 0.793 - j * 1.14, True, -90 * i)
    table(4, 0, 0.84, 1.46)
    table(4.44, -2.26, 0.798, 1.29, 0.951)
    if stage not in ("04", "06"):
        stool(3.218, 0, True, 0 if stage == "07" else 90)
    monitor = machine(4.08, 0.17, 0.72, -90)
    if stage == "04":
        key(monitor, 0.28, "scale", monitor.scale)
        key(monitor, 0.3, "scale", ZERO)
    lantern(None, (4.173, 0.563, 0.911), 0.137, IVORY)
    box(None, (5, 0, 0.39), (0.1, 8, 0.78), PAPER)
    box(None, (5.1, 0, 1.91), (0.1, 8, 2.27), NIGHT if night else ICE)
    if stage == "06":
        morning = box(None, (5.019, 0, 1.91), (0.012, 8, 2.27), ICE)
        key(morning, 0.49, "scale", ZERO)
        key(morning, 0.57, "scale", (0.012, 8, 2.27))
    for i in range(15):
        y = -3.84 + i * 0.544
        h = 0.217 + (i * 1.78) % 1.24
        box(None, (4.972, y, 0.774 + h / 2), (0.077, 0.505, h), SLATE if night else STEEL)
        for j in range(int(h / 0.187)):
            for k in (-1, 1):
                box(
                    None,
                    (4.929, y + k * 0.096, 0.881 + 0.171 * j),
                    (0.02, 0.114, 0.091),
                    GOLD if night else PAPER,
                )
    for j in range(7):
        box(None, (4.838, -4 + j * 1.33, 1.86), (0.093, 0.069, 2.223), INK)
    for z in (0.78, 2.613):
        box(None, (4.84, 0, z), (0.123, 8, 0.068), INK)
    if stage == "04":
        a = Actor("Lead", 3.457, 0.19, 70)
        a.reach(1, None, (0.228, 0.022, -0.106))
        a.gesture(
            -1,
            [
                (0, (-0.22, -0.21, 0.168)),
                (0.26, (-0.176, -0.562, 0.127)),
                (0.44, (-0.225, -0.191, 0.152)),
            ],
        )
        turn(a.head, 0.3, x=19)
        turn(a.head, 0.77, x=-11, z=31)
        turn(a.head, 1, x=-11, z=31)
        turn(a.body, 0.38)
        turn(a.body, 0.6, y=8)
        turn(a.body, 0.82)
        camera(
            (1.314, -1.241, 1.68), (3.784, 0.134, 1.37), 39, ((1.59, -1.183, 1.69), (3.784, 0.134, 1.37))
        )
    if stage == "06":
        a = Actor("Flashback", 3.19, 0.221, -105)
        books(a, 0.49)
        for i in [-1, 1]:
            grey = ball(a.head, (i * 0.195, -0.057, 0.04), (0.045, 0.12, 0.144), STEEL)
            key(grey, 0.49, "scale", ZERO)
            key(grey, 0.56, "scale", (0.045, 0.12, 0.144))
        turn(a.body, 0, 14)
        turn(a.body, 0.44, 12)
        turn(a.body, 0.59)
        turn(a.head, 0.65, x=-9)
        camera((0.84, 1.94, 1.51), (3.31, 0.226, 1.21), 38)
    if stage == "07":
        a = Actor("Lead", 3.218, 0, 0, True)
        q = assistant((3.97, -0.29, 1.34))
        a.gesture(
            1,
            [
                (0, (0.16, -0.34, 0.363)),
                (0.4, (0.48, -0.32, 0.48)),
                (0.56, (0.48, -0.32, 0.48)),
                (0.86, (0.237, -0.31, 0.303)),
            ],
        )
        turn(a.head, 0.38, z=52)
        turn(a.head, 1, z=52)
        card = obj("Task", ZERO)
        box(card, ZERO, (0.193, 0.013, 0.144), GOLD)
        for j in range(3):
            box(card, (0, -0.009, 0.039 - j * 0.033), (0.104, 0.005, 0.011), WOOD)
        for t, pos in [
            (0, (3.435, -0.39, 0.94)),
            (0.4, (3.725, -0.37, 1.067)),
            (0.56, (3.725, -0.37, 1.067)),
            (0.86, (3.877, -0.509, 1.198)),
        ]:
            move(card, t, pos)
        for i in (-1, 1):
            arm = cyl(q, ZERO, 0.02, 0.1, INK)
            for t, pt in [
                (0, (i * 0.21, 0, -0.14)),
                (0.4, (i * 0.226, -0.085, -0.23)),
                (0.56, (i * 0.226, -0.085, -0.23)),
                (0.74, (0.187, -0.123, 0.127) if i == 1 else (-0.091, -0.222, -0.144)),
                (1, (0.18, -0.123, 0.134) if i == 1 else (-0.091, -0.222, -0.144)),
            ]:
                link(arm, (i * 0.138, 0, -0.04), pt, 0.021, t)
        camera((2.782, -1.942, 1.381), (3.586, -0.174, 1.241), 40)
    if stage == "17":
        for x, who, yaw in [(-2.261, "Junior", 81), (-0.881, "Pony", -65)]:
            p = Actor(who, x, 3.117, yaw)
            p.wave(1, 0.51, 1)
        a = Actor("Lead", 0.493, 2.157, -14)
        h = a.gesture(
            -1,
            [
                (0, (-0.113, -0.193, 0.325)),
                (0.24, (-0.159, -0.224, 0.435)),
                (0.39, (-0.186, -0.161, 0.169)),
                (0.59, (-0.211, -0.192, 0.073)),
                (0.88, (-0.229, -0.29, 0.361)),
            ],
        )
        tag = obj("Badge", (0, -0.04, -0.047), h)
        box(tag, ZERO, (0.12, 0.018, 0.154), ICE)
        box(tag, (0, -0.013, 0), (0.086, 0.013, 0.068), TEAL)
        size(tag, 0.35, 1)
        size(tag, 0.415, 0)
        a.gesture(
            1,
            [
                (0, (0.239, -0.157, 0.053)),
                (0.42, (0.22, -0.212, 0.194)),
                (0.54, (-0.087, -0.242, 0.181)),
                (0.76, (0.207, -0.233, 0.253)),
            ],
        )
        turn(a.root, 0.55, z=-14)
        turn(a.root, 0.705, z=-104)
        move(a.root, 0.6, (0.493, 2.157, 0))
        move(a.root, 1, (-1.436, 2.439, 0))
        a.walk(4, 0.6, 1, False)
        for i in [-1, 1]:
            sleeve = a.arms[i][2]
            cuff = cyl(sleeve, (0, 0, 0.4), 0.53, 0.17, IVORY, "Rolled cuff")
            key(cuff, 0.43, "location", (0, 0, 0.4))
            key(cuff, 0.62, "location", (0, 0, -0.28))
            forearm = cyl(sleeve, (0, 0, 0.489), 0.507, 0.011, SKIN)
            key(forearm, 0.43, "scale", forearm.scale)
            move(forearm, 0.43, forearm.location)
            key(forearm, 0.62, "scale", (1.014, 1.014, 0.73))
            move(forearm, 0.62, (0, 0, 0.135))
        camera((-0.673, -1.802, 1.668), (-0.927, 2.981, 1.319), 39)
    if stage == "18":
        a = Actor("Lead", 3.792, -2.05, 46)
        h = a.gesture(
            1,
            [
                (0, (0.184, -0.399, 0.224)),
                (0.42, (0.237, -0.426, 0.396)),
                (0.86, (0.237, -0.426, 0.396)),
                (1, (0.184, -0.399, 0.224)),
            ],
        )
        pot = obj("Kettle", (0, -0.119, 0), h)
        ball(pot, ZERO, (0.225, 0.201, 0.192), SLATE)
        cyl(pot, (0, 0, 0.079), 0.065, 0.045, INK)
        rod(pot, ZERO, (-0.191, 0, -0.04), 0.029, STEEL)
        for t, k in [(0, 0), (0.42, -24), (0.86, -24), (1, 0)]:
            turn(pot, t, y=k)
        spout = Vector((-0.191, 0, -0.04))
        tip = (
            a.root.rotation_euler.to_matrix()
            @ (Vector((0.237, -0.545, 1.316)) + Euler((0, rad(-24), 0)).to_matrix() @ spout)
            + a.root.location
        )
        cyl(None, (tip.x, tip.y, 1.032), 0.07, 0.162, IVORY)
        cyl(None, (tip.x, tip.y, 1.118), 0.073, 0.012, WOOD)
        stream = rod(None, tip, (tip.x, tip.y, 1.121), 0.008, TEAL)
        for t, k in [(0, 0), (0.42, 0), (0.45, 1), (0.83, 1), (0.86, 0)]:
            key(stream, t, "scale", (0.016 * k, 0.016 * k, (tip.z - 1.121) * k))
        b = Actor("Junior", 2.571, -4, 180)
        move(b.root, 0.235, (2.571, -4, 0))
        move(b.root, 0.924, (2.571, 1.82, 0))
        b.walk(10, 0.235, 0.924, False)
        books(b)
        camera((0.713, -3.168, 1.452), (3.924, -2.16, 1.303), 42)
    if stage == "19":
        for j, (who, i, row) in enumerate(
            [("Bob", -1, 0), ("Junior", -1, 1), ("Senior", 1, 0), ("Pony", 1, 1), ("Lead", 1, 2)]
        ):
            y = 0.793 - row * 1.14
            a = Actor(who, i * 0.894, y, -90 * i, True)
            machine(i * 0.365, y, 0.72, 90 * i, True)
            cyl(None, (i * 0.342, y + 0.316, 0.795), 0.058, 0.15, IVORY)
            if who in ("Junior", "Senior", "Lead"):
                for side in [-1, 1]:
                    a.gesture(
                        side,
                        [
                            (k / 32, (side * 0.079, -0.495, 0.256 + 0.024 * ((k + (side == 1)) % 2)))
                            for k in range(33)
                        ],
                    )
                turn(a.head, 0.52, x=18)
            else:
                a.wave(1, 0.23, 0.85)
        assistant((0, 1.315, 1.487))
        camera(
            (-0.557, -4.619, 2.98), (0, -0.32, 0.894), 34, ((-0.384, -4.131, 2.571), (0, -0.457, 0.92))
        )
    if stage == "20":
        for j in range(108):
            x = -2.84 + j % 12 * 0.297
            z = 0.989 + j // 12 * 0.147
            note = rotate(box(None, (x, 3.71, z), (0.192, 0.017, 0.133), RED), y=sin(j) * 8)
            t = 0.14 + ((j * 13) % 109) * 0.0045
            key(note, t, "scale", note.scale)
            key(note, t + 0.065, "scale", ZERO)
            move(note, t, note.location)
            move(note, t + 0.065, (x, 3.391, z - 0.34))
        for j, who in enumerate(("Bob", "Junior", "Lead", "Pony", "Senior")):
            x = -2.63 + j * 0.711
            a = Actor(who, x, 3.234, 180)
            for i in [-1, 1]:
                poses = [
                    (k * 0.102, (i * 0.171, -0.41, 0.405 + 0.221 * sin(k * 3 + j + i))) for k in range(7)
                ]
                # Two pairs meet palms overhead, the fifth cheers.
                poses.extend(
                    [
                        (0.72, (i * 0.351, -0.183, 0.693)),
                        (0.81, (i * 0.303, -0.174, 0.832)),
                        (0.89, (i * 0.303, -0.174, 0.832)),
                        (1, (i * 0.28, -0.23, 0.557)),
                    ]
                )
                a.gesture(i, poses)
            turn(a.head, 0.75, z=53 if j % 2 else -53)
        assistant((0.674, 2.874, 1.923))
        camera((-1.24, -1.14, 1.862), (-1.105, 3.49, 1.417), 35)


def books(a, drop=None):
    p = obj("Files", (0, -0.31, 0.354), a.body)
    for j in range(8):
        rotate(box(p, (0, 0, 0.042 * j), (0.364, 0.265, 0.041), [PAPER, OAK, ICE][j % 3]), z=4 * sin(j))
    for j in range(7):
        turn(p, j * 0.078, y=4 * sin(4 * j))
    for i in (-1, 1):
        a.reach(i, 0, (i * 0.165, -0.341, 0.317))
        if drop:
            a.reach(i, drop, (i * 0.165, -0.341, 0.317))
            a.reach(i, drop + 0.146, (i * 0.24, -0.112, -0.096))
    if drop:
        size(p, drop, 1)
        size(p, drop + 0.036, 0)
