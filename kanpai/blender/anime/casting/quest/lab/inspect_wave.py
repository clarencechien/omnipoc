"""Evaluate wave gestures on both subdivided hands without rendering or GPU use."""

import argparse
import json
from pathlib import Path
import sys
import bpy
import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from audition import Actor, bake, welcome, layer, field, framing
from mathutils import Vector
from inspect_fives import Surface
from inspect_hands import Triangles
from studio import clear
from joints import length


def inspect(work, study, who):
    scene = clear()
    take = welcome(work, "03", who)
    scene.frame_end = take.F
    side = ".R" if who == "Bob" else ".L"
    keys = [k for k in take.R if k.startswith("Finger") and k.endswith(side)]
    assert len(keys) == 15
    wrist = take.at("Wrist" + side).copy()
    before = np.stack([take.at(k, 1) for k in keys])
    info = layer(take, study)
    take.audit()
    after = np.stack([take.at(k, 1) for k in keys])
    shift = length(before - after) * 1000
    info.update(
        frames=take.F,
        changed_bones=int((shift.max(1) > 0.01).sum()),
        peak_joint_shift_mm=round(float(shift.max()), 3),
        wrist_delta_mm=float(length(wrist - take.at("Wrist" + side)).max()) * 1000,
        join_error_mm=take.diagnostics["join_error_mm"],
        peak_finger=take.diagnostics["peaks"]["Finger"],
    )
    actor = Actor(who, detail=0, shot="03").setup(["skin", "face"])
    bpy.context.view_layer.update()
    field.apply(actor, study / who / "field.npz")
    bake(actor, take, props=False)
    eyes = [o for o in scene.objects if o.name.startswith("Limbus | chestnut")]
    assert len(eyes) == 2
    arms = []
    for suffix in (".L", ".R"):
        ob = actor.surfaces["Arm" + suffix]
        for m in ob.modifiers:
            if m.type == "SUBSURF":
                m.levels = m.render_levels
        arms.append((ob, Triangles()))
    issues = []
    hidden = []
    for i in range(1, take.F + 1):
        scene.frame_set(i)
        graph = bpy.context.evaluated_depsgraph_get()
        left, right = [Surface(o, tri, graph) for o, tri in arms]
        events = [left.self_hits(), right.self_hits(), left.overlaps(right)]
        if any(events):
            issues.append([i, *events])
        camera = Vector(framing(who, i)[0])
        for eye in eyes:
            # The innermost vertex is on the pupil axis. Cast only against
            # the arms, so a blink cannot be mistaken for an obstruction.
            ray = eye.matrix_world @ eye.data.vertices[0].co - camera
            if any(
                arm.tree().ray_cast(camera, ray.normalized(), ray.length)[0] is not None
                for arm in (left, right)
            ):
                hidden.append([i, eye.name[-1]])
    info["events"] = issues
    info["arms_block_eye"] = hidden
    print(who, json.dumps(info)[:460], flush=True)
    return info


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("study", type=Path)
    p.add_argument("dest", type=Path)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    tests = {name: inspect(args.work, args.study, name) for name in ("Bob", "Pony")}
    args.dest.write_text(json.dumps(tests, indent=2) + "\n")
    for name, r in tests.items():
        if (
            r["changed_bones"] != 15
            or r["join_error_mm"] > 0.001
            or r["wrist_delta_mm"] > 0.001
            or r["peak_finger"]["degrees"] > 19
            or r["events"]
            or r["arms_block_eye"]
        ):
            raise ValueError("Review wave " + name)
