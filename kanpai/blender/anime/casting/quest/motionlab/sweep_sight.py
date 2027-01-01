"""Keep the blue tube clear of the doctor's nose in the two-person views.

A clear 3D gap need not read as a gap in the projected image. Test the
projected tip against visible instrument pixels with the same jaw and
camera as the film. Keep the two inserts out of this particular check.
"""

import argparse, json, sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
FIRST = [0.104, -2.917, 1.399, 0.0, 47.3]
STATION = [-1.55, -2.50, 1.055, -0.045, 46.5]
TICKS = (*range(1, 25), *range(74, 117))
FIELDS = ["tick", "first_px", "reframed_px", "armhole_px", "lower_neck_px", "seam_max_mm"]


def aim(cam, place):
    from stage import point_camera

    x, y, z, target, lens = place
    return point_camera(cam, (x, y, z), (target, 0.073, 1.035), lens, 5.58, (0.12, -0.036, 1.09))


def gap(fn, graph, items, tip, view):
    from sweep_collar import project

    # Draw just the facial surface and instrument. No paper, hair or
    # eyeglass rim may make the clearance better by hiding the hose.
    image = project(fn, items, graph, view, labels_only=True)
    y, x = np.where(image[:, :, 1] == 2)
    v = view @ tip
    u, w = v[:2] / v[3] * [640.0, -360.0] + [640.0, 360.0]
    if len(x) < 100 or not (0 <= u < 1280 and 0 <= w < 720) or v[3] <= 0:
        raise ValueError("Check the face and instrument framing")
    return round(float(np.hypot(x + 0.5 - u, y + 0.5 - w).min()), 2)


def record(work):
    import bpy
    import sweep_stage, sweep_collar
    from sequence import compact_pages
    from sweep_render import build
    from sweep_probe import cast_of
    from sweep_scope import REVISION

    compact_pages(14)
    stage = build(work, "15")
    try:
        actor = cast_of(stage)["Senior"]
        (jaw,) = [
            m
            for m in actor.anchor.children
            if m.name.startswith("Face | orbital") and not m.hide_render
        ]
        surfaces = [(1, jaw)] + [(2, q) for q in stage.scope.objects]
        fn, clothes = sweep_collar.prepare(work, stage, "15")
        rows = []
        for frame in TICKS:
            stage.goto(frame, (frame - 1) / 115.0)
            bpy.context.view_layer.update()
            graph = bpy.context.evaluated_depsgraph_get()
            # On this head the most anterior vertex is the tip of the nose,
            # expressed in face-local coordinates, even as the head turns.
            face = jaw.evaluated_get(graph)
            vertices = np.empty((len(face.data.vertices), 3), "f")
            face.data.vertices.foreach_get("co", vertices.ravel())
            tip = vertices[vertices[:, 1].argmin()]
            if not (abs(tip[0]) < 0.005 and -0.075 < tip[2] < -0.025):
                raise ValueError("Identify the tip on the current head")
            point = np.asarray(face.matrix_world) @ np.r_[tip, 1.0]
            cam = stage.cam
            view = np.asarray(
                cam.calc_matrix_camera(graph, x=1280, y=720) @ cam.matrix_world.inverted()
            )
            lab = sweep_collar.count(
                sweep_collar.project(fn, clothes["Senior"], graph, view), "Senior"
            )
            new = gap(fn, graph, surfaces, point, view)
            aim(cam, FIRST)
            old_view = np.asarray(
                cam.calc_matrix_camera(graph, x=1280, y=720) @ cam.matrix_basis.inverted()
            )
            old = gap(fn, graph, surfaces, point, old_view)
            row = [frame, old, new, lab["shirt_at_armhole"], lab["lower_neck"], stage.seam.width]
            print("GAP", *row, flush=True)
            rows.append(row)
        return dict(
            shot="15", instrument=REVISION, initial=FIRST, revised=STATION, fields=FIELDS, rows=rows
        )
    finally:
        stage.close()


def check(doc):
    from sweep_scope import REVISION

    if (
        doc["shot"] != "15"
        or doc["instrument"] != REVISION
        or doc["initial"] != FIRST
        or doc["revised"] != STATION
        or doc["fields"] != FIELDS
    ):
        raise ValueError("Use the measured consultation views")
    rows = doc["rows"]
    if [r[0] for r in rows] != list(TICKS) or not any(r[1] < 10.0 for r in rows):
        raise ValueError("Include both stretches and the original tangent")
    for tick, first, last, shirt, neck, width in rows:
        if not (
            0.0 <= first < 200.0
            and 32.0 <= last < 200.0
            and shirt == neck == 0
            and 0.0 < width < 9.0
        ):
            raise ValueError(("Check the nose or the doctor's lab coat", tick))
    return min(r[1] for r in rows), min(r[2] for r in rows)


def require(take, doc):
    old, current = check(doc)
    if not take["settings"] or any(
        s.get("reaction", {}).get("camera") != STATION for s in take["settings"]
    ):
        raise ValueError("Use the chosen two-shot in 15")
    return (
        f"第 15 鏡看見醫師的 {len(TICKS)} 格，保留新版聽診器，比較[兩個拍攝位置](kanpai-sweep-sight.json)。"
        f"鼻尖投影到可見管線的最小距離從 {old:.2f} 變成 {current:.2f} 像素。"
        f"白袍右肩沿著外套與袖根的實際邊緣接合，這些格的最寬處是 {max(v[-1] for v in doc['rows']):.2f} 毫米。"
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("work", type=Path)
    cli.add_argument("out", type=Path)
    opt = cli.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    data = record(opt.work)
    opt.out.write_text(json.dumps(data, indent=1) + "\n")
    print("CLEAR", check(data))
