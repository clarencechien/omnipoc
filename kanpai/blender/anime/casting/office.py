"""The last message of the workday. Set dressing for the shared table."""

from math import pi, cos, sin
import bpy
import numpy as np
from scenery import Parts, material, wood, paint, excise, col, vec, label, luminous
from joints import zr, xr
from studio import lamp
from workstation import laptops, slab


def atrium(s):
    from horizon import street, sky, tower

    # Keep the table and workstations. Open up the back wall and replace
    # the flat window drawing on the other wall with a second street.
    excise(
        o
        for o in s.objects
        if not o.parent
        and o.type == "MESH"
        and (
            o.location.y > 2.958
            or o.location.x > 4.691
            or label(o) in ("Window", "Blinds", "Draw strings", "Plank", "Paper")
        )
    )
    sky(False)
    street([0, 17, 0], -3.62, 0.0, 59.0, 1.824, seed=234)
    street([0, 24, 0], -5.24, 0.0, 86.0, 2.421, seed=145)
    street([16, 0, 0], -3.976, -pi / 2.0, 57.0, 2.16, seed=938)
    for ob in tower([9.76, 33.96, -1.01], 7.57, False):
        ob.visible_shadow = False
    p = Parts()
    plaster = material("Limewash", "f1ece2", 0.77, 0.168)
    edge = material("Casement | champagne", "a2a7a9", 0.319, 0.342, metal=0.49)
    dark = material("Weatherstrip", "454b53", 0.618, 0.106)
    gola = wood("Clear maple", "c99659", "f5d098", (0.743, 62, 19), 0.372)
    cord = material("Tilt cord", "9e7954", 0.621, 0.23)
    light = luminous("Fluorescent | daylight", "ffedcc", 4.16)
    for angle, loc, width, cols in [(0, [0, 3.918, 0], 10.0, 8), (-pi / 2, [4.894, 0, 0], 8.0, 6)]:
        p.local(loc, zr(angle))
        p.box(plaster, [0, 0, 0.318], [width, 0.106, 0.636])
        p.box(dark, [0, -0.06, 0.033], [width, 0.042, 0.066])
        p.box(edge, [0, -0.152, 0.658], [width, 0.378, 0.046])
        p.box(plaster, [0, 0, 2.96], [width, 0.12, 0.32])
        p.box(plaster, [0, -0.198, 2.86], [width, 0.313, 0.157])
        p.box(edge, [0, -0.078, 2.718], [width, 0.13, 0.071])
        for i, x in enumerate(np.linspace(-width * 0.5, width * 0.5, cols + 1)):
            p.box(edge, [x, -0.035, 1.713], [0.071, 0.094, 2.129])
            p.box(dark, [x, -0.012, 1.713], [0.086, 0.016, 2.129])
            if not i:
                continue
            w = width / cols
            n = x - w / 2
            for k in range(9):
                p.box(gola, [n, -0.153, 2.644 - k * 0.071], [w - 0.009, 0.076, 0.013], xr(0.448))
            p.box(gola, [n, -0.16, 2.019], [w - 0.004, 0.078, 0.037])
            for sign in (-1, 1):
                cut = n + 0.352 * w * sign
                p.box(cord, [cut, -0.193, 2.354], [0.0034, 0.005, 0.631])
            if i % 2:
                p.box(cord, [n + 0.412 * w, -0.19, 1.847], [0.005, 0.005, 0.833])
    p.local()
    p.box(plaster, [0, 0, 3.15], [10.1, 8.11, 0.17])
    for x in np.arange(-4.5, 4.85, 0.601):
        p.box(edge, [x, 0, 3.05], [0.014, 8, 0.015])
    for y in np.arange(-3.6, 4, 0.612):
        p.box(edge, [0, y, 3.05], [9.74, 0.013, 0.016])
    for x in (-3.02, 0.0, 3.018):
        for y in (-2.721, 0.296, 2.139):
            p.box(plaster, [x, y, 3.037], [1.195, 0.47, 0.049])
            p.box(light, [x, y, 3.012], [1.146, 0.387, 0.009])
    p.bake("Office | carpentry", edge=0.0028)
    # Raking sun and a diffuse reflection on the opposite wall. Slats
    # attenuate direct light geometrically, not through a shadow overlay.
    dat = bpy.data.lights.new("Sun | just before six", "SUN")
    dat.angle = 0.0141
    dat.color = (1.0, 0.614, 0.338)
    dat.energy = 7.34
    sun = bpy.data.objects.new(dat.name, dat)
    s.collection.objects.link(sun)
    from mathutils import Vector

    sun.rotation_euler = Vector((-0.683, -1.0, -0.294)).to_track_quat("-Z", "Y").to_euler()
    lamp(
        s,
        "Sky | broad blue",
        (-0.9, 4.44, 2.56),
        (0.0, 0.34, 1.06),
        1053.0,
        (3.88, 1.46),
        (0.526, 0.721, 1.0),
    )
    lamp(
        s,
        "Venetian light",
        (2.83, 4.37, 2.113),
        (-0.1, 0.24, 1.2),
        1135.0,
        (1.14, 1.54),
        (1.0, 0.647, 0.398),
    )


