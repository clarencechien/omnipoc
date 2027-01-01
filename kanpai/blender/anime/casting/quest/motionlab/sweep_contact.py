"""Check the moving hand against the actual counter props and the medical report.

Run in the same Blender version as sweep_render.py, once for each shot:
-P sweep_contact.py -- WORK SHOT OUTPUT [--ticks 10 42 70]. Subsets are
diagnostic only. Triangle intersections and sampled clearances are separate.
"""

from pathlib import Path
import argparse, json, sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_tankard import sample_groups, distances
from score import LENGTH

CAST = {
    "05": ("Host", ".R", "lever"),
    "08": ("Host", ".L", "towel"),
    "15": ("Senior", ".L", "report"),
    "25": ("Lead", ".R", "root"),
}
SAMPLES = 96


def pieces(shot):
    from sweep_prop_grip import EBONY, BRASS, CERAMIC, CHROME

    if shot == "05":
        return sorted([EBONY, BRASS, CERAMIC, CHROME])
    if shot == "08":
        return ["Folded tenugui"]
    if shot == "15":
        return [
            "Panel | clinical report | " + name
            for name in ("Line", "Measured", "Report ink", "Report paper", "Review")
        ]
    if shot == "25":
        return [
            "Porcelain flask | " + name
            for name in ("Arita white", "Cobalt glaze", "Lampblack and gold", "Seals")
        ]
    raise ValueError("Unknown object")


def span(v):
    return v.min(axis=0), v.max(axis=0)


def apart(a, b):
    return np.any(a[1] < b[0]) or np.any(b[1] < a[0])


def position(ob, graph, inverse):
    return inverse @ np.asarray(ob.evaluated_get(graph).matrix_world)


def parts(parent):
    return [ob for ob in parent.children_recursive if ob.type == "MESH" and not ob.hide_render]


def mesh(ob, graph, inverse, coords=None):
    from inspect_hands import Triangles
    from joints import point

    item = Triangles()
    v = item.read(ob, graph)
    if coords is not None:
        if len(v) != len(coords):
            raise ValueError("Prop subdivision changed")
        v = coords
    return point(position(ob, graph, inverse), v), np.asarray(item.polys)


def tree(pieces):
    from mathutils.bvhtree import BVHTree

    vertices = []
    faces = []
    offset = 0
    for v, f in pieces:
        vertices.append(v)
        faces.append(f + offset)
        offset += len(v)
    return BVHTree.FromPolygons(
        np.vstack(vertices).tolist(), np.vstack(faces).tolist(), all_triangles=True
    )


def nearby(shot, q, digits, prop):
    # Shortlist candidate pad vertices by their position in the prop's
    # reference frame. Measure to the full triangulation, not a cylinder.
    if shot == "08":
        metric = q[:, 2]
    elif shot == "15":
        metric = np.hypot(np.minimum(q[:, 0] + 0.126, 0), q[:, 1])
    else:
        metric = np.linalg.norm(q[:, :2], axis=1)
    return [
        1000
        * min(
            prop.find_nearest(v)[-1]
            for v in q[idx[np.argpartition(metric[idx], SAMPLES - 1)[:SAMPLES]]]
        )
        for idx in digits
    ]


def orders(stage, graph, inverse, hand, towel, frame):
    """Reject on disjoint boxes only. Narrow phase uses meshes at this tick."""
    from joints import point

    pairs = 0
    hits = []
    for root, *_ in stage.mugs:
        for ob in parts(root):
            if ob.hide_render:
                continue
            box = span(point(position(ob, graph, inverse), np.asarray(ob.bound_box)))
            solid = None
            for label, (data, bounds) in (("wrist", hand), ("cotton", towel)):
                pairs += 1
                if apart(box, bounds):
                    continue
                if solid is None:
                    solid = tree([mesh(ob, graph, inverse)])
                if data.overlap(solid):
                    hits.append([frame, label, ob.name])
    return pairs, hits


def frame_range(shot, ticks):
    # A report stores the first and last tick plus the count. Keep those
    # sufficient to prove coverage even when the CLI receives --ticks.
    ticks = tuple(ticks)
    if (
        not ticks
        or ticks[0] < 1
        or ticks[-1] > LENGTH[shot]
        or any(b <= a for a, b in zip(ticks, ticks[1:]))
    ):
        raise ValueError("Inspect unique, increasing frames within the shot")
    return ticks


