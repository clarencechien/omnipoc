"""Check the rendered arm and hand surfaces against their own walking costume in Blender."""

import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from motion_guide import CAST, source
from apply_take import load, source_digest
from motion_layers import compose
from actor import Actor
from performer import bake
from drape import costume
from studio import clear
from inspect_scarf import surfaces
from inspect_fives import Surface
import tailoring

TORSO = (
    "Trousers",
    "Coat forepart",
    "Rolled lapel",
    "Gathered blouse",
    "Cardigan",
    "Eight gore skirt",
    "Pocket flap",
    "Shirt front",
    "Leather belt",
    "Legs",
)
SLEEVES = (
    "Set sleeve",
    "Sleeve hem",
    "Barrel cuff",
    "Shirt sleeve lining",
    "Bunched sleeve",
    "Lantern",
    "Cuff return",
    "Smocked cuff",
)
ARMS = ("Arm.L", "Arm.R")


def upper_bound(hand, coat):
    """Distance from the nearest sampled skin vertex to the coat. Not a lower bound."""
    tree = coat.tree()
    return round(1000 * min(tree.find_nearest(v)[3] for v in hand.vertices), 3)


def winter_lead(t):
    return t.shot == "30a" and t.who == "Lead"


def dress(scene, work, t):
    scene.frame_end = t.F
    a = Actor(t.who, shot="30b" if winter_lead(t) else t.shot).setup(["skin", "clothes"])
    bake(a, t, props=False)
    costume(scene, a, work)
    return a


def inspect(work, t):
    scene = clear()
    a = dress(scene, work, t)
    use = surfaces(
        (k, ob) for k, ob in a.surfaces.items() if k.startswith(TORSO + SLEEVES + ("Arm.",))
    )
    if not (
        all(k in use for k in ARMS)
        and any(k.startswith(TORSO) for k in use)
        and any(k.startswith(SLEEVES) for k in use)
    ):
        raise ValueError("Missing hand, body garment or sleeve")
    pairs = [(arm, k) for arm in ARMS for k in use if k not in ARMS] + [ARMS]
    hits, distances = {}, {}
    for frame in range(1, t.F + 1):
        scene.frame_set(frame)
        graph = bpy.context.evaluated_depsgraph_get()
        geo = {k: Surface(ob, tri, graph) for k, (ob, tri) in use.items()}
        for i, j in pairs:
            n = geo[i].overlaps(geo[j])
            if n:
                hits.setdefault(i + " / " + j, []).append((frame, n))
        for k in ARMS:
            n = geo[k].self_hits()
            if n:
                hits.setdefault(k + " self", []).append((frame, n))
        if winter_lead(t) and 62 <= frame <= 65:
            arm, coat = geo["Arm.L"], geo["Coat forepart.L"]
            distances[frame] = None if arm.overlaps(coat) else upper_bound(arm, coat)
    return dict(
        shot=t.shot,
        actor=t.who,
        take=source_digest(t),
        frames=t.F,
        surfaces=sorted(use),
        checks=t.F * (len(pairs) + len(ARMS)),
        hits=hits,
        left_hand_to_coat_vertex_sample_mm=distances,
    )


def performance(work, shot, who, before):
    if before:
        base = source(work, shot, who)
        c = load(deepcopy(base), work / "control")
        h = load(base, work)
        return compose(c, h, clearance=False)
    return load(source(work, shot, who), work)


def run(work, shot, who, before):
    t = performance(work, shot, who, before)
    result = inspect(work, t)
    root = work / ("swing-before" if before else "swing")
    root.mkdir(exist_ok=True)
    (root / (shot + "-" + who + ".json")).write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )
    print("CONTACTS", shot, who, result["checks"], result["hits"], flush=True)
    if not before and result["hits"]:
        raise ValueError("Hand geometry intersects. See the frame list in the report.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("shot", choices=CAST)
    p.add_argument("who")
    p.add_argument(
        "--before",
        action="store_true",
        help="Use the two original walks without the coat adjustment",
    )
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    tailoring.install()
    run(args.work, args.shot, args.who, args.before)
