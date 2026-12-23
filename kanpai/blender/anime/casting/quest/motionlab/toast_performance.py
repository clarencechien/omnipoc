"""Standing toasts in 28d. Everything is in character-local metres, seconds and degrees."""

from pathlib import Path
import sys

import numpy as np

Q = Path(__file__).resolve().parents[1]
for source in (Q, Q.parent, Q.parent / "study"):
    if str(source) not in sys.path:
        sys.path.append(str(source))
from bones import side
from joints import (
    T,
    aim,
    angle,
    around,
    bell,
    dot,
    length,
    lowpass,
    mul,
    partial,
    rigid,
    triangle,
    twist,
    unit,
    vec,
    xr,
    yr,
    zr,
)
from players import Performance

rad = np.deg2rad

# Anticipation, first accent, answering gesture, upper arm rise, elbow opening
# outwards, forearm rise, lateral offset of glass, amount to release after the toast.
_TIMING = {
    "Lead": (0.52, 2.20, 3.38, 79, 24, 35, 0.014, 13),
    "Junior": (0.45, 2.09, 3.23, 71, 21, 32, 0.035, 10),
    "Senior": (1.02, 2.60, 3.84, 76, 19, 35, -0.012, 15),
    "Bob": (1.08, 2.48, 3.09, 82, 24, 33, 0.039, 19),
    "Pony": (0.63, 2.12, 3.39, 79, 22, 36, 0.041, 14),
    "Host": (1.14, 2.72, 3.93, 75, 20, 34, -0.018, 16),
}


def _ease(t, a, b):
    x = np.clip((t - a) / (b - a), 0.0, 1.0)
    return x * x * x * (10.0 + x * (-15.0 + x * 6.0))


def _timing(t, hand):
    # Keep part of the recorded lift, including the personal acceleration
    # profile. Hand, elbow and clavicle must not hit their marks together.
    now = t.t
    start, accent, reply, *_ = _TIMING[t.who]
    high = lowpass(t.at(hand)[:, 2], 14)
    rise = (high - high.min()) / max(np.ptp(high), 1.0e-8)

    def progress(lead):
        clock = now + lead
        return 0.72 * _ease(clock, start, accent) + 0.28 * np.interp(clock, now, rise)

    load = bell(now - start, 0.235)
    settle = bell(now - accent, 0.24)
    echo = bell(now - reply, 0.28)
    release = _ease(now, reply + 0.21, 5.87)
    return progress(0.14), progress(0), progress(-0.11), load, settle, echo, release


def _clavicle(t, tag, drive, unload):
    # Rotate around the sternoclavicular joint. Keep some inherited shoulder
    # motion, but do not let head tilt or the weight of a raised stein turn
    # into a shrug. The far arm still counters the weight.
    name = "Clavicle" + tag
    chest = t.R["Chest"]
    neutral = mul(chest, t.bone(name))
    delta = mul(t.R[name], t.bone(name)) - neutral
    if tag in t.props:
        size = np.clip(t.L(name) / 0.16, 0.82, 1.1)
        follow = vec(0, -0.007 - 0.030 * drive, 0.021 * drive - 0.008 * unload)
        delta = 0.23 * delta + size * mul(chest, follow)
    else:
        delta *= 0.68
    t.place(name, aim(neutral, neutral + lowpass(delta, 4)) @ chest)


def _solve(t, tag, elbow, tip, wrist, desired):
    # Carry the crease with the elbow hinge. Apply the rest of wrist roll
    # progressively through the forearm rather than twisting a single cuff.
    upper, fore, tail, hand = [name + tag for name in ("Arm", "Forearm", "Twist", "Wrist")]
    first, last = elbow - t.joint(upper), tip - elbow
    hinge = -unit(np.cross(first, last))
    swing = aim(t.bone(upper), first)
    ref = mul(swing, [1.0, 0.0, 0.0])
    ref = unit(ref - first * (dot(ref, first) / dot(first, first))[:, None])
    swivel = np.unwrap(np.arctan2(dot(unit(first), np.cross(ref, hinge)), dot(ref, hinge)))
    swivel -= 2 * np.pi * round(float(np.median(swivel)) / (2 * np.pi))
    arm = around(first, 0.60 * np.tanh(lowpass(swivel, 4))) @ swing
    base = aim(mul(arm, t.bone(fore)), last) @ arm
    aligned = aim(mul(wrist, t.bone(tail)), last) @ wrist
    roll = np.unwrap(twist(base, aligned, last))
    roll -= 2 * np.pi * round(float(np.median(roll)) / (2 * np.pi))
    roll = lowpass(roll, 3)
    t.place(upper, arm)
    t.place(fore, around(last, 0.29 * roll) @ base)
    t.place(tail, around(last, 0.86 * roll) @ base)
    # Transport all fifteen finger segments together. Their relative
    # transforms retain the measured squeeze or free-hand articulation.
    delta = wrist @ T(t.R[hand])
    t.place(hand, wrist)
    for name in t.parents:
        if name.startswith("Finger.") and name.endswith(tag):
            t.place(name, delta @ t.R[name])
    t.tips[tag] = t.at(hand)

    def degrees(values):
        return np.rad2deg([values.min(), values.max()]).round(2).tolist()

    error = round(float(length(t.at(hand) - desired).max() * 1000), 5)
    t.stats[tag].update(
        elbow_deg=degrees(angle(first, last)),
        wrist_deg=degrees(angle(last, t.at(hand, 1) - t.at(hand))),
        roll_deg=degrees(roll),
        target_change_mm=error,
    )
    t.solve_log[tag] = dict(
        peak_target_error_mm=error,
        peak_roll_deg=round(float(np.rad2deg(abs(roll).max())), 2),
    )


