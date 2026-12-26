"""28d | Six responses to the toast. Distances in metres, angles in degrees.

Start with the recorded performance and the constrained 28d grip. Author the
body, elbow path and finger silhouettes before solving the seven pad loads.
No time warping of the music, skin caches or already rendered pictures.
"""

from pathlib import Path

import numpy as np

from cheers_gesture import gesture
from cheers_acting import expression, listen
from grip_motion import (
    ACCENT,
    _counter,
    _ease,
    _held,
    _react,
    _song,
    acting,
    grasp,
    load_response,
    palm_frame,
)
from joints import aim, around, bell, lowpass, mul, partial, rigid, twist, unit, xr, yr, zr
from players import Performance
from toast_performance import _solve

rad = np.deg2rad

# First weight shift, width of the lift, time of the reply, release, emphasis
# of the second lift, outward sweep, change in elbow pitch, angle across the
# table, lateral rib-cage shift in degrees. Keep the anchor of the music edit.
BEATS = {
    "Bob": (21, 43, 85, 102, 0.63, -4.2, -5.2, -3.5, -1.65),
    "Junior": (14, 43, 78, 109, 0.80, 3.9, 3.8, 4.4, 1.36),
    "Pony": (14, 43, 76, 96, 1.04, -3.3, 2.8, -5.3, 1.88),
    "Host": (26, 44, 98, 114, 1.23, 5.6, -4.4, 4.1, -1.54),
    "Lead": (10, 45, 87, 111, 0.88, -2.2, 2.7, 3.4, 1.04),
    "Senior": (21, 48, 97, 115, 0.52, 1.4, -5.7, -4.5, -1.14),
}

# Additional lean toward the index, cupping of the ring finger and release
# of the little finger. The index remains under the thumb at all times.
SHAPE = {
    "Bob": (1.15, 0.85, 1.22),
    "Pony": (0.83, 1.23, 1.08),
    "Junior": (1.03, 1.01, 0.86),
    "Host": (0.79, 1.14, 0.73),
    "Lead": (1.10, 0.74, 1.03),
    "Senior": (0.73, 0.83, 0.67),
}


def carry(t, s, flight, prepare, reply, settle, release):
    """Let the ribs lead the cup while the hips and planted feet keep the capture."""
    _react(t, s, flight, prepare, reply, settle)
    f = t.t * 25 + 1
    offset = BEATS[t.who][-1]
    turn = np.interp(f + 4.5, f, flight)
    shift = np.interp(f - 3.7, f, reply)
    breath = np.sin(2.11 * t.t + 1.31 * t.index)
    pre = lowpass(prepare, 12)
    lean = offset * (0.72 * pre - 1.23 * turn + 0.83 * shift + 0.87 * release)
    pitch = 0.32 * breath - 0.59 * pre + 0.78 * turn + 0.66 * reply - 1.2 * release
    yaw = s * (0.79 * pre - 1.23 * turn + 1.35 * release) + 0.88 * offset * shift
    for key in t.parents:
        if key.startswith(("Pelvis", "Thigh", "Shin", "Foot", "Toe")):
            continue
        gain = {"Lumbar": 0.53, "Neck": 0.69, "Skull": 0.25}.get(key, 1.0)
        rot = zr(rad(gain * yaw)) @ yr(rad(gain * lean)) @ xr(rad(gain * pitch))
        t.place(key, rot @ t.R[key])


def arc(t, tag, s, flight, settle, reply, release):
    """Vary the reach by rotating two *fixed length* links and their pole."""
    *_, spread, height, cross, _ = BEATS[t.who]
    f = t.t * 25 + 1
    roll_in = np.interp(f + 3.25, f, flight)
    delayed = np.interp(f - 3.5, f, flight)
    mid = np.sin(np.pi * roll_in)
    upper, elbow, hand = [k + tag for k in ("Arm", "Forearm", "Wrist")]
    anchor, hinge, tip = [t.at(k) for k in (upper, elbow, hand)]
    pos = t.props[tag]
    # Start the sweep with the elbow. Allow the forearm to cross slightly
    # farther on the return, without tilting the glass through the same arc.
    az = s * spread * (0.82 * roll_in + 0.77 * mid - 0.38 * release - 0.30 * reply)
    elev = height * (0.93 * delayed + 0.26 * mid - 0.62 * release - 0.23 * reply)
    offset = s * cross * (0.87 * delayed - 0.71 * mid - 0.53 * release + 0.49 * reply)
    normal = unit(hinge - anchor)
    lateral = unit(np.cross(normal, [1.0, 0.0, 0.0]))
    start = around(lateral, rad(az)) @ xr(rad(-elev))
    # Negative rotation around a forward/downward arm's transverse axis
    # changes reach, rather than forcing an extension at the wrist.
    new_joint = anchor + mul(start, hinge - anchor)
    turn = zr(rad(offset)) @ xr(rad(-0.20 * elev))
    new_tip = new_joint + mul(turn, tip - hinge)
    _solve(t, tag, new_joint, new_tip, turn @ t.R[hand], new_tip)
    t.holds[tag] = turn @ t.holds[tag]
    t.props[tag] = rigid(turn @ pos[:, :3, :3], new_tip + mul(turn, pos[:, :3, 3] - tip))


