"""Check posed, evaluated hands and drinkware *across* actors on edit frames.
One skeleton at a time suffices for grip fitting, but not the five-way toast.
"""

import sys, json, bpy
import numpy as np
from pathlib import Path
from itertools import combinations

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
from inspect_hands import Triangles, Actor, Take, clear, bake
from blocking import CAST
from location import before
from joints import point, length
from handpose import STEIN_RADIUS, post_size
from mathutils.bvhtree import BVHTree


class Body:
    def __init__(self, name, part, objects):
        self.label = name + "/" + part
        self.who = name
        self.items = [(o, Triangles()) for o in objects]
        self.arm = part.startswith("Arm")
        self.sleeve = part.startswith("Sleeve")

    def update(self, graph):
        self.tree = None
        arrays = []
        for o, T in self.items:
            p = T.read(o, graph)
            M = np.asarray(o.evaluated_get(graph).matrix_world, dtype="f")
            arrays.append(point(M, p))
        self.q = np.vstack(arrays)
        self.box = self.q.min(0), self.q.max(0)
        if not hasattr(self, "polys"):
            polys = []
            count = 0
            for arr, (_, T) in zip(arrays, self.items):
                polys.append(np.asarray(T.polys) + count)
                count += len(arr)
            self.polys = np.vstack(polys)

    def triangles(self):
        if self.tree is None:
            self.tree = BVHTree.FromPolygons(self.q.tolist(), self.polys.tolist(), all_triangles=True)
        return self.tree


def inspect(work, shot, step, sew, *, performances=None):
    """Check the original edit or a cast already retimed to output frames.

    The new chorus shots also include the bartender's empty hands and
    sleeves. Keep the original Casting edit map when no cast is supplied.
    """
    retimed = performances is not None
    if not retimed:
        performances = (Take(work / "motion", shot, who) for who in CAST)
    scene = clear()
    scene.name = shot
    items = []
    glasses = {}
    for t in performances:
        who = t.who
        if retimed:
            t.audit()
        scene.frame_end = t.F
        if not retimed and not t.props:
            continue
        a = Actor(who, shot=shot).setup(["skin", "clothes"] if sew else ["skin"])
        bake(a, t)
        if sew:
            from drape import costume

            costume(scene, a, work)
        for tag in (".L", ".R"):
            name = "Arm" + tag
            items.append(Body(who, name, [a.surfaces[name]]))
            if sew:
                panels = [
                    o
                    for k, o in a.surfaces.items()
                    if k.endswith(tag)
                    and k.startswith(
                        (
                            "Barrel cuff",
                            "Smocked cuff",
                            "Sleeve hem",
                            "Lantern",
                            "Bunched sleeve",
                            "Set sleeve",
                            "Indigo sleeve",
                            "Shirt sleeve lining",
                            "Inside turn-up",
                            "Cuff return",
                        )
                    )
                ]
                assert panels
                items.append(Body(who, "Sleeve" + tag, panels))
        for tag, glass in a.drinks.items():
            shell = [o for o in glass.children if o.name.startswith(("Tankard", "Handle seat", "Rim"))]
            items.append(Body(who, "Mug" + tag, shell))
            r, h, w = post_size(who)
            off = (STEIN_RADIUS + w) * (0.001 if tag == ".R" else -0.001)
            glasses[who] = (glass, [off, 0.0, max(89.0, h + 21.2) * 0.001])
    if retimed:
        for item in items:
            for ob, _ in item.items:
                for mod in ob.modifiers:
                    if mod.type == "SUBSURF":
                        mod.levels = mod.render_levels
    stats = {}
    minrim = 10.0
    checks = 0
    frames = list(range(1, t.output + 1, step))
    for j in frames:
        if retimed:
            scene.frame_set(j)
        else:
            before(scene, j)
        graph = bpy.context.evaluated_depsgraph_get()
        for element in items:
            element.update(graph)
        rims = [point(np.array(o.evaluated_get(graph).matrix_world), q) for o, q in glasses.values()]
        minrim = min(minrim, min(length(x - y) for x, y in combinations(rims, 2)))
        for x, y in combinations(items, 2):
            if x.who == y.who and (x.arm or y.arm or x.sleeve == y.sleeve):
                continue
            a, b = x.box
            c, d = y.box
            checks += 1
            if np.any(a > d) or np.any(c > b):
                continue
            hits = x.triangles().overlap(y.triangles())
            if not hits:
                continue
            key = x.label + " + " + y.label
            best = stats.setdefault(key, [0, 0, 0])
            best[2] += 1
            if best[0] >= len(hits):
                continue
            best[:2] = [len(hits), j]
            v = x.q[x.polys[[i for i, _ in hits], 0]]
            print(
                "TOUCH",
                shot,
                j,
                key,
                len(hits),
                "mm",
                np.rint(v.min(0) * 1000),
                np.rint(v.max(0) * 1000),
                flush=True,
            )
        if not j % 10:
            print("EDIT", shot, j, flush=True)
    results = dict(
        frames=len(frames),
        checks=checks,
        participants=len(glasses),
        sleeves=sew,
        min_rim_distance_mm=round(float(minrim) * 1000, 4),
        intersections=stats,
    )
    print("TOAST", shot, results, flush=True)
    if not retimed:
        (work / ("mugs-" + shot + ".json")).write_text(json.dumps(results, indent=2) + "\n")
    return results


if __name__ == "__main__":
    path, step, *args = sys.argv[sys.argv.index("--") + 1 :]
    for shot in [s for s in args if s in ("11", "28d")] or ("11", "28d"):
        inspect(Path(path).resolve(), shot, int(step), "sew" in args)
