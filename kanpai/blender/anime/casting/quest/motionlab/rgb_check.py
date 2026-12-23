"""Measure a known synthetic take, not a claim of accuracy on real people."""

import argparse
import json
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation

from motion_guide import B, Mapping, NAMES, source
from soma_bridge import SOMA_NAMES, skeleton, verify, NEUTRAL
from joints import T, angle, length, mul, unit

JOINTS = ("Arm", "Forearm", "Wrist", "Thigh", "Shin", "Foot")
PAIRS = ("shoulder", "elbow", "wrist", "hip", "knee", "ankle")
KEYS = [k + "." + tag for k in JOINTS for tag in "LR"]


def camera(t, fixed):
    if fixed:
        focus = np.broadcast_to([-0.812, -0.039, 0.887], (t.F, 3))
        delta, width, height, lens = [2.45, -6.48, 0.20], 1024, 576, 59.0
    else:
        focus = np.tile([0.062, -0.039, 0.869], (t.F, 1))
        focus[:, 0] += t.world[:, 0, 3]
        delta, width, height, lens = [2.86, -3.28, 0.246], 640, 720, 69.5
    forward = -unit(np.array(delta))
    right = unit(np.cross(forward, [0.0, 0.0, 1.0]))
    down = np.cross(forward, right)
    cv = np.stack((right, down, forward))
    return cv, focus + delta, width * lens / 36, np.array([width / 2, height / 2])


def reference(t, fixed):
    cv, at, focal, ctr = camera(t, fixed)
    scene = np.stack([t.world_at(k) for k in KEYS], 1)
    xyz = mul(cv, scene - at[:, None])
    return xyz[..., :2] / xyz[..., 2:] * focal + ctr


def neutral_ids(work):
    # Native77 omits only the virtual Root. Select by name, not guessed IDs.
    path = work / "neutral.npz"
    verify(path, NEUTRAL)
    with np.load(path, allow_pickle=False) as z:
        name = "t_pose_world__v0.2.0"
        ids = z[name + "__joint_names"].tolist()[1:]
        parents = z[name + "__parent_ids"][1:] - 1
    if not (len(ids) == 77 and ids[0] == "Hips" and parents[0] == -1):
        raise ValueError("Unexpected SOMA hierarchy")
    return ids, parents


def sampling(n, frames):
    # ffmpeg fps=30 samples the centres of the 30 Hz exposure intervals.
    source_index = np.floor((np.arange(frames) + 0.5) * 25 / 30).astype(int)
    unique = np.unique(source_index)
    if not np.array_equal(unique, np.arange(n)):
        raise ValueError((n, frames))
    return np.array([np.flatnonzero(source_index == i)[0] for i in unique])


def positions(t):
    return np.stack([t.at(k) - t.at("Pelvis") for k in KEYS], 1)


def recover(work, t, fixed, motion, at, camera_to_actor=None):
    """Retarget the estimated local rotations to the same bone lengths.

    The network's T-pose-relative axes need no extra joint-orient factors.
    Compare in the known camera basis. No frame-by-frame best fit or 3D
    ground-truth pose correction is applied.
    """
    ids, parents = neutral_ids(work)
    local = np.concatenate(
        (motion["global_orient"][at].reshape(-1, 1, 3), motion["body_pose"][at].reshape(-1, 76, 3)),
        1,
    )
    global_r = Rotation.from_rotvec(local.reshape(-1, 3)).as_matrix().reshape(-1, 77, 3, 3)
    for j, parent in enumerate(parents[1:], 1):
        if not 0 <= parent < j:
            raise ValueError("Non-topological pose")
        global_r[:, j] = global_r[:, parent] @ global_r[:, j]
    mapped = global_r[:, [ids.index(k) for k in SOMA_NAMES]]
    if camera_to_actor is None:
        cv, _, _, _ = camera(t, fixed)
        camera_to_actor = t.world[0, :3, :3].T @ cv.T
    else:
        if camera_to_actor.shape != (len(at), 3, 3):
            raise ValueError("Require camera rotations at the original presentation time")
        camera_to_actor = camera_to_actor[:, None]
    mapping = Mapping(t, skeleton(work / "joints.npy"))
    # Columns of R are the rest-relative joint axes in camera coordinates.
    r = camera_to_actor @ mapped @ B @ T(mapping.offset)
    by_name = {k: r[:, NAMES.index(k)] for k in set(NAMES)}
    by_name["Chest"] = r[:, 3]
    # Pure FK in character space. A twist segment shares the forearm axis.
    pos = {"Pelvis": np.zeros((len(at), 3))}
    for k, parent in t.parents.items():
        if not parent or k.startswith("Finger."):
            continue
        if k.startswith("Twist."):
            by_name[k] = by_name[parent]
        pos[k] = pos[parent] + mul(by_name[parent], t.rest[k][0] - t.rest[parent][0])
    return np.stack([pos[k] for k in KEYS], 1), by_name


