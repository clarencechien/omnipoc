"""World-space acting for shot 28d. Metres, radians, 25 fps, no key thinning."""

from pathlib import Path
import numpy as np

from toast_acting import acting, ACCENT
from toast_performance import _solve, _ease
from players import Performance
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
    rigid,
    smooth,
    triangle,
    unit,
    vec,
    xr,
    yr,
    zr,
)

rad = np.deg2rad

# Rise, abduction, elbow-to-wrist pitch, inward sweep, mug pitch, follow
# accent, release and amount of release. The two responses overlap the cuts.
MOTIF = {
    "Bob": (87, 32, 16.1, 7.8, 9.25, 84, 101, 28),
    "Junior": (79, 28, 18.7, 7.4, 9.9, 80, 106, 23),
    "Lead": (86, 30, 17.6, 9.0, 10.0, 88, 113, 29),
    "Senior": (80, 25, 17.75, 10.5, 8.8, 96, 111, 25),
    "Pony": (83, 32, 16.7, 7.7, 8.9, 78, 96, 31),
    "Host": (80, 28, 16.9, 10, 10.1, 101, 116, 26),
}


def palm_frame(t, tag):
    # A wrist bone is typically drawn at an arbitrary angle in a bind rig.
    # Take the distal axis to the actual metacarpal heads, excluding thumb.
    q = t.at("Wrist" + tag)
    base = [t.at(f"Finger.{i}.1" + tag) for i in range(2, 6)]
    center = unit(np.mean(base, axis=0) - q)
    across = base[0] - base[-1]
    radial = unit(across - dot(across, center)[:, None] * center)
    dorsal = np.cross(radial, center) * (1 if tag == ".R" else -1)
    return center, radial, dorsal


def wrist_angles(t, tag):
    palm, radial, dorsal = palm_frame(t, tag)
    fore = unit(t.at("Wrist" + tag) - t.at("Forearm" + tag))
    return np.rad2deg(
        [angle(fore, palm), np.arcsin(dot(radial, fore)), np.arcsin(dot(dorsal, fore))]
    )


def _react(t, sign, flight, load, reply, settle):
    # Shift from the sternum, not by sliding the root or the shoes. The
    # reach side comes forward, recovers, then softens on the exhale.
    f = t.t
    breathing = np.sin(2.52 * f + 1.87 * t.index)
    yaw = sign * rad(1.05 * load - 2.73 * flight + 0.65 * settle - 0.87 * reply)
    pitch = rad(0.45 * breathing - 0.57 * load + 1.75 * flight + 0.47 * reply - 0.43 * settle)
    roll = sign * rad(0.18 * breathing + 0.51 * load - 1.13 * flight - 0.28 * reply)
    for k in t.parents:
        if k.startswith(("Thigh", "Shin", "Foot", "Toe", "Pelvis")):
            continue
        gain = 0.48 if k == "Lumbar" else 0.25 if k == "Skull" else 0.62 if k == "Neck" else 1.0
        turn = zr(gain * yaw) @ xr(gain * pitch) @ yr(gain * roll)
        t.place(k, turn @ t.R[k])


