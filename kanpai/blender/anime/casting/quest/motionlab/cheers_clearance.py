"""Check actual meshes across the 28d table, including the two shutter limits.

Blender entry point, same arguments as cheers_table.py. Use --frames for
a layout rehearsal. A full pass evaluates 438 states. This is not a test
for collisions between arbitrary subframes or between individual hairs.
"""

from itertools import combinations
import json
from pathlib import Path
import sys
import time

import bpy
from mathutils.bvhtree import BVHTree
import numpy as np

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]

from cheers_shell import separation
from cheers_table import dinner, options, plan, stage
from joints import point

SHELL = ("Tankard | foot", "Tankard | flutes", "Rim | rolled", "Rim | heavy base")


def span(xyz):
    return xyz.min(0), xyz.max(0)


class Surface:
    """Avoid reading every vertex at every tick when the boxes are disjoint."""

    def __init__(self, obj, graph):
        self.ob = obj.evaluated_get(graph)
        self.mat = np.asarray(self.ob.matrix_world)
        self.bounds = span(point(self.mat, np.array(self.ob.bound_box)))
        self.positions = self.tree = None

    def vertices(self):
        if self.positions is None:
            verts = self.ob.data.vertices
            v = np.empty((len(verts), 3), "f")
            verts.foreach_get("co", v.ravel())
            self.positions = point(self.mat, v)
            if not len(v) or not np.isfinite(self.positions).all():
                raise ValueError(self.ob.name)
        return self.positions

    def bvh(self):
        if self.tree is None:
            mesh = self.ob.data
            mesh.calc_loop_triangles()
            f = np.empty((len(mesh.loop_triangles), 3), np.int32)
            mesh.loop_triangles.foreach_get("vertices", f.ravel())
            self.tree = BVHTree.FromPolygons(
                self.vertices().tolist(), f.tolist(), all_triangles=True
            )
        return self.tree


class HandTrace:
    """Replay the compressed hand export in post space, after changing the floor mark."""

    def __init__(self, folder, name, pads):
        import zlib

        self.name = name
        meta = json.loads((folder / (name + ".json")).read_bytes())
        source = folder / (name + ".bin")
        if (
            meta["name"] != name
            or meta["frames"] != 146
            or meta["pads_sha256"] != pads
            or meta["sha256"] != stage.sha(source)
            or meta["scale"] != 200.0
        ):
            raise ValueError(f"Wrong wrist reference for {name}")
        data = zlib.decompress(source.read_bytes())
        n = meta["vertex_count"]
        base = np.frombuffer(data, dtype="<f4", count=n * 4).reshape(n, 4)
        offset = n * 16
        for size in (
            6 * meta["face_count"],
            n,
            12 * meta["handle_count"],
            6 * meta["handle_faces"],
        ):
            offset += size + (-size % 4)
        steps = np.frombuffer(data, dtype="<i2", count=145 * n * 4, offset=offset)
        delta = steps.reshape(145, n, 4)[:, :, :3].cumsum(0, dtype=np.int32)
        self.samples = np.empty((146, n, 3), np.float32)
        self.samples[0] = base[:, :3]
        self.samples[1:] = self.samples[0] + delta / meta["scale"]
        self.side = meta["side"]
        self.info = dict(source=meta["sha256"], vertices=n, frames=0, max_delta_mm=0.0)

    def check(self, actor, graph, frame):
        wrist = Surface(actor.surfaces["Arm" + self.side], graph)
        glass = actor.drinks[self.side].evaluated_get(graph)
        post = np.linalg.inv(np.asarray(glass.matrix_world))
        vertices = point(post, wrist.vertices()) * 1000
        ref = self.samples[frame - 1]
        if len(vertices) != len(ref):
            raise ValueError(("Arm topology", self.name, len(vertices), len(ref)))
        delta = float(np.linalg.norm(vertices - ref, axis=1).max())
        if not 0 <= delta <= 0.01:
            raise ValueError(("Hand drift in mm", self.name, frame, delta))
        self.info["frames"] += 1
        self.info["max_delta_mm"] = max(self.info["max_delta_mm"], round(delta, 6))


class Player:
    def __init__(self, objects, graph):
        self.objects = [Surface(o, graph) for o in objects]
        self.bounds = np.stack([o.bounds for o in self.objects])
        self.lo, self.hi = self.bounds[:, 0], self.bounds[:, 1]

    def glass(self):
        surfaces = [o for o in self.objects if o.ob.name.startswith(SHELL)]
        if len(surfaces) != len(SHELL):
            raise ValueError([o.ob.name for o in surfaces])
        return np.concatenate([p.vertices() for p in surfaces])


def contact(a, b, totals):
    pairs = np.all((a.lo[:, None] <= b.hi[None, :]) & (a.hi[:, None] >= b.lo[None, :]), axis=2)
    totals["mesh_pairs"] += int(pairs.size)
    totals["box_candidates"] += int(pairs.sum())
    hits = []
    for i, j in zip(*np.nonzero(pairs)):
        left, right = a.objects[i], b.objects[j]
        v, w = left.vertices(), right.vertices()
        if np.any(v.min(axis=0) > w.max(axis=0)) or np.any(w.min(axis=0) > v.max(axis=0)):
            continue
        lo, _ = separation(v, w, tolerance=0.00005, iterations=9)
        if lo > 1e-6:
            continue
        totals["triangle_tests"] += 1
        cross = left.bvh().overlap(right.bvh())
        if cross:
            hits.append([left.ob.name, right.ob.name, len(cross)])
    return hits


