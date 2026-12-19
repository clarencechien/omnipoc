"""Photograph the six fitted heads with the same ordering as the design board."""

from mathutils import Vector
import bpy
from forms import obj, mesh
from sets import lit, soft


def photograph(scene, folder, worker, tmp, output):
    # From the posed group render, isolate a bust for a new camera. No
    # deformation or image-space face replacement in this review pass.
    visible = {
        o
        for o in scene.objects
        if not o.hide_render and o.type not in ("EMPTY", "ARMATURE", "CAMERA")
    }
    for o in visible:
        o.hide_render = True
    c = obj("Portrait camera", bpy.data.cameras.new("Study"))
    scene.timeline_markers.clear()
    scene.camera = c
    c.data.lens = 77
    c.data.sensor_width = 36
    bg = mesh(
        "Paper",
        None,
        [(-3, 0, -3), (3, 0, -3), (3, 0, 3), (-3, 0, 3)],
        [(0, 1, 2, 3)],
        lit("Apricot", (0.984, 0.577, 0.39), 1.02),
    )
    for who in ("Lead", "Junior", "Senior", "Bob", "Pony", "Host"):
        h = scene.objects["Salaryman"] if who == "Lead" else scene.objects[who + ".Head"]
        root = scene.objects[who + ".Spine"]
        keep = set(root.children_recursive + [h] + h.children_recursive)
        keep.update(o for o in scene.objects["Rig." + who].children if o.name.startswith("Wool"))
        keep.add(scene.objects["Strands " + who])
        keep.add(scene.objects["Suit " + who])
        if who == "Pony":
            tie = scene.objects["Ponytail"]
            keep.update([tie] + tie.children_recursive)
        for o in visible & keep:
            o.hide_render = False
        center = (
            h if who == "Lead" else next(o for o in h.children if o.name.startswith("Portrait"))
        )
        rot = center.matrix_world.to_quaternion()
        point = center.matrix_world.translation
        target = point + Vector((0, 0, -0.035))
        eye = rot @ Vector((-0.61 if who == "Pony" else -0.33, -1, 0.018))
        eye.z = -0.025
        c.location = target + eye.normalized() * (2.06 if who in ("Senior", "Host") else 1.96)
        c.rotation_euler = (target - c.location).to_track_quat("-Z", "Y").to_euler()
        bg.location = target - eye * 0.76
        bg.rotation_euler.z = c.rotation_euler.z
        lights = set(scene.objects)
        for loc, power, color, size in [
            ((-0.52, -0.64, 0.55), 21, (1, 0.756, 0.55), 0.54),
            ((0.44, -0.71, 0.23), 11, (1, 0.82, 0.73), 0.81),
            ((-0.32, 0.43, 0.43), 105, (1, 0.48, 0.162), 0.34),
            ((0.32, 0.35, 0.58), 18, (1, 0.792, 0.603), 0.35),
        ]:
            soft(point + rot @ Vector(loc), point, power, color, size)
        bpy.context.view_layer.update()
        output(scene, folder / (who + ".png"), worker, tmp)
        for o in set(scene.objects) - lights:
            o.hide_render = True
        for o in visible & keep:
            o.hide_render = True
