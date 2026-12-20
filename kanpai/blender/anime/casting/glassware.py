"""Art-directed glass and beer in the handle coordinate frame (mm)."""

from math import pi
import numpy as np
from shapes import col, vec, smooth, gauss, material, setv, mix, grid, ball, tube, Model
from handpose import post_size, STEIN_RADIUS


def crystal(label, tint, amount, reflection):
    # Clear view paths through the thick wall, with separate reflected
    # and refracted contributions at the rim and grazing angles.
    m = material(label, tint, 0.067, 0.391, coat=0.182)
    t = m.node_tree
    bs = t.nodes.get("Principled BSDF")
    setv(bs, Transmission_Weight=0.932, IOR=1.452)
    trans = t.nodes.new("ShaderNodeBsdfTransparent")
    trans.inputs[0].default_value = (0.997, 0.999, 1.0, 1.0)
    trans.location = (-78, -442)
    fres = t.nodes.new("ShaderNodeLayerWeight")
    fres.location = (-709, 208)
    fres.inputs[0].default_value = 0.342
    grade = t.nodes.new("ShaderNodeMapRange")
    grade.location = (-418, 214)
    for j, k in enumerate([0.041, 0.701, amount, reflection], 1):
        grade.inputs[j].default_value = k
    pick = t.nodes.new("ShaderNodeMixShader")
    pick.location = (361, 36)
    out = t.nodes.get("Material Output")
    out.location = (661, 178)
    t.links.new(fres.outputs[0], grade.inputs[0])
    t.links.new(grade.outputs[0], pick.inputs[0])
    t.links.new(trans.outputs[0], pick.inputs[1])
    t.links.new(bs.outputs[0], pick.inputs[2])

    # Reflection of the brass-shaded pendant and tall panes of the bar.
    # Use the actual 3D reflection direction. Moving the mug or lens
    # draws the narrow streaks across each flute and condensation bead.
    def op(kind, x, y):
        o = t.nodes.new("ShaderNode" + kind)
        o.location = (x, y)
        return o

    link = t.links.new
    normal = op("NewGeometry", -1520, -523)
    reflection_dir = op("VectorMath", -1190, -526)
    reflection_dir.operation = "REFLECT"
    link(normal.outputs["Incoming"], reflection_dir.inputs[0])
    link(normal.outputs["Normal"], reflection_dir.inputs[1])
    # Sum an asymmetric pair of window lights with a much softer edge.
    lights = []
    for i, (az, width, power, color) in enumerate(
        [
            (-0.61, 0.061, 1.74, "fff1cb"),
            (-0.47, 0.029, 0.963, "ffdaa3"),
            (1.24, 0.126, 0.816, "ffab48"),
            (2.393, 0.084, 1.561, "ffe7ba"),
            (-2.42, 0.047, 0.734, "fff2d5"),
        ]
    ):
        y = -461 - i * 208
        dot = op("VectorMath", -932, y)
        dot.operation = "DOT_PRODUCT"
        link(reflection_dir.outputs[0], dot.inputs[0])
        dot.inputs[1].default_value = (np.cos(az), np.sin(az), 0)
        dist = op("Math", -716, y)
        dist.operation = "ABSOLUTE"
        link(dot.outputs["Value"], dist.inputs[0])
        grade = op("MapRange", -495, y)
        grade.interpolation_type = "SMOOTHERSTEP"
        for j, k in enumerate([0.017 * width, width, power * 0.813, 0.0], 1):
            grade.inputs[j].default_value = k
        link(dist.outputs[0], grade.inputs[0])
        tint = op("VectorMath", -248, y)
        tint.operation = "SCALE"
        tint.inputs[0].default_value = col(color)
        link(grade.outputs[0], tint.inputs["Scale"])
        lights.append(tint.outputs[0])
    bands = lights[0]
    for j, p in enumerate(lights[1:]):
        merge = op("VectorMath", 37 + j * 53, -631 - 184 * j)
        merge.operation = "ADD"
        link(bands, merge.inputs[0])
        link(p, merge.inputs[1])
        bands = merge.outputs[0]
    # Restrict the lighting accent to camera rays on the front wall.
    path = op("LightPath", 348, -811)
    glow = op("Emission", 584, -504)
    link(path.outputs["Is Camera Ray"], glow.inputs["Strength"])
    link(bands, glow.inputs["Color"])
    add = op("AddShader", 801, 38)
    link(pick.outputs[0], add.inputs[0])
    link(glow.outputs[0], add.inputs[1])
    out.location = (1059, 73)
    link(add.outputs[0], out.inputs[0])
    if hasattr(m.cycles, "emission_sampling"):
        m.cycles.emission_sampling = "NONE"
    return m


