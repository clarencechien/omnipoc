"""Surface details, tailoring and a shallow-focus interior."""

from math import pi
import bpy
import numpy as np
from forms import S, ball, grain, material, obj, patch, spline, tube


def complexion(ob, xyz):
    m = ob.data
    mat = ob.active_material
    tree = mat.node_tree
    bsdf = tree.nodes["Principled BSDF"]
    color = tree.nodes.get("Color Attribute") or next(
        i for i in tree.nodes if i.type == "VERTEX_COLOR"
    )
    x, y, z = xyz.T
    front = np.clip((-y - 24) / 80, 0, 1)

    def field(u, w, a, b):
        return np.exp(-(((abs(x) - u) / a) ** 2 + ((z - w) / b) ** 2)) * front

    beard = np.maximum(field(0, -227, 139, 54), field(0, -122, 60, 13))
    beard += field(132, -178, 29, 56)
    cheeks = field(92, -62, 53, 35) + 0.46 * field(0, -75, 66, 29) + 0.17 * field(0, 89, 133, 55)
    src = color.outputs[0]
    for tag, mask, scale, threshold, amount in [
        ("Stubble", beard, 135, 0.245, 0.79),
        ("Freckles", cheeks, 37, 0.175, 0.69),
    ]:
        attr = m.attributes.new(tag, "FLOAT", "POINT")
        attr.data.foreach_set("value", np.clip(mask * amount, 0, 1).astype("f"))
        a = tree.nodes.new("ShaderNodeAttribute")
        a.attribute_name = tag
        spots = tree.nodes.new("ShaderNodeTexVoronoi")
        spots.inputs["Scale"].default_value = scale
        ramp = tree.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = threshold * 0.53
        ramp.color_ramp.elements[0].color = (0.18, 0.107, 0.096, 1)
        ramp.color_ramp.elements[1].position = threshold
        tree.links.new(spots.outputs["Distance"], ramp.inputs[0])
        mix = tree.nodes.new("ShaderNodeMixRGB")
        mix.blend_type = "MULTIPLY"
        tree.links.new(src, mix.inputs[1])
        tree.links.new(a.outputs["Fac"], mix.inputs[0])
        tree.links.new(ramp.outputs[0], mix.inputs[2])
        src = mix.outputs[0]
    tree.links.new(src, bsdf.inputs[0])


def tailoring(root, m):
    chest = obj("Breath", None, root)

    def shape(name, rows, key):
        u = np.arange(72) * pi / 36
        return patch(
            name,
            chest,
            [
                np.stack([a * np.sin(u), y - b * np.cos(u), z + u * 0], axis=1)
                for z, a, b, y in rows
            ],
            m[key],
            2,
        )

    shape(
        "Neck",
        [
            (-487, 153, 128, 13),
            (-392, 121, 116, 0),
            (-309, 103, 112, 0),
            (-246, 97, 104, 0),
            (-201, 93, 102, 0),
            (-96, 94, 91, 6),
        ],
        "Skin",
    )
    shape(
        "Blazer",
        [
            (-762, 417, 214, 28),
            (-541, 411, 204, 24),
            (-414, 384, 173, 22),
            (-365, 329, 151, 26),
            (-337, 221, 139, 33),
            (-291, 153, 108, 41),
            (-257, 99, 88, 41),
        ],
        "Coat",
    )
    for key in ["Coat", "Shirt", "Tie"]:
        grain(m[key], 204, 0.00067, 0.47)
        m[key].node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value = 0.21
    # Cut the lapel opening into the front of the suit to clear the neck.
    coat = bpy.data.objects["Blazer"]
    for v in coat.data.vertices:
        x, y, z = v.co
        if y < 0:
            v.co.y += 83 * np.exp(-((x / 116) ** 4)) * np.clip((z + 515) / 146, 0, 1)
    chest.location.z = -26
    for s in [-1, 1]:
        # Front shirt panel, rolled collar, notch and coat edge in chest coordinates.
        for name, key, pts in [
            (
                "Oxford",
                "Shirt",
                [
                    [(0, -214, -626), (82, -213, -612), (147, -182, -542)],
                    [(0, -193, -482), (101, -189, -469), (162, -156, -456)],
                    [(0, -152, -416), (100, -163, -407), (164, -128, -357)],
                    [(0, -130, -357), (86, -99, -343), (131, -15, -288)],
                ],
            ),
            (
                "Collar",
                "Shirt",
                [
                    [(18, -154, -376), (106, -186, -427), (153, -178, -479)],
                    [(34, -135, -350), (112, -170, -375), (163, -159, -396)],
                    [(65, -108, -315), (107, -124, -305), (149, -88, -309)],
                    [(77, -81, -299), (105, -79, -291), (124, -44, -279)],
                    [(107, -17, -272), (120, -15, -271), (128, -8, -270)],
                    [(91, 65, -271), (109, 82, -267), (125, 87, -267)],
                ],
            ),
            (
                "Lapel",
                "Coat",
                [
                    [(29, -241, -671), (137, -236, -583), (298, -177, -429)],
                    [(106, -219, -512), (163, -222, -482), (262, -167, -407)],
                    [(126, -203, -438), (194, -194, -438), (206, -158, -405)],
                    [(156, -173, -371), (205, -160, -391), (272, -122, -350)],
                    [(128, -76, -289), (173, -96, -310), (217, -70, -313)],
                    [(110, 29, -264), (147, 23, -262), (167, 21, -281)],
                ],
            ),
        ]:
            a = np.array(pts, float)
            a[:, :, 0] *= s
            o = patch(name, chest, a, m[key], 1 if name == "Lapel" else 2, False, s < 0)
            thick = o.modifiers.new("Cloth thickness", "SOLIDIFY")
            thick.thickness = 3.6
            bevel = o.modifiers.new("Piping", "BEVEL")
            bevel.width = 1.25
            bevel.segments = 3
        tube(
            "Loose tie",
            chest,
            spline(
                [
                    (s * 12, -174, -425),
                    (s * 69, -156, -406),
                    (s * 97, -119, -338),
                    (s * 102, -63, -316),
                ],
                23,
            ),
            13,
            m["Tie"],
            False,
            12,
        )
    shape(
        "Knot",
        [
            (-475, 18, 14, -203),
            (-450, 28, 21, -200),
            (-411, 48, 22, -188),
            (-403, 48, 18, -181),
            (-399, 36, 11, -164),
        ],
        "Tie",
    )
    shape(
        "Silk tie",
        [(-688, 60, 12, -231), (-566, 38, 16, -222), (-496, 21, 14, -201), (-439, 25, 10, -184)],
        "Tie",
    )
    return chest


