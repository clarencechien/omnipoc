"""Build the practical lights, woodwork, plants and waterfront from sets.png."""

from math import cos, sin, pi
import bpy, numpy as np
from mathutils import Vector
from forms import material, mesh, ball, tube, spline, grain, patch, obj
from stagecraft import assign


def lit(label, rgb, strength):
    m = material(label, rgb)
    n = m.node_tree.nodes["Principled BSDF"]
    n.inputs["Emission Color"].default_value = (*rgb, 1)
    n.inputs["Emission Strength"].default_value = strength
    return m


def soft(loc, target, power, rgb, radius):
    light = bpy.data.lights.new("Bounce", "AREA")
    light.shape = "DISK"
    light.energy = power
    light.size = radius
    light.color = rgb
    o = obj("Bounce", light)
    o.location = loc
    o.rotation_euler = (Vector(target) - o.location).to_track_quat("-Z", "Y").to_euler()


def panels(label, mat, boxes, bevel=0):
    p = []
    f = []
    for x, y, z, l, w, h in boxes:
        i = len(p)
        p.extend(
            (x + a * l / 2, y + b * w / 2, z + c * h / 2)
            for c in (-1, 1)
            for a, b in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        )
        for q in (
            (3, 2, 1, 0),
            (4, 5, 6, 7),
            (0, 1, 5, 4),
            (1, 2, 6, 5),
            (2, 3, 7, 6),
            (3, 0, 4, 7),
        ):
            f.append([i + k for k in q])
    o = mesh(label, None, p, f, mat)
    for q in o.data.polygons:
        q.use_smooth = False
    if bevel:
        b = o.modifiers.new("Edge", "BEVEL")
        b.width = bevel
        b.segments = 3
    return o


def timber():
    m = material("Oiled chestnut", (0.17, 0.048, 0.02), 0.35)
    t = m.node_tree
    c = t.nodes.new("ShaderNodeTexCoord")
    mul = t.nodes.new("ShaderNodeVectorMath")
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = (1.4, 42, 3)
    t.links.new(c.outputs["Generated"], mul.inputs[0])
    n = t.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = 4
    n.inputs["Distortion"].default_value = 0.46
    t.links.new(mul.outputs[0], n.inputs[0])
    r = t.nodes.new("ShaderNodeValToRGB")
    for e, v, rgb in zip(
        r.color_ramp.elements, [0.22, 0.8], [(0.053, 0.011, 0.004), (0.38, 0.138, 0.047)]
    ):
        e.position = v
        e.color = (*rgb, 1)
    t.links.new(n.outputs[0], r.inputs[0])
    t.links.new(r.outputs[0], t.nodes["Principled BSDF"].inputs[0])
    grain(m, 80, 0.00052, 0.24)
    return m


def plant(center, size, glaze):
    rng = np.random.default_rng(34)
    base = np.array(center)
    shade = [
        material("Leaf", rgb)
        for rgb in ((0.04, 0.136, 0.045), (0.095, 0.214, 0.034), (0.27, 0.354, 0.061))
    ]

    def at(p):
        return base + np.array(p) * size

    tube(
        "Stoneware",
        None,
        at([[0, 0, h] for h in [0, 0.014, 0.247, 0.277, 0.29]]),
        size * np.array([0.099, 0.115, 0.15, 0.155, 0.148]),
        glaze,
        False,
        24,
        1,
    )
    for j in range(22):
        a = 2.4 * j
        d = np.array([cos(a), sin(a), 0])
        up = np.array([0, 0, 1])
        cross = np.cross(up, d)
        p = up * 0.25 + d * 0.034
        mid = up * rng.uniform(0.42, 0.89) + d * (0.08 + 0.013 * j)
        tip = mid + d * 0.24 + up * rng.uniform(-0.14, 0.07)
        tube(
            "Stem",
            None,
            at(spline([p, mid - d * 0.05, mid], 8)),
            0.004 * size,
            shade[0],
            False,
            6,
            0,
        )
        t = np.linspace(0, 1, 10)[:, None, None]
        side = np.linspace(-1, 1, 5)[:, None]
        leaf = (
            mid
            + t * (tip - mid)
            + np.sin(pi * t) * (0.075 * cross * side + up * (0.071 - 0.033 * abs(side)))
        )
        patch("Leaf", None, at(leaf), shade[j % 3], 1, False)


