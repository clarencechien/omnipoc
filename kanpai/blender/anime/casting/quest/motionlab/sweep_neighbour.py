"""Redo the wardrobe inspection on the guest at the left of the picture.

Run in Blender with -- WORK OUTPUT. Isolate the guest as in sweep_collar.
Switch only his two shirt panels and the clavicular shape. The chair,
armature, camera, and the rest of the two-layer jacket remain identical.
The full-frame check at render time uses the actual cast and camera.
"""

from pathlib import Path
from types import SimpleNamespace
import argparse
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sweep_stage
from score import LENGTH
import sweep_collar as collar

FRAMES = {
    "12": (1, 11, 21, 32, 42, 53, 64, 75, 86, 97, 108, 117),
    "13": (1, 18, 28, 41, 55, 69, 86, 100, 110, 120, 130, 140, 141, 182, 247),
    "28b": (1, 12, 27, 54, 65, 73, 92, 102, 116),
    "28c": (1, 11, 21, 32, 42, 53, 64, 75, 86, 97, 108, 116),
}


def sample(work, shot):
    import bpy, location, party
    import numpy as np
    from sweep_probe import frame_contacts, prepare, surface, table_tree, takes
    from sweep_sections import source_time

    who = "Junior"
    t = next(t for t in takes(work, shot) if t.who == who)
    actor = prepare(t, work)
    table, _ = surface(t)
    contacts = {who: (actor, table, table_tree(table))}
    parts = collar.mark(actor)
    station = (collar.load(work), {who: parts})
    keys = [
        ob.data.shape_keys.key_blocks[name]
        for tag, ob in parts
        if tag in (collar.THROAT, collar.SHIRT)
        for name in ("Tuck" if tag == collar.SHIRT else "Clavicle under poplin",)
    ]
    if len(keys) != 3 or any(key.value != 1 for key in keys):
        raise ValueError((shot, "Check the yoke and the skin under both layers"))
    scene = bpy.context.scene
    scene.camera = cam = location.camera(scene, "Left seat")
    # At 13 and 28c the head sets only the focal distance, never the
    # direction. Disable DOF in the projector. Skip the watch-only insert.
    cam.data.dof.use_dof = False
    stand = SimpleNamespace(pose=lambda *args: None)
    stage = SimpleNamespace(
        players=stand,
        art=stand,
        drivers=[],
        effects=[],
        cam=cam,
        shot=shot,
        head={"Lead": np.tile([0, 0.68, 1.22], (t.F, 1))},
    )
    rows = []
    for i in FRAMES[shot]:
        if not collar.forward(shot, i) or t.F != LENGTH[shot]:
            raise ValueError((shot, i, "Check angle or source time"))
        now = source_time(i, t.F, LENGTH[shot])
        scene.frame_set(int(now), subframe=now - int(now))
        party.Party.goto(stage, i, (i - 1) / (t.F - 1))
        row = dict(tick=i)
        for version, value in (("first", 0), ("revised", 1)):
            for key in keys:
                key.value = value
            bpy.context.view_layer.update()
            row[version] = collar.read(station, scene, shot, i)[who]
        touch = frame_contacts(contacts, i)[who]
        if touch.get("touch") or touch.get("lap"):
            raise ValueError((shot, i, touch))
        rows.append(row)
    return rows


def validate(report):
    rows = report["shots"]
    if set(rows) != set(collar.SIDE) or report["guest"] != "Junior":
        raise ValueError("Check all four views of the left seat")
    for shot, ticks in FRAMES.items():
        if [r["tick"] for r in rows[shot]] != list(ticks):
            raise ValueError((shot, "Missing poses"))
        if not any(r["first"]["shirt_at_armhole"] > 0 for r in rows[shot]):
            raise ValueError((shot, "Could not detect the white shirt in the first fitting"))
        if not any(r["revised"]["neck"] > 0 for r in rows[shot]):
            raise ValueError((shot, "Guest never entered camera view"))
        for row in rows[shot]:
            if row["revised"]["shirt_at_armhole"] or row["revised"]["lower_neck"]:
                raise ValueError((shot, row))
    return sum(map(len, rows.values()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    report = dict(
        guest="Junior",
        projection=[1280, 720],
        fps=25,
        description="Unobstructed guest, nearest triangle at pixel centres. Neck counts also include visible skin above the seam.",
        shots={k: sample(args.work, k) for k in FRAMES},
    )
    print("CHECKED", validate(report))
    with args.out.open("x") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")
