"""Verify the joined 28d performance. Run with Python, after Blender probes."""

import argparse
from itertools import combinations, product
import json
from pathlib import Path
import numpy as np

from izakaya_motion import take, wrist_angles
from izakaya_lens import ALL, CUTS, features, project, project_features, mark
from joints import length
from toast_audit import sample, summary

F = 146


def spacing(bundles, arms):
    """Lower bound between envelopes. A zero requires a mesh-level review."""
    pairs = (
        ((n, m, i) for n, m in product(ALL, repeat=2) if n != m for i in (1, 2))
        if arms
        else ((n, m, 0) for n, m in combinations(ALL, 2))
    )
    checks = []
    for a, b, i in pairs:
        cup = bundles[a][:, 0]
        item = bundles[b][:, i]
        gap = np.maximum(cup[:, 0] - item[:, 1], item[:, 0] - cup[:, 1])
        mm = length(np.maximum(gap, 0)) * 1000
        k = int(mm.argmin())
        if not np.isfinite(mm).all() or mm[k] < 0.001:
            raise ValueError(f"Review overlapping envelopes: {a} vs {b} part {i}, tick {k+1}")
        checks.append(
            dict(
                actor=a,
                other=b,
                part=("cup", "arm.L", "arm.R")[i],
                frame=k + 1,
                lower_bound_mm=float(np.floor(mm[k] * 1000) / 1000),
            )
        )
    return dict(
        pairs=len(checks),
        checks=len(checks) * F,
        closest=min(checks, key=lambda x: x["lower_bound_mm"]),
    )


def validate(entry, face):
    actor = entry["actor"]
    post = entry["surface"]
    if post["samples"] != F or post["layers"]["frames"] != F:
        raise ValueError(f"Incomplete take for {actor}")
    if len(post["sheet_pairs"]) != len(set(post["sheet_pairs"])) or not post["sheet_pairs"]:
        raise ValueError(f"Invalid layer coverage for {actor}")
    for key in (
        "self_intersections",
        "cup_intersections",
        "sleeve_intersections",
        "sheet_intersections",
    ):
        if post[key]:
            raise ValueError((actor, key, post[key]))
    remaining = {k: v for k, v in post["layers"]["stats"].items() if v[0]}
    if remaining:
        raise ValueError((actor, remaining))
    if (
        post["minimum_radial_clearance_mm"] < 0
        or max(post["peak_nearest_post_mm"]) >= 0.48
        or min(post["minimum_vertices_under_048mm"]) < 1
        or not 0 < post["distal_thumb_to_index_mm"][0] <= post["distal_thumb_to_index_mm"][1] < 1.0
    ):
        raise ValueError((actor, "grip clearance", post))
    if (
        face["eyes_tested"] != 2 * F
        or face["max_seam_mm"] >= 0.001
        or face["min_open_pupil_clearance_mm"] <= 0
        or face["relaxed_lip_gap_mm"] >= 0.4
        or face["lid_or_lip_issues"]
        or face["glasses"]
        or not all(face["eyes_closed_by_side"].values())
        or not all(face["eyes_open_by_side"].values())
        or face["glasses_tests"] != (730 if actor in ("Lead", "Senior") else 0)
    ):
        raise ValueError((actor, "eyes, glasses or mouth", face))
    cloth = entry["cloth"]
    if (
        entry["matrix_error"] >= 0.00006
        or cloth["frames"] != F
        or cloth["layers"] != 2
        or cloth["layer_mm"][0] <= 0
        or cloth["max_seam_mm"] > 0.01
        or not all(cloth["contacts"].values())
    ):
        raise ValueError((actor, "armature or cloth", cloth))


def movement(t, tag):
    """Swing from the metacarpals, residual twist after aligning the wrist to the forearm."""
    from joints import aim, mul, point, twist

    fore = t.at("Wrist" + tag) - t.at("Forearm" + tag)
    tail = "Twist" + tag
    wrist = t.R["Wrist" + tag]
    aligned = aim(mul(wrist, t.bone(tail)), fore) @ wrist
    roll = np.rad2deg(np.unwrap(twist(t.R[tail], aligned, fore)))
    swing = wrist_angles(t, tag)[0]
    positions = point(t.world, t.at("Wrist" + tag))

    def peak(v):
        if not np.isfinite(v).all():
            raise ValueError((t.who, tag, "non-finite rotation or translation"))
        return round(float(np.abs(v).max()), 4)

    # Evaluate velocity changes with the same camera on three adjacent
    # samples. A cut must never register as an impulsive hand movement.
    acceleration = []
    for i in range(2, t.F):
        if t.who in mark(i)[3]:
            pixels = project(i, positions[i - 2 : i + 1]) * [1280, 720]
            acceleration.append(length(np.diff(pixels, 2, axis=0))[0])
    return dict(
        peak_bend_deg=peak(swing),
        peak_twist_deg=peak(roll),
        peak_bend_step_deg=peak(np.diff(swing)),
        peak_twist_step_deg=peak(np.diff(roll)),
        peak_camera_fixed_second_difference_px=peak(np.asarray(acceleration)),
    )


def sections(source, held):
    q = json.loads(source.read_bytes())
    for key, sign in (("grip", held), ("free", ".L" if held == ".R" else ".R")):
        r = q[key]
        at = np.asarray(r["offsets_mm"])
        if (
            r["side"] != sign
            or r["samples"] != F
            or at.shape != (7,)
            or at[3] != 0
            or not np.all(np.diff(at) > 0)
        ):
            raise ValueError(f"Bad wrist samples in {source}")
        for dim in ("width_mm", "depth_mm"):
            limits = np.asarray(r[dim])
            if (
                limits.shape != (2, 7)
                or not np.all(np.isfinite(limits))
                or limits.min() <= 0
                or np.any(limits[1] < limits[0])
            ):
                raise ValueError((dim, sign, source))
        for field in ("peak_center_change_mm", "peak_width_change_mm", "peak_depth_change_mm"):
            if not 0 <= r[field] < 0.25:
                raise ValueError((field, sign, source))
    return q


