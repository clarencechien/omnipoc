"""Verify the CPU retake's motion, skin, exposure and camera receipts."""

import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]

import grip_audit
from cheers_motion import take, BEATS
from grip_motion import take as last
from izakaya_audit import movement
from izakaya_lens import ALL
from joints import T, angle, length, mul, point
from toast_audit import sample, summary


def numbers(x):
    return np.round(np.asarray(x), 4).tolist()


def hand(t, tag):
    """Measure changes of hand shape independently of the camera or arm."""
    Tpost = T(t.props[tag][:, :3, :3])
    base = t.props[tag][:, :3, 3]
    cloud = np.stack(
        [t.at(f"Finger.{j}.{k}" + tag, int(k == 3)) for j in range(1, 6) for k in range(1, 4)],
        axis=1,
    )
    p = 1000 * mul(Tpost[:, None], cloud - base[:, None])
    wrist = mul(Tpost, t.at("Wrist" + tag) - base)
    if np.max(length(wrist - wrist[0])) > 1.0e-6:
        raise ValueError("Wrist slid in handle space")
    # Flexion in the real chain, not the orientation of the display bone.
    flex = []
    for j in range(1, 6):
        keys = [f"Finger.{j}.{k}" + tag for k in range(1, 4)]
        rays = [t.at(k, 1) - t.at(k) for k in keys]
        flex.append(np.rad2deg([angle(rays[0], rays[1]), angle(rays[1], rays[2])]).T)
    return p, np.stack(flex, axis=1)


def response(new, old):
    (tag,) = new.props
    np.testing.assert_array_equal(new.world, old.world)
    if tag not in old.props or new.F != 146 or new.who != old.who:
        raise ValueError("Mismatched capture or frame range")
    errors = []
    for k, parent in new.parents.items():
        if parent:
            errors.append(length(new.at(k) - new.joint(k)))
        if k.startswith(("Pelvis", "Thigh", "Shin", "Foot", "Toe")):
            np.testing.assert_array_equal(new.D[k], old.D[k])
    if np.max(errors) > 1e-6:
        raise ValueError("Broken hand, arm or spine joint")
    prior, _ = hand(old, tag)
    p, flex = hand(new, tag)
    side = movement(new, tag)
    previous = movement(old, tag)
    for k in ("peak_bend_deg", "peak_twist_deg", "peak_bend_step_deg"):
        if side[k] >= previous[k]:
            raise ValueError((new.who, k, "wrist regression"))
    by_digit = length(p[:, 2::3] - prior[:, 2::3])
    curl = np.ptp(flex, axis=0)
    if np.min(by_digit.max(axis=0)[1:]) < 0.3 or np.min(curl.max(axis=1)) < 0.085:
        raise ValueError((new.who, "insufficient finger articulation"))
    controls = ("look_x", "look_up", "smile", "jaw", "apple_l", "apple_r", "close_l", "close_r")
    values = np.stack([new.controls[k] for k in controls], 1)
    if np.min(np.ptp(values, axis=0)) < 0.1 or np.any(~np.isfinite(values)):
        raise ValueError((new.who, "frozen expression"))
    before = sample(old, tag)
    after = sample(new, tag)
    old_pose, new_pose = summary(before), summary(after)
    if new_pose["peak_shoulder_rise_mm"] >= old_pose["peak_shoulder_rise_mm"]:
        raise ValueError((new.who, "shoulder hike"))
    trajectory = length(
        point(new.world, new.at("Wrist" + tag)) - point(old.world, old.at("Wrist" + tag))
    )
    return dict(
        previous=previous,
        current=side,
        previous_pose=old_pose,
        current_pose=new_pose,
        peak_joint_gap_mm=round(1000 * float(np.max(errors)), 7),
        wrist_path_delta_mm=round(1000 * float(trajectory.max()), 3),
        tip_path_delta_in_post_mm=numbers(by_digit.max(axis=0)),
        joint_excursions_deg=numbers(curl),
        blink_frames=[
            (np.flatnonzero(new.controls[k] >= 0.995) + 1).tolist() for k in ("close_l", "close_r")
        ],
        launch_frame=BEATS[new.who][0],
        answer_frame=BEATS[new.who][2],
    ), dict(
        expressions=dict(labels=controls, values=numbers(values)),
        flexion_deg=numbers(flex),
        digit_tips_mm=numbers(p[:, 2::3]),
    )


def inspect(work, cache, film=None):
    # Reuse the full tri-phase collision tests and the earlier izakaya
    # baseline. Add an independent, like-for-like comparison with Grip.
    with patch.object(grip_audit, "take", take), patch.object(grip_audit, "previous", last):
        report, tracks = grip_audit.inspect(work, cache, film)
    report["reference"] = (
        "Within actors, original and previous pose summaries retain the initial toast and "
        "izakaya baselines. previous_grip, retake.previous and tracks.previous use the "
        "published kanpai-grip-720p performance. All six retakes have the same 146 timestamps."
    )
    report["retake"] = {}
    tracks["finger_order"] = ["thumb", "index", "middle", "ring", "little"]
    tracks["finger_space"] = (
        "mm relative to the grip post. Angular excursions use adjacent phalanges."
    )
    for name in ALL:
        info, extra = response(take(work, name), last(work, name))
        report["retake"][name] = info
        tracks["actors"][name].update(extra)
        print(
            name,
            "previous -> current (deg)",
            info["previous"]["peak_bend_deg"],
            "->",
            info["current"]["peak_bend_deg"],
            "peak change in tip positions (mm)",
            info["tip_path_delta_in_post_mm"],
        )
    if film:
        from cheers_fibre import validate_projection, EXTENSION

        photo = report["photography"]
        affected = {}
        for actor, groom in photo["grooms"].items():
            for tick, refinement in groom["refinements"].items():
                validate_projection(refinement)
                if "root_projection" in refinement:
                    affected.setdefault(actor, []).append(tick)
        photo["root_projection"] = dict(source_sha256=EXTENSION, frames=affected)
        scripts = photo["settings"]["scripts"]
        for key in ("stage", "acting", "motion", "gesture", "cloth", "anatomy", "faces"):
            name = "cheers_" + key + ".py"
            if scripts[name] != grip_audit.sha(M / name):
                raise ValueError("Re-render after source change: " + name)
    return report, tracks


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("work", "cache", "report", "tracks"):
        p.add_argument(k, type=Path)
    p.add_argument("--photography", type=Path)
    opt = p.parse_args()
    result, tracks = inspect(opt.work, opt.cache, opt.photography)
    opt.report.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    opt.tracks.write_text(json.dumps(tracks, separators=(",", ":"), allow_nan=False) + "\n")
    print("Verified", result["exposure_samples"], "actor/exposure samples")
