"""Keep a single animated actor in an editable, prop-inclusive studio."""

import bpy
from mathutils import Vector


def save(scene, work, who, write=True):
    rig = scene.objects["Rig." + who]
    base = set([rig, *rig.children_recursive])
    for m in list(scene.timeline_markers):
        scene.timeline_markers.remove(m)
    scene.camera = None
    scene.use_nodes = False
    # Keep the entire dependency chain of the chosen actor, including
    # normally hidden construction and cloth meshes used by Geometry Nodes.
    keep = set(base)
    for ob in base:
        while ob.parent:
            keep.add(ob.parent)
            ob = ob.parent
    bpy.data.batch_remove(ids=[o for o in bpy.data.objects if o not in keep])
    scene.frame_set(54)
    camera = bpy.data.objects.new("Fitting camera", bpy.data.cameras.new("Portrait lens"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 2.35
    root = scene.objects[who + ".Spine"].matrix_world
    target = root @ Vector((0, 0, 0.06))

    def aim(ob, point):
        ob.location = target + root.to_quaternion() @ Vector(point)
        ob.rotation_euler = (target - ob.location).to_track_quat("-Z", "Y").to_euler()

    aim(camera, (0.45, -3, 0.22))
    for i, (x, color, power, width) in enumerate(
        [
            ((-0.85, -1.2, 1.04), (1, 0.81, 0.66), 85, 1.1),
            ((1.1, -1.12, 0.27), (0.69, 0.84, 1), 41, 1.34),
            ((-0.82, 0.86, 0.95), (1, 0.63, 0.36), 114, 0.61),
        ]
    ):
        l = bpy.data.lights.new("Portrait softbox", "AREA")
        l.energy = power
        l.size = width
        l.color = color
        ob = bpy.data.objects.new("Studio light", l)
        scene.collection.objects.link(ob)
        aim(ob, x)
    scene.render.resolution_x = 900
    scene.render.resolution_y = 1200
    scene.render.filepath = "//pose/"
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = True
    scene.render.use_sequencer = False
    scene.cycles.samples = 12
    scene.cycles.use_denoising = False
    scene.view_settings.exposure = -0.2
    scene.render.fps = 28
    scene.render.fps_base = 28 * 146 / (scene.frame_end * 25)
    rig.show_in_front = True
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    for a in bpy.context.screen.areas:
        if a.type == "VIEW_3D":
            v = a.spaces.active
            v.region_3d.view_perspective = "CAMERA"
            v.shading.color_type = "MATERIAL"
            v.overlay.show_overlays = False
    if not write:
        return
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(work / (who + ".blend")), compress=True)
