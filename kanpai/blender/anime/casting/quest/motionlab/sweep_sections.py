"""Check the actual upper arm inside the sleeve after contact and subdivision.

The camera can miss a folded-in seam. Slice the posed skin at constant material
height, then trace radial rays to the first skin and fabric surfaces. An open
armhole is allowed. Missing rays never count as measurements of zero clearance.
"""

import argparse
import gzip
import json
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np

STATIONS = (0.25, 0.35, 0.45, 0.55)
RAYS = 32


def loop(points, height, edges, level):
    """Interpolate the section in posed space from the bind-pose attribute."""
    below = height < level
    a, b = edges.T
    crossing = below[a] != below[b]
    source, end = a[crossing], b[crossing]
    u = (level - height[source]) / (height[end] - height[source])
    return points[source] + u[:, None] * (points[end] - points[source])


def compass(section, count=RAYS):
    if len(section) < 6 or not np.isfinite(section).all() or count < 4 or count % 2:
        raise ValueError("Invalid arm section")
    center = section.mean(axis=0)
    _, span, basis = np.linalg.svd(section - center, full_matrices=False)
    if span[1] <= 1e-6:
        raise ValueError("Collapsed arm section")
    relative = (section - center) @ basis.T
    center = center + (relative.min(0) + relative.max(0)) * 0.5 @ basis
    theta = np.arange(count) * (2 * np.pi / count)
    directions = np.outer(np.cos(theta), basis[0]) + np.outer(np.sin(theta), basis[1])
    return center, directions


def compare(skin, fabric):
    """Measurements in mm. Opposite rays give a chord through the same centre."""
    if len(skin) != len(fabric) or not len(skin) or len(skin) % 2:
        raise ValueError("Unpaired section rays")

    def measured(fn, x):
        x = x[np.isfinite(x)]
        return round(float(fn(x)), 3) if len(x) else None

    def diameter(radii):
        a, b = np.split(radii, 2)
        return measured(np.median, a + b)

    gap = fabric - skin
    return {
        "rays": len(skin),
        "paired": int(np.isfinite(gap).sum()),
        "skin_missing": int(np.isnan(skin).sum()),
        "fabric_missing": int(np.isnan(fabric).sum()),
        "arm_chord_mm": diameter(skin),
        "sleeve_chord_mm": diameter(fabric),
        "minimum_gap_mm": measured(np.min, gap),
        "median_gap_mm": measured(np.median, gap),
        "cloth_before_skin": int((gap < 0).sum()),
    }


def arm_points(arm, graph):
    mesh = arm.evaluated_get(graph).data
    points = np.empty((len(mesh.vertices), 3), "f")
    mesh.vertices.foreach_get("co", points.ravel())
    height = np.empty(len(points), "f")
    mesh.attributes["cut_height"].data.foreach_get("value", height)
    edges = np.empty((len(mesh.edges), 2), "i")
    mesh.edges.foreach_get("vertices", edges.ravel())
    return points.astype(float), height.astype(float), edges


def sections(arm, sleeve, graph, lining=None):
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    posed = arm_points(arm, graph)
    trees = {"arm": BVHTree.FromObject(arm, graph)}
    for name, ob in (("outer", sleeve), ("lining", lining)):
        if ob is None:
            continue
        if not np.allclose(
            ob.evaluated_get(graph).matrix_world, arm.evaluated_get(graph).matrix_world, atol=1e-6
        ):
            raise ValueError("Cloth and skin must share local coordinates")
        trees[name] = BVHTree.FromObject(ob, graph)

    def distance(tree, origin, direction):
        d = tree.ray_cast(origin, Vector(direction), 0.19)[3]
        return np.nan if d is None else 1000 * d

    for height in STATIONS:
        center, directions = compass(loop(*posed, height))
        origin = Vector(center)
        radii = {
            n: np.array([distance(tree, origin, v) for v in directions])
            for n, tree in trees.items()
        }
        skin = radii.pop("arm")
        yield {"station": height, **{n: compare(skin, fabric) for n, fabric in radii.items()}}


def linings(actor, pair):
    return {
        s: next((ob for ob in actor.rig.children if ob.name == "Lining | " + cloth.name), None)
        for s, (_, cloth) in pair.items()
    }


def lantern_contacts(skin, outer, lining, graph):
    """Test both complete layers between the armhole and elbow on Bob's left.

    The last section stops at .55. The folds behind it can cross the
    upper arm with no change in those ray lengths. Exclude the gathered
    turnback on the forearm from this upper-arm test.
    """
    from mathutils.bvhtree import BVHTree

    tree = BVHTree.FromObject(skin, graph)
    mesh = skin.evaluated_get(graph).data
    height = mesh.attributes["cut_height"].data
    result = {}
    for name, ob in (("outer", outer), ("lining", lining)):
        hits = tree.overlap(BVHTree.FromObject(ob, graph))
        result[name] = sum(
            any(0.1 < height[ix].value < 1 for ix in mesh.polygons[f].vertices) for f, _ in hits
        )
    return result


