"""Blind geometry diagnostics and a matched no-neural-inbetweens control."""

import argparse
from contextlib import redirect_stdout
import io
import json
from pathlib import Path

import numpy as np

from motion_guide import CAST, NAMES, Mapping, source
from apply_take import load, save, source_digest
from direct import torso, arms
from joints import T, mul, length, angle, rotvec, point
from plant import legs, step_in, gaps
from soma_bridge import skeleton


def control(work, shot, who, rest, soles):
    t = source(work, shot, who)
    grip = None
    if shot == "23":
        grip = np.linalg.inv(t.world @ t.D["Wrist.R"]) @ t.case
        step_in(t, soles)
    mapping = Mapping(t, rest)
    original = t.R.copy()
    # Zero model residual at every sample. Retain the same authored marks,
    # swing filtering, whole-take leg solver, grip and eye-line corrections.
    rot = np.stack([t.R[k] for k in NAMES], 1)
    legs(t, mapping, soles, t.at("Pelvis"), rot, np.zeros((t.F, 4)))
    torso(t, original, rot, True)
    arms(t, original, rot, grip, True)
    t.audit()
    return t


def stats(t, soles):
    def angular(family):
        speeds = []
        acc = []
        for k, r in t.R.items():
            if k.split(".")[0] in family:
                dr = np.rad2deg(rotvec(r[1:] @ T(r[:-1])))
                speeds.extend(length(dr))
                acc.extend(length(np.diff(dr, axis=0)))
        return dict(
            peak_deg_per_frame=float(max(speeds)),
            p95_speed_change_deg_per_frame2=float(np.percentile(acc, 95)),
        )

    result = {
        name: angular(bones)
        for name, bones in [
            ("upper_arm", ["Arm"]),
            ("forearm", ["Forearm"]),
            ("wrist", ["Wrist"]),
            ("thigh", ["Thigh"]),
            ("shin", ["Shin"]),
            ("chest", ["Chest"]),
        ]
    }
    heights = gaps(t, soles)
    result["both_airborne_frames"] = int(np.sum(heights.min(0) >= 0.003))
    result["peak_sole_lift_mm"] = float(heights.max() * 1e3)
    result["last_ankle_spacing_along_path_mm"] = float(
        abs(t.at("Foot.L")[-1, 1] - t.at("Foot.R")[-1, 1]) * 1e3
    )
    result["last_ankle_spacing_mm"] = float(length(t.at("Foot.L")[-1] - t.at("Foot.R")[-1]) * 1e3)
    result["peak_join_error_mm"] = float(
        max(length(t.joint(k) - t.at(k)).max() for k, p in t.parents.items() if p) * 1000
    )
    result["pelvis_height_range_mm"] = list(np.percentile(t.at("Pelvis")[:, 2], [0, 100]) * 1000)
    return result


def changes(x, y):
    out = {}
    for group in ["Wrist", "Arm", "Foot", "Shin", "Skull", "Pelvis"]:
        displacements = [length(x.at(k) - y.at(k)) for k in x.R if k.split(".")[0] == group]
        mm = np.stack(displacements) * 1.0e3
        out[group] = [float(np.mean(mm)), float(np.max(mm))]
    return out


def rounded(item):
    if isinstance(item, dict):
        return {k: rounded(v) for k, v in item.items()}
    if isinstance(item, (list, tuple)):
        return [rounded(v) for v in item]
    if isinstance(item, (float, np.floating)):
        return round(float(item), 4)
    return item


def evaluate(work, models):
    rest = skeleton(models / "joints.npy")
    with np.load(work / "soles.npz") as data:
        soles = dict(data)
    report, triplets = {}, {}
    for shot in CAST:
        verified = json.loads((work / ("check-" + shot + ".json")).read_text())
        for who in CAST[shot]:
            k = shot + "-" + who
            a = source(work, shot, who)
            with redirect_stdout(io.StringIO()):
                b = control(work, shot, who, rest, soles)
                c = load(source(work, shot, who), work)
            triplets[k] = [a, b, c]
            row = report[k] = dict(
                original=stats(a, soles),
                control=stats(b, soles),
                hybrid=stats(c, soles),
                blender=verified[who],
                original_to_hybrid_mean_max_mm=changes(a, c),
                control_to_hybrid_mean_max_mm=changes(b, c),
            )
            print(
                k,
                "arm / shin peaks (deg/tick), original, constraints, hybrid",
                [
                    tuple(
                        round(row[version][key]["peak_deg_per_frame"], 2)
                        for key in ("upper_arm", "shin")
                    )
                    for version in ("original", "control", "hybrid")
                ],
                "average model effect at wrist (mm)",
                round(changes(b, c)["Wrist"][0], 1),
            )
    return rounded(report), triplets


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("work", type=Path)
    a.add_argument("--models", type=Path)
    args = a.parse_args()
    report, takes = evaluate(args.work, args.models or args.work)
    for original, only_ik, combined in takes.values():
        save(only_ik, args.work / "control", source_digest(original))
    (args.work / "assessment.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
