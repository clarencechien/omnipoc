"""Creases at the actual MP and IP joints in a material coordinate chart.

Run the anatomical projection once at bind time. A floating-point height
texture holds details narrower than one cage edge. Coordinates follow the
same vertices throughout articulation. Neither silhouette nor contact
geometry is changed by this shader.
"""

import bpy
import numpy as np

from handpose import sizes
from izakaya_palm import read, weights
from joints import smooth, unit
from grip_muscles import gauss

CHART = "Grip | dorsal chart"
SIZE = (768, 416)
LEFT, BOTTOM, SPAN, HEIGHT = -50, -65, 256, 130


def chart(knuckles, edges, relief):
    """Signed height in mm, joint colour and wrinkle mask, all linear."""
    nx, ny = SIZE
    x = LEFT + (np.arange(nx, dtype="f")[None, :] + 0.5) * (SPAN / nx)
    y = BOTTOM + (np.arange(ny, dtype="f")[:, None] + 0.5) * (HEIGHT / ny)
    span = (knuckles[0, 1] - knuckles[-1, 1]) / 62
    rise = np.zeros((ny, nx), "f")
    blush, shadow = rise.copy(), rise.copy()
    for j, (mcp, joints) in enumerate(zip(knuckles, edges)):
        # Splay the four lanes from the retinaculum to the MCP landmarks.
        u = x / mcp[0]
        lane = (0.28 + 0.72 * smooth((u + 0.05) / 1.14)) * mcp[1] + (1 - u) * 1.9
        d = (y - lane) / span
        crown = gauss(x - mcp[0] + 2.4, 11) * gauss(d, 8.2)
        flank = gauss(x - mcp[0] + 4.1, 15) * gauss(d, 10)
        ray = smooth((u + 0.1) / 0.47) * smooth((1.15 - u) / 0.45)
        tendon = ray * (gauss(d, 3.64) - 0.44 * gauss(d, 7.31))
        rise += relief * (0.51 * crown + 0.68 * tendon)
        blush += 0.39 * flank + 0.12 * crown
        shadow += 0.19 * ray * gauss(abs(d) - 5.4, 2.8)
        # Offset fine crescents. Keep them short and do not wrap the
        # entire phalanx, which reads as a mechanical joint.
        for k, joint in enumerate(joints):
            s = (y - joint[1]) / span
            arc = x - joint[0] + 0.048 * s * s + (0.08 if j % 2 else -0.14) * s
            cross = gauss(s, 6.0 if not k else 5.2)
            extent = 1 if not k else 0.64
            folds = (
                gauss(arc + 2.48, 1.05)
                + 0.72 * gauss(arc - 2.04, 0.97)
                + 0.27 * gauss(arc - 4.3, 0.78) * gauss(s - 1.5, 3.72)
            ) * cross
            cushion = gauss(x - joint[0], 8.4) * gauss(s, 7.75)
            rise += extent * relief * (0.49 * cushion - 0.43 * folds)
            blush += extent * (0.61 * cushion + 0.12 * folds)
            shadow += extent * 0.85 * folds
    # A sloping wrist valley and two asymmetric bony landmarks. Suppress
    # the dorsal valley at the thumb base so it never forms a bracelet.
    v = y / span
    cleft = x - 2.08 + 0.008 * v**2 - 0.074 * v
    valley = gauss(cleft, 5.8) * gauss(v + 4, 20)
    head = gauss(x + 6, 10) * gauss(v + 21, 9)
    rise += relief * (0.78 * head - 0.31 * valley + 0.33 * gauss(x - 3, 14) * gauss(v - 23, 11))
    blush += 0.21 * head
    shadow += 0.28 * valley
    if not all(np.isfinite(a).all() for a in (rise, blush, shadow)):
        raise ValueError("Nonfinite hand surface")
    image = np.stack([rise, np.minimum(1, blush), np.minimum(1, shadow), np.ones_like(rise)], 2)
    return np.ascontiguousarray(image, dtype="f")


