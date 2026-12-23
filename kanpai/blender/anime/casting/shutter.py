"""Cycles' path-traced exposure, centred on each edit tick.

The camera base aims and moves on the output clock. Armature, garments,
props, facial controls, and object animation run on the capture clock.
"""

import numpy as np
from performer import keys
from lens import expose
from timeline import CUTS


def camera_motion(stage):
    s = stage.s
    cam = stage.cam
    step = s.frame_end / stage.F
    data = {}
    stamps = []
    frame_camera = getattr(stage, "expose", expose)

    def add(obj, key, value):
        data.setdefault((obj, key), []).append(value)

    for j in range(1, stage.F + 1):
        for u in (j - 0.481, float(j), j + 0.481):
            sample = 1.0 + (u - 1.0) * step
            stamps.append(sample)
            frame_camera(s, cam, stage.actors, u, sample)
            add(cam, "location", tuple(cam.location))
            add(cam, "rotation_quaternion", tuple(cam.rotation_quaternion))
            add(cam.data, "clip_start", cam.data.clip_start)
            add(cam.data, "lens", cam.data.lens)
            add(cam.data, "dof.focus_distance", cam.data.dof.focus_distance)
            add(cam.data, "dof.aperture_fstop", cam.data.dof.aperture_fstop)
    for (obj, key), v in data.items():
        values = np.array(v)
        if key == "rotation_quaternion":
            sign = np.where((values[1:] * values[:-1]).sum(axis=1) < 0.0, -1.0, 1.0)
            values[1:] *= np.cumprod(sign)[:, None]
        keys(obj, key, values, "Shutter")
    for obj in (cam, cam.data):
        for curve in obj.animation_data.action.fcurves:
            p = curve.keyframe_points
            assert len(p) == len(stamps)
            a = np.empty((len(p), 2), "f")
            p.foreach_get("co", a.ravel())
            a[:, 0] = stamps
            p.foreach_set("co", a.ravel())
            for cut in CUTS[s.name][1:]:
                p[(cut - 1) * 3 - 1].interpolation = "CONSTANT"
            curve.update()
    # Bound motion inside each individual exposure, especially at the
    # first tick after a reverse angle. Positions are in metres.
    loc = np.reshape(data[cam, "location"], (-1, 3, 3))
    largest = np.linalg.norm(loc[:, 2] - loc[:, 0], axis=-1).max()
    assert largest < 0.22, (s.name, largest)
    return largest


def configure(stage, angle):
    """Use camera and object motion, plus mesh deformation for animated skins."""
    s = stage.s
    assert 0.0 <= angle <= 320.0, angle
    if not angle:
        return
    largest = camera_motion(stage)
    # The individual fibres are solved once at the precise midpoint,
    # then travel with the head throughout the shutter interval. The
    # regular character meshes can be evaluated at any intermediate time.
    active = 0
    for obj in s.objects:
        if obj.type not in ("MESH", "CURVES", "CURVE", "SURFACE"):
            continue
        modes = {mod.type for mod in obj.modifiers}
        deform = bool(modes & {"ARMATURE", "NODES", "HOOK"}) or bool(
            getattr(obj.data, "shape_keys", None)
        )
        ob = obj.cycles
        ob.use_deform_motion = deform
        ob.use_motion_blur = True
        ob.motion_steps = 1
        active += int(deform)
    s.render.use_motion_blur = True
    s.render.motion_blur_position = "CENTER"
    s.render.motion_blur_shutter = (angle / 360.0) * (s.frame_end / stage.F)
    print(
        "SHUTTER",
        s.name,
        angle,
        "degrees, camera travel",
        round(largest, 5),
        "deforming",
        active,
        flush=True,
    )
