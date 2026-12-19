"""Register the three-view costume elevations to animated material space.

The horizontal guides are actual centre line pixels of the front and rear
patterns, garment widths at each station and row positions for the 10 loops.
"""

from pathlib import Path
from math import pi
import numpy as np
import bpy
from forms import material, grain
from stagecraft import name, assign
from cloth720 import coords, write

# Front & rear centre. Corresponding belt, hem, bust and shoulder stations.
FABRIC = {
    "Lead": (
        246,
        1071,
        [614, 597, 521, 451, 352, 315, 295, 278, 253, 249],
        [95, 93, 87, 79, 87, 93, 101, 86, 40, 24],
    ),
    "Junior": (
        255,
        1057,
        [600, 569, 504, 441, 332, 300, 282, 267, 243, 237],
        [103, 97, 88, 83, 88, 92, 102, 86, 42, 27],
    ),
    "Senior": (
        286,
        1254,
        [619, 586, 535, 449, 343, 309, 289, 270, 251, 251],
        [143, 141, 136, 130, 130, 132, 141, 120, 52, 37],
    ),
    "Pony": (
        302,
        1233,
        [472, 454, 423, 381, 304, 277, 253, 243, 238, 235],
        [65, 63, 60, 55, 59, 60, 69, 58, 32, 22],
    ),
    "Bob": (
        311,
        1228,
        [455, 425, 403, 368, 306, 283, 264, 257, 256, 257],
        [61, 58, 53, 53, 57, 63, 70, 61, 36, 24],
    ),
    "Host": (
        305,
        1230,
        [529, 500, 478, 424, 333, 295, 274, 256, 238, 232],
        [118, 111, 110, 118, 125, 130, 138, 103, 52, 32],
    ),
}


