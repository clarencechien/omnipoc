"""Check the host's receipt and the lead's hands in shot 29a, before rendering."""

import argparse
import json
from pathlib import Path
import sys

import bpy
import numpy as np

D = Path(__file__).resolve().parent
sys.path[:0] = list(map(str, (D, D.parent, D.parent / "study")))
from actor import Actor
from checkout import Bill
from drape import costume
from finale import till
from inspect_fives import Surface
from inspect_hands import Triangles
from inspect_scarf import surfaces
from inspect_strand import fingertip_faces
from performer import bake
from studio import clear


def setup(work, who, clothes):
    scene = clear()
    take = till(work, who)
    take.audit()
    scene.frame_end = take.F
    actor = Actor(who, detail=0, shot=take.shot).setup(["skin", "clothes"] if clothes else ["skin"])
    bake(actor, take, props=False)
    if clothes:
        costume(scene, actor, work)
    return scene, take, actor


def slip(work):
    scene, take, actor = setup(work, "Host", False)
    paper = Bill(take)
    sheet = paper.meshes[0][0]
    roll = next(ob for ob in paper.root.children if "thermal" in ob.name)
    arm = actor.surfaces["Arm.L"]
    polys = surfaces([("hand", arm), ("slip", sheet), ("roll", roll)])
    tips = None
    gaps = {"thumb": [], "index": []}
    heights = {"slip": [], "roll": []}
    events = []
    for i in range(1, take.F + 1):
        scene.frame_set(i)
        paper.pose(i, (i - 1) / (take.F - 1))
        graph = bpy.context.evaluated_depsgraph_get()
        items = {key: Surface(*v, graph) for key, v in polys.items()}
        hand, stock = items["hand"], items["slip"]
        if tips is None:
            faces = fingertip_faces(arm, graph, hand.tri.polys)
            tips = {key: np.unique(tris) for key, tris in faces.items()}
        for name, indices in tips.items():
            samples = hand.vertices[indices]
            nearest = min(stock.tree().find_nearest(v)[3] for v in samples)
            gaps[name].append(1000 * nearest)
        for mesh, values in heights.items():
            values.append(1000 * float(items[mesh].lo[2]))
        hits = hand.overlaps(stock)
        folds = hand.self_hits()
        if hits or folds:
            events.append(dict(frame=i, arm_self=folds, arm_sheet=hits))
    return dict(
        frames=take.F,
        maximum_pad_gap_upper_bound_mm={k: round(max(v), 3) for k, v in gaps.items()},
        minimum_height_mm={k: round(min(v), 3) for k, v in heights.items()},
        intersections=events,
    )


def hand_faces(ob, graph, tri):
    """Identify the distal triangles without counting where the shoulder joins the coat."""
    groups = {
        group.index
        for group in ob.vertex_groups
        if group.name.startswith(("Wrist", "Finger.", "Palm"))
    }
    labels = []
    for v in ob.evaluated_get(graph).data.vertices:
        largest = max(v.groups, key=lambda g: g.weight, default=None)
        labels.append(largest is not None and largest.group in groups)
    masks = np.asarray(labels)[np.asarray(tri.polys)].any(axis=1)
    faces = np.asarray(tri.polys)[masks]
    if not len(faces):
        raise ValueError("Missing hand mesh")
    return faces.tolist(), np.unique(faces)


def hands(work):
    scene, take, actor = setup(work, "Lead", True)
    panels = (
        "Coat forepart",
        "Rolled lapel",
        "Shirt front",
        "Pocket flap",
        "Leather belt",
        "Placket",
        "Trousers",
        "Keeper",
        "Breast welt",
        "Puff",
    )
    suit = surfaces((n, ob) for n, ob in actor.surfaces.items() if n.startswith(panels))
    arms = surfaces((n, ob) for n, ob in actor.surfaces.items() if n.startswith("Arm."))
    if len(suit) != 14 or len(arms) != 2:
        raise ValueError("Missing arm or garment")
    cut = {}
    events = []
    tests = 0
    for i in range(1, take.F + 1):
        scene.frame_set(i)
        graph = bpy.context.evaluated_depsgraph_get()
        clothes = {k: Surface(*v, graph) for k, v in suit.items()}
        for name, (ob, tri) in arms.items():
            arm = Surface(ob, tri, graph)
            folds = arm.self_hits()
            if folds:
                events.append(dict(frame=i, arm=name, arm_self=folds))
            if name not in cut:
                cut[name] = hand_faces(ob, graph, tri)
            faces, indices = cut[name]
            samples = arm.vertices[indices]
            lo, hi = samples.min(0), samples.max(0)
            hand = None
            for label, clothing in clothes.items():
                tests += 1
                if (clothing.lo > hi).any() or (lo > clothing.hi).any():
                    continue
                if hand is None:
                    part = Triangles()
                    part.polys = faces
                    hand = part.tree(arm.vertices)
                count = len(hand.overlap(clothing.tree()))
                if count:
                    events.append(dict(frame=i, hand=name, panel=label, triangle_pairs=count))
        if not i % 25:
            print("EDIT", i, flush=True)
    return dict(frames=take.F, panels=sorted(suit), hand_panel_tests=tests, intersections=events)


def run(work, dest):
    stock = slip(work)
    print(
        "RECEIPT",
        stock["maximum_pad_gap_upper_bound_mm"],
        stock["minimum_height_mm"],
        len(stock["intersections"]),
        flush=True,
    )
    jacket = hands(work)
    print("COAT", jacket["hand_panel_tests"], len(jacket["intersections"]), flush=True)
    report = dict(shot="29a", host=stock, lead=jacket)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    if (
        stock["intersections"]
        or jacket["intersections"]
        or min(stock["minimum_height_mm"].values()) < 0
        or max(stock["maximum_pad_gap_upper_bound_mm"].values()) > 0.3
    ):
        raise ValueError("Review the receipt and hands at the till")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    run(args.work, args.out)
