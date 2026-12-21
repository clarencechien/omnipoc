"""Inspect 30b walking on the editor's actual clock without rendering the scene.

Evaluate the 51-bone rig and both real subdivided shoes. Heights refer to the
support plane at z = 0, not the deforming top of the snow. This is kinematics,
not a pressure plate or a measurement of the body's physical centre of mass.
"""

import argparse
import json
from pathlib import Path
import sys

import bpy
import numpy as np

D = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(D))
from actor import Actor
from blocking import Take
from performer import bake
from studio import clear
from lasts import pair
from timeline import FPS, DURATIONS
from deliver import render_sources, take_inputs

TAGS = (".L", ".R")


def positions(obj, graph):
    ob = obj.evaluated_get(graph)
    points = np.empty((len(ob.data.vertices), 3), "f")
    ob.data.vertices.foreach_get("co", points.ravel())
    m = np.asarray(ob.matrix_world, float)
    return 1000.0 * (points @ m[:3, :3].T + m[:3, 3])


def measure(work, frequency):
    t = Take(work / "motion", "30b", "Lead")
    scene = clear()
    actor = Actor("Lead", shot="30b")
    pair(actor)
    bake(actor, t, props=False)
    scene.frame_end = t.F
    rig = actor.rig
    assert len(rig.pose.bones) == 51 and t.output == 145
    targets = {}
    for side in TAGS:
        group = "Foot" + side
        for label in ("Stacked heel", "Outsole"):
            parts = [o for o in rig.children if o.name.startswith(label) and o.vertex_groups.get(group)]
            assert len(parts) == 1, (side, label)
            ob = parts[0]
            targets[side, label] = ob
            for mod in ob.modifiers:
                if mod.type == "SUBSURF":
                    mod.levels = mod.render_levels
    heading = t.world[-1, :2, 3] - t.world[0, :2, 3]
    heading /= np.linalg.norm(heading)
    forefoot = {}
    world = []
    tracks = {s: [] for s in TAGS}
    for k in range((t.output - 1) * frequency + 1):
        j = 1.0 + k / frequency
        frame = 1.0 + (j - 1.0) * t.F / t.output
        scene.frame_set(int(frame), subframe=frame - int(frame))
        graph = bpy.context.evaluated_depsgraph_get()
        pose = rig.evaluated_get(graph)

        def xyz(name):
            return 1000.0 * np.array(pose.matrix_world @ pose.pose.bones[name].head)

        hip = xyz("Pelvis")
        world.append(hip)
        for side in TAGS:
            heel = positions(targets[side, "Stacked heel"], graph)
            sole = positions(targets[side, "Outsole"], graph)
            if side not in forefoot:
                station = sole[:, :2] @ heading
                forefoot[side] = station > (station.min() + station.max()) / 2
                assert 0.3 < forefoot[side].mean() < 0.7
            front = sole[forefoot[side]]
            # These mesh centroids follow the same material points regardless of
            # which edge is touching. Use horizontal motion only during flat stance.
            ankle = xyz("Foot" + side)
            thigh = xyz("Thigh" + side)
            knee = xyz("Shin" + side)
            a, b = knee - thigh, ankle - knee
            angle = np.degrees(
                np.arccos(np.clip(np.dot(a, b) / np.linalg.norm(a) / np.linalg.norm(b), -1, 1))
            )
            wrist = xyz("Wrist" + side)
            tracks[side].append(
                [
                    heel[:, 2].min(),
                    front[:, 2].min(),
                    *heel[:, :2].mean(axis=0),
                    *sole[:, :2].mean(axis=0),
                    *ankle,
                    *wrist,
                    angle,
                ]
            )
    return np.asarray(world), {s: np.asarray(v) for s, v in tracks.items()}


def intervals(mask):
    edges = np.flatnonzero(np.diff(np.r_[False, mask, False].astype(int)))
    return [(int(a), int(b)) for a, b in edges.reshape(-1, 2)]


def rounded(x):
    return round(float(x), 3)


def span(x):
    return [rounded(np.min(x)), rounded(np.max(x))]