def hinge(t, tag):
    """Distribute the last few degrees of bend and axial twist into the radius."""
    pose = t.props[tag]
    wrist, tail = "Wrist" + tag, "Twist" + tag
    base = t.at(wrist)
    fore = unit(base - t.at("Forearm" + tag))
    palm = palm_frame(t, tag)[0]
    # Relax the fold as an arm takes weight, preserve the smaller secondary
    # motion on the recovery. Move the drink and finger chain in lockstep.
    share = 0.14 + 0.14 * lowpass(t.load, 7)
    transfer = partial(aim(palm, fore), share)
    t.place(wrist, transfer @ t.R[wrist])
    for key in t.parents:
        if key.startswith("Finger.") and key.endswith(tag):
            t.place(key, transfer @ t.R[key])
    orient = aim(mul(t.R[wrist], t.bone(tail)), fore) @ t.R[wrist]
    twist_angle = np.unwrap(twist(t.R[tail], orient, fore))
    t.place(tail, around(fore, 0.32 * lowpass(twist_angle, 5)) @ t.R[tail])
    t.holds[tag] = transfer @ t.holds[tag]
    t.props[tag] = rigid(transfer @ pose[:, :3, :3], base + mul(transfer, pose[:, :3, 3] - base))


def cradle(t, tag, release):
    """Arc the visible knuckles, then let the pads turn back onto the post.

    Offsets are in the direction of the handle. The PIP and DIP change
    course independently: a single rotation at the base made straight bars.
    """
    up = t.props[tag][:, :3, 2]
    s = 1 if tag == ".R" else -1
    a, b, c = SHAPE[t.who]
    f = t.t * 25 + 1
    wait = f - ACCENT[t.who]
    # Profiles are absolute changes of the three link directions.
    levels = (
        (a, (1.82, -0.38, -2.74), (0.02, 0.30, 0.63)),
        (b, (0.37, -1.17, -1.53), (0.11, -0.34, 0.55)),
        (b, (-0.61, -1.17, 1.44), (-0.30, 0.64, 1.19)),
        (c, (-2.54, -1.36, 2.55), (-0.65, 0.14, 1.82)),
    )
    for j, (gain, slope, turn) in enumerate(levels, 2):
        lag = 0.95 * (j - 3)
        tension = np.interp(f - lag, f, lowpass(t.load, 4)) - 0.4
        drift = bell(wait - 5 - 2 * lag, 7.6) - 0.64 * bell(wait + 13 + lag, 9.3)
        shape = gain * (1 - 0.32 * tension + (0.16 if j != 5 else 0.36) * drift + 0.23 * release)
        for k, (delta, flex) in enumerate(zip(slope, turn), 1):
            key = f"Finger.{j}.{k}" + tag
            ray = unit(mul(t.R[key], t.bone(key)))
            lift = aim(ray, ray + up * rad(delta * shape)[:, None])
            curl = s * rad(flex * (gain + 0.46 * tension - 0.28 * drift))
            t.place(key, around(up, curl) @ lift @ t.R[key])


def take(work, name):
    t = acting(Path(work), name)
    (tag,) = t.props
    sign = 1 if tag == ".L" else -1
    f = t.t * 25 + 1
    hi = ACCENT[name]
    start, width, answer, fall, gain, *_ = BEATS[name]
    load = bell(f - start, 8.24)
    settle = bell(f - hi, 7.85)
    reply = gain * bell(f - answer, 10.28)
    release = _ease(f, fall, 153 + (t.index % 3) * 3)
    # Smooth the time derivative of the recorded path without resampling
    # the arms: this keeps the acceleration signal usable at 25 Hz.
    flight = 0.46 * lowpass(t.lift, 15) + 0.54 * _ease(f, start, start + width)
    carry(t, sign, flight, load, reply, settle, release)
    _held(t, tag, sign, flight, load, settle, reply, release)
    arc(t, tag, sign, flight, settle, reply, release)
    load_response(t, tag, sign, load, settle, reply, release)
    hinge(t, tag)
    _counter(t, ".R" if tag == ".L" else ".L", -sign, flight, load, settle, reply, release)
    gesture(t, ".R" if tag == ".L" else ".L", flight, load, reply, release)
    cradle(t, tag, release)
    grasp(t, tag)
    listen(t, hi, answer)
    _song(t, Performance(Path(work), "28d", name, "28d", keep=True).controls)
    expression(t, hi, answer)
    t.check()
    return t