def tavern(sc):
    # Amber paper lanterns, distant practical lights and dark timber.
    rng = np.random.default_rng(18)
    back = obj("Izakaya")
    back.scale = (S,) * 3

    def lamp(rgb, strength):
        mat = material("Lamp", rgb)
        bs = mat.node_tree.nodes["Principled BSDF"]
        bs.inputs["Emission Color"].default_value = (*rgb, 1)
        bs.inputs["Emission Strength"].default_value = strength
        return mat

    timber = material("Timber", (0.041, 0.013, 0.007))
    shade = lamp((0.116, 0.043, 0.036), 0.67)
    patch(
        "Wall",
        back,
        [[(-9000, 5000, -4500), (9000, 5000, -4500)], [(-9000, 5000, 4500), (9000, 5000, 4500)]],
        shade,
        0,
        False,
    )
    for i in range(8):
        x = -1500 + i * 430
        tube("Cedar", back, [(x, 3900, -2300), (x, 3900, 2100)], 64, timber, False, 6, 0)
    for z in [-748, 207, 968]:
        tube("Ledge", back, [(-2800, 3800, z), (2800, 3800, z)], 62, timber, False, 6, 0)
    lamps = [
        lamp((1, 0.31, 0.052), 3.3),
        lamp((1, 0.11, 0.026), 1.3),
        lamp((1, 0.61, 0.23), 4.2),
        lamp((0.26, 0.55, 1), 0.58),
    ]
    for j in range(44):
        x = rng.uniform(-1540, 1540)
        z = rng.uniform(-500, 1000)
        r = rng.uniform(8, 37)
        sphere = ball("Bokeh", back, (x, rng.uniform(2420, 3700), z), (r, r, r), lamps[j % 4], 10)
        sphere.visible_diffuse = sphere.visible_shadow = False
    for x, z in [(-787, 440), (871, 206), (1240, 548)]:
        globe = ball("Lantern", back, (x, 2310, z), (117, 136, 189), lamps[1], 26, 0.81)
        globe.visible_diffuse = False
        for dz in [-215, 215]:
            ball("Cap", back, (x, 2310, z + dz), (92, 94, 34), timber, 20, 0.54)
    cam = sc.camera.data
    cam.dof.use_dof = True
    cam.dof.focus_distance = 1510 * S
    cam.dof.aperture_fstop = 5.6
    cam.dof.aperture_blades = 9
