"""The original sets with the earlier rigs removed, ready for any shot."""

from pathlib import Path
import re
import bpy
import numpy as np
from mathutils import Vector
from blocking import CAST, BOUNDS
from joints import point

ROOT = Path(__file__).resolve().parent.parent


def label(ob):
    return re.sub(r"\.\d{3,}$", "", ob.name)


def load(shot):
    path = ROOT / "atelier" / "shots" / (shot + ".blend")
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    s = bpy.context.scene
    s.frame_set(1)
    old = {ob for ob in s.objects if ob.name in CAST or ob.type == "ARMATURE"}
    for ob in list(old):
        old.update(ob.children_recursive)
    bpy.data.batch_remove(ids=tuple(old))
    bpy.data.orphans_purge(do_recursive=True)
    assert not any(ob.type == "ARMATURE" or ob.name.startswith("Mug") for ob in s.objects)
    assert s.name == shot
    s.use_nodes = False
    s.render.use_sequencer = False
    s.render.use_compositing = False
    s.render.fps = 25
    s.render.fps_base = 1
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGB"
    s.render.image_settings.color_depth = "8"
    s.render.film_transparent = False
    s.render.resolution_percentage = 100
    s.render.engine = "CYCLES"
    s.render.use_persistent_data = True
    s.render.use_motion_blur = False
    s.cycles.max_bounces = 5
    s.cycles.diffuse_bounces = 3
    s.cycles.glossy_bounces = 3
    s.cycles.transparent_max_bounces = 9
    s.cycles.transmission_bounces = 4
    s.cycles.sample_clamp_indirect = 3.1
    s.cycles.seed = 7373
    s.cycles.use_adaptive_sampling = False
    s.cycles.use_denoising = False
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    print("SCENE", shot, s.frame_end, len(s.objects), len(old), flush=True)
    return s


def camera(scene, name="Cinema"):
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    cam.data.clip_start = 0.041
    cam.data.clip_end = 290.0
    cam.data.lens = 50.0
    cam.data.sensor_width = 36.0
    cam.data.sensor_fit = "HORIZONTAL"
    cam.data.dof.use_dof = True
    cam.data.dof.aperture_blades = 9
    cam.data.passepartout_alpha = 1.0
    cam.rotation_mode = "QUATERNION"
    scene.collection.objects.link(cam)
    scene.camera = cam
    return cam


def point_camera(cam, pos, target, lens, fstop=3.8, focus=None):
    pos = Vector(pos)
    cam.location = pos
    ray = Vector(target) - pos
    cam.rotation_quaternion = ray.to_track_quat("-Z", "Y")
    cam.data.lens = lens
    cam.data.dof.aperture_fstop = fstop
    cam.data.dof.focus_distance = (Vector(target if focus is None else focus) - pos).dot(
        ray.normalized()
    )
    assert cam.data.dof.focus_distance > 0.09
    return cam


def release_cameras(scene):
    for m in list(scene.timeline_markers):
        if m.camera:
            scene.timeline_markers.remove(m)


def on_laptops(s, tracks):
    from key_fit import place

    books = [o for o in s.objects if label(o) == "Laptop"]
    for t in tracks:
        xy = t.world[0, :2, 3]
        ob = min(books, key=lambda v: np.linalg.norm(np.array(v.location[:2]) - xy))
        books.remove(ob)
        cap = [key for key in ob.children if label(key) == "Keycap"]
        assert len(cap) == 50
        # Check the key centres (including the orientation of each laptop)
        # against the geometry used by the pad fitting pass.
        sample = cap[0]
        x, y, z = sample.location
        pos = point(np.linalg.inv(t.world[0]), np.array(sample.matrix_world.translation))
        assert np.linalg.norm(pos - [-x, -0.529 - y, 0.757]) < 0.00004, (t.who, pos, x, y, z)
        place(t, ob)


def before(s, output_frame):
    total = BOUNDS[s.name][1] - BOUNDS[s.name][0]
    assert 1 <= output_frame <= total
    value = 1.0 + (output_frame - 1.0) * s.frame_end / total
    s.frame_set(int(value), subframe=value - int(value))
    return value
