"""Stop a curved blouse lining cutting through a bent sleeve.

The two independent cloth solves still play back. Only the lining contact
step is resampled on a strip with stable correspondence to the elbow.
Use the *evaluated* inner layer to measure ease at each arm sample, clipped
by the outer panel after table contact. No camera-dependent displacement.
"""

import numpy as np

CUTS = {
    "11": ("Bob", "Pony"),
    "17": ("Pony",),
    "19": ("Bob", "Pony"),
    "20": ("Bob", "Pony"),
    "27": ("Bob", "Pony"),
    "29a": ("Bob", "Pony"),
}
REVISION = "elbow lining v1"
# Half-open bounds in the native camera raster. Do not shift a sample
# to a clean part of the sleeve if the pose or the camera changes.
MARKS = {96: (1162, 516, 1174, 525), 105: (1170, 523, 1185, 532)}
MEASUREMENTS = ("shell_lining", "lining_skin", "shell_skin", "skin_self", "lining_self")


def weights(station):
    from joints import smooth

    return smooth((0.26 - np.abs(np.asarray(station) - 1.0)) / 0.115)


def allowance(grain, limit=0.006):
    """Leave room for the fold without offsetting normals through one another."""
    return limit + (0.00075 - limit) * weights(grain)


def station(a, ob):
    c = a.block
    rest = np.array((c.shoulder[2], c.elbow[2], c.wrist[2]))
    art = a.art(np.array([v.co for v in ob.data.vertices]))
    return np.interp(art[:, 2], rest, [0.0, 1.0, 2.0])


def elbow(a, skin):
    """Spread the tightest inner turn without changing wrist or shoulder."""
    pad = skin.vertex_groups.new(name="Inner elbow")
    for i, w in enumerate(weights(station(a, skin))):
        if w > 0:
            pad.add([i], float(w), "REPLACE")
    mod = skin.modifiers.new("Inside turn", "CORRECTIVE_SMOOTH")
    mod.use_only_smooth = True
    mod.vertex_group = pad.name
    mod.factor = 0.68
    # The ponytail character closes the elbow tightly in the approach
    # to both the high five and the final round of applause.
    mod.iterations = (
        5 if a.take.shot in ("20", "29a") and a.who == "Pony" and skin == a.surfaces["Arm.L"] else 3
    )
    slot = next(i for i, m in enumerate(skin.modifiers) if m.type == "SUBSURF")
    skin.modifiers.move(len(skin.modifiers) - 1, slot)


