"""A tracked 3D character in front of a packed, frame-accurate set pass."""

from math import pi
import bpy
from mathutils import Vector
import numpy as np
from forms import S, patch, material, grain, ball
from beats import timing, FPS
from performance import arc, smooth
from anatomy import Pose
from voice import articulation


def pose(cut, f):
    offset, n = timing(cut)
    t = (f - 1 + offset) / FPS
    jaw, wide, purse, seal, lift, _ = articulation(cut, t)
    u = (f - 1) / (n - 1)

    def a(*values):
        return arc(u, *values)

    if cut == "11":
        yaw = a((0, -15), (0.11, -14), (0.53, 15), (0.66, 14), (1, 0))
        nod = a((0, -4), (0.2, 1), (0.54, -10), (0.86, -2), (1, -6))
        roll = a((0, 4), (0.58, -7), (1, -3))
        gaze = a(
            (0, -0.21),
            (0.09, -0.16),
            (0.17, 0.29),
            (0.46, 0.12),
            (0.74, 0.12),
            (0.81, -0.18),
            (1, -0.09),
        )
        up = a((0, 0.06), (0.19, 0.03), (0.56, 0.12), (1, 0.02))
        smile = a((0, 0.76), (0.21, 0.53), (0.58, 0.95), (1, 0.79))
        blink = a((0, 0.04), (0.22, 0.04), (0.29, 1), (0.39, 0.02), (0.64, 0.16), (1, 0.04))
        brow = a((0, 0.23), (0.37, 0.65), (0.58, 0.42), (1, 0.12))
    elif cut == "19":
        yaw = a((0, 8), (0.18, 6), (0.51, -27), (0.81, -22), (1, -15))
        nod = a((0, 10), (0.13, 11), (0.4, -4), (0.76, 2), (1, -1))
        roll = a((0, -2), (0.51, 6), (1, 2))
        gaze = a(
            (0, -0.06), (0.085, -0.06), (0.14, -0.34), (0.48, -0.14), (0.78, -0.12), (0.9, 0.01)
        )
        up = a((0, -0.19), (0.1, -0.17), (0.22, 0.13), (0.55, 0.09), (1, 0.08))
        smile = a((0, 0.13), (0.32, 0.44), (0.56, 0.65), (0.74, 0.76), (1, 0.57))
        blink = a((0, 0.25), (0.14, 0.24), (0.2, 1), (0.28, 0), (0.51, 0), (0.86, 0.17), (1, 0.11))
        brow = a((0, -0.33), (0.34, 0.89), (0.57, 0.64), (1, 0.15))
    elif cut == "28d":
        yaw = a((0, 13), (0.36, 1), (0.76, -6), (1, -2))
        nod = a((0, 3), (0.42, -9), (0.67, -12), (1, -5))
        roll = a((0, -3), (0.43, 4), (0.76, 7), (1, 4))
        gaze = a((0, -0.2), (0.18, -0.13), (0.28, -0.015), (0.65, 0.1), (1, 0.02))
        up = a((0, 0.035), (0.57, 0.09), (1, 0.04))
        smile = a((0, 0.57), (0.41, 0.9), (0.65, 1), (1, 0.96))
        blink = a((0, 0.03), (0.47, 0.15), (0.57, 1), (0.72, 1), (0.88, 0.18), (1, 0.08))
        brow = a((0, 0.53), (0.42, 0.23), (0.68, -0.14), (1, 0.58))
    else:
        yaw = a((0, 59), (0.36, 54), (0.78, 24), (1, 29))
        nod = a((0, 2), (0.28, 5), (0.66, -9), (1, -5))
        roll = a((0, 2), (0.8, -4), (1, -2))
        gaze = a((0, 0.09), (0.28, 0.08), (0.37, -0.22), (0.71, -0.04), (1, 0.12))
        up = a((0, -0.014), (0.27, -0.08), (0.44, 0.18), (0.69, 0.13), (1, 0.09))
        smile = a((0, 0.38), (0.36, 0.45), (0.62, 0.57), (0.92, 0.74), (1, 0.75))
        blink = a((0, 0.02), (0.34, 0.09), (0.42, 1), (0.5, 0), (0.91, 0.095))
        brow = a((0, -0.13), (0.42, -0.04), (0.63, 0.62), (1, 0.38))
        jaw *= 0.71
    # Put the maximum lid and bilabial contact on an exposed frame at 25fps.
    if f == {"11": 9, "19": 8, "30b": 16}.get(cut):
        blink = 1.0
    if cut == "19" and f == 15:
        jaw, wide, purse, seal, lift = 0, 0, 0.1, 1, 0
    return Pose(
        smile=smile * (1 - 0.57 * purse - 0.29 * seal),
        jaw=0.95 * jaw,
        upper=lift * (1 - 0.36 * purse),
        wide=wide,
        purse=purse,
        blink=blink,
        skew=0.69 * np.cos(u * 4.13),
        brow=brow,
        gaze=gaze,
        up=up,
    ), np.radians([nod, roll, yaw])


