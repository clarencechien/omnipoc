"""Measure the moving cheek curls against skin, ears and jewellery.

Blender -P casting/study/temples.py -- /path/to/work
Checks all of Pony's output times in the edit and the portrait duet.
"""

import json
import sys
from pathlib import Path
from mathutils.bvhtree import BVHTree
import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
from actor import Actor
from duet import Portrait
from performer import bake
from blocking import Take
from studio import clear
from wisp import Hair


class Curl:
    """One group's animated mesh. The first fifth may grow from the scalp."""

    def __init__(self, hair, index):
        label, obj, sizes, _ = hair.a.head.grooms[index]
        source, points, map_to_guides = hair.lofts[index]
        assert source == obj
        self.name = label
        self.points = points
        self.mapping = map_to_guides
        self.obj = obj
        # Counterpart to the construction in Groom.finish. Root masks
        # follow each individual lock's topology even as the guides move.
        exposed = []
        for n, m in sizes:
            exposed.extend(np.repeat(np.arange(n) / (n - 1) >= 0.2, m))
        assert len(exposed) == len(points)
        triangles = np.asarray([list(t.vertices) for t in obj.data.loop_triangles])
        keep = np.asarray(exposed)[triangles].all(axis=1)
        self.faces = triangles[keep].tolist()
        assert self.faces
        self.count = len(sizes)

    def at(self, sample):
        points = self.points + sample[self.mapping]
        return BVHTree.FromPolygons(points.tolist(), self.faces, all_triangles=True)


def check_scene(work, shot):
    scene = clear()
    a = Actor("Pony", shot=shot).setup(["face", "groom"])
    t = Portrait(a) if shot == "study" else Take(work / "motion", shot, a.who)
    scene.frame_end = t.F
    bake(a, t)
    hair = Hair(a, work)
    curls = [Curl(hair, i) for i, g in enumerate(a.head.grooms) if g[0].startswith("Tendril")]
    assert sorted(g.name for g in curls) == ["Tendril cheek", "Tendril left", "Tendril near"]
    skin = bpy.data.objects["Face | orbital and oral rings"]
    graph = bpy.context.evaluated_depsgraph_get()
    fixed = {}
    for ob in scene.objects:
        if ob.name.split(".")[0] in ("Pinna", "Lobe", "Tragus", "Gold ear stud", "Petal"):
            np.testing.assert_allclose(skin.matrix_world, ob.matrix_world, atol=1.0e-6)
            fixed[ob.name] = BVHTree.FromObject(ob, graph)
    assert len(fixed) >= 10, sorted(fixed)
    for curl in curls:
        np.testing.assert_allclose(skin.matrix_world, curl.obj.matrix_world, atol=1.0e-6)
    hits = []
    for index in range(t.output):
        clock = 1.0 + index * t.F / t.output
        scene.frame_set(int(clock), subframe=clock - int(clock))
        graph = bpy.context.evaluated_depsgraph_get()
        parts = {**fixed, "skin": BVHTree.FromObject(skin, graph)}
        displacement = hair.sample(clock)
        for curl in curls:
            tree = curl.at(displacement)
            for part, surface in parts.items():
                result = tree.overlap(surface)
                if result:
                    hits.append([index + 1, curl.name, part, len(result)])
    summary = dict(
        frames=t.output,
        locks={g.name: g.count for g in curls},
        objects=sorted(parts),
        pairs=t.output * len(curls) * len(parts),
        intersections=hits,
    )
    print("TEMPLE", shot, t.output, summary["pairs"], len(hits), hits[:3], flush=True)
    return summary


def main():
    path, *shots = sys.argv[sys.argv.index("--") + 1 :]
    path = Path(path).resolve()
    table = {shot: check_scene(path, shot) for shot in (shots or ["study", "11", "19", "28d"])}
    if not shots:
        assert sum(v["frames"] for v in table.values()) == 494
        (path / "temples.json").write_text(json.dumps(table, indent=2) + "\n")
    assert not any(v["intersections"] for v in table.values()), "side lock intersects a visible surface"


if __name__ == "__main__":
    main()
