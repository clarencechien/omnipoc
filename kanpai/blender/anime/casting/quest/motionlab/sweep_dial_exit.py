"""Open the grip after the indication without striking the opposite sleeve or the bar.

The earlier arc solved the silhouettes and still caught the tabletop on the
way down. Reproduce that pose and compare with all 116 final exposures.
"""

from functools import partial
from contextlib import nullcontext
from pathlib import Path
from unittest.mock import patch
import json
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sweep_stage
import sweep_dial as signal

FIELDS = [
    "tick",
    "hand_to_table_mm",
    "cloth_to_table_mm",
    "vertices_inside",
    "faces_crossing",
    "opposite_arm_pairs",
    "watch_pairs",
]


def table_test(pieces, bench, table):
    """Vertex margin along the most separated axis, plus triangle tests."""
    from sweep_contact import tree

    if bench.axis != 1:
        raise ValueError("The izakaya bar faces the Y axis")
    lower = np.array([bench.left, bench.low, bench.base])
    upper = np.array([bench.right, bench.high, bench.top])
    gap = float("inf")
    inside = overlaps = 0
    for v, f in pieces:
        margin = np.maximum(lower - v, v - upper).max(1)
        gap = min(gap, float(margin.min()))
        inside += int((margin < 0).sum())
        if (v.min(0) < upper).all() and (v.max(0) > lower).all():
            overlaps += len(tree([(v, f)]).overlap(table))
    return round(gap * 1000, 4), inside, overlaps


def scan(work, previous, ticks=None):
    import bpy
    from mathutils import Matrix
    import party
    from sweep_probe import takes, prepare, table_tree
    from sweep_table import surface
    from sweep_contact import parts, mesh, tree
    from sweep_foldcheck import part, SHELL

    t = next(t for t in takes(work, "28b") if t.who == "Lead")
    old = partial(signal.resolve, arc=0.089, away=0.065)
    with patch.object(signal, "resolve", old) if previous else nullcontext():
        actor = prepare(t, work, dress=False)
    bench, _ = surface(t)
    table = table_tree(bench)
    drivers = []
    fit = party.wristwatch(drivers, t, actor)
    gear = [ob for root, _ in drivers for ob in parts(root)]
    sides = {}
    for tag in (".L", ".R"):
        nails = [
            ob
            for ob in actor.rig.children
            if ob.type == "MESH"
            and not ob.hide_render
            and ob.name.startswith("Nail Finger.")
            and ".3" + tag in ob.name
        ]
        skin = [actor.surfaces["Arm" + tag], *nails]
        cloth = [part(actor, k[:-2] + tag) for k in SHELL] + [actor.cuff_edges[tag]]
        if len(set(cloth)) != 6 or len(skin) != 6 or len(gear) < 7:
            raise ValueError("Count the nails, facings, hems and watch before testing")
        sides[tag] = skin, cloth

    rows = []
    for i in ticks or ([84] if previous else range(1, t.F + 1)):
        bpy.context.scene.frame_set(i)
        for root, values in drivers:
            root.matrix_world = Matrix(values[i - 1].tolist())
        fit(i, (i - 1) / (t.F - 1))
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()

        def world(group):
            return [mesh(ob, graph, np.eye(4)) for ob in group]

        skin, cloth = map(world, sides[".R"])
        hand, inside, cross = table_test(skin, bench, table)
        jacket, extra, more = table_test(cloth, bench, table)
        right = tree([*skin, *cloth])
        left = tree(world([ob for group in sides[".L"] for ob in group]))
        arms = len(right.overlap(left))
        watch = len(right.overlap(tree(world(gear))))
        row = [i, hand, jacket, inside + extra, cross + more, arms, watch]
        rows.append(row)
        if i % 20 == 0 or 80 <= i <= 90 or any(row[3:]):
            print("LOWER", previous, *row, flush=True)
    return rows


def require(data):
    control, current = data["pilot"], data["revised"]
    if data["revision"] != signal.REVISION or data["fields"] != FIELDS:
        raise ValueError("Check the arc of the return")
    if (
        len(control) != 1
        or len(control[0]) != len(FIELDS)
        or control[0][0] != 84
        or not (control[0][1] < 0 and min(control[0][3:5]) > 0)
    ):
        raise ValueError("Reproduce the tabletop hit")
    if [r[0] for r in current] != list(range(1, 117)):
        raise ValueError("Check through the final rest")
    for i, hand, jacket, *pairs in current:
        if pairs != [0, 0, 0, 0] or not (0 < hand < 1000 and 0 < jacket < 1000):
            raise ValueError(("Check table, opposite sleeves and watch", i))
    return (
        f"[右手回到桌邊](kanpai-sweep-lower.json)第 28b 鏡第 84 格，右臂和指甲對桌面的頂點餘量"
        f"從 {control[0][1]:.2f} 毫米變成 {current[83][1]:.2f} 毫米。"
        "另查兩側皮膚和袖管相交、右臂碰錶及右袖穿桌，涵蓋全段 116 格。"
    )


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--ticks", type=int, nargs="+")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    record = dict(
        revision=signal.REVISION,
        fields=FIELDS,
        pilot=scan(args.work, True),
        revised=scan(args.work, False, args.ticks),
    )
    with args.output.open("x") as stream:
        stream.write(json.dumps(record, indent=1, allow_nan=False) + "\n")
    if not args.ticks:
        print(require(record))
