"""Check skin contacts between the two hands of each clapping actor.

Use evaluated left and right arms (including all digits) on every frame.
Only the distance probe is gated on close approaches in the rig.
"""

import argparse
import json
import sys
from pathlib import Path

import bpy

D = Path(__file__).resolve().parent
sys.path[:0] = list(map(str, (D, D.parent, D.parent / "study")))
from actor import Actor
from inspect_fives import Surface, near_contact
from inspect_hands import Triangles
from performer import bake
from rehearse import cast
from studio import clear

PERFORMERS = {
    "09": ("Junior",),
    "10": ("Junior", "Senior"),
    "26": ("Lead", "Junior", "Senior"),
    "27": ("Lead", "Junior", "Senior", "Bob", "Pony"),
    "29a": ("Junior", "Bob", "Pony"),
}


def inspect(take):
    scene = clear()
    scene.frame_end = take.F
    take.audit()
    actor = Actor(take.who, detail=0, shot=take.shot).setup(["skin"])
    bake(actor, take, props=False)
    arms = []
    for name in ("Arm.L", "Arm.R"):
        ob = actor.surfaces[name]
        for mod in ob.modifiers:
            if mod.type == "SUBSURF":
                mod.levels = mod.render_levels
        arms.append((ob, Triangles()))
    events = []
    best = None
    for i in range(1, take.F + 1):
        scene.frame_set(i)
        graph = bpy.context.evaluated_depsgraph_get()
        left, right = (Surface(ob, tri, graph) for ob, tri in arms)
        for name, hand in (("left", left), ("right", right)):
            fold = hand.self_hits()
            if fold:
                events.append(dict(frame=i, arm=name, self_intersections=fold))
        hits = left.overlaps(right)
        if hits:
            events.append(dict(frame=i, triangle_pairs=hits))
        elif take.clap_gap[i - 1] < 0.02:
            gap = near_contact(left, right)
            if gap is not None and (best is None or gap < best["upper_bound_mm"]):
                best = dict(frame=i, upper_bound_mm=gap)
    return dict(frames=take.F, nearest_sample=best, intersections=events)


def run(work, dest):
    data = {}
    for shot, names in PERFORMERS.items():
        section = data[shot] = {}
        for t in cast(work, shot):
            if not hasattr(t, "clap_gap"):
                continue
            if t.who in section:
                raise ValueError(("Duplicate actor", shot, t.who))
            info = section[t.who] = inspect(t)
            print(
                "CHECK",
                shot,
                t.who,
                info["frames"],
                len(info["intersections"]),
                info["nearest_sample"],
                flush=True,
            )
        if set(section) != set(names):
            raise ValueError(("Unexpected performers", shot, list(section)))
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    for shot, section in data.items():
        for actor, row in section.items():
            sample = row["nearest_sample"]
            if row["intersections"] or not sample or sample["upper_bound_mm"] > 1.0:
                raise ValueError(("Review contact", shot, actor))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    run(args.work, args.out)
