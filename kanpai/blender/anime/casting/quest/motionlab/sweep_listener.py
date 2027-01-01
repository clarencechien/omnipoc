"""Give the listeners a planted hand and separate replies to the speaker."""

import numpy as np
from joints import point, mul, length, aim, around, T, unit, partial, xr, zr, bell, vec, smooth
import sweep_waiting as wait

PAIR = ("Junior", "Senior")
ACTORS = {"09": ("Senior",), "12": PAIR, "13": PAIR, "28b": PAIR, "28c": PAIR}

# Lateral room for the speaker's elbow, space reserved beside a glass
# handle, and swivel of the guest's reply elbow in degrees.
PLACES = {"Junior": (0.046, 0.032, 9.5), "Senior": (0.058, 0.036, 9.5)}

REVISION = "listener palms v1"


def beat(t):
    junior = t.who == "Junior"
    f = np.arange(t.F) + 1
    if t.shot == "09":
        return bell(f - 35, 15) + 0.53 * bell(f - 82, 21)
    if t.shot == "13":
        # Let the sip settle before the second exchange in profile.
        if junior:
            return bell(f - 66, 19) + 0.48 * bell(f - 158, 17) + 0.15 * bell(f - 220, 15)
        return 0.33 * bell(f - 26, 15) + bell(f - 111, 17) + 0.56 * bell(f - 196, 22)
    if t.shot == "12":
        if junior:
            return 0.26 * bell(f - 16, 14) + bell(f - 54, 17)
        return 0.35 * bell(f - 26, 12) + bell(f - 90, 13)
    if t.shot == "28c":
        if junior:
            return bell(f - 39, 16) + 0.37 * bell(f - 93, 12)
        return 0.39 * bell(f - 15, 15) + bell(f - 75, 17)
    if junior:
        return 0.3 * bell(f - 17, 13) + bell(f - 62, 14) + 0.28 * bell(f - 101, 14)
    return 0.48 * bell(f - 24, 15) + bell(f - 86, 17)


def lens(shot, tick):
    # Re-establish both faces after allowing space at the elbows. Do
    # not move the watch insert or the verified finger silhouette.
    if shot == "28b" and tick >= 28:
        return 1.0
    return {"09": 1.0, "12": 0.917, "13": 0.926, "28b": 0.917, "28c": 0.93}[shot]


def sample(matrices, base, portion):
    return partial(matrices[base + 1] @ T(matrices[base]), portion) @ matrices[base]


def spacing(shot, who):
    return (0.018, 0.024, 5.0) if shot == "09" else PLACES[who]


