"""Check the idle arm during the welcoming wave against the actual lap and table props."""

import sys, json, argparse
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sweep_stage, sweep_greeting
from joints import point
from score import LENGTH

SENSE = {"Bob": ".L", "Pony": ".R", "Junior": ".L", "Senior": ".R"}
LAP = {"Bob": "Eight gore skirt", "Pony": "Trouser fronts"}


def glasses(mugs):
    import bpy, dining
    from inspect_scarf import surfaces
    from inspect_fives import Surface

    meshes = {}
    for i, (x, y, a) in enumerate(mugs):
        root = dining.pour((x, y, 0.817), a)
        parts = surfaces(
            (str(i) + "/" + o.name, o)
            for o in root.children
            if o.name.startswith(("Tankard", "Rim", "Handle seat"))
        )
        if len(parts) != 7:
            raise ValueError(list(parts))
        meshes.update(parts)
    graph = bpy.context.evaluated_depsgraph_get()
    return {k: Surface(*data, graph) for k, data in meshes.items()}


def analyse(work, who, ticks, *, sections=False, before=False):
    import bpy
    from inspect_fives import Surface
    from sweep_probe import prepare, takes, arm_grain
    from sweep_nearby import arm_surfaces, pose_surfaces
    from sweep_foldcheck import part

    t = next(t for t in takes(work, "03") if t.who == who)
    from unittest.mock import patch
    from contextlib import nullcontext

    with patch.object(sweep_greeting, "act", return_value=None) if before else nullcontext():
        a = prepare(t, work)
    if (
        not before
        and who in sweep_greeting.CAST
        and getattr(t, "greeting", None) != (sweep_greeting.REVISION, SENSE[who])
    ):
        raise ValueError((who, "Missing the free hand"))
    s = bpy.context.scene
    tag = SENSE[who]
    groups = {key: arm_surfaces(a, key) for key in (".L", ".R")}
    bottom = pose_surfaces([("lap", part(a, LAP[who]))]) if who in LAP else {}
    if bottom:
        left = a.surfaces["Arm" + tag]
        q = left.data.attributes.new("at_wrist", "FLOAT", "POINT")
        v = a.art(np.array([w.co for w in left.data.vertices]))[:, 2]
        q.data.foreach_set("value", (v - a.block.wrist[2]).astype("f"))
    if sections:
        import sweep_sections as gauge

        pair = arm_grain(a)
        layers = gauge.linings(a, pair)
    else:
        keep = {v[0] for g in (*groups.values(), bottom) for v in g.values()}
        for obj in a.rig.children:
            if obj.type == "MESH" and obj not in keep:
                obj.hide_set(True)
    from dining import WELCOME_MUGS

    drinks = glasses(WELCOME_MUGS if before else sweep_greeting.MUGS)
    if sections:
        from sweep_probe import surface, clearance, table_tree

        bench, side = surface(t)
        collider = table_tree(bench)
    report = dict(
        who=who,
        shot="03",
        arm=tag,
        objects={k: len(group) for k, group in groups.items()},
        ticks=list(ticks),
        glass_pairs=0,
        opposite_pairs=0,
        lap_pairs=0,
        events=[],
        distances=[],
    )
    samples = []
    inspect_facing = who == "Junior" and not before
    if inspect_facing:
        if getattr(a, "offer_lining", None) != sweep_greeting.FACING:
            raise ValueError("Check the left upper arm")
        report["facing"] = []
    if who in LAP:
        sweep_greeting.check_fingers(who, t.rest_fingers)
        report["fingers"] = t.rest_fingers
        report["layers"] = {".L": [], ".R": []}

    def test(x, y, v, w, key):
        hits = v.overlaps(w)
        report[key] += 1
        if hits:
            report["events"].append([i, x, y, hits])

    print("GREETER", who, report["objects"], flush=True)
    for i in ticks:
        s.frame_set(i)
        graph = bpy.context.evaluated_depsgraph_get()
        if sections:
            samples.append(dict(gauge.frame(a, pair, layers, graph, i), source_time=float(i)))
        if sections:
            intersections = [
                row for row in clearance(a, graph, bench, collider) if row[-1] or row[-2]
            ]
            if intersections:
                raise ValueError((who, i, "Check table", intersections[:2]))
        seat = {k: Surface(*data, graph) for k, data in bottom.items()}
        active = {
            key: {k: Surface(*data, graph) for k, data in group.items()}
            for key, group in groups.items()
        }
        for label, parts in active.items():
            for x, v in parts.items():
                for y, w in drinks.items():
                    test(x + label, y, v, w, "glass_pairs")
                if label == tag:
                    for y, w in seat.items():
                        test(x + label, y, v, w, "lap_pairs")
                    other = ".R" if tag == ".L" else ".L"
                    for y, w in active[other].items():
                        test(x + label, y + other, v, w, "opposite_pairs")
        if inspect_facing:
            left = active[".L"]
            skin, shell, under = (left[k] for k in ("Arm", "Set sleeve", "lining"))
            report["facing"].append(
                [i, under.overlaps(skin), shell.overlaps(skin), under.overlaps(shell)]
            )
        if seat:
            for hand, meshes in active.items():
                skin = meshes["Arm"]
                shell = meshes["Lantern" if who == "Bob" else "Bunched sleeve"]
                inside = meshes["lining"]
                report["layers"][hand].append(
                    [
                        i,
                        skin.self_hits(),
                        skin.overlaps(shell),
                        skin.overlaps(inside),
                        shell.overlaps(inside),
                        inside.self_hits(),
                    ]
                )
            arm = active[tag]["Arm"]
            area = seat["lap"]
            tips = [
                point(t.world[i - 1], t.at("Finger.%s.3" % q + tag, 1)[i - 1]) for q in range(1, 6)
            ]
            mm = lambda p: round(float(area.tree().find_nearest(p)[3]) * 1000.0, 3)
            arm_object = groups[tag]["Arm"][0].evaluated_get(graph)
            attr = arm_object.data.attributes["at_wrist"].data
            lengths = np.empty(len(attr), "f")
            attr.foreach_get("value", lengths)
            pads = arm.vertices[lengths > 22]
            if len(pads) < 300:
                raise ValueError((who, len(pads), lengths.min(), lengths.max()))
            tree = area.tree()
            # Cast from just above the contact to measure the change
            # in height needed to clear a moving fold. A signed height
            # alone cannot certify cloth clearance. Keep the triangle
            # checks against the full forearm, fingers and cuff as well.
            floor = []
            for p in pads + [0.0, 0.0, 0.026]:
                z = tree.ray_cast(p, (0.0, 0.0, -1.0), 0.26)[3]
                if z is not None:
                    floor.append(z)
            report["distances"].append(
                [
                    i,
                    min(mm(p) for p in pads),
                    [mm(p) for p in tips],
                    round(float(min(floor)) * 1000 - 26.0, 3) if floor else None,
                ]
            )
        if i in (1, 12, 26, 33, 41, 50, 58, 72, 81, 93, 102) or len(ticks) < 19:
            print(
                "GUEST",
                who,
                i,
                len(report["events"]),
                report["distances"][-1:] or report["events"][-1:],
                flush=True,
            )
    return report, dict(
        shot="03", actor=who, frames=t.F, samples=len(samples), original_fit=False, results=samples
    )


