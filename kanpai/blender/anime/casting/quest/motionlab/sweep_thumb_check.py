"""Can we read the thumb without opening a hole in the web?

Project only the freestanding left arm with the production lens. Label thumb
triangles from skin weights. Count both depth-tested area and the part that
projects beyond the rest of the hand. Check the bent hand in 3D as well.
"""

from pathlib import Path
import sys, json
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sweep_stage as stage
import sweep_wave as wave
from sweep_wave_check import CUTS, LENGTH
from sweep_sections import source_time
import sweep_collar as cover

FIELDS = ["tick", "crossings", "silhouette_px", "visible_px", "edge_px"]


def view(cam, s, tick, now):
    import bpy
    from lens import expose

    expose(s, cam, {}, tick, now)
    bpy.context.view_layer.update()
    g = bpy.context.evaluated_depsgraph_get()
    return np.asarray(cam.calc_matrix_camera(g, x=1280, y=720) @ cam.matrix_world.inverted()), g


def classify(ob, actor):
    # Exclude the elbow using the neutral cut of the wrist.
    m = ob.data
    h = m.attributes.new("from_hand", "FLOAT", "POINT")
    z = actor.art(np.array([v.co for v in m.vertices]))[:, 2]
    h.data.foreach_set("value", (z - actor.block.wrist[2]).astype("f"))
    for m in ob.modifiers:
        if m.type == "SUBSURF":
            m.levels = m.render_levels


def split(ob, g):
    m = ob.evaluated_get(g).data
    from sweep_tankard import sample_groups

    groups = sample_groups(ob, m, ".L")
    height = np.empty(len(m.vertices), "f")
    m.attributes["from_hand"].data.foreach_get("value", height)
    faces = np.empty((len(m.loop_triangles), 3), "i")
    m.loop_triangles.foreach_get("vertices", faces.ravel())
    tri = faces[(height[faces] > -12).all(1)]
    thumb = np.isin(tri, groups[0]).sum(1) >= 2
    return tri, thumb


def capture(ob, g, tris):
    me = ob.evaluated_get(g).data
    xyz = np.empty((len(me.vertices), 3), "f")
    me.vertices.foreach_get("co", xyz.ravel())
    from mathutils.bvhtree import BVHTree

    tree = BVHTree.FromPolygons(xyz, tris, all_triangles=True)
    count = sum(1 for i, j in tree.overlap(tree) if i < j and set(tris[i]).isdisjoint(tris[j]))
    return xyz, count


def mask(fn, ob, g, pixels, ids, q, matrix):
    proj = matrix @ np.asarray(ob.evaluated_get(g).matrix_world)
    tri, thumb = ids
    p = q @ proj[:, :3].T + proj[:, 3]
    points = np.zeros((len(q), 4), "f")
    points[:, :2] = p[:, :2] / p[:, 3, None] * [640, -360] + [640, 360]
    points[:, 2] = 1 / p[:, 3]
    pixels.fill(0)
    cover.draw(fn, pixels, points, tri[~thumb], 1)
    full = pixels[:, :, 1] > 0
    cover.draw(fn, pixels, points, tri[thumb], 2)
    # Length of the thumb beyond the palm and visible pixels among its faces.
    outside = (pixels[:, :, 1] == 2) & ~full
    gap = 0
    if outside.any():
        i, j = np.where(outside)
        valid = full.any(1)[i]
        reach = np.argmax(full, axis=1)[i[valid]] - j[valid]
        gap = reach.max(initial=0)
    return int(outside.sum()), int((pixels[:, :, 1] == 2).sum()), int(gap)