def analyze(world, tracks, eps=2.0):
    displacement = world[-1, :2] - world[0, :2]
    axis = displacement / np.linalg.norm(displacement)
    lateral = np.array([-axis[1], axis[0]])
    feet = {}
    plants = []
    flat_masks = []
    for side, q in tracks.items():
        heels, soles = q[:, 0] <= eps, q[:, 1] <= eps
        flat = heels & soles
        flat_masks.append(flat)
        stance = []
        for a, b in intervals(flat):
            drift = []
            for xy in (q[a:b, 2:4], q[a:b, 4:6]):
                delta = xy[:, None] - xy[None, :]
                drift.append(np.linalg.norm(delta, axis=-1).max())
            start = a
            while start and (heels[start - 1] or soles[start - 1]):
                start -= 1
            end = b
            while end < len(q) and (heels[end] or soles[end]):
                end += 1
            stance.append(
                dict(
                    flat_edits=[a + 1, b],
                    near_floor_edits=[start + 1, end],
                    flat_frames=b - a,
                    heel_excursion_mm=rounded(drift[0]),
                    outsole_excursion_mm=rounded(drift[1]),
                    heel_only_before=int(np.sum(heels[start:a] & ~soles[start:a])),
                    sole_only_after=int(np.sum(~heels[b:end] & soles[b:end])),
                    start_at_edge=bool(start == 0),
                    end_at_edge=bool(end == len(q)),
                )
            )
            plants.append((a, side, float(np.median(q[a:b, 6:8] @ axis))))
        ankle = (q[:, 6:8] - world[:, :2]) @ axis
        wrist = (q[:, 9:11] - world[:, :2]) @ axis
        feet[side] = dict(
            flat_frames=int(np.sum(flat)),
            intervals=stance,
            max_heel_excursion_mm=max(r["heel_excursion_mm"] for r in stance),
            max_outsole_excursion_mm=max(r["outsole_excursion_mm"] for r in stance),
            knee_flexion_deg=span(q[:, 12]),
            heel_height_mm=span(q[:, 0]),
            sole_height_mm=span(q[:, 1]),
            same_side_wrist_ankle_correlation=rounded(np.corrcoef(ankle, wrist)[0, 1]),
            wrist_fore_aft_mm=rounded(np.ptp(wrist)),
        )
    plants.sort()
    # Both feet start down. Use changes of stance during the shot for cadence.
    full = [p for p in plants if p[0] > 0]
    assert all(a[1] != b[1] for a, b in zip(full, full[1:]))
    length = np.diff([p[2] for p in full])
    beats = np.diff([p[0] for p in full])
    return dict(
        frames=len(world),
        fps=FPS,
        plane_z_m=0.0,
        flat_threshold_mm=eps,
        flat_definition="Both heel and forward half of the outsole have a minimum at or below threshold above support plane",
        displacement_definition="Maximum horizontal distance between mesh-centroid positions within each flat interval",
        limitations="Compressed snow, pressure and physical centre of mass are not measured. Pelvis is a motion reference.",
        flat_starts=[p[0] + 1 for p in plants],
        flat_sides=[p[1] for p in plants],
        step_length_mm=span(length),
        step_time_frames=span(beats),
        step_length_mean_mm=rounded(length.mean()),
        steps_min=rounded(60 * FPS / np.mean(beats)),
        distance_m=rounded(np.linalg.norm(displacement) * 0.001),
        pelvis_vertical_range_mm=rounded(np.ptp(world[:, 2])),
        pelvis_lateral_range_mm=rounded(np.ptp(world[:, :2] @ lateral)),
        both_flat_frames=int(np.sum(flat_masks[0] & flat_masks[1])),
        feet=feet,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--subsamples", type=int, choices=range(1, 9), default=4)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    work, out, n = args.work, args.output, args.subsamples
    detailed, curves = measure(work, n)
    world = detailed[::n]
    tracks = {side: q[::n] for side, q in curves.items()}
    assert len(world) == DURATIONS["30b"] and all(len(t) == len(world) for t in tracks.values())
    report = analyze(world, tracks)
    report.update(renderer_sha256=render_sources(), inputs=take_inputs(work, "30b"))
    report["multisample_hz"] = FPS * n
    report["roll_sensitivity"] = []
    for threshold in (1.0, 2.0, 4.0):
        rises = []
        falls = []
        for side, q in curves.items():
            heel, fore = q[:, 0] <= threshold, q[:, 1] <= threshold
            for i, j in intervals(heel | fore):
                if i == 0 or j == len(q):
                    continue
                flat = np.flatnonzero((heel & fore)[i:j])
                if not len(flat):
                    continue
                a = i + flat[0]
                b = i + flat[-1] + 1
                falls.append(1000.0 * np.sum(heel[i:a] & ~fore[i:a]) / (FPS * n))
                rises.append(1000.0 * np.sum(~heel[b:j] & fore[b:j]) / (FPS * n))
        report["roll_sensitivity"].append(
            dict(
                threshold_mm=threshold,
                full_stances=len(rises),
                heel_only_before_flat_ms=span(falls),
                forefoot_only_after_flat_ms=span(rises),
                median_heel_only_before_flat_ms=rounded(np.median(falls)),
                median_forefoot_only_after_flat_ms=rounded(np.median(rises)),
            )
        )
    starts = [j for j in report["flat_starts"] if j > 1]
    report["vertical_range_per_full_stride_mm"] = [
        rounded(np.ptp(world[i - 1 : j - 1, 2])) for i, j in zip(starts, starts[2:])
    ]
    print(
        "STRIDE",
        json.dumps({k: v for k, v in report.items() if k not in ("feet", "inputs")}),
        flush=True,
    )
    for name, foot in report["feet"].items():
        print(name, {k: v for k, v in foot.items() if k != "intervals"}, flush=True)
        for row in foot["intervals"][:2]:
            print(row, flush=True)
    with out.open("x") as f:
        print(json.dumps(report, indent=2), file=f)


if __name__ == "__main__":
    main()