def geometry(work, cache):
    root = cache / "validation"
    actors = {}
    boxes = {}
    camera = {}
    for name in ALL:
        entry = json.loads((root / (name + ".json")).read_bytes())
        face = json.loads((cache / (name + "-face.json")).read_bytes())
        if entry["actor"] != name:
            raise ValueError(name)
        validate(entry, face)
        t = take(work, name)
        (tag,) = t.props
        if tag != entry["side"]:
            raise ValueError((name, tag))
        audit = summary(sample(t, tag))
        if any(entry["revised"][k] != v for k, v in audit.items()):
            raise ValueError(f"Rebake geometry for {name}")
        q = wrist_angles(t, tag)
        net = float(q[0].max())
        if (
            abs(net - entry["revised"]["peak_hand_deviation_deg"]) > 0.0006
            or net >= entry["original"]["peak_hand_deviation_deg"]
        ):
            raise ValueError(f"Wrist deviation for {name}")
        bounds = np.load(root / (name + ".npy")).reshape(F, 3, 2, 3)
        if not np.all(bounds[:, :, 0, :] < bounds[:, :, 1, :]):
            raise ValueError(f"Invalid bounds for {name}")
        boxes[name] = bounds
        free = ".L" if tag == ".R" else ".R"
        actors[name] = {
            **entry,
            "face": face,
            "hands": dict(grip=movement(t, tag), free=movement(t, free)),
            "sections": sections(cache / (name + "-section.json"), tag),
        }
        camera[name] = features(t)
    shots = {}
    corners = np.array(list(product(range(2), repeat=3)))
    for label, start, end, cast in CUTS:
        samples = []
        handle = []
        for i in range(start, end + 1):
            for n in cast:
                lo, hi = boxes[n][i - 1, 0]
                samples.extend(project(i, np.where(corners, hi, lo)))
                d = project_features(camera[n], i)
                handle.extend([d[k] for k in ("wrist", "handle", "eye")])

        def region(points):
            q = np.vstack(points)
            return np.round([q.min(0), q.max(0)], 5).tolist()

        box = region(samples)
        points = region(handle)
        if np.min(points) < 0 or np.max(points) > 1:
            raise ValueError((label, "subject out of frame", points))
        shots[label] = dict(
            frames=[start, end], cast=cast, glass_envelope=box, wrist_grip_eyes=points
        )
    return dict(
        shot="28d",
        fps=25,
        frames=F,
        actor_frames=F * len(actors),
        lining_tests=F * sum(len(x["surface"]["sheet_pairs"]) for x in actors.values()),
        actors=actors,
        units="Metres in the rig. Measurements in mm and degrees. Frame numbers start at 1.",
        wrist="3D angle from elbow to wrist versus wrist to average index through little MCP.",
        profiles="Seven cross sections in the moving wrist frame, edge intersections on the evaluated skin mesh. The centre is the midpoint of the projected bounds.",
        section_count=F * 7 * 2 * len(actors),
        grip="Max over time of nearest evaluated vertex to the post surface for each dominant skin group.",
        coverage="At integer frames. Arm self and opposite arm, cup vs own hands and sleeves, listed garment pairs. Excludes sewn edges and unlisted pairs. Not continuous collision detection.",
        separation="Lower bounds from world-space AABBs of the glass, handle, both arms and outside sleeve pieces.",
        cups=spacing(boxes, False),
        cups_vs_arms=spacing(boxes, True),
        composition="Conservative glass envelope and projected landmark centres in the 16:9 frame, origin upper left.",
        cameras=shots,
    )


def photography(folder):
    from izakaya_edit import receipts

    frames = receipts(folder)
    report = json.loads((folder / "production.json").read_bytes())
    setups = report["grooms"]
    if set(setups) != set(ALL):
        raise ValueError("Groom mismatch")
    for name, head in setups.items():
        samples = [r["hairs"][name] for r in frames]
        head.update(
            sampled_frames=len(samples),
            pairs=sum(x["audit_pairs"] for x in samples),
            peak_penetration_um=max(x["peak_after_um"] for x in samples),
            peak_input_um=max(x["peak_before_um"] for x in samples),
            above_50um=sum(x["over_50um"] for x in samples),
            above_100um=sum(x["over_100um"] for x in samples),
            frames_with_residual=sum(x["after"] > 0 for x in samples),
            refinements={int(x["frame"]): x["refinement"] for x in samples if "refinement" in x},
        )
    return dict(
        settings=report["settings"],
        grooms=setups,
        strands=sum(x["strands"] for x in setups.values()),
        total_points=sum(x["points"] for x in setups.values()),
        method="Loft guides and individual tapered collision segments in each groom. Sampling at the exposure midpoint. Overlap counts use the final candidate pairs, not a continuous proof.",
        render_seconds=sum(x["render_s"] for x in frames),
        preparation_seconds=sum(x["simulation_s"] for x in frames),
        peak_gib=max(x["ram_gib"] for x in frames),
        frames=[
            {k: r[k] for k in ("frame", "view", "camera_mm", "focus", "sha256")} for r in frames
        ],
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("cache", type=Path)
    p.add_argument("report", type=Path)
    p.add_argument("--photography", type=Path)
    args = p.parse_args()
    result = geometry(args.work, args.cache)
    if args.photography:
        result["production"] = photography(args.photography)
    args.report.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(
        "Verified",
        result["actor_frames"],
        result["cups"]["closest"],
        result["cups_vs_arms"]["closest"],
    )
