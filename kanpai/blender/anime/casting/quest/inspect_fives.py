"""Inspect the two pairs of high fives on the evaluated, animated meshes.

Coordinate systems differ across the four rigs. Transform each evaluated
arm, sleeve and cuff into world space before testing surface intersections.
"""

import sys
from itertools import product
from pathlib import Path
import argparse
import json

import bpy
import numpy as np

D = Path(__file__).resolve().parent
sys.path[:0] = list(map(str, (D, D.parent, D.parent / "study")))
from actor import Actor, side
from drape import costume
from inspect_hands import Triangles
from joints import point
from performer import bake
from studio import clear
from workday import team


def bind(work, scene, take):
    take.audit()
    actor = Actor(take.who, detail=0, shot=take.shot).setup(["skin", "clothes"])
    bake(actor, take, props=False)
    costume(scene, actor, work)
    names = (
        ("Arm", "Set sleeve", "Sleeve hem", "Barrel cuff", "Shirt sleeve lining")
        if actor.suit
        else (
            "Arm",
            "Lantern" if take.who == "Bob" else "Bunched sleeve",
            "Smocked cuff",
            "Cuff return",
        )
    )
    group = {}
    for name in names:
        ob = actor.surfaces[name + side(take.sign)]
        for mod in ob.modifiers:
            if mod.type == "SUBSURF":
                mod.levels = mod.render_levels
        group[name] = (ob, Triangles())
    return group


class Surface:
    def __init__(self, ob, tri, graph):
        self.tri = tri
        deformed = tri.read(ob, graph)
        self.vertices = point(np.asarray(ob.evaluated_get(graph).matrix_world), deformed)
        self.lo = self.vertices.min(0)
        self.hi = self.vertices.max(0)
        self._tree = None

    def tree(self):
        if self._tree is None:
            self._tree = self.tri.tree(self.vertices)
        return self._tree

    def overlaps(self, other):
        if (self.hi < other.lo).any() or (self.lo > other.hi).any():
            return 0
        return len(self.tree().overlap(other.tree()))


def near_contact(a, b):
    # Sample vertices against triangles in both directions. An upper bound
    # on the distance, independent of the exact triangle intersection test.
    nearest = float("inf")
    for x, y in [(a, b), (b, a)]:
        v = x.vertices
        close = np.all((v >= y.lo - 0.02) & (v <= y.hi + 0.02), axis=1)
        for p in v[close]:
            nearest = min(nearest, y.tree().find_nearest(p)[3])
    return round(nearest * 1000, 3) if nearest < 0.02 else None


def inspect(work, pair):
    scene = clear()
    count = scene.frame_end = pair[0].F
    if pair[1].F != count or not np.array_equal(pair[0].hit, pair[1].hit):
        raise ValueError("Gesture timing mismatch")
    groups = [bind(work, scene, t) for t in pair]
    events = []
    stamps = {}
    checks = 0
    for i in range(1, count + 1):
        scene.frame_set(i)
        graph = bpy.context.evaluated_depsgraph_get()
        a, b = [{k: Surface(*value, graph) for k, value in group.items()} for group in groups]
        for x, y in product(a, b):
            checks += 1
            hits = a[x].overlaps(b[y])
            if hits:
                events.append(dict(frame=i, first=x, second=y, triangle_pairs=hits))
        if pair[0].hit[i - 1] > 0.9999:
            stamps[i] = near_contact(a["Arm"], b["Arm"])
        if i % 25 == 0:
            print("FRAME", pair[0].who, i, flush=True)
    return dict(
        frames=count,
        surfaces={t.who: list(group) for t, group in zip(pair, groups)},
        pairs=checks,
        contact_frame_upper_bound_mm=stamps,
        intersections=events,
    )


def run(work, dest):
    takes = team(work)
    data = {}
    for first in (0, 3):
        pair = takes[first : first + 2]
        name = "-".join(t.who for t in pair)
        result = data[name] = inspect(work, pair)
        print(
            "CHECKED",
            name,
            result["pairs"],
            len(result["intersections"]),
            result["contact_frame_upper_bound_mm"],
            flush=True,
        )
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    for name, info in data.items():
        gaps = info["contact_frame_upper_bound_mm"]
        if info["intersections"] or not gaps or any(v is None or v > 1.0 for v in gaps.values()):
            raise ValueError("Review high five in " + name)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    run(args.work, args.out)
