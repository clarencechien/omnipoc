"""Six distinct head proportions and continuous eye shaders. Input is the native cast."""

import bpy, numpy as np
from math import pi
from forms import material, ball, tube, spline, grain, colors, pigment
from stagecraft import name, points, assign
from groom720 import smooth
from cloth720 import coords, write


def reshape(o, fn):
    p = points(o.data)

    def change(seq):
        for block in seq:
            block.foreach_get("co", p.ravel())
            fn(p)
            block.foreach_set("co", p.ravel())

    change([o.data.vertices])
    if o.data.shape_keys:
        change(b.data for b in o.data.shape_keys.key_blocks)
    o.data.update()


def tint(o, rgb, rough=0.49):
    m = o.active_material.copy()
    m.diffuse_color = (*rgb, 1)
    node = m.node_tree.nodes.get("Principled BSDF")
    node.inputs[0].default_value = (*rgb, 1)
    node.inputs["Roughness"].default_value = rough
    assign(o, m)
    return m


def eyes(white, who):
    # One shader on the actual curved aperture. The iris is clipped by
    # that aperture and moves with the gaze controller even during blinks.
    aim = next(o for o in white.parent.children if name(o) == "Gaze")
    for o in aim.children:
        o.hide_render = True
        o.hide_set(True)
    mat = material("Iris • " + who, (0.45, 0.20, 0.1), 0.29)
    assign(white, mat)
    t = mat.node_tree

    def node(kind):
        return t.nodes.new("ShaderNode" + kind)

    tex = node("TexCoord")
    tex.object = aim
    cen, w, h, _ = white["optics"]
    scale = 1 / (0.023 if who in ("Pony", "Bob") else 0.021)

    def dist(x, z):
        sub = node("VectorMath")
        sub.operation = "SUBTRACT"
        t.links.new(tex.outputs["Object"], sub.inputs[0])
        sub.inputs[1].default_value = (cen + x, 0, 0.0015 + z)
        mul = node("VectorMath")
        mul.operation = "MULTIPLY"
        t.links.new(sub.outputs[0], mul.inputs[0])
        mul.inputs[1].default_value = (scale, 0, scale * 0.94)
        size = node("VectorMath")
        size.operation = "LENGTH"
        t.links.new(mul.outputs[0], size.inputs[0])
        return size.outputs["Value"]

    def ramp(v, stops):
        n = node("ValToRGB")
        r = n.color_ramp
        t.links.new(v, n.inputs[0])
        r.elements.remove(r.elements[1])
        for i, (p, c) in enumerate(stops):
            e = r.elements.new(p) if i else r.elements[0]
            e.position = p
            e.color = (*c, 1)
        return n.outputs[0]

    dark = (0.009, 0.003, 0.002)
    c = ramp(
        dist(0, 0),
        [
            (0, dark),
            (0.49, dark),
            (0.56, (0.112, 0.039, 0.015)),
            (0.76, (0.188, 0.078, 0.028)),
            (0.91, (0.025, 0.009, 0.006)),
            (0.965, dark),
            (0.999, (0.855, 0.771, 0.641)),
        ],
    )
    for dx, dz, r in [(-0.0065, 0.007, 0.165), (0.004, 0.010, 0.068)]:
        glow = ramp(dist(dx, dz), [(0, (1, 1, 1)), (r * 0.72, (1, 1, 1)), (r, (0, 0, 0))])
        add = node("MixRGB")
        add.blend_type = "ADD"
        add.inputs[0].default_value = 1
        t.links.new(c, add.inputs[1])
        t.links.new(glow, add.inputs[2])
        c = add.outputs[0]
    bs = t.nodes["Principled BSDF"]
    bs.inputs["Specular IOR Level"].default_value = 0.12
    t.links.new(c, bs.inputs[0])
    t.links.new(c, bs.inputs["Emission Color"])
    bs.inputs["Emission Strength"].default_value = 0.10