def detail(a, strain):
    t = a.take
    (tag,) = t.props
    mesh = a.surfaces["Arm" + tag]
    m = mesh.data
    scale = sizes(t.who)
    origin = t.rest["Wrist" + tag][0]
    fingers = np.stack(
        [[t.rest[f"Finger.{j}.{k}" + tag][0] for k in range(1, 4)] for j in range(2, 6)]
    )
    axis = unit(fingers[:, 0].mean(0) - origin)
    side = fingers[0, 0] - fingers[-1, 0]
    radial = unit(side - (side @ axis) * axis)
    back = unit(np.cross(axis, radial))
    back *= np.sign(back[0]) * (1 if tag == ".L" else -1)
    axes = np.stack([axis, radial, back], 1)

    def local(p):
        return (p - origin) @ axes * 1000 / scale

    points = local(read(m))
    w, end = weights(mesh, m)
    mask = smooth((read(m, "normal") @ back + 0.08) / 0.77) * (1 - w[:, 1]) * (1 - end * 0.85)
    uv = np.column_stack(((points[:, 0] - LEFT) / SPAN, (points[:, 1] - BOTTOM) / HEIGHT, mask))
    attr = m.attributes.new(CHART, "FLOAT_VECTOR", "POINT")
    attr.data.foreach_set("vector", np.asarray(uv, "f").ravel())
    m.update()
    p = local(fingers)
    rgba = chart(p[:, 0], p[:, 1:], 1.03 if a.senior else 0.96 if a.male else 0.78)
    img = bpy.data.images.new("Grip | " + a.who, *SIZE, alpha=False, float_buffer=True)
    img.colorspace_settings.name = "Non-Color"
    img.pixels.foreach_set(rgba.ravel())
    img.update()
    tree = a.skin.node_tree
    link = tree.links.new

    def node(typ, x, y):
        n = tree.nodes.new("ShaderNode" + typ)
        n.location = x, y
        return n

    tex = node("Attribute", -1630, -1120)
    tex.attribute_name = CHART
    split = node("SeparateXYZ", -1380, -1070)
    link(tex.outputs["Vector"], split.inputs[0])
    tap = node("TexImage", -1370, -1340)
    tap.image = img
    tap.extension = "CLIP"
    tap.interpolation = "Linear"
    link(tex.outputs["Vector"], tap.inputs["Vector"])
    chan = node("SeparateXYZ", -1030, -1350)
    link(tap.outputs["Color"], chan.inputs[0])
    # Tension is evaluated on the deformed skin. On a raised knuckle
    # the crest becomes clearer. On the palm and at the nail, fade out.
    drive = node("Math", -1160, -810)
    drive.operation = "MULTIPLY_ADD"
    drive.inputs[1].default_value = 296
    drive.inputs[2].default_value = 0.78
    drive.use_clamp = True
    link(strain, drive.inputs[0])
    weight = node("Math", -898, -883)
    weight.operation = "MULTIPLY"
    link(split.outputs[2], weight.inputs[0])
    link(drive.outputs[0], weight.inputs[1])
    shader = tree.nodes["Principled BSDF"]
    colour = shader.inputs["Base Color"]
    source = colour.links[0].from_socket
    for j, tint in enumerate(((1.026, 0.714, 0.681, 1), (0.78, 0.52, 0.44, 1))):
        factor = node("Math", -663, -1110 - 215 * j)
        factor.operation = "MULTIPLY"
        link(weight.outputs[0], factor.inputs[0])
        link(chan.outputs[j + 1], factor.inputs[1])
        mix = node("MixRGB", -447 + 210 * j, -960)
        mix.blend_type = "MULTIPLY"
        mix.inputs[2].default_value = tint
        link(factor.outputs[0], mix.inputs[0])
        link(source, mix.inputs[1])
        source = mix.outputs[0]
    link(source, colour)
    n = shader.inputs["Normal"]
    bump = node("Bump", -110, -642)
    bump.inputs["Distance"].default_value = 0.001 * scale
    if n.links:
        link(n.links[0].from_socket, bump.inputs["Normal"])
    link(weight.outputs[0], bump.inputs["Strength"])
    link(chan.outputs[0], bump.inputs["Height"])
    link(bump.outputs[0], n)
