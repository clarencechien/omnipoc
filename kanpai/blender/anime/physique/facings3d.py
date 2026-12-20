"""Garment panels sewn in material coordinates on the moving trunk."""

from math import pi
import numpy as np
from frame import weave
from character import keyshape
from forms import grid, material, mesh


class Pattern:
    def __init__(self, root, q, cloth):
        self.root, self.q, self.mat = root, q, cloth
        self.parts = []
        self.fitted = False

    def point(self, v, u, d):
        # Evaluate circumferential meridians with Hermite interpolation.
        v, u, d = np.broadcast_arrays(v, u, d)
        y = np.minimum(v.astype(int), 8)
        x = np.floor(u).astype(int) + 21
        a = (v - y)[..., None]
        t = (u + 21 - x)[..., None]

        def row(j):
            return (1 - a) * self.q[:, y, (x + j) % 28] + a * self.q[:, y + 1, (x + j) % 28]

        A, B, C, D = [row(k) for k in [-1, 0, 1, 2]]
        p = B + 0.5 * t * (C - A + t * (2 * A - 5 * B + 4 * C - D + t * (3 * (B - C) + D - A)))
        p[..., 0] += np.sin(pi * u / 14) * d
        p[..., 1] -= np.cos(pi * u / 14) * d
        return p

    def panel(self, rows, depth, cloth=None, side=1, roll=0, steps=8, flute=0):
        stations = np.array(rows, dtype=float)
        if self.fitted and self.root.name.split(".")[0] in ("Lead", "Senior", "Junior"):
            if cloth and cloth.name.startswith("Grenadine"):
                stations[:, 1:] *= 0.87
            if cloth and cloth.name.startswith("Ivory") and stations[0, 0] > 5:
                stations[:, 1:] *= np.linspace(0.69, 0.96, len(rows))[:, None]
                stations[:, 0] += np.linspace(0.68, 0.22, len(rows))
            if cloth and cloth.name.startswith("Padded facing") and len(rows) > 4:
                stations[2:, 1] *= 0.815
                stations[2:, 2] *= 0.953
        if self.root.get("bespoke") and cloth:
            if cloth.name.startswith("Padded facing") and len(rows) > 4:
                stations[1:, 2] *= 1.08
                roll *= 1.15
            if cloth.name.startswith("Ivory") and stations[0, 0] > 5:
                stations[0:2, 0] -= 0.24
                stations[:, 2] *= 1.065
                depth += 0.003
        along = np.linspace(0, len(rows) - 1, 3 * (len(rows) - 1) + 1)
        z, x1, x2 = [np.interp(along, np.arange(len(rows)), k)[:, None] for k in stations.T]
        t = np.linspace(0, 1, steps + 1)
        x = (x1 + (x2 - x1) * t) * side
        h = depth + roll * np.sin(pi * t) ** 0.72 + flute * np.cos(9 * pi * t)
        p = self.point(z, x, h)
        self.parts.append((p, cloth or self.mat, False, side < 0))
        return p

    def button(self, z, x, depth, rad, mat):
        loc = self.point(z, x, depth)[:, None, None]
        a = np.linspace(0, 2 * pi, 12, endpoint=False)
        t = np.linspace(-pi / 2, pi / 2, 8)[:, None]
        radial = np.cos(t) ** 0.61
        pts = loc + rad * np.stack(
            [radial * np.cos(a), 0.52 * np.sin(t) + 0 * a, radial * np.sin(a)], -1
        )
        self.parts.append((pts, mat, True, False))

    def finish(self):
        # One animated mesh per facing set, with distinct material slots.
        verts = []
        faces = []
        assign = []
        count = 0
        swatches = []
        for p, cloth, joined, flip in self.parts:
            vs = p.reshape(len(p), -1, 3)
            f = grid(*p.shape[1:3], joined, flip)
            faces.extend((np.array(f) + count).tolist())
            if cloth not in swatches:
                swatches.append(cloth)
            assign.extend([swatches.index(cloth)] * len(f))
            count += vs.shape[1]
            verts.append(vs)
        q = np.concatenate(verts, axis=1)
        ob = mesh("Cut panels / " + self.root.name, self.root, q[0], faces, swatches[0], 1)
        for m in swatches[1:]:
            ob.data.materials.append(m)
        ob.data.polygons.foreach_set("material_index", np.array(assign, "i"))
        keyshape(ob, q)
        hem = ob.modifiers.new("Folded allowances", "SOLIDIFY")
        hem.thickness = 0.0023
        hem.offset = 0


