"""Finger follow-through for the unoccupied hands in the jump.

The glass and wrist solves finish before this pass. Preserve the recorded
rotations and vary flexion on the empty side using the actor's own MCP row.
"""

import numpy as np
from joints import around, bell, dot, length, lowpass, unit

REVISION = "toast fingers v2"

# Centre of the first and second accents, phalanx turns in degrees from
# index to pinky, strength between accents, and digit lag (take frames).
# A minus sign means the finger opens.
PHRASE = {
    ("Lead", ".L"): (54, 121, (-11.0, -6.0, 13.0, 28.0), 0.30, 0.95),
    ("Junior", ".L"): (49, 114, (36.0, 49.0, 55.0, 54.0), 0.4, -0.86),
    ("Senior", ".R"): (61, 138, (-33.0, -22.0, 1.0, 23.0), 0.28, 1.28),
    ("Bob", ".L"): (57, 176, (-4.0, -13.0, -13.0, -10.0), 0.36, 1.55),
    ("Pony", ".R"): (53, 160, (-24.0, -28.0, -15.0, -7.0), 0.41, 0.81),
    ("Host", ".R"): (52, 158, (-4.0, 5.0, 11.0, 19.0), 0.27, -1.15),
    ("Host", ".L"): (61, 175, (5.0, -5.0, -2.0, 3.0), 0.22, 0.64),
}

ROLL = {"Lead": -38, "Junior": -11, "Senior": -18, "Bob": -13, "Pony": 13, "Host": 14}


def landing_angle(degrees):
    """Unfold an empty arm without a hard stop at the top of the jump.

    Keep a small response in the deepest flexion so that the arm still
    follows the body through the bounce. Degrees are relative to extension.
    """
    d = np.asarray(degrees, float)
    return np.maximum(0.0, d - 0.83 * 5.0 * np.logaddexp(0.0, (d - 104.0) / 5.0))


def turn(who, tag, ticks):
    """Articulate the four long digits a fraction of a beat apart."""
    first, second, degrees, base, delay = PHRASE[who, tag]
    phase = np.asarray(ticks, dtype=float)[..., None] - np.arange(4) * delay
    peak = bell(phase - first, 14.0) + 0.75 * bell(phase - first - 30, 11.0)
    echo = bell(phase - second, 20.0) + 0.63 * bell(phase - second - 54, 19)
    effort = base + (1 - base) * np.minimum(1.0, peak + echo)
    return effort * np.array(degrees)


def side_keys(tag):
    return [[f"Finger.{d}.{j}" + tag for j in (1, 2, 3)] for d in range(2, 6)]


def coordinates(t, tag):
    """Construct the plane of the palm from the four knuckles and wrist."""
    keys = side_keys(tag)
    s = 1 if tag == ".L" else -1
    row = unit(t.at(keys[0][0]) - t.at(keys[-1][0]))
    toward = t.at(keys[1][0]) - t.at("Wrist" + tag)
    back = unit(np.cross(row, toward))
    return row, -s * back, unit(np.cross(back, row))


def angles(t, tag):
    """Distal phalanx direction relative to the palm. Unwrap over time."""
    _, inside, forward = coordinates(t, tag)
    xyz = np.stack([t.at(d[-1], 1) - t.at(d[-1]) for d in side_keys(tag)], axis=1)
    hand = np.arctan2(dot(xyz, inside[:, None, :]), dot(xyz, forward[:, None, :]))
    return np.degrees(np.unwrap(hand, axis=0))


def ease(who, opening, change):
    # Limit extra flexion and release the acquired overcurl in the
    # original pinch as the hand lets go of its imaginary handle.
    lo = (opening - 12).clip(min=0)
    bound = 143 if who == "Pony" else 173
    hi = (bound - opening).clip(min=0)
    return lowpass(np.clip(change, -lo, hi) - 0.82 * (opening - bound).clip(min=0), 2)


