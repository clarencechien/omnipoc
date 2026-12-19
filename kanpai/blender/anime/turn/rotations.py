"""Independent orthographic review of the actors as posed in shot 28d."""

from mathutils import Vector
import bpy
from forms import obj, mesh
from sets import lit, soft
from measure import MARKS


def photograph(scene, folder, worker, tmp, output):
    full = folder.parent.name == "bodies"
    visible = {
        o
        for o in scene.objects
        if not o.hide_render and o.type not in ("ARMATURE", "CAMERA", "EMPTY")
    }
    for o in visible:
        o.hide_render = True
    scene.timeline_markers.clear()
    cam = scene.camera = obj("Review", bpy.data.cameras.new("Orthographic"))
    cam.data.type = "ORTHO"
    bg = mesh(
        "Paper",
        None,
        [(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)],
        [(0, 1, 2, 3)],
        lit("Gray", (0.62, 0.66, 0.75), 1.09),
    )
    for who in MARKS:
        h = scene.objects["Salaryman"] if who == "Lead" else scene.objects[who + ".Head"]
        sp = scene.objects[who + ".Spine"]
        objs = {
            *scene.objects["Rig." + who].children_recursive,
            h,
            *h.children_recursive,
            *sp.children_recursive,
            scene.objects["Suit " + who],
            scene.objects["Strands " + who],
        }
        if who == "Pony":
            tie = scene.objects["Ponytail"]
            objs.update([tie, *tie.children_recursive])
        for o in objs & visible:
            o.hide_render = False
        head = h if who == "Lead" else next(o for o in h.children if o.name.startswith("Portrait"))
        point = head.matrix_world.translation
        rot = head.matrix_world.to_quaternion()
        target = point + rot @ Vector((0, 0.007, -0.054))
        cam.data.ortho_scale = 1.02 if who not in ("Pony", "Host", "Senior") else 1.11
        if full:
            rig = scene.objects["Rig." + who]
            rot = rig.matrix_world.to_quaternion()
            target = rig.matrix_world.translation + rot @ Vector((0, -0.121, 0.995))
            point = target + Vector((0, 0, 0.21))
            cam.data.ortho_scale = 3.93
        for j, d in enumerate([(0, -1, 0), (-1, 0, 0), (0, 1, 0)]):
            size = 2.18 if full else 1.0
            view = Vector(d)
            orient = rot @ (-view).to_track_quat("-Z", "Y")
            cam.location = target + rot @ view * (size * 1.79)
            cam.rotation_euler = orient.to_euler()
            bg.location = target - rot @ view * (size * 0.71)
            bg.rotation_euler = cam.rotation_euler
            initial = set(scene.objects)
            for v, p, col, r in [
                ((-0.53, 0.47, 0.57), 25, (1, 0.815, 0.705), 0.49),
                ((0.47, 0.17, 0.65), 14, (1, 0.9, 0.82), 0.7),
                ((-0.36, 0.36, -0.47), 57, (1, 0.57, 0.31), 0.34),
                ((0.32, 0.54, -0.12), 16, (1, 0.86, 0.74), 0.4),
            ]:
                soft(point + orient @ Vector(v) * size, point, p * size**2, col, r * size)
            bpy.context.view_layer.update()
            output(scene, folder / f"{who}-{j}.png", worker, tmp)
            print("PORTRAIT", who, j, flush=True)
            for o in set(scene.objects) - initial:
                o.hide_render = True
        for o in objs & visible:
            o.hide_render = True
