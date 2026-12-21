"""Fitted rim profiles, temples and low-reflection lenses."""

import numpy as np
from math import pi
from groom3 import spline
from shapes import vec, grid, material, mix


def lenses():
    m = material("AR coating", "a7a0ca", 0.258, 0.264, coat=0.097)
    t = m.node_tree
    bs = t.nodes.get("Principled BSDF")
    bs.inputs["Metallic"].default_value = 0.86
    glass = t.nodes.new("ShaderNodeBsdfTransparent")
    glass.location = (22, -420)
    glass.inputs[0].default_value = (0.986, 0.99, 0.997, 1)
    mix = t.nodes.new("ShaderNodeMixShader")
    mix.location = (371, 266)
    mix.inputs[0].default_value = 0.0075
    t.links.new(glass.outputs[0], mix.inputs[1])
    t.links.new(bs.outputs[0], mix.inputs[2])
    out = t.nodes.get("Material Output")
    out.location = (694, 241)
    t.links.new(mix.outputs[0], out.inputs[0])
    return m


def glasses(h):
    old = h.who == "Senior"
    gold = material("Warm brass", "d08c31", 0.233, 0.347, metal=0.856, coat=0.438)
    acetate = material("Smoked acetate", "30171b", 0.319, 0.237, coat=0.326)
    rim = gold if old else acetate
    coating = lenses()
    theta = np.linspace(0, 2 * pi, 116, endpoint=False)[None]

    def xy(c):
        return np.sign(c) * np.abs(c) ** (0.995 if old else 0.619)

    u, v = xy(np.cos(theta)), xy(np.sin(theta))
    center = 37.8 if old else 43.81
    horizontal = 27.89 if old else 34.73
    vertical = 26.77 if old else 24.67
    row = 3.91 if old else 3.88
    # The lower wire must clear the rising cheek even on the side
    # leading a laugh. The hinge stays near the upper third of the
    # rim and the lens shares the small outward cant of the frame.
    front = 140.17 if old else 135.04
    cant = 0.166 if old else 0.047

    def outline(scale, s, offset=0):
        x = (u * horizontal + (0.1 if old else -1.81) * v) * scale + center
        z = row + v * vertical * scale + u * (0.13 if old else -0.72)
        d = front - (0.00264 if old else 0.00283) * x**2 + offset + (z + 3.1) * cant
        return vec(s * x, d, z)

    for s in (-1, 1):
        a = np.linspace(0, 2 * pi, 16, endpoint=False)[:, None]
        f = np.cos(a)
        g = np.sin(a)
        if old:
            p = outline(1 + 0.057 * f, s, g * 1.59)
        else:
            fw = 3.04 - 0.946 * v + 0.409 * u
            f = np.sign(f) * abs(f) ** 0.462
            g = np.sign(g) * abs(g) ** 0.462
            p = outline(1 + fw * f / 28.0, s, 2.61 * g)
        n, m = p.shape[:2]
        field = np.arange(m * n).reshape(n, m)
        parts = (
            grid(n, m)
            + np.column_stack(
                (field[-1], np.roll(field[-1], -1), np.roll(field[0], -1), field[0])
            ).tolist()
        )
        h.mesh("Wire rim" if old else "Acetate rim", p, parts, rim, sub=1)
        scale = np.linspace(0.002, 0.988, 11)[:, None]
        h.panel("Lens", outline(scale, s, 2.17 * (1 - scale * scale)), coating, flip=s < 0)
        a = spline(
            [
                (
                    s * (center + horizontal - 1),
                    front - (11.62 if old else 16),
                    -5,
                    1.64 if old else 3.6,
                ),
                (s * (80 if old else 86), front - (14.11 if old else 18), -5, 1.91 if old else 5),
                (s * (87 if old else 89), front - 32, -5.25, 1.75 if old else 4.76),
                (s * (94 if old else 91), 71, -7, 1.29 if old else 3.06),
                (s * (94 if old else 93), 27, -6, 1.31 if old else 2.86),
                (s * 94, 5, -2, 1.35 if old else 2.8),
                (s * (93 if old else 90), -10, 19, 1.42 if old else 2.41),
                (s * (89 if old else 84.5), -13, 32, 0.981),
            ],
            44,
        )
        h.tube(
            "Hinge and temple",
            a[:, :3],
            a[:, 3],
            rim,
            1,
            10,
            axis=(1, 0, 0),
            depth=0.67 if not old else 0.89,
        )
        if not old:
            # Thickened outer brow of the frame with a flush inlay.
            cap = spline(
                [
                    (s * 72.1, front - 15, -14.0, 3.47),
                    (s * 76.43, front - 16, -13.12, 6.31),
                    (s * 81.82, front - 16, -11.16, 8.96),
                    (s * 86.34, front - 17.74, -9.57, 7.27),
                    (s * 88.1, front - 21.17, -7.46, 4.81),
                ],
                19,
            )
            h.tube("Acetate end piece", cap[:, :3], cap[:, 3], rim, 1, 12, axis=(0, 1, 0), depth=0.71)
        h.oval(
            "Rivet",
            (s * (80.4 if old else 81.18), front - (14 if old else 9.67), -6.02 if old else -12.47),
            (2.27, 1.31, 1.94) if old else (4.72, 1.77, 1.97),
            gold,
        )
        if old:
            h.oval("Silicone pad", (s * 11.82, 133.18, 13), (2.35, 8.92, 8.46), coating)
    x = np.linspace(-1, 1, 31)
    v = (-5.12 if old else -8.36) + (5.31 if old else 6.52) * x**2
    h.tube(
        "Bridge",
        vec((11 if old else 14) * x, front + 2.1 - 4.1 * x**2, v),
        (1.51 if old else 3.42) + x * x * (0.46 if old else 2.01),
        rim,
        1,
        12,
    )
