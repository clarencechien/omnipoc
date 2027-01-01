"""Separate the guests' resting hands from the actual applause in the birthday scene.

Each side has its own breath, gesture and pick-up. Lengths stay on the
performer's rig. End the new pose before any paired-clap constraints engage.
"""

import numpy as np
from joints import T, aim, around, bell, length, mul, partial, smooth, unit, vec

REVISION = "cake support v3"
RETURN = {"Junior": 180, "Senior": 190}

# (turn palm down, settle, move back, move across, onset of release,
# first look, second look). Degrees, millimetres, one-based take frames.
REST = {
    ("Junior", ".R"): (62, 43, 15, 13, 145, 47, 114),
    ("Junior", ".L"): (40, 29, -7, -14, 150, 32, 99),
    ("Senior", ".R"): (46, 27, -6, 13, 159, 69, 126),
    ("Senior", ".L"): (64, 42, 19, -15, 154, 84, 139),
}


def action(who, tag, ticks):
    roll, drop, back, side, wake, first, second = REST[who, tag]
    f = np.asarray(ticks, dtype=float)
    weight = smooth((RETURN[who] - f) / (RETURN[who] - wake))
    outer = (who, tag) in (("Junior", ".R"), ("Senior", ".L"))
    glance = bell(f - first, 14 if outer else 18)
    breathe = bell(f - second, 19)
    lift = 0.68 * glance + 0.46 * breathe
    settle = smooth((f + 6) / 37)
    down = (0.75 + 0.25 * settle) * drop - (24 if outer else 42) * lift
    offset = vec(side * (1 + 0.29 * settle - 0.64 * glance), back - 19 * lift, -down)
    rotation = weight * (roll - (14 if outer else 22) * glance - 10 * breathe)
    return (
        weight,
        0.001 * weight[..., None] * offset,
        rotation,
        weight * (0.94 + 0.16 * settle - 0.48 * lift),
    )


# The middle and ring pads carry a little of the weight. Use the free
# pose at frame 83 to set the spacing. Roll, pitch and wrist clearance
# (degrees, degrees, mm) are fitted to the evaluated hand, not the bones.
REFERENCE = 83
LAND = {
    "Junior": (".R", -21.6, 5.0, 59.82, 27, 132, 170),
    "Senior": (".L", 31.6, 7.5, 71.53, 21, 141, 177),
}


def envelope(who, ticks):
    *_, down, up, free = LAND[who]
    return smooth((ticks + 8) / (down + 8)) * smooth((free - ticks) / (free - up))


def rest_hand(t):
    from joints import point
    from sweep_table import PUB_TABLE
    from sweep_motion import hinge

    tag, roll, pitch, height = LAND[t.who][:4]
    upper, fore, twist, wrist = [key + tag for key in ("Arm", "Forearm", "Twist", "Wrist")]
    frames = np.arange(1, t.F + 1)
    weight = envelope(t.who, frames)
    look, listen = REST[t.who, tag][-2:]
    glance = bell(frames - look, 14)
    inhale = bell(frames - listen, 20)

    ref = REFERENCE - 1
    basis = t.world[:, :3, :3]
    shoulder, before, w = [t.at(k) for k in (upper, fore, wrist)]
    raw = basis @ t.R[wrist]
    forward = unit(mul(raw[ref], t.bone(wrist)))
    across = unit(np.cross([0, 0, 1], forward))
    turn = around(across, np.radians(pitch)) @ around(forward, np.radians(roll))
    # Park between the chopstick rest and the left beer glass. Bring the
    # other guest closer to the cake and inside the moving frame.
    shift = [34, 3, 0] if tag == ".R" else [-44, -8, 0]
    target = point(t.world, w)[ref] + 0.001 * np.array(shift)
    target[2] = PUB_TABLE.top + height * 0.001
    # Roll slightly about the line through the two supporting pads. The
    # wrist follows the breath, while the index and thumb can move freely.
    pads = np.array(
        [mul(turn @ basis[ref], t.at(f"Finger.{i}.3" + tag, 1)[ref] - w[ref]) for i in (3, 4)]
    )
    pads[:, 2] = -0.001 * (height - 0.7)
    rocker = around(
        unit(pads[1] - pads[0]) * np.sign(roll), np.radians(1.96 * glance + 1.27 * inhale)
    )
    pivot = pads.mean(0)
    landing = target + pivot - mul(rocker, pivot)
    dest = w + weight[:, None] * (t.tolocal(landing) - w)
    elbow = hinge(shoulder, dest, t.L(upper), length(w - before), before - shoulder)
    t.place(upper, aim(before - shoulder, elbow - shoulder) @ t.R[upper])
    for key, share in ((fore, 0.29), (twist, 0.74)):
        t.place(
            key,
            around(dest - elbow, np.radians(roll * weight * share))
            @ aim(w - before, dest - elbow)
            @ t.R[key],
        )
    seated = rocker @ turn @ raw[ref]
    hand = partial(seated @ T(raw), weight) @ raw
    t.place(wrist, T(basis) @ hand)
    for digit in range(1, 6):
        extra = {1: -3.0 * inhale, 2: -5.8 * glance - 2.6 * inhale}.get(digit, 0.0)
        lift = around(across, np.radians(extra * weight))
        for joint in range(1, 4):
            key = f"Finger.{digit}.{joint}" + tag
            pose = T(raw) @ basis @ t.R[key]
            quiet = partial(pose[ref] @ T(pose), weight) @ pose
            t.place(key, T(basis) @ lift @ hand @ quiet)


