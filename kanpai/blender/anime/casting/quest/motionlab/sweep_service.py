"""Inspect the animated serving insert against the full tray and place settings.

Run inside Blender. All surfaces are evaluated after the shoulder and forearm
changes. Hands, tray and feet are measured separately from any sleeve contact.
"""

from pathlib import Path
import sys
import argparse
import json
import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_probe import prepare, arm_grain
from sweep_sections import upper_arm_margin
from inspect_service import (
    delivery,
    LAST_SERVICE_FRAME,
    surfaces,
    Surface,
    still_life,
    clip_margin,
    service_lens,
    compare,
    by_digit,
)
from joints import point, length


def run(work, dest):
    t = delivery(work)
    tips = [f"Finger.{i}.3{s}" for s in (".L", ".R") for i in range(1, 6)]
    digits = {k: point(t.world, t.at(k, 1)) for k in tips}
    actor = prepare(t, work)
    arm_grain(actor)
    upper = {tag: [] for tag in ("Arm.L", "Arm.R")}
    t.audit()
    drift = max(length(point(t.world, t.at(k, 1)) - v).max() for k, v in digits.items())
    scene = bpy.context.scene
    arms = surfaces(
        (k, v)
        for k, v in actor.surfaces.items()
        if k.startswith(("Arm.", "Indigo sleeve", "Inside turn-up", "Kitchen cuff"))
    )
    shoes = surfaces((v.name, v) for v in actor.rig.children if v.name.startswith("Outsole."))
    table, cake = still_life(scene)
    plate = next(v for name, v in cake.items() if "Arita | bone" in name)
    if len(arms) < 6 or len(shoes) != 2 or len(table) != 27 or len(cake) != 14:
        raise ValueError((list(arms), list(shoes), len(table), len(cake)))
    events = []
    tests = carried = 0
    slide = 0.0
    minimum = margin = sole = float("inf")
    prev = {}
    gap = {}
    finger_ids = {}
    for i in range(1, LAST_SERVICE_FRAME + 1):
        scene.frame_set(i)
        graph = bpy.context.evaluated_depsgraph_get()
        center = t.platter[i - 1]
        held = t.u[i - 1] <= 0.207
        carried += int(held)
        for name, surface in shoes.items():
            foot = Surface(*surface, graph)
            sole = min(sole, float(foot.lo[2]))
            if name in prev:
                slide = max(slide, float(length(foot.vertices - prev[name]).max()))
            prev[name] = foot.vertices
        for name, (obj, mesh) in arms.items():
            area = Surface(obj, mesh, graph)
            over = area.vertices[np.abs(area.vertices[:, 1]) < 0.55]
            if len(over):
                minimum = min(minimum, float(over[:, 2].min()) - 0.721)
            if name.startswith("Arm."):
                camera = service_lens(i, center)
                margin = min(margin, clip_margin(area, camera))
                arm = obj.evaluated_get(graph).data
                arc = np.empty(len(arm.vertices), "f")
                arm.attributes["cut_height"].data.foreach_get("value", arc)
                upper[name].append(upper_arm_margin(area.vertices, area.tri.polys, arc, camera))
                hits = area.self_hits()
                if hits:
                    events.append(dict(frame=i, name=name, self_intersections=hits))
            tests += compare(area, table, cake, center, name, i, events)
            if held and name.startswith("Arm."):
                if name not in gap:
                    finger_ids[name] = by_digit(obj, graph)
                    gap[name] = []
                # compare leaves the moving surface in plate-local space.
                gap[name].append(
                    [
                        min(plate.tree().find_nearest(v)[3] for v in area.vertices[g])
                        for g in finger_ids[name]
                    ]
                )
        if i % 10 == 0:
            print("TRAY", i, len(events), flush=True)
    bounds = {key: np.round(np.max(rows, axis=0) * 1e3, 3).tolist() for key, rows in gap.items()}
    proof = dict(
        shot=t.shot,
        visible=LAST_SERVICE_FRAME,
        carried=carried,
        pairs=tests,
        surfaces=list(arms),
        sole_height_mm=round(sole * 1e3, 4),
        sole_motion_mm=round(slide * 1e3, 5),
        near_plane_mm=round(float(margin) * 1e3, 3),
        upper_arm_behind_near_mm={
            name: dict(
                checked=len(samples),
                minimum=round(min(samples) * 1000, 3),
                at_tick=int(np.argmin(samples)) + 1,
            )
            for name, samples in upper.items()
        },
        board_mm=round(minimum * 1e3, 3),
        digit_shift_mm=round(float(drift) * 1e3, 6),
        plate_gap_upper_bounds_mm=bounds,
        intersections=events,
    )
    dest.write_text(json.dumps(proof, indent=2, allow_nan=False) + "\n")
    print(
        "PLATE",
        tests,
        "events",
        len(events),
        "lowest",
        minimum * 1e3,
        "sole",
        sole * 1e3,
        "digits",
        bounds,
        flush=True,
    )
    if (
        events
        or min(sole, minimum) < 0
        or drift > 1e-6
        or slide > 1.0e-5
        or margin < 0.006
        or any(
            len(samples) != LAST_SERVICE_FRAME or min(samples) <= 0 for samples in upper.values()
        )
        or len(bounds) != 2
        or max(max(x) for x in bounds.values()) > 1.0
    ):
        raise ValueError("Check the tray contact sheet")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("dest", type=Path)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    run(args.work, args.dest)
