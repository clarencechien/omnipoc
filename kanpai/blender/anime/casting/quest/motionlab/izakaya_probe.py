"""Inspect post-stack hands, rig direction, contact distances and sleeves on CPU."""

import argparse, sys, json
from collections import defaultdict
from pathlib import Path

import bpy
import numpy as np

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]

from izakaya_motion import take, wrist_angles, MOTIF, ACCENT
from izakaya_palm import hands, weights, NAMES, post_radius
from toast_acting import acting
from toast_audit import sample, summary
from actor import Actor
from performer import bake, check
from studio import clear
from inspect_hands import Triangles
from joints import length, point
from mathutils.bvhtree import BVHTree


class Garment:
    """Use Blender's C-level tessellation for large local-space surfaces."""

    def read(self, ob, graph):
        from izakaya_palm import read

        self.ob = ob
        self.graph = graph
        self.points = read(ob.evaluated_get(graph).data)
        self.local = None
        return self.points

    @property
    def polys(self):
        return [p.vertices for p in self.ob.evaluated_get(self.graph).data.polygons]

    def tree(self, q):
        if q is self.points:
            if self.local is None:
                self.local = BVHTree.FromObject(self.ob, self.graph)
            return self.local
        tri = Triangles()
        tri.read(self.ob, self.graph)
        return tri.tree(q)


class Opposition:
    """Check the pad-to-index gap in both directions on the final surfaces."""

    def __init__(self, digits, distal, polys):
        tri = np.asarray(polys)
        thumb = digits == 1
        index = digits == 2
        self.a = np.flatnonzero(thumb & (distal > 0.15))
        self.b = np.flatnonzero(index & (distal > 0.15))
        self.index = tri[index[tri].any(1)].tolist()
        self.pad = tri[thumb[tri].any(1) & (distal[tri] > 0.1).any(1)].tolist()

    def skin(self, p):
        """Two-sided vertex to triangle clearance, in the units of p."""
        points = p.tolist()
        ix = BVHTree.FromPolygons(points, self.index, all_triangles=True)
        pad = BVHTree.FromPolygons(points, self.pad, all_triangles=True)
        d1 = min(ix.find_nearest(points[j])[3] for j in self.a)
        d2 = min(pad.find_nearest(points[j])[3] for j in self.b)
        return min(d1, d2), ix, pad

    def measure(self, p, a, tag, graph):
        shortest, ix, pad = self.skin(p)
        thumb, index = (
            BVHTree.FromObject(a.surfaces[f"Nail Finger.{j}.3" + tag], graph) for j in (1, 2)
        )
        hits = len(thumb.overlap(ix)) + len(index.overlap(pad)) + len(thumb.overlap(index))
        return 1000 * shortest, hits


def joints(t, tag):
    m = summary(sample(t, tag))
    palm, dev, extension = wrist_angles(t, tag)
    m.update(
        peak_hand_deviation_deg=round(float(palm.max()), 3),
        peak_side_bend_deg=round(float(abs(dev).max()), 3),
        peak_flexion_deg=round(float(abs(extension).max()), 3),
    )
    return m


