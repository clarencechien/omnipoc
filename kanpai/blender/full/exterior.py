"""Yokocho, the riverside walk, and the last train."""

from math import sin
from model import (
    Actor,
    GOLD,
    HAIR,
    ICE,
    INK,
    IVORY,
    NAVY,
    NIGHT,
    PAPER,
    RED,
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
    obj,
    rod,
    rotate,
    turn,
)


def snow(x, y, w, d, count=100):
    for j in range(count):
        xx = x + w * ((j * 0.618034) % 1 - 0.5)
        yy = y + d * ((j * 0.4378) % 1 - 0.5)
        z = 3.4 + 3.87 * ((j * 0.7283) % 1)
        r = 0.015 + 0.011 * (j % 4)
        flake = ball(None, (xx, yy, z), (r,) * 3, WHITE, "Snow")
        for k in range(6):
            move(flake, k / 5, (xx + 0.29 * sin(j + k) + k * 0.16, yy, z - k * 1.49))


def alley(stage):
    establishing = stage in ("01", "14", "alley")
    box(None, (0, 7, -0.084), (17, 36, 0.163), SLATE)
    for j in range(24):
        for i in range(5):
            box(
                None,
                ((i - 2) * 0.835, -5.8 + j * 0.692, 0.004),
                (0.816, 0.673, 0.016),
                [0x4C5262, 0x434B5A, 0x515765][(j + i) % 3],
            )
    for side in [-1, 1]:
        for j in range(-1, 5):
            shop = obj("Izakaya" if side == 1 and not j else "Shop", (2.14 * side, j * 4.32, 0))
            rotate(shop, z=-side * 90)
            main = side == 1 and not j
            box(shop, (0, 0.087, 3.648), (4.3, 0.25, 2.97), [WOOD, SLATE, 0x965343][j % 3])
            box(shop, (0, 2.1, 1.11), (4.3, 0.25, 2.22), GOLD)
            for i in (-1, 1):
                box(shop, (1.413 * i, 0, 1.129), (1.421, 0.163, 2.258), WOOD)
                box(
                    shop,
                    (1.425 * i, -0.104, 1.189),
                    (1.211, 0.058, 1.47),
                    IVORY if (j + i) % 2 else GOLD,
                )
                box(shop, (i * 0.759, -0.078, 1.146), (0.114, 0.161, 2.292), INK)
                for k in range(6):
                    box(shop, (i * (0.89 + k * 0.214), -0.155, 1.19), (0.051, 0.062, 1.491), WOOD)
                for z in (0.74, 1.56):
                    box(shop, (i * 1.425, -0.159, z), (1.2, 0.065, 0.052), WOOD)
                box(shop, (i * 0.85, -0.122, 3.85), (1.24, 0.083, 1.07), NIGHT if j % 2 else GOLD)
                box(shop, (i * 0.85, -0.176, 3.85), (0.084, 0.075, 1.14), HAIR)
            rotate(box(shop, (0, -0.318, 2.7), (4.31, 1.008, 0.145), INK), x=15)
            box(shop, (0, -0.096, 2.28), (4.3, 0.183, 0.21), WOOD)
            for i in range(4):
                x = (i - 1.5) * 0.381
                q = obj("Noren", (x, -0.182, 2.296), shop)
                box(q, (0, 0, -0.412), (0.37, 0.05, 0.824), NAVY if j % 2 == 0 else RED)
                rotate(cyl(q, (0, -0.029, -0.437), 0.125, 0.017, IVORY), x=90)
                rotate(cyl(q, (0, -0.043, -0.437), 0.08, 0.017, NAVY if j % 2 == 0 else RED), x=90)
                if main and stage in ("02", "exit"):
                    direction = 1 if stage == "02" else -1
                    for t, k in [(0, 0), (0.32, 0), (0.51, 1), (0.76, 0.79), (0.9, -0.18), (1, 0)]:
                        turn(q, t, direction * k * 57, -k * (i - 1.5) * 18)
            rod(shop, (0.931, -0.526, 2.28), (0.931, -0.526, 2.73), 0.016, INK)
            lamp = lantern(
                shop, (0.931, -0.526, 1.974), 0.251 if main else 0.203, RED if j % 2 == 0 else IVORY
            )
            if main and stage == "01":
                glow = ball(lamp, ZERO, (0.523, 0.523, 0.713), 0xFF8032, "Light up")
                key(glow, 0.239, "scale", ZERO)
                key(glow, 0.291, "scale", (0.523, 0.523, 0.713))
            if j > 0:
                box(shop, (1.8, -0.579, 3.29), (0.132, 0.846, 1.429), [RED, GOLD, TEAL][j % 3])
                for k in range(3):
                    box(shop, (1.89, -0.578, 3.67 - k * 0.393), (0.064, 0.29, 0.24), PAPER)
    for j in range(4):
        for i in (-1, 1):
            rod(None, (i * 1.833, 3.25 + 4 * j, 0), (i * 1.833, 3.25 + 4 * j, 6.9), 0.057, INK)
            rod(None, (i * 1.833, 3.25 + 4 * j, 4.623), (-i * 1.833, 7.25 + 4 * j, 4.141), 0.018, INK)
    if stage in ("14", "alley", "exit"):
        snow(0, 3, 4, 12, 226)
    for j in range(11):
        h = 3 + j * 1.43 % 5
        x = j * 1.41 - 7
        box(None, (x, 21, h / 2), (1.384, 1, h), INK)
        for k in range(int(h / 0.443)):
            box(None, (x, 20.452, 0.28 + k * 0.443), (0.727, 0.02, 0.192), ICE if k % 3 else GOLD)
    if establishing:
        if stage == "01":
            camera(
                (-0.87, -4.464, 1.37),
                (0.973, 1.718, 1.817),
                31,
                ((-0.68, -2.85, 1.454), (1.271, 0.856, 1.732)),
            )
        elif stage == "14":
            camera((0.15, -3.18, 1.096), (0, 4.72, 1.926), 28, ((-0.22, -2.366, 1.264), (0, 4.44, 1.93)))
        else:
            camera(
                (-0.3, -2.641, 1.575), (0.67, 2, 1.798), 28, ((-0.376, -5.71, 2.351), (0.461, 2, 1.73))
            )
    elif stage == "02":
        a = Actor("Lead", -0.15, -0.234, 90)
        a.walk(7, 0, 0.894, False)
        for t, x in [(0, -0.15), (0.411, 1.44), (0.606, 2.05), (0.895, 3.764)]:
            move(a.root, t, (x, -0.234 * (1 - t) - 0.983 * max(0, (t - 0.61) / 0.285), 0))
        a.gesture(
            -1,
            [
                (0, (-0.254, -0.107, -0.034)),
                (0.417, (-0.168, -0.526, 0.658)),
                (0.577, (-0.26, -0.413, 0.813)),
                (0.799, (-0.218, -0.146, 0.061)),
            ],
        )
        camera((-1.63, -2.365, 1.442), (1.616, 0.107, 1.316), 33)
    else:
        for j, who in enumerate(("Junior", "Pony", "Lead", "Senior", "Bob")):
            x = 1.052 + j * 0.686
            a = Actor(who, x, 0, -90)
            a.walk(5)
            for k in range(6):
                d = x - 0.54 * k
                move(a.root, k / 5, (d, max(0, 1.64 - d) * (0.52 if j % 2 else -0.46), 0))
            if j == 2:
                a.wave(-1, 0.51)
        camera(
            (-1.704, -3.145, 1.726), (0.892, 0, 1.161), 26, ((-0.628, -4.752, 1.636), (-0.162, 0, 1.161))
        )