def ties(p, who):
    color = (0.236, 0.018, 0.019) if who == "Lead" else (0.026, 0.099, 0.126)
    silk = weave("Grenadine " + who, color, 0.29)
    path = p.panel(
        [
            (3.24, -0.12, 0.12),
            (3.46, -0.41, 0.41),
            (4.7, -0.57, 0.57),
            (5.97, -0.49, 0.49),
            (6.68, -0.35, 0.35),
        ],
        0.020,
        silk,
        roll=0.009,
    )
    p.panel(
        [(6.48, -0.34, 0.34), (6.8, -0.57, 0.57), (7.24, -0.74, 0.74), (7.54, -0.47, 0.47)],
        0.025,
        silk,
        roll=0.012,
    )
    if who == "Lead":
        # Bias stripes run along the actual mesh rather than the image plane.
        stripe = weave("Silk pinstripe", (0.68, 0.405, 0.283))
        for t in [0.13, 0.29, 0.45, 0.61, 0.77]:
            col = np.linspace(0, path.shape[2] - 1, path.shape[2]).astype(int)
            idx = np.linspace(t - 0.075, t + 0.075, len(col))
            v = (idx[None, :] + np.array([0, 0.008, 0.021])[:, None]) * (path.shape[1] - 1)
            i = np.floor(v).astype(int)
            frac = (v - i)[..., None]
            line = path[:, i, col] * (1 - frac) + path[:, i + 1, col] * frac
            line[..., 1] -= 0.0019
            p.parts.append((line, stripe, False, False))


