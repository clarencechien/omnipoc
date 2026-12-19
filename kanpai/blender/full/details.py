"""Close-ups, clinic hand-off, and the bathroom reflection."""

from math import cos, pi, sin, sqrt
from model import (
    Actor,
    GOLD,
    ICE,
    INK,
    IVORY,
    NAVY,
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
    mug,
    obj,
    rod,
    rotate,
    size,
    stool,
    table,
    turn,
)


def bar(beer):
    table(0, 0, 2.2, 1, 0.913)
    box(None, (0, 1.3, 1.36), (4, 0.045, 2.73), WOOD)
    for z in (1, 1.485, 1.97):
        box(None, (0, 1.118, z), (4, 0.304, 0.043), OAK)
        for j in range(14):
            x = -1.655 + j * 0.242
            c = [INK, TEAL, RED, STEEL][j % 4]
            cyl(None, (x, 1.084, z + 0.138), 0.073, 0.234, c)
            cyl(None, (x, 1.084, z + 0.284), 0.036, 0.117, c)
            cyl(None, (x, 1.084, z + 0.134), 0.074, 0.103, PAPER)
    lantern(None, (-0.681, 0.586, 1.579), 0.186)
    if beer:
        cyl(None, (0.269, 0.093, 1.18), 0.066, 0.532, STEEL)
        rod(None, (0.269, 0.093, 1.428), (0, 0, 1.428), 0.044, STEEL)
        cyl(None, (0, 0, 1.387), 0.025, 0.088, INK)
        lever = obj("Tap", (0.053, 0, 1.427))
        rod(lever, ZERO, (0, 0, 0.166), 0.016, STEEL)
        ball(lever, (0, 0, 0.158), (0.069, 0.069, 0.119), INK)
        hand = ball(lever, (0, -0.02, 0.149), (0.098, 0.091, 0.122), SKIN)
        for j in range(4):
            ball(lever, (-0.04, -0.043, 0.12 + 0.021 * j), (0.048, 0.063, 0.022), SKIN)
        arm = cyl(None, ZERO, 0.044, 1, NAVY)
        for t, angle in [(0, 0), (0.126, -36), (0.735, -36), (0.813, 0)]:
            turn(lever, t, angle)
            link(
                arm,
                lever.location + lever.rotation_euler.to_matrix() @ hand.location,
                (-0.405, -0.08, 1.702),
                0.049,
                t,
            )
        mug(None, (0, 0, 1.005), True)
        camera((-0.296, -1.142, 1.318), (0.037, 0, 1.276), 30)
        top = 1.343
        bottom = 0.929
        r = 0.056
        full = 0.128
    else:
        cyl(None, (0, 0, 0.926), 0.051, 0.026, WOOD)
        cyl(None, (0, 0, 0.941), 0.085, 0.018, IVORY)
        for j in range(32):
            a = j * pi / 16
            rotate(
                box(None, (0.081 * sin(a), -0.081 * cos(a), 0.997), (0.017, 0.009, 0.121), IVORY), z=a
            )
        seam = [
            (-0.034, 1.058),
            (-0.009, 1.016),
            (0.008, 1.023),
            (0.019, 0.993),
            (0.046, 0.982),
            (0.029, 0.938),
        ]
        for branch in [seam, [seam[1], (-0.048, 0.991), (-0.053, 0.974)]]:
            pts = [(x, -sqrt(0.087**2 - x**2), z) for x, z in branch]
            for a, b in zip(pts, pts[1:]):
                rod(None, a, b, 0.004, GOLD, "Kintsugi")
        q = obj("Tokkuri", (0, 0, 1.25))
        cyl(q, (0, 0, -0.055), 0.037, 0.118, IVORY)
        cyl(q, ZERO, 0.047, 0.021, NAVY)
        ball(q, (0, 0, -0.185), (0.167, 0.168, 0.23), IVORY)
        ball(q, (0.048, -0.067, -0.172), (0.13, 0.111, 0.156), SKIN)
        rod(q, (0.052, -0.084, -0.167), (0.224, -0.127, -0.476), 0.062, NAVY)
        for t, k in [(0, -68), (0.165, -109), (0.772, -109), (1, -66)]:
            turn(q, t, y=k)
        camera(
            (-0.242, -0.826, 1.317), (0.082, 0, 1.123), 35, ((-0.16, -0.652, 1.207), (0.051, 0, 1.107))
        )
        top = 1.25
        bottom = 0.949
        r = 0.074
        full = 0.087
    stream = cyl(None, ZERO, 0.009, 0.311, GOLD if beer else ICE)
    drink = cyl(None, ZERO, r, 0.01, GOLD if beer else TEAL)
    foam = cyl(None, ZERO, r, 0.016, PAPER)
    for t, h, f in [
        (0, 0.001, 0),
        (0.15, 0.001, 0),
        (0.186, 0.009, 1),
        (0.733, full, 1),
        (0.775, full, 0),
        (1, full, 0),
    ]:
        z = bottom + h
        key(drink, t, "scale", (r * 2, r * 2, h))
        move(drink, t, (0, 0, bottom + h / 2))
        key(stream, t, "scale", (0.018 * f, 0.018 * f, (top - z) * f))
        move(stream, t, (0, 0, (top + z) / 2))
        move(foam, t, (0, 0, z + 0.013))
        key(foam, t, "scale", (r * 2, r * 2, 0.029 if beer and h > 0.002 else 0))


