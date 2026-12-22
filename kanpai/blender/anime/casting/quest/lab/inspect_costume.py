"""Look for post-solve contact between the two arms and the simulated costume."""

import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from audition import Actor, bake, welcome, layer, field, costume
from inspect_fives import Surface
from inspect_scarf import surfaces
from studio import clear

WARDROBE = (
    "Gathered blouse",
    "Bound neckline",
    "Cardigan",
    "Button stand",
    "Leather belt",
    "Bunched sleeve",
    "Smocked cuff",
    "Cuff return",
    "Lantern",
    "Trousers",
    "Eight gore",
)


def inspect(work, study, who, step, base):
    scene = clear()
    take = welcome(work, "03", who)
    scene.frame_end = take.F
    actor = Actor(who, detail=0, shot="03").setup(["skin", "clothes"])
    bpy.context.view_layer.update()
    if not base:
        layer(take, study)
        field.apply(actor, study / who / "field.npz")
    take.audit()
    bake(actor, take, props=False)
    costume(scene, actor, study)
    names = ("Arm.L", "Arm.R")
    arms = surfaces((n, actor.surfaces[n]) for n in names)
    dress = surfaces((n, o) for n, o in actor.surfaces.items() if n.startswith(WARDROBE))
    lining = surfaces((o.name, o) for o in scene.objects if o.name.startswith("Lining | "))
    if len(dress) < 8 or not lining:
        raise ValueError("Missing costume")
    print("OUTFIT", who, list(dress), list(lining), flush=True)
    contacts = defaultdict(list)
    selected = sorted(set(range(1, take.F + 1, step)) | {take.F})
    for i in selected:
        scene.frame_set(i)
        graph = bpy.context.evaluated_depsgraph_get()
        limbs = {name: Surface(*row, graph) for name, row in arms.items()}
        for name, row in (dress | lining).items():
            item = Surface(*row, graph)
            for arm, surface in limbs.items():
                count = surface.overlaps(item)
                if count:
                    contacts[arm + " / " + name].append([i, count])
        if i % 20 == 1:
            print("CHECK", who, i, len(contacts), flush=True)
    return dict(
        frames=len(selected),
        base=base,
        surfaces=list(dress),
        lining=list(lining),
        pairs=len(selected) * len(arms) * (len(dress) + len(lining)),
        events=contacts,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("study", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--base", action="store_true")
    p.add_argument("--step", type=int, default=1)
    p.add_argument("--actors", nargs="+", choices=("Bob", "Pony"), default=("Bob", "Pony"))
    opt = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if opt.step < 1:
        p.error("Use positive steps")
    out = {name: inspect(opt.work, opt.study, name, opt.step, opt.base) for name in opt.actors}
    opt.dest.write_text(json.dumps(out, indent=2) + "\n")
    for name, row in out.items():
        print("RESULT", name, row["pairs"], {k: len(a) for k, a in row["events"].items()})
    if any(row["events"] for row in out.values()):
        raise ValueError("Review costume contacts")
