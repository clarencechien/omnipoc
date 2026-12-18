"""The counter is upstage left. All table scenes share the same seating chart."""

from math import cos, pi, sin, sqrt
from mathutils import Euler, Vector
import bpy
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
    move,
    mug,
    obj,
    rad,
    rod,
    rotate,
    size,
    stool,
    table,
    turn,
)

SEATS = [
    ("Lead", 0, 0.86, 0),
    ("Junior", -0.788, 0.86, 18),
    ("Senior", 0.788, 0.86, -18),
    ("Bob", -0.73, -0.86, 146),
    ("Pony", 0.73, -0.86, -146),
]


def room():
    box(None, (0, 0, -0.05), (9, 10, 0.1), OAK)
    box(None, (0, 3, 0.0 + 1.6), (9, 0.1, 3.2), 0xD4B68A)
    for i in range(-15, 16):
        box(None, (i * 0.28, 2.915, 0.45), (0.264, 0.08, 0.9), WOOD)
    for z in (0.91, 2.32, 2.9):
        box(None, (0, 2.88, z), (9, 0.115, 0.09), WOOD)
    for x in (-4, -1.28, 0.35, 3.48, 4):
        box(None, (x, 2.85, 1.5), (0.12, 0.16, 3), WOOD)
        box(None, (x, 0, 2.95), (0.14, 7, 0.18), WOOD)
    box(None, (1.94, 2.87, 1.61), (3, 0.08, 1.32), NIGHT)
    for j in range(42):
        box(
            None,
            (0.52 + j * 1.23 % 2.79, 2.817, 1.04 + (j * 1.43) % 1.03),
            (0.047, 0.024, 0.084),
            [GOLD, ICE, SLATE][j % 3],
        )
    for x in range(9):
        box(None, (0.47 + x * 0.364, 2.77, 1.61), (0.041, 0.066, 1.38), WOOD)
    for z in (1, 1.35, 2.22):
        box(None, (1.94, 2.76, z), (3, 0.063, 0.051), WOOD)
    for j in range(7):
        x = -3.8 + j * 0.36
        box(None, (x, 2.805, 1.89), (0.283, 0.03, 0.651), IVORY)
        for k in range(4):
            box(
                None,
                (x, 2.78, 2.09 - 0.114 * k),
                (0.086 + 0.034 * ((k + j) % 3), 0.013, 0.058),
                RED if k == 3 else WOOD,
            )
    for x in (-3.68, -1.18, 0.35, 3.5):
        rod(None, (x, 2.2, 2.42), (x, 2.2, 3), 0.012, INK)
        lantern(None, (x, 2.2, 2.19), 0.204)
    box(None, (-2.7, 1.46, 0.48), (2.62, 0.56, 0.96), WOOD)
    box(None, (-2.7, 1.46, 0.96), (2.74, 0.69, 0.08), OAK)
    for j in range(6):
        x = -3.94 + j * 0.156
        cyl(None, (x, 1.47, 1.126), 0.058, 0.25, TEAL)
        cyl(None, (x, 1.47, 1.285), 0.023, 0.11, TEAL)
        cyl(None, (x, 1.47, 1.126), 0.06, 0.102, PAPER)
    for x in (-3.54, -2.77, -2):
        stool(x, 0.85)


def cake(stage):
    p = obj("Birthday cake", (0, 0.21, 0.72))
    if stage == "10":
        move(p, 0, (0, -0.255, 0.72))
        move(p, 0.29, (0, 0.21, 0.72))
    for z, r, h, c in [
        (0.012, 0.258, 0.023, STEEL),
        (0.083, 0.216, 0.134, IVORY),
        (0.082, 0.218, 0.026, RED),
        (0.151, 0.221, 0.038, PAPER),
    ]:
        cyl(p, (0, 0, z), r, h, c)
    for j in range(14):
        a = j * 2 * pi / 14
        ball(p, (0.184 * cos(a), 0.184 * sin(a), 0.18), (0.052, 0.052, 0.056), RED)
    for j in range(17):
        a = j * 2.4
        r = 0.037 * sqrt(j)
        x, y = r * cos(a), r * sin(a)
        cyl(p, (x, y, 0.229), 0.008, 0.123, [RED, TEAL, GOLD][j % 3])
        if stage != "27":
            flame = ball(p, (x, y, 0.316), (0.022, 0.022, 0.059), GOLD, "Flame")
            for k in range(15):
                turn(flame, k / 14, 0, 14 * sin(j + k * 2))
            if stage == "26":
                t = 0.592 + x * 0.21
                key(flame, t, "scale", (0.023, 0.023, 0.06))
                key(flame, t + 0.024, "scale", ZERO)
        if stage != "10" and j % 3 == 0:
            for k in range(4):
                smoke = ball(p, (x, y, 0.291), (0.01,) * 3, STEEL, "Smoke")
                t = 0.63 + k * 0.034 if stage == "26" else k * 0.036
                key(smoke, t, "scale", ZERO)
                key(smoke, t + 0.034, "scale", (0.023, 0.023, 0.065))
                move(smoke, t, (x, y, 0.285))
                move(smoke, t + 0.23, (x + 0.072 * sin(j + k), y - 0.1, 0.54 + 0.02 * k))
                key(smoke, t + 0.23, "scale", ZERO)


