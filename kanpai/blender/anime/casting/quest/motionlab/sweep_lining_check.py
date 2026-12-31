"""Inspect both sleeves when the clink cuts to the opposite side of the table.

Run in Blender with WORK OUT. Counts are on the isolated arms, cuffs and
blouse sleeves, before bokeh, foam or other guests can mask the problem.
"""

import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sweep_stage
import sweep_lining as backing
from score import LENGTH

# Narrow swatches inside the triangular dark mark visible on the resting
# left elbow. x and y intervals are half-open in the actual 1280x720 frame.
MARKS = backing.MARKS
SHELL, BASE, FACING, REST = 1, 2, 3, 4


def label(name):
    if name.startswith(("Lining | Lantern.", "Lining | Bunched sleeve.")):
        return FACING
    if name.startswith(("Lantern.", "Bunched sleeve.")):
        return SHELL
    if name.startswith("Arm."):
        return BASE
    if name.startswith(("Smocked cuff.", "Cuff return.", "Fold.", "Sleeve insertion.")):
        return REST
    return 0


def swatch(image, tick):
    x, y, x1, y1 = MARKS[tick]
    region = image[y:y1, x:x1, 1]
    if region.size != (x1 - x) * (y1 - y):
        raise ValueError("Wrong field of view")
    return dict(
        xyxy=MARKS[tick],
        samples=region.size,
        lining=int((region == FACING).sum()),
        shell=int((region == SHELL).sum()),
    )


def draw(kernel, pieces, graph, lens):
    from sweep_collar import project

    camera = lens.evaluated_get(graph)
    view = np.asarray(
        camera.calc_matrix_camera(graph, x=1280, y=720) @ camera.matrix_world.inverted()
    )
    return project(kernel, pieces, graph, view, labels_only=True)


def crossing(mesh, tree):
    """Count self-intersections, excluding triangles with shared vertices."""
    return sum(
        x < y and not set(mesh.polygons[x].vertices).intersection(mesh.polygons[y].vertices)
        for x, y in tree.overlap(tree)
    )


def run(work, who, baseline):
    import bpy, location
    from lens import expose
    from sweep_probe import takes, prepare, arm_grain
    from sweep_sections import linings, source_time
    from sweep_collar import load
    from mathutils.bvhtree import BVHTree

    t = next(t for t in takes(work, "11") if t.who == who)
    if baseline:
        with patch.object(backing, "attach", lambda a: None):
            a = prepare(t, work)
    else:
        a = prepare(t, work)
        if a.elbow_backing != backing.REVISION:
            raise ValueError("Recheck the lining")
    scene = bpy.context.scene
    scene.name = "11"
    scene.camera = cam = location.camera(scene, "Reverse sleeve")
    cam.data.dof.use_dof = False
    kernel = load(work)
    pair = arm_grain(a)
    layers = linings(a, pair)
    pieces = [
        (label(ob.name), ob)
        for ob in a.rig.children
        if ob.type == "MESH" and not ob.hide_render and label(ob.name)
    ]
    for code in (SHELL, FACING, BASE):
        if sum(k == code for k, _ in pieces) != 2:
            raise ValueError((who, code, "Need both sleeves"))
    folds = {}
    marks = {}
    for tick in range(74, LENGTH["11"] + 1):
        at = source_time(tick, t.F, LENGTH["11"])
        scene.frame_set(int(at), subframe=at - int(at))
        expose(scene, cam, {}, tick, at)
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        row = {}
        for side, (skin, outer) in pair.items():
            liner = layers[side]
            a1, a2, a3 = (BVHTree.FromObject(ob, graph) for ob in (skin, outer, liner))
            row[side] = [
                len(a2.overlap(a3)),
                len(a3.overlap(a1)),
                len(a2.overlap(a1)),
                crossing(skin.evaluated_get(graph).data, a1),
                crossing(liner.evaluated_get(graph).data, a3),
            ]
        folds[tick] = row
        if (not baseline and any(any(z) for z in row.values())) or tick in MARKS:
            print("BACKING", who, baseline, tick, row, flush=True)
        if who == "Bob" and tick in MARKS:
            marks[tick] = swatch(draw(kernel, pieces, graph, cam), tick)
            print("SWATCH", baseline, tick, marks[tick], flush=True)
    return dict(who=who, start=74, end=LENGTH["11"], marks=marks, tests=folds)


def summary(data):
    frames = range(74, LENGTH["11"] + 1)
    report = dict(
        revision=backing.REVISION,
        shot="11",
        ticks=[74, LENGTH["11"]],
        dimensions=[1280, 720],
        note="Affected frames and triangle-pair counts. Both arms tested in all 43 poses. Swatches count garment labels, not illuminated pixels. Cuff openings are not closed.",
        shots={},
    )
    for who in ("Bob", "Pony"):
        report["shots"][who] = pair = {}
        for key in ("initial", "fitted"):
            record = data[who, key]
            if (
                record["who"] != who
                or (record["start"], record["end"]) != (74, LENGTH["11"])
                or list(map(int, record["tests"])) != list(frames)
            ):
                raise ValueError("Reverse camera must cover the full take")
            rows = list(record["tests"].values())
            if any(set(r) != {".L", ".R"} for r in rows):
                raise ValueError(who)
            result = pair[key] = dict(marks=record["marks"])
            for tag in (".L", ".R"):
                values = np.asarray([row[tag] for row in rows])
                if (
                    values.shape != (len(frames), len(backing.MEASUREMENTS))
                    or values.dtype.kind not in "iu"
                    or np.any(values < 0)
                ):
                    raise ValueError(tag)
                result[tag] = {}
                for name, field in zip(
                    backing.MEASUREMENTS,
                    values.T,
                    strict=True,
                ):
                    result[tag][name] = dict(frames=int((field > 0).sum()), pairs=int(field.sum()))
        if who == "Bob":
            for tick in MARKS:

                def get(r):
                    return r.get(tick, r.get(str(tick)))

                old = get(pair["initial"]["marks"])
                new = get(pair["fitted"]["marks"])
                if not old["lining"] or new["lining"] or new["shell"] != old["samples"]:
                    raise ValueError((tick, "Check the left elbow", old, new))
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    with args.out.open("x") as stream:
        checks = {
            (who, key): run(args.work, who, key == "initial")
            for who in ("Bob", "Pony")
            for key in ("initial", "fitted")
        }
        json.dump(summary(checks), stream, indent=2, allow_nan=False)
        stream.write("\n")
