"""Build the standalone Lead portrait or a singing head with --actor.

Coordinates in this file are (front offset, profile column, row) in the
original 1312 x 1199 turnaround. No image planes, textures or camera drivers.
"""

from pathlib import Path
import sys
import bpy
import bmesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
import eyelids, acting
from exposure import render
import numpy as np
from mathutils import Vector
import math
from math import pi

out = Path(sys.argv[sys.argv.index("--") + 1])
out.mkdir(parents=True, exist_ok=True)
# The standalone Lead study keeps its original build and camera.
cast_mode = "--actor" in sys.argv
if cast_mode:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "company"))
    import actors, mouth

    who = sys.argv[sys.argv.index("--actor") + 1]
    P = sys.modules[__name__]
else:
    who = "Lead"
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
controls = bpy.data.objects.new("Face controls", None)
scene.collection.objects.link(controls)
controls.empty_display_size = 0.075
controls.location = (0, 0, 1.4)
for channel, low in [("blink", 0), ("look_x", -1), ("look_up", -1), ("smile", -1), ("brows", -1)]:
    controls[channel] = 0.0
    controls.id_properties_ui(channel).update(min=float(low), max=1.0, default=0.0)

if cast_mode:
    for channel in ("jaw", "wide", "round"):
        controls[channel] = 0.0
        controls.id_properties_ui(channel).update(min=0.0, max=1.0, default=0.0)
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


peach = material("Peach / painted", "ffbf94", 0.361, 0.31, True, 0.117)
skin = material("Ear rim", "ffb283", 0.55, 0.23, False, 0.12)
crease = material("Smile", "8d4129", 0.55, 0.16)
nostril = material("Nostril", "8c412c", 0.7, 0.05)
brow = material("Brow", "3e231a", 0.56, 0.2)
frames = material("Dark acetate", "3b211d", 0.36, 0.27)
brass = material("Hinge", "ffc368", 0.29, 0.44)
brass.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 0.7
hair = material("Umber", "291612", 0.54, 0.115)
# A diffuse undercoat prevents a continuous grazing reflection beneath
# the fine sideburns, while the individual wisps keep their anisotropy.
undercoat = hair.node_tree.nodes.new("ShaderNodeBsdfDiffuse")
undercoat.inputs[0].default_value = hair.diffuse_color
undercoat.location = (30, -500)
hair.node_tree.links.new(undercoat.outputs[0], hair.node_tree.nodes.get("Material Output").inputs[0])
clay = material("Maquette", "d3c9c1", 0.68, 0.18)
shirt = material("Poplin", "fff9ef")
jacket = material("Suit", "35334a", 0.73, 0.15)
tie = material("Silk", "ae4142", 0.41, 0.38)


hair_space = False


def world(v):
    x, d, r = v
    if hair_space and who == "Lead":
        # Correct for crown projection in profile and for the asymmetrical part.
        def sat(x):
            x = min(max(x, 0), 1)
            return x * x * (3 - 2 * x)

        high = sat((95 - r) / 62)
        rear = sat((650 - d) / 114)
        front = sat((d - 631) / 74)
        width = 1 - high * (0.225 if x > 0 else 0.155)
        x = x * width - 3.25 * sat((r - 30) / 55) + (-1.1 if x > 0 else -1.7) * high
        d += rear * (12 + 10.5 * sat((151 - r) / 64) - 6 * sat((r - 180) / 48))
        d += 6.5 * math.exp(-(((d - 517) / 19) ** 2) - ((r - 112) / 29) ** 2)
        d -= front * (10.5 * high + 3.8 * sat((126 - r) / 53))
        x += 3.4 * rear * sat((r - 69) / 42)
        if x < 0:
            x -= 1.75 * math.exp(-(((r - 203) / 18) ** 2))
        if x > 0:
            x += 2.7 * math.exp(-(((r - 207) / 19) ** 2))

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
    if smooth and name in (
        "Neck",
        "Collar",
        "Shoulders",
        "Pinna / concha and helix",
        "Hair / foundation",
    ):
        mod = ob.modifiers.new("Surface", "SUBSURF")
        mod.levels = mod.render_levels = smooth
        mod.quality = 1
        mod.use_limit_surface = False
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
    (50, 34, 666, 590),
    (75, 54, 694, 566),
    (96, 59, 706, 562),
    (110, 60.5, 708, 562),
    (123, 60, 706, 565),
    (139, 57, 703, 570),
    (153, 54.65, 704.5, 575),
    (168, 52.35, 706.4, 587),
    (182, 49.4, 706.2, 596),
    (195, 44.8, 705.7, 618),
    (204, 39.1, 705, 635),
    (211, 32, 704.4, 647),
    (218, 22.7, 705.6, 656),
    (224, 13.3, 702, 664),
    (226.5, 6, 697, 677),
    (227.3, 1, 691, 685),
]


if cast_mode:
    actors.prepare(P)


def smile(x):
    return 191.25 - 2.1 * (x / 23) ** 2 - 3.48 * (x / 25) ** 6