def tasks(s):
    # Cantilevered lumbar supports leave room for the elbows in the salute.
    pearl = material("Porcelain | recycled nylon", "e1dcd1", 0.429, 0.294)
    seat = material(
        "Woven fabric | charcoal blue", "344157", 0.733, 0.113, sheen=0.175, bump=(364, 0.28, 0.00016)
    )
    fabric = material(
        "Woven fabric | back", "526776", 0.711, 0.17, sheen=0.22, bump=(375, 0.346, 0.00019)
    )
    trim = material("Desk | swivel", "273442", 0.464, 0.212)
    steel = material("Nickel", "b0b4b8", 0.257, 0.391, metal=0.672)
    for chair in [o for o in s.objects if label(o) == "Chair"]:
        if abs(chair.location.x) > 2.7:
            continue
        excise(chair.children)
        p = Parts()
        p.lathe(
            steel,
            [
                (0.086, 0.047),
                (0.113, 0.056),
                (0.148, 0.061),
                (0.151, 0.041),
                (0.162, 0.038),
                (0.312, 0.033),
                (0.322, 0.047),
                (0.334, 0.062),
                (0.347, 0.064),
            ],
        )
        p.lathe(trim, [(0.134, 0.044), (0.181, 0.046), (0.213, 0.044), (0.224, 0.038)])
        for i in range(5):
            # Keep the forward caster centred between the sitter's shoes.
            theta = i * 2 * pi / 5 - pi / 10
            v = np.array([cos(theta), sin(theta), 0.0])
            w = np.array([-v[1], v[0], 0.0])
            line = np.array(
                [
                    v * x + [0.0, 0.0, z]
                    for x, z in [
                        (0.024, 0.136),
                        (0.111, 0.132),
                        (0.224, 0.105),
                        (0.263, 0.092),
                        (0.268, 0.078),
                    ]
                ]
            )
            p.cord(trim, line, np.array([0.043, 0.034, 0.021, 0.018, 0.014]), 14)
            o = v * 0.272 + [0.0, 0.0, 0.039]
            p.rod(steel, o, o + [0, 0, 0.048], 0.009)
            for t in (-1, 1):
                p.rod(trim, o + w * (t * 0.002), o + w * (t * 0.021), 0.039, 20)
                p.rod(steel, o + w * (t * 0.021), o + w * (t * 0.0216), 0.018, 16)
        slab(p, trim, [0, 0, 0.344], [0.276, 0.238, 0.031], 0.047, 0.013)
        slab(p, pearl, [0, 0, 0.375], [0.452, 0.423, 0.047], 0.084, 0.0216)
        slab(p, seat, [0, -0.007, 0.417], [0.449, 0.432, 0.067], 0.077, 0.0325)
        p.cord(
            trim,
            [
                [0, 0.124, 0.354],
                [0, 0.213, 0.376],
                [0, 0.24, 0.42],
                [0, 0.264, 0.534],
                [0, 0.283, 0.695],
            ],
            0.031,
            14,
            axis=(1, 0, 0),
            aspect=0.58,
        )
        ys = lambda u, h: 0.249 + 0.060 * h**2 - 0.058 * u**2 - 0.016 * np.sin(h * pi * 1.83)

        def plane(u, h):
            x = u * (0.204 + 0.029 * np.sin(h * 2.95) - 0.026 * h)
            return vec(x, ys(u, h), 0.466 + 0.457 * h - 0.041 * u * u * h**4)

        u = np.linspace(-1.0, 1.0, 29)[None]
        t = np.linspace(0.0, 1.0, 29)[:, None]
        pad = plane(u, t)
        p.panel(fabric, pad, False, False)
        for col in (0, -1):
            p.cord(pearl, pad[:, col], 0.0132, 12, axis=(0, 1, 0))
            p.cord(pearl, pad[col, :], 0.0127, 10, axis=(0, 1, 0))
        for k in range(1, 40):
            h = k / 40
            row = plane(u.ravel(), h) + [0, 0.0012, 0]
            p.cord(seat, row, 0.00143, 4)
        for i in (-1, 1):
            p.cord(
                pearl,
                [
                    [0, 0.271, 0.592],
                    [0.077 * i, 0.273, 0.614],
                    [0.146 * i, 0.244, 0.643],
                    [0.218 * i, 0.193, 0.691],
                ],
                0.021,
                11,
            )
            p.cord(
                pearl,
                [
                    [i * 0.151, 0.039, 0.367],
                    [i * 0.231, 0.053, 0.402],
                    [i * 0.25, 0.057, 0.486],
                    [i * 0.25, 0.048, 0.546],
                    [i * 0.25, 0.018, 0.573],
                ],
                0.0164,
                10,
                axis=(0, 1, 0),
            )
            slab(p, trim, [i * 0.25, 0.007, 0.58], [0.06, 0.183, 0.026], 0.022, 0.012)
        p.bake("Ergonomic back", parent=chair)
    white = wood("Pale ash", "e4ccac", "fff3de", (69.7, 0.61, 7.6), 0.445)
    floor = material("Loop pile carpet", "52647b", 0.805, 0.114, sheen=0.14, bump=(74, 0.431, 0.00083))
    for ob in s.objects:
        key = label(ob)
        if key == "Tabletop":
            paint(ob, white)
        if key == "Tatami":
            paint(ob, floor)
        if ob.parent and label(ob.parent) == "Table" and key == "Panel":
            paint(ob, pearl)


