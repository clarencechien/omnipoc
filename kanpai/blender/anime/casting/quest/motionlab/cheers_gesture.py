"""28d | The non-drinking hand responds to the other guest.

The actor's reach and hand capture remain the starting pose. A fresh IK
solve carries the supporting arm, while each finger follows on its own beat.
"""

import numpy as np

from izakaya_motion import palm_frame
from joints import aim, around, dot, lowpass, mul, triangle, unit
from toast_performance import _solve

# Actor-space wrist offset on the lift and at the answer in mm, roll change
# in degrees, and the time in frames that the other hand takes to respond.
SUPPORT = {
    "Bob": ((-59, 57, 17), (-29, 12, 21), 21, 4.3),
    "Junior": ((-16, -43, 56), (17, -17, 42), -12, 7.4),
    "Lead": ((12, 19, 39), (-12, -21, 38), -18, -2.5),
    # Clear the lower jacket panel on the open-hand side without
    # pushing the set-in sleeve against the front of the armhole.
    "Senior": ((-16, -2, -7), (6, -15, 25), 6, 6.1),
    "Pony": ((31, 32, 24), (26, 18, 27), -11, 1.7),
    "Host": ((-36, -37, 57), (-12, -17, 48), 25, -3.2),
}
# Total bend change at the tip and abduction at the root, from thumb to
# little finger. Stagger the progression in an open gesture or a loose curl.
DIGITS = {
    "Bob": ((-3, -15, -9, 6, 17), (4, 4.7, 1.0, -0.7, -3.2)),
    "Junior": ((4, -9, 5, 11, 16), (2, 3.0, 0.6, -0.3, -1.6)),
    "Lead": ((-5, -14, -8, -5, 1), (6, 4.9, 1.3, -0.5, -4.2)),
    "Senior": ((3, 4, 9, 15, 13), (2, 1.6, 0.3, -0.3, -1.7)),
    "Pony": ((2, -14, -4, 6, 11), (4, 2.9, 0.7, -0.4, -2.4)),
    "Host": ((-6, -16, -15, -10, -3), (7, 6.4, 1.7, -1.2, -4.9)),
}


def gesture(t, tag, flight, load, reply, release):
    mark, echo, roll, lag = SUPPORT[t.who]
    flex, splay = DIGITS[t.who]
    f = t.t * 25 + 1

    def offset(values, delay):
        return np.interp(f - delay, f, values)

    carry = offset(flight - 0.88 * release, lag)
    answer = offset(reply, lag * 0.55)
    ready = offset(load, lag * 0.5)
    w = lowpass(carry - 0.34 * ready, 9)
    q = lowpass(answer, 6)
    wrist = "Wrist" + tag
    upper, hinge, tip = [t.at(k + tag) for k in ("Arm", "Forearm", "Wrist")]
    old = unit(tip - hinge)
    change = 0.001 * (w[:, None] * np.array(mark) + q[:, None] * np.array(echo))
    goal = tip + mul(t.R["Chest"], change)
    a = t.L("Arm" + tag)
    b = t.L("Forearm" + tag) + t.L("Twist" + tag)
    elbow, hand = triangle(upper, goal, a, b, (hinge - upper) + 0.21 * change, straight=0.982)
    ray = unit(hand - elbow)
    turn = np.deg2rad(roll * (0.89 * w + 0.37 * offset(q, 2.1)))
    basis = around(ray, turn) @ aim(old, ray) @ t.R[wrist]
    _solve(t, tag, elbow, hand, basis, goal)
    # Spherical coordinates in the *current* free palm, including right-
    # handed poses. Lead the smaller finger pads into a curl, reversing
    # the order when opening the hand to greet someone.
    palm, index, inward = palm_frame(t, tag)
    for j, (angle, spread) in enumerate(zip(flex, splay), 1):
        delay = (j - 3) * 0.96 * np.sign(-angle)
        amount = 0.22 + 0.77 * offset(w, delay) + 0.35 * offset(q, delay + 1.33)
        anticipation = offset(ready, delay + 1) * 3.4
        for k, weight in enumerate((0.31, 0.79, 1.0), 1):
            key = f"Finger.{j}.{k}" + tag
            axis = unit(mul(t.R[key], t.bone(key)))
            bend = np.arctan2(dot(axis, inward), dot(axis, palm))
            opening = np.arcsin(np.clip(dot(axis, index), -1, 1))
            bend += np.deg2rad(weight * (angle * amount + anticipation))
            opening += np.deg2rad(spread * amount * (1.15 - 0.15 * k))
            mid = palm * np.cos(bend)[:, None] + inward * np.sin(bend)[:, None]
            target = mid * np.cos(opening)[:, None] + index * np.sin(opening)[:, None]
            t.place(key, aim(axis, target) @ t.R[key])