def relief(x, r):
    a = np.abs(x)
    g = lambda cx, cy, w, h: bell((a - cx), w) * bell(r - cy, h)
    d = 2.6 * g(26, 117, 22, 9) - 1.6 * g(24, 140, 17, 11) + 4.9 * g(32, 164, 17, 16)
    d += 6.4 * g(0, 147, 6.8, 21) + 14.77 * g(0, 170.35, 9.8, 8.12) + 3.8 * g(0, 162, 7.2, 12)
    d += (
        7.63 * g(8.25, 173.32, 4.1, 4.74)
        + 5.18 * g(0, 176.9, 4.5, 4.25)
        - 0.93 * g(6.5, 176.55, 2.25, 1.55)
    )
    d += 4.12 * g(0, 189, 19, 12) - 0.55 * g(0, 183, 2.5, 5)
    v = r - smile(x)
    d += (1.42 * bell(v + 1.65, 2.4) + 1.87 * bell(v - 2.3, 2.62) - 0.85 * bell(v, 0.97)) * bell(
        a, 17.8
    )
    d -= 2.26 * g(25.35, 185.5, 3.45, 3.75) - 1.06 * g(0, 215, 16, 8.7)
    d -= 0.85 * g(0, 201, 12, 4.6)
    if cast_mode:
        d = actors.relief(P, d, g)
    return d


def front(x, r):
    w, f, b = profile(skull, r)
    c = np.sqrt(np.maximum(0, 1 - (x / w) ** 2))
    surface = (f + b) * 0.5 + (f - b) * 0.5 * c**0.75 + relief(x, r) * smoothstep(c / 0.6)
    return eyelids.socket(x, r, surface)


