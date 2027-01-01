"""Check the seated suit and the white coat on the evaluated Blender meshes.

The earlier motion is compared on selected uncut poses. For the retake,
inspect every tick, including the time spent on the chart and the face.
"""

from pathlib import Path
import sys
import json

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sweep_pocket as pocket

BASELINE = {"04": [1, 28, 54, 62, 90], "15": [1, 25, 41, 62, 90]}
METRICS = (
    "pocket_self",
    "pocket_shell",
    "pocket_lining",
    "coat_self",
    "lining_self",
    "coat_lining",
    "trousers",
)


def regions(actor):
    from sweep_lap import pieces

    trousers, panels = pieces(actor)
    paired = {}
    for side in (".L", ".R"):
        names = ("Pocket flap", "Coat forepart", "Lining | Coat forepart")
        paired[side] = tuple(
            next(o for k, o in panels.items() if k.startswith(n + side)) for n in names
        )
    return trousers, paired


def contact(parts, graph):
    from mathutils.bvhtree import BVHTree
    from sweep_lining_check import crossing

    trousers, pairs = parts
    tr = trousers.evaluated_get(graph)
    reference = tr.matrix_world
    legs = BVHTree.FromObject(trousers, graph)
    values = {}
    for side, layout in pairs.items():
        pieces = [o.evaluated_get(graph) for o in layout]
        if any(not np.allclose(o.matrix_world, reference, atol=1.0e-6, rtol=0.0) for o in pieces):
            raise ValueError("Check coat and trouser coordinates")
        trees = [BVHTree.FromObject(o, graph) for o in layout]
        if any(not len(o.data.polygons) for o in pieces):
            raise ValueError("Missing pocket or support")
        flap, shell, lining = trees
        self_test = [crossing(o.data, surface) for o, surface in zip(pieces, trees)]
        values[side] = [
            self_test[0],
            len(flap.overlap(shell)),
            len(flap.overlap(lining)),
            self_test[1],
            self_test[2],
            len(shell.overlap(lining)),
            sum(len(surface.overlap(legs)) for surface in trees),
        ]
    return values


def scan(work, k, who, baseline=False, ticks=None):
    import bpy
    from contextlib import nullcontext
    from unittest.mock import patch
    from sweep_probe import takes, prepare
    from score import LENGTH

    if who not in pocket.CAST[k]:
        raise ValueError((k, who))
    take = next(t for t in takes(work, k) if t.who == who)
    with patch.object(pocket, "active", lambda t: False) if baseline else nullcontext():
        actor = prepare(take, work)
    if baseline == hasattr(actor, "waist_pockets") or take.F != LENGTH[k]:
        raise ValueError("Check motion and garment")
    scene = bpy.context.scene
    parts = regions(actor)
    rows = []
    times = ticks or (BASELINE[k] if baseline else range(1, take.F + 1))
    for i in times:
        scene.frame_set(i)
        result = contact(parts, bpy.context.evaluated_depsgraph_get())
        values = [i, result[".R"], result[".L"]]
        rows.append(values)
        if ticks or baseline or i == 1 or i % 20 == 0 or any(map(any, values[1:])):
            print("PATTERN", k, who, "previous" if baseline else "revised", *values, flush=True)
    return rows


def check(data):
    from score import LENGTH

    if (
        data["version"] != pocket.REVISION
        or data["metrics"] != list(METRICS)
        or set(data["poses"]) != set(pocket.CAST)
    ):
        raise ValueError("Check garment revision and coverage")
    total = 0
    for k, actors in pocket.CAST.items():
        doc = data["poses"][k]
        if set(doc) != set(actors):
            raise ValueError("Check every seated suit and the lab coat")
        for who in actors:
            for phase, times in (
                ("previous", BASELINE[k]),
                ("revised", list(range(1, LENGTH[k] + 1))),
            ):
                rows = doc[who][phase]
                if [row[0] for row in rows] != times or any(len(row) != 3 for row in rows):
                    raise ValueError("Missing a seated pose")
                for i, right, left in rows:
                    for side, stats in [(".R", right), (".L", left)]:
                        if len(stats) != len(METRICS) or any(
                            type(x) != int or x < 0 for x in stats
                        ):
                            raise ValueError("Check collision counts")
                        if phase == "previous":
                            if not (stats[0] > 0 and stats[1] > 0):
                                raise ValueError("Check original trim")
                        else:
                            total += 1
                            if any(stats):
                                raise ValueError((k, who, i, side, dict(zip(METRICS, stats))))
    return total


def require(takes, doc):
    for k in pocket.CAST:
        pocket.require_settings(k, takes[k]["settings"])
    n = check(doc)
    return (
        f"在[第 04 和 15 鏡](kanpai-sweep-pockets.json)檢查主角的西裝和醫師的白袍，"
        f"左右合計 {n} 次。查了口袋蓋、同側前襟、裡布的自交和相互穿插，並逐一對照西褲。"
    )


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument(
        "--actor", choices=[k + ":" + a for k, names in pocket.CAST.items() for a in names]
    )
    p.add_argument("--ticks", nargs="+", type=int)
    opt = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    record = dict(version=pocket.REVISION, metrics=list(METRICS), poses={})
    for shot, names in pocket.CAST.items():
        for name in names:
            if opt.actor and opt.actor != shot + ":" + name:
                continue
            record["poses"].setdefault(shot, {})[name] = dict(
                previous=scan(opt.work, shot, name, True),
                revised=scan(opt.work, shot, name, ticks=opt.ticks),
            )
    with opt.output.open("x") as fp:
        json.dump(record, fp, ensure_ascii=False, separators=(",", ":"))
        fp.write("\n")
    if not opt.actor and not opt.ticks:
        print("Verified", check(record))