def _held(t, tag, s, flight, load, settle, reply, release):
    rise, spread, slope, cross, tilt, _, _, relax = MOTIF[t.who]
    now = t.t
    f = now * 25 + 1
    # Ease the shoulder blade forward before the elbow reaches its mark.
    clav = "Clavicle" + tag
    chest = t.R["Chest"]
    neutral = mul(chest, t.bone(clav))
    delta = mul(t.R[clav], t.bone(clav)) - neutral
    drive = np.interp(f + 3.7, f, flight)
    add = mul(
        chest,
        vec(
            0,
            -0.011 * drive + 0.006 * release - 0.002 * reply,
            -0.004 * settle + 0.0017 * reply - 0.002 * release - 0.001 * load,
        ),
    )
    t.place(clav, aim(neutral, neutral + 0.83 * lowpass(delta, 4) + add) @ chest)
    shoulder = t.joint("Arm" + tag)
    a = t.L("Arm" + tag)
    b = t.L("Forearm" + tag) + t.L("Twist" + tag)
    lead = np.interp(f + 3.55, f, flight)
    follow = np.interp(f - 1.75, f, flight)
    halfway = np.sin(np.pi * flight)
    settle_lag = np.interp(f - 3.0, f, settle)
    breath = np.sin(2.62 * now + t.index * 1.821)
    # Send the elbow out on a shallow arc. Raise the elbow before folding
    # the hand back. This keeps the weight on the ulna even at full reach.
    up = rad(
        4
        + (rise - 4) * follow
        - 4.25 * load
        + 2.1 * settle
        + 4.2 * reply
        - relax * release
        + 0.48 * breath
    )
    # Keep the elbow clear of the wrap silhouette at the loaded pose.
    # Retain a little more space under the heavier rolled sleeve.
    rest = {"Host": 30.2, "Senior": 27.1}.get(t.who, 14.0)
    out = rad(
        rest + (spread - rest) * lead + 3.2 * halfway - 1.5 * settle + 1.25 * reply - 5.7 * release
    )
    elev = rad(
        5
        + (slope - 5) * lead
        - 2.35 * load
        + 0.82 * settle_lag
        + 1.31 * reply
        - 4.72 * release
        + 0.34 * breath
    )
    az = rad(
        -1.9
        - (cross - 1.9) * flight
        - 3.8 * halfway
        + 0.96 * settle
        - 1.87 * reply
        + 1.5 * release
        + 0.41 * breath
    )
    arm = vec(s * np.sin(out), -np.cos(out) * np.sin(up), -np.cos(out) * np.cos(up))
    ray = vec(s * np.sin(az) * np.cos(elev), -np.cos(az) * np.cos(elev), np.sin(elev))
    desired = shoulder + a * arm + b * ray
    elbow, tip = triangle(shoulder, desired, a, b, arm, straight=0.953)
    # Turn the four-knuckle line together with the forearm. Only a small
    # amount of roll reaches the hand itself. Preserve the post orientation
    # relative to the entire grasp when bringing the mug down.
    h = t.hands[tag]
    basis = h.basis[0] @ h.B
    index_axis = np.mean([t.rest[f"Finger.{i}.1" + tag][0] for i in range(2, 6)], axis=0)
    neutral = mul(basis, index_axis - t.rest["Wrist" + tag][0])
    fore = unit(tip - elbow)
    yaw = np.arctan2(fore[:, 0], -fore[:, 1]) - np.arctan2(neutral[0], -neutral[1])
    lag = np.interp(f - 1.25, f, flight)
    # Handle pressure eases after a lift. Finger articulation stays local.
    t.load = np.clip(
        0.26 + 0.29 * lead + 0.32 * halfway + 0.2 * reply + 0.16 * load - 0.25 * release, 0, 1
    )
    lean = rad(
        1.46 + (tilt - 1.46) * lag + 0.9 * settle_lag + 0.9 * reply - 1.09 * release + 0.37 * breath
    )
    curl = rad(s * (1.39 + 0.89 * lag + 0.51 * halfway - 0.53 * release + 0.27 * breath))
    hand = (
        zr(
            lowpass(yaw, 3)
            + s * rad(2.2 * halfway - 1.72 * reply + 0.96 * load - 1.17 * release + 0.76 * breath)
        )
        @ xr(-lean)
        @ yr(-curl)
    )
    _solve(t, tag, elbow, tip, hand @ basis, desired)
    t.holds[tag] = hand @ zr(s * 0.30)
    t.props[tag] = rigid(t.holds[tag], t.at("Wrist" + tag) - mul(hand, h.off[0]))
    t.lift = flight


def _counter(t, tag, s, flight, load, settle, reply, release):
    # Retain the recorded counter-gesture. Reduce high speed direction
    # changes and let the wrist follow rather than lead a change at the elbow.
    shoulder = t.at("Arm" + tag)
    old = t.at("Forearm" + tag)
    hand = "Wrist" + tag
    goal = t.at(hand)
    palm, _, _ = palm_frame(t, tag)
    base = t.R[hand]
    phase = t.phase
    size = dict(Lead=1, Junior=1.11, Senior=0.77, Bob=0.6, Pony=0.66, Host=0.84)[t.who]
    offset = vec(
        s * (0.009 * flight + 0.008 * reply - 0.003 * release),
        -0.009 * reply + 0.005 * load,
        0.0045 * np.sin(phase + 0.7)
        - 0.008 * load
        + 0.008 * settle
        + 0.017 * reply
        - 0.018 * release,
    )
    if t.who == "Junior":
        offset += vec(s * 0.009 * flight, -0.039 * flight, 0.034 * flight + 0.036 * reply)
    if t.who == "Lead":
        offset += vec(-s * 0.015 * flight, 0.013 * flight, -0.012 * flight)
    desired = lowpass(goal, 12) + size * offset
    a = t.L("Arm" + tag)
    b = t.L("Forearm" + tag) + t.L("Twist" + tag)
    pole = lowpass(old - shoulder, 8)
    elbow, tip = triangle(shoulder, desired, a, b, pole, straight=0.979)
    axis = unit(tip - elbow)
    follow = unit(0.46 * lowpass(palm, 9) + 0.54 * axis)
    new = aim(palm, follow) @ base
    _solve(t, tag, elbow, tip, new, desired)


