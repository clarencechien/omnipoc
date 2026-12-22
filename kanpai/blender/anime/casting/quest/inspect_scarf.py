"""Compare the loose scarf ends and fringes to the next actor on the snowy street."""

import argparse
import json
import sys
from pathlib import Path

import bpy

D = Path(__file__).resolve().parent
sys.path[:0] = list(map(str, (D, D.parent, D.parent / "study")))
from actor import Actor
from drape import costume
from gait import homeward
from inspect_fives import Surface
from inspect_hands import Triangles
from performer import bake
from studio import clear
from winter import scarf


def surfaces(objects):
    group = {}
    for name, ob in objects:
        if ob.type != "MESH":
            continue
        for m in ob.modifiers:
            if m.type == "SUBSURF":
                m.levels = m.render_levels
        group[name] = (ob, Triangles())
    return group


def run(work, dest):
    scene = clear()
    lead = homeward(work, "Lead")
    lead.audit()
    scene.frame_end = lead.F
    a = Actor(lead.who, shot=lead.shot)
    bake(a, lead, props=False)
    scarf(a, work)
    wool = surfaces(
        (ob.name, ob)
        for ob in scene.objects
        if ob.name.startswith(("Trailing muffler", "Knotted tassels"))
    )
    senior = homeward(work, "Senior")
    senior.audit()
    b = Actor(senior.who, shot=senior.shot).setup(["skin", "clothes"])
    bake(b, senior, props=False)
    costume(scene, b, work)
    coat = surfaces((k, ob) for k, ob in b.surfaces.items() if not k.startswith("Nail "))
    if len(wool) != 4 or len(coat) < 2 or "Set sleeve.R" not in coat:
        raise ValueError("Missing scarf or clothing geometry")
    events = []
    checks = 0
    for i in range(1, lead.F + 1):
        scene.frame_set(i)
        g = bpy.context.evaluated_depsgraph_get()
        lengths = {k: Surface(ob, tri, g) for k, (ob, tri) in wool.items()}
        for name, (ob, tri) in coat.items():
            other = Surface(ob, tri, g)
            for piece, fabric in lengths.items():
                checks += 1
                hits = fabric.overlaps(other)
                if hits:
                    events.append(dict(frame=i, scarf=piece, surface=name, triangle_pairs=hits))
    summary = dict(
        shot=lead.shot,
        frames=lead.F,
        pairs=checks,
        lead=sorted(wool),
        senior=sorted(coat),
        intersections=events,
    )
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    print("CHECKED", checks, "INTERSECTIONS", len(events), flush=True)
    if events:
        raise ValueError("Review scarf and coat during the exit")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    run(args.work, args.out)
