"""Check the framed gesture on the way from the ID badge to the rolled sleeve.

Use the same head, vocal track, gaze and camera as the shot. Measure the
opaque eyeglass parts, not the illumination or the transparent lenses.
"""

import argparse, json, sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sweep_stage
from sweep_stationery import REACTION, PREVIOUS_LENS, REACTION_LENS, closeup

FIELDS = ["chin_clear_px", "screen_left_iris", "screen_right_iris"]
TICKS = range(REACTION[0], REACTION[1] + 1)


def samples(actor):
    meshes = [o for o in actor.anchor.children_recursive if o.type == "MESH" and not o.hide_render]
    (jaw,) = [o for o in meshes if o.name.startswith("Face | orbital")]
    base = [
        (1, o)
        for o in meshes
        if o.name.startswith(("Face | orbital", "Sclera.", "Upper lid margin"))
    ]
    base.extend(
        (2 + int("chestnut.L" in o.name), o) for o in meshes if o.name.startswith("Limbus |")
    )
    frames = [
        (4, o)
        for o in meshes
        if o.name.startswith(("Acetate rim", "Bridge", "Acetate end", "Rivet", "Hinge and"))
    ]
    if [key for key in (2, 3) if sum(j == key for j, _ in base) != 1] or len(frames) < 3:
        raise ValueError("Include both irises and all opaque rims")
    return jaw, base, frames


def measure(fn, graph, items, view):
    from sweep_collar import project

    jaw, base, frames = items
    face = jaw.evaluated_get(graph)
    points = np.empty((len(face.data.vertices), 3), "f")
    face.data.vertices.foreach_get("co", points.ravel())
    m = view @ np.asarray(face.matrix_world)
    clip = points @ m[:, :3].T + m[:, 3]
    if np.any(clip[:, 3] <= 0):
        raise ValueError("Invalid facial depth")
    room = float((1 + clip[:, 1] / clip[:, 3]).min() * 360)
    first = project(fn, base, graph, view, labels_only=True)[:, :, 1]
    second = project(fn, base + frames, graph, view, labels_only=True)[:, :, 1]
    return [round(room, 2), *[[int((v == k).sum()) for v in (first, second)] for k in (2, 3)]]


def record(work):
    import bpy
    from workplace import studio
    from workday import lead_in
    from performer import bake
    from actor import Actor
    import sweep_collar as c

    scene, cam = studio(False, "17")
    t = lead_in(work)
    sweep_stage.prepare(t, work)
    if np.any(t.vocal):
        from vowels import perform

        perform(t, t.vocal)
    actor = Actor(t.who, detail=0.883, shot=t.shot)
    actor.setup(parts=("face",))
    bake(actor, t, props=False)
    look = t.world_at("Skull", 1)
    items = samples(actor)
    fn = c.load(work)
    rows = []
    for i in TICKS:
        scene.frame_set(i)
        row = [i]
        for lens in (PREVIOUS_LENS, REACTION_LENS):
            closeup(cam, look[i - 1], i, lens)
            # Update the evaluated lens as well as the camera transform.
            bpy.context.view_layer.update()
            graph = bpy.context.evaluated_depsgraph_get()
            view = np.asarray(
                cam.calc_matrix_camera(graph, x=1280, y=720) @ cam.matrix_world.inverted()
            )
            row.append(measure(fn, graph, items, view))
        rows.append(row)
        print("EYES", *row, flush=True)
    return dict(initial=PREVIOUS_LENS, revised=REACTION_LENS, fields=FIELDS, rows=rows)


def check(doc):
    if (doc["initial"], doc["revised"], doc["fields"]) != (PREVIOUS_LENS, REACTION_LENS, FIELDS):
        raise ValueError("Use the tested lens move")
    rows = doc["rows"]
    if [r[0] for r in rows] != list(TICKS):
        raise ValueError("Check the entire reaction shot")
    lost = [[], []]
    for i, first, last in rows:
        for k, (jaw, left, right) in enumerate((first, last)):
            if not -50 <= jaw <= 190 or (k and jaw < 50):
                raise ValueError((i, "Keep the jaw in frame"))
            for total, remaining in (left, right):
                if not 0 <= remaining <= total < 12000:
                    raise ValueError("Count the same eye with and without the rim")
                if total > 0:
                    lost[k].append(100 * (total - remaining) / total)
                if i in (42, 43):
                    if total:
                        raise ValueError("Keep the two-frame blink")
                elif total < 350:
                    raise ValueError("Check the open eye")
    if not lost[0] or max(lost[0]) < 45 or max(lost[1]) > 6 or min(r[1][0] for r in rows) >= 0:
        raise ValueError("Reproduce the first frame and keep both eyes visible")
    return max(lost[0]), max(lost[1]), min(r[2][0] for r in rows)


def require(take, doc):
    previous, now, gap = check(doc)
    if not take["settings"] or any(
        p.get("stationery", {}).get("camera") != REACTION_LENS for p in take["settings"]
    ):
        raise ValueError("Check the hand-to-face cut")
    return (
        f"[第 17 鏡收起證件](kanpai-sweep-reaction.json)的 16 格，"
        f"鏡框遮住單眼虹膜的最高比例從 {previous:.1f}% 降至 {now:.1f}%。"
        f"下巴離畫面底部至少 {gap:.1f} 像素。"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    opts = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    data = record(opts.work)
    opts.out.write_text(json.dumps(data, indent=1) + "\n")
    print("DECISION", check(data))
