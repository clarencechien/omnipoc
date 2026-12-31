"""Keep a hand and a moving cuff together after the badge leaves the picture.

The left forearm is the moving frame of reference. The loaded shape of
the right hand is carried from it, so the gesture survives a step, a lean
or a change to the camera. Units are metres and radians at 25 fps.
"""

import numpy as np
from joints import unit, length, T, mul, aim, around, partial, smooth

PULL_MM = {"17": 37.2, "12": 58.0, "28b": 58.0}
WORKING = {(k, "Lead") for k in PULL_MM}
CONTACT = (56, 65)
AMOUNT = PULL_MM["17"] * 0.001
# Rotation and translation inside the forearm frame at the key pose.
TURN = (0.6511, 0.3289, -0.2638)
OFFSET = (0.0018, -0.03398, 0.00831)


def require_pull(shot, settings):
    from sweep_wrist import SHOTS as CLOSE, REVISION

    if shot in CLOSE and (
        not settings
        or any(
            not isinstance(item, dict) or item.get("right_shirt") != REVISION for item in settings
        )
    ):
        raise ValueError((shot, "The old sleeve has no fitted right cuff"))
    if shot in PULL_MM and (
        not settings
        or any(
            not isinstance(item, dict) or item.get("cuff_pull_mm") != PULL_MM[shot]
            for item in settings
        )
    ):
        raise ValueError((shot, "Do not mix the old sleeve and the coordinated roll"))


def index_pad(t, cap=101.0):
    """Share the bend across both knuckles without moving the pinch point."""
    from sweep_motion import hinge
    from joints import angle

    names = [f"Finger.2.{n}.R" for n in (1, 2, 3)]
    root, middle, end = [t.at(name) for name in names]
    pad = t.at(names[-1], 1)
    a, b, c = [t.L(key) for key in names]
    degrees = np.degrees(angle(middle - root, end - middle))
    # Bring the two bones out of the near-fold with a smooth knee.
    excess = degrees - cap
    wanted = degrees - np.where(
        excess < -4, 0, np.where(excess < 4, (excess + 4) ** 2 / 16, excess)
    )
    chord = np.sqrt(a * a + b * b + 2 * a * b * np.cos(np.deg2rad(wanted)))
    new_end = hinge(root, pad, chord, c, end - root)
    new_middle = hinge(root, new_end, a, b, middle - root)
    for name, start, stop in zip(names, (root, new_middle, new_end), (new_middle, new_end, pad)):
        change = aim(mul(t.R[name], t.bone(name)), stop - start)
        t.place(name, change @ t.R[name])
    if length(t.at(names[-1], 1) - pad).max() > 1.0e-6:
        raise ValueError("Index pad moved off target")


def relax_free_hand(t):
    """Do not carry the walking curl into the close-up of the loose wrist."""
    from handpose import Hand

    f = np.arange(1, t.F + 1)
    palm = t.R["Wrist.L"] @ T(Hand(t.who, 1, "30b", t.F).B)
    for d in range(2, 6):
        # Release the little finger a little later. Leave the recorded
        # side-to-side motion, nail roll and a fraction of the changing curl.
        wait = (d - 2) * 0.62
        loading = smooth((f - 42 - wait) / 11.0) * smooth((84 + wait - f) / 11.0)
        target = np.deg2rad(np.array([6.0, 20.0, 29.0]) + (d - 2) * np.array([1.65, 3.7, 4.8]))
        for j in range(3):
            k = f"Finger.{d}.{j+1}.L"
            axis = mul(T(palm), mul(t.R[k], t.bone(k)))
            current = np.arctan2(-axis[:, 0], -axis[:, 1])
            unbend = loading * (current - target[j]) * 0.82
            t.place(k, around(palm[:, :, 2], unbend) @ t.R[k])


def hold(t, turn=TURN, shift=OFFSET):
    from sweep_motion import hinge

    if (t.shot, t.who) != ("17", "Lead"):
        return
    f = np.arange(1, t.F + 1)
    engage = smooth((f - 42) / 14.0) * smooth((77 - f) / 12.0)
    t.roll = smooth((f - CONTACT[0]) / (CONTACT[1] - CONTACT[0]))
    origin = t.at("Wrist.L")
    axis = unit(t.at("Forearm.L") - origin)
    high = unit(np.cross(np.broadcast_to([0.0, -1.0, 0.0], axis.shape), axis))
    face = np.cross(axis, high)
    frame = np.stack((axis, face, high), axis=-1)
    ref = 59
    spin = np.array(turn, dtype=float)
    lift = frame @ around(spin, length(spin)) @ frame[ref].T
    w = t.at("Wrist.R")
    local = frame[ref].T @ (w[ref] - origin[ref]) + np.asarray(shift)
    goal = origin + mul(frame, local) + axis * ((t.roll - t.roll[ref]) * AMOUNT)[:, None]
    # The three folds rise slightly under the thumb as it travels
    # along the sleeve. Let the loaded hand follow that changing radius.
    correction = -0.00294 + 0.00417 * t.roll
    goal += (0.64 * face + 0.768 * high) * correction[:, None]
    target = w + (goal - w) * engage[:, None]
    sh = t.at("Arm.R")
    el = t.at("Forearm.R")
    elbow = hinge(sh, target, t.L("Arm.R"), length(w - el), el - sh)
    t.place("Arm.R", aim(el - sh, elbow - sh) @ t.R["Arm.R"])
    turnarm = aim(w - el, target - elbow)
    for name in ("Forearm.R", "Twist.R"):
        t.place(name, turnarm @ t.R[name])
    for name in t.parents:
        if name.endswith(".R") and name.startswith(("Wrist", "Finger")):
            r = t.R[name]
            diff = lift @ r[ref] @ T(r)
            t.place(name, partial(diff, engage) @ r)
    if length(t.at("Wrist.R") - target).max() > 1.0e-6:
        raise ValueError("Pinch drift")
    index_pad(t)
    relax_free_hand(t)