def head():
    a = np.linspace(-pi, pi, 240, endpoint=False)
    r = np.r_[
        np.linspace(38, 100, 16, endpoint=False),
        np.linspace(100, 222, 182, endpoint=False),
        *np.linspace(222, 227.2, 13),
    ][:, None]
    w, f, b = profile(skull, r)
    x = w * np.sin(a)
    c = np.cos(a)
    d = (
        (f + b) * 0.5
        + (f - b) * 0.5 * np.where(c > 0, np.abs(c) ** 0.75, c)
        + relief(x, r) * smoothstep(c / 0.6)
    )
    d = np.where(c > 0, eyelids.socket(x, r, d), d)
    # Narrow the chin underside toward the throat.
    z = r - 2.2 * smoothstep((r - 191) / 27) * (1 - np.clip(c, 0, 1)) * smoothstep((227.3 - r) / 7.5)
    xx = np.abs(x)
    g = lambda cx, cy, sx, sy: bell(xx - cx, sx) * bell(z - cy, sy) * smoothstep(c / 0.6)
    tint = blend(
        color(skin_color if cast_mode else "ffc18c"),
        color("ff734b"),
        0.81 * g(36, 163, 18, 13) + 0.34 * g(0, 173, 12, 10),
    )
    tint = blend(tint, color("cf7352"), 0.38 * g(25, 137, 18, 16) + 0.28 * g(6, 176, 4, 2))
    tint = blend(
        tint, color("ef6856"), 0.88 * bell(z - smile(xx), 4.0) * bell(xx, 21) * smoothstep(c / 0.6)
    )
    if cast_mode:
        mouth.cut_face(P, np.stack([x, d, z], -1), tint)
    else:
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
                (*trace(x, r, 0.67), w)
                for x, r, w in [
                    (3.6, 177.6, 0.13),
                    (5.8, 176.4, 0.7),
                    (7.6, 176.1, 0.59),
                    (9.3, 176.2, 0.12),
                ]
            ],
            nostril,
        )
        if not cast_mode:
            oval("Smile corner", trace(24.6, 185.85), (0.88, 0.74, 0.91), crease)
    if not cast_mode:
        line(
            "Lip seam",
            [
                (x, front(x, smile(x)) + 0.37, smile(x), 0.44 + 0.269 * (x / 25) ** 2)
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
                (ear_shift * s if cast_mode else 0)
                + s * (57.1 + u * 0.695 + h * 0.71 - v * 0.22)
                - 1.75,
                625 - u * 0.86 + h * 0.72 + v * 0.19,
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
                v = 22.3 * rho * np.sin(a)
                u = (16.8 - 0.15 * v) * rho * np.cos(a)
                lobe = smoothstep((v - 9) / 11)
                grid[-1].append(ear(u, v, height + lobe * 2.1))
                tints[-1].append(blend(color("ffb278"), color("ba4523"), shade * (1 - lobe)))
        panel("Pinna / concha and helix", grid, peach, tint=tints, caps=True, smooth=1)
        for fold in [
            [
                (-8, 11, 6, 0.28),
                (-5, 6, 6, 1.76),
                (-4, -2, 4.5, 1.4),
                (-1, -6, 4.5, 1.34),
                (6, -8, 6, 0.17),
            ],
            [(-4, -1, 5, 0.2), (1, 2, 4, 1.1), (3, 6, 4, 0.27)],
        ]:
            line("Antihelix", [(*ear(u, v, h), t) for u, v, h, t in fold], skin)
        oval("Earlobe", ear(-2, 16, 3), (8, 8, 7.3), skin)


head()


def eyes(s):
    eyelids.build(s, (panel, material, color, blend, smoothstep, front, world), controls)
    if cast_mode and who != "Lead":
        actors.details(P, s)
        return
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
                    0.12 if i in [0, 5] else 0.228,
                )
                for i, (x, r, t) in enumerate(pts)
                for v in [(j - 3) * 0.84]
            ],
            brow,
        )
    for j in range(13):
        u = 11 + j * 1.81
        row = 117.4 - 1.3 * np.sin(pi * j / 12)
        line(
            "Arch stroke",
            [
                (
                    s * (u + t * (1 + 0.21 * j)),
                    front(u + t * (1 + 0.21 * j), row - t * 6.3) + 0.76 + 3.8 * np.sin(t * pi),
                    row - t * 6.3,
                    w,
                )
                for t, w in [(0, 0.17), (0.35, 0.53), (0.65, 0.51), (1, 0.12)]
            ],
            brow,
        )
    pts = [
        (4.4, 140, 2.21),
        (7, 133, 1.97),
        (12, 130, 1.96),
        (28, 128.5, 2.05),
        (45, 130.2, 2.14),
        (51, 134, 2.18),
        (50, 145, 1.71),
        (46, 157, 1.45),
        (35, 160.7, 1.18),
        (17, 160, 1.24),
        (9, 156.3, 1.52),
    ]

    def bridge(x, r):
        return (s * x, 712.7 - 0.00335 * x * x - 0.088 * (r - 140), r)

    line("Acetate rim", [(*bridge(x, r), w) for x, r, w in pts], frames, loop=True)
    oval("Hinge block", bridge(51.4, 133.6), (3.25, 3.5, 3.3), frames)
    oval("Rivet", (s * 51.6, 707.7, 133.6), (2.51, 1.02, 1.12), brass)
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
if who == "Lead":
    line(
        "Bridge",
        [
            (-6.4, 712.3, 140, 2.2),
            (-4.3, 713.2, 136.1, 3.14),
            (0, 713.4, 135.6, 2.72),
            (4.3, 713.2, 136.1, 3.14),
            (6.4, 712.3, 140, 2.2),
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
                (179, 38, 635, 35),
                (202, 35, 636, 42),
                (219, 32, 636, 37),
                (245, 32, 631, 36),
                (266, 38, 630, 35),
                (282, 48, 621, 30),
            ],
        ),
        (
            "Shoulders",
            jacket,
            [
                (239, 37, 628, 38),
                (245, 45, 628, 43),
                (257, 57, 626, 45),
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
                (221, 32.7, 630, 34),
                (224, 36, 630, 38),
                (234, 39, 631, 41),
                (255, 41, 635, 45),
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
                        d + h * np.cos(t) - (10 * max(np.cos(t), 0) ** 3 if name == "Shoulders" else 0),
                        r
                        + (
                            10 + 5 * np.cos(t) + 19 * max(np.cos(t), 0) ** 4
                            if name == "Collar"
                            else (
                                2 - 5 * max(-np.cos(t), 0) ** 2 + 22 * max(np.cos(t), 0) ** 3
                                if name == "Shoulders"
                                else 0
                            )
                        ),
                    )
                    for t in a
                ]
            )
        panel(name, grid, mat, caps=name == "Neck", smooth=2)
    for s in [-1, 1]:
        patch = mesh(
            "Collar point",
            [
                (s * x, d, r)
                for x, d, r in [
                    (0, 671, 255),
                    (26, 660, 239),
                    (36, 645, 232),
                    (40, 648, 249),
                    (26, 680, 275),
                    (10, 681, 262),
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
                    (39, 642, 240),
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
    oval("Knot", (0, 681, 269), (10, 8, 10), tie)
    oval("Tie", (0, 682, 299), (10, 5, 31), tie)


if not cast_mode:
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
            (159, 67, 692, 546),
            (188, 50, 685, 569),
            (210, 38, 668, 590),
            (223, 34, 659, 598),
        ],
        r,
    )
    c = np.cos(a)
    x = w * np.sin(a)
    d = 0.5 * (b + f) + 0.5 * (f - b) * np.where(c > 0, np.abs(c) ** 0.75, c)
    grid = np.stack([x, d, r], -1)
    grid = np.concatenate([grid, [(grid[-1] - [0, 625, 120]) * 0.85 + [0, 625, 120]]])
    cap = panel("Hair / foundation", grid, hair, smooth=1)
    mod = cap.modifiers.new("Undercut", "SOLIDIFY")
    mod.thickness = 0.035


hair_space = True
if who == "Lead":
    foundation()


def unit(v):
    return v / np.maximum(1e-8, np.linalg.norm(v, axis=-1, keepdims=True))


swatches = [
    material("Espresso %02d" % i, c, 0.45 + 0.011 * i, 0.154)
    for i, c in enumerate(["281612", "351b14", "371d18", "42231b", "2d1915", "2f1a16"])
]
streaks = [
    material("Fibre %02d" % i, c, 0.39, 0.25)
    for i, c in enumerate(["5d3726", "693722", "20100e", "39201c", "180d0c"])
]


# Longitudinal micro-grooves follow the tangent of each lock in UV space.
if cast_mode:
    actors.pigment(P)
for mat in swatches:
    nt = mat.node_tree
    n = nt.nodes.new
    link = nt.links.new
    uv = n("ShaderNodeTexCoord")
    uv.location = (-1200, 20)
    scale = n("ShaderNodeVectorMath")
    scale.operation = "MULTIPLY"
    scale.inputs[1].default_value = (220, 3.8, 1)
    scale.location = (-990, 20)
    link(uv.outputs["UV"], scale.inputs[0])
    noise = n("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 1
    noise.inputs["Detail"].default_value = 1.2
    noise.location = (-780, 20)
    link(scale.outputs[0], noise.inputs["Vector"])
    mix = n("ShaderNodeMixRGB")
    mix.location = (-380, 240)
    mix.inputs[1].default_value = (*[v * 0.08 for v in mat.diffuse_color[:3]], 1)
    mix.inputs[2].default_value = (*[v * 1.9 for v in mat.diffuse_color[:3]], 1)
    link(noise.outputs[0], mix.inputs[0])
    bsdf = nt.nodes.get("Principled BSDF")
    link(mix.outputs[0], bsdf.inputs[0])
    bump = n("ShaderNodeBump")
    bump.location = (-380, -110)
    bump.inputs["Strength"].default_value = 0.19
    bump.inputs["Distance"].default_value = 0.0022
    link(noise.outputs[0], bump.inputs["Height"])
    link(bump.outputs[0], bsdf.inputs["Normal"])
    tangent = n("ShaderNodeTangent")
    tangent.direction_type = "UV_MAP"
    tangent.location = (-265, -350)
    link(tangent.outputs[0], bsdf.inputs["Tangent"])
    bsdf.inputs["Anisotropic"].default_value = 0.45

# Grouped Bézier splines preserve tapered tips with very few scene objects.
fine = {}


def wisp(pts, shade, width):
    if shade not in fine:
        data = bpy.data.curves.new("Filaments", "CURVE")
        data.dimensions = "3D"
        data.resolution_u = 2
        data.bevel_resolution = 0
        data.bevel_depth = 0.001
        data.materials.append(streaks[shade])
        strand = bpy.data.objects.new("Filaments / %02d" % shade, data)
        scene.collection.objects.link(strand)
        fine[shade] = data
    spline = fine[shade].splines.new("BEZIER")
    spline.bezier_points.add(len(pts) - 1)
    for j, (p, xyz) in enumerate(zip(spline.bezier_points, pts)):
        p.co = world(xyz)
        p.radius = width * (np.sin(pi * j / (len(pts) - 1)) ** 0.55) * 10
        p.handle_left_type = p.handle_right_type = "AUTO"


def lock(path, idx, depth=0.61, fibres=12):
    # Uniform cubic B-spline. Repeated end controls anchor the lock at the
    # part and let it taper to a point without a kink at either end.
    arr = np.array([path[0]] * 2 + path + [path[-1]] * 2, float)
    t = np.linspace(0, len(arr) - 3, 33 if cast_mode else 49, endpoint=False)
    i = t.astype(int)
    f = (t - i)[:, None]
    v = (
        (1 - f) ** 3 * arr[i]
        + (3 * f**3 - 6 * f * f + 4) * arr[i + 1]
        + (-3 * f**3 + 3 * f * f + 3 * f + 1) * arr[i + 2]
        + f**3 * arr[i + 3]
    ) / 6
    x, d, z, w = v.T
    v = v[:, :3]
    axis = unit(np.gradient(v, axis=0))
    b = unit(np.cross(axis, (v - [0, 625, 113]) * [1.15, 1, 1]))
    n = unit(np.cross(b, axis))
    phase = np.sin(t / t[-1] * pi)[:, None]

    def strand(alpha, lift=0):
        facet = 1 + 0.029 * np.cos(alpha * 6 + phase * 1.5) + 0.026 * np.cos(alpha * 4)
        return v[:, None] + (w[:, None, None] * facet[..., None] + lift) * (
            b[:, None] * np.sin(alpha)[..., None] + depth * n[:, None] * np.cos(alpha)[..., None]
        )

    bundle = panel(
        "Groom / sweep",
        strand(np.linspace(0, 2 * pi, 24 if cast_mode else 48, endpoint=False)[None, :]),
        swatches[idx % 6],
        caps=True,
    )
    mesh = bundle.data
    layer = mesh.uv_layers.new(name="Fibre flow")
    verts = np.empty(len(mesh.loops), np.int32)
    mesh.loops.foreach_get("vertex_index", verts)
    radial = 24 if cast_mode else 48
    longitudinal = verts // radial / (len(t) - 1)
    around = verts % radial / radial
    seam = np.flatnonzero(np.tile(np.arange(radial) == radial - 1, len(t) - 1))
    around = around.copy()
    ix = (seam[:, None] * 4 + np.arange(4)).ravel()
    around[ix] += around[ix] < 0.2
    layer.data.foreach_set("uv", np.stack([around, longitudinal], 1).astype("f").ravel())
    if cast_mode:
        fibres = max(2, fibres // 4)
    for i in range(fibres * 3):
        alpha = (i + rng.uniform(0.18, 0.82)) / (3 * fibres) * 2.88 - 1.44
        q = alpha + phase * rng.uniform(-0.28, 0.28)
        vs = strand(q, rng.uniform(0.02, 0.38))[:, 0]
        if rng.random() < 0.13:
            vs += n * (rng.uniform(0.12, 1.02) * phase**2)
        wisp(vs[::3], rng.choice([0, 0, 1, 2, 2, 3, 3, 3, 4]), rng.uniform(0.048, 0.135))
    for i in range(0 if cast_mode else 5):
        rad = 0.074 + 0.125 * rng.random()
        q = rng.uniform(-1.34, 1.34) + phase * rng.uniform(-0.22, 0.22)
        vs = strand(q, rng.uniform(0.1, 0.37))[:, 0]
        pts = [(*p, abs(np.sin(j * pi / 16)) ** 0.42) for j, p in enumerate(vs[::3])]
        line("Comb", pts, streaks[(i + idx) % 5], rad * 0.85)
    if cast_mode and who != "Lead":
        # Tapered secondary strands follow the local surface normal.
        for q in [-1.1, -0.66, -0.35, 0.12, 0.24, 0.55, 0.91, 1.18]:
            drift = phase * rng.uniform(-0.4, 0.4)
            pts = strand(q + drift, rng.uniform(0.5, 1.65))[:, 0]
            wisp(pts[::2], rng.choice([0, 1, 2, 4]), rng.uniform(0.14, 0.34))
    if fibres > 13:
        for h in range(2):
            pts = [
                (*p, wgt)
                for p, wgt in zip(
                    strand(
                        (0.68 + phase * rng.uniform(-0.4, 0.53)) * (-1) ** h, rng.uniform(1.55, 3.1)
                    )[:: 2 if cast_mode else 3, 0],
                    np.sin(np.linspace(0, pi, 17)) ** 0.62,
                )
            ]
            line("Loose ends", pts, swatches[(idx + h + 1) % 6], 0.28 + 0.15 * h)


# Front sweep and the shorter bank across the part. Co-ordinates mark
# the centre of each curl; the last two points control its flick.
front_locks = [
    [
        (-12, 708, 63, 1),
        (-20, 712, 74, 10),
        (-35, 710, 95, 12),
        (-48, 703, 110, 8),
        (-72, 682, 115, 0.2),
    ],
    [
        (19, 687, 69, 4),
        (20, 700, 50, 10),
        (0, 703, 42, 12),
        (-26, 701, 56, 12),
        (-47, 701, 82, 13),
        (-64, 699, 103, 10),
        (-82, 675, 110, 4),
        (-92, 655, 105, 0.15),
    ],
    [
        (20, 696, 81, 1),
        (18, 709, 66, 9),
        (6, 713, 59, 11),
        (-9, 715, 62, 12),
        (-19, 711, 79, 11),
        (-28, 711, 109, 7),
        (-44, 700, 121, 4),
        (-59, 681, 128, 0.13),
    ],
    [
        (20, 695, 80, 2),
        (19, 710, 60, 9),
        (8, 713, 49, 13),
        (-17, 714, 51, 13),
        (-31, 709, 76, 15),
        (-52, 698, 101, 13),
        (-72, 688, 108, 7),
        (-89, 673, 106, 2),
        (-93, 654, 99, 0.17),
    ],
    [
        (21, 693, 71, 4),
        (15, 707, 49, 11),
        (-1, 710, 38, 12),
        (-24, 707, 42, 15),
        (-47, 696, 67, 16),
        (-69, 687, 80, 9),
        (-83, 681, 70, 3),
        (-89, 662, 57, 0.08),
    ],
    [
        (32, 661, 65, 3),
        (28, 691, 43, 11),
        (11, 700, 30, 11),
        (-15, 693, 29, 10),
        (-39, 680, 44, 12),
        (-62, 673, 55, 6),
        (-73, 667, 51, 2),
        (-69, 660, 39, 0.19),
    ],
    [
        (-28, 700, 74, 5),
        (-47, 698, 96, 10),
        (-62, 692, 117, 10),
        (-83, 676, 127, 6),
        (-95, 656, 124, 2),
        (-97, 645, 118, 0.1),
    ],
    [(-45, 685, 103, 2), (-74, 674, 123, 10), (-90, 648, 134, 5), (-84, 636, 149, 0.2)],
    [
        (23, 694, 80, 0.3),
        (31, 707, 68, 9),
        (47, 705, 68, 13),
        (62, 695, 87, 14),
        (71, 684, 106, 11),
        (84, 673, 119, 7),
        (83, 662, 130, 0.15),
    ],
    [
        (25, 690, 78, 1),
        (35, 698, 85, 7),
        (49, 695, 97, 9),
        (57, 683, 122, 10),
        (74, 657, 132, 9),
        (79, 644, 145, 0.15),
    ],
    [
        (23, 685, 73, 0.3),
        (37, 690, 56, 8),
        (52, 687, 54, 11),
        (68, 669, 69, 13),
        (73, 656, 91, 8),
        (91, 644, 107, 4),
        (85, 636, 119, 0.1),
    ],
    [
        (28, 684, 72, 0.4),
        (42, 675, 54, 6),
        (56, 662, 49, 5),
        (72, 638, 68, 9),
        (80, 627, 93, 8),
        (88, 611, 104, 0.1),
    ],
]
for i, p in enumerate(front_locks if who == "Lead" else []):
    lock(p, [5, 4, 4, 1, 0, 2, 0, 1, 1, 0, 5, 4][i], 0.57, 27)

# Temple to occiput; layers splay away from the swept part and fold
# in behind the ear. Avoid radiating mirrored tubes on the crown.
temple = [
    [(46, 675, 109, 1), (64, 649, 122, 11), (74, 628, 130, 12), (71, 619, 139, 8), (71, 615, 150, 0.2)],
    [
        (44, 664, 119, 1),
        (57, 638, 129, 8),
        (72, 622, 136, 11),
        (73, 608, 144, 13),
        (64, 603, 161, 7),
        (58, 610, 180, 0.12),
    ],
    [(50, 642, 124, 1), (73, 630, 133, 8), (78, 619, 139, 7), (74, 617, 152, 4), (73, 618, 161, 0.1)],
    [(39, 686, 100, 3), (50, 677, 118, 9), (55, 658, 146, 9), (53, 651, 164, 5), (51, 654, 174, 0.32)],
    [
        (52, 681, 100, 0.4),
        (61, 666, 122, 11),
        (67, 646, 135, 11),
        (67, 636, 144, 7),
        (59, 643, 159, 0.1),
    ],
    [
        (51, 682, 106, 0.4),
        (63, 670, 112, 11),
        (74, 648, 122, 15),
        (74, 630, 134, 10),
        (71, 626, 153, 0.18),
    ],
    [(47, 664, 96, 1), (61, 665, 111, 14), (67, 659, 133, 11), (58, 658, 146, 7), (52, 656, 171, 0.09)],
    [
        (53, 685, 115, 0.2),
        (56, 661, 129, 10),
        (60, 652, 149, 8),
        (52, 652, 167, 3),
        (50, 652, 173, 0.06),
    ],
    [
        (44, 684, 93, 0.2),
        (55, 671, 112, 14),
        (66, 646, 126, 11),
        (69, 614, 124, 10),
        (54, 575, 136, 5),
        (52, 551, 153, 0.18),
    ],
    [(58, 660, 66, 0.1), (75, 648, 82, 9), (82, 614, 83, 11), (71, 588, 78, 10), (63, 566, 61, 0.11)],
    [
        (51, 683, 104, 0.8),
        (63, 676, 113, 11),
        (66, 652, 125, 12),
        (70, 623, 129, 13),
        (72, 593, 139, 10),
        (48, 557, 155, 7),
        (43, 546, 168, 0.2),
    ],
    [
        (48, 677, 92, 1),
        (69, 666, 105, 11),
        (82, 638, 114, 13),
        (81, 602, 108, 13),
        (65, 568, 127, 13),
        (52, 548, 144, 6),
        (43, 545, 167, 0.1),
    ],
    [
        (43, 679, 90, 2),
        (65, 663, 103, 12),
        (79, 635, 104, 10),
        (78, 612, 94, 8),
        (61, 577, 99, 11),
        (33, 547, 114, 0.06),
    ],
    [
        (31, 679, 68, 1),
        (55, 662, 81, 12),
        (73, 633, 82, 16),
        (76, 600, 89, 15),
        (56, 572, 77, 9),
        (28, 547, 83, 0.2),
    ],
    [
        (39, 677, 78, 1),
        (61, 675, 88, 11),
        (76, 651, 93, 12),
        (83, 625, 93, 13),
        (78, 599, 80, 9),
        (61, 568, 82, 6),
        (40, 547, 92, 0.05),
    ],
    [
        (31, 678, 63, 1),
        (44, 665, 51, 12),
        (63, 642, 56, 14),
        (72, 620, 63, 13),
        (74, 595, 70, 11),
        (54, 566, 70, 6),
        (39, 546, 62, 0.05),
    ],
    [
        (21, 689, 56, 1),
        (29, 674, 44, 9),
        (40, 642, 43, 15),
        (51, 600, 55, 12),
        (49, 568, 75, 9),
        (34, 545, 93, 0.18),
    ],
    [
        (12, 671, 41, 3),
        (20, 648, 31, 11),
        (27, 607, 37, 14),
        (32, 580, 51, 15),
        (39, 552, 70, 9),
        (37, 540, 92, 0.08),
    ],
    [
        (5, 646, 34, 2),
        (3, 611, 30, 12),
        (10, 576, 43, 14),
        (22, 551, 61, 13),
        (28, 539, 84, 7),
        (23, 530, 108, 0.1),
    ],
    [
        (40, 663, 53, 1),
        (58, 648, 47, 8),
        (66, 626, 58, 12),
        (70, 603, 65, 10),
        (61, 580, 60, 4),
        (57, 574, 48, 0.2),
    ],
    [
        (53, 659, 128, 9),
        (62, 633, 128, 11),
        (62, 607, 139, 13),
        (56, 604, 168, 13),
        (45, 610, 193, 11),
        (39, 620, 205, 1.2),
    ],
    [
        (70, 618, 126, 2),
        (68, 593, 137, 12),
        (57, 578, 158, 14),
        (47, 580, 184, 12),
        (37, 595, 204, 8),
        (30, 602, 217, 0.08),
    ],
    [
        (68, 590, 107, 2),
        (61, 562, 124, 12),
        (50, 551, 149, 12),
        (41, 564, 177, 11),
        (33, 585, 195, 11),
        (26, 597, 222, 0.06),
    ],
    [
        (75, 613, 105, 1),
        (81, 600, 113, 11),
        (78, 585, 121, 12),
        (57, 542, 135, 12),
        (37, 541, 158, 13),
        (25, 571, 185, 4),
        (17, 598, 212, 0.22),
    ],
    [
        (51, 576, 78, 1),
        (65, 568, 94, 11),
        (72, 572, 115, 14),
        (68, 560, 138, 11),
        (47, 552, 154, 8),
        (36, 565, 172, 0.23),
    ],
    [
        (49, 564, 71, 0.1),
        (66, 572, 78, 9),
        (74, 578, 93, 13),
        (66, 559, 121, 13),
        (55, 544, 133, 9),
        (31, 539, 148, 0.19),
    ],
    [
        (5, 609, 30, 1),
        (28, 587, 39, 12),
        (48, 569, 49, 13),
        (58, 550, 71, 10),
        (51, 539, 93, 3),
        (27, 536, 108, 0.11),
    ],
    [
        (21, 552, 62, 0.1),
        (44, 547, 75, 14),
        (54, 548, 96, 17),
        (59, 546, 122, 14),
        (46, 539, 139, 12),
        (37, 549, 142, 0.08),
    ],
    [
        (67, 654, 87, 0.2),
        (78, 651, 99, 10),
        (79, 635, 109, 13),
        (79, 605, 99, 10),
        (69, 579, 107, 8),
        (48, 556, 99, 0.11),
    ],
    [
        (59, 578, 104, 1),
        (52, 547, 120, 11),
        (44, 542, 148, 12),
        (36, 553, 170, 12),
        (27, 578, 186, 10),
        (18, 596, 214, 0.04),
    ],
]
for s in ([-1, 1] if who == "Lead" else []):
    for j, path in enumerate(temple):
        lock(
            [
                (s * x, d + (3 * s if j < 10 else 0), r + (s * 3 if j in [3, 7, 11] else 0), w)
                for x, d, r, w in path
            ],
            (j + int(s > 0)) % 6,
            0.61,
            12,
        )

back_locks = [
    [
        (14, 582, 45, 2),
        (-14, 545, 63, 11),
        (-25, 523, 93, 13),
        (-14, 518, 119, 13),
        (9, 522, 137, 10),
        (33, 541, 128, 0.11),
    ],
    [
        (22, 572, 48, 3),
        (27, 536, 66, 15),
        (12, 519, 102, 13),
        (-5, 513, 115, 13),
        (-24, 519, 133, 9),
        (-43, 538, 134, 0.1),
    ],
    [(15, 563, 59, 2), (8, 535, 85, 16), (-1, 524, 110, 13), (-5, 526, 136, 12), (8, 535, 147, 0.1)],
    [(-12, 553, 54, 2), (-24, 528, 82, 15), (-10, 520, 110, 15), (7, 526, 133, 8), (9, 530, 149, 0.15)],
    [
        (-7, 560, 43, 2),
        (4, 546, 65, 14),
        (21, 536, 85, 18),
        (28, 531, 106, 16),
        (15, 534, 132, 11),
        (1, 528, 145, 0.04),
    ],
    [(13, 548, 79, 1), (31, 542, 105, 12), (30, 535, 125, 14), (9, 525, 142, 10), (-4, 532, 161, 0.11)],
    [
        (-9, 544, 50, 0.1),
        (-31, 544, 71, 12),
        (-53, 543, 93, 14),
        (-40, 535, 132, 14),
        (-14, 534, 148, 10),
        (-2, 541, 170, 0.05),
    ],
    [
        (10, 614, 39, 2),
        (-12, 563, 42, 15),
        (-14, 536, 74, 18),
        (9, 526, 106, 13),
        (29, 536, 121, 10),
        (42, 542, 115, 0.1),
    ],
    [
        (15, 613, 35, 4),
        (18, 563, 43, 16),
        (2, 538, 75, 16),
        (-13, 530, 94, 15),
        (-6, 528, 121, 10),
        (7, 532, 144, 0.12),
    ],
    [
        (-21, 577, 49, 1),
        (-40, 546, 74, 16),
        (-34, 536, 106, 15),
        (-14, 532, 131, 13),
        (20, 539, 139, 7),
        (43, 548, 124, 0.1),
    ],
    [
        (9, 569, 46, 2),
        (32, 542, 63, 14),
        (44, 537, 92, 13),
        (37, 532, 113, 13),
        (19, 529, 131, 9),
        (4, 534, 134, 0.2),
    ],
    [
        (17, 591, 45, 3),
        (-1, 547, 60, 13),
        (-20, 530, 80, 16),
        (-23, 524, 111, 14),
        (-8, 528, 133, 6),
        (19, 535, 141, 0.15),
    ],
    [
        (-17, 546, 90, 0.1),
        (-5, 530, 126, 12),
        (29, 534, 149, 15),
        (40, 554, 168, 8),
        (32, 566, 189, 0.17),
    ],
    [
        (48, 549, 117, 0.5),
        (30, 537, 139, 12),
        (15, 531, 150, 14),
        (3, 548, 174, 16),
        (6, 583, 198, 13),
        (8, 598, 225, 0.08),
    ],
    [
        (-47, 544, 117, 0.15),
        (-30, 537, 144, 12),
        (-21, 537, 164, 14),
        (-8, 565, 185, 13),
        (-7, 590, 204, 10),
        (-5, 599, 224, 0.16),
    ],
    [
        (3, 529, 124, 1),
        (-11, 536, 149, 12),
        (-9, 549, 169, 14),
        (2, 562, 181, 14),
        (0, 590, 201, 8),
        (-6, 599, 220, 0.1),
    ],
    [
        (42, 543, 123, 0.1),
        (23, 533, 153, 12),
        (23, 549, 173, 14),
        (28, 573, 191, 9),
        (17, 597, 222, 0.12),
    ],
    [
        (-54, 546, 134, 0.2),
        (-30, 540, 157, 11),
        (-32, 556, 175, 12),
        (-21, 572, 195, 10),
        (-16, 595, 221, 0.1),
    ],
]
for i, p in enumerate(back_locks if who == "Lead" else []):
    lock(p, (i + 1) % 6, 0.55, 15)
# Overlap the temple layers with light, swept-back curls.
for side in ([-1, 1] if who == "Lead" else []):
    for j, path in enumerate(
        [
            [
                (40, 681, 85, 0.1),
                (57, 682, 92, 10),
                (75, 667, 102, 13),
                (82, 641, 102, 14),
                (77, 619, 97, 9),
                (70, 590, 97, 5),
                (62, 569, 90, 0.1),
            ],
            [
                (47, 679, 96, 0.1),
                (64, 673, 90, 8),
                (76, 660, 84, 12),
                (79, 628, 81, 11),
                (70, 606, 78, 7),
                (55, 589, 62, 0.12),
            ],
            [
                (36, 682, 69, 1),
                (54, 682, 63, 8),
                (68, 662, 61, 9),
                (74, 637, 57, 10),
                (65, 608, 64, 8),
                (47, 576, 64, 0.11),
            ],
            [
                (44, 685, 68, 0.1),
                (51, 673, 67, 8),
                (66, 654, 76, 13),
                (77, 632, 70, 9),
                (74, 611, 56, 5),
                (65, 607, 49, 0.1),
            ],
            [
                (58, 657, 88, 0.1),
                (72, 642, 87, 8),
                (83, 625, 68, 8),
                (74, 602, 68, 6),
                (65, 585, 72, 0.15),
            ],
            [
                (69, 624, 102, 1),
                (82, 610, 105, 9),
                (78, 588, 104, 10),
                (72, 574, 93, 8),
                (59, 568, 78, 0.08),
            ],
            [
                (61, 650, 124, 0.2),
                (76, 640, 121, 9),
                (82, 617, 116, 11),
                (78, 598, 108, 8),
                (63, 579, 124, 5),
                (46, 563, 143, 0.2),
            ],
            [
                (48, 675, 98, 0.1),
                (58, 678, 114, 5),
                (70, 658, 122, 6),
                (77, 629, 122, 4),
                (76, 614, 116, 0.1),
            ],
        ]
    ):
        lock([(side * x, y, z + side * 1.62, w) for x, y, z, w in path], (j + 1) % 6, 0.54, 15)
if who == "Lead":
    for pts in [
        [(-38, 689, 96, 0.2), (-59, 688, 114, 0.88), (-90, 660, 126, 1.28), (-90, 639, 146, 0.14)],
        [(-24, 703, 71, 0.2), (-40, 695, 94, 0.64), (-69, 681, 108, 1.01), (-91, 664, 110, 0.3)],
        [(-21, 705, 73, 0.13), (-29, 707, 94, 0.82), (-44, 693, 123, 0.78), (-63, 670, 137, 0.14)],
        [(-46, 665, 76, 0.2), (-68, 652, 81, 1.35), (-81, 624, 72, 0.93), (-78, 607, 63, 0.19)],
        [(-31, 657, 56, 0.2), (-60, 664, 66, 0.86), (-67, 649, 70, 0.71), (-61, 611, 56, 0.14)],
        [(24, 690, 71, 0.16), (19, 683, 40, 0.77), (1, 670, 26, 0.76), (-22, 660, 24, 0.08)],
        [(-22, 694, 58, 0.26), (-47, 706, 68, 0.99), (-77, 687, 76, 1.27), (-92, 662, 63, 0.08)],
        [(-29, 695, 71, 0.15), (-52, 712, 95, 0.86), (-77, 699, 105, 1.21), (-94, 671, 98, 0.21)],
        [(-46, 684, 93, 0.11), (-71, 685, 113, 1.08), (-87, 667, 132, 0.84), (-91, 654, 149, 0.14)],
        [(-33, 697, 51, 0.15), (-63, 688, 73, 0.72), (-87, 675, 94, 0.85), (-90, 656, 105, 0.18)],
        [
            (24, 688, 77, 0.1),
            (46, 709, 66, 0.86),
            (64, 695, 79, 0.94),
            (87, 667, 109, 0.69),
            (84, 646, 130, 0.1),
        ],
        [(-64, 642, 73, 0.1), (-83, 626, 74, 0.8), (-87, 597, 63, 0.88), (-70, 581, 61, 0.07)],
        [(-55, 631, 55, 0.12), (-64, 608, 61, 1.21), (-62, 576, 57, 1.03), (-46, 564, 49, 0.17)],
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
        line("Flyaway", pts, swatches[3], 0.45)
    line(
        "Fine fringe",
        [
            (6, 711, 60, 0.4),
            (-12, 710, 70, 1),
            (-21, 708, 94, 1.15),
            (-33, 705, 119, 0.48),
            (-55, 693, 128, 0.02),
        ],
        swatches[0],
        0.8,
    )

hair_space = False
if who != "Lead":
    actors.style(P)
acting.rig_face(controls)
if cast_mode:
    actors.pack(P)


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
    ob.parent = rig


rig = bpy.data.objects.new("Portrait lighting", None)
scene.collection.objects.link(rig)
light("Rim", (-1.8, 2.25, -0.46), 159, 1.45, "ffe0bb")
light("Pin", (0.88, -2.95, 1.41), 31, 0.44, "fff2d9")
light("Softbox", (1.92, -4.4, 3.74), 495, 3.7, "fff6eb")
light("Bounce", (-1.7, -4.7, -1.05), 117, 4.2, "ffdcc3")
light("Warm edge", (-2.6, 2.55, 2.53), 646, 2.6, "ffb680")
light("Cool strip", (2.2, 2.85, 2.7), 313, 2.8, "ffe8da")
scene.world = bpy.data.worlds.new("Porcelain")
scene.world.color = (0.245, 0.265, 0.30)
scene.render.engine = "CYCLES"
scene.cycles.samples = 7 if "save" not in sys.argv else 24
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
    rig.rotation_euler.z = -t
    ob.location = (-8 * np.sin(t), -8 * np.cos(t), 0.085)
    aim(ob, (0, 625, 133.5))


if cast_mode:
    actors.finish(P)
view(0)
bpy.ops.object.select_all(action="DESELECT")
if "save" in sys.argv:
    axis = bpy.data.objects.new("Turntable / camera", None)
    scene.collection.objects.link(axis)
    ob.parent = axis
    rig.parent = axis
    acting.take(scene, axis, controls)
    bpy.context.preferences.filepaths.save_version = 0
    scene.render.filepath = "//turntable/"
    scene.render.film_transparent = False
    controls.select_set(True)
    bpy.context.view_layer.objects.active = controls
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_perspective = "CAMERA"
            area.spaces.active.overlay.show_overlays = False
            area.spaces.active.shading.color_type = "MATERIAL"
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "Lead.blend"), compress=True)
    axis.animation_data_clear()
    controls.animation_data_clear()
scene.render.film_transparent = True
for angle in sys.argv[sys.argv.index("--") + (5 if cast_mode else 3) :]:
    if angle in ("save",):
        continue
    controls["blink"] = 1.0 if "b" in angle else 0.5 if "h" in angle else 0.0
    controls["smile"] = 1.0 if "s" in angle else -0.55 if "m" in angle else 0.0
    controls["look_x"] = -0.31 if "s" in angle else 0.39 if "m" in angle else 0.0
    controls["brows"] = 0.53 if "s" in angle else -0.23 if "m" in angle else 0.0
    controls.update_tag()
    if cast_mode:
        actors.pose(P, angle)
    view(int(angle.strip("bhcsmau")))
    bpy.context.view_layer.material_override = clay if "c" in angle else None
    render(scene, out / (angle + ".png"))
