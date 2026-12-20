"""Small closed-mouth acting rig and camera turn for the Lead portrait."""

import bpy
import numpy as np
from math import pi


def driver(out, prop, channel, controls, formula, index=None):
    fc = out.driver_add(prop) if index is None else out.driver_add(prop, index)
    var = fc.driver.variables.new()
    var.name = "p"
    var.targets[0].id = controls
    var.targets[0].data_path = '["' + channel + '"]'
    fc.driver.expression = formula


def smile(coords):
    # Deform the lip line, both commissures and the adjacent skin in one
    # coordinate frame. Keep the philtrum, chin point and rim of the eye still.
    x, d, z = coords.T * 100
    a = np.abs(x)
    r = 142 - z
    corner = np.exp(-(((a - 24) / 12) ** 2) - ((r - 185.5) / 7.5) ** 2)
    cheek = np.exp(-(((a - 34) / 16) ** 2) - ((r - 171) / 10.5) ** 2)
    lip = np.exp(-((x / 18) ** 2) - ((r - 192) / 8) ** 2)
    weight = np.clip((-d - 23) / 15, 0, 1)
    offset = np.stack(
        (
            x * 0.109 * corner + x * 0.026 * cheek,
            0.82 * corner - 1.71 * cheek + 0.4 * lip,
            3.06 * corner + 2.17 * cheek - 0.62 * lip,
        ),
        axis=1,
    )
    return coords + 0.01 * offset * weight[:, None]


def rig_face(controls):
    for o in list(bpy.context.scene.objects):
        name = o.name
        if name.startswith("Head /"):
            o.shape_key_add(name="Soft smile")
            key = o.shape_key_add(name="Cheek raise and smile")
            key.slider_min = -1
            pos = np.zeros((len(key.data), 3), "f")
            key.data.foreach_get("co", pos.ravel())
            moved = smile(pos).astype("f")
            key.data.foreach_set("co", moved.ravel())
            driver(key, "value", "smile", controls, "p")
        if name.startswith("Smile corner"):
            for i, delta in enumerate(smile(np.array([o.location]))[0] - o.location):
                driver(o, "location", "smile", controls, f"{o.location[i]}+p*({delta})", i)
        if name.startswith("Lip seam"):
            o.shape_key_add(name="Soft smile")
            key = o.shape_key_add(name="Corner pull")
            key.slider_min = -1
            coords = np.array([p.co for p in key.data])
            delta = smile(coords) - coords
            for pt, offset in zip(key.data, delta):
                pt.co[:] = np.array(pt.co) + offset
                pt.handle_left[:] = np.array(pt.handle_left) + offset
                pt.handle_right[:] = np.array(pt.handle_right) + offset
            driver(key, "value", "smile", controls, "p")
        if name.startswith(("Brow arch", "Brow taper", "Arch stroke")):
            driver(o, "location", "brows", controls, "p*.036", 2)
            driver(o, "location", "brows", controls, "-p*.005", 1)
            driver(o, "rotation_euler", "brows", controls, "p*.048", 1)


def take(scene, axis, controls):
    # Six seconds, with a hold for the expression, a complete revolution
    # and a matching endpoint for playback as a loop.
    scene.render.fps = 25
    scene.frame_start = 1
    scene.frame_end = 150
    for frame, deg in [(1, 0), (21, 7), (76, 180), (131, 353), (151, 360)]:
        axis.rotation_euler.z = -deg * pi / 180
        axis.keyframe_insert("rotation_euler", index=2, frame=frame)
    keys = {
        "blink": [
            (1, 0),
            (7, 0),
            (9, 1),
            (10, 1),
            (14, 0.025),
            (21, 0.078),
            (31, 0.025),
            (39, 0),
            (114, 0),
            (123, 0),
            (125, 1),
            (129, 0),
            (151, 0),
        ],
        "look_x": [
            (1, 0),
            (6, 0),
            (10, -0.31),
            (17, -0.35),
            (27, -0.48),
            (42, 0),
            (114, 0),
            (125, 0.24),
            (136, 0.16),
            (140, 0),
            (151, 0),
        ],
        "look_up": [
            (1, 0),
            (6, 0),
            (10, -0.32),
            (19, 0.06),
            (35, 0),
            (119, 0),
            (125, -0.16),
            (133, 0.075),
            (149, 0),
            (151, 0),
        ],
        "smile": [
            (1, 0),
            (8, -0.25),
            (22, 0.98),
            (29, 0.81),
            (46, 0.04),
            (113, 0.02),
            (124, -0.41),
            (139, 0.38),
            (151, 0),
        ],
        "brows": [
            (1, 0),
            (9, -0.36),
            (18, 0.61),
            (28, 0.17),
            (42, 0),
            (117, 0),
            (125, -0.18),
            (133, 0.68),
            (151, 0),
        ],
    }
    for channel, values in keys.items():
        for frame, value in values:
            controls[channel] = float(value)
            controls.keyframe_insert('["' + channel + '"]', frame=frame)
    for name, frame in [("Front", 1), ("Lids closed", 9), ("Smile", 22), ("Back", 76), ("Blink", 125)]:
        scene.timeline_markers.new(name, frame=frame)
    scene.frame_set(1)
