"""Recombine the two walking passes without rerunning inference or touching the originals."""

import argparse
from copy import deepcopy
import json
from pathlib import Path

import numpy as np

from apply_take import load, save, source_digest
from assess import rounded, stats
from joints import T, aim, angle, length, mul, partial, rotvec, yr
from motion_guide import CAST, source
from plant import filtered


def protected(t, side):
    return (t.shot == "23" and side == ".R") or (t.who == "Bob" and side == ".L")


def limit(hand, direction, forearm):
    """Use the same wrist cone as direct.arms, without changing forearm roll."""
    ray = mul(hand, direction)
    amount = np.maximum(0.0, 1 - np.deg2rad(34.0) / np.maximum(angle(ray, forearm), 1e-6))
    return partial(aim(ray, forearm), amount) @ hand


def shoulder_turn(t, side):
    """Small whole-chain swing keyed to the coat in the departure scene."""
    if (t.shot, t.who, side) != ("30a", "Lead", ".L"):
        return None
    # The fingers skim the left coat front on 62-65. A measured 2 degrees
    # clears the original cloth. Ease into the correction with zero velocity
    # and acceleration at both ends, then re-simulate the moving garment.
    f = np.arange(1, t.F + 1)
    x = np.clip(np.minimum((f - 55) / 8, (72 - f) / 8), 0.0, 1.0)
    return yr(np.deg2rad(-2.15) * x**3 * (10 - 15 * x + 6 * x**2))


def compose(control, hybrid, passes=6, clearance=True):
    if (control.shot, control.who) != (hybrid.shot, hybrid.who) or not np.array_equal(
        control.world, hybrid.world
    ):
        raise ValueError("The two inputs must use the same actor and stage path")
    if passes < 0:
        raise ValueError("Invalid filter pass count")
    out = deepcopy(hybrid)
    # Rebuild in parent order. Rotations are in character axes, not parent-relative.
    for k in out.parents:
        base = control if k.split(".")[0] in ("Pelvis", "Thigh", "Shin", "Foot") else hybrid
        out.place(k, base.R[k], control.at(k) if k == "Pelvis" else None)

    for tag in (".L", ".R"):
        fore, wrist = "Forearm" + tag, "Wrist" + tag
        if protected(out, tag) or not passes:
            continue
        axis = out.at(wrist) - out.at(fore)
        hand = limit(filtered(hybrid.R[wrist], passes), out.bone(wrist), axis)
        out.place(wrist, hand)
        # Transport all phalanges as one hand. Local knuckle angles must not change.
        delta = hand @ T(hybrid.R[wrist])
        for k in out.parents:
            if k.startswith("Finger.") and k.endswith(tag):
                out.place(k, delta @ hybrid.R[k])
        out.solve_log[tag]["peak_wrist_deg"] = round(
            float(np.rad2deg(angle(mul(hand, out.bone(wrist)), axis)).max()), 2
        )
    if clearance:
        for side in (".L", ".R"):
            adjustment = shoulder_turn(out, side)
            if adjustment is not None:
                if protected(out, side):
                    raise ValueError("Do not move the case or wave with this correction")
                for k in out.parents:
                    if k.endswith(side) and k.split(".")[0] in (
                        "Arm",
                        "Forearm",
                        "Twist",
                        "Wrist",
                        "Finger",
                    ):
                        out.place(k, adjustment @ out.R[k])
    if out.shot == "23":
        # Carry the case with the new pelvis position. Preserve its complete grip transform.
        grip = np.linalg.inv(hybrid.world @ hybrid.D["Wrist.R"]) @ hybrid.case
        out.case = out.world @ out.D["Wrist.R"] @ grip
    out.audit()
    return out


def audit(control, hybrid, out):
    finger = [k for k in out.parents if k.startswith("Finger.")]
    tip = max(length(out.at(k, 1) - hybrid.at(k, 1)).max() for k in finger)

    def local(t, k):
        return T(t.R[t.parents[k]]) @ t.R[k]

    def gap(a, b):
        return float(np.abs(a - b).max())

    checks = {
        "foot_matrix": max(gap(control.D["Foot" + s], out.D["Foot" + s]) for s in (".L", ".R")),
        "finger_local_rotation": max(gap(local(hybrid, k), local(out, k)) for k in finger),
        "elbow_local_rotation": max(
            gap(local(hybrid, "Forearm" + s), local(out, "Forearm" + s)) for s in (".L", ".R")
        ),
    }
    for s in (".L", ".R"):
        turn = shoulder_turn(out, s)
        upper = hybrid.R["Arm" + s]
        checks["upper_arm" + s] = gap(upper if turn is None else turn @ upper, out.R["Arm" + s])
        if protected(out, s):
            w = "Wrist" + s
            checks["held_or_waving_hand_rotation"] = gap(out.R[w], hybrid.R[w])
        elif (
            np.max(
                angle(
                    mul(out.R["Wrist" + s], out.bone("Wrist" + s)),
                    out.at("Wrist" + s) - out.at("Forearm" + s),
                )
            )
            > np.deg2rad(34) + 1e-6
        ):
            raise ValueError("Wrist cone exceeded")
    if out.shot == "23":

        def grip(t):
            return np.linalg.inv(t.world @ t.D["Wrist.R"]) @ t.case

        checks["hand_to_case"] = gap(grip(hybrid), grip(out))
    if max(checks.values()) > 1e-6:
        raise ValueError(checks)
    return dict(max_finger_endpoint_shift_mm=float(tip * 1000), max_matrix_entry_error=checks)


def motion(t, soles):
    s = stats(t, soles)
    # Report free wrists separately so the amplitude of the deliberate wave
    # does not drown out abrupt changes in a relaxed hand.
    dv = []
    for side in (".L", ".R"):
        if not protected(t, side):
            r = t.R["Wrist" + side]
            omega = np.rad2deg(rotvec(r[1:] @ T(r[:-1])))
            dv.extend(length(np.diff(omega, axis=0)))
    return dict(
        free_wrist_p95=float(np.percentile(dv, 95)),
        all_wrists_p95=s["wrist"]["p95_speed_change_deg_per_frame2"],
        upper_arm_peak=s["upper_arm"]["peak_deg_per_frame"],
        shin_peak=s["shin"]["peak_deg_per_frame"],
    )


def study(work):
    dest = work / "layers"
    dest.mkdir(exist_ok=True)
    with np.load(work / "soles.npz") as z:
        soles = dict(z)
    report = dict(
        fps=25,
        units="peak in deg/frame, p95 in deg/frame^2",
        reference="hybrid upper body, IK control pelvis and legs",
        free_wrist_filter_passes=6,
        takes={},
    )
    for shot, cast in CAST.items():
        for who in cast:
            t = source(work, shot, who)
            before = source_digest(t)
            c = load(deepcopy(t), work / "control")
            h = load(t, work)
            out = compose(c, h)
            row = dict(
                control=motion(c, soles), hybrid=motion(h, soles), layered=motion(out, soles)
            )
            checks = audit(c, h, out)
            report["takes"][shot + "-" + who] = dict(
                frames=out.F, take=source_digest(out), **rounded(row), **checks
            )
            save(out, dest, before)
    (dest / "motion-layers.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    args = p.parse_args()
    study(args.work)