def describe(error):
    def stats(e):
        return {
            k: round(float(v), 2)
            for k, v in zip(
                ("mean", "median", "p95", "peak"),
                (e.mean(), np.median(e), np.percentile(e, 95), e.max()),
            )
        }

    return dict(
        all=stats(error),
        by_joint={
            k: stats(error[:, 2 * i : 2 * i + 2])
            for i, k in enumerate(PAIRS[: error.shape[1] // 2])
        },
        by_side={k: stats(error[:, i]) for i, k in enumerate(KEYS[: error.shape[1]])},
    )


def observe(work, folder, fixed=False):
    t = source(work, "23", "Lead")
    ids, parents = neutral_ids(work)
    with np.load(folder / "keypoints.npz", allow_pickle=False) as z:
        digest = str(z["digest"])
        raw = z["points"]
    n = round(len(raw) * 25 / 30)
    at = sampling(n, len(raw))
    select = [ids.index(SOMA_NAMES[NAMES.index(k)]) for k in KEYS]
    kp = raw[at][:, select]
    uv = reference(t, fixed)[:n]
    err = length(kp[..., :2] - uv)
    report = dict(
        frames=n,
        samples_30hz=len(raw),
        source_rgb_sha256=digest,
        fixed=fixed,
        landmarks=KEYS,
        error_px=describe(err),
    )
    arrays = dict(xy_truth=uv, xy_detected=kp)
    if fixed and n == 50:
        # Inspect the same frames with and without the label correction.
        report["last_four_frames"] = [
            dict(
                frame=i + 1,
                left_ankle_px=round(float(err[i, 10]), 2),
                left_ankle_confidence=round(float(kp[i, 10, 2]), 3),
            )
            for i in range(46, 50)
        ]
    if (folder / "motion.npz").is_file():
        with np.load(folder / "motion.npz", allow_pickle=False) as z:
            if digest != str(z["digest"]):
                raise ValueError("RGB inputs differ")
            est, angles = recover(work, t, fixed, z, at)
            translation = z["transl"][at]
            if (work / "soles.npz").is_file():
                from rgb_feet import foot_cues

                report["foot_cues"] = foot_cues(work, t, est, angles, z["contact_logits"][at], ids)
        truth = positions(t)[:n]
        error3 = length(est - truth) * 1000
        report["root_relative_error_mm"] = describe(error3)
        if n >= 50:
            # The fixed camera ends at frame 50. Compare identical character
            # times while retaining the native temporal context of each solve.
            common = {"frames": [1, 50]}
            for unit, values in (("px", err[:50]), ("mm", error3[:50])):
                common[unit] = {
                    key: round(float(np.mean(x)), 2)
                    for key, x in [
                        ("all", values),
                        ("wrists", values[:, 4:6]),
                        ("ankles", values[:, 10:12]),
                        ("left_ankle_47_to_50", values[46:50, 10]),
                    ]
                }
            report["same_times"] = common
        for row in report.get("last_four_frames", []):
            row["left_ankle_mm"] = round(float(error3[row["frame"] - 1, 10]), 2)
        report["angle_mean_deg"] = {}
        for k, i in [("upper_arm", 0), ("forearm", 2), ("thigh", 6), ("shin", 8)]:

            def axis(q):
                return q[:, i + 2 : i + 4] - q[:, i : i + 2]

            report["angle_mean_deg"][k] = round(
                float(np.rad2deg(angle(axis(est), axis(truth))).mean()), 2
            )
        if fixed:
            cv = camera(t, fixed)[0]
            displacement = t.world_at("Pelvis")[n - 1] - t.world_at("Pelvis")[0]
            delta = cv.T @ (translation[-1] - translation[0])
            report["end_minus_start_camera_translation_m"] = dict(
                actual=displacement.round(4).tolist(), estimated=delta.round(4).tolist()
            )
        arrays.update(xyz_truth=truth, xyz_estimated=est)
    return report, arrays


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("work", type=Path)
    a.add_argument("folder", type=Path)
    a.add_argument("--fixed", action="store_true")
    args = a.parse_args()
    report, arrays = observe(args.work, args.folder, args.fixed)
    (args.folder / "errors.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print("Projection (px)", report["error_px"]["all"])
    if "root_relative_error_mm" in report:
        print("3D (mm)", report["root_relative_error_mm"]["all"], report["angle_mean_deg"])
