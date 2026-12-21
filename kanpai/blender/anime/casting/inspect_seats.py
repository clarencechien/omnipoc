"""Placed shoe geometry against the adjacent shoes and low furniture.

Both seated sets have static plants. Evaluate the actual subdivided shoe
meshes and castors at the initial pose. inspect_body checks the ankle path
independently, including the in-between poses on the film clock.
"""

import sys, json
from pathlib import Path
from itertools import combinations
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
from actor import Actor
from performer import bake
from blocking import Take
from location import load
from lasts import pair
from seating import at_table, tread
from office import place_seats
from joints import point


class Shape:
    def __init__(self, o, g):
        self.name = o.name
        q = o.evaluated_get(g)
        mesh = q.data
        vertices = np.empty((len(mesh.vertices), 3), "f")
        mesh.vertices.foreach_get("co", vertices.ravel())
        self.v = point(np.asarray(q.matrix_world), vertices)
        self.low = self.v.min(0)
        self.high = self.v.max(0)
        self.mesh = mesh
        self._tree = None

    def tree(self):
        if self._tree is None:
            tris = np.empty(len(self.mesh.loop_triangles) * 3, "i")
            self.mesh.loop_triangles.foreach_get("vertices", tris)
            self._tree = BVHTree.FromPolygons(
                self.v.tolist(), tris.reshape(-1, 3).tolist(), all_triangles=True
            )
        return self._tree


def inspect(work, shot):
    s = load(shot)
    actors = {}
    shoes = {}
    for who in ("Lead", "Junior", "Bob", "Pony", "Senior"):
        t = Take(work / "motion", shot, who)
        a = Actor(who, shot=shot)
        bake(a, t, props=False)
        actors[who] = a
        before = set(s.objects)
        pair(a)
        shoes[who] = [o for o in s.objects if o not in before and o.type == "MESH"]
        assert shoes[who]
    if shot == "11":
        at_table(s, actors)
    else:
        place_seats(s, actors)
    step = tread(actors["Senior"])
    s.frame_set(1)
    graph = bpy.context.evaluated_depsgraph_get()
    groups = {who: [Shape(o, graph) for o in items] for who, items in shoes.items()}
    floor = {
        who: round(float(min(q.low[2] for q in items) - actors[who].take.footrest) * 1000, 4)
        for who, items in groups.items()
    }
    groups["step"] = [Shape(o, graph) for o in step]
    skip = set(step + sum(shoes.values(), []))
    seats = []
    for o in s.objects:
        if o.type != "MESH" or o in skip or o.hide_render:
            continue
        loc = np.array(o.matrix_world.translation)
        if np.linalg.norm(loc[:2]) > 3.3:
            continue
        ob = o.evaluated_get(graph)
        if not len(ob.data.vertices):
            continue
        corner = point(np.asarray(ob.matrix_world), np.asarray(ob.bound_box))
        if corner[:, 2].min() > 0.296 or corner[:, 2].max() < 0.0001:
            continue
        shape = Shape(o, graph)
        if shape.high[2] > 0.0001:
            seats.append(shape)
    groups["seats"] = seats
    issues = {}
    count = narrow = 0
    for u, v in combinations(groups, 2):
        for a in groups[u]:
            for b in groups[v]:
                count += 1
                if (a.high < b.low).any() or (a.low > b.high).any():
                    continue
                narrow += 1
                found = a.tree().overlap(b.tree())
                if found:
                    issues[u + " " + a.name + " / " + v + " " + b.name] = len(found)
    return dict(
        parts={k: len(v) for k, v in groups.items()},
        sole_mm=floor,
        pairs=count,
        bvh=narrow,
        intersections=issues,
    )


def main():
    path, *shots = sys.argv[sys.argv.index("--") + 1 :]
    work = Path(path).resolve()
    records = {}
    for shot in shots or ["11", "19"]:
        result = inspect(work, shot)
        print("FURNITURE", shot, json.dumps(result), flush=True)
        records[shot] = result
    if not shots:
        (work / "seating.json").write_text(json.dumps(records, indent=2) + "\n")


if __name__ == "__main__":
    main()