def check_arm(a, s, frames, cloth, verbose=False):
    t = a.take
    (tag,) = t.props
    self_checks = defaultdict(list)
    s.frame_set(1)
    graph = bpy.context.evaluated_depsgraph_get()
    radius = post_radius(a, tag, graph)
    cup = []
    rim = []
    wear = None
    if cloth:
        from inspect_layers import Wear

        wear = Wear(a, Garment)
    for ob in a.drinks[tag].children:
        if ob.name.startswith(("Tankard", "Handle seat", "Rim")):
            tri = Triangles()
            verts = tri.read(ob, graph)
            rim.append(verts)
            cup.append((ob.name, tri.tree(verts), verts.min(0), verts.max(0)))
    rigid = np.concatenate(rim)
    assert len(cup) >= 5
    post = next(tree for key, tree, _, _ in cup if key.startswith("Tankard | handle"))
    opposition = []
    closest = []
    supporting = []
    contacts = defaultdict(list)
    inter = defaultdict(list)
    unfinished = defaultdict(list)
    sheets = {}
    if cloth:
        for out, lining in a.sheets.items():
            label = out.name.partition(" | ")[0]
            if label in sheets:
                raise ValueError(f"Duplicate clothing panel {label}")
            sheets[label] = (out, lining)
    minimum = 1.0e6
    bounds = []
    for idx, i in enumerate(frames):
        s.frame_set(i)
        graph = bpy.context.evaluated_depsgraph_get()
        m = np.asarray(a.drinks[tag].matrix_local)
        surfaces = defaultdict(Garment)
        points = point(t.world[i - 1] @ m, rigid)
        boxes = [points.min(0), points.max(0)]
        arms = {}
        for side in (".L", ".R"):
            body = a.surfaces["Arm" + side]
            tri = surfaces[body] = Triangles()
            pos = tri.read(body, graph)
            skin = tri.tree(pos)
            arms["Arm" + side] = (pos, skin)
            if idx == 0 and side == tag:
                w, end = weights(body, body.evaluated_get(graph).data)
                digits = w.argmax(1)
                paircheck = Opposition(digits, end, tri.polys)
            if side == tag:
                near, clash = paircheck.measure(pos, a, tag, graph)
                opposition.append(near)
                if clash:
                    self_checks["thumb and index nails"].append((i, clash))
                    if verbose:
                        print("NAILS", a.who, i, clash, flush=True)
            # Exclude adjacent triangles sharing a vertex.
            g = tri.polys
            hits = [(j, k) for j, k in skin.overlap(skin) if j < k and set(g[j]).isdisjoint(g[k])]
            if hits:
                self_checks[side].append((i, len(hits)))
                if verbose:
                    w, _ = weights(body, body.evaluated_get(graph).data)
                    overlap = np.array([[g[j][0], g[k][0]] for j, k in hits])
                    print(
                        "SELF",
                        a.who,
                        i,
                        side,
                        len(hits),
                        np.unique(w.argmax(1)[overlap], axis=0).tolist(),
                        flush=True,
                    )
            if cloth:
                from izakaya_cloth import boundaries

                pieces = [
                    (name, ob, surfaces[ob].read(ob, graph)) for name, ob in boundaries(a, side)
                ]
                for name, ob, pts in pieces:
                    if name.startswith("Nail"):
                        continue
                    if (pts.min(0) > pos.max(0)).any() or (pos.min(0) > pts.max(0)).any():
                        continue
                    clash = surfaces[ob].tree(pts).overlap(skin)
                    if clash:
                        inter[name].append((i, len(clash)))
                        if verbose:
                            print("CLOTH", a.who, i, name, len(clash), flush=True)
                if side == ".L" and hasattr(a, "timepiece"):
                    for piece, watch in a.timepiece.items():
                        rec = surfaces[watch]
                        case = rec.tree(rec.points)
                        for key, ob, pts in pieces:
                            if not key.startswith(
                                ("Barrel cuff", "Set sleeve", "Sleeve hem", "Shirt sleeve lining")
                            ):
                                continue
                            clash = case.overlap(surfaces[ob].tree(pts))
                            if clash:
                                inter[piece + " / " + key].append((i, len(clash)))
                                if verbose:
                                    print("DIAL", i, piece, key, len(clash), flush=True)
            else:
                pieces = []
            group = [("skin", body, pos)] + [
                (name, ob, p) for name, ob, p in pieces if not name.startswith("Lining")
            ]
            allpts = point(t.world[i - 1], np.concatenate([p for _, _, p in group]))
            boxes.extend([allpts.min(0), allpts.max(0)])
            for name, ob, xyz in group:
                q = (xyz - m[:3, 3]) @ m[:3, :3]
                lo, hi = q.min(0), q.max(0)
                tree = None
                for key, other, low, high in cup:
                    if (lo > high).any() or (hi < low).any():
                        continue
                    if tree is None:
                        tree = surfaces[ob].tree(q)
                    clash = tree.overlap(other)
                    if clash:
                        contacts[side + " " + name + " / " + key].append((i, len(clash)))
                if side == tag and name == "skin":
                    d = length(q[:, :2]) * 1000 - radius
                    minimum = min(minimum, float(d.min()))
                    active = d < 2.0
                    for k in range(6):
                        active[np.flatnonzero(digits == k)[d[digits == k].argmin()]] = True
                    measured = np.full(len(q), np.inf)
                    for k in np.flatnonzero(active):
                        measured[k] = post.find_nearest(q[k])[3] * 1000
                    closest.append([measured[digits == k].min() for k in range(6)])
                    supporting.append([sum(measured[digits == k] < 0.48) for k in range(6)])
        # Test the *finished* outer surface including its turned edge
        # against the independently animated lining at this frame. Reuse
        # the arm checks' local-space BVHs where available.
        if wear:
            for label, (out, lining) in sheets.items():
                pair = []
                for ob in (out, lining):
                    item = surfaces.get(ob)
                    if item is None:
                        item = surfaces[ob]
                        item.read(ob, graph)
                    pair.append(item.tree(item.points))
                collisions = pair[0].overlap(pair[1])
                if collisions:
                    unfinished[label].append((i, len(collisions)))
                    if verbose:
                        print("SHEET", a.who, i, label, len(collisions), flush=True)
            wear.pool.clear()
            wear.inspect(i, graph, arms, verbose)
        if arms["Arm.L"][1].overlap(arms["Arm.R"][1]):
            self_checks["opposite arm"].append((i, 1))
        bounds.append(boxes)
        if verbose and i % 25 == 0:
            print("PROGRESS", a.who, i, flush=True)

    def pack(items):
        return {
            key: dict(count=len(a), peak=max(a, key=lambda x: x[1]), first=a[0][0], last=a[-1][0])
            for key, a in items.items()
        }

    return dict(
        minimum_radial_clearance_mm=round(minimum, 4),
        samples=len(frames),
        groups=NAMES,
        distal_thumb_to_index_mm=[round(float(q), 4) for q in (min(opposition), max(opposition))],
        peak_nearest_post_mm=np.max(closest, axis=0).round(4).tolist(),
        min_nearest_post_mm=np.min(closest, axis=0).round(4).tolist(),
        minimum_vertices_under_048mm=np.min(supporting, axis=0).tolist(),
        self_intersections=pack(self_checks),
        cup_intersections=pack(contacts),
        sleeve_intersections=pack(inter),
        sheet_pairs=sorted(sheets),
        sheet_intersections=pack(unfinished),
        layers=wear.export() if wear else None,
    ), np.array(bounds)


