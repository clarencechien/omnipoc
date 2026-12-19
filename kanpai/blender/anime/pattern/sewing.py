"""Drape shirt fronts, rolled edges and pocket flaps on the animated torso.
Pattern coordinates are circumferential columns from centre front and vertical
ring indices, so both the belt and placket follow the breathing deformation.
"""

from math import pi
import numpy as np
from forms import ball, material, patch, spline, tube, grain
from stagecraft import name, assign
from cloth720 import coords, write
from character import keyshape

DYES = {
    "Lead": (0.017, 0.022, 0.047),
    "Junior": (0.53, 0.341, 0.197),
    "Pony": (0.62, 0.216, 0.016),
    "Senior": (0.091, 0.024, 0.047),
    "Host": (0.011, 0.014, 0.036),
    "Bob": (0.596, 0.235, 0.168),
}


def wool(tag, color):
    m = material(tag, color, 0.62)
    grain(m, 135, 0.00058, 0.31)
    shader = m.node_tree.nodes["Principled BSDF"]
    shader.inputs["Sheen Weight"].default_value = 0.135
    return m


def tuck_neck(s, root):
    # While looking up from the laptop the actual head travels further than
    # the collar driver. Refit the upper rings to the posed skull, in the
    # animated spine's local space. Leave the base inside the shirt untouched.
    neck = next(o for o in root.children if name(o) == "Throat bridge")
    p = coords(neck).reshape(-1, 14, 40, 3)
    h = s.objects["Salaryman"]
    skull = []
    for f in range(1, len(p) + 1):
        s.frame_set(f)
        skull.append((root.matrix_world.inverted() @ h.matrix_world.translation)[:])
    s.frame_set(1)
    target = np.array(skull) - [0, 0, 0.046]
    t = np.clip((np.linspace(0, 1, 14) - 0.35) / 0.65, 0, 1)[None, :, None, None]
    t = t * t * (3 - 2 * t)
    center = p.mean(2, keepdims=True)
    p += t * (target[:, None, None, :] - center[:, -1:])
    p[:, :, :, :2] -= 0.41 * t**2 * (p - p.mean(2, keepdims=True))[:, :, :, :2]
    write(neck, p.reshape(len(p), -1, 3))


