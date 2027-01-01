"""Test both hands, ten nails and the articulated gripper against each card.

Use Blender, the film's motion files and the same geometry constructors as
the film. The control keeps the corrected index bend but omits the new
paper grip. Use the printed surfaces and the ID clip as well as the stock.
"""

from pathlib import Path
import argparse, json, sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sweep_stage
import sweep_stationery as fit


def geometry(root):
    import bpy
    from joints import point

    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    stock = []
    for child in root.children:
        if child.type not in {"MESH", "FONT", "CURVE"} or child.hide_render:
            continue
        ob = child.evaluated_get(graph)
        data = ob.to_mesh()
        try:
            xyz = np.empty((len(data.vertices), 3), "f")
            data.vertices.foreach_get("co", xyz.ravel())
            faces = np.empty((len(data.loop_triangles), 3), "i")
            data.loop_triangles.foreach_get("vertices", faces.ravel())
            if not len(faces):
                raise ValueError((child.name, "Missing triangles"))
            stock.append((point(np.asarray(ob.matrix_world), xyz), faces))
        finally:
            ob.to_mesh_clear()
    if len(stock) < 2:
        raise ValueError("Include the lettering")
    return stock


def vertices_to_surface(xyz, obstacle):
    return round(1000.0 * min(obstacle.find_nearest(v)[3] for v in xyz), 4)


def run(work, shot, original):
    from contextlib import nullcontext
    from unittest.mock import patch
    import bpy
    from sweep_audit import takes
    from sweep_fives import as_hands
    from sweep_contact import mesh, tree, sample_groups, span, apart
    from joints import point
    from companion import request_card, handoff, task_grip, closing, Lantern
    from launch import badge_path, badge_height, pass_card

    t = next(q for q in takes(work, shot) if q.who == "Lead")
    with patch.object(fit, "fit", lambda t: None) if original else nullcontext():
        sweep_stage.prepare(t, work)
    t.audit()
    if shot == "07":
        _, prop, pin = handoff(t)
    else:
        prop = badge_path(t)
        if not np.array_equal(t.badge[:34], prop[:34]):
            raise ValueError("The pass must follow the gait before it slips free")
    rows = []
    skin = []
    stock = []
    fingers = []
    pincer = []

    def pose(i, actor, graph):
        u = (i - 1) / (t.F - 1.0)
        sz = 1.0 if shot == "07" else badge_height(u, not original)
        if sz < 0.002:
            return
        if not stock:
            if shot == "07":
                lamp = Lantern(bpy.context.scene)
                _, _, _, joint, pads = lamp.arms[-1]
                (coupler,) = [ob for ob in joint.children if ob.name.startswith("Coupler")]
                # Cache the three rigid pieces in the gripper's local frame.
                bpy.context.view_layer.update()
                graph = bpy.context.evaluated_depsgraph_get()
                pincer.extend(mesh(ob, graph, np.eye(4)) for ob in [coupler, *pads])
            stock.extend(geometry(request_card() if shot == "07" else pass_card()))
            graph = bpy.context.evaluated_depsgraph_get()
            for tag in (".R", ".L"):
                skin.append(actor.surfaces["Arm" + tag])
                skin.extend(
                    ob
                    for ob in actor.rig.children
                    if ob.type == "MESH"
                    and not ob.hide_render
                    and ob.name.startswith("Nail Finger.")
                    and ".3" + tag in ob.name
                )
            if len(skin) != 12:
                raise ValueError("Check both arms and ten nails")
            fingers.extend(sample_groups(skin[0], skin[0].evaluated_get(graph).data, ".R"))
        paper = [(q * [1.0, 1.0, sz], f) for q, f in stock]
        view = tree(paper)
        bounds = span(np.vstack([q for q, f in paper]))
        inv = np.linalg.inv(prop[i - 1])
        hits = {}
        pads = []
        keep = []
        for ob in skin:
            q, faces = mesh(ob, graph, inv)
            if pincer:
                keep.append((ob.name, q, faces, span(q)))
            if ob == skin[0] and fit.HOLD[shot][0] <= i <= fit.HOLD[shot][1]:
                for ids in fingers[:2]:
                    pads.append(vertices_to_surface(q[ids], view))
            if apart(span(q), bounds):
                continue
            count = len(view.overlap(tree([(q, faces)])))
            if count:
                hits[ob.name] = count
        claw = []
        if pincer:
            for k, (v, f) in enumerate(pincer):
                dy = closing(k - 1, task_grip(t, u)) if k else 0.0
                p = point(inv @ pin[i - 1], v + [0.0, dy, 0.0])
                metal = tree([(p, f)])
                count = len(view.overlap(metal))
                for name, q, faces, box in keep:
                    if apart(box, span(p)):
                        continue
                    touches = len(metal.overlap(tree([(q, faces)])))
                    if touches:
                        hits[f"gripper.{k} / {name}"] = touches
                if count:
                    hits[("joint", "padA", "padB")[k]] = count
                if i >= 53:
                    claw.append(vertices_to_surface(p, view))
        rows.append([i, hits, pads, claw])
        if i in (1, 10, 24, 33, 41, 51, 55, 66, 77, 109) or (hits and not original):
            print("PAPER", shot, "before" if original else "after", *rows[-1], flush=True)

    hands = as_hands(t, both=pose)
    return dict(stock_triangles=sum(len(f) for v, f in stock), hands=hands, rows=rows)


