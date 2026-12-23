"""Asymmetrical, scored clapping for the Quest cast. Opt in via install()."""

from math import tau
import sys
import numpy as np

from motion_guide import Q
import celebrate
from bones import side
from joints import T, mul, smooth, vec, around, xr, yr, zr, length, unit, aim, angle, partial
from players import sweep, cross

STOCK = celebrate.applaud

# Striking hand, its share of the travel, hand spread, obliquity, character phase.
CASTING = {
    "Lead": (-1, 0.69, 0.142, 0.218, 0.92),
    "Junior": (-1, 0.72, 0.159, -0.186, 3.88),
    "Senior": (1, 0.65, 0.149, 0.158, 1.92),
    "Pony": (-1, 0.68, 0.137, -0.176, 5.3),
    "Bob": (1, 0.70, 0.132, 0.157, 2.7),
}

# Shot-local 25 Hz exposures. The birthday guest answers the main pulse
# with lighter pickups. The other four people keep independent cadences.
# Offscreen padding at either end keeps the lift and lowering continuous.
BIRTHDAY_BEATS = (
    -13,
    1,
    16,
    30,
    45,
    59,
    74,
    88,
    103,
    117,
    125,
    132,
    147,
    154,
    161,
    176,
    190,
    198,
    205,
    220,
    234,
    249,
    263,
    278,
    292,
    307,
)


def rhythm(count, rate, phase, seed, marks=None):
    """Integer contact times, a changing cadence and distinct takeoff and return."""
    if marks is None:
        ids = np.arange(-4, int(np.ceil(count * rate / 25)) + 5)
        ticks = (ids - phase / tau) * 25 / rate
        ticks += 1.46 * np.sin(0.914 * ids + seed) + 0.49 * np.sin(2.02 * ids + 0.6 * seed)
        ticks = np.rint(ticks).astype(int)
    else:
        ticks = np.asarray(marks, dtype=int) - 1
        ids = np.arange(len(ticks))
        if ticks[0] > 0 or ticks[-1] < count:
            raise ValueError("Beat marks must cover the take")
    if np.min(np.diff(ticks)) < 6:
        raise ValueError("Insufficient samples between strikes")
    frames = np.arange(count)
    i = np.searchsorted(ticks, frames, side="right") - 1
    elapsed = frames - ticks[i]
    duration = ticks[i + 1] - ticks[i]
    u = elapsed / duration
    accent = 0.943 + 0.154 * np.cos(1.514 * ids[i] + seed) + 0.066 * np.sin(2.751 * ids[i] + seed)
    if marks is not None:
        # Short strokes need less travel, not twice the hand speed.
        accent *= np.minimum(1.0, duration / 12.5)
    # The receiving palm yields a little after impact, reopens later.
    lead = 0.534 + 0.050 * np.sin(1.73 * ids[i] + seed)

    def arc(peak, power):
        half = np.where(u < peak, u / peak, (1.0 - u) / (1.0 - peak))
        return accent * np.sin(np.pi * 0.5 * half) ** power

    rebound = np.exp(-elapsed * 0.67) * np.sin(1.255 * elapsed)
    return arc(lead, 0.98), arc(lead + 0.059, 1.42), rebound, u, np.flatnonzero(elapsed == 0)


class Plane:
    """Use the existing palm probes in the oblique strike plane."""

    def __init__(self, t, basis):
        self.take = t
        self.who = t.who
        self.transform = T(basis)

    def at(self, k, j=0):
        return mul(self.transform, self.take.at(k, j))


def articulate(t, sign, rotation, opening, reaction):
    """Open the fingers on the return, then let the ends trail the palm."""
    tag = side(sign)
    wrist = "Wrist" + tag
    along = t.at("Finger.3.1" + tag) - t.at(wrist)
    across = t.at("Finger.5.1" + tag) - t.at("Finger.2.1" + tag)
    normal = unit(np.cross(along, across))
    bend = -sign * unit(across)
    out = {wrist: rotation @ t.R[wrist]}
    for d in range(1, 6):
        for j in range(1, 4):
            key = f"Finger.{d}.{j}" + tag
            if d == 1:
                change = around(normal, -0.13 * opening)
            else:
                curl = (0.027 * j + 0.011 * (d - 2)) * opening - 0.026 * j * reaction
                fan = 0.033 * (3.15 - d) * opening
                change = around(bend, curl) @ around(normal, fan)
            out[key] = rotation @ change @ t.R[key]
    return out