def _drink(t, s):
    tag = side(s)
    upper, fore, tail, hand = [name + tag for name in ("Arm", "Forearm", "Twist", "Wrist")]
    _, _, _, rise, spread, pitch, lateral, relax = _TIMING[t.who]
    lead, carry, push, load, accent, echo, release = _timing(t, hand)
    _clavicle(t, tag, lead - 0.26 * release + 0.11 * echo, load)
    shoulder = t.joint(upper)
    a, b = t.L(upper), t.L(fore) + t.L(tail)

    # Arc from a loaded elbow below the shoulder to the toast. The upper
    # arm follows the forearm up, with a soft bend even on the shorter rigs.
    up = rad(3 + (rise - 3) * push - 5 * load + 3 * accent + 5 * echo - relax * release)
    out = rad(15 + (spread - 15) * carry + 4 * np.sin(np.pi * carry) - 2 * release)
    slope = rad(
        5 + (pitch - 5) * lead - 3 * load + 1.8 * accent + 2 * echo - 0.26 * relax * release
    )
    across = rad(-9 * push - 4 * np.sin(np.pi * carry) + 2 * echo)
    arm = vec(s * np.sin(out), -np.cos(out) * np.sin(up), -np.cos(out) * np.cos(up))
    reach = vec(s * np.sin(across) * np.cos(slope), -np.cos(across) * np.cos(slope), np.sin(slope))
    # A hand-space correction for each build keeps the mug to the side of
    # the face. Re-project onto the two-link reach circle with the above
    # elbow as the pole, so these offsets cannot stretch the skeleton.
    swing = (lateral + 0.015) * carry + 0.014 * np.sin(np.pi * carry)
    desired = shoulder + a * arm + b * reach + vec(s * swing, 0.0, 0.0)
    elbow, tip = triangle(shoulder, desired, a, b, arm, straight=0.947)

    # Turn the anatomical palm toward the forearm before solving twist.
    # The post never slides through the hand. Cup tilt lags the thrust
    # then recovers a few degrees as the actor eases the weight back in.
    h = t.hands[tag]
    wrist0 = h.basis[0] @ h.B
    direction = mul(wrist0, t.bone(hand))
    target = tip - elbow
    yaw = np.arctan2(target[:, 0], -target[:, 1]) - np.arctan2(direction[0], -direction[1])
    tilt = rad(1.5 + 8.7 * push - 1.6 * release + 0.9 * echo)
    grip = zr(0.87 * yaw) @ xr(-tilt) @ yr(-s * rad(1.4 + 0.9 * accent))
    _solve(t, tag, elbow, tip, grip @ wrist0, desired)
    # Pivot the glass around the post to reveal the fingers in a three-quarter view.
    t.holds[tag] = grip @ zr(s * 0.30)
    t.props[tag] = rigid(t.holds[tag], t.at(hand) - mul(grip, h.off[0]))
    t.lift = carry


def _free(t, s):
    tag = side(s)
    upper, fore, tail, hand = [name + tag for name in ("Arm", "Forearm", "Twist", "Wrist")]
    old, target = t.at(upper), t.at(hand)
    _clavicle(t, tag, None, None)
    shoulder = t.joint(upper)
    desired = target + 0.33 * (shoulder - old)
    elbow, tip = triangle(
        shoulder, desired, t.L(upper), t.L(fore) + t.L(tail), t.at(fore) - old, straight=0.98
    )
    wrist = partial(aim(t.at(hand, 1) - target, tip - elbow), 0.30) @ t.R[hand]
    _solve(t, tag, elbow, tip, wrist, desired)


def performance(work: Path, who: str, *, improved=True):
    """Return the full 146-frame take, ready for performer.bake, at 25 fps."""
    t = Performance(Path(work), "28d", who, "28d", keep=True)
    if improved:
        s = 1 if ".L" in t.props else -1
        _drink(t, s)
        _free(t, -s)
        t.check()
    return t
