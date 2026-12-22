"""Yokocho. One wet street seen four times between the first light and closing."""

from stage import *
import horizon


class Alley:
    def __init__(self, shot):
        self.shot = shot
        self.s, self.cam = setup(shot, (0.152, 0.21, 0.43), -0.406)
        self.s["glow"] = 1.56
        self.rng = np.random.default_rng(7877)
        self.b, self.p, self.e = Parts(), Parts(), Parts()
        self.blue = mat("Indigo noren", "152648", 0.61, 0.32, sheen=0.29)
        self.seal = mat("Cotton embroidery", "ffe9bf", 0.47, 0.24, emit=0.46)
        self.redseal = mat("Seal", "d74229", 0.47, emit=0.44)
        self.pole = mat("Lamp hardware", "1c1926", 0.29, 0.45, metal=0.42)
        self.brass = mat("Gilded rim", "b77a45", 0.267, 0.41, metal=0.58)
        self.beam = wood("Cedar", "231521", "6d3b2b", (4, 2, 56))
        self.rail = wood("Cypress", "44201d", "954425", (2, 6, 61))
        self.wall = mat("Earthen wall", "78625a", 0.79)
        self.tile = surface("Roof slate", "202134", 0.34, 0.21)
        self.ribs = mat("Bamboo", "5e2118", 0.36, 0.35, emit=0.54)
        self.glaze = mat("Ceramic blue", "364356", 0.14, 0.39, coat=0.34)
        self.flower = mat("Camellia red", "ec5540", 0.45)
        self.leaf = mat("Camellia leaves", "294836", 0.37, 0.39, coat=0.2)
        self.ice = mat("Fresh powder", "c5d4ee", 0.75, 0.19)
        self.glass = [
            lit("Rice paper " + str(i), c, v)
            for i, (c, v) in enumerate(
                (
                    ("ffaf5e", 1.032),
                    ("ffad5a", 1.443),
                    ("ffda99", 1.8),
                    ("ffc684", 1.23),
                    ("28365b", 0.52),
                    ("36527f", 0.52),
                    ("f49051", 0.85),
                )
            )
        ]
        self.silk = [
            lit("Lantern silk", c, v)
            for c, v in [("ff4517", 2.33), ("ffbb59", 3.5), ("e92712", 2.27)]
        ]
        self.hero = mat("First light", "ba210b", 0.44, 0.28, emit=4.0)
        shader = self.hero.node_tree.nodes["Principled BSDF"]
        setv(shader, Emission_Color=(1.0, 0.064, 0.012, 1))
        tex = self.hero.node_tree.nodes.new("ShaderNodeTexCoord")
        sep = self.hero.node_tree.nodes.new("ShaderNodeSeparateXYZ")
        ramp = self.hero.node_tree.nodes.new("ShaderNodeValToRGB")
        self.hero.node_tree.links.new(tex.outputs["Generated"], sep.inputs[0])
        self.hero.node_tree.links.new(sep.outputs[2], ramp.inputs[0])
        rr = ramp.color_ramp
        rr.elements[0].color = (0.58, 0.009, 0.002, 1)
        rr.elements[1].color = (0.62, 0.016, 0.005, 1)
        rr.elements.new(0.46).color = (1, 0.106, 0.005, 1)
        edge = self.hero.node_tree.nodes.new("ShaderNodeLayerWeight")
        mixnode = self.hero.node_tree.nodes.new("ShaderNodeMixRGB")
        mixnode.inputs[2].default_value = (0.217, 0.006, 0.0009, 1)
        self.hero.node_tree.links.new(edge.outputs["Facing"], mixnode.inputs[0])
        self.hero.node_tree.links.new(ramp.outputs[0], mixnode.inputs[1])
        self.hero.node_tree.links.new(mixnode.outputs[0], shader.inputs["Emission Color"])
        self.sparks = lit("Filaments", "ffd089", 13)
        self.right = mat("Lacquer lettering", "23111c", 0.62, 0.21)
        self.lamps = []
        self.noren = []
        self.entrance = []
        self.sliders = []
        self.snowy = shot not in ("01", "02")
        self.build_street()
        for side in (1, -1):
            for i in range(-2, 7):
                if i < 0 and shot not in ("30c", "14") and side == 1 and i < -1:
                    continue
                self.shop(side, i)
        self.b.bake("Machiya", flat=True)
        self.e.bake("Joinery", edge=0.006)
        self.p.bake("Street furniture")
        self.flurry = snow(758, [(-3, -8, 0.03), (3, 24, 9.5)], 6990, 0.87) if self.snowy else None
        horizon.sky(True)
        horizon.street((0, 39, -3), 0, 0, 55, 4, True, 15)
        horizon.street((0, 55, -4), 0, 0, 69, 6, True, 32)
        lamp(self.s, "Last blue", (-0.3, 1, 9), (0.1, 2, 0), 720, (5, 19), (0.21, 0.382, 1))
        lamp(self.s, "Evening", (-0.4, -3, 4.84), (2.67, 1, 1.83), 82, (3.2, 4.8), (0.48, 0.61, 1))
        lamp(self.s, "Street mist", (0.2, 18, 4.5), (0, 13, 1), 211, (4, 7), (0.21, 0.346, 1))
        horizon.tower((3.34, 67.78, -1.38), 24.42, True)
        self.first = dot(self.s, "Lantern wash", (1.65, -1.06, 1.83), 61, 0.32, (1, 0.217, 0.044))
        self.s.cycles.max_bounces = 4
        self.s.cycles.diffuse_bounces = 1
        self.s.cycles.glossy_bounces = 2

    def build_street(self):
        b, p, e, r = self.b, self.p, self.e, self.rng
        slate = [
            surface("Wet paving", c, 0.22, 0.22, 0.19, 5.6, 0.0026, 0.62, 0.16)
            for c in ("32354a", "434150", "3f4255", "242b3c", "272e41")
        ]
        b.box(self.tile, (0, 10, -0.102), (8, 64, 0.08))
        for j in range(-30, 83):
            y = j * 0.39
            for i in range(-5, 6):
                x = (i + (j % 2) * 0.5) * 0.637
                e.box(
                    r.choice(slate),
                    (x, y, -0.030 + r.uniform(-0.003, 0.003)),
                    (0.633, 0.386, 0.061),
                )
            for k in (-1, 1):
                if j % 2 == 0:
                    e.box(self.wall, (k * 2.23, y, 0.048), (0.23, 0.767, 0.115))
                    if self.snowy:
                        p.oval(
                            self.ice,
                            (k * r.uniform(2.15, 2.44), y, 0.108),
                            (r.uniform(0.087, 0.32), r.uniform(0.34, 0.78), r.uniform(0.02, 0.086)),
                            10,
                            6,
                        )
                for t in range(8):
                    b.box(self.pole, (k * 2.017, y + 0.049 * t - 0.18, 0.009), (0.155, 0.031, 0.02))
        for x, y in ((-1.89, 1.88), (1.87, 7.5), (-1.9, 13.1), (1.9, 19.2)):
            p.rod(self.pole, (x, y, 0.065), (x, y, 9.5), 0.086, 13)
            for z in [5.2, 5.46, 6.88, 7.071, 7.45, 8.56]:
                p.rod(self.pole, (x - 0.56, y, z), (x + 0.56, y, z), 0.043)
                for sign in (-1, 1):
                    p.lathe(
                        self.glaze,
                        [(0, 0.052), (0.03, 0.064), (0.065, 0.032), (0.128, 0.056), (0.14, 0.047)],
                        (x + 0.51 * sign, y, z),
                        10,
                    )
        for j in range(13):
            y = np.linspace(-12, 34, 60)
            z = r.uniform(5.9, 9.4) + 0.65 * np.cos(y * 0.61 + j % 2)
            p.cord(
                self.pole,
                vec((-1 if j % 2 else 1) * (1.54 + j * 0.05) + 0.14 * np.sin(y * 0.3), y, z),
                0.012,
                5,
            )
        for j in range(8):
            x = np.linspace(-3, 3, 18)
            p.cord(
                self.pole,
                vec(x, 5.35 + j * 0.59 + x * 0.45, 5.08 + j * 0.252 + 0.092 * x * x),
                0.012,
                5,
            )
        # The cross street is lower than the railway and catches moving taxi lights.
        b.box(self.tile, (0, 36.67, 0.73), (11, 0.58, 1.56))
        b.box(self.tile, (0, 35, -0.061), (12, 7, 0.12))
        for x in (-2.7, -1.68, 1.17, 1.94, 2.7):
            b.box(self.pole, (x, 35.914, 0.742), (0.52, 0.13, 1.58))
            b.box(self.glass[1], (x, 35.841, 0.85), (0.413, 0.022, 1.03))
            p.rod(self.pole, (x - 0.231, 35.796, 0.86), (x + 0.231, 35.796, 0.86), 0.036)
        lamp(self.s, "Alley end", (0, 35, 1.39), (0, 28, 0), 94, (4, 2), (1, 0.48, 0.21))
        for h in (1.45, 1.8, 2.38, 4.71):
            b.box(self.pole, (0, 36.1, h), (13, 0.78, 0.17))
        b.box(self.blue, (0, 37.0, 3.72), (14, 0.65, 2.48))
        for k in range(-17, 18):
            b.box(
                self.glass[(k + 11) % len(self.glass)], (0.48 * k, 36.52, 3.46), (0.386, 0.27, 1.26)
            )
            p.rod(self.pole, (0.23 * k, 35.67, 1.51), (0.23 * k, 35.67, 2.33), 0.033, 6)
            p.oval(self.sparks, (0.27 * k, 35.5, 1.53), (0.044, 0.044, 0.044), 7, 4)
        b.box(self.beam, (0, 35.67, 4.25), (14, 1, 0.39), xr(0.33))
        for k in range(-4, 5):
            p.rod(self.pole, (1.3 * k, 35.76, 2.24), (1.3 * k, 35.76, 4.7), 0.079)
            p.oval(self.silk[k % 3], (1.3 * k - 0.376, 35.37, 3.71), (0.138, 0.128, 0.219), 12, 6)
        for j in (2, 9, 16, 22, 28):
            x = np.linspace(-2.78, 2.78, 47)
            path = vec(x, j + x * 0.29, 3.29 + 0.081 * x * x + j * 0.019)
            p.cord(self.pole, path, 0.009, 5)
            for k, q in enumerate(path[3::4]):
                p.rod(self.pole, q, q - (0, 0, 0.063), 0.012, 6)
                p.oval(self.sparks, q - (0, 0, 0.086), (0.026, 0.026, 0.037), 8, 5)

    def shop(self, side, i):
        b, p, e, r = self.b, self.p, self.e, self.rng
        focus = side == 1 and i == 0
        ang = -side * pi / 2
        rot = zr(ang)
        base = np.array((2.70 * side, 5.47 * i + (0.37 if side == -1 else 0), 0.0))

        def world(pt):
            return base + rot @ pt

        for group in (b, p, e):
            group.local(base, rot)
        entry = focus and self.shot in ("02", "30a")
        if entry:
            b.box(self.wall, (0, 1.17, 4.112), (5.46, 2.128, 3.416))
            for sign in (-1, 1):
                b.box(self.wall, (1.93 * sign, 1.422, 1.17), (1.59, 2.03, 2.39))
                b.box(self.beam, (1.82 * sign, 0.052, 0.385), (1.816, 0.112, 0.778))
                door = blank("Shoji | rail", loc=base)
                self.sliders.append((door, sign))
                q = Parts().local((0, 0, 0), rot)
                x = 0.448 * sign
                q.box(self.glass[1], (x, 0.041, 0.995), (0.896, 0.021, 2.49))
                for j in range(6):
                    q.box(
                        self.beam, (x + 0.896 * (j / 5 - 0.5), -0.014, 1.177), (0.031, 0.053, 2.23)
                    )
                for j in range(8):
                    q.box(self.rail, (x, -0.04, 0.222 + 0.291 * j), (0.895, 0.046, 0.029))
                q.box(self.beam, (sign * 0.023, -0.065, 1.161), (0.048, 0.103, 2.099))
                q.bake("Sliding shoji", door, edge=0.004)
            b.box(self.beam, (0, 2.82, 0.089), (7.0, 5.66, 0.24))
            b.box(self.wall, (0, 5.46, 1.334), (10.0, 0.131, 4.74))
            for h in [0.87, 1.24, 1.61, 1.98, 2.35]:
                b.box(self.beam, (0, 4.89, h), (7.0, 0.37, 0.055))
                for k in range(-12, 13):
                    x = k * 0.193
                    p.lathe(
                        [self.glaze, self.rail, self.leaf][k % 3],
                        [(0, 0.066), (0.16, 0.061), (0.199, 0.027), (0.28, 0.024)],
                        (x, 4.73, h + 0.03),
                        10,
                    )
                    p.lathe(self.seal, [(0.055, 0.066), (0.126, 0.064)], (x, 4.73, h + 0.03), 10)
            for j in range(-7, 8):
                p.rod(
                    self.pole, (j * 0.3, 3.71, 2.74), (j * 0.3, 3.71, 2.09 + 0.1 * sin(j)), 0.009, 5
                )
                p.oval(self.sparks, (j * 0.3, 3.71, 2.061 + 0.1 * sin(j)), (0.045, 0.045, 0.056))
            lamp(
                self.s,
                "Bar glow",
                world([0, 2.4, 2.53]),
                world([0, 5.31, 1.44]),
                235,
                2.1,
                (1, 0.41, 0.082),
            )
            lamp(
                self.s,
                "Gathering",
                world([0, 1.53, 2.05]),
                world([0, -0.9, 1.34]),
                92,
                1.27,
                (1, 0.55, 0.27),
            )
        else:
            b.box(self.wall, (0, 1.17, 2.91), (5.46, 2.128, 5.82))
            b.box(self.beam, (0, 0.052, 0.385), (5.46, 0.112, 0.778))
        for x in (-2.67, -0.95, 0.95, 2.67):
            e.box(self.beam, (x, -0.094, 2.673), (0.136, 0.198, 5.34))
        for z in (0.203, 0.724, 2.31, 2.59, 3.01, 4.95, 5.22, 5.64):
            if entry and z < 2.3:
                continue
            b.box(self.rail if z < 2.3 else self.beam, (0, -0.038, z), (5.46, 0.192, 0.136))
        for z, h in ((2.77, 0.693), (5.64, 0.521)):
            b.box(self.tile, (0, -h * 0.49, z), (5.45, h + 0.12, 0.075), xr(0.21))
            b.box(self.beam, (0, -h, z - h * 0.115), (5.46, 0.079, 0.128))
            if self.snowy:
                b.box(self.ice, (0, -h * 0.49, z + 0.073), (5.45, h + 0.12, 0.085), xr(0.21))
            for j in range(-16, 17):
                x = j * 0.165
                p.rod(self.tile, (x, 0.036, z + 0.131), (x, -h - 0.06, z - 0.012), 0.066, 8)
                if self.snowy:
                    p.rod(self.ice, (x, 0.036, z + 0.173), (x, -h - 0.052, z + 0.039), 0.067, 8)
        for g, (x, width) in enumerate(((-1.81, 1.61), (0, 1.74), (1.81, 1.61))):
            c = r.integers(4)
            for up in [0, 1]:
                if entry and g == 1 and not up:
                    continue
                lo, hi = (3.36, 4.87) if up else (0.77, 2.255)
                if g == 1 and not up:
                    lo = 0.22
                h = hi - lo
                finish = self.glass[r.integers(3, 7)] if up else self.glass[c]
                b.box(finish, (x, 0.041, lo + h / 2), (width, 0.012, h))
                for j in range(10):
                    b.box(
                        self.beam,
                        (x + width * (j / 9 - 0.5), -0.024, lo + h / 2),
                        (0.023, 0.053, h),
                    )
                for j in range(7):
                    b.box(self.rail, (x, -0.044, lo + j * h / 6), (width, 0.042, 0.027))
                if g == 1 and not up:
                    e.box(self.beam, (x, -0.085, lo + h / 2), (0.059, 0.121, h))
                if up:
                    for k in range(15):
                        b.box(self.beam, (x + (k - 7) * 0.114, -0.39, 3.41), (0.032, 0.042, 0.74))
                    b.box(self.beam, (x, -0.39, 3.82), (width + 0.13, 0.059, 0.076))
            if g != 1:
                for j in range(11):
                    b.box(self.rail, (x + (j - 5) * 0.144, -0.034, 0.449), (0.131, 0.05, 0.477))
        e.box(self.beam, (0, -0.29, 0.129), (5.45, 0.57, 0.163))
        p.rod(self.brass, (-1.19, -0.384, 2.35), (1.19, -0.384, 2.35), 0.027, 9)
        if focus or (i < 2 and i >= -1):
            for j in range(5):
                o = blank("Noren | breeze", loc=world(((j - 2) * 0.389, -0.393, 2.35)))
                o.rotation_euler.z = ang
                self.noren.append((o, j))
                if entry:
                    self.entrance.append(o)
                u = np.linspace(-0.191, 0.191, 31)[None]
                v = np.linspace(-0.619, 0, 12)[:, None]
                coords = vec(
                    u,
                    0.021 * np.sin(u * 21 + j) + 0.013 * np.sin(33 * u - j * 2 + v * 6),
                    v + 0.009 * np.cos(u * 13 + j),
                )
                cloth = geom("Indigo cotton", coords, grid(12, 31, False), self.blue, o)
                thick(cloth, 0.002)
                if focus:
                    geom(
                        "Ivory band",
                        np.stack([coords[1] + d * (coords[2] - coords[1]) for d in (0, 0.19)])
                        - (0, 0.0031, 0),
                        grid(2, 31, False),
                        self.seal,
                        o,
                    )
                    if j in [0, 4]:
                        crest = Parts()
                        for radius in (0.105, 0.091):
                            t = np.linspace(0, tau, 50)
                            crest.cord(
                                self.seal,
                                vec(radius * np.cos(t), -0.037, -0.303 + radius * np.sin(t)),
                                0.004,
                                6,
                                axis=(0, 1, 0),
                            )
                        for k in range(5):
                            x, z = 0.043 * cos(tau * k / 5), 0.043 * sin(tau * k / 5)
                            crest.oval(
                                self.seal, (x, -0.037, z - 0.303), (0.023, 0.004, 0.023), 10, 6
                            )
                        crest.bake("Plum badge", o)
                    else:
                        label(
                            "居酒屋"[j - 1],
                            self.seal,
                            (0, -0.039, -0.304),
                            0.533,
                            parent=o,
                            serif=True,
                        )
        else:
            b.box(self.blue, (0, -0.396, 2.057), (2, 0.031, 0.61))
        if focus or (i >= 0 and i < 4):
            e.box(self.beam, (0, -0.17, 2.94), (2.027, 0.115, 0.43))
            label(
                ("乾 杯" if focus else r.choice(["ゆ き", "串 焼", "和 食", "そ ば", "小 町"])),
                self.seal,
                world([0, -0.234, 2.94]),
                0.624,
                ang,
                serif=True,
            )
            e.box(self.redseal, (0.824, -0.232, 2.918), (0.131, 0.011, 0.133))
        if not focus:
            words = r.choice(["酒処", "小料理", "拉麺", "魚菜", "寿司", "串焼", "焼鳥"])
            x = 1.82 * r.choice([-1, 1])
            for z in (3.51, 3.29):
                p.rod(self.pole, (x, 0, z), (x, -1.01, z), 0.031)
            b.box(self.pole, (x, -1.075, 3.0), (0.162, 0.546, 1.43))
            b.box(r.choice(self.glass[:4]), (x + 0.088 * side, -1.075, 3.0), (0.024, 0.511, 1.374))
            if i >= -2:
                label(
                    words,
                    self.right,
                    world([x + 0.112 * side, -1.075, 3.0]),
                    0.69,
                    0,
                    vertical=True,
                    serif=True,
                    spacing=0.492,
                )
                for h in (-0.637, 0.637):
                    b.box(self.redseal, (x + 0.104 * side, -1.075, 3.0 + h), (0.016, 0.513, 0.036))
        for k in (-1, 1):
            hero = focus and k == 1
            x = k * (1.186 if focus else r.uniform(1.03, 2.33))
            size = (1.16 if hero else 0.87) if focus else r.uniform(0.65, 0.952)
            z = 1.924 if focus else r.uniform(1.87, 2.18)
            c = world([x, -0.735, z])
            p.rod(self.pole, (x, 0.001, 2.447), (x, -0.792, 2.447), 0.018)
            p.rod(self.pole, (x, -0.735, z + 0.276 * size), (x, -0.735, 2.457), 0.012)
            skin = self.hero if hero else r.choice(self.silk)
            root = blank("Chochin", loc=c)
            self.lamps.append((root, r.uniform(0, tau), size))
            q = Parts()
            n = 88 if focus else 24
            u = np.linspace(-1.0, 1.0, 111 if focus else 25)
            radii = size * 0.175 * np.sqrt(1.0 - 0.742 * u**4) * (1.0 + 0.009 * np.cos(u * 25 * pi))
            q.lathe(skin, list(zip(u * 0.242 * size, radii)), n=n)
            for h in (-1, 1):
                q.lathe(
                    self.pole,
                    [
                        (h * size * 0.244 - 0.019 * size, 0.111 * size),
                        (h * size * 0.244 + 0.019 * size, 0.111 * size),
                    ],
                    n=n,
                )
                q.ring(self.brass, (0, 0, h * 0.246 * size), 0.111 * size, 0.0037 * size, n, 5)
            for a in np.linspace(-0.935, 0.935, 25 if focus else 13):
                q.ring(
                    self.ribs,
                    (0, 0, size * a * 0.242),
                    size * 0.175 * sqrt(1.0 - 0.742 * a**4),
                    0.00182 * size,
                    max(16, n // 2),
                    4,
                )
            for o in q.bake("Silk lantern", root):
                o.visible_shadow = False
            if hero:
                ink = label(
                    "乾杯",
                    self.right,
                    (0, 0, 0),
                    0.335,
                    0,
                    parent=root,
                    vertical=True,
                    serif=True,
                    spacing=0.477,
                )
                bpy.context.view_layer.update()
                mesh = bpy.data.meshes.new_from_object(
                    ink.evaluated_get(bpy.context.evaluated_depsgraph_get())
                )
                pin = bpy.data.objects.new("Curved sumi ink", mesh)
                self.s.collection.objects.link(pin)
                pin.parent = root
                pin.rotation_euler.z = -0.584
                for v in mesh.vertices:
                    x, h, _ = v.co
                    theta = x / 0.208
                    rr = 0.209 * sqrt(max(0.1, 1.0 - 0.742 * (h / 0.282) ** 4))
                    v.co = (rr * sin(theta), -rr * cos(theta), h)
                bpy.data.objects.remove(ink, do_unlink=True)
        if i >= -1 and i < 4:
            lamp(
                self.s,
                "Paper light",
                world([0, -0.273, 1.533]),
                world([0, -3, 0.03]),
                81 if focus else 48,
                (3.97, 1.45),
                (1, 0.396, 0.118),
            )
            if focus:
                lamp(
                    self.s,
                    "Awning",
                    world([0, -1.294, 2.223]),
                    world([0, -0.13, 1.97]),
                    24,
                    1.35,
                    (1, 0.692, 0.386),
                )
        if abs(i) < 3:
            for k in (-1, 1):
                x = k * 2.21
                p.lathe(
                    self.glaze,
                    [(0.205, 0.146), (0.443, 0.193), (0.465, 0.211), (0.49, 0.208)],
                    (x, -0.418, 0),
                    22,
                )
                for _ in range(39):
                    c = (
                        x + r.normal() * 0.104,
                        -0.432 + r.normal() * 0.096,
                        0.51 + r.uniform(0.014, 0.28),
                    )
                    p.oval(
                        self.flower if r.random() < 0.147 else self.leaf,
                        c,
                        (0.063, 0.058, 0.037),
                        8,
                        5,
                        rot=xr(r.random() * 3),
                    )
        if focus:
            e.box(self.beam, (1.69, -0.48, 0.591), (0.642, 0.12, 0.772), xr(-0.14))
            e.box(self.wall, (1.69, -0.548, 0.591), (0.57, 0.021, 0.691), xr(-0.14))
            for j, w in enumerate(["生ビール", "おでん", "本日"]):
                label(
                    w,
                    self.right,
                    world([1.51 + 0.179 * j, -0.628, 0.59]),
                    0.248,
                    ang,
                    vertical=True,
                    serif=True,
                    spacing=0.51,
                )

    def goto(self, i, u):
        s = self.s
        sec = (i - 1) / 25.0
        s.frame_set(i)
        if self.flurry:
            self.flurry(sec)
        for o, phase, size in self.lamps:
            a = 0.043 * sin(sec * 1.94 + phase) + 0.023 * cos(sec * 3.03 + phase)
            o.rotation_euler = (a, -a * 0.48, 0.08 * sin(phase + sec))
            o.delta_location.y = a * size * 0.273
            o.delta_location.x = a * size * 0.135
        for o, j in self.noren:
            o.rotation_euler.x = (
                -0.079 + 0.073 * sin(3.01 * sec + j * 0.76) + 0.032 * sin(sec * 4.48 + j)
            )
        t = 0.53 * ease(u) + 0.47 * u
        on = 1.0
        if self.shot == "01":
            on = (
                0.057
                + 0.943 * ease(u, 0.261, 0.377)
                - 0.4 * (ease(u, 0.31, 0.32) - ease(u, 0.32, 0.35))
            )
            if i < 153:
                a = (i - 1) / 151.0
                c = lerp((-0.827, -9.49, 1.039), (-0.274, -4.72, 1.633), a)
                p = lerp((0.136, 3.0, 2.083), (1.905, -0.49, 1.908), ease(a))
                point_camera(
                    self.cam,
                    c,
                    p,
                    30.0 + 5 * a,
                    2.31,
                    lerp((0.41, -4, 1.82), (1.974, -1.18, 1.93), ease(a, 0.1, 0.85)),
                )
            else:
                a = (i - 153) / 90.0
                c = lerp((1.215, -2.59, 1.769), (0.238, -1.359, 1.598), a)
                p = lerp((1.884, -1.104, 1.916), (2.252, -0.312, 1.845), ease(a))
                focus = lerp((1.91, -1.31, 1.925), (2.26, -0.19, 1.969), ease(a, 0.44, 0.86))
                point_camera(self.cam, c, p, 42 - 4 * a, 2.3, focus)
        elif self.shot == "14":
            c = lerp((0.42, -6.62, 0.26), (-0.33, -3.81, 1.27), t)
            p = lerp((-0.18, 2, 0.73), (-0.04, 5.1, 3.2), t)
            point_camera(
                self.cam,
                c,
                p,
                33 + t * 6,
                4.0,
                lerp((0, -4, 0.08), (0, 7, 2.37), ease(u, 0.037, 0.78)),
            )
        elif self.shot == "29b":
            point_camera(
                self.cam,
                lerp((-0.667, -1.09, 1.338), (-1.36, -2.778, 1.606), t),
                (2.256, -0.04, 1.415),
                33.0,
                4.0,
            )
        elif self.shot == "30c":
            point_camera(
                self.cam,
                lerp((-0.438, -5.103, 1.78), (0.157, -10.764, 2.32), t),
                (0, 7.735, 1.985),
                31.0 - t * 5,
                5.0,
                (0, 1.38, 1.959),
            )
            self.cam.data.clip_start = 0.812
            on = 1.0 - 0.966 * ease(u, 0.53, 0.67)
        self.first.energy = 66.0 * on
        em(self.hero, 3.7 * on)