def selection(company):
    result = {}
    for name, actor in company.actors.items():
        members = set(actor.rig.children_recursive)
        # Hair is solved independently at the frame centre. Do not use its
        # undeformed guide cages as obstacles at either shutter boundary.
        lofts = {o for o, _, _ in actor.coiffure.lofts}
        chosen = []
        for ob, _ in company.on_camera[name]:
            if ob.type != "MESH" or ob in lofts:
                continue
            if ob not in members:
                raise ValueError(f"{name} mesh outside the floor rig: {ob.name}")
            chosen.append(ob)
        if not chosen:
            raise ValueError(name)
        result[name] = sorted(chosen, key=lambda o: o.name)
    result["table"] = sorted(company.service, key=lambda o: o.name)
    for group in result.values():
        for ob in group:
            for modifier in ob.modifiers:
                if modifier.type == "SUBSURF" and modifier.show_render:
                    modifier.levels = min(1, modifier.render_levels)
    return result


def inspect(company, opt, faces=None, clothes=None):
    now = time.monotonic()
    objects = selection(company)
    if faces is not None:
        for name, actor in company.actors.items():
            if not clothes or actor.costume != clothes[name]["center"]["cloth"]:
                raise ValueError(f"Sleeve verification and stage take differ for {name}")
            if faces[name]["attention"] != actor.take.table_gaze:
                raise ValueError(f"Different gaze curves for {name}")
    frames = sorted(set(opt.frames or range(1, 147)))
    counts = dict(mesh_pairs=0, box_candidates=0, triangle_tests=0)
    rows = []
    collisions = []
    report = {
        "shot": "28d",
        "blender": bpy.app.version_string,
        "marks": plan.MARKS,
        "width": opt.width,
        "passes": opt.passes,
        "set_sha256": stage.sha(M.parents[2] / "atelier" / "shots" / "28d.blend"),
        "shutter": opt.shutter,
        "scripts": {
            **stage.sources(),
            **{n: stage.sha(M / n) for n in ("cheers_clearance.py", "cheers_shell.py")},
        },
        "motion": {n: stage.sha(opt.work / "motion" / ("28d-" + n + ".npz")) for n in plan.MARKS},
        "pads": {n: stage.sha(opt.cache / (n + "-pads.npz")) for n in plan.MARKS},
        "eyes": faces,
        "costumes": clothes,
        "meshes": {n: len(m) for n, m in objects.items()},
        "counts": counts,
        "intersections": collisions,
        "samples": rows,
    }
    traces = {}
    if opt.layers:
        traces = {n: HandTrace(opt.layers, n, report["pads"][n]) for n in plan.MARKS}
        report["hands"] = {n: trace.info for n, trace in traces.items()}
    print("CROSS CAST", report["meshes"], flush=True)
    for i in frames:
        for offset in (-opt.shutter / 720, 0.0, opt.shutter / 720):
            t = i + offset
            whole = int(np.floor(t))
            company.s.frame_set(whole, subframe=t - whole)
            graph = bpy.context.evaluated_depsgraph_get()
            if offset == 0:
                for n, trace in traces.items():
                    trace.check(company.actors[n], graph, i)
            participants = {n: Player(obs, graph) for n, obs in objects.items()}
            interval = {}
            for name, other in plan.PAIRS:
                a, b = participants[name].glass(), participants[other].glass()
                lo, hi = separation(a, b)
                if not 0.0 < lo <= hi + 1.0e-9 or hi - lo > 0.00001:
                    raise ValueError((i, t, name, other, lo, hi))
                interval[name + "/" + other] = [round(d * 1000, 5) for d in (lo, hi)]
            for a, b in combinations(participants, 2):
                hits = contact(participants[a], participants[b], counts)
                if hits:
                    print("CROSS", i, offset, a, b, hits[:5], flush=True)
                    collisions.append([i, offset, a, b, hits])
            rows.append(dict(frame=i, offset=offset, glass_hull_mm=interval))
        if i % 10 == 0 or i == frames[0] or i == frames[-1]:
            print(
                "MEASURED",
                i,
                len(rows),
                len(collisions),
                counts,
                round(time.monotonic() - now, 2),
                stage.memory(),
                flush=True,
            )
    report["seconds"] = round(time.monotonic() - now, 3)
    report["closest"] = {}
    for a, b in plan.PAIRS:
        key = a + "/" + b
        row = min(rows, key=lambda r: r["glass_hull_mm"][key][0])
        report["closest"][key] = dict(
            frame=row["frame"], offset=row["offset"], interval_mm=row["glass_hull_mm"][key]
        )
    print("GLASS", report["closest"], flush=True)
    opt.out.mkdir(exist_ok=True, parents=True)
    name = "cheers-table-test.json" if len(frames) != 146 else "cheers-table-clearance.json"
    (opt.out / name).write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    if collisions:
        raise ValueError("Contact between guests or with the table")


if __name__ == "__main__":
    opt = options(__doc__, compare=True)
    from cheers_eyeline import inspect as eyes

    faces = eyes(opt.work) if len(set(opt.frames or range(1, 147))) == 146 else None
    clothes = None
    if faces:
        from cheers_cuff import verify
        import grip_exposure
        from unittest.mock import patch

        # Build separately so cache modifiers installed for close inspection
        # cannot persist on the six rigs that will actually go on stage.
        with dinner():
            with patch.object(grip_exposure, "take", stage.take):
                clothes = {}
                for name in ("Host", *(n for n in plan.MARKS if n != "Host")):
                    clothes[name] = verify(opt, faces[name]["surface"], name)
                    print("SLEEVES OK", name, flush=True)
    with dinner():
        inspect(stage.build(opt), opt, faces, clothes)