def city(y, day=False):
    for j in range(39):
        x = -22 + j * 1.182
        h = 1.536 + (j * 2.986) % 3.196
        box(None, (x, y, h / 2 - 0.314), (1.148, 0.841, h), STEEL if day else INK)
        for k in range(int(h / 0.384) - 1):
            for i in (-1, 1):
                if (k * i + j) % 4:
                    box(
                        None,
                        (x + 0.248 * i, y - 0.444, 0.13 + k * 0.384),
                        (0.231, 0.031, 0.182),
                        PAPER if day else [GOLD, ICE, TEAL][(j + k) % 3],
                    )


def river(stage):
    winter = stage == "walk"
    box(None, (0, 0, -0.071), (28, 4, 0.142), SLATE if not winter else STEEL)
    box(None, (0, 7, -0.24), (36, 10, 0.051), NIGHT)
    city(12)
    for j in range(76):
        box(
            None,
            (-12 + (j * 0.991) % 24, 3 + (j * 2.871) % 8, -0.205),
            (0.097 + j % 4 * 0.101, 0.063, 0.019),
            [SLATE, ICE, GOLD][j % 3],
        )
    for j in range(-9, 10):
        cyl(None, (j * 1.4, 1.9, 0.491), 0.035, 0.982, INK)
    for z in (0.41, 0.917):
        rod(None, (-14, 1.9, z), (14, 1.9, z), 0.026, INK)
    for x in (-7, -2, 4, 9):
        cyl(None, (x, 1.591, 1.486), 0.061, 2.972, INK)
        cyl(None, (x, 1.591, 3.085), 0.152, 0.312, IVORY)
        cyl(None, (x, 1.591, 3.256), 0.204, 0.042, INK)
    if winter:
        snow(0, 1, 11, 9, 305)
    a = Actor("Lead" if winter else "Flashback", -2.73, 0, 90)
    stop = 1 if winter else 0.646
    travel = 6.29 if winter else 3.734
    a.walk(12 if winter else 7, 0, stop)
    for j in range(5):
        move(a.root, j * stop / 4, (-2.73 + travel * j / 4, 0, 0))
    turn(a.root, 0, z=90)
    turn(a.root, stop, z=90)
    turn(a.root, 1, z=101 if winter else 154)
    turn(a.head, 0.86, x=-18, z=17)
    if winter:
        cyl(a.body, (0, 0, 0.511), 0.197, 0.122, RED, "Scarf")
        rotate(box(a.body, (0.112, 0.153, 0.319), (0.111, 0.048, 0.391), RED), y=-21)
        camera(
            (-5.838, -2.654, 1.539),
            (-2.29, 0.136, 1.197),
            35,
            ((-0.438, -3.169, 1.825), (3.915, 0.173, 1.23)),
        )
    else:
        camera(
            (-2.535, -4.113, 1.413),
            (-2.18, 0, 1.197),
            35,
            ((1.951, -3.476, 1.578), (1.37, 0.184, 1.217)),
        )


