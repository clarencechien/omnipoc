"""Tailored jacket, rolled dress shirt and loosened silk four-in-hand."""

import bpy
from math import pi
import numpy as np
from forms import ball, tube, material, grain, spline, patch


def cloth(name, rgb, sheen, scale):
    m = material(name, rgb, 0.62)
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Sheen Weight"].default_value = sheen
    p.inputs["Sheen Roughness"].default_value = 0.57
    g = grain(m, scale, 0.00053, 0.52)
    tree = m.node_tree
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*[x * 0.42 for x in rgb], 1)
    ramp.color_ramp.elements[1].color = (*[x * 1.58 for x in rgb], 1)
    tree.links.new(g, ramp.inputs[0])
    tree.links.new(ramp.outputs[0], p.inputs["Base Color"])
    return m


def suit(sc):
    torso = sc.objects["Breath"]
    # Preserve custom props when the detail pass is applied to an existing file.
    old_pieces = {"Oxford", "Collar", "Lapel", "Loose tie", "Knot", "Silk tie"}
    for ob in list(torso.children):
        if ob.name.removesuffix(".001") in old_pieces:
            bpy.data.objects.remove(ob, do_unlink=True)
    wool = cloth("Midnight twill", (0.018, 0.027, 0.054), 0.16, 282)
    roll = cloth("Lapels", (0.025, 0.038, 0.078), 0.19, 186)
    stitch = material("Topstitch", (0.054, 0.069, 0.122))
    shirt = cloth("Ivory cotton", (0.78, 0.69, 0.566), 0.17, 185)
    seam = material("Cotton seam", (0.574, 0.472, 0.38))
    silk = cloth("Bordeaux", (0.153, 0.012, 0.024), 0.15, 90)
    coat = sc.objects["Blazer"]
    coat.data.materials[0] = wool
    for v in coat.data.vertices:
        x, y, z = v.co
        v.co.x *= 1.076
        if z > -380 and y < 28:
            v.co.y += 27 * np.exp(-((x / 142) ** 4))
        if z > -310:
            v.co.z -= 5
    # Band of wool supporting the back of the lapel over the shoulders.
    u = np.arange(96) * pi / 48
    arcs = []
    for z, rx, ry, y in [
        (-392, 225, 143, 40),
        (-312, 165, 133, 36),
        (-276, 136, 109, 27),
        (-267, 124, 105, 22),
    ]:
        arcs.append(
            np.stack(
                [rx * np.sin(u), y - ry * np.cos(u), z - 80 * np.maximum(np.cos(u), 0) ** 3],
                axis=1,
            )
        )
    patch("Back collar", torso, arcs, wool, 2)
    # Continuous shirt with a dipped centre front and just a sliver of neck visible.
    t = np.arange(128) * (pi / 64)
    c = np.cos(t)
    s = np.sin(t)

    def ellipse(a, b, y, z):
        return np.stack([a * s, y - b * c, z + 0 * c], axis=1)

    def loft(name, rows, m):
        return patch(name, torso, [ellipse(*row) for row in rows], m, 2)

    loft(
        "Shirt stand",
        [
            (187, 212, 0, -710),
            (182, 197, -2, -511),
            (163, 180, 0, -430),
            (138, 155, -2, -320 - 92 * np.maximum(c, 0) ** 4),
            (112, 127, 0, -265 - 129 * np.maximum(c, 0) ** 5),
            (103, 120, 0, -263 - 122 * np.maximum(c, 0) ** 5),
        ],
        shirt,
    )

    # A second surface runs from one collar point around the nape to the other.
    # Sample the pattern densely before subdivision to retain its points and notch.
    def panel(name, grid, mat, side, width=3):
        a = np.array(grid, float)
        a[:, :, 0] *= side
        b = np.stack([spline(q, 6) for q in a])
        pts = np.stack([spline(q, 6 * len(a)) for q in b.transpose(1, 0, 2)], axis=1)
        ob = patch(name, torso, pts, mat, 1, False, side < 0)
        thick = ob.modifiers.new("Fold", "SOLIDIFY")
        thick.thickness = width
        thick.offset = 0
        rim = ob.modifiers.new("Soft edge", "BEVEL")
        rim.width = width * 0.42
        rim.segments = 3
        return pts

    for side in (-1, 1):
        collar = panel(
            "Collar",
            [
                [(30, -195, -379), (81, -216, -430), (127, -204, -484)],
                [(48, -167, -351), (99, -192, -392), (139, -180, -443)],
                [(77, -102, -303), (119, -140, -351), (152, -136, -401)],
                [(94, -66, -271), (126, -94, -321), (151, -87, -358)],
                [(106, -20, -256), (132, -31, -295), (150, -20, -350)],
                [(99, 57, -252), (121, 60, -290), (141, 77, -340)],
                [(57, 109, -250), (62, 131, -289), (69, 145, -327)],
                [(0, 122, -249), (0, 141, -283), (0, 167, -326)],
            ],
            shirt,
            side,
        )
        tube("Pressed seam", torso, collar[0] + [0, -2.1, 4], 0.66, seam)
        tube(
            "Collar stitching",
            torso,
            0.85 * collar[:, -1] + 0.15 * collar[:, -2] + [0, -1.97, 0],
            0.64,
            seam,
        )
        # The lapel and collar of the jacket meet along a sloped gorge.
        lapel = panel(
            "Lapel",
            [
                [(28, -257, -697), (88, -252, -700), (125, -245, -690)],
                [(78, -244, -564), (156, -248, -562), (215, -217, -545)],
                [(115, -221, -462), (194, -216, -474), (277, -173, -420)],
                [(129, -190, -399), (164, -210, -408), (208, -191, -395)],
                [(137, -168, -366), (174, -184, -364), (244, -138, -366)],
                [(130, -96, -303), (158, -120, -313), (197, -84, -318)],
                [(122, -28, -269), (144, -21, -275), (164, -17, -285)],
                [(108, 69, -265), (128, 70, -282), (146, 74, -320)],
                [(59, 117, -255), (60, 137, -283), (86, 162, -329)],
                [(0, 136, -254), (0, 157, -256), (0, 181, -292)],
            ],
            roll,
            side,
            6,
        )
        tube(
            "Pick stitch",
            torso,
            0.89 * lapel[:31, -1] + 0.11 * lapel[:31, -2] + [0, -3.5, 0],
            0.68,
            stitch,
        )
        tube("Gorge seam", torso, lapel[18, 1:] + [0, -3.4, 0], 1.02, wool)
        # Cut the seam along the shoulder slope and round the sleeve head.
        for v in coat.data.vertices:
            x, y, z = v.co
            if side * x > 246 and z > -550:
                v.co.z -= 9 * np.exp(-(((abs(x) - 347) / 27) ** 2))
                v.co.y += 5 * np.exp(-(((abs(x) - 347) / 27) ** 2))
        tube(
            "Tie band",
            torso,
            spline(
                [
                    (side * 9, -195, -443),
                    (side * 53, -184, -415),
                    (side * 79, -141, -376),
                    (side * 106, -64, -317),
                ],
                28,
            ),
            11,
            silk,
        )
    # Tilted asymmetric knot with a dimple under its lower, narrower edge.
    knot = loft(
        "Four in hand",
        [
            (20, 12, -216, -480),
            (24, 20, -217, -468),
            (32, 25, -215, -440),
            (42, 26, -207, -426),
            (38, 23, -197, -419),
            (28, 14, -193, -418),
        ],
        silk,
    )
    for v in knot.data.vertices:
        v.co.z += v.co.x * 0.113
        v.co.x += 8
    blade = loft(
        "Loose blade",
        [
            (65, 9, -240, -722),
            (52, 12, -236, -614),
            (43, 17, -231, -522),
            (37, 17, -225, -493),
            (22, 12, -217, -463),
        ],
        silk,
    )
    for v in blade.data.vertices:
        v.co.x += 8 + 0.058 * (v.co.z + 480)
        v.co.y += 9 * np.exp(-(((v.co.x - 6) / 10) ** 2) - ((v.co.z + 493) / 46) ** 2)
    button = material("Mother of pearl", (0.72, 0.6, 0.48), 0.27)
    ball("Pearl button", torso, (-17, -186, -400), (9, 3, 9), button, 26)
    for i in [-1, 1]:
        ball("Button hole", torso, (-17 + 2.7 * i, -189, -400), (1.4, 0.8, 1.4), seam, 12)
    if sc.objects["Head turn"].animation_data:
        # The knot stays with the collar. Animate the hanging end about the knot,
        # not the origin at the eyes. Use a small lag on each change of direction.
        pivot = bpy.data.objects.new("Tie swing", None)
        sc.collection.objects.link(pivot)
        pivot.parent = torso
        pivot.location = (8, -218, -469)
        blade.parent = pivot
        blade.location = -pivot.location
        turns = []
        for f in range(1, sc.frame_end + 1):
            sc.frame_set(f)
            turns.append(sc.objects["Head turn"].rotation_euler.z)
            lag = turns[-1] - turns[max(0, f - 5)]
            pivot.rotation_euler.y = 0.096 * lag + 0.034 * turns[-1]
            pivot.rotation_euler.x = -0.032 * abs(lag)
            pivot.keyframe_insert("rotation_euler", frame=f)
        sc.frame_set(1)