def bar(s):
    wood = timber()
    clay = material("Celadon", (0.18, 0.412, 0.367), 0.22)
    gold = lit("Warm filament", (1, 0.327, 0.06), 3)
    for key in ("Tabletop", "Floor"):
        if key in s.objects:
            assign(s.objects[key], wood)
    panels(
        "Koshi",
        wood,
        [(x, 2.706, 1.86, 0.029, 0.072, 1.91) for x in np.arange(-1.14, 0.27, 0.067)]
        + [(x, 2.686, 1.64, 0.016, 0.032, 1.37) for x in np.arange(0.39, 3.48, 0.138)],
        0.003,
    )
    panels("Cabinet LED", gold, [(-2.43, 2.52, z, 2.06, 0.011, 0.011) for z in (1.43, 1.91, 2.398)])
    panels(
        "Cedar trim",
        wood,
        [(-0.39, 2.64, z, 1.445, 0.08, 0.035) for z in (1.07, 1.29, 2.57)]
        + [(1.92, 2.675, z, 3.14, 0.05, 0.027) for z in (1.11, 2.11)],
    )
    soft((-1.42, 1.89, 2.34), (0, 0.41, 1.38), 135, (1, 0.49, 0.221), 1.16)
    soft((-2.38, 2.07, 1.38), (-2.32, 2.77, 1.89), 37, (1, 0.54, 0.21), 1.26)
    panels("Window sill", wood, [(0.85, 2.48, 0.903, 4.18, 0.532, 0.071)], 0.008)
    plant((2.72, 2.35, 0.93), 1.34, clay)
    plant((-1.027, 2.32, 0.94), 0.74, clay)
    # Seeded city lights vary in size and warmth behind the timber lattice.
    rng = np.random.default_rng(83)
    for i, rgb in enumerate(((1, 0.46, 0.16), (0.28, 0.63, 1))):
        panels(
            "Across the street",
            lit("Windows", rgb, 2.1),
            [
                (
                    rng.uniform(0.4, 3.42),
                    2.77,
                    rng.uniform(1.05, 2.25),
                    0.023,
                    0.006,
                    rng.uniform(0.016, 0.08),
                )
                for k in range(56)
            ],
        )
    if s.name == "11":
        bamboo = material("Bamboo", (0.564, 0.303, 0.105))
        for x in (-0.86, -0.32, 0.32, 0.86):
            y = -0.458
            ball("Chopstick rest", None, (x - 0.086, y, 0.728), (0.018, 0.035, 0.009), clay, 14)
            for k in [-1, 1]:
                tube(
                    "Hashi",
                    None,
                    [(x - 0.12, y + k * 0.005, 0.743), (x + 0.119, y + k * 0.01, 0.725)],
                    [0.0026, 0.0043],
                    bamboo,
                    False,
                    10,
                    0,
                )
    else:
        plant((-2.27, 1.64, 0), 1.83, clay)


