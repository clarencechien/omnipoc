"""Calibrated softboxes and ortho inspection cameras for the cast library."""

import sys, bpy
from pathlib import Path
import numpy as np
from math import sin, cos, pi
from mathutils import Vector, Matrix

D = Path(__file__).resolve().parent
sys.path[:0] = [str(D)]
from shapes import blank
from face import Head


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def configure(s, samples=16, world=(0.31, 0.21, 0.19), transparent=False):
    s.render.engine = "CYCLES"
    s.render.use_persistent_data = True
    s.cycles.samples = samples
    s.cycles.max_bounces = 5
    s.cycles.diffuse_bounces = 3
    s.cycles.glossy_bounces = 3
    s.cycles.transparent_max_bounces = 8
    s.cycles.transmission_bounces = 4
    s.cycles.use_adaptive_sampling = False
    s.cycles.seed = 638
    s.cycles.use_denoising = False
    s.cycles.sample_clamp_indirect = 3
    s.render.film_transparent = transparent
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    s.render.resolution_percentage = 100
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.view_settings.exposure = -1.38
    s.render.fps = 25
    s.world = bpy.data.worlds.new("Warm bounce")
    s.world.color = world
    s.world.use_nodes = True
    s.world.node_tree.nodes["Background"].inputs[0].default_value = (*world, 1)
    tree = s.world.node_tree
    back = tree.nodes.get("Background")
    light = tree.nodes.new("ShaderNodeLightPath")
    tone = tree.nodes.new("ShaderNodeMixRGB")
    tone.inputs[1].default_value = (*world, 1.0)
    tone.inputs[2].default_value = (3.72, 2.38, 1.98, 1.0)
    # Photographer's cyclorama. Only the camera sees this falloff.
    screen = tree.nodes.new("ShaderNodeTexCoord")
    dist = tree.nodes.new("ShaderNodeVectorMath")
    dist.operation = "DISTANCE"
    dist.inputs[1].default_value = (0.372, 0.356, 0.0)
    bg = tree.nodes.new("ShaderNodeValToRGB")
    bg.color_ramp.interpolation = "EASE"
    bg.color_ramp.elements[0].color = (6.13, 3.592, 2.34, 1.0)
    bg.color_ramp.elements[1].position = 0.873
    bg.color_ramp.elements[1].color = (2.576, 1.253, 0.872, 1.0)
    tree.links.new(screen.outputs["Window"], dist.inputs[0])
    tree.links.new(dist.outputs["Value"], bg.inputs[0])
    tree.links.new(bg.outputs["Color"], tone.inputs[2])
    tree.links.new(light.outputs["Is Camera Ray"], tone.inputs[0])
    tree.links.new(tone.outputs[0], back.inputs[0])
    cam = bpy.data.objects.new("Key art", bpy.data.cameras.new("Portrait"))
    s.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    s.camera = cam
    return cam


def aim(obj, target):
    obj.rotation_euler = (obj.location - Vector(target)).to_track_quat("Z", "Y").to_euler()


def lamp(s, tag, loc, target, watts, size, color):
    data = bpy.data.lights.new(tag, "AREA")
    data.color = color
    if isinstance(size, tuple):
        data.shape = "RECTANGLE"
        data.size = size[0]
        data.size_y = size[1]
    else:
        data.shape = "DISK"
        data.size = size
    data.energy = watts
    o = bpy.data.objects.new(tag, data)
    s.collection.objects.link(o)
    o.location = loc
    aim(o, target)
    return o


def key(s, target=(0, 0, 0), scale=1, reverse=False):
    def box(name, pos, watts, size, color):
        c = np.array(pos)
        if reverse:
            c[0] *= -1
        loc = c * scale + target
        return lamp(
            s,
            name,
            loc,
            target,
            watts * scale**2,
            (size[0] * scale, size[1] * scale) if isinstance(size, tuple) else size * scale,
            color,
        )

    box("Window", (0.539, -0.938, 0.698), 71.31, 0.536, (1.0, 0.784, 0.462))
    box("Bounce", (-0.324, -0.521, 0.048), 7.184, 0.757, (1.0, 0.644, 0.325))
    box("Wrap", (-0.258, 0.627, 0.261), 222, (0.115, 0.837), (1.0, 0.446, 0.085))
    box("Halo", (-0.268, 0.496, 0.264), 62, (0.126, 0.724), (1.0, 0.389, 0.06))
    box("Window edge", (0.471, 0.456, 0.214), 34.3, (0.142, 0.49), (1.0, 0.572, 0.391))
    box("Skylight", (0.13, 0.235, 0.71), 6.16, 0.693, (0.84, 0.85, 1))
    box("Copper filaments", (-0.586, -0.117, 0.316), 10.912, (0.133, 0.756), (1.0, 0.491, 0.137))
    box("Amber comb", (-0.296, 0.596, 0.012), 39, (0.075, 0.781), (1.0, 0.399, 0.053))
    box("Velvet", (-0.411, 0.28, -0.126), 26.0, (0.098, 0.411), (1.0, 0.421, 0.169))
    box("Peach", (0.123, -0.328, -0.414), 2.179, 0.576, (1.0, 0.65, 0.357))