class Stein(Model):
    def xyz(self, q):
        return np.asarray(q) * 0.001

    def __init__(self, actor, take, tag, parent):
        super().__init__(parent, 0.001)
        self.sign = 1 if tag == ".R" else -1
        self.tag = tag
        self.rng = np.random.default_rng(625 + take.index)
        r, h, span = post_size(actor.who)
        self.x = (STEIN_RADIUS + span) * self.sign
        self.factor = STEIN_RADIUS / 67.0
        self.who = actor.who
        self.i = take.index
        self.z = max(89.0, h + 21.2)
        self.center = np.array([self.x, 0.0, 0.0]) * 0.001
        self.swell = None
        if hasattr(take, "props"):
            from slosh import solve

            self.swell = solve(take, tag, self.center, 0.051, (2 * self.z - 39.0) * 0.001)
            parent["wave_peak_mm"] = float(np.linalg.norm(self.swell, axis=-1).max() * 51.0)
        wall = crystal("Chilled glass", "fff5db", 0.033, 0.477)
        edges = crystal("Cut crystal", "ffecc8", 0.269, 0.812)
        hinge = crystal("Handle", "ffedd0", 0.247, 0.761)
        self.shape(r, h, wall, edges, hinge)
        self.liquid()
        self.spray(edges)

    def mesh(self, name, p, f, mat, colors=None, sub=0, parent=None, recalc=True):
        # Scale the vessel around its own axis. Grip and seats stay
        # full-size in post space so the fitted hand keeps its wrap.
        if name not in ("Tankard | handle", "Handle seat"):
            p = np.array(p, float, copy=True)
            axis = np.array([self.x, 0])
            p[..., :2] = axis + (p[..., :2] - axis) * self.factor
        ob = super().mesh(name, p, f, mat, colors, sub, parent, recalc)
        if self.swell is not None and name in (
            "Sunlit amber",
            "Head | pour",
            "Head | bubbles",
            "Head | meniscus",
            "Foam | collar",
            "Carbonation",
        ):
            from slosh import animated

            animated(ob, self.center, self.swell)
        return ob

    def lathe(self, name, rows, mat, cut=0.0, sub=1):
        theta = np.linspace(0, 2 * pi, 108, endpoint=False)[None]
        z, radius = np.asarray(rows).T
        faceted = np.abs(np.cos(9 * theta)) ** 1.65 - 0.487
        active = smooth((z[:, None] + self.z - 11) / 12) * smooth((46.0 - z[:, None]) / 17)
        r = radius[:, None] + cut * active * faceted
        return self.panel(
            name,
            vec(self.x + r * np.cos(theta), r * np.sin(theta), z[:, None]),
            mat,
            caps=True,
            sub=sub,
        )

    def rim(self, name, radius, height, r, mat):
        a = np.linspace(0, 2 * pi, 89)
        p = vec(self.x + radius * np.cos(a), radius * np.sin(a), height)
        self.tube(name, p, r, mat, sub=0, axis=(0, 0, 1))

    def shape(self, r, h, wall, edge, hinge):
        z = self.z
        self.lathe(
            "Tankard | foot",
            [
                (-z, 2),
                (-z, 53),
                (-z + 0.9, 62),
                (-z + 3, 65.8),
                (-z + 6, 65.8),
                (-z + 11, 64.4),
                (-z + 13, 62.4),
                (-z + 15, 58),
                (-z + 15, 4),
            ],
            edge,
        )
        self.lathe(
            "Tankard | flutes",
            [
                (-z + 8, 63),
                (-z + 13, 65),
                (-z + 19, 65.4),
                (-z + 25, 65.4),
                (-z + 34, 64.3),
                (-z + 47, 64.1),
                (-47, 64.1),
                (6, 64.6),
                (25, 64.9),
                (41, 65.6),
                (48, 65.8),
                (59, 66.5),
                (69, 66.8),
                (z - 6.0, 66.85),
                (z, 66.55),
                (z + 1.5, 65.1),
                (z + 1.5, 63.6),
                (z, 62.4),
                (z - 7, 62.5),
                (56, 62.47),
                (39, 62.36),
                (-z + 42, 59.91),
                (-z + 23, 58.69),
                (-z + 16, 57),
                (-z + 16, 3),
            ],
            wall,
            0.831,
        )
        self.rim("Rim | rolled", 65.13, z - 0.36, 2.23, edge)
        self.rim("Rim | heavy base", 63.28, -z + 11.0, 1.75, edge)
        # C-shaped return with a perfectly straight vertical contact patch.
        sign = self.sign
        size = abs(self.x) - 60.4 * self.factor
        points = []
        for f in np.linspace(size, 17.1, 5):
            points.append([sign * f, 0.0, -h])
        for t in np.linspace(0, pi * 0.5, 15):
            points.append([sign * 16 * (1.0 - np.sin(t)), 0.0, -h + 16.0 - 16 * np.cos(t)])
        for t in np.linspace(-h + 17, h - 17, 14):
            points.append([0, 0, t])
        for t in np.linspace(0, pi * 0.5, 15):
            points.append([sign * 16 * (1 - np.cos(t)), 0.0, h - 16.0 + 16 * np.sin(t)])
        for f in np.linspace(17.1, size, 5):
            points.append([sign * f, 0.0, h])
        pts = np.array(points)
        width = r + 2.84 * smooth((abs(pts[:, 0]) - size + 17) / 16.0)
        self.panel("Tankard | handle", tube(pts, width, 22, (0, 1, 0)), hinge, caps=True, sub=1)
        for k in [-1, 1]:
            self.oval(
                "Handle seat", (sign * (size - 3.9), 0.0, k * h), (10.29, 1.39 * r, 1.53 * r), edge
            )

    def liquid(self):
        z = self.z
        beer = material("Malt | amber", "c75a01", 0.292, 0.094, paint=True, sss=0.02)
        bs = beer.node_tree.nodes.get("Principled BSDF")
        setv(bs, Transmission_Weight=0.116, IOR=1.34, Emission_Strength=0.489)
        tone = next(n for n in beer.node_tree.nodes if n.type == "VERTEX_COLOR")
        beer.node_tree.links.new(tone.outputs[0], bs.inputs["Emission Color"])
        if hasattr(beer.cycles, "emission_sampling"):
            beer.cycles.emission_sampling = "NONE"
        u = np.linspace(0, 1, 47)[:, None]
        a = np.linspace(0, 2 * pi, 96, endpoint=False)[None]
        r = 58.71 + 3.09 * smooth(u)
        row = -z + 12 + (z * 2 - 28.7) * u
        p = vec(self.x + r * np.cos(a), r * np.sin(a), row)
        f = 0.97 * smooth((u - 0.021) / 0.327) + 0.046 * np.cos(4 * a)
        rgb = mix(col("ffcf07"), col("d97400"), f)
        rgb = mix(rgb, col("bb4800"), 0.767 * gauss(u - 0.671, 0.217) + 0.184 * np.sin(a * 5) ** 2)
        stripe = (
            gauss(np.sin(9 * a + 0.213), 0.402)
            * (0.57 + 0.174 * np.cos(2 * a - 0.374))
            * (1.0 - smooth(u / 0.767))
        )
        rgb = mix(rgb, col("ffaf08"), stripe)
        rgb *= (
            1 + 1.074 * gauss(u - 0.099, 0.113)[..., None] + 0.614 * gauss(u - 0.982, 0.071)[..., None]
        )
        self.panel("Sunlit amber", p, beer, rgb, caps=True)
        self.rim(
            "Head | meniscus",
            61.8,
            z - 18.7,
            1.26,
            material("Edge | amber", "ff9f00", 0.218, 0.267, emit=0.517),
        )
        froth = material("Microfoam", "fff0c8", 0.515, 0.242, sss=0.086, bump=(93, 0.625, 0.000531))
        foam = ball([self.x, 0, z + 2.1], [65.11, 65.11, 32.93], 39, 80)
        x, y, v = np.moveaxis(foam, -1, 0)
        k = (v - z) / 36
        foam[..., 2] += 2.12 * np.sin((x + y) * 0.068) * np.cos(y * 0.121) + 1.54 * np.sin(
            x * 0.117 + self.i
        )
        foam[..., :2] = np.array([self.x, 0]) + (foam[..., :2] - [self.x, 0]) * (
            1 + np.expand_dims(0.163 * (k + 0.128) ** 2 + 0.045 * k, -1)
        )
        foam[..., 2] -= 3.14 * gauss(v - z + 21.0, 11.0) * np.cos(0.11 * y + 1.238) ** 2
        self.panel("Head | pour", foam, froth, caps=True)
        self.rim("Foam | collar", 59.21, z - 0.34, 4.28, froth)
        rng = self.rng
        specs = []
        for j in range(134):
            th = rng.uniform(0, 2 * pi)
            p = rng.uniform(-1.24, 1.14)
            x = self.x + 65.73 * np.cos(th) * np.cos(p)
            y = 65.73 * np.sin(th) * np.cos(p)
            v = z + 2.11 + 30.79 * np.sin(p) + 1.42 * np.sin(th * 3.0 + self.i)
            rr = 1.8 + rng.random() ** 2 * 5.18
            if abs(p) < 0.16:
                rr = min(3.24, rr)
            specs.append(([x, y, v], [rr, rr, rr * 0.67]))
        self.dots("Head | bubbles", froth, specs)
        specs = []
        for j in range(9):
            az = rng.uniform(0, pi * 2)
            for k in range(15):
                v = -66.0 + 9.1 * k + rng.uniform(-4.0, 4.0)
                rr = rng.uniform(0.43, 1.42)
                r = 59.57 + 2.43 * smooth((v + 69) / 112) + rng.uniform(-0.73, 0.97)
                th = az + 0.032 * np.sin(k) + rng.uniform(-0.047, 0.043)
                specs.append(([self.x + np.cos(th) * r, np.sin(th) * r, v], [rr, rr, 1.06 * rr]))
        self.dots("Carbonation", material("Sparkle", "ffdd8c", 0.216, 0.376, emit=0.463), specs)

    def dots(self, name, mat, specs):
        v = []
        f = []
        for p, r in specs:
            shape = ball(p, r, 6, 8)
            f.extend((np.array(grid(6, 8)) + len(v)).tolist())
            v.extend(shape.reshape(-1, 3))
        self.mesh(name, np.array(v), f, mat, recalc=False)

    def spray(self, edge):
        rng = self.rng
        specs = []
        for _ in range(174):
            a = rng.uniform(0, pi * 2)
            z = rng.uniform(-self.z + 25.0, self.z - 8)
            r = 64.41 + 1.863 * smooth((z + 32) / 66.0)
            u = 0.48 + 1.84 * rng.random() ** 2
            p = [self.x + r * np.cos(a), r * np.sin(a), z]
            specs.append((p, [u, u, u * (1.05 + 0.41 * rng.random())]))
        self.dots("Condensation", edge, specs)