def tips(t, tag):
    return np.stack([t.at(f"Finger.{d}.3" + tag, 1) for d in range(1, 6)], axis=1)


def empty(t, tag):
    """Distribute twist up the forearm. Preserve wrist position and bone lengths."""
    s = 1 if tag == ".L" else -1
    row, inside, _ = coordinates(t, tag)
    original = tips(t, tag)
    opening = angles(t, tag)
    frames = np.arange(t.F)
    change = turn(t.who, tag, frames + 1)
    active = np.max(abs(change), axis=1) / max(map(abs, PHRASE[t.who, tag][2]))
    roll = np.radians(s * active * ROLL[t.who])
    wrist = t.at("Wrist" + tag)
    low = wrist - t.at("Forearm" + tag)
    hand = around(low, roll)
    for bone, portion in (("Forearm", 0.13), ("Twist", 0.70)):
        key = bone + tag
        t.place(key, around(low, portion * roll) @ t.R[key])
    t.place("Wrist" + tag, hand @ t.R["Wrist" + tag])
    # Open the first web space independently. The thumb is not a fifth
    # copy of the long finger motion.
    thumb_lift = 13 if t.who in ("Lead", "Junior") else 7
    for j in (1, 2, 3):
        thumb = f"Finger.1.{j}" + tag
        t.place(thumb, hand @ around(inside, s * np.radians(thumb_lift * active)) @ t.R[thumb])
    moving = ease(t.who, opening, change)
    spacing = 1.46 if t.who in ("Lead", "Senior", "Bob") else 1.0
    for d, chain in enumerate(side_keys(tag)):
        fan = (-1.4, -1.1, 1.3, 2.7)[d] * active * spacing
        direction = hand @ around(inside, s * np.radians(fan))
        # Rotations in this rig are absolute. The three weights include
        # the inherited rotation from the proximal phalanx.
        for j, (weight, key) in enumerate(zip((0.45, 0.85, 1.0), chain, strict=True)):
            bend = np.interp(frames - 0.33 * j, frames, moving[:, d]) * weight
            t.place(key, direction @ around(row, -s * np.radians(bend)) @ t.R[key])
    shift = 1000 * length(t.at("Wrist" + tag) - wrist).max()
    offset = tips(t, tag) - original
    extra = 1000 * length(np.diff(offset, axis=0)).max()
    if not np.isfinite([shift, extra]).all() or shift > 0.001:
        raise ValueError((t.who, tag, "Unexpected moving wrist"))
    return dict(
        roll_deg=round(float(np.max(abs(np.degrees(roll)))), 3),
        anchor_mm=round(float(shift), 6),
        extra_step_mm=round(float(extra), 3),
        peak_offset_mm=round(float(length(offset).max() * 1000), 3),
    )


def play(t):
    if t.shot != "21":
        return
    if hasattr(t, "finger_release"):
        raise ValueError("Duplicate toast fingers")
    hands = tuple(tag for tag in (".R", ".L") if tag not in t.props)
    if set(hands) != {s for who, s in PHRASE if who == t.who} or not hands:
        raise ValueError((t.who, "Which hand holds the glass?"))
    t.finger_release = dict(revision=REVISION, arms={s: empty(t, s) for s in hands})


def check(people):
    expected = {name for name, _ in PHRASE}
    if set(people) != expected:
        raise ValueError("Missing a guest in the toast")
    for who, report in people.items():
        if report.get("revision") != REVISION:
            raise ValueError("Unrevised fingers")
        free = {s for name, s in PHRASE if name == who}
        if set(report["arms"]) != free:
            raise ValueError("Check the side carrying the mug")
        for item in report["arms"].values():
            if not (
                0 <= item["anchor_mm"] <= 0.001
                and 0 < item["peak_offset_mm"] < 150
                and 0 < item["extra_step_mm"] < 20
                and 0 < item["roll_deg"] <= abs(ROLL[who])
            ):
                raise ValueError((who, "Check the wrist and phalanges"))
    return REVISION
