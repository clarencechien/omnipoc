"""Check the renewed board action in 3D, including contact at full subdivision.

Run with Blender after building the same motion and cloth inputs as sweep_render.
The reference high-five inspection uses the control cage for the palm. Here
we test the actual subdivided surfaces, including each sleeve, both times.
"""

from pathlib import Path
import argparse
import sys
import json
import numpy as np
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sweep_stage as stage
import inspect_fives as original
from inspect_hands import Triangles
from actor import Actor
from performer import bake
from drape import costume
from bones import side
import bpy
from studio import clear


def bind(work, scene, take):
    with stage.sleeve.pattern():
        a = Actor(take.who, detail=1, shot=take.shot).setup(["skin", "clothes"])
        bake(a, take, props=False)
        costume(scene, a, work)
        stage.finish(a)
    group = {}
    names = (
        ("Arm", "Set sleeve", "Sleeve hem", "Barrel cuff", "Shirt sleeve lining")
        if a.suit
        else (
            "Arm",
            "Lantern" if take.who == "Bob" else "Bunched sleeve",
            "Smocked cuff",
            "Cuff return",
        )
    )
    for name in names:
        ob = a.surfaces[name + side(take.sign)]
        for m in ob.modifiers:
            if m.type == "SUBSURF":
                m.levels = m.render_levels
        group[name] = (ob, Triangles())
    selected = {v[0] for v in group.values()}
    for ob in a.rig.children:
        if ob.type == "MESH" and ob not in selected:
            ob.hide_set(True)
    return group


def as_hands(take):
    scene = clear()
    scene.frame_end = take.F
    with stage.sleeve.pattern():
        actor = Actor(take.who, detail=1, shot=take.shot).setup(["skin"])
        bake(actor, take, props=False)
        stage.sleeve.flexion(actor)
        stage.sleeve.reach_fold(actor)
    for name in ["Arm.L", "Arm.R"]:
        ob = actor.surfaces[name]
        for m in ob.modifiers:
            if m.type == "SUBSURF":
                m.levels = m.render_levels
        q = ob.data.attributes.new("at_wrist", "FLOAT", "POINT")
        z = actor.art(np.array([v.co for v in ob.data.vertices]))[:, 2]
        q.data.foreach_set("value", (z - actor.block.wrist[2]).astype("f"))
    tally = []
    for i in range(1, take.F + 1):
        scene.frame_set(i)
        graph = bpy.context.evaluated_depsgraph_get()
        for name in ["Arm.L", "Arm.R"]:
            ob = actor.surfaces[name]
            mesh = ob.evaluated_get(graph).data
            pos = np.empty((len(mesh.vertices), 3), "f")
            mesh.vertices.foreach_get("co", pos.ravel())
            height = np.empty(len(pos), "f")
            mesh.attributes["at_wrist"].data.foreach_get("value", height)
            tri = np.empty((len(mesh.loop_triangles), 3), "i")
            mesh.loop_triangles.foreach_get("vertices", tri.ravel())
            # Non-adjacent finger/hand faces on one hand, excluding the folded inner elbow.
            tri = tri[(height[tri] > -12).all(1)]
            tree = original.Triangles()
            tree.polys = tri.tolist()
            bvh = tree.tree(pos)
            errors = [
                (a, b) for a, b in bvh.overlap(bvh) if a < b and set(tri[a]).isdisjoint(tri[b])
            ]
            if errors:
                tally.append([i, name, len(errors)])
    return dict(frames=take.F, intersections=tally)


def run(work, output, mode="both"):
    from workday import team

    if mode == "jump":
        from sweep_audit import takes

        people = list(takes(work, "21"))
    else:
        people = team(work)
    for t in people:
        stage.prepare(t, work)
        t.audit()
    data = {}
    if mode in ("pairs", "both", "left", "right"):
        with patch.object(original, "bind", bind):
            for left in ((0,) if mode == "left" else (3,) if mode == "right" else (0, 3)):
                pair = people[left : left + 2]
                key = "-".join(t.who for t in pair)
                row = data[key] = original.inspect(work, pair)
                print(
                    "PAIR",
                    key,
                    "intersections",
                    len(row["intersections"]),
                    "gaps",
                    row["contact_frame_upper_bound_mm"],
                    flush=True,
                )
    if mode in ("both", "hands", "lead", "jump"):
        for t in people:
            if mode == "lead" and t.who != "Lead":
                continue
            row = data[t.who] = as_hands(t)
            print("CHECK", t.who, "finger intersections", len(row["intersections"]), flush=True)
    output.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    for name, entry in data.items():
        gaps = entry.get("contact_frame_upper_bound_mm")
        if gaps is not None and (not gaps or any(v is None or v > 1 for v in gaps.values())):
            raise ValueError("Check palm gap " + name)
        if entry["intersections"]:
            raise ValueError("Check overlaps " + name)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument(
        "--mode",
        choices=["pairs", "hands", "both", "lead", "left", "right", "jump"],
        default="both",
    )
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    run(args.work, args.output, args.mode)
