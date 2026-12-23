"""Isolate body cage, skinning, cloth, sleeve cut and material at one pose."""

import argparse
import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from motion_guide import Q
import celebrate
from actor import Actor
from drape import costume
from performer import bake
from stage import setup, point_camera, lamp, Parts, mat
from studio import shoot
import tailoring
import textiles


def set_up(t):
    scene, cam = setup("27", (0.245, 0.32, 0.48), -0.26)
    scene.frame_end = t.F
    stage = Parts()
    stage.box(mat("Backdrop", "567282", 0.68, 0.23), (0, 3.0, 1.0), (15.0, 0.08, 9.0))
    stage.bake("Shoulder review")
    lamp(scene, "Bank", (-2.9, -0.4, 2.6), (0, 0.71, 1.0), 333, (2.0, 1.6), (1.0, 0.836, 0.696))
    lamp(scene, "Edge", (-1.9, 2.3, 2.34), (0, 0.72, 0.99), 275, (1.4, 1.8), (1.0, 0.709, 0.478))
    lamp(scene, "Floor", (2.05, -2.36, 1.35), (0, 0.7, 1.0), 218, (3.1, 3.1), (0.677, 0.757, 1.0))
    point_camera(cam, (-0.647, -0.329, 1.081), (-0.136, 0.727, 0.964), 135.0, 14.0)
    cam.data.dof.use_dof = False
    scene.cycles.max_bounces = 4
    scene["glow"] = 0.16
    return scene, cam


def shoot_fitting(work, folder, mode, frame, width, samples):
    t = celebrate.birthday(work, "27")
    scene, camera = set_up(t)
    scene.cycles.samples = samples
    actor = Actor(t.who, detail=0.82, shot=t.shot).setup(["skin", "clothes"])
    bake(actor, t, props=False)
    scene.frame_set(frame)

    def take(name):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        dest = folder / (name + ".png")
        shoot(scene, dest, width, width * 5 // 6)
        print("FITTING", name, dest, flush=True)

    if mode == "original":
        # Show just the blue fitting form beneath the suit. Keep the lights
        # and the camera fixed for all five passes.
        objects = [o for o in scene.objects if o.type == "MESH" and o.parent == actor.rig]
        hidden = [(o, o.hide_render) for o in objects]
        for ob, _ in hidden:
            ob.hide_render = True
        actor.proxy.hide_set(False)
        actor.proxy.hide_render = False
        take("form")
        for ob, state in hidden:
            ob.hide_render = state
        actor.proxy.hide_render = True
        actor.proxy.hide_set(True)
        take("skinned")
        costume(scene, actor, work)
        take("simulated")
    elif mode == "tailored":
        t.fit_sleeve = tailoring.fit_sleeve
        t.finish_hem = tailoring.relax_lining
        costume(scene, actor, work)
        take("tailored")
        panels = textiles.apply(actor, work / "textiles")
        if not panels:
            raise ValueError("No material applied")
        take("simready")
        (folder / "materials.json").write_text(json.dumps(panels, indent=2) + "\n")
    else:
        raise ValueError(mode)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("mode", choices=["original", "tailored"])
    p.add_argument("--frame", type=int, default=185)
    p.add_argument("--width", type=int, default=864)
    p.add_argument("--samples", type=int, default=24)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    args.out.mkdir(parents=True, exist_ok=True)
    shoot_fitting(args.work, args.out, args.mode, args.frame, args.width, args.samples)