def fit(s, who, *, draft=None):
    if s.name == "28d":
        # Relax sharp creases on the already welded shoulder of the raised arm.
        shoulder = s.objects["Suit " + who].modifiers.new("Sleeve ease", "SMOOTH")
        shoulder.factor = 0.62
        shoulder.iterations = 1
    root = s.objects[who + ".Spine"]
    if s.name == "19" and who == "Lead":
        tuck_neck(s, root)
    r = s.objects["Rig." + who]
    shirt = next(o for o in root.children if name(o) == "Tailoring")
    dye = np.array(DYES[who])
    shell = wool("Plain weave " + who, dye)
    edging = wool("Pressed crease " + who, dye * 1.27)
    poplin = wool("Cotton " + who, (0.801, 0.67, 0.505))
    antler = material("Horn button " + who, (0.204, 0.088, 0.041), 0.32)
    brass = material("Buckle " + who, (0.525, 0.246, 0.086), 0.31)
    leather = material("Strap " + who, (0.07, 0.018, 0.008), 0.45)
    for o in [shirt] + [o for o in r.children if name(o) == "Wool"]:
        o.data.materials[0] = shell
        assign(o, shell)
    p = coords(shirt).reshape(-1, 10, 28, 3)
    if draft is None and s.name == "28d" and who in ("Junior", "Bob", "Pony"):
        # Shoulder facing follows the upper part of the animated sleeve opening.
        for o in r.children:
            if name(o) != "Wool":
                continue
            seam = p.reshape(len(p), -1, 3)[:, list(o["seam_indices"])]
            center = seam.mean(1)
            facing = ball("Shoulder facing", root, (0, 0, 0), (0.122, 0.092, 0.086), shell, 24)
            for f, loc in enumerate(center, 1):
                facing.location = loc * (0.778, 1, 1)
                facing.keyframe_insert("location", frame=f)
    # Waist suppression from the full-body sheet, preserving all seam vertices.
    locked = set(k for o in r.children if name(o) == "Wool" for k in o["seam_indices"])
    original = p.copy()
    waist = {
        "Lead": 0.923,
        "Junior": 0.876,
        "Pony": 0.816,
        "Senior": 1.012,
        "Host": 1.045,
        "Bob": 0.844,
    }[who]
    p[:, 2:4, :, 0] *= waist
    if who in ("Bob", "Pony"):
        p[:, 4, :, 0] *= 0.92
        a = np.linspace(0, 2 * pi, 28, endpoint=False)
        p[:, 3:7, :, 1] += 0.006 * np.cos(12 * a)
    if s.name == "28d" and who == "Pony":
        # Taper the centre into the seat instead of a flared lower hem.
        p[:, 0, :, 0] *= 0.73
        p[:, 0, :, 1] *= 0.61
        p[:, 1, :, 0] *= 0.864
        p[:, 1, :, 1] *= 0.764
        p[:, 0, :, 2] += 0.038
        p[:, 1, :, 2] += 0.024
        # Guide the fabric into the cleft, with the outer edge riding on the hips.
        p[:, 1, :, 1] += 0.032 * np.exp(-((p[:, 1, :, 0] / 0.061) ** 2))
    if s.name == "28d" and who == "Junior":
        fold = np.exp(-((p[:, :2, :, 0] / 0.093) ** 4)) * (p[:, :2, :, 1] < 0)
        p[:, :2, :, 1] += fold * np.array([0.106, 0.052])[None, :, None]
        p[:, :2, :, 2] += fold * np.array([0.032, 0.012])[None, :, None]
    p.reshape(len(p), -1, 3)[:, list(locked)] = original.reshape(len(p), -1, 3)[:, list(locked)]
    if draft is not None:
        draft(s, who, p)
    write(shirt, p.reshape(len(p), -1, 3))
    for o in list(root.children):
        k = name(o)
        if k in ("Box pleats", "Seat"):
            trouser = next(o.active_material for o in r.children if name(o) == "Trouser")
            assign(o, trouser)
            if who == "Pony" and k == "Seat":
                for v in o.data.vertices:
                    v.co.z += 0.047 * np.clip(-v.co.z / 0.096, 0, 1)
                    v.co.y *= 1.16
        if k == "Box pleats":
            for i, v in enumerate(o.data.vertices):
                tuck = max(0, 1 - i // 72 / 3)
                v.co.x *= 1 - 0.147 * tuck
                v.co.y *= 1 - 0.19 * tuck
        if k == "Lapel":
            assign(o, edging)
            mod = o.modifiers.new("Lapel turn", "SOLIDIFY")
            mod.thickness = 0.003
        if k == "Silk":
            assign(
                o,
                wool("Jacquard", (0.243, 0.016, 0.025) if who == "Lead" else (0.015, 0.079, 0.082)),
            )
        if k == "Shirt collar":
            assign(o, poplin)
        remove = (
            (who in ("Host", "Junior") and k == "Fold")
            or (who == "Junior" and k in ("Oval", "Trim"))
            or (who == "Bob" and k in ("Oval", "Trim", "Pearl"))
            or (who == "Pony" and k in ("Cardigan button", "Trim", "Knit"))
        )
        if remove:
            o.hide_render = True
            o.hide_set(True)
        if k == "Apron" or k == "Apron belt":
            assign(o, poplin)

    # Cubic interpolation around the trunk, linear between animated rings.
    def on(x, z, d):
        x, z, d = np.broadcast_arrays(x, z, d)
        v = np.floor(z).astype(int).clip(0, 8)
        u = np.floor(x).astype(int) + 21
        t = (z - v)[..., None]
        q = (x - u + 21)[..., None]

        def sample(i):
            j = (u + i) % 28
            return (1 - t) * p[:, v, j] + t * p[:, v + 1, j]

        a, b, c, e = [sample(i) for i in (-1, 0, 1, 2)]
        out = b + 0.5 * q * (c - a + q * (2 * a - 5 * b + 4 * c - e + q * (3 * (b - c) + e - a)))
        out[..., 0] += np.sin(x * pi / 14) * d
        out[..., 1] -= np.cos(x * pi / 14) * d
        return out

    def panel(label, m, rows, depth=0.008, bulge=0.002, steps=9):
        # Row is left edge, right edge and height; optional right height.
        a = np.linspace(0, 1, steps)[None, :]
        x0, x1, z0, z1 = np.array([(*q, q[2]) if len(q) == 3 else q for q in rows]).T[:, :, None]
        pts = on(x0 * (1 - a) + x1 * a, z0 * (1 - a) + z1 * a, depth + bulge * np.sin(pi * a))
        o = patch(label, root, pts[0], m, 0, False)
        keyshape(o, pts.reshape(len(p), -1, 3))
        mod = o.modifiers.new("Fabric edge", "SOLIDIFY")
        mod.thickness = 0.0024
        mod = o.modifiers.new("Press", "BEVEL")
        mod.width = 0.001
        mod.segments = 2
        return o

    def stud(x, z, d=0.012, rad=0.009, mat=antler):
        pos = on(x, z, d)
        o = ball("Fastener", root, (0, 0, 0), (rad, rad * 0.56, rad), mat, 12)
        for f, v in enumerate(pos, 1):
            o.location = v
            o.keyframe_insert("location", frame=f)

    if who in ("Lead", "Senior", "Junior"):
        if who == "Junior":
            panel(
                "Open linen",
                poplin,
                [
                    (a, -a, z)
                    for z, a in [
                        (2.01, 1.14),
                        (3, 1.09),
                        (4, 1.16),
                        (5, 1.32),
                        (6, 1.57),
                        (7, 1.785),
                        (8, 1.76),
                    ]
                ],
                0.016,
            )
            for side in [-1, 1]:
                panel(
                    "Notched facing",
                    edging,
                    [
                        (a * side, b * side, z)
                        for a, b, z in [
                            (1.02, 1.09, 2),
                            (1.01, 1.55, 3),
                            (1.12, 2.57, 4),
                            (1.19, 3.16, 4.94),
                            (1.23, 2.47, 5.10),
                            (1.32, 3.25, 5.46),
                            (1.43, 2.61, 6.39),
                            (1.76, 2.11, 7.82),
                        ]
                    ],
                    0.022,
                    0.006,
                )
                panel(
                    "Cutaway collar",
                    poplin,
                    [
                        (a * side, b * side, z)
                        for a, b, z in [
                            (1.32, 1.37, 4.77),
                            (0.27, 1.83, 6),
                            (0.42, 1.86, 7),
                            (1.04, 1.89, 8),
                        ]
                    ],
                    0.028,
                    0.006,
                )
            for z in [2.32, 2.91, 3.55, 4.22, 5.24]:
                stud(0, z, 0.02, 0.006)
            if s.name == "28d":
                mat = next(o.active_material for o in r.children if name(o) == "Trouser")
                shirt.data.materials.append(mat)
                for face in shirt.data.polygons:
                    if max(face.vertices) < 3 * 28 and abs((face.vertices[0] % 28) - 20.5) < 1.1:
                        face.material_index = len(shirt.data.materials) - 1
                panel(
                    "Open jacket",
                    mat,
                    [
                        (-1.03, 1.03, 0.01),
                        (-1.42, 1.42, 0.6),
                        (-1.45, 1.45, 1),
                        (-1.29, 1.29, 1.87),
                    ],
                    0.006,
                )
            panel("Belt", leather, [(-1.3, 1.3, 1.77), (-1.23, 1.23, 2.14)], 0.021)
            for a, b, c, d in [
                (-0.43, 0.43, 1.81, 1.86),
                (-0.43, 0.43, 2.04, 2.09),
                (-0.43, -0.34, 1.84, 2.07),
                (0.34, 0.43, 1.84, 2.07),
            ]:
                panel("Buckle", brass, [(a, b, c), (a, b, d)], 0.027)
            for z in [2.47, 3.08]:
                stud(-1.34, z, 0.021, 0.01)
        if who != "Junior":
            for z in [2.31, 3.06]:
                stud(-0.142, z, 0.019, 0.011)
            panel(
                "Overlap",
                edging,
                [
                    (-0.05, 0.12, 0.94),
                    (-0.05, 0.12, 1),
                    (-0.05, 0.12, 2),
                    (-0.05, 0.12, 3),
                    (-0.04, 0.1, 3.3),
                ],
                0.008,
                0.001,
            )
        for side in [-1, 1]:
            panel(
                "Flap",
                edging,
                [
                    (side * a, side * b, z, z + 0.064)
                    for a, b, z in [(1.81, 3.73, 2.06), (1.63, 3.96, 2.12), (1.67, 4.01, 2.37)]
                ],
                0.009,
                0.002,
            )
    if who == "Host":
        for side in [1, -1]:
            panel(
                "Crossed collar",
                edging,
                [
                    (side * a, side * b, z)
                    for a, b, z in [
                        (-1.75, -1.05, 3.12),
                        (-0.62, 0.4, 4),
                        (0.31, 1.53, 5.2),
                        (1, 2.33, 6.24),
                        (1.62, 3.23, 7.18),
                        (2.05, 3.72, 8.01),
                    ]
                ],
                0.012 if side == 1 else 0.018,
            )
            panel(
                "Apron strap",
                poplin,
                [
                    (side * a, side * b, z)
                    for a, b, z in [
                        (2.71, 3.45, 2.12),
                        (2.73, 3.42, 3.02),
                        (2.77, 3.46, 4.01),
                        (2.8, 3.52, 5.03),
                        (2.78, 3.68, 6.04),
                        (3.04, 4.28, 7.04),
                        (4.11, 5.01, 7.66),
                        (5.12, 6.14, 8.03),
                        (6.31, 7.14, 8.38),
                    ]
                ],
                0.014,
            )
        for side in [-1, 1]:
            curve = spline(
                [
                    (0.054, -0.177, 0.031),
                    (0.054 + side * 0.059, -0.18, 0.044),
                    (0.054 + side * 0.069, -0.19, 0.011),
                    (0.054, -0.191, 0.019),
                    (0.052 + side * 0.031, -0.191, -0.071),
                ],
                23,
            )
            tube("Waist tie", root, curve, 0.011, poplin, False, 10, 1)
    if who == "Pony":
        panel(
            "Ribbed band",
            edging,
            [(-0.29, 0.33, z) for z in (2.55, 3, 4, 5, 6, 7, 8)],
            0.009,
            0.001,
        )
        for z in [2.91, 3.59, 4.45, 5.48, 6.95]:
            stud(0.04, z, 0.016, 0.009, brass)
        panel(
            "Knit neckline", edging, [(-5.3, 5.3, z) for z in (7.6, 7.76, 8, 8.3)], 0.008, 0.002, 29
        )
    if who == "Bob":
        panel(
            "Gathered neck", edging, [(-5.1, 5.1, z) for z in [7.03, 7.43, 7.87]], 0.006, 0.001, 27
        )
        for v in np.linspace(-1, 1, 29):
            stud(3.18 * v, 5.48 + 1.76 * v * v, 0.014, 0.0058, poplin)
    if who in ("Bob", "Pony"):
        if s.name == "28d":
            mat = next(o.active_material for o in r.children if name(o) == "Trouser")
            if who == "Bob":
                panel(
                    "High waist", mat, [(-6.84, 6.84, z) for z in (1.68, 2, 2.42)], 0.011, 0.002, 41
                )
            else:
                # Same suiting on the underside and both thighs.
                shirt.data.materials.append(mat)
                for face in shirt.data.polygons:
                    if max(face.vertices) < 3 * 28:
                        face.material_index = len(shirt.data.materials) - 1
                panel(
                    "High waist", mat, [(-7.21, 7.21, z) for z in (1.35, 2, 2.44)], 0.011, 0.001, 41
                )
        panel("Belt", leather, [(-6.67, 6.67, 2.28), (-6.69, 6.69, 2.61)], 0.016, 0.002, 39)
        for a, b, c, d in [
            (-0.72, 0.72, 2.28, 2.317),
            (-0.72, 0.72, 2.58, 2.62),
            (-0.72, -0.601, 2.28, 2.62),
            (0.6, 0.72, 2.28, 2.62),
        ]:
            panel("Buckle", brass, [(a, b, c), (a, b, d)], 0.021, 0)