def pose(t, work):
    if t.who not in ACTORS.get(t.shot, ()):
        return
    from celebrate import neighbours
    import sweep_table as table
    from sweep_motion import hinge

    if t.props or hasattr(t, "clap_gap"):
        raise ValueError("Two free hands required")
    ref = neighbours(work, "26", t.who)
    # Use the actual supported animation for this person's own skeleton.
    # It is generated from Take 11, so this needs no previous film or bake.
    table.plan(ref)
    wait.perform(ref)
    tag, _, _, _, first, last, _ = wait.LAND[t.who]
    if not first <= wait.REFERENCE <= last < ref.F:
        raise ValueError("The supported part of the reference has changed")
    at = np.linspace(first - 1, last - 1, t.F)
    left = at.astype(int)
    u = at - left
    seat, inset, swivel = spacing(t.shot, t.who)
    if seat:
        # Move the seat first. The outside hand still has the same world
        # target. Moving a dressed actor would slide the finger pads.
        t.world = t.world.copy()
        t.world[:, 0, 3] += -seat if t.who == "Junior" else seat
    world = t.world[:, :3, :3]
    basis = ref.world[:, :3, :3]
    junior = t.who == "Junior"
    action = beat(t)

    # Interpolate the actual supporting interval, without the approach or clap.
    def source(k):
        return sample(basis @ ref.R[k], left, u)

    def place(k):
        a = point(ref.world, ref.at(k))
        return a[left] + u[:, None] * (a[left + 1] - a[left])

    for side in (tag, ".L" if tag == ".R" else ".R"):
        upper, fore, twist, wrist = [n + side for n in ("Arm", "Forearm", "Twist", "Wrist")]
        shoulder, e, w = [t.at(n) for n in (upper, fore, wrist)]
        held = side == tag
        if held:
            # Move the planted hand and forearm as a unit. Turning about
            # Z shifts the fingers toward the cup without changing pad height.
            offset = [-0.020, -0.002, 0] if junior else [-0.033, 0.006, 0]
            goal = place(wrist) + offset
            orient = zr(np.full(t.F, np.deg2rad(4 if junior else -9)))
            arm = T(world) @ source(upper)
            prev = T(world) @ source(fore)
            roll = T(world) @ source(twist)
        else:
            # An invitation toward the speaker, in the free space behind
            # the handle. The two elbows ease out at different times.
            s = 1 if junior else -1
            goal = point(t.world, w) + vec(
                s * (0.011 + 0.027 * action - inset),
                0.017 - 0.023 * action,
                0.007 + (0.043 if junior else 0.065) * action,
            )
            axis = unit(mul(source(wrist), t.bone(wrist)))
            # Open the junior's left palm in a question, then let the
            # senior answer with a smaller tilt and a relaxed little finger.
            spin = s * ((-7 - 65 * action) if junior else (12 - 43 * action))
            pitch = -(4 + (23 if junior else 26) * action)
            orient = (
                xr(np.deg2rad(pitch))
                @ zr(np.deg2rad(s * (-8 + 10 * action)))
                @ around(axis, np.deg2rad(spin))
            )
            arm, prev, roll = (t.R[k] for k in (upper, fore, twist))
        dest = t.tolocal(goal)
        bend = mul(arm, t.bone(upper))
        elbow = hinge(shoulder, dest, t.L(upper), length(w - e), bend)
        if not held and swivel:
            elbow = shoulder + mul(
                around(dest - shoulder, np.deg2rad(-s * swivel)), elbow - shoulder
            )
        if held and not junior:
            # Carry elbow tissue above the lip of the table. Sweep around the
            # shoulder-wrist line so both bone lengths and the palm stay put.
            height = point(t.world, elbow)[:, 2]
            gain = smooth((0.80 - height) / 0.037)
            elbow = shoulder + mul(
                around(dest - shoulder, np.radians(11.5 * gain)), elbow - shoulder
            )
        t.place(upper, aim(bend, elbow - shoulder) @ arm)
        for key, rotation in ((fore, prev), (twist, roll)):
            # Correct each interpolated axis separately before sharing the roll.
            delta = aim(mul(rotation, t.bone(key)), dest - elbow) @ rotation
            if not held:
                delta = (
                    around(dest - elbow, np.deg2rad(spin * (0.30 if key == fore else 0.76))) @ delta
                )
            t.place(key, delta)
        if length(point(t.world, t.joint(wrist)) - goal).max() > 1.0e-7:
            raise ValueError((t.shot, t.who, side, "Lost a listener wrist"))
        for k in t.parents:
            if k.endswith(side) and k.startswith(("Wrist.", "Finger.")):
                t.place(k, T(world) @ orient @ source(k))
    t.listener = REVISION
    t.listener_lens = lens


def check_cast(shot, actors, *, only=None):
    import sweep_watchseat

    if only is not None and only not in ACTORS[shot]:
        raise ValueError("Unexpected performer")
    for name in (ACTORS[shot] if only is None else (only,)):
        a = actors[name]
        if (
            getattr(a.take, "listener", None) != REVISION
            or getattr(a, "fitted_cuffs", set()) != {".R", ".L"}
            or set(getattr(a, "sleeve_deltas", {})) != {".R", ".L"}
        ):
            raise ValueError((shot, name, "Missing the supported hand or sleeve"))
        if name == "Senior":
            sweep_watchseat.confirm(a)
    return REVISION


def require_settings(shot, settings):
    if shot in ACTORS and (not settings or any(x.get("listeners") != REVISION for x in settings)):
        raise ValueError((shot, "Check all listening poses"))