def validate(record, *, control=False):
    who = record["who"]
    tag = SENSE[who]
    frames = list(range(1, LENGTH["03"] + 1))
    sleeves = {"Bob": (5, 5), "Pony": (5, 5), "Junior": (7, 7), "Senior": (26, 7)}
    counts = dict(zip((".L", ".R"), sleeves[who]))
    if (
        record.get("shot") != "03"
        or record["arm"] != tag
        or record["ticks"] != frames
        or record["objects"] != counts
        or record["glass_pairs"] != sum(counts.values()) * 35 * len(frames)
        or record["opposite_pairs"] != counts[".L"] * counts[".R"] * len(frames)
        or record["lap_pairs"] != (counts[tag] * len(frames) if who in LAP else 0)
    ):
        raise ValueError((who, "Recheck both arms, five tankards and the lap"))
    hits = record["events"]
    if control:
        # The old static tankard is directly in the path of the waving hand.
        if who != "Junior" or not hits or not {1, 19, 102}.issubset({i for i, *_ in hits}):
            raise ValueError("Check the original rear drink on the right wrist")
        for i, arm, ob, n in hits:
            if (
                i not in frames
                or not arm.endswith(".R")
                or not ob.startswith("1/")
                or type(n) != int
                or n <= 0
            ):
                raise ValueError((who, "Unexpected control", i, arm, ob, n))
    elif hits:
        raise ValueError((who, "Recheck first intersection", hits[0]))
    if who == "Junior" and not control:
        if record.get("facing") != [[i, 0, 0, 0] for i in frames]:
            raise ValueError(
                (
                    "Recheck the skin, lining and sleeve",
                    [(i, a, b, c) for i, a, b, c in record.get("facing", []) if a or b or c][:4],
                )
            )
    rows = record["distances"]
    if who not in LAP:
        if rows:
            raise ValueError("Unexpected lap sample")
        return
    sweep_greeting.check_fingers(who, record.get("fingers", {}))
    if record.get("layers") != {d: [[i, 0, 0, 0, 0, 0] for i in frames] for d in (".L", ".R")}:
        raise ValueError(
            (
                who,
                "Inspect the hands and gathered sleeves",
                [
                    (h, row)
                    for h, items in record.get("layers", {}).items()
                    for row in items
                    if any(row[1:])
                ][:5],
            )
        )
    if [r[0] for r in rows] != frames:
        raise ValueError((who, "Check the whole turn"))
    for i, nearest, markers, down in rows:
        if (
            not np.isfinite([nearest, *markers]).all()
            or len(markers) != 5
            or nearest < 0.0
            or min(markers) < 0.0
            or down is None
            or not np.isfinite(down)
            or down <= 0
            or nearest > down + 0.02
        ):
            raise ValueError((who, i, "Check the evaluated hand on the lap"))
        if (who == "Bob" or i >= 36) and nearest > 8.0:
            raise ValueError((who, i, "Unsupported hand"))
    if who == "Pony" and rows[0][1] < 20.0:
        raise ValueError("Keep the palm-up opening before she waves")


