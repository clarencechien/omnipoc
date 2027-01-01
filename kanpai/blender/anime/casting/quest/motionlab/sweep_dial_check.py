"""Test the free index in the return from the watch close-up.

Leave the lens and the moving dial alone. Replay the actual scene bones
before and after the cue. A hand behind another hand can look as though it
goes straight through, even when its mesh is many centimetres away.
"""

import sys, json
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sweep_stage
import sweep_dial as signal
from joints import angle

FIELDS = [
    "tick",
    "crossings",
    "index_to_left_mm",
    "index_to_watch_mm",
    "point_error_deg",
    "overlap_px",
    "gap_px",
    "last_hand_row",
    "original_view_overlap_px",
    "original_view_last_hand_row",
]
START, END = signal.HOLD
RETURN = 86


def silhouette(kernel, canvas, projection, parts):
    import sweep_collar

    canvas.fill(0.0)
    for vertices, faces in parts:
        clip = vertices @ projection[:, :3].T + projection[:, 3]
        if np.any(clip[:, 3] <= 0):
            raise ValueError("Camera inside hand")
        points = np.zeros((len(vertices), 4), "f")
        points[:, :2] = clip[:, :2] / clip[:, 3:] * [640, -360] + [640, 360]
        points[:, 2] = 1.0 / clip[:, 3]
        sweep_collar.draw(kernel, canvas, points, np.ascontiguousarray(faces, "i"), 1)
    bound = canvas[:, :, 1] > 0
    if bound.sum() < 500:
        raise ValueError("Missing hand in the close-up")
    return bound


def outlines(first, second):
    """Closest raster centres, including nails, measured at release resolution."""
    from mathutils.kdtree import KDTree

    def edge(mask):
        inside = np.zeros_like(mask)
        inside[1:-1, 1:-1] = mask[1:-1, :-2] & mask[1:-1, 2:] & mask[:-2, 1:-1] & mask[2:, 1:-1]
        return np.argwhere(mask & ~inside)

    overlap = int((first & second).sum())
    bottom = int(np.flatnonzero((first | second).any(axis=1))[-1])
    if overlap:
        return overlap, 0.0, bottom
    a, b = edge(first), edge(second)
    tree = KDTree(len(a))
    for idx, (y, x) in enumerate(a):
        tree.insert((int(x), int(y), 0), idx)
    tree.balance()
    nearest = min(tree.find((int(x), int(y), 0))[2] for y, x in b)
    return 0, round(float(nearest), 2), bottom


def run(work, control, ticks=None):
    import bpy
    from contextlib import nullcontext
    from unittest.mock import patch
    from mathutils import Matrix
    from sweep_probe import takes, prepare, clearance, table_tree
    from sweep_table import surface
    from sweep_contact import mesh, tree, parts
    from sweep_tankard import sample_groups
    from sweep_thumb_check import classify
    from location import camera
    import party, sweep_collar

    t = next(t for t in takes(work, "28b") if t.who == "Lead")
    with patch.object(signal, "cue", lambda t: None) if control else nullcontext():
        a = prepare(t, work, dress=False)
    if bool(getattr(t, "dial_cue", None)) == control:
        raise ValueError("Check cue switch")
    drivers = []
    fit = party.wristwatch(drivers, t, a)
    gear = [ob for root, _ in drivers for ob in parts(root)]
    tags = [".L", ".R"]
    skin = [a.surfaces["Arm" + tag] for tag in tags]
    nails = [
        [
            ob
            for ob in a.rig.children
            if ob.type == "MESH"
            and not ob.hide_render
            and ob.name.startswith("Nail Finger.")
            and ".3" + tag in ob.name
        ]
        for tag in tags
    ]
    if [len(x) for x in nails] != [5, 5] or len(gear) < 7:
        raise ValueError("Check five nails per hand and include the strap")
    for ob in skin:
        classify(ob, a)
    canvas = np.zeros((720, 1280, 3), "f")
    fn = sweep_collar.load(work)
    cam = camera(bpy.context.scene)
    bench, _ = surface(t)
    table = table_tree(bench)
    tip = t.at("Finger.2.3.R", 1)
    error = np.degrees(angle(tip - t.at("Finger.2.1.R"), signal.pin(t) - tip))
    digits = None
    rows = []
    for i in ticks or (range(START, END + 1) if control else range(1, t.F + 1)):
        u = (i - 1) / (t.F - 1)
        bpy.context.scene.frame_set(i)
        for root, track in drivers:
            root.matrix_world = Matrix(track[i - 1].tolist())
        fit(i, u)
        front = START <= i <= (END if control else RETURN)
        if front:
            party.watch_view(cam, t.shot, u)
        bpy.context.view_layer.update()
        g = bpy.context.evaluated_depsgraph_get()
        if front:
            projection = np.asarray(
                cam.calc_matrix_camera(g, x=1280, y=720) @ cam.matrix_world.inverted()
            )
            if not control:
                party.watch_view(cam, t.shot, u, cue=True)
                bpy.context.view_layer.update()
                g = bpy.context.evaluated_depsgraph_get()
                final_view = np.asarray(
                    cam.calc_matrix_camera(g, x=1280, y=720) @ cam.matrix_world.inverted()
                )
        if digits is None:
            digits = sample_groups(skin[1], skin[1].evaluated_get(g).data, ".R")
        bad = [(nm, mm, n, nf) for nm, zone, mm, n, nf in clearance(a, g, bench, table) if n or nf]
        if bad:
            raise ValueError((i, "Table contact", bad))
        hands = []
        hits = []
        masks = []
        retake = []
        for ob, tips in zip(skin, nails):
            m = ob.evaluated_get(g).data
            pos, tris = mesh(ob, g, np.eye(4))
            height = np.empty(len(pos), "f")
            m.attributes["from_hand"].data.foreach_get("value", height)
            faces = tris[(height[tris] > -12).all(axis=1)]
            h = tree([(pos, faces)])
            hits.append(
                sum(1 for x, y in h.overlap(h) if x < y and set(faces[x]).isdisjoint(faces[y]))
            )
            nails_here = [mesh(n, g, np.eye(4)) for n in tips]
            hands.append(tree([(pos, tris), *nails_here]))
            if front:
                layers = [(pos, faces), *nails_here]
                if i <= END:
                    masks.append(silhouette(fn, canvas, projection, layers))
                if not control:
                    retake.append(silhouette(fn, canvas, final_view, layers))
        # The second arm is the pointing hand. Measure from its index pad.
        markers = pos[digits[1]]
        metal = tree([mesh(ob, g, np.eye(4)) for ob in gear])
        hits.extend((len(hands[0].overlap(hands[1])), len(hands[1].overlap(metal))))
        distance = [
            round(1000.0 * min(target.find_nearest(v)[3] for v in markers), 3)
            for target in (hands[0], metal)
        ]
        if front:
            metrics = list(outlines(*(masks if control else retake)))
            raw = None if control or i > END else outlines(*masks)
            metrics.extend([None, None] if raw is None else [raw[0], raw[2]])
        else:
            metrics = [None] * 5
        row = [i, hits, *distance, round(float(error[i - 1]), 4), *metrics]
        rows.append(row)
        if front or i % 20 == 0 or any(hits):
            print("DIAL", control, *row, flush=True)
    return rows


