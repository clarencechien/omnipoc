"""Side-parted business cut. Coordinates in head space, with short temples and exposed ears."""

from math import pi
import numpy as np
from forms import fibers, material, patch, spline


def shader():
    m = material("Ink brown", (0.025, 0.011, 0.008))
    nodes = m.node_tree.nodes
    links = m.node_tree.links
    info = nodes.new("ShaderNodeHairInfo")
    bs = nodes.new("ShaderNodeBsdfHairPrincipled")
    bs.parametrization = "COLOR"
    tone = nodes.new("ShaderNodeValToRGB")
    tone.color_ramp.elements[0].color = (0.005, 0.0028, 0.0022, 1)
    tone.color_ramp.elements[1].color = (0.085, 0.039, 0.018, 1)
    tone.color_ramp.elements.new(0.77).color = (0.026, 0.012, 0.007, 1)
    links.new(info.outputs["Random"], tone.inputs[0])
    links.new(tone.outputs[0], bs.inputs["Color"])
    gloss = nodes.new("ShaderNodeMapRange")
    gloss.inputs["To Min"].default_value = 0.42
    gloss.inputs["To Max"].default_value = 0.64
    links.new(info.outputs["Random"], gloss.inputs[0])
    links.new(gloss.outputs[0], bs.inputs["Roughness"])
    links.new(bs.outputs[0], nodes.get("Material Output").inputs[0])
    return m


