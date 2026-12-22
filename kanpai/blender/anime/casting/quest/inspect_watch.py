"""Test wrist, fingers, watch and two moving suit sleeves in shots 12 and 28b."""

import argparse
import json
from itertools import product
from pathlib import Path
import sys

import bpy
from mathutils import Matrix

D = Path(__file__).resolve().parent
sys.path[:0] = list(map(str, (D, D.parent, D.parent / "study")))
from actor import Actor
from celebrate import encore
from drape import costume
from inspect_fives import Surface
from inspect_scarf import surfaces
from party import wristwatch
from performer import bake
from score import LENGTH
from studio import clear


def inspect(work, shot):
    scene = clear()
    take = encore(work, shot)
    scene.frame_end = take.F
    take.audit()
    actor = Actor(take.who, detail=0, shot=shot).setup(["skin", "clothes"])
    bake(actor, take, props=False)
    costume(scene, actor, work)
    drivers = []
    fit = wristwatch(drivers, take, actor)
    names = ["Arm", "Set sleeve", "Sleeve hem", "Shirt sleeve lining", "Barrel cuff"]
    left, right = [[name + side for name in names] for side in (".L", ".R")]
    arms = surfaces((n, actor.surfaces[n]) for n in left + right)
    watch = surfaces((v.name, v) for root, _ in drivers for v in root.children)
    if len(arms) != 10 or len(watch) != 7 or take.F != LENGTH[shot]:
        raise ValueError("Incomplete wrist check")
    (band,) = [n for n in watch if "Calfskin" in n]
    pairs = list(product(arms, watch)) + list(product(left, right))
    events, gaps = [], []
    for frame in range(1, take.F + 1):
        scene.frame_set(frame)
        for obj, poses in drivers:
            obj.matrix_world = Matrix(poses[frame - 1].tolist())
        fit(frame, take.u[frame - 1])
        graph = bpy.context.evaluated_depsgraph_get()
        group = {n: Surface(*v, graph) for n, v in (arms | watch).items()}
        for arm in ["Arm.L", "Arm.R"]:
            count = group[arm].self_hits()
            if count:
                events.append([frame, arm, "self", count])
        for first, second in pairs:
            count = group[first].overlaps(group[second])
            if count:
                events.append([frame, first, second, count])
        # A vertex-to-triangle sample is an upper bound on the closest gap.
        # It makes a floating bracelet detectable even without intersections.
        tree = group["Arm.L"].tree()
        gap = min(tree.find_nearest(v)[3] for v in group[band].vertices)
        gaps.append(gap * 1000)
        if frame % 25 == 0:
            print("WATCH", shot, frame, len(events), flush=True)
    return dict(
        frames=take.F,
        watch_meshes=len(watch),
        watch_vs_arms_and_sleeves=take.F * len(arms) * len(watch),
        left_vs_right=take.F * len(left) * len(right),
        arm_self_checks=take.F * 2,
        closest_gap_upper_bound_mm=[round(min(gaps), 4), round(max(gaps), 4)],
        intersections=events,
    )


def run(work, dest):
    report = {shot: inspect(work, shot) for shot in ("28b", "12")}
    dest.parent.mkdir(exist_ok=True, parents=True)
    dest.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    for k, result in report.items():
        lo, hi = result["closest_gap_upper_bound_mm"]
        print("CHECKED", k, lo, hi, len(result["intersections"]), flush=True)
        if result["intersections"] or lo <= 0.0 or hi > 1.0:
            raise ValueError("Review watch in shot " + k)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    run(args.work, args.out)
