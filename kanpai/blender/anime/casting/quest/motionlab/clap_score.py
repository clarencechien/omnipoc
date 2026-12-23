"""Recover upper-body timing in the original cake scene from decoded pixels."""

from pathlib import Path
import json
import argparse

import numpy as np
from clap_camera import FIRST, N, TIP_NAMES, calibration
from wrist_ik import retarget
from rgb_check import neutral_ids, source, KEYS, NAMES, SOMA_NAMES, sampling, recover, describe
from joints import length


def timing(truth, estimate, unit):
    # A minimum in wrist separation is a timing cue. It cannot prove palm contact.
    if truth.shape != (N,) or estimate.shape != (N,) or not np.isfinite(truth + estimate).all():
        raise ValueError("Expected one distance per frame")
    detected = [j for j in range(1, N - 1) if estimate[j - 1] > estimate[j] <= estimate[j + 1]]
    matches = []
    for i in range(1, N - 1):
        if truth[i - 1] > truth[i] and truth[i] <= truth[i + 1]:
            start = max(i - 4, 0)
            end = min(i + 5, N)
            j = start + int(estimate[start:end].argmin())
            matches.append(
                dict(
                    truth_frame=i + FIRST,
                    estimated_nearby_minimum=j + FIRST,
                    local_minimum=j in detected,
                    offset_frames=j - i,
                    actual=round(float(truth[i]), 3),
                    estimate_at_true_minimum=round(float(estimate[i]), 3),
                    minimum_estimate=round(float(estimate[j]), 3),
                )
            )
    return dict(
        units=unit,
        estimated_local_minima=[j + FIRST for j in detected],
        mean_absolute_error=round(float(np.abs(truth - estimate).mean()), 3),
        reference_separation=np.round(truth, 3).tolist(),
        estimate_separation=np.round(estimate.astype(float), 3).tolist(),
        minima=matches,
    )


def distances(seq):
    return length(seq[:, 4] - seq[:, 5])


def fingertips(uv, truth, detected, fingers, spread_mm):
    """Measure skeletal fingertips before and after aligning each wrist in 2D."""
    if truth.shape != (N, 2, 5, 2) or fingers.shape != (N, 2, 5, 3):
        raise ValueError("Expected all ten finger endpoints")
    err = length(truth - fingers[..., :2])
    relative = length((truth - uv[:, 4:, None]) - (fingers[..., :2] - detected[:, 4:, None, :2]))
    peak = np.unravel_index(err.argmax(), err.shape)
    report = dict(
        source="native77 detector only, not the separate EgoHand model",
        reference="Projected terminal bone endpoints, not outer skin",
        worst=dict(
            frame=FIRST + int(peak[0]),
            side="LR"[peak[1]],
            digit=TIP_NAMES[peak[2]],
            pixels=round(float(err.max()), 2),
        ),
    )

    def rounded(a):
        return round(float(a.mean()), 2)

    for key, mask in (
        ("all", np.ones(N, bool)),
        ("wrists_below_100mm", spread_mm < 100),
        ("wrists_above_200mm", spread_mm > 200),
    ):
        if not mask.any():
            raise ValueError("No frames in reference wrist distance category")
        report[key] = dict(
            frame_count=int(mask.sum()),
            mean_px=rounded(err[mask]),
            wrist_aligned_mean_px=rounded(relative[mask]),
            mean_px_by_digit={name: rounded(err[mask, :, i]) for i, name in enumerate(TIP_NAMES)},
            mean_detector_score=round(float(fingers[mask, ..., 2].mean()), 3),
        )
    return report


def observe_clap(work, folder, *, ik=False):
    ids, _ = neutral_ids(work)
    with np.load(work / "clap-reference.npz", allow_pickle=False) as ref:
        if ref["keys"].tolist() != KEYS[:6] or ref["tip_order"].tolist() != TIP_NAMES:
            raise ValueError("Inconsistent reference")
        uv, xyz, cv = ref["uv"], ref["xyz"], ref["camera_to_actor"]
        tips = ref["uv_tips"]
    with np.load(folder / "keypoints.npz", allow_pickle=False) as z:
        digest = str(z["digest"])
        points = z["points"]
    at = sampling(N, len(points))
    select = [ids.index(SOMA_NAMES[NAMES.index(k)]) for k in KEYS[:6]]
    kp = points[at][:, select]
    ends = [
        [ids.index(side + "Hand" + digit + "End") for digit in TIP_NAMES]
        for side in ("Left", "Right")
    ]
    fingers = points[at][:, np.array(ends)]
    report = dict(
        shot="27",
        frames=N,
        first=FIRST,
        samples_30hz=len(points),
        source_rgb_sha256=digest,
        landmarks=KEYS[:6],
        error_px=describe(length(kp[..., :2] - uv)),
        wrist_spread_2d=timing(distances(uv), distances(kp[..., :2]), "px"),
        fingertips_2d=fingertips(uv, tips, kp, fingers, distances(xyz) * 1000),
    )
    arrays = dict(xy_truth=uv, xy_detected=kp, tip_truth=tips, tip_detected=fingers)
    if (folder / "motion.npz").is_file():
        # clap_camera verifies that both takes use exactly the same rest rig.
        t = source(work, "23", "Lead")
        with np.load(folder / "motion.npz", allow_pickle=False) as z:
            if digest != str(z["digest"]):
                raise ValueError("RGB inputs differ")
            identity = np.broadcast_to(np.eye(3), (N, 3, 3))
            full, rot = recover(work, t, False, z, at, camera_to_actor=identity)
        estimate = full[:, :6]
        if ik:
            _, _, K, _ = calibration(np.arange(N))
            estimate, report["ik"] = retarget(t, rot, estimate, kp, K)
        # Only scoring needs the known placement of the character on set.
        estimate = estimate @ cv.transpose(0, 2, 1)
        report["root_relative_error_mm"] = describe(length(estimate - xyz) * 1000)
        centered = xyz - xyz[:, :2].mean(1, keepdims=True)
        centered_estimate = estimate - estimate[:, :2].mean(1, keepdims=True)
        report["shoulder_centered_error_mm"] = describe(length(centered - centered_estimate) * 1000)
        report["wrist_spread_3d"] = timing(distances(xyz) * 1000, distances(estimate) * 1000, "mm")
        # Also inspect the arm alone. Hips are out of frame in this close-up.
        actual_wrist = xyz[:, 4:6] - xyz[:, :2]
        est_wrist = estimate[:, 4:6] - estimate[:, :2]
        report["shoulder_to_wrist_error_mean_mm"] = round(
            float(length(actual_wrist - est_wrist).mean() * 1e3), 2
        )
        arrays.update(xyz_truth=xyz, xyz_estimated=estimate)
    return report, arrays


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("folder", type=Path)
    a = p.parse_args()
    data, _ = observe_clap(a.work, a.folder)
    if "wrist_spread_3d" in data:
        corrected, _ = observe_clap(a.work, a.folder, ik=True)
        (a.folder / "errors-ik.json").write_text(
            json.dumps(corrected, indent=2, allow_nan=False) + "\n"
        )
    (a.folder / "errors.json").write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    print(data["error_px"]["by_joint"])
    for mode in ("wrist_spread_2d", "wrist_spread_3d"):
        if mode in data:
            print(mode, data[mode]["mean_absolute_error"], data[mode]["minima"])