def jacket(p, who, base, white):
    casual = who == "Junior"
    vest = weave("Padded facing " + who, base * 1.28, 0.22)
    welt = weave("Bound buttonhole " + who, base * 0.78, 0.12)
    horn = material("Polished horn", (0.089, 0.042, 0.021), 0.3)
    # Shirt-front sits inside two separate cutaway facings.
    if casual:
        p.panel(
            [
                (1.84, -0.84, 0.84),
                (3, -0.97, 0.97),
                (5, -1.38, 1.38),
                (7.4, -1.71, 1.71),
                (8.4, -1.99, 1.99),
            ],
            0.014,
            white,
            roll=0.004,
        )
        p.panel([(2.0, -0.14, 0.14), (5.8, -0.18, 0.18)], 0.022, white, roll=0.001)
        for z in [2.5, 3.36, 4.13, 5.45]:
            p.button(z, 0, 0.026, 0.0068, horn)
        p.panel(
            [(5.45, -0.03, 0.03), (7.4, -0.61, 0.61), (8.5, -1.28, 1.28)],
            0.022,
            material("Open neckline", (0.738, 0.342, 0.176)),
        )
        leather = material("Calfskin", (0.086, 0.042, 0.024), 0.48)
        p.panel([(1.58, -1.49, 1.49), (1.88, -1.45, 1.45)], 0.019, leather)
        p.panel(
            [(1.56, -0.36, 0.36), (1.91, -0.38, 0.38)],
            0.024,
            material("Brushed metal", (0.63, 0.319, 0.069), 0.26),
        )
        p.panel([(1.6, -0.29, 0.29), (1.86, -0.29, 0.29)], 0.027, leather)
    else:
        p.panel(
            [
                (3.04, -0.035, 0.035),
                (3.51, -0.71, 0.71),
                (4.95, -1.35, 1.35),
                (7.06, -1.61, 1.61),
                (8.6, -2.12, 2.12),
            ],
            0.012,
            white,
            roll=0.003,
        )
        ties(p, who)
    for side in [-1, 1]:
        e = 1.03 if casual else 0.036
        # Lower fronts, slightly parted skirt, notched lapels, flap pockets.
        p.panel(
            [
                (0.11, e + 0.56, 4.68),
                (0.26, e + 0.27, 4.87),
                (0.84, e + 0.039, 5.1),
                (2.66, e, 4.89),
                (3.05, e, 4.15),
                (3.65, 0.8 + e * 0.44, 3.7),
                (4.6, 1.23 + e * 0.26, 3.34),
                (5.65, 1.57, 3.07),
                (6.45, 1.82, 2.67),
                (7.1, 2.14, 2.45),
            ],
            0.011,
            side=side,
            roll=0.0046,
            steps=15,
        )
        inner = 0.94 if casual else 0.05
        p.panel(
            [
                (2.92, inner, inner + 0.039),
                (3.31, inner + 0.14, 1.1 + inner * 0.72),
                (4.7, 1.04 + 0.39 * e, 2.69),
                (5.72, 1.23 + 0.28 * e, 2.98),
                (5.96, 1.3 + 0.23 * e, 2.37),
                (6.09, 1.33 + 0.21 * e, 2.97),
                (6.36, 1.38 + 0.19 * e, 2.89),
                (7.31, 1.5 + 0.18 * e, 2.51),
                (8.04, 1.78, 2.45),
            ],
            0.023,
            vest,
            side,
            0.009,
        )
        p.panel([(2.17, 1.62, 3.95), (2.22, 1.45, 4.07), (2.46, 1.51, 4.06)], 0.019, welt, side, 0.003)
        p.panel([(2.18, 1.64, 3.95), (2.22, 1.49, 4.02), (2.43, 1.52, 4.07)], 0.022, p.mat, side, 0.004)
        if getattr(p, "cut_collar", False):
            # Keep the point pressed and narrow. Let the top roll towards the back stand.
            point = 1.46 if casual else 1.28
            p.panel(
                [
                    (5.13, point, point + 0.022),
                    (5.23, point - 0.046, point + 0.041),
                    (5.89, point - 0.32, point + 0.19),
                    (6.95, 0.64 if casual else 0.51, 1.62),
                    (7.39, 0.33, 1.71),
                    (8.04, 0.15, 2.02),
                ],
                0.029,
                white,
                side,
                0.0031,
            )
        elif not casual:
            p.panel(
                [
                    (5.27, 1.14, 1.19),
                    (5.68, 0.92, 1.51),
                    (6.66, 0.49, 1.88),
                    (7.44, 0.36, 1.95),
                    (8.28, 0.86, 2.04),
                ],
                0.026,
                white,
                side,
                0.006,
            )
        else:
            p.panel(
                [(5.52, 1.42, 1.51), (6.59, 0.98, 1.78), (7.73, 0.61, 2.05), (8.52, 1.0, 2.18)],
                0.026,
                white,
                side,
                0.006,
            )
    if not casual:
        p.panel([(4.37, 2.7, 4.16), (4.72, 2.84, 3.38), (4.81, 3.05, 3.19)], 0.015, white, roll=0.002)
        p.panel([(4.38, 3.0, 4.39), (4.7, 3.64, 4.01), (4.89, 3.77, 3.79)], 0.016, white)
    p.panel([(4.25, 2.62, 4.46), (4.43, 2.57, 4.44)], 0.02, vest, roll=0.003)
    for z in [2.23, 2.995]:
        p.button(z, -1.28 if casual else -0.16, 0.022, 0.0117, horn)
        p.button(z, -1.28 if casual else -0.16, 0.029, 0.0062, welt)


