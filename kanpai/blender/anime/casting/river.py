"""Sumida promenade, in metres. Background, reflections, ice and falling snow
are all in camera space via the same physical lens as the character.
"""

from math import sin, cos, pi
import numpy as np
from scenery import Parts, material, vec, col, grid, unit, smooth, excise, luminous, label, zr, setv
from shapes import geom, gauss
from deform import world
from horizon import sky, street, tower
from studio import lamp


def quiet(m):
    m.cycles.emission_sampling = "NONE"
    return m


def embankment():
    sky(True)
    tower((15.48, 27.4, 0.212), 8.298, True)
    for j, (y, w, x, h) in enumerate(
        [
            (14.2, 0.673, 0.0, -0.05),
            (16.93, 1.16, 0.34, -0.1),
            (21.4, 1.402, -0.44, -0.122),
            (30.0, 2.227, 0.18, -0.14),
            (40.0, 2.743, 0.124, -0.173),
        ]
    ):
        street([x, y, 0], h, 0.012 * (j % 2), 153.0, w, True, 177 + j)
    # Street on the opposite bank. The bridge deck sits on piles over the
    # weir. Alternating lamps reflect directly in the moving water.
    b = Parts()
    shade = quiet(luminous("Canal stone", "0f1b35", 0.44))
    cap = quiet(luminous("Stone ledge", "465784", 0.812))
    rope = quiet(luminous("Festive light", "ff9d48", 2.86))
    point = quiet(luminous("Lanterns on far bank", "ffffff", 17.8, True))
    sign = quiet(luminous("Lift core", "ffe197", 3.17))
    b.box(shade, [0, 13.24, -0.098], [160.0, 1.427, 0.668])
    b.box(cap, [0, 12.47, 0.214], [160.0, 0.073, 0.0174])
    b.box(rope, [0, 12.312, 0.246], [160.0, 0.0147, 0.0197])
    rng = np.random.default_rng(263)
    for j in range(-108, 109):
        x = 0.711 * j
        h = rng.uniform(0.284, 0.467)
        color = col(rng.choice(["ffd38c", "ffaa47", "ffbf6f", "ffd698", "fff1d3", "bad6ff"]))
        b.rod(shade, [x, 12.382, 0.24], [x, 12.382, h], 0.0114, 5)
        b.oval(point, [x, 12.382, h], [0.031, 0.031, 0.043], 6, 4, color=color)
        if j % 4 == 1:
            b.box(cap, [x, 12.39, -0.068], [0.123, 0.164, 0.617])
            b.box(sign, [x, 12.26, 0.097], [0.043, 0.094, 0.161])
    for x0 in [-27, 32]:
        for j in range(4):
            x = x0 + 3.74 * j
            b.box(cap, [x, 11.4, 0.726], [3.74, 0.407, 0.124])
            b.box(rope, [x, 11.14, 0.776], [3.74, 0.047, 0.033])
            for s in (-1, 1):
                b.box(shade, [x + s * 1.819, 11.4, 0.2], [0.114, 0.383, 1.0])
            alpha = np.linspace(0.0, pi, 29)
            curve = vec(x + 1.847 * np.cos(alpha), 11.178, 0.733 * np.sin(alpha) - 0.142)
            b.cord(cap, curve, 0.086, 8, axis=(0, 1, 0))
            b.cord(rope, curve + [0, -0.082, 0.008], 0.026, 6, axis=(0, 1, 0))
    for o in b.bake("Kachidoki", flat=True):
        o.visible_diffuse = o.visible_shadow = False
    water = material("Sumida | ink", "122653", 0.101, 0.736, metal=0.183, coat=0.366)
    # Smooth inclined bands make the windows read as genuinely broken
    # specular streaks. Directional travelling waves cycle independently.
    x = np.r_[
        np.linspace(-94, -16, 48, endpoint=False),
        np.linspace(-16, 37, 633, endpoint=False),
        np.linspace(37, 95, 51),
    ][None]
    y = np.linspace(1.964, 13.0, 183)[:, None]
    a = 12.83 * y + 1.6 * x + 0.59 * np.sin(x * 1.68 + y * 2.87)
    d = 31.144 * y - 2.73 * x + 0.57 * np.cos(x * 4.0 + y * 0.768)
    z = -0.238 + 0.00496 * np.sin(7.359 * y - 2.35 * x) + 0.00163 * np.cos(x * 4.0 + y * 14.9)

    def ripple(t):
        return vec(x, y, z + 0.0047 * np.sin(a - t * 3.1) + 0.00193 * np.cos(d + 4.16 * t))

    ob = geom("River current", ripple(0.0), grid(len(y), x.size, False), water, recalc=False)
    ob.shape_key_add(name="Surface", from_mix=False)
    for i, delta in enumerate([0.5 * pi, pi, 1.5 * pi], 1):
        A = ob.shape_key_add(name="Glint " + str(i), from_mix=False)
        q = vec(x, y, z + 0.0047 * np.sin(a - delta) + 0.00193 * np.cos(d + delta))
        A.data.foreach_set("co", q.astype("f").ravel())
        for frame in range(-39, 199, 10):
            A.value = float(((frame - 1) // 10) % 4 == i)
            A.keyframe_insert(data_path="value", frame=frame)


def contact_log(t):
    if hasattr(t, "powder_steps"):
        # Rolling feet can have ankle heights above the rest height for
        # the entire shot. Use the measured sole contacts when available.
        return [event[:5] for event in t.powder_steps]
    feet = []
    for tag in [".L", ".R"]:
        v = world(t, t.at("Foot" + tag))
        # During support the planted heel stays fixed. Detect that
        # interval on the solved bones, not the source animation.
        g = v[:, 2] - t.rest["Foot" + tag][0, 2]
        start = np.where((g < 0.00021) & np.r_[True, g[:-1] > 0.00021])[0]
        for k in start:
            head = t.world[k, :3, :3] @ t.R["Foot" + tag][k] @ [0.0, -1.0, 0.0]
            feet.append((k + 1, tag, v[k, 0], v[k, 1], np.arctan2(head[1], head[0])))
    return sorted(feet)


def print_terms(x, y, x0, y0, theta, sign):
    """Shoe coordinates and the normalised footprint contour."""
    u = (x - x0) * cos(theta) + (y - y0) * sin(theta)
    v = (-(x - x0) * sin(theta) + (y - y0) * cos(theta)) * sign
    heel = ((abs(u + 0.014) / 0.061) ** 3.45 + (abs(v - 0.006) / 0.0536) ** 3.45) ** 0.29
    ball = ((abs(u - 0.133) / 0.102) ** 2.51 + (abs(v - 0.022) / 0.071) ** 2.51) ** 0.4
    bridge = np.hypot((u - 0.048) / 0.047, (v - 0.012) / 0.037)
    b = np.minimum(np.minimum(heel, ball), bridge)
    return u, bridge, b


def track(s, t, snow):
    # A locally refined strip with the same boundary as the wide bank.
    x = np.r_[
        np.linspace(-48.0, -4.537, 44, endpoint=False),
        np.linspace(-4.537, 4.923, 1044, endpoint=False),
        np.linspace(4.923, 48, 64),
    ][None]
    y = np.r_[
        np.linspace(-9.0, -0.392, 14, endpoint=False),
        np.linspace(-0.392, 0.392, 101, endpoint=False),
        np.linspace(0.392, 2.031, 29),
    ][:, None]
    rough = 0.00548 * np.cos(y * 14.2 + 0.916 * np.sin(2.6 * x)) + 0.00431 * np.sin(5.76 * x + 1.75 * y)
    rough += 0.00143 * np.sin(33 * x + 16.73 * y) * np.sin(12.81 * y - 7.4 * x)
    near = 1.0 - smooth((abs(y) - 0.186) / 0.487)
    z = 0.0231 + (1.0 - 0.589 * near) * rough
    z += 0.0177 * gauss(y - 1.816, 0.192) * (1.0 + 0.771 * np.cos(5.41 * x))
    z += 0.0483 * gauss(y + 1.87, 0.368) * (0.773 + 0.446 * np.sin(13.34 * x))
    ground = vec(x, y, z)
    ob = geom("Fresh powder", ground, grid(len(y), x.size, False), snow, recalc=False)
    ob.shape_key_add(name="Overnight", from_mix=False)
    if t is None:
        return
    feet = contact_log(t)
    assert 10 <= len(feet) <= 15
    # Include two continuing impressions behind the opening frame.
    for j in range(2):
        _, tag, x0, y0, theta = feet[j]
        feet.append((0, tag, x0 - 1.0484, y0, theta))
    print("PLANTS", [(f, k, round(x0, 3)) for f, k, x0, _, _ in feet], flush=True)
    for i, (frame, tag, x0, y0, theta) in enumerate(feet):
        sign = 1 if tag == ".L" else -1
        key = ob.shape_key_add(name=f"Step {i+1:02d} " + tag, from_mix=False)
        start = frame - 2.14
        u, bridge, b = print_terms(x, y, x0, y0, theta, sign)
        lower = smooth((1.11 - b) / 0.24)
        empty = 0.00119 + 0.00321 * (1.0 - smooth((0.47 - bridge) / 0.443)) * gauss(u - 0.047, 0.023)
        shape = z + lower * (empty - z) + (0.0094 + 0.53 * rough) * gauss(b - 1.127, 0.091)
        if frame > 1 and hasattr(t, "powder_steps"):
            # Compress the back and front of the same print in sequence.
            # Their displacements sum to the original compacted footprint.
            toe = ob.shape_key_add(name=f"Roll {i+1:02d} " + tag, from_mix=False)
            front = smooth((u - 0.018) / 0.087)
            for part, weight in ((key, 1.0 - front), (toe, front)):
                depth = z + weight * (shape - z)
                part.data.foreach_set("co", vec(x, y, depth).astype("f").ravel())
            for tick, heel_force, toe_force in t.powder_steps[i][-1]:
                key.value, toe.value = heel_force, toe_force
                key.keyframe_insert(data_path="value", frame=tick)
                toe.keyframe_insert(data_path="value", frame=tick)
            continue
        key.data.foreach_set("co", vec(x, y, shape).astype("f").ravel())
        if frame > 1:
            for index, amount in [(start, 0.0), (start + 0.98, 0.374), (frame, 1.0)]:
                key.value = amount
                key.keyframe_insert(data_path="value", frame=index)
        else:
            key.value = 1.0
    s["Footprints"] = len(feet) - 2


def snow_surface():
    m = material("New snow", "bec8fc", 0.751, 0.161, sheen=0.241)
    tree = m.node_tree
    add = tree.nodes.new
    link = tree.links.new
    shader = tree.nodes.get("Principled BSDF")
    coord = add("ShaderNodeTexCoord")
    coord.location = (-1210, 49)
    prev = None
    for i, (scale, depth, factor) in enumerate(((8.69, 0.0084, 0.439), (216.0, 0.000471, 0.398))):
        noise = add("ShaderNodeTexNoise")
        noise.location = (-936, 80 - i * 322)
        setv(noise, Scale=scale, Detail=3.42, Roughness=0.524)
        link(coord.outputs["Object"], noise.inputs["Vector"])
        bump = add("ShaderNodeBump")
        bump.location = (-641 + 219 * i, 43 - i * 133)
        setv(bump, Distance=depth, Strength=factor)
        link(noise.outputs["Fac"], bump.inputs["Height"])
        if prev:
            link(prev, bump.inputs["Normal"])
        prev = bump.outputs[0]
    link(prev, shader.inputs["Normal"])
    return m


def cast_iron(s, snow):
    p = Parts()
    black = material("Cast iron", "19223a", 0.382, 0.348, metal=0.661, coat=0.28)
    brass = material("Weathered brass", "ad6d41", 0.306, 0.41, metal=0.692)
    wash = quiet(luminous("Amber lantern", "ffb250", 10.31))
    seam = material("Oxidised copper", "533431", 0.38, 0.246, metal=0.511)
    q = Parts()
    rust = material("Enamel railing", "19263c", 0.326, 0.317, metal=0.419)
    rng = np.random.default_rng(76)
    for x in range(-22, 36, 3):
        if x == -1:
            x = -1.516
        if x == 5:
            x = 5.41
        y = 1.435 if abs(x) < 12 else 1.341
        p.local([x, y, 0])
        p.lathe(
            black,
            [
                (0.014, 0.177),
                (0.096, 0.176),
                (0.118, 0.158),
                (0.135, 0.157),
                (0.167, 0.118),
                (0.218, 0.101),
                (0.307, 0.098),
                (0.334, 0.103),
                (0.351, 0.108),
                (0.365, 0.103),
                (0.387, 0.078),
                (0.654, 0.056),
                (0.727, 0.045),
                (2.206, 0.039),
                (2.23, 0.049),
                (2.246, 0.054),
                (2.267, 0.046),
                (2.299, 0.042),
                (2.343, 0.076),
                (2.362, 0.102),
            ],
            n=18,
        )
        for z, r in [(0.101, 0.163), (0.363, 0.103), (0.751, 0.047), (2.242, 0.049), (2.367, 0.103)]:
            p.ring(brass, [0, 0, z], r, 0.008, 16, 6)
        p.lathe(black, [(2.366, 0.077), (2.389, 0.132), (2.411, 0.132), (2.429, 0.119)], n=6)
        q.local([x, y, 0])
        q.lathe(wash, [(2.423, 0.118), (2.798, 0.186)], n=6)
        q.lathe(
            black,
            [
                (2.79, 0.199),
                (2.819, 0.204),
                (2.837, 0.21),
                (2.862, 0.234),
                (2.877, 0.221),
                (2.979, 0.061),
                (3.021, 0.034),
            ],
            n=6,
        )
        q.lathe(seam, [(2.812, 0.207), (2.826, 0.209)], n=6)
        p.lathe(
            snow, [(2.872, 0.224), (2.893, 0.229), (2.963, 0.148), (2.992, 0.103), (3.036, 0.04)], n=8
        )
        p.oval(brass, [0, 0, 3.051], [0.031, 0.031, 0.064])
        for i in range(6):
            u = i * pi / 3
            a = [cos(u) * 0.119, sin(u) * 0.119, 2.396]
            b = [cos(u) * 0.187, sin(u) * 0.187, 2.808]
            p.rod(black, a, b, 0.0111)
            p.oval(brass, b, [0.016, 0.016, 0.024], 8, 6)
        p.oval(snow, [0.0, 0.003, 0.009], [0.324, 0.295, 0.149])
        if -10 <= x <= 14:
            lamp(
                s,
                "Pool",
                (x, y - 0.176, 2.38),
                (x - 0.047, 0.341, 0.04),
                88.0,
                0.457,
                (1.0, 0.39, 0.089),
            )
    p.local()
    for u in np.arange(-31.0, 41.0, 1.36):
        c = [u, 1.867, 0.0]
        p.lathe(
            rust,
            [
                (0.003, 0.079),
                (0.063, 0.079),
                (0.091, 0.054),
                (0.18, 0.043),
                (0.205, 0.048),
                (0.216, 0.042),
                (0.89, 0.042),
                (0.93, 0.061),
                (0.98, 0.063),
                (1.005, 0.052),
            ],
            c,
            n=12,
        )
        p.ring(brass, [u, 1.867, 0.909], 0.056, 0.009, 12, 6)
        p.oval(snow, [u, 1.867, 1.009], [0.081, 0.079, 0.068])
        for i in range(3):
            dx = rng.uniform(-0.515, 0.515)
            p.oval(
                snow,
                [u + dx, 1.879, 0.017],
                rng.uniform([0.177, 0.118, 0.08], [0.56, 0.299, 0.203]),
                10,
                6,
            )
        for j in range(4):
            xj = u + 0.272 * (j + 1)
            p.rod(rust, [xj, 1.867, 0.21], [xj, 1.867, 0.861], 0.0103, 6)
            if j == 1 or j == 2:
                p.oval(brass, [xj, 1.867, 0.756], [0.017, 0.017, 0.029], 6, 5)
    for z, r in [(0.21, 0.0226), (0.61, 0.0207), (0.908, 0.041)]:
        p.rod(rust, [-31.0, 1.867, z], [42.0, 1.867, z], r, 10)
        t = np.linspace(-31, 42, 1043)
        v = vec(
            t,
            1.867 + 0.003 * np.cos(7.75 * t),
            z + 0.624 * r + 0.004 * np.sin(13.6 * t) + 0.00335 * np.sin(48.4 * t),
        )
        thickness = r * (1.27 + 0.162 * np.cos(11.84 * t) + 0.117 * np.sin(4.117 * t))
        p.cord(snow, v, thickness, 9, 0.864)
    p.bake("Gaslight")
    q.bake("Opaline glass", flat=True)


def trees(snow):
    # Pruned cherry trees. The forks sprout from points on the parent
    # limb. Their upward sides catch the snow, with thinner tips exposed.
    bark = material("Cherry bark", "2d1b24", 0.631, 0.291, bump=(112, 0.432, 0.00072))
    bud = material("Cherry bud", "563440", 0.658, 0.217)
    stems = material("Indian hawthorn", "27372c", 0.516, 0.127)
    berry = material("Winterberry", "a72b23", 0.375, 0.221, coat=0.28)
    rng = np.random.default_rng(1911)

    def do_tree(root, ang, size, detail):
        p = Parts().local(root, zr(ang))

        def branch(start, direction, length, r0, depth):
            n = 8 if depth < 3 else 5
            t = np.linspace(0, 1, n)
            rr = r0 * (1.0 - (0.31 if depth < 3 else 0.8) * t)
            rr *= 1.0 + rng.uniform(-0.086, 0.086, n)
            d = unit(direction)
            noise = rng.uniform(-0.052, 0.052, (n, 3)) * length
            noise[0] = noise[-1] = 0
            path = start + noise + length * t[:, None] * d
            path[:, 2] += 0.051 * length * t**2
            axis = [0.0, 1.0, 0.0] if abs(d[1]) < 0.92 else [1.0, 0.0, 0.0]
            count = 10 if depth < 2 else 7 if depth == 2 else 5
            p.cord(bark if depth < 3 else bud, path, rr, count, axis=axis)
            if (depth <= 2 or rng.random() < 0.522) and abs(d[2]) < 0.958:
                up = unit([0, 0, 1] - d * d[2])
                white = rr * (0.694 + 0.222 * rng.random(n)) + 0.0038
                p.cord(snow, path + up * rr[:, None] * 0.746, white, 6, 0.794, axis=axis)
            if depth == detail:
                return
            basis = unit(np.cross(d, axis))
            perp = np.cross(d, basis)
            a0 = rng.uniform(-pi, pi)
            for j in range(3 if depth < 2 else 2):
                k = -1 if j == 0 else -3 if j == 1 else -5
                phi = a0 + 0.953 * pi * j + rng.uniform(-0.21, 0.32)
                f = rng.uniform(0.271, 0.557) if j == 0 else rng.uniform(0.722, 1.23)
                orient = cos(f) * d + sin(f) * (cos(phi) * basis + sin(phi) * perp)
                orient[2] = max(-0.227, orient[2] + 0.134)
                branch(
                    path[k],
                    orient,
                    length * rng.uniform(0.48, 0.745),
                    rr[k] * (0.761 if j == 0 else 0.612),
                    depth + 1,
                )

        q = (
            np.array(
                [
                    (0.0, 0.0, 0.0),
                    (0.01, 0.018, 0.15),
                    (0.017, 0.021, 0.53),
                    (0.041, -0.009, 0.86),
                    (0.112, 0.02, 1.405),
                    (0.051, -0.038, 1.818),
                    (0.072, -0.081, 2.18),
                    (0.211, -0.154, 2.433),
                    (0.283, -0.231, 2.8),
                    (0.433, -0.242, 3.21),
                ]
            )
            * size
        )
        rr = np.array([0.23, 0.159, 0.138, 0.127, 0.122, 0.114, 0.109, 0.096, 0.077, 0.047]) * size
        p.cord(bark, q, rr, 13, axis=[1, 0, 0])
        side = q[3:] + vec(-0.382 * rr[3:], -0.904 * rr[3:], 0.036)
        r = rr[3:] * np.array([0.011, 0.124, 0.298, 0.211, 0.394, 0.36, 0.163])
        p.cord(snow, side, r, 7, axis=[1, 0, 0])
        for i in [3, 5, 6]:
            p.oval(snow, side[i], [r[i] * 1.44, r[i] * 1.33, r[i] * 1.747], 9, 6)
        for k, way, span in [
            (-1, [0.271, 0.157, 1.0], 1.0),
            (-2, [0.746, -0.349, 0.371], 1.24),
            (-3, [-0.217, -0.624, 0.828], 1.168),
            (-4, [-1.0, -0.214, 0.574], 1.23),
            (-4, [0.17, 0.54, 0.643], 0.814),
        ]:
            branch(q[k], way, size * span * rng.uniform(0.85, 1.188), rr[k] * 0.657, 0)
        for j in range(9):
            f = rng.uniform(-pi, pi)
            p.oval(
                snow,
                [0.202 * cos(f), 0.145 * sin(f), 0.05],
                rng.uniform([0.144, 0.127, 0.095], [0.419, 0.361, 0.267]),
                10,
                7,
            )
        p.bake("Sakura")

    for j, x in enumerate([-11.3, -5.681, -2.654, 3.427, 7.638, 11.4, 14.83, 18.55, 22.1, 26.1]):
        do_tree(
            [x, 1.357, 0.0], rng.uniform(-0.483, 0.43), rng.uniform(0.94, 1.16), 3 if abs(x) < 8 else 2
        )
    for x in (-16.0, -13.0, -9.0, -6.0, 6.97, 10.72, 14.31, 18.44):
        do_tree([x, -1.866, 0.0], rng.uniform(2.94, 3.28), 1.24, 2)
    p = Parts()
    for j, x in enumerate([-8.4, -5.16, -3.1, -0.2, 3.13, 4.0, 6.64, 7.3, 8.4, 9.4, 11.0, 12.0, 14.0]):
        for k in range(18):
            a = rng.uniform(-pi, pi)
            zo = rng.uniform(0.085, 0.286)
            c = [x + 0.386 * cos(a), 1.472 + 0.145 * sin(a), zo]
            r = rng.uniform(0.054, 0.173)
            p.oval(stems, c, [r * 1.23, r, r * 0.914], 9, 6)
            p.oval(snow, np.array(c) + [0, -0.021, r * 0.451], [r * 1.36, r * 1.03, r * 0.843], 10, 6)
            for j in range(2):
                q = np.array(c) + [r * 0.533 * cos(2 * j + 0.6), -r, 0.156 * r]
                p.oval(berry, q, [0.017] * 3, 6, 4)
        p.oval(snow, [x, 1.448, 0.041], [0.645, 0.427, 0.168])
    p.bake("Winterberries")


def flurry():
    rng = np.random.default_rng(27104)
    crystal = quiet(luminous("Crystal", "ffffff", 1.214, True))
    for j in range(8):
        p = Parts()
        wind = rng.uniform(-0.579, -0.21)
        speed = rng.uniform(0.394, 0.903)
        for i in range(696):
            x = rng.uniform(-11.0, 17.0)
            y = rng.uniform(-3.62, 11.61)
            z = rng.uniform(0.06, 8.2)
            if -1.1 < y < 0.68 and -3.0 < x < 6.5 and rng.random() < 0.758:
                continue
            r = rng.uniform(0.0024, 0.0115)
            if y > 3.4:
                r *= 1.38
            if y < -0.482:
                r *= 0.728
            color = np.array([0.724, 0.846, 1.0]) * rng.uniform(0.31, 1.43)
            p.oval(crystal, [x, y, z], [r * 0.812, r, r * 1.037], 5, 4, color=color)
        for o in p.bake("Snow drift"):
            o.visible_shadow = False
            for f in range(1, 165, 13):
                t = (f - 1) * 0.038667
                o.location = (
                    t * wind + 0.086 * sin(t * 3.41 + j),
                    0.032 * t + 0.116 * sin(t * 3.7 + j),
                    -speed * t + 0.067 * sin(t * 2.1 + j),
                )
                o.keyframe_insert(data_path="location", frame=f)


def river(s, company):
    old = [
        o
        for o in company.old
        if not o.parent and o.type != "CAMERA" and label(o) not in ("Walk", "Moon", "Water")
    ]
    excise(old)
    s.world.color = (0.04, 0.07, 0.17)
    for o in s.objects:
        if o.type == "LIGHT" and label(o) == "Walk":
            o.location.z = 2.438
            o.location.y = 1.235
            if abs(o.location.x + 1) < 0.01:
                o.location.x = -1.516
            if abs(o.location.x - 5) < 0.01:
                o.location.x = 5.41
    snow = snow_surface()
    lead = company.actors.get("Lead")
    track(s, lead.take if lead else None, snow)
    embankment()
    cast_iron(s, snow)
    trees(snow)
    flurry()
