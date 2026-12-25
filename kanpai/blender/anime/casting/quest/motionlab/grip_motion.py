"""28d. Weight transfer, scapular motion, forearm roll and a responsive grasp."""

from pathlib import Path

import numpy as np

from grip_load import distribute, recruitment, template, wrench
from izakaya_motion import (
    ACCENT,
    MOTIF,
    _counter,
    _curl,
    _ease,
    _held,
    _react,
    _song,
    oppose,
    palm_frame,
)
from joints import T, aim, around, bell, dot, frame, lowpass, mul, rigid, triangle, twist, unit, vec
from players import Performance
from toast_acting import acting
from toast_performance import _solve

rad = np.deg2rad
# Advance of the scapula before the hand (frames), lateral elbow sweep
# (mm), offset in forearm pronation (deg), recovery amplitude.
RHYTHM = {
    "Bob": (3.65, 11.5, 3.35, 0.91),
    "Junior": (2.37, 13.8, 2.72, 1.17),
    "Lead": (3.0, 8.5, 2.24, 0.82),
    "Senior": (4.7, 9.0, 1.76, 0.74),
    "Pony": (2.83, 12.5, 3.62, 1.18),
    "Host": (3.94, 10.2, 2.41, 1.05),
}


def load_response(t, tag, sign, prepare, settle, answer, release):
    """Predict weight using the uncorrected prop path, then resolve both links."""
    lead, width, roll, recovery = RHYTHM[t.who]
    f = np.arange(t.F)
    w = wrench(t)
    shift = lambda curve, frames: np.interp(f + frames, f, curve)
    up = lowpass(np.tanh(w.velocity[:, 2] / 0.34), 12)
    brake = lowpass(np.tanh(-w.acceleration[:, 2] / 0.68), 18)
    cast = shift(up, lead + 1.3)
    catch = shift(brake, -1.92)
    base = t.R["Chest"]
    collar, upper, elbow, twist_bone, hand = (
        key + tag for key in ("Clavicle", "Arm", "Forearm", "Twist", "Wrist")
    )
    shoulder, hinge, wrist = [t.at(key) for key in (upper, elbow, hand)]
    fore = unit(wrist - hinge)
    prop = t.props[tag]
    palm, radial, inner = palm_frame(t, tag)
    # Keep the shoulder blade on a fixed radius pivot. A slight depression
    # precedes the rise. Protraction recedes when the far end stops moving.
    clav = mul(t.R[collar], t.bone(collar))
    neutral = mul(base, t.bone(collar))
    breathe = lowpass(mul(T(base), clav - neutral), 8)
    progress = t.lift
    lift = shift(progress, lead)
    reach = vec(
        0.0,
        -6.1 * cast + 3.7 * catch + 2.3 * release - 2.45 * shift(answer, lead),
        3.6 * cast
        - 1.9 * prepare
        - 3.8 * lift
        - 2.05 * catch
        + 2.6 * shift(answer, lead * 0.75)
        + 1.37 * settle,
    )
    gain = np.clip(t.L(collar) / 0.15, 0.86, 1.12)
    target = neutral + mul(base, breathe * [0.91, 0.86, 0.91] + reach * (0.001 * gain))
    t.place(collar, aim(clav, target) @ t.R[collar])
    hub = t.joint(upper)
    # The loaded hand lags the clavicle. Curved follow-through at the
    # elbow keeps the handle in view as the glass decelerates.
    arc = lowpass(np.sin(np.pi * np.clip(progress, 0, 1)), 6)
    drift = vec(
        sign * (width * (0.59 * arc + 0.24 * prepare) - 4.1 * catch + 4.0 * release),
        6.3 * prepare - 9.5 * up - 3.8 * shift(answer, -1.4) + 6.25 * release,
        -5.3 * prepare
        + 6.8 * shift(brake, -2.2)
        - 4.9 * shift(settle, -4.1)
        + recovery * (5.5 * shift(answer, -2.37) - 5.4 * release),
    )
    desired = lowpass(wrist + 0.62 * (hub - shoulder) + 0.001 * mul(base, drift), 23)
    outside = vec(
        sign * width * (0.79 * cast + 0.41 * lift + 0.30 * answer - 0.39 * release),
        -2.6 * up - 2.1 * prepare,
        -3.4 * cast + 5.1 * catch + 3.0 * settle,
    )
    pole = (hinge - shoulder) + 0.001 * mul(base, lowpass(outside, 7))
    a, b = t.L(upper), t.L(elbow) + t.L(twist_bone)
    new_elbow, tip = triangle(hub, desired, a, b, pole, straight=0.958)
    axis = unit(tip - new_elbow)
    # A small compliant arc. Control wrist side bend and flexion separately
    # using the actual four knuckle centres. Don't align the rig display bone.
    carry = aim(fore, axis)
    side = 0.75 * dot(radial, fore) + rad(
        0.62 * prepare + 0.77 * arc - 0.83 * catch + 0.47 * answer
    )
    fold = 0.79 * dot(inner, fore) + rad(
        recovery
        * (1.14 * up - 1.52 * shift(brake, -2.7) + 0.56 * shift(answer, -2) - 0.75 * release)
    )
    desired_palm = unit(fore - radial * side[:, None] - inner * fold[:, None])
    pronation = rad(
        sign
        * roll
        * (
            0.38 * prepare
            + 1.12 * shift(up, -1.1)
            - 0.46 * catch
            - 0.42 * lift
            + 0.46 * shift(answer, 1.4)
            + 0.81 * release
        )
    )
    rotation = around(axis, pronation) @ carry @ aim(palm, desired_palm)
    # Dampen the fast rotations that survive the two-link solve. Rebuild
    # an orthonormal handle frame before transporting all 15 phalanges.
    support = lowpass(rotation @ prop[:, :3, :3], 16)
    rotation = frame(support[:, :, 1], support[:, :, 2]) @ T(prop[:, :3, :3])
    _solve(t, tag, new_elbow, tip, rotation @ t.R[hand], desired)
    # Bring the skin along the radius with the distal forearm. Only axial
    # twist moves here. Bone lengths and the position of the hand stay fixed.
    wrist_basis = t.R[hand]
    aligned = aim(mul(wrist_basis, t.bone(twist_bone)), axis) @ wrist_basis
    residual = lowpass(np.unwrap(twist(t.R[twist_bone], aligned, axis)), 3)
    pivot = 0.23 + 0.15 * arc + 0.09 * answer
    t.place(twist_bone, around(axis, residual * pivot) @ t.R[twist_bone])
    # Carry the prop as part of the grasp. Its local transform relative to
    # the wrist must survive every change of the shoulder and elbow.
    t.props[tag] = rigid(
        rotation @ prop[:, :3, :3], t.at(hand) + mul(rotation, prop[:, :3, 3] - wrist)
    )
    t.holds[tag] = rotation @ t.holds[tag]