def totals(control, cast):
    validate(control, control=True)
    if set(cast) != set(SENSE):
        raise ValueError("Check the four seated guests")
    for who, row in cast.items():
        if row["who"] != who:
            raise ValueError((who, "Wrong seat"))
        validate(row)
    return dict(
        before=sorted({r[0] for r in control["events"]}),
        **{
            key: sum(r[key] for r in cast.values())
            for key in ("glass_pairs", "lap_pairs", "opposite_pairs")
        },
    )


def publish(folder, path):
    def read(name):
        return json.loads((folder / (name + ".json")).read_bytes())

    old = read("before")
    crew = {n: read(n) for n in SENSE}
    report = dict(
        settings=sweep_greeting.profile(),
        control=old,
        cast=crew,
        totals=totals(old, crew),
        layers="Both arms of Bob and Pony: frame, skin self, skin/shell, skin/lining, shell/lining, lining self triangle intersections.",
        facing="Junior left: frame, lining/skin, shell/skin and lining/shell triangle intersections.",
        distances="One-based frame, hand vertex to cloth triangle minimum in mm, five distal bone ends to cloth in mm, vertical clearance of the sampled hand in mm.",
    )
    with path.open("x") as output:
        json.dump(report, output, indent=2, allow_nan=False)
        output.write("\n")
    return report


def require(takes, result):
    if "03" not in takes:
        raise ValueError("Missing wave")
    sweep_greeting.require_settings("03", takes["03"]["settings"])
    stats = totals(result["control"], result["cast"])
    if result.get("settings") != sweep_greeting.profile() or stats != result.get("totals"):
        raise ValueError("Retake does not match the greeting checks")
    return (
        f"第 03 鏡的後輩左袖逐格查過上臂、裡布和外袖。桌邊四人各查 102 格。後輩的右袖與手原先有 {len(stats['before'])} 格碰到杯子。"
        f"兩位女生逐格檢查左右手臂、袖子和裡布。調整後比對五只杯子與左右臂共 {stats['glass_pairs']:,} 對表面，另查前排空手與裙褲 "
        f"{stats['lap_pairs']:,} 對、同一個人左右臂 {stats['opposite_pairs']:,} 對，未檢出相交。"
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("work", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("actor", choices=tuple(SENSE))
    ap.add_argument("--sections", type=Path)
    ap.add_argument("--before", action="store_true")
    params = ap.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if params.before and (params.actor != "Junior" or params.sections):
        ap.error("The control is Junior's original wave, without a new sleeve scan")
    result, scan = analyse(
        params.work,
        params.actor,
        range(1, LENGTH["03"] + 1),
        sections=params.sections is not None,
        before=params.before,
    )
    if params.sections:
        with params.sections.open("x") as f:
            json.dump(scan, f, allow_nan=False)
    with params.output.open("x") as f:
        json.dump(result, f, indent=2, allow_nan=False)
    validate(result, control=params.before)
