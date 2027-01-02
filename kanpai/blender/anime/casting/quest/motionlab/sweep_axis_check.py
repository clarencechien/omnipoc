"""Measure the deformed arm against the rig, lining and outside fabric.

Run in Blender with -- WORK OUTPUT 10:Junior. The sparse control and
the redressed character use the same action, time, seat and camera cut.
Only the current fitting is examined at every frame.
"""

import argparse, json, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = list(map(str, (HERE, HERE.parent, HERE.parents[1], HERE.parents[1] / "study")))
import sweep_axis as axis
from score import LENGTH


def anchors(k):
    extra = {"10": [35, 62, 67, 74, 135, 181], "09": [67], "27": [40, 41, 108, 109]}
    return sorted(
        set(range(1, LENGTH[k] + 1, max(1, LENGTH[k] // 10))) | set(extra.get(k, [])) | {LENGTH[k]}
    )


def above(obj, limb, graph):
    """Distinguish the fingers from the upper arm in the same mesh."""
    mesh = obj.evaluated_get(graph).data
    arc = np.empty(len(mesh.vertices), "f")
    mesh.attributes["cut_height"].data.foreach_get("value", arc)
    tree, faces = limb.tree(), limb.tri.polys
    hits = []
    for i, j in tree.overlap(tree):
        if i < j and set(faces[i]).isdisjoint(faces[j]):
            levels = arc[faces[[i, j]]]
            hits.append([round(float(np.min(levels)), 3), round(float(np.max(levels)), 3)])
    return hits


def arm_layers(group, graph):
    from inspect_fives import Surface

    limb = Surface(*group["Arm"], graph)
    contacts = []
    for label in ("Set sleeve", "lining"):
        overlap = limb.overlaps(Surface(*group[label], graph))
        if overlap:
            contacts.append([label, overlap])
    return above(group["Arm"][0], limb, graph), contacts


def scan(work, k, who, ticks, fitted):
    import bpy
    import sweep_audit as audit, sweep_stage as stage
    import sweep_sections as sections
    from sweep_nearby import arm_surfaces
    from sweep_probe import arm_grain, prepare

    t = next(t for t in audit.takes(work, k) if t.who == who)
    if t.F != LENGTH[k]:
        raise ValueError((k, "Use the delivery clock for this scene"))
    with stage.fitting(k), axis.fitting(k if fitted else None):
        actor = prepare(t, work)
    if fitted:
        # Standalone fitting uses the same post-simulation checks as a take.
        axis.confirm_actor(k, who, actor)
    pair = arm_grain(actor)
    lining = sections.linings(actor, pair)
    groups = {tag: arm_surfaces(actor, tag) for tag in axis.SIDES}
    scene = bpy.context.scene
    # The cast's torso and both cloth sheets must remain available to the
    # geometry nodes. Do not simplify the sleeve or reuse yesterday's BVH.
    rows = []
    here = set(anchors(k))
    for i in ticks:
        scene.frame_set(i)
        graph = bpy.context.evaluated_depsgraph_get()
        item = {}
        for tag in axis.SIDES:
            arm, shell = pair[tag]
            read = axis.read(actor, arm, tag, graph)
            height, shift, count = axis.peak(read)
            note = dict(station=height, peak_mm=shift, beyond=count, at30=read[2][1])
            if fitted:
                note["self"], note["fabric"] = arm_layers(groups[tag], graph)
                note["layers"] = list(sections.sections(arm, shell, graph, lining[tag]))
                if note["self"] or note["fabric"]:
                    print("REVIEW", k, who, i, tag, note["self"][:2], note["fabric"], flush=True)
            item[tag] = note
        if i in here or i % 30 == 0:
            print(
                "CHECK",
                k,
                who,
                int(fitted),
                i,
                *(item[s]["peak_mm"] for s in axis.SIDES),
                flush=True,
            )
        rows.append((i, item))
    return rows


def describe(rows, tag, fitted):
    side = [(i, r[tag]) for i, r in rows]
    worst = max(side, key=lambda q: q[1]["peak_mm"])
    entry = dict(
        frames=len(rows),
        rings=len(rows) * len(axis.STATIONS),
        max_offset_mm=worst[1]["peak_mm"],
        station=worst[1]["station"],
        frame=worst[0],
        beyond=sum(m["beyond"] for _, m in side),
        matched=[[i, m["at30"], m["peak_mm"]] for i, m in side],
    )
    if fitted:
        entry["self"] = [[i, hits] for i, r in side if (hits := r["self"])]
        entry["fabric"] = [[i, hits] for i, r in side if (hits := r["fabric"])]
    return entry


def summarize(k, who, control, final):
    from sweep_sections import summary

    ticks = anchors(k)
    if [i for i, _ in control] != ticks or [i for i, _ in final] != list(range(1, LENGTH[k] + 1)):
        raise ValueError("Missing or repeated control or production tick")
    readings = [
        dict(
            tick=i,
            arms={s: r[s]["layers"] for s in axis.SIDES},
        )
        for i, r in final
    ]
    layers = summary(readings, camera=False)
    result = dict(shot=k, actor=who, profile=axis.profile(k), arms={})
    for s in axis.SIDES:
        current = describe(final, s, True)
        current["matched"] = [v for v in current["matched"] if v[0] in ticks]
        # These are radial samples. Real camera visibility is measured in sweep_render.
        current["layers"] = {k: layers[s][k] for k in ("lining", "outer")}
        result["arms"][s] = dict(control=describe(control, s, False), fitted=current)
    return result


def high_five(work, *, control=False, probe=None):
    """The correct leading pose can hide a fold on the person beside him."""
    import bpy
    import sweep_rally as rally, sweep_stage as stage
    from sweep_audit import takes
    from sweep_probe import arm_grain, prepare
    from sweep_nearby import arm_surfaces

    t = next(t for t in takes(work, "20") if t.who == "Junior")
    with stage.performance("20") if not control else stage.performance(None):
        actor = prepare(t, work)
    arm_grain(actor)
    scene = bpy.context.scene
    if not control:
        rally.guest(actor)
    ticks = probe or ([85, 97, 109, 121] if control else list(range(1, rally.N + 1)))
    groups = {tag: arm_surfaces(actor, tag) for tag in axis.SIDES}
    seen = []
    for i in ticks:
        scene.frame_set(i)
        graph = bpy.context.evaluated_depsgraph_get()
        for tag, group in groups.items():
            body, fabric = arm_layers(group, graph)
            if body or fabric:
                item = [
                    i,
                    tag,
                    len(body),
                    [min(q[0] for q in body), max(q[1] for q in body)] if body else [],
                    fabric,
                ]
                seen.append(item)
                print("REVIEW", int(control), *item, flush=True)
        if i % 20 == 0:
            print("RECOIL", i, len(seen), flush=True)
    return dict(ticks=ticks, hits=seen)


def recoil(work, probe):
    import sweep_rally

    return dict(
        shot="20",
        actor="Junior",
        elbows=sweep_rally.GUEST_FOLDS,
        sample=high_five(work, control=True),
        checked=high_five(work, probe=probe),
    )


def check_arm(k, name, tag, x):
    from sweep_sections import RAYS, STATIONS

    if set(x) != {"control", "fitted"}:
        raise ValueError((k, name, tag, "Need the original pose and the redressed pose"))
    old, current = x["control"], x["fitted"]
    ticks = anchors(k)
    for group, count in [(old, len(ticks)), (current, LENGTH[k])]:
        matches = group["matched"]
        if (
            group["frames"] != count
            or group["rings"] != count * len(axis.STATIONS)
            or not 1 <= group["frame"] <= LENGTH[k]
            or group["station"] not in axis.STATIONS
            or not np.isfinite(group["max_offset_mm"])
            or not 0 <= group["max_offset_mm"]
            or [p[0] for p in matches] != ticks
            or any(not 0 <= at30 <= top <= group["max_offset_mm"] for _, at30, top in matches)
            or group["beyond"] < 0
            or group["beyond"] > group["rings"]
        ):
            raise ValueError((k, name, tag, "Wrong upper arm data or times"))
    if (
        old["max_offset_mm"] != max(r[2] for r in old["matched"])
        or current["beyond"]
        or current["max_offset_mm"] >= 22.0
        or current["self"]
        or current["fabric"]
    ):
        raise ValueError(
            (
                k,
                name,
                tag,
                "Check peak shift and triangle contacts",
                current["self"][:2],
                current["fabric"][:2],
            )
        )
    if set(current["layers"]) != {"lining", "outer"}:
        raise ValueError((k, name, tag, "Need the lining and outer sleeve"))
    for layer, checks in current["layers"].items():
        gap, tick, station = checks["closest_mm_tick_station"]
        if (
            checks["rays"] != LENGTH[k] * RAYS * len(STATIONS)
            or checks["paired"] + checks["fabric_missing"] != checks["rays"]
            or checks["fabric_missing"] < 0
            # This cast has a measured opening of up to five directions.
            # Check the total against the worst ring, not just both sums.
            or not RAYS - 5 <= checks["least_paired"] <= RAYS
            or not (
                RAYS - checks["least_paired"]
                <= checks["fabric_missing"]
                <= (RAYS - checks["least_paired"]) * LENGTH[k] * len(STATIONS)
            )
            or not 1 <= tick <= LENGTH[k]
            or station not in STATIONS
            or checks["skin_missing"]
            or checks["cloth_before_skin"]
            or checks["review"]
            or not 0 <= gap < 190
        ):
            raise ValueError((k, name, tag, layer, "Check sleeve clearance"))
    return current


def require(takes, data):
    import sweep_rally as rally

    wanted = {k + ":" + who for k, names in axis.FITS.items() for who in names}
    if set(data["fits"]) != wanted or data["levels"] != list(axis.STATIONS):
        raise ValueError("Incomplete five-shot upper arm inspection")
    largest = 0.0
    count = 0
    for key, x in data["fits"].items():
        k, who = key.split(":")
        if (
            x["shot"] != k
            or x["actor"] != who
            or set(x["arms"]) != set(axis.SIDES)
            or x["profile"] != axis.profile(k)
        ):
            raise ValueError((key, "Wrong suit or sleeve profile"))
        count += LENGTH[k]
        if takes is not None:
            axis.require(k, takes[k]["settings"])
        for tag, item in x["arms"].items():
            current = check_arm(k, who, tag, item)
            largest = max(largest, current["max_offset_mm"])
            if takes is not None:
                pic = takes[k]["upper_arm"][who + tag]
                if (
                    pic["frames"] != LENGTH[k]
                    or pic["rings"] != current["rings"]
                    or not 1 <= pic["tick"] <= LENGTH[k]
                    or pic["station"] not in axis.STATIONS
                    or not abs(pic["peak_mm"] - current["max_offset_mm"]) < 0.05
                ):
                    raise ValueError((key, tag, "Compare the photographed and measured arms", pic))
    turn = data["recoil"]
    sample = turn["sample"]
    if (
        turn["shot"] != "20"
        or turn["actor"] != "Junior"
        or turn["elbows"] != rally.GUEST_FOLDS
        or turn["checked"] != dict(ticks=list(range(1, LENGTH["20"] + 1)), hits=[])
        or sample["ticks"] != [85, 97, 109, 121]
        or not sample["hits"]
        or {s for _, s, *_ in sample["hits"]} != set(axis.SIDES)
        or any(
            i not in sample["ticks"] or n < 1 or not 0.85 < min(depth) <= max(depth) < 1.2 or cloth
            for i, s, n, depth, cloth in sample["hits"]
        )
    ):
        raise ValueError("Check both elbows after the high five")
    if takes is not None and (
        not takes["20"]["settings"]
        or any(cfg.get("rally_elbows") != rally.GUEST_FOLDS for cfg in takes["20"]["settings"])
    ):
        raise ValueError("Check the retreat after the hand slap")
    return (
        f"**上臂與骨頭**　[第 09、10、26、27、29a 鏡逐格紀錄](kanpai-sweep-axis.json)共 {count:,} 個角色影格。"
        f"每格每側取 {len(axis.STATIONS)} 個截面，中心到肩肘軸線最遠 {largest:.2f} 毫米。"
        "另查第 20 鏡後輩擊掌收手時的兩肘。"
        "可對照[袖窿露出裡布的試衣圖](kanpai-sweep-armhole.jpg)。"
    )


def assemble(records):
    items = {r["shot"] + ":" + r["actor"]: r for r in records}
    if len(items) != len(records) or "20:Junior" not in items:
        raise ValueError("Missing or repeated actor report")
    result = dict(
        levels=list(axis.STATIONS),
        units="World millimetres. Matched rows give tick, distance at 30%, and largest distance that tick. Control is sampled. Fitted is measured at every production tick. Beyond counts centres farther from the bone than the farthest sampled point is from that centre. Missing fabric rays at the open armhole are reported separately.",
        recoil=items.pop("20:Junior"),
        fits=items,
    )
    require(None, result)
    return result


def main(args):
    if args[:1] == ["--assemble"]:
        if len(args) != 10:
            raise ValueError("Use --assemble OUTPUT and all eight actor records")
        data = assemble([json.loads(Path(n).read_bytes()) for n in args[2:]])
        print(require(None, data))
        with Path(args[1]).open("x", encoding="utf8") as f:
            json.dump(data, f, allow_nan=False, separators=(",", ":"))
            f.write("\n")
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("actor")
    parser.add_argument("--probe", nargs="+", type=int)
    a = parser.parse_args(args)
    k, who = a.actor.split(":")
    if (k, who) == ("20", "Junior"):
        data = recoil(a.work, a.probe)
        print("AFTER", len(data["checked"]["hits"]), flush=True)
        with a.output.open("x", encoding="utf8") as f:
            json.dump(data, f, allow_nan=False, separators=(",", ":"))
            f.write("\n")
        return
    if k not in axis.FITS or who not in axis.FITS[k]:
        raise ValueError(a.actor)
    if k == "27":
        import applause

        applause.install()
    if a.probe:
        results = scan(a.work, k, who, sorted(set(a.probe)), True)
        for i, r in results:
            print(
                "OBSERVED",
                i,
                [(s, v["at30"], v["peak_mm"], v["self"][:1], v["fabric"]) for s, v in r.items()],
                flush=True,
            )
        return
    control = scan(a.work, k, who, anchors(k), False)
    final = scan(a.work, k, who, range(1, LENGTH[k] + 1), True)
    data = summarize(k, who, control, final)
    with a.output.open("x", encoding="utf8") as handle:
        json.dump(data, handle, allow_nan=False, separators=(",", ":"))
        handle.write("\n")
    for s, v in data["arms"].items():
        q = v["fitted"]
        print(
            "UPPER ARM",
            k,
            who,
            s,
            v["control"]["max_offset_mm"],
            q["max_offset_mm"],
            q["beyond"],
            len(q["self"]),
            len(q["fabric"]),
            [m["cloth_before_skin"] for m in q["layers"].values()],
            flush=True,
        )


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:])
