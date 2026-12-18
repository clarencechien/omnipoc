"""Sweep clumped strands in a parallel transported frame, with finer wisps on the silhouette."""

from math import pi
import numpy as np
from forms import fibers, material, patch, spline


def shader():
    mat = material("Espresso", (0.03, 0.012, 0.006), 0.39)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    info = nodes.new("ShaderNodeHairInfo")
    shade = nodes.new("ShaderNodeBsdfHairPrincipled")
    shade.parametrization = "COLOR"
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.008, 0.0021, 0.001, 1)
    ramp.color_ramp.elements[1].color = (0.158, 0.060, 0.021, 1)
    ramp.color_ramp.elements.new(0.72).color = (0.041, 0.013, 0.004, 1)
    links.new(info.outputs["Random"], ramp.inputs["Fac"])
    links.new(ramp.outputs[0], shade.inputs["Color"])
    shade.inputs["Roughness"].default_value = 0.43
    links.new(shade.outputs[0], nodes["Material Output"].inputs[0])
    return mat


def groom(h, mats):
    rng = np.random.default_rng(50031)
    groups = []
    widths = []
    k = 24
    t = np.linspace(0, 1, k)

    def lock(path, n, loose=1):
        # Guide points contain a local clump radius as the fourth component.
        curve = spline(path, k)
        xyz = curve[:, :3]
        tangent = np.gradient(xyz, axis=0)
        tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
        a = []
        prev = np.eye(3)[np.argmin(abs(tangent[0]))]
        for vec in tangent:
            prev = prev - vec * vec.dot(prev)
            prev /= np.linalg.norm(prev)
            a.append(prev)
        a = np.array(a)
        b = np.cross(tangent, a)

        def rand():
            return rng.random((n, 1))

        families = max(4, n // 34)
        idx = rng.integers(0, families, n)
        phase = rng.random((families, 1))[idx] * 2 * pi
        base = rng.random((families, 1))[idx] ** 0.5
        u = phase + (rand() - 0.5) * 0.56 + (0.16 + 0.50 * rand()) * np.sin(5 * t + phase)
        radius = curve[:, 3] * np.clip(base + (rand() - 0.5) * 0.4, 0.05, 1.18)
        fly = rand() < 0.082
        radius += fly * loose * (10 + 28 * rand()) * np.sin(t * pi) ** 1.65
        # Keep the tips of different groups from breaking at the same point.
        radius += np.sin(t * 11 + rand() * pi * 2) * (rand() * 0.94 + 0.18)
        strands = xyz + (np.cos(u) * radius)[..., None] * a + (np.sin(u) * radius)[..., None] * b
        strands += ((t**2.4) * (rand() - 0.52) * 30)[..., None] * tangent
        groups.append(strands)
        widths.append((0.158 + 0.25 * rand()) * (1 - 0.91 * t**3.6) * (1 - 0.18 * fly))

    # Dense foundation from the crown, ending above the ears and at the nape.
    for j in range(42):
        a = -pi + 2 * pi * j / 42
        f = max(np.cos(a), 0)
        end = 1.96 - 0.84 * f**2.0 + 0.42 * max(-np.cos(a), 0)
        if abs(a) < 0.69:
            end = 1.14
        q = np.linspace(0.08, end, 9)
        u = a + 0.21 * (q / end - 1) + 0.066 * np.sin(q * 5 + j)
        x = 178 * np.sin(q) * np.sin(u)
        y = 11 - 199 * np.sin(q) * np.cos(u)
        z = 43 + 219 * np.cos(q)
        lock(np.stack([x, y, z, 12 + 14 * np.sin(q / end * pi)], 1), 302, 0.54)
    # A long asymmetrical crest with staggered waves turning across the brow.
    for i in range(11):
        v = i / 10
        lock(
            [
                (51 - 45 * v, -136 + 96 * v, 146 + 46 * v, 17),
                (54 - 36 * v, -177 + 92 * v, 200 + 34 * v, 32),
                (16 - 15 * v, -175 + 86 * v, 237 + 23 * v, 34),
                (-55, -170 + 100 * v, 227 + 34 * v, 33),
                (-106 - 14 * v, -151 + 94 * v, 173 + 49 * v, 37),
                (-145 - 13 * v, -126 + 90 * v, 151 + 45 * v, 25),
                (-185 - 12 * v, -62 + 125 * v, 174 - 70 * v, 1.5),
            ],
            508,
        )
    for i in range(6):
        q = i / 5
        lock(
            [
                (56, -132 + 32 * q, 139, 15),
                (16, -178 + 17 * q, 181 + 17 * q, 24),
                (-46, -192 + 19 * q, 173 + 26 * q, 19),
                (-92 - 26 * q, -172 + 16 * q, 122 + 41 * q, 23),
                (-133 - 27 * q, -139 + 36 * q, 93 + 44 * q, 14),
                (-171 - 26 * q, -64, 115 + 38 * q, 1.3),
            ],
            335,
        )
    for i in range(8):
        q = i / 7
        lock(
            [
                (48, -128 + 60 * q, 145 + 29 * q, 16),
                (99, -140 + 65 * q, 177 + 37 * q, 27),
                (148, -116 + 71 * q, 157 + 29 * q, 31),
                (166, -78 + 91 * q, 113 + 28 * q, 26),
                (173, -54 + 140 * q, 57 + 18 * q, 21),
                (165, 9 + 102 * q, 18, 4),
            ],
            518,
        )
    for s in [-1, 1]:
        for j in range(6):
            q = j / 5
            lock(
                [
                    (112 * s, -80 + 51 * q, 143, 18),
                    (155 * s, -96 + 56 * q, 108, 24),
                    (168 * s, -63 + 48 * q, 61, 22),
                    (168 * s, -51 + 38 * q, 9, 17),
                    (161 * s, -33 + 33 * q, -57 + 34 * q, 4),
                ],
                294,
                0.45,
            )
        for j in range(10):
            q = j / 9
            lock(
                [
                    (139 * s, 0, 114, 23),
                    (169 * s, 28 + 59 * q, 89, 22),
                    (157 * s, 78 + 36 * q, 26, 23),
                    (135 * s, 116 + 20 * q, -16, 20),
                    (108 * s, 118 + 36 * q, -90 - 22 * q, 11),
                    (91 * s, 88 + 48 * q, -135, 2),
                ],
                190,
                0.65,
            )
    lock(
        [(-35, -158, 210, 9), (-68, -199, 163, 8), (-78, -187, 107, 6), (-108, -172, 78, 0.34)],
        108,
        0.39,
    )
    for j in range(5):
        v = j / 4
        lock(
            [
                (22, -154, 178, 10),
                (-5, -198, 218 - 8 * v, 15),
                (-44, -210, 203 - 19 * v, 11),
                (-58 - 26 * v, -206, 145 + 23 * v, 9),
                (-76 - 42 * v, -181, 97 + 33 * v, 4),
                (-89 - 42 * v, -183, 81 + 20 * v, 0.35),
            ],
            92,
            0.25,
        )
    # Fine strokes break the backlit contour. These are real floating tips,
    # anchored at the part and swept into the longer masses at the temples.
    for j in range(15):
        v = j / 14
        lock(
            [
                (30, -128, 186, 10),
                (26, -167, 234 + 8 * v, 14),
                (-16 - 11 * v, -171 + 18 * v, 270 - 12 * v, 10),
                (-70, -149 + 17 * v, 238 + 14 * v, 10),
                (-123, -136, 185 + 34 * v, 9),
                (-157, -114 + 20 * v, 154 + 30 * v, 6),
                (-205, -83, 177 - 59 * v, 1),
            ],
            34,
            1.47,
        )
    # Foundation visible only at the part.
    u, q = np.meshgrid(np.arange(120) * pi / 60, np.linspace(0.001, 1, 27))
    v = q * (2.02 - 0.92 * np.maximum(np.cos(u), 0) ** 1.7 + 0.32 * np.maximum(-np.cos(u), 0))
    patch(
        "Hair undercoat",
        h,
        np.stack(
            [175 * np.sin(v) * np.sin(u), 8 - 193 * np.sin(v) * np.cos(u), 42 + 215 * np.cos(v)],
            axis=-1,
        ),
        mats["Hair"],
        1,
        True,
        True,
    )
    all_paths = np.vstack(groups)
    radii = np.vstack(widths)
    fringe = np.arange(len(all_paths)) % 16 == 3
    fibers("Loose ends", h, all_paths[fringe], radii[fringe], shader())
    return fibers("Groom", h, all_paths[~fringe], radii[~fringe], shader())