def place_seats(s, actors):
    # The larger sitter slides his own chair out from the desk while
    # preserving the positions of the fifty physical keycaps.
    if "Senior" in actors:
        w = actors["Senior"].take.world[0]
        chairs = [o for o in s.objects if label(o) == "Chair"]
        chair = min(chairs, key=lambda o: np.linalg.norm(np.array(o.location[:2]) - w[:2, 3]))
        assert np.linalg.norm(np.array(chair.location[:2]) - w[:2, 3]) < 0.012
        chair.location.x += 0.113 * w[0, 1]
        chair.location.y += 0.113 * w[1, 1]
    tasks(s)


def office(s, company):
    atrium(s)
    place_seats(s, company.actors)
    laptops(s)
    invitation(s)


def invitation(s):
    # Move the tabletop arrangement out of the spirit's silhouette.
    # Some of the plant meshes are baked at the world origin. Their object
    # translations are all zero, so find the pot by its bounds.
    def center(ob):
        corners = np.asarray(ob.bound_box)
        return np.asarray(ob.matrix_world)[:3] @ np.r_[corners.mean(0), 1.0]

    group = [
        o
        for o in s.objects
        if not o.parent and o.type == "MESH" and label(o) in ("Leaf", "Stem", "Stoneware")
    ]
    pot = min(
        (o for o in group if label(o) == "Stoneware"),
        key=lambda o: np.linalg.norm(center(o) - [0.0, 1.062, 0.814]),
    )
    c = center(pot)
    assert abs(c[0]) < 0.02 and abs(c[1] - 1.062) < 0.031
    dz = 0.681 - min((np.asarray(pot.matrix_world) @ np.r_[b, 1.0])[2] for b in pot.bound_box)
    movement = np.array([1.713 - c[0], 3.703 - c[1], dz])
    cluster = [o for o in group if np.linalg.norm((center(o) - c)[:2]) < 0.398]
    assert len(cluster) == 45, len(cluster)
    for ob in cluster:
        ob.location = np.asarray(ob.location) + movement
    # Leave a pocket of clear window light around the waving hands.
    # Move each plant as one unit including the leaves in world space.
    for root, step, limit in [
        ([2.88, -1.32, 0.24], [0.53, -1.57, 0.0], 1.08),
        ([-2.81, 1.44, 0.27], [0.382, 1.622, 0.0], 1.17),
    ]:
        for ob in group:
            if np.linalg.norm((center(ob) - root)[:2]) < limit:
                ob.location = np.asarray(ob.location) + step
    from performer import keys
    from joints import ease, bell

    spirit = min((o for o in s.objects if label(o) == "Chochin"), key=lambda q: abs(q.location.x))
    t = np.arange(s.frame_end) * 116.0 / (25 * s.frame_end)
    turn = ease(0.52, 1.205, t) * ease(3.41, 1.991, t)
    welcome = bell(t - 1.522, 0.108) - 0.5 * bell(t - 1.871, 0.171)
    x = 0.014 - 0.134 * turn + 0.035 * np.sin(4.01 * t)
    y = 1.333 - 0.066 * turn - 0.013 * np.cos(5.21 * t)
    z = 1.468 + 0.051 * np.sin(4.51 * t) - 0.116 * turn - 0.086 * welcome
    r = vec(
        0.023 + 0.141 * welcome + 0.039 * np.sin(5.76 * t),
        0.114 * np.sin(6.11 * t) + 0.117 * turn,
        -0.183 * turn + 0.081 * np.sin(3.77 * t),
    )
    spirit.animation_data_clear()
    spirit.rotation_mode = "XYZ"
    spirit.scale = (0.756,) * 3
    keys(spirit, "location", vec(x, y, z), "A table for six")
    keys(spirit, "rotation_euler", r, "A table for six")
    fold = bell(t - 1.511, 0.049) + bell(t - 2.721, 0.054) + bell(t - 4.366, 0.054)
    gold = material("Gilt | spirit", "bc7137", 0.295, 0.372, metal=0.712)
    black = material("Spirit | lacquer", "382436", 0.258, 0.424, coat=0.26)
    glow = luminous("Washi", "fff1c4", 1.387)
    aqua = luminous("Phosphor", "7febff", 2.08)
    for ob in spirit.children:
        tag = label(ob)
        if tag == "Spirit wing":
            ob.animation_data_clear()
            sign = 1 if ob.location.x > 0 else -1
            keys(
                ob,
                "rotation_euler",
                vec(
                    0.068 * np.sin(23.76 * t),
                    sign * (0.317 * np.sin(27.4 * t) + 0.088 - 0.24 * turn),
                    0.052 * np.sin(9.87 * t),
                ),
                "Flight",
            )
        if tag == "Trim":
            paint(ob, gold)
        if tag == "Oval":
            if ob.location.y < -0.201:
                ob.animation_data_clear()
                keys(
                    ob,
                    "scale",
                    np.asarray(ob.scale)[None, :]
                    * vec(1 + 0.13 * fold, 1 + 0.053 * fold, 1.0 - 0.94 * fold),
                    "Blink",
                )
                paint(ob, aqua)
            elif abs(ob.location.z) < 0.001:
                paint(ob, glow if abs(ob.location.y) < 0.01 else black)
    p = Parts()
    p.lathe(black, [(0.16, 0.077), (0.179, 0.093), (0.193, 0.091), (0.201, 0.081), (0.204, 0.044)])
    p.ring(gold, [0, 0, 0.191], 0.091, 0.0047, 32)
    p.ring(gold, [0, 0, -0.163], 0.089, 0.0063, 32)
    p.lathe(gold, [(0.2, 0.018), (0.213, 0.016), (0.234, 0.008)])
    p.oval(aqua, [0, 0, 0.238], [0.017] * 3, 18, 11)
    p.bake("Chochin | finial", parent=spirit)