def verify(work, shot, ticks):
    import bpy
    from sweep_render import build
    from sweep_probe import cast_of, desks
    from sequence import compact_pages

    ticks = frame_range(shot, ticks)
    compact_pages(14)
    stage = build(work, shot)
    desks(stage, None)
    who, tag, name = CAST[shot]
    arm = cast_of(stage)[who].surfaces["Arm" + tag]
    others = {}
    crossed = {}
    if shot == "15":
        # The other three hands may move independently of the pinch. The
        # patient's pointing finger and the doctor's upward palm approach
        # opposite sides of the chart during the reverse and the insert.
        others = {
            name + s: actor.surfaces["Arm" + s]
            for name, actor in cast_of(stage).items()
            for s in (".L", ".R")
            if (name, s) != (who, tag)
        }
        if set(others) != {"Senior.R", "Lead.L", "Lead.R"}:
            raise ValueError("Check both actors and all unoccupied hands")
        crossed = {k: [] for k in others}
    for limb in [arm, *others.values()]:
        for mod in limb.modifiers:
            if mod.type == "SUBSURF" and mod.render_levels != mod.levels:
                mod.levels = mod.render_levels
    parent = stage.drivers[0][0] if shot == "15" else getattr(stage, name)
    rigid = parts(parent)
    if not rigid:
        raise ValueError("Missing held object")
    history = []
    base_hits = []
    hits = []
    crosses = []
    knuckles = []
    glasses = 0
    wood = []
    shape = None
    stock = None
    poses = {}
    for tick in ticks:
        stage.goto(tick, (tick - 1) / (LENGTH[shot] - 1))
        graph = bpy.context.evaluated_depsgraph_get()
        inv = np.linalg.inv(np.asarray(parent.evaluated_get(graph).matrix_world))
        if shape is None:
            digits = sample_groups(arm, arm.evaluated_get(graph).data, tag)
            poses = {ob.name: position(ob, graph, inv) for ob in rigid}
            if shot == "05":
                stock = tree([mesh(ob, graph, inv, stage.original_valve[ob.name]) for ob in rigid])
            if shot == "08":
                (initial,) = [
                    o for o in parent.children if o.name.startswith("Tenugui | Ivory towel")
                ]
                stock = tree([mesh(initial, graph, inv)])
        if any(
            ob.hide_render or not np.allclose(position(ob, graph, inv), poses[ob.name], atol=2.0e-6)
            for ob in rigid
        ):
            raise ValueError("Check prop visibility and motion relative to its pivot")
        if shape is None or shot == "08":
            bits = [mesh(ob, graph, inv) for ob in rigid]
            shape = tree(bits)
        for key, limb in others.items():
            if pairs := tree([mesh(limb, graph, inv)]).overlap(shape):
                crossed[key].append([tick, len(pairs)])
        q, f = mesh(arm, graph, inv)
        hand = tree([(q, f)])
        if stock is not None and hand.overlap(stock):
            base_hits.append(tick)
        if pairs := hand.overlap(shape):
            hits.append([tick, len(pairs)])
        # Exclude joints within the same digit. Any pair of distinct
        # fingers sharing space needs a separate look at the pose.
        ids = np.zeros(len(q), dtype=int)
        for j, group in enumerate(digits):
            ids[group] = j + 1
        owner = ids[f].max(1)
        clash = {
            tuple(sorted((int(owner[a]), int(owner[b]))))
            for a, b in hand.overlap(hand)
            if owner[a] and owner[b] and owner[a] != owner[b]
        }
        if clash:
            knuckles.append([tick, sorted(clash)])
        if shot == "08":
            cloth = bits[0][0]
            if stage.pressed_tick != tick or shape.overlap(shape):
                crosses.append(tick)
            wood.append(float(1000 * cloth[:, 2].min()))
            tested, clipped = orders(stage, graph, inv, (hand, span(q)), (shape, span(cloth)), tick)
            glasses += tested
            crosses += clipped
        row = nearby(shot, q, digits, shape)
        history.append(row)
        if tick % 25 == 0 or len(ticks) < 17 or len(hits) in (1, 2) and hits[-1][0] == tick:
            print(
                "PROBE",
                shot,
                tick,
                np.round(row, 3).tolist(),
                "hits",
                len(hits),
                len(crosses),
                len(knuckles),
                flush=True,
            )
    record = dict(
        shot=shot,
        actor=who,
        side=tag,
        ticks=[ticks[0], ticks[-1]],
        checked=len(ticks),
        parts=sorted(poses),
        samples=SAMPLES,
        before_intersections=len(base_hits) if stock is not None else None,
        intersects=hits,
        digit_pairs=knuckles,
        upper_mm=distances(history),
        largest_nearest_mm=round(float(np.min(history, axis=1).max()), 4),
    )
    if shot == "08":
        record.update(orders=glasses, cotton_or_glass=crosses, wood_mm=round(min(wood), 4))
    if others:
        record.update(other_hands=crossed)
    print("TOUCH", shot, str(record)[:1100], flush=True)
    stage.close()
    return record


