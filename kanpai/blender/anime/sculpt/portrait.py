"""Standalone Lead portrait, drafted from the head in turn/refs/Lead.png.

Coordinates in this file are (front offset, profile column, row) in the
original 1312 x 1199 turnaround. No image planes, textures or camera drivers.
"""

from pathlib import Path
import sys, subprocess, tempfile
import bpy
import bmesh
import numpy as np
from mathutils import Vector
from math import pi

out = Path(sys.argv[sys.argv.index("--") + 1])
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
rng = np.random.default_rng(739)


def color(s):
    c = np.array(list(bytes.fromhex(s))) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def material(name, c, rough=0.5, shine=0.3, paint=False, sss=0, glow=0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = (*color(c), 1)
    nodes = mat.node_tree.nodes
    bsdf = nodes.get("Principled BSDF")

    def setv(k, v):
        bsdf.inputs[k].default_value = v

    setv("Base Color", mat.diffuse_color)
    setv("Roughness", rough)
    setv("Specular IOR Level", shine)
    if paint:
        attr = nodes.new("ShaderNodeVertexColor")
        attr.layer_name = "Tint"
        attr.location = (-480, 280)
        mat.node_tree.links.new(attr.outputs["Color"], bsdf.inputs["Base Color"])
    if sss:
        setv("Subsurface Weight", sss)
        setv("Subsurface Scale", 0.045)
    if glow:
        setv("Emission Color", mat.diffuse_color)
        setv("Emission Strength", glow)
    return mat


peach = material("Peach / painted", "ffbf94", 0.51, 0.24, True, 0.15)
skin = material("Ear rim", "ffb283", 0.55, 0.23, False, 0.12)
crease = material("Smile", "a34b38", 0.55, 0.16)
nostril = material("Nostril", "843f2a", 0.7, 0.05)
iris = material("Chestnut", "854426", 0.3, 0.3, True)
catch = material("Eye light", "fffdf6", 0.2, 0.2, False, 0, 1.5)
lash = material("Lash", "271211", 0.48, 0.18)
brow = material("Brow", "3e231a", 0.56, 0.2)
frames = material("Dark acetate", "452621", 0.32, 0.34)
brass = material("Hinge", "ffc368", 0.29, 0.44)
brass.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.7
hair = material("Umber", "271412", 0.54, 0.145)
clay = material("Maquette", "d3c9c1", 0.68, 0.18)
shirt = material("Poplin", "fff9ef")
jacket = material("Suit", "35334a", 0.73, 0.15)
tie = material("Silk", "ae4142", 0.41, 0.38)


def world(v):
    x, d, r = v
    return (x * 0.01, (625 - d) * 0.01, (142 - r) * 0.01)


def mesh(name, vs, fs, mat, tint=None, smooth=0):
    ob = bpy.data.objects.new(name, bpy.data.meshes.new(name))
    scene.collection.objects.link(ob)
    m = ob.data
    m.from_pydata([world(v) for v in vs], [], fs)
    bm = bmesh.new()
    bm.from_mesh(m)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(m)
    bm.free()
    m.materials.append(mat)
    m.polygons.foreach_set("use_smooth", np.ones(len(m.polygons), dtype=bool))
    if tint is not None:
        attr = m.color_attributes.new(name="Tint", type="BYTE_COLOR", domain="POINT")
        rgba = np.column_stack([np.array(tint), np.ones(len(vs))])
        attr.data.foreach_set("color", rgba.astype("f").ravel())
    if smooth:
        mod = ob.modifiers.new("Surface", "SUBSURF")
        mod.levels = mod.render_levels = smooth
    return ob


def panel(name, grid, mat, closed=True, tint=None, smooth=0, caps=False):
    vs = np.array(grid)
    n, w, _ = vs.shape
    fs = []
    for j in range(n - 1):
        for i in range(w if closed else w - 1):
            a = j * w + i
            b = j * w + (i + 1) % w
            fs.append((a, b, b + w, a + w))
    if caps:
        fs.extend([tuple(range(w)), tuple(range((n - 1) * w, n * w))])
    return mesh(
        name,
        vs.reshape(-1, 3),
        fs,
        mat,
        None if tint is None else np.array(tint).reshape(-1, 3),
        smooth,
    )


def oval(name, center, radii, mat, tilt=0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, location=world(center))
    ob = bpy.context.object
    ob.name = name
    ob.scale = np.array(radii) * 0.01
    ob.rotation_euler[1] = tilt
    ob.data.materials.append(mat)
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def line(name, pts, mat, width=1, loop=False):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.resolution_u = 5
    cu.bevel_resolution = 2
    cu.bevel_depth = width * 0.01
    cu.use_fill_caps = True
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(len(pts) - 1)
    for pt, val in zip(sp.bezier_points, pts):
        pt.co = world(val[:3])
        pt.radius = val[3] if len(val) > 3 else 1
        pt.handle_left_type = pt.handle_right_type = "AUTO"
    sp.use_cyclic_u = loop
    ob = bpy.data.objects.new(name, cu)
    scene.collection.objects.link(ob)
    cu.materials.append(mat)
    return ob


def smoothstep(t):
    a = np.clip(t, 0, 1)
    return a * a * (3 - 2 * a)


def profile(keys, x):
    # Hermite interpolation with monotonic slopes on nonuniform rows.
    x0, *vals = np.array(keys, dtype=float).T
    q = np.clip(x, x0[0], x0[-1])
    i = np.clip(np.searchsorted(x0, q) - 1, 0, len(x0) - 2)
    dx = x0[i + 1] - x0[i]
    f = (q - x0[i]) / dx
    for y in vals:
        s = np.diff(y) / np.diff(x0)
        d = np.where(s[:-1] * s[1:] > 0, 2 * s[:-1] * s[1:] / (s[:-1] + s[1:] + 1e-10), 0.0)
        dy = np.r_[s[0], d, s[-1]]
        yield y[i] + (y[i + 1] - y[i]) * smoothstep(f) + dx * f * (1 - f) * (
            (1 - f) * dy[i] - f * dy[i + 1]
        )


def bell(x, scale):
    return np.exp(-((x / scale) ** 2))


def blend(a, b, t):
    return a + (b - a) * np.asarray(t)[..., None]


# Row, half width (without ears), front tangent before relief, occiput.
skull = [
    (38, 5, 635, 620),
    (50, 37, 672, 582),
    (75, 55, 698, 555),
    (96, 59, 706, 550),
    (110, 60.5, 708, 551),
    (123, 60, 706, 554),
    (139, 57, 703, 559),
    (153, 55, 704, 566),
    (168, 53.6, 705, 579),
    (182, 50.8, 706, 596),
    (195, 46.4, 706, 619),
    (204, 40.8, 705.6, 636),
    (211, 33.5, 706, 648),
    (218, 24, 706, 660),
    (224, 13, 702, 671),
    (226.5, 6, 697, 676),
    (227.1, 1, 688, 686),
]


def smile(x):
    return 191 - 2.65 * (x / 23) ** 2 - 2.48 * (x / 25) ** 6


def relief(x, r):
    a = np.abs(x)
    g = lambda cx, cy, w, h: bell((a - cx), w) * bell(r - cy, h)
    d = 3.1 * g(26, 117, 22, 9) - 5 * g(24, 140, 17, 11) + 4.6 * g(32, 165, 17, 14)
    d += 6.6 * g(0, 149, 6.9, 18) + 13.2 * g(0, 170.3, 9.7, 9.5) + 4.1 * g(0, 162, 7.2, 11)
    d += 9.1 * g(8.0, 173.4, 4.45, 4.75) + 4.5 * g(0, 177, 4.3, 4) - 1.5 * g(6.2, 176, 2.3, 1.35)
    d += 2.9 * g(0, 189, 18, 11) - 0.75 * g(0, 183, 2.5, 5)
    v = r - smile(x)
    d += (2.1 * bell(v + 1.65, 2.12) + 2.5 * bell(v - 2.3, 2.8) - 1.2 * bell(v, 0.86)) * bell(a, 16)
    d -= 2 * g(25, 186.5, 3.2, 3) - 1.2 * g(0, 216, 15, 8)
    d -= 1.0 * g(0, 201, 11, 4.6)
    return d


def front(x, r):
    w, f, b = profile(skull, r)
    c = np.sqrt(np.maximum(0, 1 - (x / w) ** 2))
    return (f + b) * 0.5 + (f - b) * 0.5 * c**0.72 + relief(x, r) * smoothstep(c / 0.6)


def head():
    a = np.linspace(-pi, pi, 176, endpoint=False)
    r = np.r_[
        np.linspace(38, 100, 16, endpoint=False),
        np.linspace(100, 222, 128, endpoint=False),
        224,
        225,
        226,
        226.8,
        227.1,
    ][:, None]
    w, f, b = profile(skull, r)
    x = w * np.sin(a)
    c = np.cos(a)
    d = (
        (f + b) * 0.5
        + (f - b) * 0.5 * np.where(c > 0, np.abs(c) ** 0.72, c)
        + relief(x, r) * smoothstep(c / 0.6)
    )
    # Narrow the chin underside toward the throat.
    z = r - 1.45 * smoothstep((r - 192) / 28) * (1 - np.clip(c, 0, 1))
    xx = np.abs(x)
    g = lambda cx, cy, sx, sy: bell(xx - cx, sx) * bell(z - cy, sy) * smoothstep(c / 0.6)
    tint = blend(
        color("ffb784"), color("ff815f"), 0.78 * g(34, 165, 19, 15) + 0.55 * g(0, 173, 12, 10)
    )
    tint = blend(tint, color("cf7352"), 0.34 * g(25, 137, 18, 16) + 0.28 * g(6, 176, 4, 2))
    tint = blend(
        tint, color("e34b41"), 0.94 * bell(z - smile(xx), 4.05) * bell(xx, 21) * smoothstep(c / 0.6)
    )
    panel(
        "Head / malar pads, philtrum and chin",
        np.stack([x, d, z], -1),
        peach,
        tint=tint,
        caps=True,
        smooth=1,
    )
    for s in [-1, 1]:

        def trace(x, r, offset=0):
            return (s * x, front(x, r) + offset, r)

        line(
            "Naris",
            [
                (*trace(x, r, 0.97), w)
                for x, r, w in [
                    (3.6, 177.6, 0.13),
                    (5.8, 176.0, 0.89),
                    (7.6, 175.8, 0.84),
                    (9.3, 176.2, 0.12),
                ]
            ],
            nostril,
        )
        oval("Smile corner", trace(24.8, 186.4), (1.18, 1.02, 1.12), crease)
    line(
        "Lip seam",
        [
            (x, front(x, smile(x)) + 0.37, smile(x), 0.54 + 0.31 * (x / 25) ** 2)
            for x in np.linspace(-25, 25, 41)
        ],
        crease,
    )
    # Independent pinna with raised outer helix and inner fold.
    for s in [-1, 1]:
        # Build the bowl and rolled rim in an oblique local frame so the
        # folds survive in profile as well as in the front projection.
        def ear(u, v, h):
            return (
                s * (60 + u * 0.67 + h * 0.74 - v * 0.28),
                625 - u * 0.74 + h * 0.67 + v * 0.13,
                166 + v,
            )

        grid = []
        tints = []
        for rho, height, shade in [
            (0.02, 1.5, 0.69),
            (0.32, 1.6, 0.62),
            (0.52, 4, 0.56),
            (0.66, 7.2, 0.3),
            (0.75, 6.4, 0.37),
            (0.84, 9.4, 0.12),
            (0.92, 9.1, 0.06),
            (1, 6, 0.04),
            (1, 2, 0.12),
            (0.9, -3, 0.16),
            (0.6, -8, 0.26),
            (0.02, -9, 0.32),
        ]:
            grid.append([])
            tints.append([])
            for a in np.linspace(-pi, pi, 48, endpoint=False):
                v = 22.8 * rho * np.sin(a)
                u = (16.8 - 0.15 * v) * rho * np.cos(a)
                lobe = smoothstep((v - 9) / 11)
                grid[-1].append(ear(u, v, height + lobe * 2.1))
                tints[-1].append(blend(color("ffb278"), color("ba4523"), shade * (1 - lobe)))
        panel("Pinna / concha and helix", grid, peach, tint=tints, caps=True, smooth=1)
        for fold in [
            [
                (-8, 11, 6, 0.28),
                (-5, 6, 6, 1.76),
                (-4, -2, 5.3, 1.77),
                (-1, -6, 5.3, 1.71),
                (6, -8, 6, 0.17),
            ],
            [(-4, -1, 5, 0.2), (1, 2, 4, 1.1), (3, 6, 4, 0.27)],
        ]:
            line("Antihelix", [(*ear(u, v, h), t) for u, v, h, t in fold], skin)
        oval("Earlobe", ear(-2, 16, 3), (8, 8, 7.3), skin)


head()


def eyes(s):
    def rim(t):
        u = np.cos(t)
        return 24 + 13.8 * u, 143 + 0.14 * u - np.sin(t) * (8.78 + 1.43 * np.sin(t))

    def bulge(x, r):
        return front(s * x, r) + 10.8 * (
            1 - ((x - 24) / 13.8) ** 2 - ((143 + 0.28 * (x - 24) / 13.8 - r) / 10) ** 2
        )

    t = np.linspace(0, 2 * pi, 112, endpoint=False)
    rad = np.linspace(0.001, 1, 52)[:, None]
    xx, rr = rim(t)
    x = 24 + (xx - 24) * rad
    r = 143 + (rr - 143) * rad
    d = front(x, r) + 10.8 * (1 - rad**2) + 0.15
    # The exposed cornea is an independent curved patch fitted to both lids.
    dx = x - 22.65
    z = r - 142.35
    u = np.sqrt(dx**2 + (z * 0.91) ** 2)
    theta = np.arctan2(z, dx)
    pigment = (
        0.12
        + 0.59 * smoothstep((z + 6) / 14)
        + 0.12 * np.cos(47 * theta + u * 0.44) * smoothstep(u / 10)
    )
    chestnut = blend(color("421a0e"), color("b26027"), pigment)
    chestnut = blend(chestnut, color("28110a"), smoothstep((u - 6.7) / 1.4))
    chestnut = blend(chestnut, color("140904"), 1 - smoothstep((u - 5.04) / 0.47))
    white = blend(color("fff8ec"), color("edb69d"), 0.53 * smoothstep((rad - 0.75) / 0.25))
    tint = blend(chestnut, white, smoothstep((u - 8.1) / 0.55))
    panel("Eye / painted iris", np.stack([s * x, d, r], -1), iris, tint=tint, smooth=1)
    for ex, ey, size in [(22.65 - s * 2.65, 138.6, 1.55), (22.65 + s * 3.7, 144.2, 0.5)]:
        oval("Pin light", (s * ex, bulge(ex, ey) - 0.03, ey), (size, 0.52 * size, size), catch)
    # Rolling lid margins.
    for k in [1, -1]:
        a = np.linspace(0, k * pi, 37)
        x, r = rim(a)
        hump = np.sin(a)
        grid = []
        for off, height in [
            (0, 0.37),
            (0.45, 1.16),
            (1.4, 1.71),
            (2.45, 1.12),
            (3.8, 0.22),
            (5, -0.27),
        ]:
            X = x + off * np.cos(a) * 0.65
            R = r - off * hump
            grid.append(
                np.stack([s * X, front(X, R) + height * (0.23 + 0.77 * np.abs(hump)), R], -1)
            )
        panel("Upper lid" if k > 0 else "Lower lid", grid, skin, False, smooth=1)
        if k > 0:
            line(
                "Upper lashes",
                [
                    (
                        s * i,
                        front(i, j) + 0.97,
                        j,
                        0.27 + 1.29 * abs(np.sin(h)) ** 0.65 + 0.24 * np.cos(h),
                    )
                    for i, j, h in zip(x[::3], r[::3], a[::3])
                ],
                lash,
            )
    pts = [
        (9.7, 118, 0.55),
        (12, 115.2, 3),
        (19, 113.3, 4.05),
        (27, 113, 4.45),
        (35, 114.2, 3.3),
        (41, 119.3, 0.1),
    ]
    line("Brow arch", [(s * x, front(x, r) + 0.77, r, t) for x, r, t in pts], brow)
    for j in range(7):
        line(
            "Brow taper",
            [
                (
                    s * (x + j * 0.28),
                    front(x + j * 0.28, r + v) + 0.7 + (t * 0.7),
                    r + v,
                    0.15 if i in [0, 5] else 0.31,
                )
                for i, (x, r, t) in enumerate(pts)
                for v in [(j - 3) * 0.84]
            ],
            brow,
        )
    pts = [
        (4.4, 140, 1.68),
        (7, 133, 1.72),
        (12, 130, 1.69),
        (28, 128.5, 1.73),
        (45, 130.2, 1.73),
        (51, 134, 1.52),
        (50, 145, 1.24),
        (46, 157, 1.17),
        (35, 160.7, 1),
        (17, 160, 1),
        (9, 156.3, 1.2),
    ]

    def bridge(x, r):
        return (s * x, 715 - 0.0051 * x * x + 0.03 * (r - 140), r)

    line("Acetate rim", [(*bridge(x, r), w) for x, r, w in pts], frames, loop=True)
    oval("Hinge block", bridge(51.4, 133.6), (3.25, 3.5, 3.3), frames)
    oval("Rivet", (s * 51.6, 704.6, 133.6), (2.51, 1.02, 1.12), brass)
    line(
        "Temple",
        [
            (s * x, y, r, t)
            for x, y, r, t in [
                (52, 702, 133, 2.3),
                (55, 694, 132.6, 2.35),
                (58, 676, 133, 2.12),
                (59, 650, 135, 1.96),
                (60, 627, 140, 1.8),
                (60, 613, 146, 1.54),
            ]
        ],
        frames,
    )


for s in (-1, 1):
    eyes(s)
line(
    "Bridge",
    [
        (-6.4, 715.5, 140, 1.7),
        (-4.3, 716.1, 136.4, 2.55),
        (0, 716.65, 135.6, 2.15),
        (4.3, 716.1, 136.4, 2.55),
        (6.4, 715.5, 140, 1.7),
    ],
    frames,
)


def torso():
    a = np.linspace(0, 2 * pi, 70, endpoint=False)
    for name, mat, rows in [
        (
            "Neck",
            skin,
            [
                (179, 38, 631, 32),
                (220, 32, 631, 33),
                (245, 32, 631, 33),
                (266, 43, 630, 36),
                (282, 48, 621, 30),
            ],
        ),
        (
            "Shoulders",
            jacket,
            [
                (240, 35, 629, 35),
                (251, 47, 628, 38),
                (264, 56, 626, 40),
                (276, 112, 625, 42),
                (285, 146, 624, 53),
                (295, 157, 622, 55),
                (330, 155, 624, 55),
            ],
        ),
        (
            "Collar",
            shirt,
            [
                (226, 33, 631, 34),
                (229, 36.5, 631, 37),
                (244, 40, 631, 41),
                (261, 43, 631, 49),
                (273, 25, 663, 15),
                (310, 6, 676, 5),
            ],
        ),
    ]:
        grid = []
        for r, w, d, h in rows:
            grid.append(
                [
                    (
                        w * np.sin(t),
                        d + h * np.cos(t),
                        r + (max(np.cos(t), 0) ** 4 * 13 if name == "Collar" else 0),
                    )
                    for t in a
                ]
            )
        panel(name, grid, mat, caps=True, smooth=2)
    for s in [-1, 1]:
        patch = mesh(
            "Collar point",
            [
                (s * x, d, r)
                for x, d, r in [
                    (0, 670, 241),
                    (26, 658, 232),
                    (38, 644, 229),
                    (41, 649, 246),
                    (26, 677, 271),
                    (8, 682, 252),
                ]
            ],
            [(0, 1, 5), (1, 2, 3, 4, 5)],
            shirt,
        )
        patch.modifiers.new("Fold", "SOLIDIFY").thickness = 0.019
        bevel = patch.modifiers.new("Round", "BEVEL")
        bevel.width = 0.008
        bevel.segments = 3
        patch = mesh(
            "Lapel",
            [
                (s * x, d, r)
                for x, d, r in [
                    (37, 646, 238),
                    (54, 646, 260),
                    (54, 660, 257),
                    (69, 660, 273),
                    (14, 689, 312),
                    (31, 679, 273),
                ]
            ],
            [(0, 1, 2, 5), (2, 3, 4, 5)],
            jacket,
        )
        patch.modifiers.new("Facing", "SOLIDIFY").thickness = 0.029
    oval("Knot", (0, 681, 261), (10, 8, 10), tie)
    oval("Tie", (0, 682, 299), (10, 5, 31), tie)


torso()


def foundation():
    # Wrap from nape to part. A dipping temple and a cutout for the ear.
    a = np.linspace(-pi, pi, 128, endpoint=False)
    contour = [
        (-180, 221),
        (-153, 216),
        (-122, 201),
        (-109, 187),
        (-103, 158),
        (-96, 140),
        (-82, 141),
        (-71, 168),
        (-64, 137),
        (-52, 117),
        (-31, 98),
        (-12, 80),
        (-5, 81),
        (2, 79.8),
        (10, 81),
        (18, 79.5),
        (32, 87),
        (47, 103),
        (61, 135),
        (70, 168),
        (81, 142),
        (96, 140),
        (105, 158),
        (111, 189),
        (132, 211),
        (160, 219),
        (180, 221),
    ]
    (bottom,) = profile(contour, np.degrees(a))
    r = 29 + (bottom - 29) * np.linspace(0, 1, 54)[:, None]
    w, f, b = profile(
        [
            (29, 2, 627, 621),
            (41, 44, 669, 574),
            (64, 69, 702, 546),
            (87, 81, 708, 538),
            (109, 83, 709, 536),
            (134, 78, 700, 538),
            (159, 69, 692, 546),
            (188, 57, 685, 569),
            (210, 43, 668, 590),
            (223, 34, 659, 598),
        ],
        r,
    )
    c = np.cos(a)
    x = w * np.sin(a)
    d = 0.5 * (b + f) + 0.5 * (f - b) * np.where(c > 0, np.abs(c) ** 0.72, c)
    grid = np.stack([x, d, r], -1)
    grid = np.concatenate([grid, [(grid[-1] - [0, 625, 120]) * 0.85 + [0, 625, 120]]])
    cap = panel("Hair / foundation", grid, hair, smooth=1)
    mod = cap.modifiers.new("Undercut", "SOLIDIFY")
    mod.thickness = 0.035


foundation()


def unit(v):
    return v / np.maximum(1e-8, np.linalg.norm(v, axis=-1, keepdims=True))


swatches = [
    material("Espresso %02d" % i, c, 0.42 + 0.015 * i, 0.245)
    for i, c in enumerate(["3b2019", "44261d", "4d2b1f", "542f23", "371e19", "462821"])
]
streaks = [
    material("Fibre %02d" % i, c, 0.37, 0.31)
    for i, c in enumerate(["5c3627", "6e402e", "37211b", "46281f", "2a1510"])
]


def lock(path, idx, depth=0.63, fibres=7):
    arr = np.array(path, float)
    lengths = np.r_[0, np.cumsum(np.linalg.norm(np.diff(arr[:, :3], axis=0), axis=1))]
    u = np.linspace(0, lengths[-1], 27)
    x, d, z, w = profile(np.column_stack((lengths, arr)), u)
    # Tangent and outward vectors for an elliptical, slightly fluted ribbon.
    # Continue the leftward part around the occiput, with uneven tips.
    back = smoothstep((605 - d) / 62)
    flow = back * (0.19 * np.cos((z - 32) / 25.0) + 0.043 * np.sin(1.8 * idx))
    x, d = x * np.cos(flow) - (d - 625) * np.sin(flow), 625 + x * np.sin(flow) + (d - 625) * np.cos(
        flow
    )
    z += back * (0.11 * x + 4.25 * np.sin(idx * 2.12))
    v = np.stack([x, d, z], -1)
    t = unit(np.gradient(v, axis=0))
    b = unit(np.cross(t, (v - [0, 625, 113]) * [1.15, 1, 1]))
    n = unit(np.cross(b, t))
    a = np.linspace(0, 2 * pi, 18, endpoint=False)[None, :]
    phase = np.sin(u / u[-1] * pi)[:, None]

    def strand(alpha, lift=0):
        facet = 1 + 0.076 * np.cos(alpha * 7 + phase * 2) + 0.041 * np.cos(alpha * 4)
        return v[:, None] + (w[:, None, None] * facet[..., None] + lift) * (
            b[:, None] * np.sin(alpha)[..., None] + depth * n[:, None] * np.cos(alpha)[..., None]
        )

    panel("Groom / sweep", strand(a), swatches[idx % len(swatches)], smooth=1, caps=True)
    for i in range(fibres + 5):
        rad = 0.11 + 0.2 * rng.random()
        q = rng.uniform(-1.17, 1.17) + phase * rng.uniform(-0.31, 0.31)
        vs = strand(q, rng.uniform(0.03, 0.43))[:, 0]
        pts = [(*p, abs(float(np.sin(j * pi / 13))) ** 0.55) for j, p in enumerate(vs[::2])]
        line("Comb", pts, streaks[(i + idx) % 5], rad)
    if fibres > 6:
        pts = [
            (*p, wgt)
            for p, wgt in zip(
                strand(0.6 + phase * 0.32, 2.8)[::2, 0], np.sin(np.linspace(0, pi, 14)) ** 0.5
            )
        ]
        line("Loose ends", pts, swatches[(idx + 1) % 6], 0.27)


# The hero sweep starts at the off-centre part, passes above the forehead
# and falls towards the left temple. Width is measured across each lock.
sweeps = [
    [
        (20, 693, 83, 1),
        (17, 705, 69, 10),
        (7, 712, 61, 14),
        (-11, 710, 65, 15),
        (-31, 704, 86, 14),
        (-48, 693, 110, 10),
        (-80, 670, 135, 0.2),
    ],
    [
        (23, 688, 78, 3),
        (18, 707, 54, 11),
        (-2, 708, 41, 14),
        (-27, 700, 48, 15),
        (-53, 684, 72, 15),
        (-75, 660, 92, 7),
        (-87, 643, 87, 2),
        (-88, 638, 78, 0.2),
    ],
    [
        (14, 700, 65, 4),
        (-4, 707, 55, 10),
        (-28, 705, 65, 13),
        (-54, 694, 95, 11),
        (-77, 674, 108, 6),
        (-90, 658, 106, 1.5),
        (-96, 652, 106, 0.1),
    ],
    [
        (27, 674, 70, 3),
        (23, 689, 48, 11),
        (7, 683, 35, 12),
        (-18, 669, 35, 12),
        (-48, 653, 50, 13),
        (-68, 633, 52, 4),
        (-67, 621, 40, 0.15),
    ],
    [
        (24, 689, 73, 1),
        (36, 696, 63, 12),
        (50, 697, 70, 12),
        (64, 687, 91, 11),
        (77, 671, 108, 7),
        (84, 656, 117, 0.1),
    ],
    [
        (23, 687, 77, 0.2),
        (39, 697, 78, 8),
        (51, 690, 92, 10),
        (62, 679, 114, 9),
        (74, 662, 129, 6),
        (78, 648, 144, 0.1),
    ],
    [
        (28, 682, 69, 2),
        (40, 677, 54, 9),
        (56, 663, 62, 12),
        (72, 652, 83, 11),
        (82, 638, 98, 4),
        (82, 626, 114, 0.2),
    ],
    [
        (-21, 699, 71, 3),
        (-36, 700, 100, 9),
        (-57, 685, 119, 9),
        (-82, 661, 124, 6),
        (-88, 647, 121, 0.1),
    ],
    [(-35, 690, 91, 3), (-51, 690, 112, 5), (-71, 679, 128, 6), (-82, 661, 146, 0.14)],
]
for i, p in enumerate(sweeps):
    lock(p, [1, 2, 0, 3, 1, 0, 2, 5, 1][i], 0.64, 12)
for s in [-1, 1]:
    for j, p in enumerate(
        [
            [
                (4, 676, 48, 7),
                (17, 682, 50, 12),
                (31, 687, 55, 10),
                (46, 680, 69, 8),
                (52, 671, 86, 0.3),
            ],
            [
                (5, 540, 106, 1),
                (3, 531, 122, 10),
                (5, 535, 137, 11),
                (19, 538, 152, 8),
                (19, 547, 166, 0.12),
            ],
            [
                (6, 650, 37, 4),
                (8, 614, 33, 12),
                (10, 584, 43, 12),
                (5, 558, 57, 12),
                (-1, 538, 88, 10),
                (-5, 531, 116, 0.2),
            ],
            [
                (9, 551, 74, 5),
                (11, 534, 98, 13),
                (25, 532, 118, 10),
                (40, 538, 129, 6),
                (49, 546, 126, 0.1),
            ],
            [
                (56, 665, 77, 1),
                (68, 656, 83, 9),
                (73, 634, 88, 10),
                (75, 611, 84, 9),
                (67, 591, 73, 0.1),
            ],
            [
                (47, 668, 56, 4),
                (62, 653, 72, 10),
                (72, 638, 74, 9),
                (73, 618, 70, 6),
                (63, 605, 56, 0.2),
            ],
            [
                (13, 672, 49, 2),
                (36, 654, 43, 10),
                (53, 632, 54, 13),
                (65, 599, 68, 11),
                (65, 586, 83, 9),
                (57, 568, 91, 1),
            ],
            [
                (34, 677, 55, 3),
                (60, 653, 60, 10),
                (71, 630, 68, 12),
                (75, 606, 78, 11),
                (65, 583, 85, 6),
                (51, 568, 80, 0.1),
            ],
            [
                (44, 670, 72, 2),
                (62, 652, 82, 10),
                (78, 628, 81, 12),
                (79, 609, 95, 12),
                (61, 573, 100, 7),
                (41, 548, 110, 0.1),
            ],
            [
                (70, 642, 89, 0.5),
                (80, 622, 101, 6),
                (80, 597, 102, 7),
                (62, 571, 101, 6),
                (47, 551, 89, 0.1),
            ],
            [
                (27, 669, 42, 1),
                (41, 641, 40, 10),
                (44, 619, 43, 10),
                (39, 593, 49, 9),
                (24, 566, 49, 0.2),
            ],
            [
                (26, 691, 69, 3),
                (44, 679, 54, 9),
                (58, 657, 63, 10),
                (70, 641, 71, 5),
                (76, 624, 68, 0.1),
            ],
            [
                (12, 684, 63, 2),
                (15, 670, 47, 9),
                (11, 650, 38, 10),
                (7, 626, 34, 10),
                (13, 600, 44, 6),
                (22, 583, 40, 0.2),
            ],
            [(46, 657, 105, 8), (57, 663, 128, 10), (58, 655, 152, 6), (54, 650, 173, 0.1)],
            [
                (47, 676, 83, 2),
                (63, 672, 103, 12),
                (73, 645, 119, 13),
                (74, 604, 137, 12),
                (66, 572, 153, 6),
                (59, 566, 176, 0.1),
            ],
            [
                (60, 671, 93, 4),
                (75, 650, 104, 12),
                (81, 617, 110, 12),
                (74, 581, 119, 11),
                (53, 550, 140, 9),
                (48, 551, 164, 0.1),
            ],
            [
                (43, 666, 64, 1),
                (66, 653, 79, 12),
                (79, 626, 90, 13),
                (73, 595, 91, 12),
                (54, 565, 88, 9),
                (35, 548, 77, 0.1),
            ],
            [
                (32, 680, 60, 1),
                (47, 652, 49, 11),
                (55, 621, 57, 14),
                (51, 585, 68, 13),
                (31, 556, 77, 6),
                (8, 546, 68, 0.1),
            ],
            [
                (55, 623, 130, 1),
                (66, 606, 145, 9),
                (59, 595, 164, 12),
                (51, 603, 193, 10),
                (43, 619, 209, 0.12),
            ],
            [
                (70, 611, 129, 2),
                (69, 593, 146, 10),
                (57, 578, 169, 10),
                (42, 581, 197, 10),
                (32, 598, 222, 0.1),
            ],
            [
                (69, 585, 112, 2),
                (59, 562, 135, 12),
                (49, 554, 161, 12),
                (34, 572, 185, 10),
                (24, 599, 222, 0.2),
            ],
            [
                (19, 652, 44, 8),
                (33, 614, 42, 14),
                (38, 574, 61, 13),
                (49, 552, 93, 13),
                (33, 540, 124, 6),
                (9, 531, 137, 0.2),
            ],
            [
                (5, 624, 36, 1),
                (17, 592, 39, 11),
                (22, 558, 64, 13),
                (14, 537, 103, 14),
                (6, 535, 138, 0.2),
            ],
            [
                (4, 541, 77, 2),
                (21, 536, 102, 12),
                (44, 542, 128, 11),
                (47, 556, 153, 9),
                (38, 565, 165, 0.1),
            ],
            [
                (55, 551, 124, 1),
                (38, 538, 139, 14),
                (19, 538, 157, 11),
                (7, 562, 185, 10),
                (4, 597, 219, 0.1),
            ],
            [
                (35, 543, 130, 1),
                (13, 531, 141, 11),
                (0, 542, 161, 13),
                (-9, 561, 188, 10),
                (-12, 590, 223, 0.1),
            ],
        ]
    ):
        lock([(s * x, d, r, w) for x, d, r, w in p], (j + 4 + int(s > 0)) % 6, 0.63, 7)
for j, stripe in enumerate(
    [
        [
            (-5, 600, 45, 1),
            (-13, 563, 60, 12),
            (-31, 534, 89, 15),
            (-18, 528, 115, 13),
            (13, 532, 136, 9),
            (34, 536, 140, 0.12),
        ],
        [
            (-27, 566, 56, 3),
            (-24, 546, 78, 9),
            (-6, 529, 94, 12),
            (19, 524, 117, 12),
            (32, 533, 149, 0.1),
        ],
        [
            (17, 549, 60, 1),
            (34, 536, 86, 11),
            (47, 535, 106, 10),
            (56, 541, 133, 9),
            (49, 546, 158, 0.1),
        ],
        [
            (-33, 537, 97, 1),
            (-18, 526, 131, 12),
            (5, 533, 147, 10),
            (16, 557, 178, 11),
            (13, 588, 221, 0.2),
        ],
        [
            (-49, 546, 131, 1),
            (-35, 536, 151, 9),
            (-13, 541, 164, 10),
            (-3, 561, 180, 10),
            (-8, 594, 222, 0.16),
        ],
    ]
):
    lock(stripe, [0, 1, 5, 4, 0][j], 0.59, 10)
for pts in [
    [
        (-19, 691, 30, 0.4),
        (-48, 679, 54, 0.79),
        (-69, 669, 66, 0.75),
        (-85, 655, 69, 0.55),
        (-89, 641, 61, 0.06),
    ],
    [(-23, 670, 29, 0.5), (1, 678, 23, 0.74), (21, 677, 30, 0.55), (34, 670, 57, 0.2)],
    [(-66, 676, 85, 0.4), (-88, 659, 98, 1), (-96, 642, 117, 0.58), (-93, 632, 130, 0.08)],
    [(34, 680, 56, 0.2), (52, 674, 53, 0.62), (70, 663, 70, 0.41), (76, 654, 92, 0.08)],
    [(57, 690, 84, 0.25), (77, 673, 97, 0.65), (88, 654, 115, 0.42), (85, 645, 125, 0.07)],
    [(-67, 682, 99, 0.6), (-85, 676, 106, 0.76), (-96, 661, 103, 0.49), (-98, 650, 93, 0.09)],
    [(26, 696, 66, 0.3), (25, 706, 39, 0.54), (5, 696, 26, 0.52), (-12, 689, 21, 0.05)],
    [(-39, 697, 95, 0.3), (-55, 701, 110, 0.77), (-79, 689, 119, 0.4), (-87, 685, 114, 0.14)],
]:
    line("Flyaway", pts, swatches[3], 0.59)
line(
    "Fine fringe",
    [
        (6, 711, 60, 0.4),
        (-12, 710, 70, 1),
        (-24, 706, 96, 0.91),
        (-38, 701, 119, 0.48),
        (-55, 693, 128, 0.02),
    ],
    swatches[0],
    0.83,
)


def aim(ob, target=(0, 625, 137)):
    ob.rotation_euler = (Vector(world(target)) - ob.location).to_track_quat("-Z", "Y").to_euler()


def light(name, location, power, size, c):
    lamp = bpy.data.lights.new(name, "AREA")
    lamp.energy = power
    lamp.shape = "DISK"
    lamp.size = size
    lamp.color = color(c)
    ob = bpy.data.objects.new(name, lamp)
    scene.collection.objects.link(ob)
    ob.location = location
    aim(ob)


light("Softbox", (-3.4, -4.7, 4.2), 490, 3.9, "fff3e8")
light("Bounce", (3.6, -3, 1.5), 205, 4.3, "fff3eb")
light("Warm edge", (-1.9, 2.2, 2.4), 415, 2.6, "ffbc87")
light("Cool strip", (3, 2.5, 3.4), 590, 2.75, "d4e2ff")
scene.world = bpy.data.worlds.new("Porcelain")
scene.world.color = (0.38, 0.38, 0.42)
scene.render.engine = "CYCLES"
scene.cycles.samples = 5 if "save" not in sys.argv else 14
scene.cycles.use_denoising = False
scene.cycles.max_bounces = 3
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.render.image_settings.file_format = "PNG"
scene.render.resolution_x = scene.render.resolution_y = int(sys.argv[sys.argv.index("--") + 2])
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.use_persistent_data = True
camera = bpy.data.cameras.new("Shape review")
camera.type = "ORTHO"
camera.ortho_scale = 2.67
ob = bpy.data.objects.new("Shape review", camera)
scene.collection.objects.link(ob)
scene.camera = ob


def view(degrees):
    t = np.radians(degrees)
    ob.location = (-8 * np.sin(t), -8 * np.cos(t), 0.085)
    aim(ob, (0, 625, 133.5))


view(0)
bpy.ops.object.select_all(action="DESELECT")
if "save" in sys.argv:
    axis = bpy.data.objects.new("Turntable / camera", None)
    scene.collection.objects.link(axis)
    ob.parent = axis
    scene.render.fps = 25
    scene.frame_start = 1
    scene.frame_end = 150
    scene.render.resolution_percentage = 100
    for frame, turn in [(1, 0), (151, -2 * pi)]:
        axis.rotation_euler[2] = turn
        axis.keyframe_insert("rotation_euler", index=2, frame=frame)
    for fcu in axis.animation_data.action.fcurves:
        for key in fcu.keyframe_points:
            key.interpolation = "LINEAR"
    scene.frame_set(1)
    bpy.context.preferences.filepaths.save_version = 0
    scene.render.filepath = "//turntable/"
    scene.render.film_transparent = False
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_perspective = "CAMERA"
            area.spaces.active.overlay.show_overlays = False
            area.spaces.active.shading.color_type = "MATERIAL"
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "Lead.blend"), compress=True)
scene.render.film_transparent = True
for angle in sys.argv[sys.argv.index("--") + 3 :]:
    if angle == "save":
        continue
    view(int(angle.strip("c")))
    bpy.context.view_layer.material_override = clay if "c" in angle else None
    scene.render.filepath = str(out / (angle + ".png"))
    dest = scene.render.filepath
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        scene.render.filepath = str(tmp / "pass.exr")
        fmt = scene.render.image_settings
        fmt.file_format = "OPEN_EXR"
        fmt.color_depth = "16"
        fmt.color_mode = "RGBA"
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(scene.render.filepath)
        w, h = im.size
        rgba = np.empty((h, w, 4), "f")
        im.pixels.foreach_get(rgba.ravel())
        rgb = rgba[:, :, :3] + (1 - rgba[:, :, 3:]) * [0.925, 0.952, 1.019]
        np.save(tmp / "hdr.npy", np.ascontiguousarray(rgb, dtype="f"))
        subprocess.run(
            [
                "python3",
                str(Path(__file__).resolve().parents[1] / "denoise.py"),
                str(tmp / "hdr.npy"),
                str(tmp / "rgb.npy"),
            ],
            check=True,
        )
        cleaned = np.load(tmp / "rgb.npy")
        rgba[:, :, :3] = 0.94 * cleaned + 0.06 * np.minimum(rgb, cleaned * 1.9 + 0.09)
        rgba[:, :, 3] = 1
        im.pixels.foreach_set(rgba.ravel())
        fmt.file_format = "PNG"
        fmt.color_depth = "8"
        fmt.color_mode = "RGB"
        im.save_render(dest, scene=scene)
        bpy.data.images.remove(im)