def validate(shot, pair):
    """Check the tested surfaces independently of palm self-intersections."""
    from score import LENGTH

    start, stop = fit.HOLD[shot]
    if set(pair) != {"control", "current"}:
        raise ValueError("Need both grips")
    if (
        pair["current"]["stock_triangles"] != pair["control"]["stock_triangles"]
        or pair["current"]["stock_triangles"] < 500
    ):
        raise ValueError("Same finished prop required")
    for name, record in pair.items():
        rows = record["rows"]
        if [r[0] for r in rows] != list(range(1, fit.VISIBLE[shot] + 1)):
            raise ValueError((shot, "Missing a pose"))
        if record["hands"] != dict(frames=LENGTH[shot], intersections=[]):
            raise ValueError((shot, "Check both hands against themselves first"))
        for i, hits, pads, claw in rows:
            held = start <= i <= stop
            closed = shot == "07" and i >= 53
            if (
                len(pads) != (2 if held else 0)
                or len(claw) != (3 if closed else 0)
                or not all(0 <= v < 100 for v in pads + claw)
                or not isinstance(hits, dict)
                or not all(type(v) == int and v > 0 for v in hits.values())
            ):
                raise ValueError((shot, i, "Invalid prop check"))
            if name == "current":
                if hits or any(not 0.15 < v < 0.95 for v in pads):
                    raise ValueError((shot, i, "Check paper, nail and fingertip"))
                if closed and not (1.0 < claw[0] < 3.0 and all(0.15 < v < 0.65 for v in claw[1:])):
                    raise ValueError((shot, i, "Seat both tips and clear the knuckle"))
    before = pair["control"]["rows"]

    def ticks(prefix):
        return [i for i, hits, _, _ in before if any(k.startswith(prefix) for k in hits)]

    hand = ticks("Arm.")
    nail = ticks("Nail ")
    tool = ticks(("joint", "padA", "padB"))
    anchor = 51 if shot == "07" else 10
    if anchor not in hand or anchor not in nail or (shot == "07") != (anchor in tool):
        raise ValueError("Cannot reproduce the old intersections")
    return len(hand), len(nail), len(tool)


def require(takes, report, rig):
    if set(report) != set(fit.HOLD):
        raise ValueError("Test both users of the pinch")
    summary = {}
    for shot, pair in report.items():
        summary[shot] = validate(shot, pair)
        take = takes[shot]
        fit.require_settings(shot, take["settings"])
        data = rig[shot]["actors"]["Lead"]["stationery"]
        if (
            data["revision"] != fit.REVISION
            or data["wrist_mm"] != 0
            or data["mount_unchanged"] is not True
            or data["last"] != fit.LAST[shot]
            or data["hold"] != list(fit.HOLD[shot])
            or len(data["pad_travel_mm"]) != 5
            or not all(0 < v < 60 for v in data["pad_travel_mm"])
        ):
            raise ValueError("Check the hand edit independently of shoulder tuning")
    return (
        f"第 07、17 鏡原先分別有 {summary['07'][0]}、{summary['17'][0]} 格手部皮膚穿卡，"
        f"指甲分別有 {summary['07'][1]}、{summary['17'][1]} 格。"
        f"改後用兩手和十片指甲逐格對照[任務卡與識別證](kanpai-sweep-stationery.json)，"
        f"含燈籠夾爪及識別證的金屬夾，共 {sum(fit.VISIBLE.values())} 個持卡或放手姿勢，沒有測到交叉。"
    )


if __name__ == "__main__":
    from sequence import compact_pages

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("work", type=Path)
    cli.add_argument("out", type=Path)
    cli.add_argument("shots", choices=sorted(fit.HOLD), nargs="+")
    args = cli.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    compact_pages(14)
    doc = {}
    for shot in args.shots:
        doc[shot] = dict(current=run(args.work, shot, False), control=run(args.work, shot, True))
    for key, value in doc.items():
        print("CLEAN", key, validate(key, value), flush=True)
    args.out.write_text(json.dumps(doc, indent=1, allow_nan=False) + "\n")