def perform(t):
    if t.shot != "26" or t.who not in RETURN:
        return
    from sweep_motion import hinge

    if t.props or not hasattr(t, "clap_gap"):
        raise ValueError("Expected two free hands at the table")
    if t.F < RETURN[t.who] or np.any(t.clap_gap[: RETURN[t.who] - 1] < 0.014):
        raise ValueError("Adjust the pick-up to the first strike")
    t.waiting = REVISION
    ticks = np.arange(1, t.F + 1)
    for tag, s in ((".R", -1), (".L", 1)):
        hold, step, roll, curl = action(t.who, tag, ticks)
        upper, fore, twist, wrist = [key + tag for key in ("Arm", "Forearm", "Twist", "Wrist")]
        p, e, w = [t.at(key) for key in (upper, fore, wrist)]
        dest = w + mul(T(t.world[:, :3, :3]), step)
        elbow = hinge(p, dest, t.L(upper), length(w - e), e - p)
        hand = t.R[wrist].copy()
        forward = unit(mul(hand, t.bone(wrist)))
        across = t.at("Finger.2.1" + tag) - t.at("Finger.5.1" + tag)
        palm = s * unit(np.cross(forward, across))
        # A relaxed hand rests in pronation. Spread the roll up the radius
        # while keeping the elbow and palm on their separate targets.
        hand_turn = around(forward, s * np.deg2rad(roll))
        foreturn = aim(w - e, dest - elbow)
        t.place(upper, aim(e - p, elbow - p) @ t.R[upper])
        for key, part in ((fore, 0.29), (twist, 0.74)):
            t.place(key, around(dest - elbow, s * np.deg2rad(roll * part)) @ foreturn @ t.R[key])
        t.place(wrist, hand_turn @ hand)
        axis = unit(np.cross(forward, palm))
        for key in t.parents:
            if not key.endswith(tag) or not key.startswith("Finger."):
                continue
            digit, joint = map(int, key.split(".")[1:3])
            # The source keeps cycling the fingers at the applause rate
            # even with arms down. Settle onto one open hand until release.
            pose = T(hand) @ t.R[key]
            quiet = partial(pose[0] @ T(pose), hold) @ pose
            bend = (3.0, 10.0, 17.0)[joint - 1] * (0.77 + 0.17 * (digit - 2)) if digit != 1 else 0
            t.place(key, hand_turn @ around(axis, np.deg2rad(bend * curl)) @ hand @ quiet)

    rest_hand(t)


def review(t, hands, fingers):
    from joints import point

    if getattr(t, "waiting", None) != REVISION:
        raise ValueError("Waiting pose has not been applied")
    impact = np.flatnonzero(t.clap_gap < 0.014) + 1
    end = RETURN[t.who]
    if not len(impact) or impact[0] <= end:
        raise ValueError("Lost the approach before the first clap")
    summary = dict(revision=REVISION, return_tick=end, first_clap_tick=int(impact[0]), arms={})
    for tag in (".R", ".L"):
        # The separate left elbow support for Senior also shifts the
        # left wrist. Include the support when measuring the full change.
        shift = point(t.world, t.at("Wrist" + tag)) - hands[tag]
        drop = shift[: end - 1, 2]
        tips = np.stack(
            [point(t.world, t.at(k, 1)) for k in fingers if k.endswith("3" + tag)], axis=1
        )
        before = np.stack([v for k, v in fingers.items() if k.endswith("3" + tag)], axis=1)
        # The source accelerates into the clap. Bound the extra movement
        # independently so it cannot hide a pop during the handover.
        speed = length(np.diff(tips[:end], axis=0)).max()
        correction = length(np.diff((tips - before)[:end], axis=0)).max()
        if (
            tips.shape[1] != 5
            or not np.isfinite([speed, correction, *drop]).all()
            or correction > 0.009
            or np.ptp(drop) < 0.018
        ):
            raise ValueError((t.who, tag, "Check waiting wrists", speed, np.ptp(drop)))
        summary["arms"][tag] = dict(
            peak_tip_step_mm=round(float(speed * 1000), 2),
            peak_extra_step_mm=round(float(correction * 1000), 2),
            wrist_height_change_range_mm=round(float(np.ptp(drop) * 1000), 2),
        )
    return summary


def confirm(actors):
    if any(getattr(actors[name].take, "waiting", None) != REVISION for name in RETURN):
        raise ValueError("Missing the waiting hands at the cake")
    return REVISION