def check(shot, report):
    who, tag, _ = CAST[shot]
    n = LENGTH[shot]
    layers = report["parts"]
    if (
        (report["shot"], report["actor"], report["side"]) != (shot, who, tag)
        or report["ticks"] != [1, n]
        or report["checked"] != n
        or report["samples"] != SAMPLES
        or layers != pieces(shot)
        or report["intersects"]
        or report["digit_pairs"]
    ):
        raise ValueError((shot, "Incomplete finger or object clearance"))
    if shot == "15" and report.get("other_hands") != {"Senior.R": [], "Lead.L": [], "Lead.R": []}:
        raise ValueError("Check the other three hands against the paper")
    if shot in ("05", "08"):
        if report["before_intersections"] != n:
            raise ValueError((shot, "Compare against the original object"))
    elif report["before_intersections"] is not None:
        raise ValueError("Unexpected comparison")
    mm = np.asarray(report["upper_mm"], float)
    nearest = report["largest_nearest_mm"]
    if (
        mm.shape != (5, 3)
        or not np.isfinite(mm).all()
        or (mm <= 0).any()
        or (np.diff(mm, axis=1) < 0).any()
        or not mm[:, 0].min() <= nearest <= mm[:, 2].min()
    ):
        raise ValueError("Check sampled pad distances")
    if shot == "05" and nearest > 1.75:
        raise ValueError("Check the tap stem inside the grip")
    if shot == "25" and max(mm[0, 2], mm[2, 2]) > 0.8:
        raise ValueError("Inspect thumb and middle finger against the flask neck")
    if shot == "15" and (mm[:2, 2] > 0.8).any():
        raise ValueError("Both sides must still pinch the report")
    if shot == "08" and (
        report["cotton_or_glass"] or report["orders"] != 14640 or not 0 < report["wood_mm"] < 0.5
    ):
        raise ValueError("Towel crossed itself, a glass, or the counter")
    if shot == "08" and nearest > 1.25:
        raise ValueError("Check the towel is still supported under the fingers")
    return n


def require(takes, reports, rig):
    import sweep_prop_grip

    if set(reports) != set(CAST):
        raise ValueError("Missing prop inspection")
    total = 0
    for shot, row in reports.items():
        total += check(shot, row)
        who, tag, _ = CAST[shot]
        take = takes[shot]
        if not take["settings"] or take["count"] != LENGTH[shot]:
            raise ValueError("Incomplete interaction")
        for profile in take["settings"]:
            sweep_prop_grip.require_settings(shot, profile)
        if (shot, who) in sweep_prop_grip.POSES:
            fit = rig[shot]["actors"][who]["prop_fitting"]
            if (
                fit["side"] != tag
                or fit["ticks"] != LENGTH[shot]
                or not 0 <= fit["wrist_shift_mm"] <= 0.0001
                or set(fit["pad_shift_mm"]) != {str(f) for f in sweep_prop_grip.POSES[shot, who][1]}
                or not all(0 < d <= 8 for d in fit["pad_shift_mm"].values())
            ):
                raise ValueError("Check shoulder anchor and finger pose")
            if shot == "25":
                if "middle" not in fit:
                    raise ValueError("Missing middle finger solve")
                sweep_prop_grip.check_wrap(fit["middle"])
            if shot == "25" and not np.isclose(
                fit["spout_shift_mm"], np.linalg.norm(sweep_prop_grip.SEAT_MM), atol=0.001, rtol=0.0
            ):
                raise ValueError("The liquid must follow the shifted rim")
    links = "、".join(f"[{shot}](kanpai-sweep-contact-{shot}.json)" for shot in sorted(CAST))
    return (
        f"第 {links} 鏡共查 {total:,} 格。店長拉酒栓、擦吧檯，醫師遞報告，主角倒酒。"
        "操作道具的手和前臂都沒有與道具表面相交。手指距離是取樣上界，沒有量指腹壓力。"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("shot", choices=CAST)
    parser.add_argument("output", type=Path)
    parser.add_argument("--ticks", nargs="+", type=int)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    record = verify(args.work, args.shot, args.ticks or range(1, LENGTH[args.shot] + 1))
    with args.output.open("x") as f:
        json.dump(record, f, indent=2, allow_nan=False)
        f.write("\n")