def hero(s):
    h = s.objects["Salaryman"]
    h.scale.x *= 0.923
    h.scale.y *= 0.884
    h.scale.z *= 0.842
    h.delta_location.z -= 0.041 if s.name == "28d" else (0.026 if s.name != "30b" else 0.017)

    def lower(p):
        x, y, z = p.T
        # The same horizontal transform applies at matching lip coordinates
        # on both sides of the mouth and on the oral cavity.
        a = abs(x)
        front = smooth((-y - 50) / 42)
        # Raise the upper lid and its lashes together along the cornea.
        w = smooth((54 - abs(a - 66)) / 24) * smooth((57 - abs(z)) / 25) * front
        dz = 0.224 * z * w
        y += dz * z / 43
        z += dz
        lip = smooth((120 - a) / 51) * smooth((-z - 81) / 31) * smooth((z + 221) / 37)
        x *= 1 - 0.156 * lip * front
        x *= 1 + 0.053 * smooth((a - 71) / 54) * np.exp(-(((z + 107) / 68) ** 2))
        # The jaw recedes behind the lip corners, with a continuous
        # curve from the cheeks through the chin.
        lower = smooth((-z - 157) / 82)
        y += 11 * lower * smooth((-y - 85) / 67)
        x *= 1 - 0.047 * lower
        z += 5 * lower + 6 * lower * smooth((a - 22) / 62)
        y += 8.5 * np.exp(-((x / 34) ** 2) - ((z + 74) / 32) ** 2) * front
        y -= 4.1 * np.exp(-(((a - 93) / 52) ** 2) - ((z + 65) / 35) ** 2) * front

    for o in list(h.children):
        kind = name(o)
        if kind in ("New sculpt", "Throat", "Nostril", "Lash"):
            reshape(o, lower)
        elif kind == "Incisor":
            o.location.x *= 0.842
            o.scale.x *= 0.85
            o.delta_location.z -= 2.4
            o.delta_location.y -= 1.9
        elif kind == "Tongue":
            o.scale.x *= 0.85
        elif kind == "Eye light":

            def glint(p):
                center = p.mean(0)
                p[:] = center + 1.25 * (p - center)

            reshape(o, glint)
        elif kind == "Eye aim":
            globe = next(i for i in o.children if name(i) == "Globe")
            p = points(globe.data)
            x, y, z = p.T
            rad = np.hypot(x, z)
            # Widen the iris without changing the radius of the eyeball.
            fac = 1 + 0.185 * smooth((36 - rad) / 16) * (y < 0)
            x *= fac
            z *= fac
            y[:] = np.sign(y) * np.sqrt(np.maximum(0.0001, 43**2 - x * x - z * z))
            globe.data.vertices.foreach_set("co", p.ravel())
        elif kind == "Brow expression":
            for b in o.children:
                if name(b) == "Brows":

                    def soften(p):
                        x, y, z = p.T
                        z[:] = z.mean() + 0.74 * (z - z.mean()) + 6.0 - 0.07 * (abs(x) - 64)

                    reshape(b, soften)
                    tint(b, (0.046, 0.018, 0.011))
        elif kind == "Acetate":

            def square(p):
                q = p.reshape(88, 12, 3)
                mid = q.mean(1, keepdims=True)
                x, y, z = mid[:, :, 0], mid[:, :, 1], mid[:, :, 2]
                q[:, :, 0] += np.sign(x) * (abs(x) - 72) * 0.11 * np.clip(abs((z - 3) / 49), 0, 1)
                q[:, :, 2] += (z - 3) * 0.063 * (abs(x) - 72) ** 2 / 3600
                q[:] = mid + 1.12 * (q - mid)

            reshape(o, square)
            tint(o, (0.051, 0.020, 0.009), 0.25)
    face = s.objects["New sculpt"]
    group = face.vertex_groups.new(name="Jaw falloff")
    for j in range(1, 11):
        z = points(face.data)[:, 2]
        ids = np.where(np.round(10 * smooth((-z - 169) / 47)) == j)[0].tolist()
        if ids:
            group.add(ids, j / 10, "REPLACE")
    relax = face.modifiers.new("Chin contour", "SMOOTH")
    relax.vertex_group = group.name
    relax.factor = 0.81
    relax.iterations = 10
    # Sweep up over the part, feather the silhouette in front of the temples.
    o = s.objects["Strands Lead"]
    p = np.empty((len(o.data.points), 3), "f")
    attr = o.data.attributes["position"].data
    attr.foreach_get("vector", p.ravel())
    x, y, z = p.T
    tips = np.tile(np.sin(np.linspace(0, pi * 0.91, 11)) ** 0.8, len(p) // 11)
    crest = np.exp(-(((x + 46) / 92) ** 2) - ((y + 99) / 104) ** 2) * smooth((z - 90) / 115)
    z += tips * (crest * 26 + 4.5 * np.sin(0.065 * x + 0.027 * y) * smooth((z - 40) / 90))
    x -= tips * crest * 12
    z -= 0.196 * smooth((z - 154) / 60) * (z - 172)
    attr.foreach_set("vector", p.ravel())
    o.data.update_tag()
    shader = o.active_material.node_tree
    mix = next(n for n in shader.nodes if n.type == "MIX_RGB")
    mix.inputs[1].default_value = (0.009, 0.0035, 0.002, 1)
    mix.inputs[2].default_value = (0.113, 0.052, 0.027, 1)
    shader.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.32


def colleague(s, who):
    h = next(o for o in s.objects[who + ".Head"].children if name(o) == "Portrait")
    width, depth, height, jaw, flush = {
        "Junior": (0.922, 0.887, 0.878, -0.031, 0.17),
        "Bob": (0.909, 0.889, 0.871, -0.048, 0.23),
        "Pony": (0.930, 0.90, 0.864, -0.040, 0.21),
        "Senior": (0.97, 0.936, 0.90, 0.088, 0.21),
        "Host": (0.955, 0.925, 0.91, 0.062, 0.135),
    }[who]
    h.scale.x *= width
    h.scale.y *= depth
    h.scale.z *= height
    h.delta_location.z -= 0.014
    fem = who in ("Bob", "Pony")
    for o in list(h.children_recursive):
        kind = name(o)
        if kind == "Face":

            def contour(p):
                x, y, z = p.T
                k = smooth((-z - 0.042) / 0.116) * smooth((abs(x) - 0.052) / 0.058)
                x *= 1 + jaw * k
                y -= (
                    0.0048
                    * np.exp(-(((abs(x) - 0.096) / 0.043) ** 2) - ((z + 0.068) / 0.031) ** 2)
                    * smooth(-y / 0.1)
                )
                z += 0.009 * smooth((-z - 0.158) / 0.063)

            reshape(o, contour)
            m = o.active_material.copy()
            assign(o, m)
            bs = m.node_tree.nodes["Principled BSDF"]
            bs.inputs["Subsurface Weight"].default_value = 0.072
            bs.inputs["Subsurface Scale"].default_value = 0.003
            bs.inputs["Specular IOR Level"].default_value = 0.23
            p = points(o.data)
            x, y, z = p.T
            blush = np.exp(
                -(((abs(x) - 0.093) / 0.044) ** 2) - ((z + 0.069) / 0.038) ** 2
            ) * smooth(-y / 0.09)
            base = np.array(m.diffuse_color[:3])
            # Multiply the existing lip mask by a subtle warm gradient.
            tree = m.node_tree
            original = bs.inputs[0].links
            if original:
                c = original[0].from_socket
                color = o.data.color_attributes.new(
                    name="Blush", type="FLOAT_COLOR", domain="POINT"
                )
                tone = 1 - blush[:, None] * np.array([0, flush, flush * 0.8])
                color.data.foreach_set(
                    "color", np.column_stack([tone, np.ones(len(tone))]).astype("f").ravel()
                )
                a = tree.nodes.new("ShaderNodeVertexColor")
                a.layer_name = "Blush"
                mix = tree.nodes.new("ShaderNodeMixRGB")
                mix.blend_type = "MULTIPLY"
                mix.inputs[0].default_value = 1
                tree.links.new(c, mix.inputs[1])
                tree.links.new(a.outputs[0], mix.inputs[2])
                tree.links.new(mix.outputs[0], bs.inputs[0])
        elif kind == "Lid pivot":
            o.delta_scale.z = 1.17
        elif kind == "Sclera":
            eyes(o, who)
        elif kind == "Ear" and fem:
            x, y, z = o.location
            ball(
                "Pearl",
                h,
                (x, y - 0.021, z - 0.038),
                (0.009, 0.009, 0.009),
                material("Pearl", (0.94, 0.79, 0.62), 0.17),
                16,
            )
        elif kind == "Coiffure":

            def wave(p):
                x, y, z = p.T
                weight = smooth((z - 0.08) / 0.13)
                if who == "Junior":
                    z += weight * (0.013 + 0.005 * np.sin(x * 49 + y * 15) - 0.39 * (z - 0.134))
                    x += weight * 0.021 * np.cos(y * 15)
                if who == "Bob":
                    z -= 0.053 * smooth((abs(x) - 0.11) / 0.054) * smooth((0.12 - z) / 0.12)
                if who == "Senior":
                    z += 0.015 * weight * np.exp(-(((x + 0.043) / 0.087) ** 2))

            reshape(o, wave)
            hair = s.objects["Strands " + who]
            xyz = np.empty((len(hair.data.points), 3), "f")
            pos = hair.data.attributes["position"].data
            pos.foreach_get("vector", xyz.ravel())
            wave(xyz)
            pos.foreach_set("vector", xyz.ravel())
            hair.data.update_tag()
            shade = {
                "Junior": (0.15, 0.041, 0.017),
                "Pony": (0.113, 0.023, 0.012),
                "Senior": (0.365, 0.311, 0.281),
                "Bob": (0.018, 0.009, 0.012),
            }[who]
            tint(o, shade, 0.35)
    if who == "Host":
        root = s.objects["Strands Host"].parent
        linen = material("Twisted linen", (0.88, 0.77, 0.62))
        for j in (-1, 1):
            p = spline(
                [
                    (0.146, -0.099, 0.114),
                    (0.174, -0.106, 0.133),
                    (0.196, -0.084, 0.132 + 0.026 * j),
                    (0.210, -0.07, 0.126 + 0.051 * j),
                ],
                16,
            )
            tube(
                "Tie end",
                root,
                p,
                0.006 + 0.011 * np.sin(np.linspace(0, pi, 16)),
                linen,
                False,
                10,
                1,
            )


def costume(s, who):
    spine = s.objects[who + ".Spine"]
    neck = next(o for o in spine.children if name(o) == "Throat bridge")
    p = coords(neck).reshape(-1, 14, 40, 3)
    mid = p.mean(2, keepdims=True)
    neckwidth = {
        "Lead": 0.89,
        "Junior": 0.90,
        "Pony": 0.84,
        "Bob": 0.84,
        "Host": 1.0,
        "Senior": 1.0,
    }[who]
    p[:, :, :, :2] = mid[:, :, :, :2] + (p[:, :, :, :2] - mid[:, :, :, :2]) * (
        1 - (1 - neckwidth) * np.sin(np.linspace(0, pi, 14))[None, :, None, None]
    )
    write(neck, p.reshape(-1, 560, 3))
    # A continuous relaxation on the joined jacket, downstream of skinning.
    jacket = s.objects["Suit " + who]
    m = jacket.modifiers.new("Pressed sleeve roll", "SMOOTH")
    m.factor = 0.65
    m.iterations = 7
    palette = {
        "Lead": (0.027, 0.038, 0.081),
        "Junior": (0.61, 0.425, 0.255),
        "Bob": (0.627, 0.274, 0.199),
        "Pony": (0.66, 0.251, 0.025),
        "Host": (0.019, 0.029, 0.062),
        "Senior": (0.142, 0.046, 0.068),
    }
    mat = material("Woven • " + who, palette[who], 0.63)
    mat.node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value = 0.21
    grain(mat, 174, 0.00019, 0.23)
    for o in list(spine.children) + list(s.objects["Rig." + who].children):
        kind = name(o)
        if kind == "Shirt collar" and len(o.data.vertices) == 448 and not o.hide_render:

            def snug(p):
                x, y, z = p.T
                x *= 0.886
                y *= 0.936
                z -= 0.012 + 0.025 * smooth((-y - 0.016) / 0.052)

            reshape(o, snug)
        if kind == "Fold" and who in ("Junior", "Host"):
            for q in o.data.polygons:
                q.use_smooth = True
            o.modifiers.new("Turned edge", "SOLIDIFY").thickness = 0.004
            m = o.modifiers.new("Rounded fold", "BEVEL")
            m.width = 0.0018
            m.segments = 3
        if kind in ("Wool", "Tailoring"):
            o.data.materials[0] = mat
            assign(o, mat)
        if kind == "Lapel" and len(o.data.vertices) > 20:
            tint(o, tuple(np.array(palette[who]) * 1.26))
        if kind in ("Palm", "Grip", "Digit", "Thenar", "Thumb"):
            m = o.active_material
            if m:
                b = m.node_tree.nodes.get("Principled BSDF")
                b.inputs["Subsurface Weight"].default_value = 0.08
                b.inputs["Subsurface Scale"].default_value = 0.002
        if kind == "Trouser":
            sub = o.modifiers.new("Trouser contour", "SMOOTH")
            sub.factor = 0.44
            sub.iterations = 2
    if who == "Bob":
        pearl = material("Pearls", (0.901, 0.721, 0.569), 0.22)
        for a in np.linspace(-1.25, 1.25, 27):
            ball(
                "Pearl",
                spine,
                (0.114 * np.sin(a), -0.137 * np.cos(a) - 0.013, 0.494 - 0.082 * np.cos(a)),
                (0.006, 0.006, 0.006),
                pearl,
                12,
            )


def apply(s):
    hero(s)
    for rig in [r for r in s.objects if r.type == "ARMATURE"]:
        who = rig.name[4:]
        if who != "Lead":
            colleague(s, who)
        costume(s, who)
        finish_hair(s, who)
        tailoring(s, who)


def finish_hair(s, who):
    from forms import fibers

    root = s.objects["Strands " + who].parent
    rng = np.random.default_rng(53)
    if who == "Pony":
        tie = s.objects["Ponytail"]
        tones = [
            material("Auburn", c, 0.42)
            for c in ((0.074, 0.018, 0.009), (0.121, 0.034, 0.015), (0.091, 0.024, 0.012))
        ]
        # All bundles share the existing animated pivot, with a delayed
        # lateral swing at the end of the tail.
        for f in range(1, s.frame_end + 1):
            tie.delta_rotation_euler[1] = 0.14 * np.sin(f * 0.098) + 0.066 * np.sin(f * 0.235)
            tie.delta_rotation_euler[0] = 0.085 * np.cos(f * 0.125 - 0.4)
            tie.keyframe_insert("delta_rotation_euler", frame=f)
        traces = []
        t = np.linspace(0, 1, 32)
        for j in range(13):
            a = j * 2.4
            x = 0.065 * np.cos(a)
            y = 0.042 * np.sin(a)
            path = spline(
                [
                    (x * 0.32, 0, 0),
                    (x, 0.087 + y * 0.5, 0.068),
                    (x * 1.22, 0.166 + y, 0.027),
                    (x * 1.33 + 0.03, 0.204 + y, -0.122),
                    (x * 0.97 + 0.057, 0.207 + y, -0.26),
                    (x * 0.62 + 0.144, 0.19 + y * 0.76, -0.351 + rng.uniform(-0.053, 0.047)),
                ],
                32,
            )
            path[:, 0] += 0.016 * np.sin(11 * t + a) * np.sin(t * pi)
            radii = np.interp(t, [0, 0.23, 0.54, 0.85, 1], [0.026, 0.042, 0.036, 0.018, 0.0004])
            tube("Pony wave", tie, path, radii, tones[j % 3], False, 10, 1)
            for k in range(22):
                phase = rng.uniform(0, 2 * pi) + t * 0.72
                traces.append(
                    path
                    + np.stack([np.sin(phase), np.cos(phase), t * 0.192], axis=1)
                    * radii[:, None]
                    * rng.uniform(0.94, 1.1)
                )
        fibers(
            "Auburn highlights",
            tie,
            traces,
            np.linspace(0.0011, 0.00008, 32),
            material("Copper", (0.181, 0.052, 0.015), 0.43),
        )
    if who in ("Bob", "Junior", "Senior", "Pony"):
        tone = {
            "Junior": (0.103, 0.027, 0.011),
            "Bob": (0.017, 0.007, 0.008),
            "Senior": (0.315, 0.278, 0.243),
            "Pony": (0.09, 0.017, 0.007),
        }[who]
        comb = material("Temples " + who, tone, 0.43)
        for side in (-1, 1):
            for j in range(4):
                sideburn = who in ("Pony", "Bob")
                z = (-0.207 if who == "Bob" else -0.147) if sideburn else -0.038
                x = 0.174 + 0.007 * j
                path = spline(
                    [
                        (side * 0.066, -0.087, 0.184),
                        (side * (x - 0.019), -0.113 + j * 0.009, 0.12),
                        (side * x, -0.111 + j * 0.014, 0.06),
                        (side * (x + 0.006), -0.099 + j * 0.012, z * 0.52),
                        (side * (x - 0.015), -0.081 + j * 0.012, z + 0.011 * j),
                    ],
                    20,
                )
                tube(
                    "Temple sweep",
                    root,
                    path,
                    np.interp(
                        np.linspace(0, 1, 20), [0, 0.38, 0.69, 1], [0.019, 0.025, 0.014, 0.0006]
                    ),
                    comb,
                    False,
                    10,
                    1,
                )
        if who == "Junior":
            for j, (x0, x1, z, r) in enumerate(
                [
                    (-0.051, -0.119, 0.058, 0.019),
                    (-0.044, -0.079, 0.032, 0.014),
                    (-0.011, -0.062, 0.053, 0.018),
                ]
            ):
                path = spline(
                    [
                        (x0, -0.111, 0.191),
                        (x0 + 0.035, -0.155, 0.171),
                        (x0 + 0.024, -0.186, 0.129),
                        (x1 + 0.008, -0.191, z + 0.026),
                        (x1, -0.178, z),
                    ],
                    20,
                )
                rr = np.interp(
                    np.linspace(0, 1, 20),
                    [0, 0.37, 0.61, 0.87, 1],
                    [0.009, r, r * 0.9, 0.007, 0.0002],
                )
                tube("Loose wave", root, path, rr, comb, False, 10, 1)


def tailoring(s, who):
    from forms import patch

    spine = s.objects[who + ".Spine"]
    if who == "Pony":
        gold = material("Horn", (0.464, 0.251, 0.096), 0.23)
        for z in np.arange(0.06, 0.45, 0.077):
            y = np.interp(z, [0.06, 0.15, 0.30, 0.414], [0.138, 0.127, 0.143, 0.126])
            ball("Cardigan button", spine, (0, -y - 0.006, z), (0.01, 0.008, 0.01), gold, 12)
    if s.name != "28d":
        return
    # Fill the gap between the thigh tubes under the jacket, allowing
    # the trouser seat to follow the pelvis when the upper body turns.
    leg = next(o for o in s.objects["Rig." + who].children if name(o) == "Trouser")
    a = np.linspace(0, 2 * pi, 72, endpoint=False)[None, :]
    u = np.linspace(0, 1, 14)[:, None]
    skirt = who == "Bob"
    w = 0.177 + (0.084 * u if skirt else 0.008 * np.sin(pi * u))
    d = 0.118 + (0.109 * u if skirt else 0.004 * np.sin(pi * u))
    fold = 1 + (0.031 if skirt else 0.009) * np.sin(12 * a + u) * u
    x = w * np.sin(a) * fold
    y = -d * np.cos(a) * fold
    z = 0.056 - (0.492 if skirt else 0.166) * u + 0.014 * u * np.sin(3 * a) ** 2
    if not skirt:
        z += 0.026 * u * np.sin(a) ** 4
        # Smooth the jacket hem into a flared skirt, preserving the existing
        # shape keys and leaving the armhole and cuff anchors untouched.
        if who in ("Junior", "Lead", "Senior", "Pony") and s.name == "28d":
            coat = next(o for o in spine.children if name(o) == "Tailoring")
            cloth = coords(coat).reshape(-1, 10, 28, 3)
            # Round the rectangular envelope of both upper legs. Move
            # the hem forward with the bent thighs in the group pose.
            for i, extent, depth, power, forward in [
                (0, 0.238, 0.175, 0.68, 0.053),
                (1, 0.23, 0.17, 0.73, 0.044),
                (2, 0.216, 0.151, 0.84, 0.017),
            ]:
                ring = cloth[:, i, :, :2]
                center = ring.mean(1, keepdims=True)
                xy = ring - center
                u = xy / np.max(abs(xy), axis=1, keepdims=True)
                ring[:] = center + np.sign(u) * abs(u) ** power * [extent, depth] - [0, forward]
            cloth[:, 0, :, 2] -= 0.047 if who == "Pony" else 0.073
            cloth[:, 1, :, 2] -= 0.019 if who == "Pony" else 0.048
            cloth[:, 0, :, 2] += 0.024 * np.exp(-((cloth[:, 0, :, 0] / 0.038) ** 2))
            write(coat, cloth.reshape(-1, 280, 3))
    else:
        x *= 1.06
        y = y * 1.09 - 0.146 * u
        x *= 1 + 0.145 * np.cos(a) ** 2
        y -= 0.022 * np.sin(a) ** 2
    ob = patch(
        "Box pleats" if skirt else "Seat",
        spine,
        np.stack([x, y, z], axis=2),
        leg.active_material,
        1,
        True,
        True,
    )
    ob.modifiers.new("Hem", "SOLIDIFY").thickness = 0.003
    trouser = {
        "Bob": (0.061, 0.034, 0.042),
        "Junior": (0.078, 0.049, 0.043),
        "Lead": (0.021, 0.033, 0.063),
        "Host": (0.022, 0.021, 0.025),
        "Pony": (0.049, 0.037, 0.031),
        "Senior": (0.068, 0.029, 0.042),
    }
    cloth = material("Worsted " + who, trouser[who], 0.78)
    for o in s.objects["Rig." + who].children:
        if name(o) == "Trouser":
            assign(o, cloth)
    leather = material(
        "Calfskin " + who,
        (0.087, 0.026, 0.012) if who in ("Junior", "Pony", "Lead") else (0.018, 0.008, 0.009),
        0.30,
    )
    stitch = material("Welt", (0.18, 0.081, 0.032), 0.49)
    for side in (".R", ".L"):
        ankle = s.objects[who + ".Foot" + side]
        for o in ankle.children:
            if name(o) in ("Oxford", "Sole"):
                o.scale.x *= 0.91 if who in ("Bob", "Pony") else 0.98
            if name(o) == "Oxford":
                assign(o, leather)

                def toe(p):
                    x, y, z = p.T
                    d = smooth((-y + 0.11) / 0.55)
                    z -= (z + 0.20) * 0.31 * d
                    x *= 1 - 0.1 * d

                reshape(o, toe)
        if who in ("Pony", "Bob"):
            tube(
                "Penny strap",
                ankle,
                spline(
                    [
                        (-0.058, -0.084, -0.013),
                        (-0.032, -0.08, 0.018),
                        (0, -0.079, 0.026),
                        (0.032, -0.08, 0.018),
                        (0.058, -0.084, -0.013),
                    ],
                    20,
                ),
                0.005,
                stitch,
                False,
                8,
                1,
            )
        else:
            for i in range(3):
                y = -0.06 - 0.012 * i
                tube(
                    "Lace",
                    ankle,
                    spline(
                        [
                            (-0.027, y, 0.021),
                            (0, y - 0.004, 0.026 - 0.002 * i),
                            (0.027, y - 0.01, 0.019),
                        ],
                        12,
                    ),
                    0.002,
                    stitch,
                    False,
                    6,
                    1,
                )