def applaud(t, weight, rate=2.36, phase=0.0, hold=False):
    if hold or not rate:
        # The birthday wish keeps both palms together.
        return STOCK(t, weight, rate, phase, hold)
    dominant, share, width, yaw, seed = CASTING[t.who]
    marks = BIRTHDAY_BEATS if t.shot == "27" and t.who == "Lead" else None
    strike, receive, bounce, phase_u, events = rhythm(t.F, rate, phase, seed, marks)
    lift = np.broadcast_to(weight, (t.F,))
    acting = sweep(lift, 0.64, 1.0)
    # Reuse the authored lift and table clearance at the entry and exit.
    # Use its closed pose for the palm anatomy and the two wrist anchors.
    STOCK(t, weight, 0.0, 0.0)
    left, right = t.at("Wrist.L"), t.at("Wrist.R")
    midpoint = 0.5 * (left + right)
    sway = np.sin(3.951 * t.t + seed)
    rocking = np.sin(2.457 * t.t + 0.83 * seed)
    lean = {"Junior": 0.087, "Pony": 0.084, "Bob": -0.054, "Lead": -0.062, "Senior": 0.025}[t.who]
    plane = zr((yaw + 0.052 * rocking) * acting) @ yr((lean + 0.038 * sway) * acting)
    axis = plane[..., 0]
    frame_shift = (
        vec(0.012 * rocking, -0.009 + 0.005 * sway, -0.022 + 0.012 * sway)
        - axis * (dominant * 0.022 * bounce[:, None])
    ) * acting[:, None]
    focus = midpoint + frame_shift
    params = []
    for sign in (-1, 1):
        tag = side(sign)
        hits = sign == dominant
        opening = (strike if hits else receive) * acting
        move = (share if hits else 1 - share) * width * opening
        # Stagger the fingers vertically and rotate the hands about the
        # normal so that the palms meet at different angles.
        pitch = (-0.110 if hits else 0.084) * acting + 0.023 * opening
        tilt = (-sign * (0.028 if hits else 0.036)) * opening
        r = plane @ xr(pitch) @ yr(tilt)
        hand = articulate(t, sign, r, opening, bounce * acting)
        delta = t.at("Wrist" + tag) - midpoint
        arrive = focus + mul(plane, delta)
        forward = -0.014 if t.who == "Senior" else 0.033 if hits else -0.009
        target = (
            arrive
            + sign * move[:, None] * axis
            + vec(0.0, forward * opening, (0.025 if hits else -0.014) * opening)
        )
        # The shoulder starts the return a fraction of a beat before the hand.
        lift_shoulder = (0.018 * np.sin(tau * (phase_u + 0.10)) + 0.014 * sway) * acting
        clav = "Clavicle" + tag
        t.place(clav, zr(sign * 0.053 * opening) @ yr(-sign * lift_shoulder) @ t.R[clav])
        pole = vec(
            sign * (0.182 + 0.084 * acting + 0.041 * opening),
            0.107 + 0.048 * opening,
            -0.957 + 0.09 * acting,
        )
        twirl = -sign * (20.0 * lift - 7.0 * acting + 2.6 * opening)
        params.append((sign, target, hand, pole, twirl))
    plane_view = Plane(t, plane)
    offset = np.zeros(t.F)
    target_gap = {"Junior": 9.78, "Lead": 9.99, "Senior": 4.68, "Pony": 7.73, "Bob": 5.32}[
        t.who
    ] * 0.001
    # During the reach from the table the thumb is still turning into
    # position. Give it a little room until the palms are fully raised.
    allowance = 0.0083 if t.who == "Senior" else 0.0032
    target_gap += allowance * sweep(lift, 0.998, 0.959)
    for k in range(3):
        for sign, target, hand, pole, twirl in params:
            t.solve_arm(
                sign,
                target + sign * offset[:, None] * axis,
                palm=hand["Wrist" + side(sign)],
                hand_map=hand,
                pole=pole,
                twirl=twirl,
            )
        gap = celebrate.palm_gap(plane_view)
        if k < 2:
            pad = np.maximum(0.0, target_gap - gap)
            touch = sweep(strike, 0.29, 0.015)
            offset += 0.5 * acting * (pad + touch * np.minimum(0.0, target_gap - gap))
    # Let the heel of the palm return toward the forearm during a broad
    # wind-up. Freeze that correction near impact to preserve pad contact.
    for sign in (-1, 1):
        tag = side(sign)
        wrist = "Wrist" + tag
        hand = t.at(wrist, 1) - t.at(wrist)
        arm = t.at(wrist) - t.at("Forearm" + tag)
        theta = angle(hand, arm)
        amount = np.maximum(0.0, 1 - np.deg2rad(34.0) / np.maximum(theta, 0.001))
        correction = partial(aim(hand, arm), amount * sweep(strike, 0.115, 0.38) * acting)
        for k in t.parents:
            if k == wrist or (k.endswith(tag) and k.startswith("Finger.")):
                t.place(k, correction @ t.R[k])
    t.clap_gap = celebrate.palm_gap(plane_view)
    t.clap_normal = axis
    t.impacts = [int(i + 1) for i in events if acting[i] > 0.995]


def install():
    celebrate.applaud = applaud
    if "finale" in sys.modules:
        sys.modules["finale"].applaud = applaud
