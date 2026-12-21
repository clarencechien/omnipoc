"""Check the two standing actors' exposed arm/hand meshes at exact exposure times.

Run in Blender. Keep the skinning, sleeve and torso meshes used by five.py.
Use actor space for comparisons to the actor's own outfit. Evaluate all
garments after subdivision and exclude pairs sharing mesh vertices for
self intersection tests. This report does not test every prop or surface.
"""

from pathlib import Path
import json
import sys
from collections import defaultdict
import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from five import clear, Actor, PLAYERS, bake, blocking, COUNT, tick, DECK_Z


def triangles(vertices, faces):
    return BVHTree.FromPolygons(vertices.tolist(), faces.tolist(), all_triangles=True)


def inspect(who, frames):
    s = clear()
    actor = Actor(who, shot="five").setup(["skin", "clothes"])
    bake(actor, blocking(actor))
    sides = (".L", ".R")
    arms = ["Arm" + side for side in sides]
    items = [
        k
        for k in actor.surfaces
        if k.startswith(
            (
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
        )
    ]
    if len(items) < 10:
        raise RuntimeError("Missing parts of costume")
    cache = {}
    counts = defaultdict(int)
    errors = defaultdict(list)
    boots = [
        ob
        for ob in actor.rig.children
        if ob.name.startswith(("Top lift", "Arch", "Outsole.", "Stacked heel"))
    ]
    if len(boots) != 4:
        raise ValueError([o.name for o in boots])
    shoes = defaultdict(list)
    near = []

    def record(f, label, hits):
        counts[label] += 1
        if hits:
            errors[label].append([f, len(hits)])

    for f in frames:
        pos = tick(f)
        s.frame_set(int(pos), subframe=pos - int(pos))
        graph = bpy.context.evaluated_depsgraph_get()

        def read(key):
            ob = actor.surfaces[key]
            obj = ob.evaluated_get(graph)
            mesh = obj.data
            p = np.empty((len(mesh.vertices), 3), "f")
            mesh.vertices.foreach_get("co", p.ravel())
            if not np.allclose(obj.matrix_world, actor.rig.matrix_world, atol=1e-5):
                raise ValueError("Unexpected local space for " + key)
            if key not in cache:
                t = np.empty((len(mesh.loop_triangles), 3), np.int32)
                mesh.loop_triangles.foreach_get("vertices", t.ravel())
                cache[key] = t
            if not np.isfinite(p).all():
                raise ValueError("Nonfinite surface")
            return p, cache[key]

        for ob in boots:
            evaluated = ob.evaluated_get(graph)
            mesh = evaluated.data
            pts = np.empty((len(mesh.vertices), 3), "f")
            mesh.vertices.foreach_get("co", pts.ravel())
            z = np.array(evaluated.matrix_world)[2]
            shoes[ob.name].append(float(1000 * ((pts @ z[:3] + z[3]).min() - DECK_Z)))
        hands = {}
        m = np.array(actor.rig.matrix_world)[0]
        limits = []
        for arm in arms:
            p, t = read(arm)
            limits.append(p @ m[:3] + m[3])
            tree = triangles(p, t)
            hands[arm] = (tree, p.min(0) - 1e-5, p.max(0) + 1e-5)
            hits = [(m, n) for m, n in tree.overlap(tree) if m < n and set(t[m]).isdisjoint(t[n])]
            record(f, arm + " / self", hits)
        near.append(float(np.max(limits) if who == "Bob" else np.min(limits)))
        record(f, "Arm.L / Arm.R", hands[arms[0]][0].overlap(hands[arms[1]][0]))
        for key in items:
            p, t = read(key)
            lo, hi = p.min(0), p.max(0)
            for arm, (tree, lower, upper) in hands.items():
                hits = []
                if np.all(lower < hi) and np.all(upper > lo):
                    # Each bit describes the exterior of one half-space.
                    # Discard only triangles whose three vertices are outside
                    # the same half-space of the padded arm bounding box.
                    code = np.zeros(len(p), dtype=np.uint8)
                    for j in range(3):
                        code |= (p[:, j] < lower[j]).astype(np.uint8) << j
                        code |= (p[:, j] > upper[j]).astype(np.uint8) << (j + 3)
                    active = t[(code[t[:, 0]] & code[t[:, 1]] & code[t[:, 2]]) == 0]
                    if len(active):
                        indices, remap = np.unique(active.ravel(), return_inverse=True)
                        layer = triangles(p[indices], remap.reshape(-1, 3))
                        hits = tree.overlap(layer)
                record(f, arm + " / " + key, hits)
        if f == 1 or f % 10 == 0 or f == COUNT:
            print("SURFACE", who, f, sum(len(e) for e in errors.values()), list(errors), flush=True)
    if not all(n == len(frames) for n in counts.values()):
        raise ValueError("Short track")
    ground = {k: [round(min(x), 4), round(max(x), 4)] for k, x in shoes.items()}
    print("FLOOR", who, ground, flush=True)
    return dict(
        frames=len(frames), checks=counts, intersections=errors, sole_to_deck_mm=ground
    ), np.array(near)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :]
    path = Path(args[0])
    step = int(args[1]) if len(args) > 1 else 1
    frames = list(range(1, COUNT + 1, step))
    if step < 1 or path.exists():
        raise ValueError("Specify a positive step and fresh output")
    runs = {n: inspect(n, frames) for n in PLAYERS}
    width = 1000 * (runs["Pony"][1] - runs["Bob"][1])
    results = dict(
        actors={k: v[0] for k, v in runs.items()}, between_arm_x_min_mm=round(float(width.min()), 4)
    )
    print("Arm separation along x", results["between_arm_x_min_mm"], flush=True)
    with path.open("x") as file:
        json.dump(results, file, indent=2)
        file.write("\n")
    if width.min() <= 0 or any(a["intersections"] for a in results["actors"].values()):
        raise ValueError("Check arm clearance before rendering")
