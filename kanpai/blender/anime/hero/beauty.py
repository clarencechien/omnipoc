"""Optional higher-frequency grooming pass for print close-ups. Run once on a fresh scene."""

import numpy as np
from forms import fibers, material, spline, grain


def refine(sc):
    rng = np.random.default_rng(892)
    h = sc.objects["Head turn"]
    from costume import suit

    suit(sc)
    for name in ["Groom", "Loose ends"]:
        data = sc.objects[name].data
        xyz = np.empty((len(data.curves), 24, 3), "f")
        data.attributes["position"].data.foreach_get("vector", xyz.ravel())
        x, y, z = np.moveaxis(xyz, 2, 0)
        t = np.linspace(0, 1, 24)
        phase = rng.random((len(x), 1)) * 6.283
        # Break up the crown and vary the overlap at the two temples.
        lift = np.clip((z - 32) / 175, 0, 1) * np.sin(np.pi * t) ** 0.65
        drift = lift * (np.sin(x / 19 + y / 63 - z / 47) + 0.5 * np.sin(y / 29 + z / 66))
        inc = (
            np.clip((z - 57) / 38, 0, 1)
            * np.clip((-x - 145) / 45, 0, 1)
            * np.clip((-y + 83) / 98, 0, 1)
        )
        z -= inc * (35 + 12 * np.sin(phase))
        x += inc * 8
        d = 3 * np.sin(phase + t * 10) + 2.4 * np.cos(phase + t * 16)
        z += lift * d + drift * 5
        y -= lift * d + drift * 12
        x += drift * 8
        data.attributes["position"].data.foreach_set("vector", xyz.ravel())
        radii = np.empty(x.shape, "f")
        data.attributes["radius"].data.foreach_get("value", radii.ravel())
        data.attributes["radius"].data.foreach_set("value", (0.72 * radii).ravel())
    # Separate clusters of backlit flyaways and locks crossing the hairline.
    clusters = [
        [
            (-83, 135, 158),
            (-102, 211, 102),
            (-84, 234, 36),
            (-61, 225, -45),
            (-41, 204, -99),
            (-27, 162, -116),
        ],
        [
            (-75, 117, 129),
            (-106, 187, 69),
            (-116, 179, 12),
            (-81, 194, -65),
            (-60, 173, -114),
            (-38, 129, -143),
        ],
        [
            (-101, 159, 60),
            (-82, 216, -16),
            (-74, 212, -58),
            (-72, 191, -97),
            (-53, 165, -147),
            (-29, 96, -167),
        ],
        [
            (47, -124, 166),
            (41, -193, 229),
            (-28, -195, 239),
            (-91, -190, 176),
            (-131, -186, 112),
            (-181, -125, 118),
            (-206, -71, 135),
        ],
        [
            (27, -168, 166),
            (1, -222, 209),
            (-54, -215, 185),
            (-97, -197, 110),
            (-132, -194, 74),
            (-182, -159, 84),
        ],
        [(15, -177, 189), (-46, -214, 169), (-63, -213, 103), (-95, -199, 64), (-104, -184, 47)],
        [
            (25, -119, 175),
            (17, -174, 254),
            (-21, -142, 273),
            (-92, -132, 245),
            (-164, -112, 139),
            (-208, -97, 148),
        ],
        [(48, -130, 160), (116, -151, 186), (163, -99, 164), (183, -66, 77), (182, -38, 21)],
        [(15, -42, 211), (-55, -62, 275), (-148, -51, 221), (-188, -68, 130), (-212, 22, 107)],
        [(43, -130, 196), (88, -164, 161), (116, -179, 101), (138, -163, 67)],
        [(47, -122, 187), (37, -218, 210), (-23, -217, 189), (-57, -214, 116), (-88, -186, 79)],
    ]
    paths = []
    t = np.linspace(0, 1, 35)
    for i, curve in enumerate(clusters):
        for j in range(9):
            guide = np.array(curve) + rng.normal(size=(len(curve), 3)) * [6, 10, 11]
            for k in range(3 if j < 5 else 10):
                path = spline(guide + rng.normal(size=guide.shape) * [1.9, 3, 3.3], len(t))
                path += np.sin(t[:, None] * 16 + rng.random(3) * 6.28) * 1.54
                paths.append(path)
    for i, (tone, color, w) in enumerate(
        [
            ("Umber", (0.026, 0.009, 0.004), 0.56),
            ("Chestnut", (0.087, 0.032, 0.013), 0.35),
            ("Gold tips", (0.168, 0.065, 0.026), 0.254),
        ]
    ):
        mat = material(tone, color, 0.51)
        fibers(tone, h, paths[i::3], w * (0.07 + 0.93 * np.sin(t * np.pi) ** 0.42), mat)
    comb(sc)
    sideburns(sc)
    for suffix in ("", ".001"):
        eye = sc.objects["Globe" + suffix].active_material
        eye.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.135
    # Slightly stronger stubble, freckles for larger screen sizes.
    face = sc.objects["Face"]
    tree = face.active_material.node_tree
    masks = [n for n in tree.nodes if n.type == "TEX_VORONOI"]
    for m in masks:
        if m.inputs["Scale"].default_value > 100:
            m.inputs["Scale"].default_value = 121
        else:
            m.inputs["Scale"].default_value = 46
        ramp = m.outputs["Distance"].links[0].to_node.color_ramp
        ramp.elements[1].position *= 1.21
    skin = tree.nodes["Principled BSDF"]
    skin.inputs["Subsurface Weight"].default_value = 0.135
    grain(face.active_material, 142, 0.00055, 0.49)
    for suffix in ["", ".001"]:
        b = sc.objects["Eyebrow" + suffix].data
        pts = np.empty((len(b.points), 3), "f")
        b.attributes["position"].data.foreach_get("vector", pts.ravel())
        pts[:, 2] += 9 - abs(pts[:, 0]) * 0.135
        b.attributes["position"].data.foreach_set("vector", pts.ravel())
    sc.camera.data.lens = 59
    sc.camera.location.z -= 0.012
    sc.world.color = (0.079, 0.11, 0.176)
    sc.objects["Edge"].data.energy *= 0.71
    sc.objects["Key"].data.energy *= 0.82
    sc.objects["Sky"].data.energy *= 0.64
    sc.objects["Fill"].data.energy *= 0.78
    sc.view_settings.exposure = 0.16


