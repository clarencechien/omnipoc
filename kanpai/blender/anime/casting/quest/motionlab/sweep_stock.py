"""Recheck the cards on the fully dressed actor in the camera scene."""

from pathlib import Path
import argparse, sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sweep_stage
from sweep_stationery import REACTION, VISIBLE
from score import LENGTH


def inspect(stage, shot, i):
    if shot not in VISIBLE:
        return None
    root = stage.memo if shot == "07" else stage.badge
    if i > VISIBLE[shot]:
        if not all(o.hide_render for o in root.children):
            raise ValueError("Badge still in hand")
        return None
    import bpy
    from sweep_probe import cast_of
    from sweep_stationery_check import geometry
    from sweep_scope import checkshell
    from sweep_contact import tree, mesh
    from joints import point

    surfaces = geometry(root)
    actor = cast_of(stage)["Lead"]
    graph = bpy.context.evaluated_depsgraph_get()
    pose = np.asarray(root.evaluated_get(graph).matrix_world)
    if not np.allclose(pose[:3, :3].T @ pose[:3, :3], np.eye(3), atol=1e-5):
        raise ValueError("Do not scale the paper")
    inv = np.linalg.inv(pose)
    expected = stage.card if shot == "07" else stage.path
    if not np.allclose(pose, expected[i - 1], atol=1e-5):
        raise ValueError("Check the prop path")
    pieces = [(point(inv, v), f) for v, f in surfaces]
    card = tree(pieces)
    hits = {}
    if shot == "07":
        _, _, _, joint, pads = stage.lamp.arms[-1]
        metal = [mesh(ob, graph, inv) for ob in joint.children if ob.type == "MESH"]
        if len(metal) != 3:
            raise ValueError("Check gripper")
        n = len(card.overlap(tree(metal)))
        if n:
            hits["paper / pincer"] = n
        pieces.extend(metal)
    prop = tree(pieces)
    xyz = np.vstack([q for q, _ in pieces])
    bounds = np.array([xyz.min(0) - 0.0001, xyz.max(0) + 0.0001])
    tested = 0
    names = []
    for ob in actor.rig.children:
        if ob.type != "MESH" or ob.hide_render:
            continue
        names.append(ob.name)
        m = checkshell(ob, graph, inv, bounds)
        if m is None:
            continue
        tested += 1
        n = len(prop.overlap(tree([m])))
        if n:
            hits[ob.name] = n
    if (
        sum(n.startswith("Nail Finger.") for n in names) != 10
        or sum(n.startswith("Arm.") for n in names) != 2
    ):
        raise ValueError(("Missing both hands", shot, i))
    # At the facial cut the top of the badge must already be below the
    # frame. Project the clip too. A cut cannot hide late deformation.
    lower = None
    if shot == "17" and REACTION[0] <= i <= REACTION[1]:
        cam = stage.cam
        view = np.asarray(
            cam.calc_matrix_camera(graph, x=1280, y=720) @ cam.matrix_world.inverted()
        )
        clip = np.column_stack([xyz, np.ones(len(xyz))]) @ (view @ pose).T
        if np.any(clip[:, 3] <= 0):
            raise ValueError("Check the badge depth")
        lower = round(float((-clip[:, 1] / clip[:, 3] - 1).min() * 360), 2)
    return [i, len(names), tested, hits, lower]


def validate(shot, rows):
    if shot not in VISIBLE or [r[0] for r in rows] != list(range(1, VISIBLE[shot] + 1)):
        raise ValueError("Missing dressed actor check")
    for row in rows:
        validate_frame(shot, row)
    return len(rows)


def validate_frame(shot, value):
    i, count, tested, hits, lower = value
    if count < 14 or not 0 <= tested <= count or hits != {}:
        raise ValueError((shot, i, "Check stationery and the dressed actor", hits))
    if shot == "17" and REACTION[0] <= i <= REACTION[1]:
        if lower is None or not np.isfinite(lower) or not lower > 0:
            raise ValueError((shot, i, "Keep the clip below the frame"))
    elif lower is not None:
        raise ValueError("Unscheduled insert")


def summary(shot, rows):
    """Back the edit with actual pose checks, including the release."""
    if shot not in VISIBLE:
        return {}
    if [r["index"] for r in rows] != list(range(1, LENGTH[shot] + 1)):
        raise ValueError("Keep the complete prop edit")
    visible = []
    for row in rows:
        require_frame(shot, row)
        if row["stock"] is not None:
            visible.append(row["stock"])
    validate(shot, visible)
    return {"stock": visible}


def require_frame(shot, row):
    if shot not in VISIBLE:
        return
    i = row["index"]
    if "stock" not in row:
        raise ValueError("Re-render with the dressed performer")
    value = row["stock"]
    if i <= VISIBLE[shot]:
        if not value or value[0] != i:
            raise ValueError((shot, i, "Check the moving prop"))
        validate_frame(shot, value)
    elif value is not None:
        raise ValueError("Remove the badge after release")


def require(takes, report):
    if set(report) != set(VISIBLE):
        raise ValueError("Include both card checks")
    for shot, rows in report.items():
        validate(shot, rows)
        if rows != takes[shot].get("stock"):
            raise ValueError((shot, "Confirm the prop check for this print"))
    bottom = min(r[4] for r in report["17"] if r[4] is not None)
    return (
        "[穿上衣服再驗卡片](kanpai-sweep-stock.json)。第 07 鏡 109 格、第 17 鏡 41 格，"
        "卡片、印刷與金屬附件都沒測到跟主角可見網格的表面交叉。"
        f"切到臉部時，證件夾上緣離畫面下方至少 {bottom:.1f} 像素。"
    )


def combine(cards):
    import json

    if set(cards) != set(VISIBLE):
        raise ValueError("Combine both office props")
    data = {shot: json.loads(path.read_bytes()) for shot, path in cards.items()}
    for shot, rows in data.items():
        validate(shot, rows)
    return data


if __name__ == "__main__" and "--" not in sys.argv:
    import json

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("order", type=Path)
    p.add_argument("passcard", type=Path)
    p.add_argument("out", type=Path)
    opts = p.parse_args()
    data = combine({"07": opts.order, "17": opts.passcard})
    with opts.out.open("x") as f:
        f.write(json.dumps(data, indent=1) + "\n")

elif __name__ == "__main__":
    from sequence import compact_pages
    from sweep_render import build
    import bpy, json

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("shot", choices=sorted(VISIBLE))
    p.add_argument("out", type=Path)
    p.add_argument("--ticks", nargs="+", type=int)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    compact_pages(14)
    stage = build(args.work, args.shot)
    rows = []
    try:
        for i in args.ticks or range(1, VISIBLE[args.shot] + 1):
            stage.goto(i, (i - 1) / (LENGTH[args.shot] - 1.0))
            bpy.context.view_layer.update()
            row = inspect(stage, args.shot, i)
            print("CLOTH", args.shot, *row, flush=True)
            rows.append(row)
    finally:
        stage.close()
    args.out.write_text(json.dumps(rows, indent=1) + "\n")
    if not args.ticks:
        print("OK", validate(args.shot, rows))
