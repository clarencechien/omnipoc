"""Evaluate 28d skin and sleeve contact at the centre and both shutter ends."""

import json
import math

import bpy
import numpy as np

from actor import Actor
from grip_finish import polish, STRAIN
from grip_motion import take
from grip_tissue import hands, signature
from izakaya_cloth import wardrobe
from izakaya_layers import jacket
from izakaya_motion import take as previous
from izakaya_probe import check_arm, joints
from performer import bake, check
from studio import clear
from toast_acting import acting, ACCENT


class Exposure:
    """Translate the base 1-based sample index to an actual Blender subframe."""

    def __init__(self, scene, offset):
        self.scene = scene
        self.offset = offset

    def frame_set(self, frame):
        tick = frame + self.offset
        i = math.floor(tick)
        self.scene.frame_set(i, subframe=tick - i)


def strain(scene, ob, frame):
    scene.frame_set(frame)
    graph = bpy.context.evaluated_depsgraph_get()
    values = ob.evaluated_get(graph).data.attributes[STRAIN].data
    x = np.empty(len(values), "f")
    values.foreach_get("value", x)
    if not np.isfinite(x).all() or x.max() - x.min() < 1.0e-4:
        raise ValueError("Skin normal control is missing")
    return [round(float(x.min()) * 1000, 4), round(float(x.max()) * 1000, 4)]


def surfaces(opt, name):
    scene = clear()
    t = take(opt.work, name)
    t.audit()
    scene.frame_end = t.F
    (side,) = t.props
    if np.ptp(t.world, axis=0).max() > 1.0e-10:
        raise ValueError("Interpolate the stage transform for a moving actor")
    a = jacket(Actor(name, detail=1, shot="28d")).setup(["skin", "clothes"])
    bake(a, t, world=False)
    hands(a, t, opt.cache)
    polish(a)
    wardrobe(scene, a, opt.cache)
    notes = {
        i: strain(scene, a.surfaces["Arm" + side], i)
        for i in (1, ACCENT[name] - 17, ACCENT[name], t.F)
    }
    frames = sorted(set(range(1, t.F + 1, opt.step)) | {t.F, ACCENT[name]})
    error = check(scene, a, [1, frames[len(frames) // 2], t.F], world=False)
    stem = opt.cache / ("validation" if opt.step == 1 else "sample-check")
    stem.mkdir(exist_ok=True)
    reports = {}
    for phase, offset in (
        ("center", 0.0),
        ("open", -opt.shutter / 720.0),
        ("close", opt.shutter / 720.0),
    ):
        print("EXPOSURE", name, phase, offset, len(frames), flush=True)
        actual, bounds = check_arm(a, Exposure(scene, offset), frames, True, opt.verbose)
        entry = dict(
            actor=name,
            side=side,
            original=joints(acting(opt.work, name), side),
            previous=joints(previous(opt.work, name), side),
            revised=joints(t, side),
            surface=actual,
            matrix_error=error,
            cloth=a.costume,
            skin_mm=notes,
            signature=signature(t),
            shutter=opt.shutter,
            offset=offset,
            muscle_collider_peak_mm=round(a.muscle_radius_mm, 5),
        )
        target = name if phase == "center" else name + "-" + phase
        (stem / (target + ".json")).write_text(json.dumps(entry, indent=2, allow_nan=False) + "\n")
        np.save(stem / (target + ".npy"), bounds)
        reports[phase] = actual
        print("SURFACE", name, phase, json.dumps(actual), flush=True)
    return reports