def toast(a, x, y, yaw):
    # The hand on the centre side carries the mug. Lean from the hips.
    i = 1 if (x < 0) == (y > 0) else -1
    rest = Vector((0.217 * i, -0.353, 0.315))
    angle = rad((72 if y > 0 else 144) * (1 if x > 0 else -1)) if x else 0
    target = Vector((0.11 * sin(angle), 0.11 * cos(angle), 0.99))
    rot = Euler((0, 0, -rad(yaw))).to_matrix()
    reach = rot @ (target - Vector((x, y, 0.55))) + Vector((0, 0.118, 0))
    for t, k in [(0, 0), (0.18, 0.27), (0.42, 1), (0.56, 1), (0.84, 0.13), (1, 0.08)]:
        turn(a.body, t, 16 * k)
        turn(a.head, t, -15 * k)
        aim = Euler((rad(-16 * k), 0, 0)).to_matrix() @ reach
        a.reach(i, t, rest.lerp(aim, k))
        a.reach(-i, t, (-i * 0.241, -0.284, 0.287 + 0.113 * k))
        turn(a.hands[i], t, -16 * k)
    mug(a.hands[i], (0, -0.118, 0))


def group_photo():
    for j, who in enumerate(("Bob", "Junior", "Lead", "Senior", "Pony", "Host")):
        x = (j - 2.35) * 0.504
        a = Actor(who, x, 0.36 + abs(x) * 0.087, -x * 13)
        i = -1 if x < 0 else 1
        a.gesture(
            i,
            [
                (0, (i * 0.224, -0.27, 0.19)),
                (0.44, (i * 0.197, -0.464, 0.56)),
                (1, (i * 0.2, -0.468, 0.61)),
            ],
        )
        mug(a.hands[i], (0, -0.1, 0))
        turn(a.head, 0.75, y=x * 8)
    camera((0.06, -3.4, 1.55), (0.067, 0.38, 1.4), 38)
    flash = box(None, (0, -3.32, 1.55), (1, 0.009, 1), WHITE, "Flash")
    for t, k in ((0, 0), (0.83, 0), (0.84, 1), (0.854, 1), (0.86, 0)):
        size(flash, t, k)