def ease_liner(a, skin, shell, under, fraction=0.41, limit=0.006, *, rows=77):
    """The independent inner solve supplies the desired gap, in metres.

    End the fitted portion short of the turned cuff. A point-to-nearest-arm
    projection of individual fabric vertices can join unrelated parts of
    the forearm and biceps with a single stretched triangle at full flexion.
    Sample in the opposite direction on one connected arm strip instead.
    """
    import bpy

    grid = station(a, under).reshape(rows, -1)
    edge = grid[-1].mean()
    key = "lining_grain"
    attr = skin.data.attributes.new(key, "FLOAT", "POINT")
    grain = station(a, skin)
    attr.data.foreach_set("value", grain.astype("f"))
    cap = skin.data.attributes.new("lining_space", "FLOAT", "POINT")
    room = allowance(grain, limit)
    if a.take.shot == "20" and a.who == "Pony" and skin == a.surfaces["Arm.L"]:
        from joints import smooth

        room = 0.00068 + (room - 0.00068) * smooth((grain - 0.36) / 0.25)
    cap.data.foreach_set("value", room.astype("f"))
    mod = under.modifiers.new("Lining | sliding fit", "NODES")
    t = mod.node_group = bpy.data.node_groups.new("Facing | skin and shell", "GeometryNodeTree")
    for d in ("INPUT", "OUTPUT"):
        t.interface.new_socket(name="Geometry", in_out=d, socket_type="NodeSocketGeometry")

    def plug(x, pin):
        if isinstance(x, (int, float)):
            pin.default_value = x
        else:
            t.links.new(x, pin)

    def node(k, x, y):
        q = t.nodes.new(k)
        q.location = x, y
        return q

    def target(ob, x, y):
        n = node("GeometryNodeObjectInfo", x, y)
        n.transform_space = "ORIGINAL"
        n.inputs["Object"].default_value = ob
        return n.outputs["Geometry"]

    def math(op, x, y, p, q):
        n = node("ShaderNodeMath", x, y)
        n.operation = op
        plug(p, n.inputs[0])
        plug(q, n.inputs[1])
        return n.outputs[0]

    def near(inp, x, y):
        n = node("GeometryNodeProximity", x, y)
        plug(inp, n.inputs["Geometry"])
        return n.outputs["Distance"]

    control = node("NodeGroupInput", -1200, 40)
    inside = near(control.outputs[0], -910, 40)
    outside = near(target(shell, -1210, -360), -920, -280)
    portion = math("MULTIPLY", -700, -300, outside, fraction)
    extent = node("GeometryNodeInputNamedAttribute", -950, 280)
    extent.data_type = "FLOAT"
    extent.inputs["Name"].default_value = "lining_space"
    gap = math("MINIMUM", -420, -45, math("MINIMUM", -640, 10, inside, extent.outputs[0]), portion)
    gap = math("MAXIMUM", -210, -50, gap, 0.0006)
    normal = node("GeometryNodeInputNormal", -208, 230)
    offset = node("ShaderNodeVectorMath", 27, 205)
    offset.operation = "SCALE"
    plug(normal.outputs[0], offset.inputs[0])
    plug(gap, offset.inputs[3])
    move = node("GeometryNodeSetPosition", 253, 444)
    plug(target(skin, -350, 652), move.inputs[0])
    plug(offset.outputs[0], move.inputs["Offset"])
    attr = node("GeometryNodeInputNamedAttribute", 16, -193)
    attr.data_type = "FLOAT"
    attr.inputs["Name"].default_value = key
    lo = math("GREATER_THAN", 266, -70, attr.outputs[0], 0.145)
    hi = math("LESS_THAN", 260, -268, attr.outputs[0], edge - 0.07)
    select = node("GeometryNodeSeparateGeometry", 716, 428)
    select.domain = "POINT"
    plug(move.outputs[0], select.inputs["Geometry"])
    plug(math("MULTIPLY", 500, -90, lo, hi), select.inputs["Selection"])
    cloth = node("GeometryNodeSetMaterial", 936, 428)
    plug(select.outputs[0], cloth.inputs[0])
    cloth.inputs["Material"].default_value = under.data.materials[0]
    out = node("NodeGroupOutput", 1150, 428)
    plug(cloth.outputs[0], out.inputs[0])


def attach(a):
    # The wave uses a separate full-scene report for both sleeves
    # and the hand on the lap. Keep the older checks independent.
    seated = a.take.shot == "03" and a.who in ("Bob", "Pony") and hasattr(a.take, "rest_fingers")
    if not seated and a.who not in CUTS.get(a.take.shot, ()):
        return
    from blocks import panels

    done = set()
    for p in panels(a):
        if not p.sleeve:
            continue
        tag = p.name[-2:]
        if tag in done or not p.name.startswith(("Lantern.", "Bunched sleeve.")):
            raise ValueError((a.who, p.name, "Expected two gathered sleeves"))
        skin = a.surfaces["Arm" + tag]
        shell = p.ob
        under = next(x for x in a.rig.children if x.name == "Lining | " + shell.name)
        if len(under.data.vertices) != len(shell.data.vertices) or p.q.shape[0] != 77:
            raise ValueError("Check the pattern before sampling the lining")
        elbow(a, skin)
        ease_liner(a, skin, shell, under)
        done.add(tag)
    if done != {".R", ".L"}:
        raise ValueError("Missing sleeve")
    a.elbow_backing = REVISION


def surfaces(pair, layers, graph):
    """Test both inter-layer pairs and the arm directly, in common bind space."""
    from mathutils.bvhtree import BVHTree

    result = {}
    for side, (arm, shell) in pair.items():
        inside = layers[side]
        for ob in (shell, inside):
            if not np.allclose(
                ob.evaluated_get(graph).matrix_world,
                arm.evaluated_get(graph).matrix_world,
                atol=1.0e-6,
            ):
                raise ValueError("Different sleeve and arm spaces")
        skin, fabric, lining = [BVHTree.FromObject(ob, graph) for ob in (arm, shell, inside)]
        result[side] = [
            len(fabric.overlap(lining)),
            len(lining.overlap(skin)),
            len(fabric.overlap(skin)),
        ]
    return result


def confirm(actors, shot):
    for who in CUTS[shot]:
        if getattr(actors.get(who), "elbow_backing", None) != REVISION:
            raise ValueError((shot, who, "Missing fitted elbow lining"))


