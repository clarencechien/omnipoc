def finish(s, who, *, groom=True):
    suit = s.objects["Suit " + who]
    m = suit.modifiers.new("Turned edges", "SOLIDIFY")
    m.offset = -0.48
    m.thickness = {"Bob": 0.0027, "Pony": 0.0041, "Host": 0.0048}.get(who, 0.0054)
    m.use_rim = True
    relief(s, who, groom=groom)


from math import pi
import numpy as np
from forms import patch
from stagecraft import name
from cloth720 import coords
from character import keyshape
from woven import FABRIC


# Row stations correspond to the measured postures in woven.FABRIC.
# Each yoke spans two fractional meridians of the animated shirt.
def relief(s, who, *, groom=True):
    root = s.objects[who + ".Spine"]
    o = next(o for o in root.children if name(o) == "Tailoring")
    p = coords(o).reshape(-1, 10, 28, 3)
    tex = o.active_material
    front, back, rows, spans = FABRIC[who]
    w, h = next(n.image.size[:] for n in tex.node_tree.nodes if n.type == "TEX_IMAGE")
    a = np.arange(28) * pi / 14
    u = np.clip(np.cos(a), -0.865, 0.865)
    uv = np.zeros((10, 28, 2))
    for r in range(10):
        uv[r, :, 0] = (front + u * spans[r]) / w
        y = rows[r]
        if r >= 7:
            y += np.maximum(abs(u) - 0.21, 0) * [19, 12, 6][r - 7]
            if who == "Host":
                y += 9
        uv[r, :, 1] = 1 - y / h

    def draw(label, profile, depth, thickness, mirrored=True):
        for side in ([-1, 1] if mirrored else [1]):
            data = np.asarray(profile, float)
            v = np.linspace(0, len(data) - 1, 4 * (len(data) - 1) + 1)
            z, x0, x1 = (np.interp(v, np.arange(len(data)), col)[:, None] for col in data.T)
            t = np.linspace(0, 1, 11)[None, :]
            meridian = (x0 + (x1 - x0) * t) * side
            z = z + np.zeros_like(meridian)
            i = np.floor(z).astype(int).clip(0, 8)
            j = np.floor(meridian).astype(int) + 21
            l = (z - i)[..., None]
            r = (meridian + 21 - j)[..., None]

            def sample(q):
                def col(k):
                    return q[..., i, j + k, :] * (1 - l) + q[..., i + 1, j + k, :] * l

                A, B, C, D = [col(d) for d in (-1, 0, 1, 2)]
                return B + 0.5 * r * (
                    C - A + r * (2 * A - 5 * B + 4 * C - D + r * (3 * (B - C) + D - A))
                )

            xyz = sample(p)
            mapping = sample(uv)
            lift = (0.003 + depth * np.sin(t * pi) ** 0.8 + 0.0035 * t) * (
                0.76 + 0.24 * np.sin(pi * v[:, None] / v[-1])
            )
            angle = meridian * pi / 14
            xyz[:, :, :, 1] -= np.cos(angle) * lift
            xyz[:, :, :, 0] += np.sin(angle) * lift
            obj = patch(label, root, xyz[0], tex, 0, False, side > 0)
            layer = obj.data.uv_layers.new(name="Weft")
            for loop in obj.data.loops:
                layer.data[loop.index].uv = mapping.reshape(-1, 2)[loop.vertex_index]
            keyshape(obj, xyz.reshape(len(p), -1, 3))
            edge = obj.modifiers.new("Fold allowance", "SOLIDIFY")
            edge.thickness = thickness
            edge.offset = 0
            bevel = obj.modifiers.new("Woven edge", "BEVEL")
            bevel.width = 0.00077
            bevel.segments = 2
            bevel.limit_method = "ANGLE"

    if who in ("Lead", "Junior", "Senior"):
        a = 1.18 if who == "Junior" else 0.06
        b = 1.34 if who == "Junior" else 0.59
        draw(
            "Rolled lapel",
            [
                (3.04, a, a + 0.054),
                (4, b, 1.99),
                (5, 1.09, 2.65),
                (5.69, 1.35, 3.02),
                (5.9, 1.43, 2.31),
                (6.11, 1.51, 3.03),
                (7, 1.79, 2.76),
                (7.85, 2.11, 2.39),
            ],
            0.0062,
            0.0036,
        )
        draw(
            "Collar point",
            [
                (6.43, 1.24, 1.31),
                (6.84, 0.78, 1.43),
                (7.30, 0.25, 1.78),
                (7.91, 0.84, 2.07),
                (8.4, 1.72, 2.11),
            ],
            0.0046,
            0.0026,
        )
    elif who == "Host":
        draw(
            "Crossed binding",
            [
                (3.35, -1.93, -1.81),
                (4, -1.82, -0.71),
                (5, -0.98, 0.13),
                (6, -0.12, 1.12),
                (7, 0.64, 1.88),
                (8, 1.35, 2.28),
            ],
            0.005,
            0.0038,
            False,
        )
    elif who == "Pony":
        draw(
            "Ribbed placket",
            [
                (2.72, -0.29, 0.29),
                (4, -0.28, 0.28),
                (5, -0.29, 0.29),
                (6, -0.31, 0.31),
                (7.21, -0.31, 0.31),
            ],
            0.0039,
            0.003,
            False,
        )
    else:
        draw(
            "Gathered facing",
            [(6.05, -0.32, 0.32), (6.31, -1.7, 1.7), (6.63, -2.68, 2.68), (6.84, -3.13, 3.13)],
            0.0038,
            0.002,
            False,
        )
    if not groom:
        return
    from loft import hairline

    hairline(s, who, next(n.image for n in tex.node_tree.nodes if n.type == "TEX_IMAGE"))
    from forelock import bridge

    head = (
        s.objects["Salaryman"]
        if who == "Lead"
        else next(v for v in s.objects[who + ".Head"].children if name(v) == "Portrait")
    )
    bridge(s, head, who)