def _curl(t, tag):
    # Absolute corrections around the post, in degrees. Transport the
    # original measured flexion and add a small load response. Do not
    # scale bones or interpolate the positions of individual fingertips.
    thumb = (-1.6, -11.9, 6.4)
    index = (-0.5, 1.04, 0.96)
    middle = (-3.7, 12.7, 12.9)
    ring = (-1.65, 3.15, 1.45)
    little = (-0.7, 1.4, 1.05)
    if t.who == "Lead":
        thumb = (0.25, -4.05, 1.63)
    if t.who == "Senior":
        middle = (-2.2, 3.6, 4)
    if t.who == "Host":
        middle = (-1.15, 2.3, 1.1)
    if t.who in ("Senior", "Host"):
        thumb = (-1.15, -5.35, 2.9)
    axis = t.props[tag][:, :3, 2]
    sign = 1 if tag == ".R" else -1
    # Break up the parallel bars of a uniform fist. Carry the proximal
    # adjustment on to both distal joints. Keep the change of pressure
    # subtle enough that the post cannot slide through a closing finger.
    fan = {"Junior": 1.06, "Bob": 1.13, "Pony": 1.02, "Lead": 0.89, "Host": 1.12, "Senior": 0.87}
    for j, degrees in enumerate([thumb, index, middle, ring, little], 1):
        first = f"Finger.{j}.1" + tag
        ray = unit(t.at(first, 1) - t.at(first))
        spread = np.array([0.84, 3.75, 0.62, -0.67, -2.19])[j - 1] * fan[t.who]
        delta = rad(spread * (1.04 - 0.20 * t.load + 0.083 * np.sin(t.phase + 2 * j)))
        lift = aim(ray, ray + axis * delta[:, None])
        for k, yaw in enumerate(degrees, 1):
            name = f"Finger.{j}.{k}" + tag
            load = (t.load - 0.35) * [0.35, 1.2, 1.7][k - 1] * (-1 if j == 1 else 1)
            t.place(name, around(axis, rad(sign * (yaw + load))) @ lift @ t.R[name])


# Material support points on the last thumb and index segments. For each
# grip, these four constants approximate the skin clearance in mm from
# the distance between the anchors. Calibrated on evaluated, curved fingers.
THUMB_SUPPORT = {
    "Bob": (0.55018, 0.83524, 0.95978, 11.51350),
    "Junior": (0.26572, 0.87549, 1.09931, 13.86922),
    "Lead": (0.57412, 0.86342, 0.99758, 12.75103),
    "Senior": (0.65767, 0.75671, 0.82957, 13.97770),
    "Pony": (0.32082, 0.92243, 1.10398, 12.94720),
    "Host": (0.49835, 0.80449, 0.85258, 15.03013),
}