def lantern_review(rows):
    flagged = []
    for row in rows:
        item = row.get("lantern", {})
        if set(item) != {"outer", "lining"} or any(type(v) != int or v < 0 for v in item.values()):
            raise ValueError("Missing upper arm contact count for the left lantern sleeve")
        if any(item.values()):
            flagged.append([row["tick"], item])
    return flagged


def frame(actor, pair, layers, graph, i):
    from sweep_probe import sight

    data = {s: list(sections(*objs, graph, layers[s])) for s, objs in pair.items()}
    views = list(sight(actor, pair, graph, i, True))
    row = dict(
        tick=i,
        arms=data,
        view_rays={s: sum(a["view_rays"] for a in views if a["side"] == s) for s in pair},
    )
    if (actor.take.shot, actor.who) == ("21", "Bob") and getattr(actor, "lantern_load", False):
        row["lantern"] = lantern_contacts(*pair[".L"], layers[".L"], graph)
    return row


def summary(rows, *, camera=True):
    if not rows or len({row["tick"] for row in rows}) != len(rows):
        raise ValueError("Missing or repeated observations")
    result = {}
    for side in (".R", ".L"):
        flat = [(r["tick"], s) for r in rows for s in r["arms"][side]]
        if any(tuple(s["station"] for s in r["arms"][side]) != STATIONS for r in rows):
            raise ValueError("Incomplete section sample")
        item = result[side] = {}
        if camera:
            item["exposure"] = [
                [r["tick"], r["view_rays"][side]] for r in rows if r["view_rays"][side]
            ]
        for layer in ("outer", "lining"):
            records = [(i, s["station"], s[layer]) for i, s in flat]
            # The armhole is open. Require at least one actual measurement
            # per section in the strict check, independent of the overall sum.
            clearances = [
                (r["minimum_gap_mm"], i, k)
                for i, k, r in records
                if r["minimum_gap_mm"] is not None
            ]
            item[layer] = dict(
                rays=sum(r["rays"] for _, _, r in records),
                paired=sum(r["paired"] for _, _, r in records),
                least_paired=min(r["paired"] for _, _, r in records),
                skin_missing=sum(r["skin_missing"] for _, _, r in records),
                fabric_missing=sum(r["fabric_missing"] for _, _, r in records),
                closest_mm_tick_station=min(clearances, default=None),
                cloth_before_skin=sum(r["cloth_before_skin"] for _, _, r in records),
                review=sorted({i for i, k, r in records if r["cloth_before_skin"]}),
            )
    return result


def require_fit(report, frames):
    """Fail a missing scan, a hidden inward fold, or a leak on an extra view."""
    if set(report) != {".R", ".L"} or frames < 1:
        raise ValueError("Both arms are required")
    expected = frames * len(STATIONS) * RAYS
    for side, item in report.items():
        if item["exposure"]:
            raise ValueError((side, "inspect exposed skin", item["exposure"]))
        for name in ("outer", "lining"):
            layer = item[name]
            if (
                layer["rays"] != expected
                or layer["paired"] + layer["fabric_missing"] != expected
                or not 0 < layer["least_paired"] <= RAYS
                or layer["skin_missing"]
                or layer["cloth_before_skin"]
                or layer["review"]
                or not layer["closest_mm_tick_station"]
                or layer["closest_mm_tick_station"][0] < 0
            ):
                raise ValueError((side, name, "inspect sleeve", layer))


def upper_arm_margin(vertices, triangles, arc, camera):
    """Distance behind the near plane of every triangle touching the upper arm.

    Use whole triangles, including those that run across the elbow. A positive
    result proves the near plane excludes the entire upper arm in this view.
    """
    eye, target, _, near = camera
    axis = np.asarray(target) - eye
    if np.linalg.norm(axis) < 1.0e-8 or near <= 0:
        raise ValueError("Invalid serving camera")
    axis = axis / np.linalg.norm(axis)
    if (
        len(vertices) != len(arc)
        or not np.isfinite(arc).all()
        or np.min(arc) >= 0.25
        or np.max(arc) <= 1.0
    ):
        raise ValueError("Missing upper arm or forearm")
    faces = np.asarray(triangles)
    upper = faces[(arc[faces] <= 1.0).any(axis=1)]
    if not len(upper):
        raise ValueError("No upper arm triangles")
    depths = (vertices[upper] - eye) @ axis
    if not np.all(np.isfinite(depths)):
        raise ValueError("Invalid upper arm coordinates")
    return float(near - depths.max())