def inventory(scans):
    """Summarize paired sleeve surfaces on the output clock, not the source keys."""
    from score import LENGTH
    from sweep_clink import check_clock

    record = {k: {} for k in CUTS}
    for item in scans:
        shot, who = item["shot"], item["actor"]
        if who not in CUTS.get(shot, ()) or who in record[shot]:
            raise ValueError((shot, who, "Unexpected or repeated lining"))
        check_clock(item, item["samples"])
        data = item["results"]
        if any(set(row["layers"]) != {".L", ".R"} for row in data):
            raise ValueError("Expected one inner and outer panel on each side")
        crossings = np.asarray([[r["layers"][s] for s in (".L", ".R")] for r in data])
        if (
            crossings.shape != (LENGTH[shot], 2, 3)
            or crossings.dtype.kind not in "iu"
            or np.any(crossings < 0)
        ):
            raise ValueError("Malformed layer check")
        record[shot][who] = dict(
            tested=len(data),
            review=[
                [row["tick"], row["layers"]]
                for row, hits in zip(data, crossings, strict=True)
                if hits.any()
            ],
        )
    for k, people in CUTS.items():
        if set(people) != set(record[k]):
            raise ValueError(("Missing sleeve check", k))
    return record


def reverse(report):
    """Keep openings visible, reject actual intersections and the two exposed patches."""
    if (
        report["revision"] != REVISION
        or report["shot"] != "11"
        or report["ticks"] != [74, 116]
        or report["dimensions"] != [1280, 720]
        or set(report["shots"]) != {"Bob", "Pony"}
    ):
        raise ValueError("Unexpected reverse-angle test")
    for who, d in report["shots"].items():
        for side in (".R", ".L"):
            initial = d["initial"][side]
            revised = d["fitted"][side]
            if set(initial) != set(MEASUREMENTS) or set(revised) != set(MEASUREMENTS):
                raise ValueError((who, side, "Incomplete lining comparison"))
            if any(
                not 0 <= v["frames"] <= min(43, v["pairs"]) or bool(v["frames"]) != bool(v["pairs"])
                for v in initial.values()
            ):
                raise ValueError((who, side, "Inconsistent baseline"))
            if initial["shell_lining"]["frames"] < 1 or any(
                v != dict(frames=0, pairs=0) for v in revised.values()
            ):
                raise ValueError((who, side, "Check reverse-angle crossings"))
    pink = report["shots"]["Bob"]
    for tick, bounds in MARKS.items():
        tick = str(tick)
        before = pink["initial"]["marks"][tick]
        after = pink["fitted"]["marks"][tick]
        x, y, right, base = before["xyxy"]
        if (
            tuple(before["xyxy"]) != bounds
            or after["xyxy"] != before["xyxy"]
            or before["lining"] <= 0
            or before["shell"] < 0
            or before["lining"] + before["shell"] > before["samples"]
            or after["lining"]
            or after["samples"] != before["samples"]
            or after["samples"] != (right - x) * (base - y)
            or after["shell"] != after["samples"]
        ):
            raise ValueError((tick, "The backing must stay below the blouse"))


def require(takes, report):
    from score import LENGTH

    reverse(report)
    if set(report["all_sleeves"]) != set(CUTS):
        raise ValueError("Wrong lining version")
    count = 0
    for k, people in CUTS.items():
        tested = report["all_sleeves"][k]
        if set(tested) != set(people):
            raise ValueError((k, "Missing blouse sleeve"))
        for who in people:
            if tested[who] != dict(tested=LENGTH[k], review=[]):
                raise ValueError((k, who, "Sleeve layer intersections"))
            count += LENGTH[k]
        ticks = takes[k]["lining_ticks"]
        mandatory = range(74 if k == "11" else 1, LENGTH[k] + 1)
        if (
            ticks != sorted(set(ticks))
            or not set(mandatory).issubset(ticks)
            or not set(ticks).issubset(range(1, LENGTH[k] + 1))
            or {s["elbow_backing"] for s in takes[k]["settings"] if s.get("elbow_backing")}
            != {REVISION}
        ):
            raise ValueError((k, "Reverse shot or later sleeve missing"))
    return (
        f"第 11 鏡反打和第 17、19、20、27、29a 鏡核對了兩位女生的袖子版本。"
        f"[試穿紀錄](kanpai-sweep-lining.json)共 {count:,} 個角色影格，左右臂各查外布與裡布、裡布與手臂、外布與手臂。"
    )


if __name__ == "__main__":
    import argparse, json
    from pathlib import Path
    from sweep_clink import read

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reverse", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("scans", nargs="+", type=Path)
    args = parser.parse_args()
    data = read(args.reverse)
    reverse(data)
    data["all_sleeves"] = inventory(read(p) for p in args.scans)
    with args.out.open("x") as output:
        json.dump(data, output, indent=2, allow_nan=False)
        output.write("\n")