def grasp(t, tag):
    w = wrench(t)
    t.grip = distribute(t, w, template(t))
    drive = recruitment(t.grip)
    axis = t.props[tag][:, :3, 2]
    sign = 1 if tag == ".R" else -1
    # Use the measured phalanges and the calibrated wrap from the last
    # fitting. Each joint then gets a distinct delayed pressure response.
    _curl(t, tag)
    for j in range(1, 6):
        key = f"Finger.{j}.1" + tag
        ray = unit(t.at(key, 1) - t.at(key))
        contraction = drive[:, 1 + j] - 0.46
        rate = np.gradient(lowpass(contraction, 4))
        # Return the index and little finger toward the centre of the
        # post under load. The two middle digits follow different arcs.
        fan = [0.23, -0.78, -0.24, 0.35, 1.02][j - 1]
        spread = rad(fan * (contraction + 1.15 * rate))
        flexion = [-0.85, 0.94, 1.18, 1.05, 0.86][j - 1]
        lift = aim(ray, ray + axis * spread[:, None])
        for k, (gain, lag) in enumerate(((0.39, 1.8), (1.38, 0.73), (2.02, -0.76)), 1):
            key = f"Finger.{j}.{k}" + tag
            change = sign * flexion * (gain * contraction + lag * rate)
            t.place(key, around(axis, rad(change)) @ lift @ t.R[key])
    # Opposing thumb pad tracks the bent index through both loaded and
    # resting poses. Restore the shared guide curve for the next fit.
    saved = t.load
    t.load = 0.40 * saved + 0.34 * drive[:, 2] + 0.26 * drive[:, 3]
    oppose(t, tag)
    t.load = saved


def take(work, name):
    t = acting(Path(work), name)
    (tag,) = t.props
    sign = 1 if tag == ".L" else -1
    f = t.t * 25 + 1
    hi = ACCENT[name]
    _, _, _, _, _, answer, fall, _ = MOTIF[name]
    start = dict(Lead=12, Junior=9, Bob=25, Pony=17, Host=29, Senior=23)[name]
    load = bell(f - start, 6.87)
    settle = bell(f - hi, 6.82)
    reply = bell(f - answer, 8.71)
    release = _ease(f, fall, 150 + (t.index % 3) * 3)
    flight = 0.59 * lowpass(t.lift, 4) + 0.41 * _ease(f, start, hi - 1)
    _react(t, sign, flight, load, reply, settle)
    _held(t, tag, sign, flight, load, settle, reply, release)
    load_response(t, tag, sign, load, settle, reply, release)
    _counter(t, ".R" if tag == ".L" else ".L", -sign, flight, load, settle, reply, release)
    grasp(t, tag)
    _song(t, Performance(Path(work), "28d", name, "28d", keep=True).controls)
    t.check()
    return t