def source_time(tick, samples, length):
    """Use the shutter time of location.before, including its one-based origin."""
    if min(samples, length) < 1 or not 1 <= tick <= length:
        raise ValueError((tick, samples, length))
    return 1.0 + (tick - 1.0) * samples / length


def inspect(args):
    import bpy
    import sweep_probe as probe
    import applause, celebrate, finale

    controller = applause.applaud if args.shot == "27" else applause.STOCK
    with patch.object(celebrate, "applaud", controller), patch.object(
        finale, "applaud", controller
    ):
        t = next(t for t in probe.takes(args.work, args.shot) if t.who == args.who)
    if getattr(args, "before_cake_tuck", False):
        if (args.shot, args.who) != ("10", "Senior") or args.original_fit or not args.shirt:
            raise ValueError("The shirt control applies only to the birthday applause")
        t.before_cake_tuck = True
    if getattr(args, "before_board_tuck", False):
        if (args.shot, args.who) != ("20", "Senior") or args.original_fit or not args.shirt:
            raise ValueError("The shirt control applies only to the turn at the board")
        t.before_board_tuck = True
    if args.original_fit:
        with patch.object(probe.stage.sleeve, "ease_inset", lambda actor: {}):
            actor = probe.prepare(t, args.work)
    else:
        actor = probe.prepare(t, args.work)
    pair = probe.arm_grain(actor)
    layers = linings(actor, pair)
    if args.shirt:
        import sweep_shirt

        sides = sweep_shirt.mark(actor)
    length = t.F
    if args.edit_clock:
        from score import CASTING, LENGTH

        length = LENGTH[args.shot]
        if args.shot not in CASTING and length != t.F:
            raise ValueError("Unknown subframe timing")
    ticks = args.ticks or range(1, length + 1)
    results = []
    for i in ticks:
        now = source_time(i, t.F, length)
        bpy.context.scene.frame_set(int(now), subframe=now - int(now))
        graph = bpy.context.evaluated_depsgraph_get()
        row = frame(actor, pair, layers, graph, min(t.F, round(now)))
        if getattr(actor, "elbow_backing", None):
            from sweep_lining import surfaces

            row["layers"] = surfaces(pair, layers, graph)
            if any(any(v) for v in row["layers"].values()):
                print("LAYERS", args.shot, args.who, i, row["layers"], flush=True)
        if args.shirt:
            row["shirt"] = sweep_shirt.inspect(actor, sides, graph, min(t.F, round(now)))
        row.update(tick=i, source_time=round(now, 6))
        results.append(row)
        if i == ticks[0] or i % 25 == 0:
            print("SECTION", args.shot, args.who, i, row["view_rays"], flush=True)
    result = dict(
        shot=args.shot,
        actor=args.who,
        frames=length,
        samples=t.F,
        original_fit=args.original_fit,
        results=results,
    )
    if args.strict:
        result["sections"] = summary(results)
    create = gzip.open if args.output.suffix == ".gz" else open
    with create(args.output, "xt", encoding="utf-8") as f:
        f.write(json.dumps(result, allow_nan=False, separators=(",", ":")) + "\n")
    if args.strict:
        # Preserve individual ticks for inspection even if a fit fails.
        require_fit(result["sections"], len(results))
        if (args.shot, args.who) == ("21", "Bob") and not args.original_fit:
            if flags := lantern_review(results):
                raise ValueError(("Check the left lantern sleeve", flags[:6]))
        if args.shirt and any(v["uncovered"] for row in results for v in row["shirt"].values()):
            raise ValueError("A shirt triangle sticks out at the side seam")


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("output", type=Path, help="JSON, optionally ending in .gz")
    parser.add_argument("shot")
    parser.add_argument("who")
    parser.add_argument("--ticks", type=int, nargs="+")
    parser.add_argument("--original-fit", action="store_true")
    parser.add_argument(
        "--before-cake-tuck",
        action="store_true",
        help="Compare the right shirt front at the birthday table",
    )
    parser.add_argument(
        "--before-board-tuck",
        action="store_true",
        help="Compare the original left shirt seam in the revised turn",
    )
    parser.add_argument(
        "--shirt", action="store_true", help="Check Senior's shirt against the jacket"
    )
    parser.add_argument(
        "--edit-clock", action="store_true", help="Sample the frames shown in the film"
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Require skin and two clean layers on both arms at every selected tick",
    )
    inspect(parser.parse_args(sys.argv[sys.argv.index("--") + 1 :]))