def clinic():
    box(None, (0, 0, -0.042), (7, 7, 0.084), STEEL)
    box(None, (0, 1.959, 1.54), (7, 0.109, 3.08), ICE)
    box(None, (0, 1.845, 1.665), (0.626, 0.049, 0.824), WHITE)
    box(None, (0, 1.816, 1.801), (0.358, 0.023, 0.103), RED)
    box(None, (0, 1.816, 1.801), (0.103, 0.024, 0.358), RED)
    for j in range(3):
        box(None, (0, 1.814, 1.525 - 0.078 * j), (0.418, 0.022, 0.028), STEEL)
    for x in (-1.64, 1.64):
        box(None, (x, 1.615, 0.525), (0.864, 0.566, 1.05), PAPER)
        for j in range(3):
            box(None, (x, 1.305, 0.24 + j * 0.318), (0.739, 0.041, 0.284), IVORY)
            box(None, (x, 1.26, 0.24 + j * 0.318), (0.312, 0.043, 0.045), STEEL)
        for j in (-1, 0, 1):
            cyl(None, (x + 0.19 * j, 1.502, 1.134), 0.056, 0.168, PAPER)
            cyl(None, (x + 0.19 * j, 1.502, 1.221), 0.058, 0.042, TEAL)
    stool(-0.616, 0, True, 62)
    stool(0.616, 0)
    doc = Actor("Doctor", -0.616, 0, 62, True)
    a = Actor("Lead", 0.616, 0, -62, True)
    for i in (-1, 1):
        rod(doc.body, (0.119 * i, -0.104, 0.455), (0.101 * i, -0.163, 0.273), 0.013, INK)
        rod(doc.body, (0.101 * i, -0.163, 0.273), (0, -0.165, 0.215), 0.013, INK)
    rotate(cyl(doc.body, (0, -0.165, 0.215), 0.042, 0.034, STEEL), x=90)
    report = obj("Report", ZERO)
    box(report, ZERO, (0.339, 0.012, 0.386), PAPER)
    for j in range(6):
        box(report, (-0.041, -0.009, 0.136 - 0.05 * j), (0.198, 0.013, 0.017), SLATE)
        box(
            report,
            (0.111, -0.009, 0.136 - 0.05 * j),
            (0.061, 0.013, 0.033),
            RED if j in (2, 3) else STEEL,
        )
    for t, x in [(0, -0.313), (0.359, -0.026), (0.58, 0.213), (1, 0.224)]:
        move(report, t, (x, -0.373, 0.982))
    doc.gesture(
        -1,
        [(0, (-0.204, -0.273, 0.412)), (0.36, (-0.077, -0.525, 0.414)), (0.66, (-0.242, -0.283, 0.312))],
    )
    a.gesture(
        1,
        [
            (0, (0.21, -0.262, 0.216)),
            (0.36, (0.055, -0.557, 0.39)),
            (0.58, (0.166, -0.382, 0.404)),
            (1, (0.196, -0.315, 0.417)),
        ],
    )
    for t, angle in [(0, 0), (0.59, 15), (0.67, -23), (0.78, -12), (1, 3)]:
        turn(a.body, t, x=angle)
    turn(a.head, 0.56, x=15)
    turn(a.head, 0.68, x=-19)
    camera((0, -2.85, 1.391), (0, 0, 1.154), 41)


def mirror():
    # Camera sees the mirrored actor through an open frame (Workbench has no ray tracing).
    box(None, (0, 1.043, 1.4), (3, 0.073, 2.8), 0x739EA7)
    for j in range(11):
        box(None, (j * 0.264 - 1.32, 1, 1.31), (0.009, 0.015, 2.512), WHITE)
    for j in range(9):
        box(None, (0, 1, 0.35 * j), (3, 0.017, 0.009), WHITE)
    for i in (-1, 1):
        box(None, (i * 0.525, -0.54, 1.584), (0.039, 0.051, 0.924), STEEL)
        box(None, (0, -0.54, 1.584 + i * 0.446), (1.085, 0.051, 0.037), STEEL)
        box(None, (i * 0.823, -0.54, 1.589), (0.558, 0.05, 1.352), IVORY)
    a = Actor("Home", 0, 0, 0)
    h = a.gesture(
        1,
        [
            (0, (0.24, -0.226, 0.39)),
            (0.23, (0.103, -0.127, 0.906)),
            (0.41, (0.103, -0.127, 0.906)),
            (0.603, (0.259, -0.23, 0.846)),
            (0.763, (0.225, -0.307, 0.699)),
            (1, (0.224, -0.307, 0.698)),
        ],
    )
    strand = obj("Silver hair", (-0.024, -0.063, 0), h)
    rod(strand, ZERO, (-0.047, 0, 0.089), 0.004, PAPER)
    rod(strand, (-0.047, 0, 0.089), (-0.029, 0, 0.115), 0.004, PAPER)
    size(strand, 0.349, 0)
    size(strand, 0.37, 1)
    turn(a.head, 0.394, x=10)
    turn(a.head, 0.735, z=24)
    turn(a.head, 1, x=-9, z=22)
    camera((0.116, -2.034, 1.596), (0.034, 0, 1.604), 44)
