"""Combed relief at the leading edge of the undercoat, in head coordinates."""

import numpy as np
from forms import spline, mesh, grid, material, pigment, colors
from math import pi

# Arc centre lines, sampled over the forehead, from the part toward the ear.
ARCS = {
    "Lead": [
        (
            39,
            [
                (53, -94, 235),
                (15, -171, 246),
                (-58, -203, 202),
                (-137, -172, 143),
                (-185, -113, 89),
                (-214, -75, 103),
            ],
        ),
        (
            23,
            [
                (45, -142, 214),
                (-22, -200, 184),
                (-70, -204, 119),
                (-135, -163, 81),
                (-178, -128, 75),
            ],
        ),
        (
            21,
            [(33, -117, 226), (77, -165, 217), (122, -185, 159), (160, -138, 105), (176, -81, 49)],
        ),
        (12, [(29, -154, 210), (52, -206, 163), (104, -194, 122), (148, -138, 108)]),
    ],
    "Junior": [
        (
            27,
            [
                (-36, -122, 218),
                (-3, -188, 220),
                (38, -216, 178),
                (34, -228, 100),
                (61, -218, 68),
                (92, -202, 68),
            ],
        ),
        (
            22,
            [
                (0, -139, 212),
                (-62, -188, 228),
                (-108, -187, 157),
                (-155, -163, 120),
                (-201, -94, 128),
            ],
        ),
        (
            26,
            [
                (-15, -115, 213),
                (45, -165, 229),
                (117, -178, 168),
                (148, -155, 130),
                (204, -85, 109),
                (232, -53, 128),
            ],
        ),
        (14, [(-26, -141, 224), (-65, -203, 148), (-139, -171, 98), (-182, -91, 66)]),
    ],
    "Senior": [
        (
            42,
            [
                (65, -113, 226),
                (14, -169, 245),
                (-67, -210, 210),
                (-144, -171, 160),
                (-199, -109, 143),
                (-215, -86, 158),
            ],
        ),
        (
            27,
            [
                (58, -146, 217),
                (-4, -207, 186),
                (-83, -199, 154),
                (-163, -160, 120),
                (-197, -96, 86),
            ],
        ),
        (
            19,
            [
                (25, -173, 213),
                (-44, -210, 160),
                (-86, -211, 116),
                (-157, -159, 92),
                (-184, -84, 40),
            ],
        ),
        (
            35,
            [(43, -110, 202), (80, -188, 207), (134, -169, 156), (189, -114, 102), (197, -56, 51)],
        ),
    ],
    "Pony": [
        (
            19,
            [(-37, -103, 231), (10, -178, 228), (65, -211, 164), (79, -206, 109), (149, -147, 79)],
        ),
        (11, [(3, -134, 216), (42, -203, 158), (66, -218, 83), (99, -184, 39)]),
        (
            27,
            [
                (-21, -134, 219),
                (-57, -189, 197),
                (-99, -182, 134),
                (-155, -139, 113),
                (-178, -74, 99),
            ],
        ),
    ],
    "Bob": [
        (15, [(-32, -136, 218), (-42, -203, 174), (-14, -219, 108), (8, -221, 73), (33, -204, 62)]),
        (
            24,
            [(-35, -112, 227), (16, -198, 196), (68, -222, 119), (147, -170, 77), (186, -128, 29)],
        ),
        (19, [(-20, -126, 211), (-85, -201, 155), (-149, -165, 90), (-198, -93, 37)]),
    ],
}


def bridge(s, h, who):
    if who not in ARCS:
        return
    rnd = np.random.default_rng(3179)
    tone = {
        "Lead": (0.038, 0.013, 0.006),
        "Junior": (0.116, 0.036, 0.015),
        "Senior": (0.229, 0.155, 0.118),
        "Pony": (0.129, 0.033, 0.012),
        "Bob": (0.057, 0.021, 0.011),
    }[who]
    mat = material("Brushed hairline " + who, tone, 0.41)
    pigment(mat)
    bs = mat.node_tree.nodes["Principled BSDF"]
    bs.inputs["Sheen Weight"].default_value = 0.07
    bs.inputs["Specular IOR Level"].default_value = 0.25
    S = 1 if who == "Lead" else 0.001
    for i, (r, arc) in enumerate(ARCS[who]):
        n, m = 56, 258
        t = np.linspace(0, 1, n)[:, None]
        u = np.linspace(0, 2 * pi, m, endpoint=False)[None, :]
        mid = spline(arc, n)

        def unit(v):
            return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-7)

        axis = unit(np.gradient(mid, axis=0))
        transverse = unit(np.cross(axis, mid - [0, 0, 47]))
        surf = unit(np.cross(transverse, axis))
        a = u + 0.32 * np.sin(4 * t) + 0.22 * t
        noise = rnd.normal(0, 0.035, (1, m))
        twist = 1 + 0.031 * np.sin(11 * u + t * 2) + 0.016 * np.sin(33 * u - t * 2) + noise * 0.28
        radius = r * (0.43 + 0.65 * np.sin(pi * t) ** 0.77) * (1 - 0.982 * t**3.7) * twist
        long = rnd.uniform(-1.1, 1.1, (1, m))
        cross = radius * np.sin(a)
        depth = radius * 0.455 * np.cos(a)
        advance = (0.37 * long + 0.48 * np.sin(12 * u)) * r * t**4
        # Different neighbouring root and tip lengths break the
        # otherwise straight meeting point at the part.
        advance += r * (0.32 * long + 0.23 * np.cos(8 * u)) * (1 - t) ** 3
        xyz = (
            mid[:, None, :]
            + transverse[:, None, :] * cross[:, :, None]
            + surf[:, None, :] * depth[:, :, None]
            + axis[:, None, :] * advance[:, :, None]
        )
        ob = mesh("Parting relief", h, xyz * S, grid(n, m), mat)
        dye = (0.8 + 0.081 * np.sin(11 * u) + 0.09 * np.cos(51 * u) + noise * 4.9) * (
            0.74 + 0.37 * np.sin(t * pi) ** 0.59
        )
        colors(ob.data, (np.maximum(0.26, dye[:, :, None]) * tone).reshape(-1, 3))