def party(stage):
    room()
    if stage == "28":
        group_photo()
        return
    host = Actor("Host", -2.06, 2.142, 16)
    table(0, 0, 2.46, 1.1)
    for x in (-0.73, 0.71, -0.373, 0.373):
        cyl(None, (x, 0, 0.737), 0.123, 0.034, IVORY)
        for j in range(3):
            ball(None, (x + 0.054 * (j - 1), 0, 0.779), (0.063, 0.132, 0.055), [RED, GOLD, TEAL][j])
    if stage in ("10", "26", "27"):
        cake(stage)
    if stage == "08":
        clock = obj("Clock", (-0.46, 2.714, 1.73))
        for y, c, r in [(0, WOOD, 0.395), (-0.037, IVORY, 0.36)]:
            rotate(cyl(clock, (0, y, 0), r, 0.065, c), x=90)
        for k in range(12):
            a = k * pi / 6
            rotate(
                box(clock, (0.307 * sin(a), -0.082, 0.307 * cos(a)), (0.023, 0.021, 0.06), INK), y=k * 30
            )
        for j in range(2):
            axis = obj("Clock hand", (0, -0.104 - 0.02 * j, 0), clock)
            rod(axis, ZERO, (0, 0, 0.2 + 0.083 * j), 0.015, RED if j else INK)
            for k in range(49):
                turn(axis, k / 48, y=300 + 180 * (12 if j else 1) * k / 48)
        for j in range(20):
            q = mug(None, (-1.09 + j % 10 * 0.229, -0.39 + j // 10 * 0.248, 0.812), True)
            size(q, j * 0.046, 0)
            size(q, j * 0.046 + 0.02, 1)
    for j, (who, x, y, yaw) in enumerate(SEATS):
        if stage == "08" and j in (0, 3, 4):
            continue
        if stage == "11":
            x, y, yaw = [
                (0, 0.74, 0),
                (-0.621, 0.755, 29),
                (0.621, 0.755, -29),
                (-0.615, -0.749, 150),
                (0.615, -0.749, -150),
            ][j]
        if stage != "21":
            stool(x, y)
        if not j and stage == "03":
            mug(None, (0, 0.40, 0.812))
            continue
        if stage == "03" and j >= 3:
            yaw = 40 if x < 0 else -40
        a = Actor(who, x, y, yaw, stage != "21" and not (stage == "09" and not j))
        if stage == "03":
            turn(a.head, 0, z=50 if x < 0 else -50)
            turn(a.head, 0.22, z=-yaw)
            a.wave(-1 if x < 0 else 1, 0.17 + 0.028 * j)
        elif stage == "11":
            toast(a, x, y, yaw)
        elif stage == "21":
            i = -1 if j in (0, 2, 3) else 1
            for k in range(3):
                for phase, bounce in [(0, 0), (0.22, 0.02), (0.49, 0.183), (0.77, 0), (1, 0)]:
                    t = (k + phase) / 3
                    move(a.root, t, (x, y, bounce))
                    a.reach(i, t, (i * 0.295, -0.244, 0.33 + bounce * 3.27))
            mug(a.hands[i], (0, -0.102, 0))
        elif j:
            if stage in ("10", "27", "09"):
                a.clap(cycles=12)
            elif stage == "26":
                a.clap(0.67, 4)
            else:
                for k in range(6):
                    turn(a.head, k / 5, x=6 * cos(k + j), z=18 * sin(k + j))
        elif stage == "09":
            h = a.gesture(
                -1,
                [
                    (0, (-0.223, -0.282, 0.31)),
                    (0.34, (-0.29, -0.23, 0.786)),
                    (0.69, (-0.606, -0.115, 0.58)),
                    (1, (-0.39, -0.31, 0.699)),
                ],
            )
            rod(h, ZERO, (0, 0, 0.227), 0.015, WOOD)
            ball(h, (0, 0, 0.295), (0.29, 0.036, 0.303), IVORY, "Uchiwa")
            ball(h, (0, -0.022, 0.295), (0.119, 0.012, 0.119), RED)
            for t, yrot in [(0, -8), (0.34, -20), (0.69, -64), (1, -17)]:
                turn(h, t, y=yrot)
            turn(a.head, 0.68, z=-57)
            turn(host.head, 0.7, x=24)
        elif stage == "10":
            a.wave(-1, 0.28)
        elif stage == "12":
            h = a.gesture(
                1,
                [
                    (0, (0.22, -0.361, 0.29)),
                    (0.26, (0.046, -0.327, 0.517)),
                    (0.43, (0.046, -0.327, 0.517)),
                    (0.71, (0.24, -0.33, 0.29)),
                ],
            )
            box(h, (0.062, 0.015, -0.05), (0.085, 0.066, 0.069), INK, "Watch")
            rotate(cyl(h, (0.062, -0.024, -0.05), 0.036, 0.012, WHITE), x=90)
            a.gesture(
                -1,
                [
                    (0, (-0.23, -0.34, 0.29)),
                    (0.39, (-0.23, -0.34, 0.29)),
                    (0.55, (-0.39, -0.255, 0.454)),
                    (0.73, (-0.281, -0.221, 0.819)),
                    (1, (-0.29, -0.24, 0.815)),
                ],
            )
            rod(a.hands[-1], ZERO, (0, 0, 0.134), 0.017, SKIN, "Index")
            turn(a.head, 0.28, x=23)
            turn(a.head, 0.72, x=-9, z=-34)
        elif stage == "13":
            h = a.gesture(
                -1,
                [
                    (0, (-0.238, -0.34, 0.287)),
                    (0.26, (-0.077, -0.142, 0.521)),
                    (0.41, (-0.077, -0.142, 0.521)),
                    (0.65, (-0.238, -0.34, 0.266)),
                    (1, (-0.228, -0.343, 0.266)),
                ],
            )
            q = mug(h, (0, -0.12, 0))
            for t, xrot in [(0, 0), (0.31, -27), (0.4, -27), (0.63, 0)]:
                turn(q, t, xrot)
            turn(a.head, 0.32, x=-10)
            turn(a.head, 0.56)
            turn(a.head, 0.88, z=79)
            turn(a.head, 1, z=79)
            turn(a.body, 0.6)
            turn(a.body, 1, z=39)
        elif stage == "26":
            for i in (-1, 1):
                a.gesture(
                    i,
                    [
                        (0, (i * 0.06, -0.29, 0.441)),
                        (0.42, (i * 0.06, -0.29, 0.441)),
                        (0.6, (i * 0.291, -0.263, 0.395)),
                    ],
                )
            for t, k in [(0, 0), (0.18, -9), (0.43, -9), (0.59, -24), (0.69, -24), (1, 0)]:
                turn(a.body, t, -k)
            for eye in a.eyes:
                for t, h in [(0, 0.042), (0.1, 0.009), (0.43, 0.009), (0.5, 0.042)]:
                    key(eye, t, "scale", (0.027, 0.02, h))
        elif stage == "27":
            a.clap(0.2, 12)
        if stage not in ("11", "21", "08") and j:
            mug(None, (x + (0.165 if x > 0 else -0.165), 0.397 if y > 0 else -0.397, 0.812))
    if stage == "21":
        host.wave(1)
        for j in range(54):
            o = box(None, ZERO, (0.031, 0.009, 0.105), [GOLD, RED, TEAL][j % 3], "Confetti")
            for k in range(4):
                move(
                    o,
                    k / 3,
                    (
                        -1.8 + (j * 1.23) % 3.6 + 0.18 * sin(k * 4 + j),
                        -0.548 + j % 5 * 0.36,
                        3 + j % 7 * 0.192 - 3.94 * k / 3,
                    ),
                )
                turn(o, k / 3, 20 * j, 450 * k, 55 * k)
        s = bpy.context.scene
        for j, x in enumerate((-0.65, 0.72, 0)):
            cam = camera((x, -3.68, 2.31), (0, 0.18, 1.39), 31 if j < 2 else 27)
            s.timeline_markers.new("Jump", frame=1 + round(s.frame_end * j / 3)).camera = cam
        s.camera = s.timeline_markers[0].camera
    elif stage == "08":
        camera((-0.5, -1.984, 1.778), (-0.34, 0.82, 1.17), 32)
    elif stage == "03":
        camera((0, -3.72, 2.29), (0, 0.34, 1.03), 31, ((0, -3.13, 2.09), (0, 0.31, 1.04)))
    elif stage == "11":
        camera((0, -2.577, 2.14), (0, 0.24, 1.03), 29, ((0, -2.23, 2.026), (0, 0.27, 1.05)))
    elif stage == "09":
        camera((0.12, -2.24, 1.53), (-0.2, 0.63, 1.426), 32)
    elif stage in ("10", "26", "27"):
        camera(
            (0.04, -1.953, 1.47),
            (0, 0.64, 1.15),
            36 if stage != "26" else 39,
            ((0.014, -1.56, 1.39), (0, 0.63, 1.15)),
        )
    elif stage == "12":
        camera((0.16, -0.91, 1.36), (-0.05, 0.755, 1.236), 39)
    else:
        camera(
            (-0.39, -1.219, 1.32), (0.085, 0.79, 1.23), 42, ((-0.26, -0.85, 1.34), (0.104, 0.78, 1.24))
        )


def register():
    room()
    table(0, 0, 1.46, 0.35, 0.91)
    box(None, (-0.48, 0, 1.031), (0.36, 0.29, 0.249), SLATE)
    rotate(box(None, (-0.48, 0, 1.189), (0.388, 0.052, 0.235), INK), x=-12)
    a = Actor("Host", -0.14, 0.34, 16)
    a.reach(-1, None, (-0.245, 0.019, -0.109))
    lead = Actor("Lead", 0.99, -0.33, -68)
    for j, who in enumerate(("Junior", "Bob", "Pony", "Senior")):
        Actor(who, 1.15 + j * 0.596, 1.28, -38).clap()
    h = a.gesture(
        1, [(0, (0.214, -0.317, 0.22)), (0.38, (0.246, -0.55, 0.455)), (1, (0.247, -0.55, 0.512))]
    )
    q = obj("Receipt", (0, -0.113, 0), h)
    for j in range(21):
        seg = obj("Line", (0, 0, -0.062 * j), q)
        box(seg, (0, 0, -0.031), (0.165, 0.005, 0.063), PAPER)
        box(seg, (0, -0.004, -0.022), (0.11, 0.005, 0.009), SLATE)
        size(seg, 0.19 + j * 0.026, 0)
        size(seg, 0.22 + j * 0.026, 1)
    lead.gesture(
        -1,
        [(0, (-0.238, -0.212, 0.06)), (0.61, (-0.195, -0.343, 0.25)), (0.79, (-0.087, -0.208, 0.386))],
    )
    turn(lead.head, 0.61, x=22)
    turn(lead.head, 0.88, x=-26)
    camera((1.38, -3.583, 1.56), (0.461, 0.245, 0.994), 37)