def comb(sc):
    # Dress the crest towards the temple. Keep the volume over the skull,
    # round the nape and send the ends behind the glasses instead of outwards.
    for name in ["Groom", "Loose ends", "Umber", "Chestnut", "Gold tips", "Hair undercoat"]:
        data = sc.objects[name].data
        pos = data.attributes["position"].data
        pts = np.empty((len(pos), 3), "f")
        pos.foreach_get("vector", pts.ravel())
        x, y, z = pts.T

        def fade(a):
            a = a.clip(0, 1)
            return a * a * (3 - 2 * a)

        front = fade((22 - y) / 130)
        temple = fade((-x - 95) / 82) * front * fade((z - 5) / 70)
        nape = fade((y - 42) / 142) * fade((30 - z) / 163)
        high = fade((z - 95) / 177)
        w = np.sin((x + z * 0.4) / 39 + y / 58)
        y += temple * 35 + high * front * 11
        z -= high * (10 + 21 * front) + temple * (14 + 8 * w)
        x += temple * 17
        x -= np.sign(x) * np.maximum(0, abs(x) - 174) * 0.65
        z -= np.maximum(-x - 143, 0) * 0.71 * front * fade((z - 14) / 81)
        y -= nape * 31
        z += nape * (22 + 8 * np.cos(x / 20))
        z += 6 * np.sin(0.044 * x + 0.017 * y + 0.028 * z) * front * fade((z - 45) / 73)
        # Bias the part away from the middle of the face.
        x += 19 * fade((z - 66) / 101) * front * np.exp(-((x / 109) ** 2))
        if name == "Hair undercoat":
            # Re-establish the scalp under the cropped temples.
            u, q = np.meshgrid(np.arange(120) * np.pi / 60, np.linspace(0.001, 1, 27))
            v = q * (
                1.9
                - 0.82 * np.maximum(np.cos(u), 0) ** 1.6
                + 0.36 * np.maximum(-np.cos(u), 0)
                - 0.185 * np.exp(-(((np.cos(u) + 0.04) / 0.21) ** 2))
            )
            pts[:] = np.stack(
                [
                    179 * np.sin(v) * np.sin(u),
                    6 - 205 * np.sin(v) * np.cos(u),
                    36 + 225 * np.cos(v),
                ],
                axis=-1,
            ).reshape(-1, 3)
        pos.foreach_set("vector", pts.ravel())


def sideburns(sc):
    h = sc.objects["Head turn"]
    rng = np.random.default_rng(37258)
    t = np.linspace(0, 1, 25)
    paths = []
    for side in (-1, 1):
        for j in range(16):
            q = j / 15
            guide = np.array(
                [
                    (86 + 39 * q, -112 + 109 * q, 129 + 76 * q),
                    (119 + 23 * q, -154 + 85 * q, 116 + 52 * q),
                    (145 + 22 * q, -131 + 94 * q, 73 + 51 * q),
                    (164 + 14 * q, -92 + 115 * q, 49 + 44 * q),
                    (179 - 12 * q, -44 + 142 * q, 22 + 45 * q),
                    (167 - 48 * q, 32 + 132 * q, 10 - 46 * q),
                ]
            )
            for k in range(77):
                p = spline(guide + rng.normal(size=guide.shape) * [4.2, 6.7, 5.1], len(t))
                p += np.sin(t[:, None] * 11 + rng.random(3) * 6.28) * 2.46
                p[:, 0] *= side
                paths.append(p)
    for side in (-1, 1):
        for j in range(190):
            a = rng.uniform(0, 1)
            p = spline(
                [
                    (139 + 14 * a, -86 + 35 * a, 94),
                    (164, -72 + 40 * a, 40),
                    (166, -66 + 39 * a, -6),
                    (158 + 8 * a, -46 + 30 * a, -52 + 25 * a),
                ],
                len(t),
            )
            p += np.sin(t[:, None] * 6 + rng.random(3) * 6.28) * 4.8
            p[:, 0] *= side
            paths.append(p)
    fibers(
        "Temple sweep",
        h,
        paths,
        (0.29 + 0.12 * np.sin(t * np.pi)) * (1 - 0.93 * t**4),
        sc.objects["Groom"].active_material,
    )