def office(s):
    linen = material("Linen", (0.69, 0.676, 0.569))
    steel = material("Enamel", (0.041, 0.079, 0.093), 0.23)
    task = lit("Reading light", (1, 0.63, 0.29), 3.5)
    mascot = s.objects["Chochin.001"]
    coral = lit("Rouge", (1, 0.101, 0.083), 1.1)
    mint = lit("Smile", (0.124, 0.878, 1), 2.7)
    for side in (-1, 1):
        ball("Blush", mascot, (side * 0.084, -0.189, -0.027), (0.017, 0.009, 0.009), coral, 12)
    tube(
        "Smile",
        mascot,
        spline([(-0.023, -0.199, -0.035), (0, -0.201, -0.046), (0.023, -0.199, -0.035)], 12),
        0.004,
        mint,
    )
    for o in mascot.children:
        if o.name.startswith("Oval") and o.location.y < -0.2:
            for f, v in [(1, 1), (31, 1), (33, 0.13), (36, 1), (94, 1), (96, 0.12), (99, 1)]:
                o.delta_scale.z = v
                o.keyframe_insert("delta_scale", frame=f)
    panels(
        "Blinds",
        linen,
        [(4.77, 0.06, z, 0.096, 7.945, 0.027) for z in np.arange(1.875, 2.95, 0.077)]
        + [(0, 3.79, z, 8.43, 0.087, 0.023) for z in np.arange(2.24, 3, 0.078)],
        0.004,
    )
    panels(
        "Draw strings",
        steel,
        [(4.712, y, 2.391, 0.007, 0.009, 1.054) for y in (-2.81, -0.67, 0.96, 2.854)],
    )
    for x, y, size in [
        (3.27, 2.32, 2.26),
        (-2.81, 1.439, 1.84),
        (2.88, -1.32, 1.66),
        (0, -0.95, 0.466),
        (0, 1.062, 0.643),
    ]:
        plant((x, y, 0 if x else 0.721), size, linen)
    for j, y in enumerate((-0.686, 0.356)):
        m = (-1) ** j
        ball("Base", None, (0, y, 0.729), (0.084, 0.08, 0.011), steel, 16)
        path = [(0, y, 0.735), (0.055 * m, y, 0.96), (-0.105 * m, y, 1.144)]
        for a, b in zip(path, path[1:]):
            tube("Angle arm", None, [a, b], 0.007, steel, False, 8, 0)
            ball("Hinge", None, b, (0.017, 0.02, 0.017), steel, 12)
        tube(
            "Shade",
            None,
            [path[-1], (-0.13 * m, y, 1.128), (-0.171 * m, y, 1.073)],
            [0.024, 0.039, 0.071],
            steel,
            False,
            24,
            0,
        )
        ball("Bulb", None, (-0.167 * m, y, 1.066), (0.038, 0.044, 0.026), task, 12)
        for k, colour in enumerate(
            ((0.161, 0.324, 0.395), (0.638, 0.253, 0.147), (0.855, 0.715, 0.475))
        ):
            panels(
                "Notebook",
                material("Paper", colour),
                [(0.18 * m, y + 0.082, 0.733 + k * 0.021, 0.146, 0.186, 0.019)],
                0.003,
            )
    soft((3.162, 0.887, 2.44), (0, -0.2, 1), 178, (1, 0.805, 0.601), 2.21)


def apply(s):
    if s.name in ("11", "28d"):
        bar(s)
    elif s.name == "19":
        office(s)
    elif s.name == "30b":
        river(s)