def test(work, who, control, ticks=None):
    import bpy
    from location import camera
    from unittest.mock import patch
    from sweep_probe import takes, prepare

    t = next(x for x in takes(work, "19") if x.who == who)
    if control:
        with patch.object(wave, "adjust", lambda t: None), patch.object(
            wave, "fit", lambda a: None
        ):
            actor = prepare(t, work)
    else:
        actor = prepare(t, work)
    scene = bpy.context.scene
    scene.name = "19"
    cam = camera(scene)
    ob = actor.surfaces["Arm.L"]
    classify(ob, actor)
    fn = cover.load(work)
    buf = np.empty((720, 1280, 3), "f")
    ids = None
    lo, hi = CUTS[who]
    rows = []
    for i in ticks or (range(lo, hi + 1) if control else range(1, LENGTH + 1)):
        z = source_time(i, t.F, LENGTH)
        scene.frame_set(int(z), subframe=z - int(z))
        take = lo <= i <= hi
        m, g = view(cam, scene, i, z) if take else (None, bpy.context.evaluated_depsgraph_get())
        if ids is None:
            ids = split(ob, g)
        q, n = capture(ob, g, ids[0])
        metrics = mask(fn, ob, g, buf, ids, q, m) if take else (None, None, None)
        rows.append([i, n, *metrics])
        if i % 20 == 0 or n or take:
            print("THUMB", who, "control" if control else "current", *rows[-1], flush=True)
    return rows


def check(report):
    if (
        report["revision"] != wave.REVISION
        or report["fields"] != FIELDS
        or set(report["actors"]) != set(CUTS)
    ):
        raise ValueError("Both raised hands required")
    result = {}
    for who, (lo, hi) in CUTS.items():
        reading = []
        for kind in ("control", "current"):
            data = report["actors"][who][kind]
            if [r[0] for r in data] != (
                list(range(lo, hi + 1)) if kind == "control" else list(range(1, LENGTH + 1))
            ):
                raise ValueError((who, kind, "Use film exposure times"))
            silhouettes = []
            for i, n, outside, visible, width in data:
                if n != 0:
                    raise ValueError((who, i, "Check for joined fingers"))
                if lo <= i <= hi:
                    if not (0 <= outside <= visible and 0 < visible < 5000 and 0 <= width < 70):
                        raise ValueError("Look at the thumb in the camera")
                    silhouettes.append((outside, width))
                elif (outside, visible, width) != (None, None, None):
                    raise ValueError("Do not measure the reverse angle")
            reading.append(np.asarray(silhouettes))
        old, new = reading
        if np.any(new[:, 0] <= old[:, 0]) or new[:, 1].min() < 3 or new[:, 0].min() < 40:
            raise ValueError(("Retain the thumb across the gesture", who))
        result[who] = dict(
            edge_px=[int(new[:, 1].min()), int(new[:, 1].max())],
            unseen=[int((v[:, 0] == 0).sum()) for v in reading],
            silhouette_px=[int(v[:, 0].min()) for v in reading],
        )
    return result


def require(doc, rig):
    info = check(doc)
    for name, angles in wave.THUMB.items():
        expected = dict(zip(("roll_deg", "fan_deg", "lift_deg"), angles), drift_mm=0.0)
        if rig["19"]["actors"][name].get("wave_thumb") != expected:
            raise ValueError("Verify the hand in the rendered rig")
    b, p = [info[w] for w in wave.CAST]
    return (
        "[拇指外輪廓](kanpai-sweep-thumb.json)逐格對照主手掌與拇指的投影。"
        f"短髮女生原有 {b['unseen'][0]} 格、馬尾女生有 {p['unseen'][0]} 格的拇指完全落在其餘手掌和手指輪廓內。"
        "這兩個近景現在都能看到拇指突出。兩人各查左手 116 格，未檢出不相鄰的手部三角形相交。"
    )


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--ticks", type=int, nargs="+")
    opts = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    data = dict(
        revision=wave.REVISION,
        fields=FIELDS,
        actors={
            who: {
                kind: test(opts.work, who, kind == "control", opts.ticks)
                for kind in ("control", "current")
            }
            for who in wave.CAST
        },
    )
    opts.out.write_text(json.dumps(data, indent=1) + "\n")
    if not opts.ticks:
        print(check(data))