def oppose(t, tag):
    """Close the air gap between the thumb pad and the bent index.

    A wrap can pass the handle-distance test with the thumb sticking
    out on the reverse side. Keep the recorded squeeze and the lengths
    of all three bones. Rotate about the post axis, sharing the change
    between the thumb base and its distal joint. The mesh check remains
    authoritative after this one-dimensional IK correction.
    """
    u, v, k, b = THUMB_SUPPORT[t.who]
    axis = t.props[tag][:, :3, 2]
    sign = 1 if tag == ".R" else -1
    names = [f"Finger.1.{j}" + tag for j in range(1, 4)]
    index = "Finger.2.3" + tag
    target = (1 - v) * t.at(index) + v * t.at(index, 1)
    # The shorter thumb web in these two rigs needs the metacarpal
    # left free of extra rotation. Pivot from the next joint instead.
    fixed = t.who in ("Lead", "Junior")
    share = 0.32 if fixed else 0.28
    origin = t.at(names[1 if fixed else 0])
    arm = t.at(names[2]) - origin
    tip = u * (t.at(names[2], 1) - t.at(names[2]))
    separation = (b + 0.28 + 0.42 * (1.0 - t.load)) / k * 0.001
    lo = np.zeros(t.F)
    hi = np.full(t.F, rad(23.0))
    for _ in range(16):
        a = 0.5 * (lo + hi)
        q = origin + mul(around(axis, -share * sign * a), arm) + mul(around(axis, -sign * a), tip)
        far = length(q - target) > separation
        lo = np.where(far, a, lo)
        hi = np.where(far, hi, a)
    correction = -sign * lowpass(0.5 * (lo + hi), 2)
    for joint, fraction in zip(names, (0.0 if fixed else share, share, 1.0)):
        t.place(joint, around(axis, correction * fraction) @ t.R[joint])


def _song(t, src):
    # Use the actual song performance for the lead-in and the release.
    # Preserve individual smiling and laughing intervals from the XR take.
    c = t.controls
    f = t.t * 25 + 1
    hold = _ease(f, ACCENT[t.who] - 24, ACCENT[t.who] - 7) * (
        1 - _ease(f, ACCENT[t.who] + 9, ACCENT[t.who] + 25)
    )
    lyric = 0.74 * (1 - hold)
    jaw = lowpass((1 - lyric) * c["jaw"] + lyric * src["jaw"], 1)
    c["jaw"] = jaw * smooth((jaw - 0.025) / 0.096)
    # Remove the last trace of residual jaw opening while the lips press
    # together. Keep the next vowel continuous through the transition.
    c["jaw"] *= smooth((c["jaw"] - 0.0062) / 0.022)
    c["jaw"][c["jaw"] < 0.006] = 0
    c["press"] = 1 - smooth((c["jaw"] - 0.005) / 0.054)
    c["round"] = 0.67 * lyric * src["round"]
    c["wide"] = 0.62 * lyric * src["wide"] + 0.12 * c["smile"]
    smile = 0.34 * (1 - hold) * src["smile"] + c["smile"] * (0.81 + 0.19 * hold)
    c["smile"] = np.clip(smile, 0, 1)
    for side in ("l", "r"):
        a = "apple_" + side
        c[a] = np.minimum(0.998, c[a] + 0.11 * (1 - hold) * src["cheek"])
    for k in ("cheek", "brows", "look_up", "look_x", "asym"):
        w = (0.30 if k in ("cheek", "asym") else 0.21) * (1 - hold)
        c[k] = c[k] * (1 - w) + src[k] * w
    # Aim the opening glance at the newly solved handle. Eye movements
    # anticipate an answering toast before the arm reverses direction.
    from handpose import post_size, STEIN_RADIUS
    from joints import point

    (tag,) = t.props
    sign = 1 if tag == ".L" else -1
    _, h, span = post_size(t.who)
    head = t.at("Skull", 1)
    rim = point(
        t.props[tag], 0.001 * np.array([-sign * (STEIN_RADIUS + span), 0, max(89, h + 21.2)])
    )
    ray = mul(T(t.R["Skull"]), rim - head)
    yaw = np.arctan2(ray[:, 0], -ray[:, 1])
    pitch = np.arctan2(ray[:, 2], length(ray[:, :2]))
    focus = 0.28 * (1 - _ease(f, ACCENT[t.who] - 32, ACCENT[t.who] - 23)) + 0.11 * bell(
        f - ACCENT[t.who] - 14, 4.2
    )
    c["look_x"] += focus * (0.58 * np.tanh(1.4 * yaw) - c["look_x"])
    c["look_up"] += focus * (0.043 + 0.44 * np.tanh(2.33 * pitch) - c["look_up"])
    # Small secondary glances, followed by an answering smile.
    glance = bell((f - (98 + t.index * 4)), 12.0)
    c["look_x"] += 0.087 * glance * np.cos(t.phase * 0.35)
    c["look_up"] += 0.04 * glance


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
    _counter(t, ".R" if tag == ".L" else ".L", -sign, flight, load, settle, reply, release)
    _curl(t, tag)
    oppose(t, tag)
    _song(t, Performance(Path(work), "28d", name, "28d", keep=True).controls)
    t.check()
    return t