def shoot(s, dest, width, height, denoise=True, quality=96):
    s.render.resolution_x = width
    s.render.resolution_y = height
    s.render.filepath = str(dest)
    if str(dest).endswith(".jpg"):
        s.render.image_settings.file_format = "JPEG"
        s.render.image_settings.quality = quality
        s.render.image_settings.color_mode = "RGB"
    else:
        s.render.image_settings.file_format = "PNG"
    if denoise:
        # Debian Cycles does not bundle Open Image Denoise.
        from light import photograph

        photograph(s, dest)
    else:
        bpy.ops.render.render(write_still=True)


def point(s, x=0, v=0, z=0, az=0, elev=0, scale=0.5):
    target = Vector((x, v, z))
    rot = Matrix.Rotation(az * pi / 180, 3, "Z") @ Matrix.Rotation((90 - elev) * pi / 180, 3, "X")
    s.camera.location = target + rot @ Vector((0, 0, 3.45))
    s.camera.rotation_euler = rot.to_euler()
    s.camera.data.ortho_scale = scale


def expressions(kind):
    return dict(
        zip(
            ("jaw", "smile", "cheek", "blink", "brows", "look_x", "look_up", "wide", "round", "asym"),
            {
                "soft": (0, 0.598, 0.146, 0, 0.056, 0.009, 0.015, 0, 0, -0.22),
                "open": (0.948, 0.69, 0.29, 0, 0.156, 0.012, 0.09, 0.143, 0, 0.17),
                "laugh": (0.953, 0.94, 0.995, 1, 0.39, 0, -0.12, 0.22, 0, -0.21),
                "joy": (0.49, 0.886, 0.68, 0.028, 0.245, 0.16, 0.28, 0.46, 0, 0.32),
                "o": (0.61, 0.04, 0.023, 0, 0.28, -0.29, 0.115, 0, 0.974, -0.154),
                "closed": (0, 0.28, 0.04, 1, -0.133, 0, 0, 0, 0, 0),
                "default": (0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
            }[kind],
        )
    )


def face_tests(work, who, size, samples, poses):
    s = clear()
    cam = configure(s, samples)
    root = blank("Skull " + who)
    factor = 0.001
    h = Head(who, root, factor)
    ctrl = h.setup()
    if "bald" not in poses:
        from groom3 import style

        style(h)
    key(s)
    for i, pose in enumerate(poses):
        if pose in ("bald", "file", "long"):
            continue
        argv = pose.split(":")
        p = argv[0]
        az = float(argv[1]) if len(argv) > 1 else 0
        for label, v in expressions(p).items():
            ctrl[label] = v
        ctrl.update_tag()
        s.frame_set(i + 1)
        root.rotation_euler.z = -az * pi / 180.0
        point(
            s,
            0,
            0,
            -0.022 if "bald" not in poses else -0.003,
            0,
            0,
            0.492 if "bald" not in poses else 0.373,
        )
        if "long" in poses:
            point(
                s, -0.019 * cos(az * pi / 180.0) + 0.079 * sin(az * pi / 180.0), 0, -0.069, 0, 0, 0.606
            )
        shoot(s, work / (who + "-" + pose.replace(":", "-") + ".jpg"), size, size, denoise=samples > 0)
    if "file" in poses:
        s.render.filepath = "//portrait.png"
        bpy.ops.wm.save_as_mainfile(filepath=str(work / (who + ".blend")), compress=True)


if __name__ == "__main__":
    work, who, size, samples, *poses = sys.argv[sys.argv.index("--") + 1 :]
    work = Path(work).resolve()
    work.mkdir(parents=True, exist_ok=True)
    face_tests(work, who, int(size), int(samples), poses)