def dress(s, who):
    front, back, rows, spans = FABRIC[who]
    root = s.objects[who + ".Spine"]
    torso = next(o for o in root.children if name(o) == "Tailoring")
    source = Path(__file__).resolve().parent / "refs" / (who + ".png")
    tex = bpy.data.images.load(str(source))
    tex.pack()
    w, h = tex.size
    m = material("Cut cloth " + who, (0.19, 0.12, 0.08), 0.68)
    grain(m, 271, 0.00057, 0.33)
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Sheen Weight"].default_value = 0.032
    nodes = m.node_tree.nodes
    link = m.node_tree.links.new
    uv = nodes.new("ShaderNodeUVMap")
    uv.uv_map = "Weft"
    node = nodes.new("ShaderNodeTexImage")
    node.image = tex
    link(uv.outputs[0], node.inputs[0])
    color = nodes.new("ShaderNodeMixRGB")
    color.blend_type = "MULTIPLY"
    color.inputs[0].default_value = 1.0
    color.inputs[2].default_value = (0.78, 0.79, 0.84, 1)
    link(node.outputs[0], color.inputs[1])
    link(color.outputs[0], bs.inputs[0])
    # Fine relief in the knit, buttonholes and top stitching.
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.002
    bump.inputs["Strength"].default_value = 0.21
    link(node.outputs[0], bump.inputs["Height"])
    link(bs.inputs["Normal"].links[0].from_socket, bump.inputs["Normal"])
    link(bump.outputs[0], bs.inputs["Normal"])
    uv = torso.data.uv_layers.new(name="Weft")
    for poly in torso.data.polygons:
        ang = np.array(poly.vertices[:]) % 28 * (2 * pi / 28)
        face = np.sin(ang).mean() < 0
        for i in poly.loop_indices:
            row, col = divmod(torso.data.loops[i].vertex_index, 28)
            u = np.cos(col * 2 * pi / 28)
            # Keep the side seam within the cloth, away from background gaps.
            u = np.clip(u, -0.865, 0.865)
            x = (front if face else back) + (1 if face else -1) * u * spans[row]
            y = rows[row]
            if s.name == "28d" and who == "Junior" and face and row < 2:
                # Turn the open fronts around the trouser rise. Keep the
                # beige facing on both exposed edges.
                x = front + np.sign(u) * min(91, abs(u) * spans[row] * 1.92)
            if row >= 7:
                y += max(0, (abs(u) - 0.21)) * [0, 19, 12, 6][row - 6]
            if who == "Pony" and not face and row >= 4:
                x = back - 52 + u * 6
            if not face and row >= 7:
                y += 8
            if face and who == "Host" and row >= 7:
                y += 9
            if s.name == "28d" and who == "Host" and not face and row < 3:
                # The apron is tied in front. Preserve the indigo tunic
                # below the actual waist tie, not a second printed belt.
                y = 436 - 19 * row
                x = back - u * 61
            uv.data[i].uv = (x / w, 1 - y / h)
        poly.material_index = 0
    torso.data.materials[0] = m
    assign(torso, m)
    # Keep the separate skirt, seat, scarf, apron and raised pearl strand.
    # Retire the old overlapping patches from the camera-facing side.
    for o in root.children:
        k = name(o)
        if k in (
            "Shirt collar",
            "Silk",
            "Lapel",
            "Fold",
            "Open linen",
            "Notched facing",
            "Cutaway collar",
            "Oval",
            "Stud",
            "Trim",
            "Overlap",
            "Flap",
            "Knit neckline",
            "Ribbed band",
            "Gathered neck",
            "Belt",
            "High waist",
            "Buckle",
            "Open jacket",
            "Apron strap",
            "Crossed collar",
            "Seam",
        ) or (k == "Fastener" and who != "Bob"):
            o.hide_render = True
            o.hide_set(True)
    # Tie the neckline into the animated base of the neck, and narrow the
    # excess lower shirt area so the hem turns under the waistband.
    p = coords(torso).reshape(-1, 10, 28, 3)
    p[:, 9, :, 2] -= 0.01
    if who in ("Bob", "Pony"):
        p[:, 8:, :, 2] -= 0.007
    if who in ("Lead", "Junior", "Senior"):
        # The jacket bends away at the open front and turns toward the gorge.
        a = (np.arange(28) - 21) * 2 * pi / 28
        a[abs(a) > 0.81] = 10
        p[:, 3:7, :, 1] -= 0.012 * np.exp(-(((abs(a) - 0.39) / 0.186) ** 2))[None, None, :]
        p[:, 3:7, :, 1] += 0.004 * np.exp(-((a / 0.26) ** 2))[None, None, :]
    if s.name == "28d" and who == "Pony":
        p[:, 0, :, 2] = 0.032
        p[:, 1, :, 2] = 0.043
        p[:, 2, :, 2] = 0.064
        p[:, 1, :, 0] *= 1.15
        p[:, 1, :, 1] *= 1.3
    if s.name == "28d" and who == "Junior":
        tuck = np.exp(-((p[:, :2, :, 0] / 0.081) ** 4)) * (p[:, :2, :, 1] < 0)
        p[:, :2, :, 1] += 0.087 * tuck
        p[:, :2, :, 2] += 0.027 * tuck
        p[:, 2, 19:24, 1] -= 0.026
        p[:, 0, 18:25, 1] += 0.05
    if s.name == "28d" and who in ("Lead", "Junior", "Senior", "Host"):
        # The seat approaches the back vent when the knees flex. Leave
        # ease right across the vent, fading smoothly before the side seam.
        rear = np.maximum(0, np.sin(np.arange(28) * 2 * pi / 28))
        p[:, :3, :, 1] += np.array([0.033, 0.031, 0.022])[:, None] * rear
        p[:, 0, :, 2] -= 0.021 * rear**4
        if who == "Host":
            p[:, :2, :, 0] *= 1.09
            p[:, :2, :, 2] -= 0.015
    write(torso, p.reshape(len(p), -1, 3))
