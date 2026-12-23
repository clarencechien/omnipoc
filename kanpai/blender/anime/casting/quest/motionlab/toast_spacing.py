"""Check all six standing drinks against each other and the other actors' arms.
Run with Blender in background mode. No renders or simultaneous actor meshes.
"""

import argparse
from itertools import combinations
import json
from pathlib import Path
import sys

import bpy
import numpy as np

D = Path(__file__).resolve().parent
sys.path[:0] = [str(D), str(D.parent), str(D.parents[1]), str(D.parents[1] / "study")]
from actor import Actor
from blocking import CAST
from joints import length, point
from performer import bake
from sleeve_fit import fit
from studio import clear
from toast_performance import performance

SLEEVES = ("Set sleeve", "Indigo sleeve", "Bunched sleeve", "Lantern")
PANELS = SLEEVES + (
    "Nail ",
    "Barrel cuff",
    "Smocked cuff",
    "Sleeve hem",
    "Shirt sleeve lining",
    "Inside turn-up",
    "Cuff return",
    "Watch band",
)
SIDES = (".L", ".R")


def parts(actor, tag):
    groups = {
        "cup": [
            ob
            for ob in actor.drinks[tag].children
            if ob.name.startswith(("Tankard", "Rim", "Handle seat"))
        ]
    }
    if not any("handle" in ob.name for ob in groups["cup"]):
        raise ValueError("Missing mug handle")
    for side in SIDES:
        panels = [
            ob
            for key, ob in actor.surfaces.items()
            if key.endswith(side) and key.startswith(PANELS)
        ]
        if not any(name.startswith(SLEEVES) and name.endswith(side) for name in actor.surfaces):
            raise ValueError(f"Missing sleeve for {actor.who}{side}")
        trim = [
            ob
            for ob in actor.rig.children
            if ob.name.startswith(("Kitchen cuff" + side, "Sleeve seam" + side))
        ]
        groups["arm" + side] = [actor.surfaces["Arm" + side], *panels, *trim]
    return groups


def vertices(ob, graph, world):
    evaluated = ob.evaluated_get(graph)
    mesh = evaluated.data
    v = np.empty(len(mesh.vertices) * 3, dtype="f")
    mesh.vertices.foreach_get("co", v)
    # The skeleton was baked in local space. Apply the original ensemble
    # blocking only once, after evaluating arm skinning and sleeve ease.
    matrix = world @ np.asarray(evaluated.matrix_world)
    return point(matrix, v.reshape(-1, 3))


def actor_bounds(work, who):
    scene = clear()
    t = performance(work, who)
    if t.F != 146:
        raise ValueError("Expected shot 28d on the output clock")
    scene.frame_end = t.F
    actor = Actor(who, detail=1, shot=t.shot).setup(["skin", "clothes"])
    fit(actor, t)
    bake(actor, t, world=False)
    (tag,) = t.props
    groups = parts(actor, tag)
    selected = {ob for surfaces in groups.values() for ob in surfaces}
    for ob in actor.rig.children_recursive:
        if ob.type == "MESH" and ob not in selected:
            ob.hide_viewport = True
        if ob in selected:
            for modifier in ob.modifiers:
                if modifier.type == "SUBSURF":
                    modifier.levels = min(1, modifier.render_levels)
    bounds = {key: np.empty((t.F, 2, 3)) for key in groups}
    for i in range(t.F):
        scene.frame_set(i + 1)
        graph = bpy.context.evaluated_depsgraph_get()
        for key, surfaces in groups.items():
            xyz = np.concatenate([vertices(ob, graph, t.world[i]) for ob in surfaces])
            bounds[key][i] = xyz.min(0), xyz.max(0)
    items = {key: sorted(ob.name for ob in obs) for key, obs in groups.items()}
    print("Evaluated", who, t.F, "frames", flush=True)
    return bounds, items


def compare(groups, pairs):
    rows = []
    for name, part, other, target in pairs:
        x, y = groups[name][part], groups[other][target]
        # Euclidean distance between closed axis-aligned boxes. Every
        # triangle lies inside its box so the mesh distance is at least this.
        delta = np.maximum(x[:, 0] - y[:, 1], y[:, 0] - x[:, 1])
        mm = 1000 * length(np.maximum(delta, 0.0))
        if not np.isfinite(mm).all() or mm.min() <= 0.001:
            raise ValueError(
                f"Unresolved boxes, inspect meshes: {name} {part} {other} {target}, frame {mm.argmin()+1}"
            )
        i = int(mm.argmin())
        rows.append(
            dict(
                cup=name,
                other=other,
                target=target,
                frame=i + 1,
                lower_bound_mm=float(np.floor(mm[i] * 1000) / 1000),
            )
        )
    return dict(
        pairs=len(rows),
        checks=len(rows) * 146,
        closest=min(rows, key=lambda r: r["lower_bound_mm"]),
        minima=rows,
    )


def report(work):
    groups, included = {}, {}
    for name in CAST:
        groups[name], included[name] = actor_bounds(work, name)
    cups = compare(groups, ((a, "cup", b, "cup") for a, b in combinations(CAST, 2)))
    arms = compare(
        groups, ((a, "cup", b, "arm" + s) for a in CAST for b in CAST if a != b for s in SIDES)
    )
    return dict(
        shot="28d",
        fps=25,
        frames=146,
        actors=list(CAST),
        method="Minimum world AABB separation in mm, rounded down. Positive conservative lower bounds at sampled edit frames.",
        scope="Rigid cups and handles vs other rigid cups and other actors' arm skin, fingers and fitted sleeves. Own arms excluded.",
        cup_pairs=cups,
        cup_to_other_arm=arms,
        included_meshes=included,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("work", type=Path)
    parser.add_argument("report", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    data = report(args.work)
    args.report.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    print(data["cup_pairs"]["closest"], data["cup_to_other_arm"]["closest"], flush=True)