def surface_details(s, who, root, q, cloth, white, base):
    base = np.array(base)
    if s.get("human_capture"):
        root["bespoke"] = True
    p = Pattern(root, q, cloth)
    p.cut_collar = s.get("sewn") and s.name != "30b"
    if s.get("sewn") and who in ("Pony", "Bob"):
        import beauty

        return beauty.trim(p, who, base, cloth, white)
    p.fitted = s.get("silhouette_fit", False)
    if who in ("Lead", "Senior", "Junior"):
        jacket(p, who, base, white)
    elif who == "Host":
        p.panel(
            [(3.86, -1.2, 1.2), (7.9, -2.26, 2.26), (8.72, -1.69, 1.69)],
            0.009,
            material("Suntan", (0.715, 0.325, 0.162)),
        )
        p.panel([(2.4, 1.24, 2.11), (4.9, -0.28, 1.05), (8.5, -2.71, -1.26)], 0.014, cloth, roll=0.005)
        p.panel(
            [(1.5, -3.54, 3.65), (3, -3.58, 2.88), (4.95, -3.4, 0.32), (8.49, -3.91, -1.43)],
            0.021,
            cloth,
        )
        p.panel(
            [(1.55, -3.82, -2.35), (3, -2.27, -1.12), (4.86, -0.88, 0.52), (8.48, 1.4, 3.16)],
            0.031,
            cloth,
            roll=0.005,
        )
        for side in [1, -1]:
            p.panel(
                [(1.0, 2.84, 3.7), (4.2, 2.69, 3.53), (6.8, 3.25, 4.23), (7.7, 4.16, 5.58)],
                0.037,
                white,
                side,
                0.003,
            )
        p.panel([(0, -6, 6), (1.36, -6, 6)], 0.043, white, roll=0.002, steps=28)
    elif who == "Pony":
        border = weave("Knit trim", base * 1.22)
        p.panel(
            [(0.3, -0.29, 0.29), (5.7, -0.32, 0.32), (8.2, -0.48, 0.48)], 0.008, border, roll=0.0027
        )
        for z in [1.2, 2.6, 3.45, 4.36, 5.55, 7]:
            p.button(z, 0, 0.014, 0.0094, white)
            p.button(z, 0, 0.018, 0.0057, cloth)
    else:
        for i in range(-6, 7):
            k = i * 0.655
            p.panel(
                [
                    (3.74, k, k + 0.03),
                    (5.26, k - 0.068, k + 0.11),
                    (7.44, k * 0.91 - 0.12, k * 0.91 + 0.16),
                    (8.11, k * 0.94 - 0.14, k * 0.94 + 0.21),
                ],
                0.0021,
                cloth,
                roll=0.004,
            )
    if who in ("Pony", "Bob"):
        rib = weave("Ribbing", base * 1.1)
        a = np.arange(84) / 3
        for start, end in [(7.62, 8.75), (0.35, 1.37)]:
            z = np.linspace(start, end, 6)[:, None]
            roll = (
                0.007 + 0.0025 * np.sin(2 * pi * a) + 0.004 * np.sin((z - start) / (end - start) * pi)
            )
            p.parts.append((p.point(z, a, roll), rib, True, False))
        if who == "Bob":
            leather = material("Leather", (0.071, 0.033, 0.025), 0.5)
            p.parts.append(
                (p.point(np.linspace(0.12, 1.15, 5)[:, None], a, 0.014), leather, True, False)
            )
            p.panel(
                [(0.21, -0.65, 0.65), (1.13, -0.65, 0.65)],
                0.019,
                material("Clasp", (0.72, 0.391, 0.096), 0.24),
            )
            p.panel([(0.32, -0.5, 0.5), (1.01, -0.5, 0.5)], 0.023, leather)
    if s.get("human_capture"):
        import wardrobe

        wardrobe.detail(p, who)
    p.finish()


DYES = {
    "Lead": (0.018, 0.029, 0.065),
    "Junior": (0.53, 0.315, 0.177),
    "Senior": (0.115, 0.029, 0.05),
    "Pony": (0.604, 0.194, 0.016),
    "Host": (0.027, 0.032, 0.064),
    "Bob": (0.53, 0.157, 0.128),
}