def groom(h, mats):
    rng = np.random.default_rng(1827)
    u, q = np.meshgrid(np.linspace(-pi, pi, 124, endpoint=False), np.linspace(0.001, 1, 30))
    a = abs(u)

    def limit(a):
        return np.interp(
            a,
            [0, 0.49, 0.93, 1.18, 1.36, 1.63, 1.89, 2.34, pi],
            [1.09, 1.13, 1.36, 1.56, 1.9, 1.66, 1.93, 2.29, 2.38],
        )

    def skull(u, v):
        return np.stack(
            [178 * np.sin(u) * np.sin(v), 6 - 205 * np.cos(u) * np.sin(v), 32 + 223 * np.cos(v)],
            axis=-1,
        )

    patch("Hair undercoat", h, skull(u, q * limit(a)), mats["Hair"], 1, True, True)
    paths = []
    widths = []
    moving = []
    t = np.linspace(0, 1, 22)

    def lock(guide, n, r, spread, free=False):
        curve = spline(guide, len(t))
        tangent = np.gradient(curve, axis=0)
        tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
        side = []
        b = np.eye(3)[np.argmin(abs(tangent[0]))]
        for a in tangent:
            b = b - a * np.dot(a, b)
            b /= np.linalg.norm(b)
            side.append(b)
        side = np.array(side)
        normal = np.cross(tangent, side)

        def rnd():
            return rng.random((n, 1))

        phase = rnd() * 2 * pi
        angle = phase + 0.29 * np.sin(5 * t + phase) + 0.12 * np.sin(t * 11 + rnd() * pi)
        w = r * (0.38 + 0.62 * np.sin(t * pi) ** 0.52) * rnd() ** 0.51
        w += spread * np.sin(t * pi) * (rnd() < 0.087) * (4 + rnd() * 12)
        w += np.sin(12 * t + phase) * spread * 0.96
        group = (
            curve + (w * np.cos(angle))[..., None] * side + (w * np.sin(angle))[..., None] * normal
        )
        group += ((rnd() - 0.5) * spread * 25 * t**2)[..., None] * tangent
        paths.append(group)
        widths.append((0.14 + 0.20 * rnd()) * (1 - 0.95 * t**3.35))
        moving.extend([free] * n)

    for i in range(69):
        angle = -pi + 2 * pi * i / 69
        v = np.linspace(0.026, limit(abs(angle)), 9)
        start = angle + 0.18 * np.cos(angle) * (1 - v / v[-1])
        guide = skull(start, v)
        guide[:, 2] += 10 * np.sin(v / v[-1] * pi)
        lock(guide, 142, 14, 0.49)
    # Long side of the 7:3 part. Comb ribbons overlap towards the left ear.
    for j in range(19):
        q = j / 18
        lock(
            [
                (64 - 29 * q, -141 + 151 * q, 159 + 68 * q),
                (34 - 11 * q, -189 + 151 * q, 184 + 49 * q),
                (-13, -202 + 126 * q, 186 + 68 * q),
                (-69, -192 + 125 * q, 142 + 105 * q),
                (-125, -154 + 138 * q, 114 + 85 * q),
                (-166, -91 + 136 * q, 84 + 66 * q),
                (-171, -29 + 145 * q, 43 + 23 * q),
            ],
            260,
            18 + 5 * q,
            1,
        )
    # Short return from the part, tapered into the temple.
    for j in range(13):
        q = j / 12
        lock(
            [
                (66 - 24 * q, -138 + 156 * q, 142 + 87 * q),
                (98, -155 + 135 * q, 169 + 50 * q),
                (141, -122 + 130 * q, 143 + 39 * q),
                (168, -82 + 133 * q, 91 + 37 * q),
                (171, -22 + 113 * q, 47 + 24 * q),
                (149, 71 + 79 * q, 5 + 6 * q),
            ],
            209,
            16,
            0.76,
        )
    for s in (-1, 1):
        for i in range(13):
            q = i / 12
            lock(
                [
                    (134 * s, -71 + 91 * q, 122 + 44 * q),
                    (162 * s, -82 + 92 * q, 83 + 33 * q),
                    (174 * s, -55 + 99 * q, 41 + 22 * q),
                    (s * (163 - 21 * q), -47 + 160 * q, -39 + 36 * q),
                ],
                143,
                13,
                0.5,
            )
    # These small sections have their own delayed animation at the fringe.
    for j in range(7):
        q = j / 6
        lock(
            [
                (57, -155, 166),
                (16, -206, 168 + 19 * q),
                (-36, -210, 127 + 41 * q),
                (-91, -197, 93 + 26 * q),
                (-139, -144, 76 + 15 * q),
                (-165, -90, 57 + 13 * q),
            ],
            122,
            9,
            1,
            True,
        )
    for j in range(5):
        q = j / 4
        lock(
            [
                (47, -166, 168),
                (15, -201, 158),
                (-20, -206, 106 + 24 * q),
                (-61, -190, 79 + 25 * q),
            ],
            35,
            5,
            0.73,
            True,
        )
    pts = np.vstack(paths)
    weights = np.vstack(widths)
    # Cut to a rounded crown. Layer the broad comb strokes without a straight fringe edge.
    x, y, z = pts.transpose(2, 0, 1)
    top = np.clip((z - 136) / 124, 0, 1)
    front = np.clip(-y / 150, 0, 1)
    z -= top * (14 * front + np.maximum(z - 265, 0) * 0.61)
    y += 12 * top * front
    z += 3.1 * np.sin((x - y * 0.64 + z * 0.6) * 0.071) * front
    x -= np.maximum(abs(x) - 175, 0) * np.sign(x) * 0.65
    # Small locks catch a narrow rim of light above the main groom.
    pick = np.arange(0, len(pts), 11)
    finish = pts[pick].copy()
    normals = (finish - [0, 4, 34]) / [180, 210, 239]
    normals /= np.linalg.norm(normals, axis=2, keepdims=True).clip(0.1)
    finish += normals * ((6 + rng.random((len(pick), 1)) * 19) * np.sin(t * pi) ** 0.88)[..., None]
    for i, (tone, w) in enumerate(
        [
            ((0.009, 0.004, 0.003), 0.48),
            ((0.048, 0.022, 0.013), 0.43),
            ((0.099, 0.045, 0.022), 0.27),
        ]
    ):
        m = material("Comb variation", tone, 0.56)
        m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.21
        fibers("Comb highlights", h, finish[i::3], w * (0.1 + 0.9 * np.sin(t * pi) ** 0.58), m)
    mat = shader()
    moving = np.array(moving)
    fibers("Loose ends", h, pts[moving], weights[moving], mat)
    return fibers("Groom", h, pts[~moving], weights[~moving], mat)
