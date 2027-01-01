"""Point at the minute hand in the return from the extreme watch close-up.

The watch is worn on the left. Use the free right arm, rotate the hand
about the forearm, and let the index finish the aim over the wrist limit.
Both corrections are relative to the authored pose at each exposure.
"""

import numpy as np
from joints import (
    point,
    dot,
    aim,
    angle,
    around,
    unit,
    mul,
    length,
    lowpass,
    smooth,
    partial,
    twist,
)
from sweep_motion import hinge

REVISION = "minute hand v3"
HOLD = (54, 73)
# The dial lives in the scaled case under party.wristwatch.
MINUTE_PIN = 0.0058 + 0.8 * 0.04756


def pin(t):
    return point(np.linalg.inv(t.world) @ t.watch, np.array([0.0, 0.0, MINUTE_PIN]))


def resolve(
    sh,
    old,
    w,
    fwd,
    mcp,
    finger,
    dial,
    reach=(-0.181, 0.08, -0.202),
    pole=42.0,
    roll=36.0,
    tilt=30.25,
    arc=0.0725,
    away=0.067,
    times=(34.0, 54.0, 71.0, 101.0),
):
    if len(w) != 116 or len(dial) != 116:
        raise ValueError("Use the second watch performance")
    k = np.arange(1, len(w) + 1)
    start, hold, release, last = times
    lift = lowpass(
        smooth((k - start) / (hold - start)) * (1.0 - smooth((k - release) / (last - release))), 2
    )
    # Extend from below the other palm. During release, lead with a
    # small lowering of the wrist before returning to the relaxed pose.
    tau = lowpass(dial[np.clip(k, 49, 75) - 1], 7)
    offset = np.broadcast_to(reach, w.shape).copy()
    offset[:, 0] += 0.006 * np.sin((k - 62) * 0.22)
    offset[:, 2] += 0.004 * np.cos((k - 63) * 0.39)
    dest = w + lift[:, None] * (tau + offset - w)
    dest[:, 2] -= 4.0 * (0.033 + (arc - 0.033) * smooth((k - 60) / 12.0)) * lift * (1.0 - lift)
    dest[:, 0] -= away * 4.0 * lift * (1.0 - lift) * smooth((k - release + 4) / 10.0)
    a, b = length(old - sh), length(w - old)
    axis = unit(dest - sh)
    bend = mul(around(axis, np.radians(lift * pole)), old - sh)
    elbow = hinge(sh, dest, a, b, bend)
    # Build a frame from the axis through the first index knuckle.
    # Account for the offset of that line from the wrist.
    finger = unit(finger)
    near = mcp - w
    delta = near - dot(finger, near)[:, None] * finger
    square = dot(offset, offset) - dot(delta, delta)
    if np.any(square <= 0):
        raise ValueError("Watch inside the first knuckle")
    ray = delta + finger * np.sqrt(square)[:, None]
    spin = around(-offset, np.radians(np.full(len(k), roll)))
    turn = partial(spin @ aim(ray, -offset), lift)
    arm = dest - elbow
    trial = mul(turn, fwd)
    theta = angle(trial, arm)
    allowance = np.maximum(np.radians(tilt), angle(fwd, w - old))
    fraction = lowpass(np.maximum(0.0, 1.0 - allowance / np.maximum(1.0e-6, theta)), 2)
    hand = partial(aim(trial, arm), fraction) @ turn
    aimpoint = dest + mul(hand, near)
    swivel = aim(mul(hand, finger), tau - aimpoint)
    step = angle(mul(hand, finger), tau - aimpoint)
    swivel = partial(
        swivel, lowpass(np.minimum(lift, np.radians(27.0) / np.maximum(step, 1.0e-5)), 2)
    )
    return dest, elbow, hand, swivel, lift


def cue(t):
    if t.shot != "28b" or t.who != "Lead":
        return
    if not hasattr(t, "watch") or hasattr(t, "dial_cue") or ".R" in t.props:
        raise ValueError("Use a free right hand to point at the dial just once")
    sh, old, w = [t.at(k + ".R") for k in ("Arm", "Forearm", "Wrist")]
    mcp = t.at("Finger.2.1.R")
    tip = t.at("Finger.2.3.R", 1)
    fwd = t.at("Wrist.R", 1) - w
    dial = pin(t)
    dest, elbow, hand, finger, blend = resolve(sh, old, w, fwd, mcp, tip - mcp, dial)
    move = aim(w - old, dest - elbow)
    swivel = lowpass(twist(move, hand, dest - elbow), 2)
    t.place("Arm.R", aim(old - sh, elbow - sh) @ t.R["Arm.R"])
    for key, share in [("Forearm.R", 0.22), ("Twist.R", 0.74)]:
        t.place(key, around(dest - elbow, share * swivel) @ move @ t.R[key])
    t.place("Wrist.R", hand @ t.R["Wrist.R"])
    for digit in range(1, 6):
        frame = finger @ hand if digit == 2 else hand
        for k in range(1, 4):
            key = f"Finger.{digit}.{k}.R"
            t.place(key, frame @ t.R[key])
    ctrl = t.shoulders[".R"]
    ctrl.hinge += elbow - old
    ctrl.wrist_deg = np.degrees(angle(dest - elbow, mul(hand, fwd)))
    ctrl.error = length(t.at("Wrist.R") - dest)
    if ctrl.error.max() > 0.000001:
        raise ValueError("Watch signal missed its wrist target")
    axis = t.at("Finger.2.3.R", 1) - t.at("Finger.2.1.R")
    error = np.degrees(angle(axis, dial - t.at("Finger.2.3.R", 1)))
    lo, hi = HOLD
    peak = float(np.max(error[lo - 1 : hi]))
    if not peak < 5.0 or ctrl.wrist_deg.max() > 32.0:
        raise ValueError(("Check pointing direction and wrist", peak, ctrl.wrist_deg.max()))
    t.dial_cue = dict(revision=REVISION, worst_deg=round(peak, 4), hold=[lo, hi])
    return t.dial_cue


def confirm(info):
    if (
        not info
        or info.get("revision") != REVISION
        or info.get("hold") != list(HOLD)
        or not 0 <= info["worst_deg"] < 5.0
    ):
        raise ValueError("Use the index cue throughout 28b")
    return info
