"""Independent checks on the post-subdivision surfaces evaluated by Blender."""

from pathlib import Path
import sys, json, bpy
from mathutils.bvhtree import BVHTree
import numpy as np

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
from studio import clear
from actor import Actor, side
from performer import bake, check
from blocking import Take
from handpose import post_size


class Triangles:
    def __init__(self):
        self.polys = None

    def read(self, ob, graph):
        mesh = ob.evaluated_get(graph).data
        v = np.empty((len(mesh.vertices), 3), "f")
        mesh.vertices.foreach_get("co", v.ravel())
        if self.polys is None:
            f = np.empty(len(mesh.loop_triangles) * 3, dtype=np.int32)
            mesh.loop_triangles.foreach_get("vertices", f)
            self.polys = f.reshape(-1, 3).tolist()
        return v

    def tree(self, v):
        return BVHTree.FromPolygons(v.tolist(), self.polys, all_triangles=True)


def inspect(work, shot, who, step, options):
    s = clear()
    s.name = shot
    t = Take(work / "motion", shot, who)
    a = Actor(who, shot=shot).setup(["skin"] if "cuffs" not in options else ["skin", "clothes"])
    s.frame_end = t.F
    bake(a, t, False)
    if "cuffs" in options:
        from drape import costume

        costume(s, a, work)
    wear = None
    if "layers" in options:
        assert {"cuffs", "between"} <= set(options)
        from inspect_layers import Wear

        if t.walk:
            from winter import scarf

            scarf(a, work)
        wear = Wear(a, Triangles)
    cuffs = {key: {} for key in (".L", ".R")}
    if "cuffs" in options:
        for name, ob in a.surfaces.items():
            if name.startswith(
                (
                    "Watch band",
                    "Inside turn-up",
                    "Barrel cuff",
                    "Shirt sleeve lining",
                    "Smocked cuff",
                    "Cuff return",
                    "Sleeve hem",
                    "Lantern",
                    "Bunched sleeve",
                    "Set sleeve",
                    "Indigo sleeve",
                )
            ):
                cuffs[name[-2:]][name] = (ob, Triangles())
        for ob in a.rig.children:
            if ob.name.startswith("Kitchen cuff"):
                tag = ob.name[12:14]
                cuffs[tag][ob.name] = (ob, Triangles())
    clothcheck = Triangles()
    coattrees = (
        [(a.surfaces["Coat forepart" + tag], Triangles()) for tag in cuffs]
        if a.suit and "laps" in options
        else []
    )
    collisions = []
    result = dict(matrix=check(s, a, [1, t.F // 2, t.F], False), samples=0)
    report = {k: [] for k in (".L", ".R")}
    shapes = {k: Triangles() for k in (".L", ".R")}
    # Rigid handle and glass. Work in post space to reuse the triangle trees.
    drinks = {}
    for k, z in a.drinks.items():
        drinks[k] = []
        for c in z.children:
            if not c.name.startswith(("Tankard", "Handle seat", "Rim")):
                continue
            graph = bpy.context.evaluated_depsgraph_get()
            Q = Triangles()
            vs = Q.read(c, graph)
            drinks[k].append((c.name, Q.tree(vs)))
    from key_fit import switches, TARGET

    travel = {}
    if shot == "19":
        with np.load(TARGET) as depths:
            travel = sum(depths[who + k][:, 1:] for k in shapes if t.stats[k]["kind"] == "typing")
    cross = []
    editorial = "editor" in options
    result["clock"] = "edit" if editorial else "source"
    for i in range(0, t.output if editorial else t.F, step):
        if editorial:
            from location import before

            now = before(s, i + 1) - 1
        else:
            s.frame_set(i + 1)
            now = i

        def at(track):
            if now >= len(track) - 1:
                return track[-1]
            n = int(now)
            return track[n] + (now - n) * (track[n + 1] - track[n])

        graph = bpy.context.evaluated_depsgraph_get()
        if coattrees:
            pts = clothcheck.read(a.surfaces["Trousers"], graph)
            tree = clothcheck.tree(pts)
            counts = []
            for coat, surface in coattrees:
                coords = surface.read(coat, graph)
                hits = surface.tree(coords).overlap(tree)
                counts.append(len(hits))
                if hits and "trace" in options:
                    pos = coords[[surface.polys[m][0] for m, n in hits]]
                    print(
                        "COAT",
                        shot,
                        who,
                        i + 1,
                        coat.name,
                        len(hits),
                        np.round(pos.min(0) * 1000),
                        np.round(pos.max(0) * 1000),
                        flush=True,
                    )
            collisions.append(counts)
        pair = []
        arms = {}
        for key, tri in shapes.items():
            ob = a.surfaces["Arm" + key]
            v = tri.read(ob, graph)
            if key in t.props:
                C = np.asarray(a.drinks[key].matrix_local) if editorial else t.props[key][i]
                xyz = (v - C[:3, 3]) @ C[:3, :3]
            else:
                xyz = v
            hand = tri.tree(xyz)
            if "between" in options or cuffs[key]:
                common = tri.tree(v) if key in t.props else hand
                if "between" in options:
                    pair.append(common)
                    arms["Arm" + key] = (v, common)
            adjacent = tri.polys
            hits = [
                (m, n)
                for m, n in hand.overlap(hand)
                if m < n and set(adjacent[m]).isdisjoint(adjacent[n])
            ]
            row = dict(frame=i + 1, self=len(hits))
            if shot == "11" and key not in t.props and who != "Host":
                from table_fit import TABLE

                pads = v[:, 1] < at(t.tips[key])[1] - 0.036
                row["table_mm"] = round(float(1000 * (v[pads, 2].min() - TABLE)), 3)
            for name, (cuff, pattern) in cuffs[key].items():
                pts = pattern.read(cuff, graph)
                contact = pattern.tree(pts).overlap(common)
                row[name.split(".")[0]] = len(contact)
                if contact and "trace" in options:
                    co = pts[[pattern.polys[m][0] for m, n in contact]]
                    keep = ob.evaluated_get(graph).data
                    from collections import Counter

                    bones = Counter()
                    for m, n in contact:
                        g = keep.vertices[adjacent[n][0]].groups
                        if g:
                            bones[ob.vertex_groups[max(g, key=lambda e: e.weight).group].name] += 1
                    print(
                        "CUFF",
                        shot,
                        who,
                        i + 1,
                        key,
                        name,
                        len(contact),
                        np.round(co.min(0) * 1000),
                        np.round(co.max(0) * 1000),
                        dict(bones),
                        flush=True,
                    )
            if "trace" in options and hits:
                from collections import Counter

                mesh = ob.evaluated_get(graph).data

                def bone(index):
                    groups = mesh.vertices[adjacent[index][0]].groups
                    if not groups:
                        return "N/A"
                    j = max(groups, key=lambda g: g.weight).group
                    return ob.vertex_groups[j].name

                count = Counter((bone(u), bone(v)) for u, v in hits)
                print("CROSS", shot, who, i, key, count.most_common(7), flush=True)
                for jt in list(dict(count))[:3]:
                    indices = [adjacent[m][0] for m, n in hits if (bone(m), bone(n)) == jt]
                    print("MEAN", jt, np.mean(xyz[indices], 0).round(4), flush=True)
            if i == 0 and hits:
                print("HITS", shot, who, key, hits[:3], flush=True)
            if key in t.props:
                gap = 1000 * np.min(np.linalg.norm(xyz[:, :2], axis=-1)) - post_size(who)[0]
                row.update(grip_mm=round(float(gap), 3), handle=0, glass=0)
                for label, tree in drinks[key]:
                    hit = hand.overlap(tree)
                    row["handle" if "handle" in label.lower() else "glass"] += len(hit)
            if t.stats[key]["kind"] == "typing":
                under = v[(v[:, 1] < -0.449) & (v[:, 1] > -0.593) & (abs(v[:, 0]) < 0.149)]
                if len(under):
                    gap = switches(v) - at(travel)
                    row["key_mm"] = round(float(1000 * gap.min()), 3)
            if "keylog" in options and "key_mm" in row:
                print(
                    "CAP",
                    who,
                    i,
                    key,
                    under[under[:, 2].argmin()].round(4),
                    at(t.tips[key]).round(4),
                    flush=True,
                )
            report[key].append(row)
        if wear:
            wear.inspect(i + 1, graph, arms, "trace" in options)
        if pair:
            cross.append(len(pair[0].overlap(pair[1])))
        result["samples"] += 2
    if collisions:
        result["trousers"] = np.max(collisions, axis=0).tolist()
    if cross:
        result["between_hands"] = max(cross)
    for side, rows in report.items():
        result[side] = {
            k: [
                min(values),
                max(values),
                len([v for v in values if v < 0 or (v > 0 and not k.endswith("_mm"))]),
            ]
            for k in set.union(*(set(p) for p in rows)) - {"frame"}
            if (values := [p[k] for p in rows if k in p])
        }
    if wear:
        result["outer"] = wear.export()
        print("OUTER", shot, who, {k: v for k, v in wear.results.items() if v[0]}, flush=True)
    print("HANDS", shot, who, json.dumps(result), flush=True)
    folder = work / ("editor" if editorial else "cuffs" if "cuffs" in options else "inspect")
    folder.mkdir(exist_ok=True)
    (folder / f"{shot}-{who}.json").write_text(
        json.dumps(dict(result=result, frames=report), indent=2) + "\n"
    )


if __name__ == "__main__":
    path, jump, *args = sys.argv[sys.argv.index("--") + 1 :]
    work = Path(path).resolve()
    tracks = [arg for arg in args if "-" in arg] or sorted(
        p.stem for p in (work / "motion").glob("*-*.npz")
    )
    for group in tracks:
        inspect(work, *group.split("-"), int(jump), args)