def river(s):
    rng = np.random.default_rng(309)
    bark = material("Bark", (0.039, 0.023, 0.028))
    snow = material("Drift", (0.72, 0.817, 0.98), 0.77)
    iron = material("Iron", (0.019, 0.022, 0.033), 0.27)
    amber = lit("Washi", (1, 0.445, 0.086), 6)
    ice = lit("Silver", (0.466, 0.725, 1), 2.75)

    # Flat spreading forks, with a mantle on the upper surface.
    def limb(start, dx, dz, width, level):
        end = start + [dx, rng.uniform(-0.22, 0.22), dz]
        mid = (start + end) * 0.5 + [rng.uniform(-0.126, 0.126), 0, rng.uniform(-0.141, 0.106)]
        p = spline([start, mid, end], 8)
        r = width * np.linspace(1, 0.56, 8)
        tube("Cherry", None, p, r, bark, False, 8, 0)
        if abs(dx) > 0.25:
            tube("Snow", None, p + [0, 0, width * 0.64], r * 0.86, snow, False, 7, 0)
        if level:
            for sign in (-1, 1):
                limb(
                    end,
                    dx * 0.58 + sign * rng.uniform(0.27, 0.81),
                    dz * 0.42 + rng.uniform(-0.13, 0.3),
                    width * 0.56,
                    level - 1,
                )

    for x in (-4.42, 1.16, 6.14):
        root = np.array([x, 1.42, 0.0])
        fork = root + [-0.17, 0, 1.647]
        tube(
            "Cherry",
            None,
            spline([root, root + [0.034, 0.016, 0.59], fork, fork + [0.21, 0, 1.463]], 16),
            np.linspace(0.185, 0.062, 16),
            bark,
            False,
            12,
            0,
        )
        for side in (-1, 1):
            for k in range(2):
                limb(
                    fork + [0.046 * k, 0, k * 0.38],
                    side * rng.uniform(0.56, 1.22),
                    rng.uniform(0.36, 0.92),
                    0.084,
                    3,
                )
        ball("Drift", None, root, (0.52, 0.39, 0.24), snow, 22)
    panels("Snow on rail", snow, [(0, 1.9, 0.966, 23, 0.087, 0.065)], 0.024)
    for i in range(-7, 8):
        x = i * 1.4
        ball("Snow cap", None, (x, 1.9, 0.997), (0.086, 0.081, 0.049), snow, 14)
        if i % 3:
            continue
        panels("Washi lantern", amber, [(x, 1.9, 1.153, 0.132, 0.132, 0.23)], 0.008)
        panels(
            "Lantern frame",
            iron,
            [
                (x + a, 1.9 + b, 1.15, 0.014, 0.014, 0.24)
                for a in (-0.066, 0.066)
                for b in (-0.066, 0.066)
            ]
            + [(x, 1.9, z, 0.194, 0.194, 0.036) for z in (1.025, 1.28)],
            0.004,
        )
        ball("Snow cap", None, (x, 1.9, 1.31), (0.147, 0.143, 0.071), snow, 16)
        soft((x, 1.75, 1.104), (x, 1, 0.1), 12, (1, 0.451, 0.115), 0.25)
    for x in (-2.0, 4.0):
        soft((x, 1.31, 2.17), (x - 0.65, 0, 1.36), 91, (1, 0.478, 0.192), 0.47)
    # The observation decks and braced silhouette are built at model scale.
    beacon = lit("Beacon", (1, 0.168, 0.025), 3.52)
    cx = 4.68
    for side in (-1, 1):
        p = [
            (cx + side * w, 10.38, z)
            for w, z in zip((0.75, 0.414, 0.239, 0.142, 0.064), (0, 1.32, 2.24, 3.44, 4.69))
        ]
        tube("Truss", None, p, [0.085, 0.065, 0.049, 0.042, 0.03], beacon, False, 7, 0)
        for a, b in zip(p, p[1:]):
            tube("Braces", None, [a, (2 * cx - b[0], b[1], b[2])], 0.025, amber, False, 6, 0)
    panels(
        "Deck", amber, [(cx, 10.39, 2.32, 0.728, 0.63, 0.221), (cx, 10.39, 3.81, 0.372, 0.4, 0.154)]
    )
    panels("Antenna", beacon, [(cx, 10.39, 4.736, 0.08, 0.08, 1.58)])
    for j, mat in enumerate([amber, ice]):
        boxes = []
        for x in np.arange(-12 + j * 0.55, 12, 1.21):
            for z in rng.uniform(0.19, 2.6, 6):
                boxes.append((x, 11.39, z, 0.071, 0.015, 0.071))
            for y in rng.uniform(2.16, 10.98, 18):
                boxes.append(
                    (x + rng.normal(0, 0.081), y, -0.207, rng.uniform(0.035, 0.24), 0.015, 0.004)
                )
        panels("Light trails", mat, boxes)
