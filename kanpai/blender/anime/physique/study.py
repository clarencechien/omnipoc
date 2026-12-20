"""Cycles tests of the posed geometry without the rest of the set."""

import json
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector
from exposure import render


def draw(s, work, args):
    who = args[0] if args else "Lead"
    r = s.objects["Rig." + who]
    base = set([r, *r.children_recursive])
    for obj in s.objects:
        if obj not in base:
            obj.hide_render = True
    for m in list(s.timeline_markers):
        if m.camera:
            s.timeline_markers.remove(m)
    cam = bpy.data.objects.new("Fitting room", bpy.data.cameras.new("Portrait"))
    s.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    s.camera = cam
    s.render.film_transparent = True
    s.render.resolution_x = s.render.resolution_y = 530
    s.cycles.samples = 7
    s.cycles.max_bounces = 3
    s.view_settings.exposure = -0.12
    lamps = []
    for i, (w, sz, clr) in enumerate(
        [(50, 0.97, (1, 0.89, 0.77)), (18, 1.1, (0.65, 0.79, 1)), (64, 0.54, (1, 0.62, 0.33))]
    ):
        light = bpy.data.lights.new("Studio", "AREA")
        light.energy = w
        light.color = clr
        light.size = sz
        o = bpy.data.objects.new("Soft", light)
        s.collection.objects.link(o)
        lamps.append(o)
    for key in args[1:]:
        kind, number = key.split("-")
        s.frame_set(int(number))
        if kind in ("whole", "turn", "sideview"):
            s.render.resolution_x = 640
            s.render.resolution_y = 992
            basis = s.objects[who + ".Spine"].matrix_world
            target = basis @ Vector((0, 0, -0.028))
            zoom = 2.015
            offset = {"whole": 0.0, "turn": 0.64, "sideview": 2.1}[kind]
            rot = r.matrix_world.to_quaternion() @ Vector((offset, -1, 0.038)).to_track_quat("Z", "Y")
        elif kind == "keys":
            mid = r.matrix_world @ ((r.pose.bones["Palm.L"].head + r.pose.bones["Palm.R"].head) * 0.5)
            desk = min(
                [o for o in s.objects if o.name.startswith("Laptop")],
                key=lambda o: (mid - o.matrix_world.translation).length,
            )
            for ob in desk.children_recursive:
                ob.hide_render = False
            s.render.resolution_x = 860
            s.render.resolution_y = 510
            basis = desk.matrix_world
            target = basis @ Vector((0, -0.024, 0.052))
            zoom = 0.414
            rot = basis.to_quaternion() @ Matrix.Rotation(-0.19, 3, "X").to_quaternion()
        elif kind in ("L", "R", "r", "l"):
            s.render.resolution_x = s.render.resolution_y = 530
            side = "." + kind.upper()
            grip = "Digit.5.1" + side in r.pose.bones
            basis = r.matrix_world @ r.pose.bones[("Hand" if grip else "Palm") + side].matrix
            target = basis @ Vector((0, 0, 0.022) if grip else (0, 0.046, 0))
            if grip:
                direction = (-0.88, 0.15, 0.63) if kind == "R" else (0.93, 0.2, 0.18)
            else:
                direction = (0.32, -0.22, 1) if kind.isupper() else (-0.36, 0.22, -1)
            zoom = 0.223 if grip else 0.198
            forward = Vector(direction).normalized()
            right = Vector((0, 1, 0)).cross(forward).normalized()
            up = forward.cross(right)
            rot = basis.to_quaternion() @ Matrix((right, up, forward)).transposed().to_quaternion()
        else:
            s.render.resolution_x = 680
            s.render.resolution_y = 790
            basis = s.objects[who + ".Spine"].matrix_world
            target = basis @ Vector((0, 0, 0.355))
            zoom = 1.39
            rot = basis.to_quaternion() @ Vector(
                (0.72 if kind == "side" else -0.04, -1, 0.1)
            ).to_track_quat("Z", "Y")
        cam.data.ortho_scale = zoom
        cam.rotation_euler = rot.to_euler()
        cam.location = target + rot @ Vector((0, 0, 2.4))
        for o, coord in zip(lamps, [(-0.73, 0.93, 0.89), (0.83, 0.25, 0.71), (-0.43, 0.49, -0.88)]):
            o.location = target + rot @ Vector(coord)
            o.rotation_euler = (target - o.location).to_track_quat("-Z", "Y").to_euler()
        dest = work / (s.name + "-" + who + "-" + key + ".png")
        render(s, dest)
        if kind in ("L", "R", "r", "l") and "Ray.1" + side in r.pose.bones:

            def pixel(pt):
                u, v, _ = world_to_camera_view(s, cam, r.matrix_world @ pt)
                return [round(u * s.render.resolution_x, 3), round((1 - v) * s.render.resolution_y, 3)]

            segments = {
                bone.name: [pixel(bone.head), pixel(bone.tail)]
                for bone in r.pose.bones
                if bone.name.endswith(side)
                and bone.name.startswith(("Ray.", "Index.", "Middle.", "Ring.", "Little.", "Thumb."))
            }
            assert len(segments) == 19
            dest.with_suffix(".json").write_text(json.dumps(segments))