def test(work, dest, name, options):
    s = clear()
    s.frame_end = 146
    t = take(work, name)
    orig = acting(work, name)
    if options.baseline:
        t = orig
    (tag,) = t.props
    t.audit()
    parts = ["skin"] + (["clothes"] if options.cloth else [])
    from izakaya_layers import jacket

    a = Actor(name, shot="28d")
    if options.cloth and not options.baseline:
        jacket(a)
    a.setup(parts)
    bake(a, t, world=False)
    if not options.baseline:
        hands(a, t, dest)
    if options.cloth:
        from izakaya_cloth import wardrobe

        wardrobe(s, a, dest)
    frames = sorted(set(range(1, 147, options.step)) | {ACCENT[name], 146})
    err = check(s, a, [1, frames[len(frames) // 2], 146], world=False)
    actual, bounds = check_arm(a, s, frames, options.cloth, options.verbose)
    print("SURFACE", name, json.dumps(actual), flush=True)
    data = dict(
        actor=name,
        side=tag,
        original=joints(orig, tag),
        revised=joints(t, tag),
        surface=actual,
        matrix_error=err,
    )
    if options.cloth:
        data["cloth"] = a.costume
    stem = dest / ("validation" if options.cloth else "grip-check")
    stem.mkdir(exist_ok=True)
    if options.baseline:
        stem = dest / "baseline"
        stem.mkdir(exist_ok=True)
    (stem / (name + ".json")).write_text(json.dumps(data, allow_nan=False, indent=2) + "\n")
    np.save(stem / (name + ".npy"), bounds)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("actors", nargs="*")
    p.add_argument("--step", type=int, default=1)
    p.add_argument("--cloth", action="store_true")
    p.add_argument("--verbose", action="store_true")
    p.add_argument("--baseline", action="store_true")
    p.add_argument("--face", action="store_true", help="Inspect only facial surfaces on all frames")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.face:
        from inspect_character import validate
        from inspect_reaction import measure
        from izakaya_hair import LivelyHead

        results = {}
        args.dest.mkdir(parents=True, exist_ok=True)
        for name in args.actors or MOTIF:
            scene = clear()
            t = take(args.work, name)
            scene.frame_end = t.F
            a = Actor(name, detail=1, shot="28d").setup(parts=("face",), head_type=LivelyHead)
            results[name] = measure(scene, a, t, 1, t.F, world=False, full_check=True)
            print("FACE", name, json.dumps(results[name]), flush=True)
            (args.dest / (name + "-face.json")).write_text(
                json.dumps(results[name], allow_nan=False, indent=2) + "\n"
            )
        for who, row in results.items():
            validate(who, row)
    else:
        for name in args.actors or MOTIF:
            test(args.work, args.dest, name, args)