def railway(stage):
    if stage == "16":
        box(None, (0, 0, -0.05), (9, 5, 0.1), SLATE)
        for z in (0.357, 2.369):
            box(None, (0, 0.805, z), (10, 0.12, 0.801), IVORY)
        for x in (-3, -1.408, 0.946, 3):
            box(None, (x, 0.791, 1.36), (0.153, 0.123, 1.25), STEEL)
        box(None, (0, 0.646, 0.469), (10, 0.293, 0.467), NAVY)
        rod(None, (-5, 0, 2.204), (5, 0, 2.204), 0.031, STEEL)
        for j in range(-4, 5):
            x = 0.291 + j * 0.536
            rod(None, (x, 0, 2.204), (x, 0, 1.873), 0.019, WOOD)
            for i in (-1, 1):
                rod(None, (x, 0, 1.873), (x + 0.084 * i, 0, 1.734), 0.014, IVORY)
            rod(None, (x - 0.084, 0, 1.734), (x + 0.084, 0, 1.734), 0.015, IVORY)
        scenery = obj("Sunrise", (0, 0, 0))
        box(scenery, (0, 6, 1.881), (22, 0.21, 5), 0xFFD394)
        ball(scenery, (1.866, 5.59, 1.638), (1.02, 0.511, 1.02), IVORY)
        for j in range(23):
            h = 0.75 + j * 1.273 % 0.985
            box(scenery, (-8 + j * 0.778, 3.22, h / 2), (0.751, 0.85, h), SLATE)
        move(scenery, 0, (2, 0, 0))
        move(scenery, 1, (-2, 0, 0))
        a = Actor("Lead", 0, 0.067, 24)
        a.reach(1, None, (0.237, -0.178, 0.801))
        a.gesture(
            -1,
            [
                (0, (-0.26, -0.18, 0.184)),
                (0.289, (-0.056, -0.244, 0.638)),
                (0.38, (-0.045, -0.241, 0.675)),
                (0.65, (-0.241, -0.145, 0.123)),
            ],
        )
        turn(a.body, 0.47)
        turn(a.body, 1, z=43)
        a.reach(1, 0.47, (0.238, -0.18, 0.814))
        a.reach(1, 1, (0.052, -0.294, 0.814))
        turn(a.head, 0.45)
        turn(a.head, 1, z=54)
        camera((0.711, -1.715, 1.602), (0.104, 0, 1.503), 37)
        return
    box(None, (0, 0, -0.053), (30, 4, 0.106), SLATE)
    box(None, (0, 1.48, 0.019), (28, 0.281, 0.038), GOLD)
    train = obj("Last train", ZERO)
    for j in range(-4, 3):
        x = j * 4.3
        box(train, (x, 3.837, 1.33), (4.29, 0.17, 2.66), IVORY)
        box(train, (x, 2.931, 0.043), (4.29, 1.746, 0.11), STEEL)
        for i in (-1, 1):
            box(train, (x + 1.426 * i, 2.311, 1.332), (1.443, 0.182, 2.661), STEEL)
            box(train, (x + 1.426 * i, 2.204, 1.616), (1.054, 0.056, 0.797), NIGHT)
            box(train, (x + 1.426 * i, 2.196, 0.714), (1.443, 0.043, 0.116), TEAL)
            door = obj("Sliding door", (x + 0.999 * i, 2.15, 0), train)
            box(door, (0, 0, 1.179), (0.687, 0.052, 2.358), SLATE)
            box(door, (0, -0.043, 1.52), (0.489, 0.047, 1.058), ICE)
            move(door, 0.343, (x + 1.039 * i, 2.15, 0))
            move(door, 0.527, (x + 0.349 * i, 2.15, 0))
        box(train, (x, 2.311, 2.512), (1.428, 0.182, 0.322), STEEL)
    move(train, 0.634, ZERO)
    move(train, 1, (9.695, 0, 0))
    a = Actor("Flashback", -2.4, -0.844, 133)
    a.walk(6, 0, 0.548, False)
    for k in range(4):
        move(a.root, k * 0.18, (-2.4 + 0.732 * k, -0.844 + 0.718 * k, 0))
    a.gesture(
        -1,
        [
            (0, (-0.25, -0.28, 0.23)),
            (0.458, (-0.215, -0.543, 0.499)),
            (0.69, (-0.207, -0.345, 0.099)),
            (0.936, (-0.219, -0.196, -0.078)),
        ],
    )
    q = a.hands[1]
    box(q, (0, 0, -0.192), (0.114, 0.458, 0.314), WOOD, "Briefcase")
    turn(a.body, 0.55, x=4)
    turn(a.body, 0.826, x=35)
    camera((1.96, -4.195, 1.426), (-0.825, 0.863, 1.193), 30)