def validate(data):
    if data["fields"] != FIELDS or data["revision"] != signal.REVISION:
        raise ValueError("Incomplete comparison of the index")
    count = {}
    for key, span in (("control", range(START, END + 1)), ("current", range(1, 117))):
        rows = data[key]
        if [r[0] for r in rows] != list(span):
            raise ValueError("Missing held pose")
        count[key] = 0
        for i, hits, left_mm, watch_mm, deg, pixels, gap, last, raw, edge in rows:
            if hits != [0, 0, 0, 0] or not (
                0 < left_mm < 1000 and 0 < watch_mm < 1000 and 0 <= deg <= 180
            ):
                raise ValueError(("Hand intersection or missed watch", key, i))
            if START <= i <= END:
                if type(pixels) != int or pixels < 0:
                    raise ValueError("Missing overlap projection")
                count[key] += int(pixels > 0)
                if not (
                    0 <= gap < 720
                    and type(last) == int
                    and 0 < last < 720
                    and (gap == 0) == (pixels > 0)
                ):
                    raise ValueError(("Check the projected finger edges", i))
                if key == "current":
                    if pixels or gap < 4 or deg >= 5.0 or watch_mm > 75:
                        raise ValueError(("Separate fingers in the front view", i))
                    if type(raw) != int or raw or type(edge) != int or not last < 594 < edge <= 719:
                        raise ValueError(
                            ("Check the new pose in both lenses and above the lyrics", i)
                        )
                elif (raw, edge) != (None, None):
                    raise ValueError("Control already uses the original view")
            elif END < i <= RETURN:
                if (
                    pixels != 0
                    or not (1 <= gap < 720 and type(last) == int and 0 < last < 720)
                    or (raw, edge) != (None, None)
                ):
                    raise ValueError(("Check the release for crossed hands", i))
            elif any(v is not None for v in (pixels, gap, last, raw, edge)):
                raise ValueError("Unexpected lens test")
    if count["control"] < 1:
        raise ValueError("Reproduce the occluded index")
    return count["control"]


def require(take, record, rig):
    hidden = validate(record)
    actor = rig["28b"]["actors"]["Lead"]
    cue = signal.confirm(actor.get("dial_cue"))
    delta = actor.get("dial_offset", {})
    if not (
        delta.get("hand") == ".R"
        and delta.get("ticks") == 116
        and delta.get("markers") == 17
        and 28 <= delta.get("tick", -1) <= 107
        and 120 < delta.get("max_repose_mm", -1) < 325
        and 0 <= delta.get("marker", -1) < 17
        and 0 <= delta.get("rest_mm", -1) <= 0.001
        and 0 <= delta.get("watch_drift_mm", -1) <= 0.001
    ):
        raise ValueError("Separate the free index from the left watch grip")
    if not take["settings"] or any(c.get("dial_cue") != cue for c in take["settings"]):
        raise ValueError("Use the new watch action from the first frame")
    old = record["control"][69 - START]
    new = record["current"][68]
    if cue["worst_deg"] != max(r[4] for r in record["current"][START - 1 : END]):
        raise ValueError("Compare the same cast and film time")
    return (
        f"[看錶時的手勢](kanpai-sweep-dial.json)第 28b 鏡第 {START} 至 {END} 格。兩手輪廓重疊從 {hidden} 格降為 0 格。"
        f"第 69 格，右食指偏離分針軸的角度從 {old[4]:.1f}° 降至 {new[4]:.1f}°。"
        "全段 116 格都檢查兩手自交、左右臂相交和右手碰錶。"
    )


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--ticks", type=int, nargs="+")
    opt = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    data = dict(
        revision=signal.REVISION,
        fields=FIELDS,
        control=run(opt.work, True, opt.ticks),
        current=run(opt.work, False, opt.ticks),
    )
    opt.out.write_text(json.dumps(data, indent=1) + "\n")
    if not opt.ticks:
        print("Former overlaps", validate(data))
