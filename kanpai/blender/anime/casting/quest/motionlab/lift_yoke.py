"""Check the loaded shoulder's poplin against the evaluated jacket.

Inside Blender use -- WORK CACHE OUT. These are extra tests on the suit
fronts, separate from sleeve/arm and lining checks in lift_check.
"""

from pathlib import Path
import sys
import math
from collections import Counter

import numpy as np

M = Path(__file__).resolve().parent
sys.path.insert(0, str(M))
import lift_stage as lift
from cheers_sections import persist
from joints import unit, point

SUITS = ("Senior", "Lead", "Junior")


def spot(sections):
    """Trace the pixel in the 960-wide Senior rehearsal at frame 71."""
    plan = lift.table.plan
    eye, at, mm, _ = plan.path(71)
    axis = unit(at - eye)
    right = unit(np.cross(axis, [0, 0, 1]))
    down = np.cross(axis, right)
    p = np.array([789.5, 281.5])
    u, v = (p - [480, 270]) * 36 / (960 * mm)
    world = np.linalg.inv(plan.world("Senior"))
    origin = point(world, eye)
    ray = world[:3, :3] @ unit(axis + u * right + v * down)
    hits = {}
    for key, (matrix, tree) in sections.items():
        inv = np.linalg.inv(matrix)
        loc, _, _, _ = tree.ray_cast(point(inv, origin), inv[:3, :3] @ ray)
        if loc is not None:
            hits[key] = round(float(np.linalg.norm(point(matrix, loc) - origin)) * 1000, 3)
    if not {"jacket", "shirt"}.issubset(hits) or hits["shirt"] <= hits["jacket"]:
        raise ValueError(("Shirt visible at the original failure point", hits))
    return dict(frame=71, dimensions=[960, 540], pixel_center=p.tolist(), depth_mm=hits)


def verify(work, cache, out, name):
    import bpy
    from mathutils.bvhtree import BVHTree
    from studio import clear
    from izakaya_cloth import wardrobe

    scene = clear()
    stage = lift.table.stage
    t = stage.take(work, name)
    (tag,) = t.props
    scene.frame_end = t.F
    a = stage.jacket(stage.Actor(name, detail=1, shot="28d")).setup(["skin", "clothes"])
    stage.bake(a, t, world=False)
    stage.hands(a, t, cache)
    stage.polish(a)
    wardrobe(scene, a, out)
    shirt = a.surfaces["Shirt front" + tag]
    coat = a.surfaces["Coat forepart" + tag]
    upper = a.surfaces["Set sleeve" + tag]
    panels = dict(shirt=shirt, jacket=coat, lining=a.sheets[coat], sleeve=upper)
    counts = Counter()
    receipt = dict(
        arm=tag,
        frames=t.F,
        cloth=a.costume,
        pads=stage.sha(cache / f"{name}-pads.npz"),
        motion=stage.sha(work / "motion" / f"28d-{name}.npz"),
    )
    for j in range(1, t.F + 1):
        for f in (j - 0.175, j, j + 0.175):
            scene.frame_set(math.floor(f), subframe=f - math.floor(f))
            graph = bpy.context.evaluated_depsgraph_get()
            trees = {}
            for key, o in panels.items():
                matrix = np.asarray(o.evaluated_get(graph).matrix_world)
                if trees and not np.allclose(trees["shirt"][0], matrix, atol=1e-7, rtol=0.0):
                    raise ValueError("Unexpected local garment transform")
                trees[key] = (matrix, BVHTree.FromObject(o, graph))
            for key, (_, tree) in trees.items():
                if key == "shirt":
                    continue
                contacts = trees["shirt"][1].overlap(tree)
                if contacts:
                    raise ValueError((name, f, key, len(contacts)))
                counts[key] += 1
            if f == 71 and name == "Senior":
                receipt["spot"] = spot(trees)
        if j % 24 == 0 or j == t.F:
            print("POPLIN", name, j, dict(counts), flush=True)
    receipt.update(samples=dict(counts), intersections=0)
    return receipt


def check(work, cache, out):
    import bpy

    stage = lift.table.stage
    out.mkdir(exist_ok=True, parents=True)
    with lift.perform():
        document = dict(
            blender=bpy.app.version_string,
            scripts=stage.sources(),
            shot="28d",
            shutter=126,
            probe_sha256=stage.sha(Path(__file__)),
            suits={},
        )
        for name in SUITS:
            document["suits"][name] = verify(work, cache, out, name)
    persist(out / "lift-yoke.json", document)


if __name__ == "__main__":
    check(*map(Path, sys.argv[sys.argv.index("--") + 1 :]))