def backing(sc, cut, path):
    _, n = timing(cut)
    cam = sc.camera
    rows = (n + 5) // 6
    image = bpy.data.images.load(str(path.resolve()))
    image.pack()
    image.filepath = "//" + path.name
    mat = material("Moving set " + cut, (0, 0, 0))
    nodes = mat.node_tree.nodes
    link = mat.node_tree.links.new
    emit = nodes.new("ShaderNodeEmission")
    image_node = nodes.new("ShaderNodeTexImage")
    image_node.image = image
    uv = nodes.new("ShaderNodeTexCoord")
    add = nodes.new("ShaderNodeVectorMath")
    add.operation = "ADD"
    step = add.inputs[1]
    mult = nodes.new("ShaderNodeVectorMath")
    mult.operation = "MULTIPLY"
    mult.inputs[1].default_value = (1 / 6, 1 / rows, 1)
    inset = nodes.new("ShaderNodeVectorMath")
    inset.operation = "SCALE"
    inset.inputs["Scale"].default_value = 0.986
    link(uv.outputs["Window"], inset.inputs[0])
    link(inset.outputs[0], add.inputs[0])
    link(add.outputs[0], mult.inputs[0])
    link(mult.outputs[0], image_node.inputs[0])
    link(image_node.outputs[0], emit.inputs["Color"])
    emit.inputs[1].default_value = {"11": 0.84, "28d": 1.25, "19": 1.07, "30b": 0.81}[cut]
    link(emit.outputs[0], nodes["Material Output"].inputs[0])
    slab = patch(
        "Set and cast",
        cam,
        [[(-3, -2, -3), (3, -2, -3)], [(-3, 2, -3), (3, 2, -3)]],
        mat,
        0,
        False,
    )
    for p in (
        "visible_shadow",
        "visible_diffuse",
        "visible_glossy",
        "visible_transmission",
        "visible_volume_scatter",
    ):
        setattr(slab, p, False)
    for i in range(n):
        step.default_value = (i % 6 + 0.007, i // 6 + 0.007, 0)
        step.keyframe_insert("default_value", frame=i + 1)
    for c in mat.node_tree.animation_data.action.fcurves:
        for key in c.keyframe_points:
            key.interpolation = "CONSTANT"


def light(sc, cut):
    key, fill, edge, sky = [sc.objects[k].data for k in ("Key", "Fill", "Edge", "Sky")]
    if cut == "19":
        key.color = (0.88, 0.92, 1)
        key.energy *= 0.91
        fill.color = (1, 0.81, 0.68)
        fill.energy *= 1.18
        edge.color = (0.67, 0.8, 1)
        edge.energy *= 1.6
        sky.energy *= 1.3
        sc.world.color = (0.14, 0.18, 0.28)
    elif cut == "28d":
        key.color = (1, 0.69, 0.42)
        edge.energy *= 1.37
        sky.color = (1, 0.58, 0.29)
        fill.color = (1, 0.75, 0.53)
        fill.energy *= 1.33
        for f, v in [(1, 0), (12, 0), (14, 0.38), (17, 0)]:
            sc.view_settings.exposure = 0.17 + v
            sc.view_settings.keyframe_insert("exposure", frame=f)
    elif cut == "30b":
        key.color = (0.38, 0.56, 1)
        key.energy *= 0.56
        edge.color = (0.30, 0.56, 1)
        edge.energy *= 2.3
        sky.color = (0.46, 0.68, 1)
        fill.color = (1, 0.54, 0.29)
        fill.energy *= 1.88
        sc.world.color = (0.028, 0.05, 0.125)
        sc.objects["Silk"].data.energy *= 0.58
        sc.view_settings.exposure = -0.17


def staging(sc, cut):
    _, n = timing(cut)
    cam = sc.camera
    cam.animation_data_clear()
    cam.data.animation_data_clear()
    h = sc.objects["Head turn"]
    chest = sc.objects["Breath"]
    for f in range(1, n + 1):
        sc.frame_set(f)
        u = (f - 1) / (n - 1)
        turn = pose(cut, f)[1]
        sway = np.sin(u * pi * 2.25)
        bob = np.sin(u * pi * 2.7 + 0.14)
        step = 9 * np.sin(u * 4.2 * pi) if cut == "30b" else 0
        breath = 6 * bob + step
        chest.rotation_euler = (
            0.019 * bob + 0.032 * (cut == "19"),
            turn[1] * 0.31,
            turn[2] * (0.59 if cut == "30b" else 0.42),
        )
        chest.location = (7 * sway, 0, -26 + breath)
        h.location = (7 * sway + turn[1] * 102, -13 - 8 * np.sin(pi * u), breath + turn[0] * 16)
        for ob in [chest, h]:
            ob.keyframe_insert("location", frame=f)
        chest.keyframe_insert("rotation_euler", frame=f)
        center = {"11": 26, "19": -59, "28d": -78, "30b": 76}[cut]
        cam.location = Vector((center + 45 * (u - 0.5), -1660, 22)) * S
        target = Vector((center, -40, -59 + 4 * np.sin(u * pi))) * S
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = {"11": 39.3, "19": 39.7, "28d": 38.6, "30b": 39.1}[cut] + 1.35 * smooth(
            u, 0, 1
        )
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_euler", frame=f)
        cam.data.keyframe_insert("lens", frame=f)
    sc.frame_set(1)


def winter(sc):
    coat = sc.objects["Breath"]
    red = material("Carmine knit", (0.34, 0.014, 0.031), 0.75)
    red.node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value = 0.38
    grain(red, 156, 0.00094, 0.69)
    # Tuck the jacket facings under the scarf instead of cutting through the knit.
    for ob in coat.children:
        if ob.name.startswith(("Lapel", "Gorge seam", "Pick stitch")):
            for vertex in ob.data.vertices:
                x, y, z = vertex.co
                vertex.co.y += smooth(z, -535, -382) * smooth(-y, 45, 124) * 93
    u = np.linspace(0, 2 * pi, 384, endpoint=False)
    for j in range(3):
        grid = []
        for v in np.linspace(-pi, pi, 15):
            r = 140 + 29 * j + 36 * np.cos(v) + 1.64 * np.cos(93 * u + 1.55 * np.sin(2 * v))
            z = (
                -286
                - 41 * j
                + 43 * np.sin(v)
                + 15 * np.sin(2 * u - 2 * j)
                + 21 * np.sin(u + j * 0.87)
                - 36 * np.maximum(np.cos(u), 0)
            )
            if j == 0:
                # Fold the inner tube down under the moving jaw, retaining the outer roll.
                z -= 0.5 * (1 + np.sin(v)) * (23 + 23 * np.maximum(np.cos(u), 0))
            grid.append(np.stack([r * np.sin(u), -33 - (r + 22) * np.cos(u), z], axis=1))
        patch("Scarf", coat, grid, red, 1)
    # A folded free end of the scarf drapes over the coat.
    tail = []
    for q in np.linspace(0, 1, 14):
        u = np.linspace(-1, 1, 13)
        tail.append(
            np.stack(
                [
                    51 + 58 * u + q * 73,
                    -232 - 43 * smooth(q, 0, 0.49) + 7 * np.sin(u * 5 + q * 2),
                    -397 - 287 * q + 5 * u,
                ],
                axis=1,
            )
        )
    ob = patch("Scarf end", coat, tail, red, 2, False, True)
    ob.modifiers.new("Double knit", "SOLIDIFY").thickness = 11
    rng = np.random.default_rng(419)
    mist = material("Snow", (0.84, 0.9, 1))
    p = mist.node_tree.nodes["Principled BSDF"]
    p.inputs["Emission Color"].default_value = (0.54, 0.69, 1, 1)
    p.inputs["Emission Strength"].default_value = 0.57
    for i in range(48):
        x, y, z = rng.uniform(-0.38, 0.38), rng.uniform(-0.28, 0.6), rng.uniform(-0.18, 0.36)
        r = rng.uniform(0.00048, 0.00172)
        ob = ball("Falling snow", None, (0, 0, 0), (r, r, r), mist, 8)
        for f in (1, 12, 24, 36):
            ob.location = (x - 0.0014 * f + 0.009 * np.sin(i + f * 0.15), y, z - 0.0061 * f)
            ob.keyframe_insert("location", frame=f)
