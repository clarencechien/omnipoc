"""Seated and standing beats at the long table, in the actor's anatomical frame."""

from math import tau, pi
import numpy as np
from joints import (
    vec,
    frame,
    rigid,
    point,
    mul,
    unit,
    T,
    length,
    yr,
    zr,
    xr,
    aim,
    around,
    angle,
    partial,
    lowpass,
)
from bones import side
from handpose import Hand, sizes
from players import Performance, sweep, pulse, blink, deg, track, cross, ortho
from gestures import hang, pinch

# Shared by the serving hands, the pedestal, its mat and both return shots.
CAKE_POSITION = np.array([0.0, 0.126, 0.72557])


def pinch_grip(t, s, wrist, orientation, pole=None, limit=29.0, shoulder=None, twirl=0):
    """Place a closed fist, retaining the clasp after limiting wrist extension."""
    tag = side(s)
    h = Hand(t.who, s, t.origin, t.F).perform(holding=True)
    if t.shot == "20":
        # No handle in this gesture. Keep the thumb outside the bent
        # fingers as the actor pumps his fists, retaining the captured
        # changes in joint angles and preserving each phalanx length.
        thumb = h.paths[:, 0]
        segments = np.diff(thumb, axis=1)
        for j, correction in enumerate(
            [(-0.16 * s, 0.044, 0.34), (0.12 * s, -0.22, 0.036), (-0.17 * s, 0.03, -0.12)]
        ):
            axis = unit(unit(segments[:, j]) + correction)
            thumb[:, j + 1] = thumb[:, j] + axis * length(segments[:, j])[:, None]
    name = "Wrist" + tag
    poses = h.rotations()
    intended = orientation @ poses[name]
    t.solve_arm(s, wrist, pole=pole, palm=intended, hand_map=poses, shoulder=shoulder, twirl=twirl)
    u = unit(t.at(name) - t.at("Forearm" + tag))
    axis = mul(intended, t.bone(name))
    correction = partial(
        aim(axis, u), np.clip(1 - deg(limit) / np.maximum(angle(axis, u), 1.0e-6), 0.0, 1.0)
    )
    rot = correction @ orientation
    for k, v in poses.items():
        t.place(k, rot @ v)
    t.solve_log[tag]["peak_wrist_deg"] = round(
        float(np.rad2deg(angle(u, t.at(name, 1) - t.at(name))).max()), 1
    )
    t.props[tag] = rigid(rot, t.at(name) - mul(rot, h.off))
    return t.props[tag]


def captain(w):
    t = Performance(w, "09", "Lead", "28d", lambda u: 0.018 + 0.163 * u)
    u = t.u
    # Half beat to gather the joke. Two orders to the left, then one forward.
    t.locate((-0.043, 0.853, 0), -9.0)
    left = pulse(u, 0.019, 0.232, 0.443, 0.687)
    up = track(
        [
            (0.0, 0.0),
            (0.063, 0.018),
            (0.233, 1.0),
            (0.335, 0.806),
            (0.41, 0.938),
            (0.591, 0.653),
            (0.769, 0.845),
            (0.885, 0.684),
            (1.0, 0.398),
        ],
        u,
    )
    push = pulse(u, 0.48, 0.689, 0.741, 0.914)
    laugh = sweep(u, 0.621, 0.811)
    wave = 2.14 * np.sin(31 * u)
    t.sway(
        5 - 18 * left + 8.6 * push,
        4.2 - 7.31 * up + 4.68 * push + 1.26 * np.sin(14 * u),
        4.3 - 6.4 * left - 1.87 * np.sin(t.phase),
    )
    t.head(
        -9.0 - 17.6 * left + 23.85 * push + 13.0 * laugh,
        -14 + 17.52 * left + 8.21 * push + wave + 15.0 * laugh,
        7.3 * left - 4.2 * push - 5.126 * laugh,
        0.137,
    )
    t.acting(
        press=0.0,
        smile=0.494 + 0.206 * up + 0.288 * laugh,
        cheek=0.267 + 0.417 * laugh,
        brows=0.34 * up + 0.129 * np.sin(14 * u),
        jaw=0.221 + (0.293 + 0.21 * np.sin(37 * u)) * up + 0.102 * laugh,
        round=0.413 * push,
        wide=0.2 * left,
        look_up=-0.28 + 0.31 * left + 0.124 * push,
        look_x=0.14 - 0.56 * left + 0.162 * push,
        blink=np.maximum(blink(u, 0.14, 0.48, 0.861, width=0.024), 0.56 * laugh),
        asym=0.33 * np.sin(8 * u),
    )
    sh = t.at("Arm.R")
    # Lift the fan before sweeping left. In projection the earlier arc
    # crossed Junior's eyes for the first beat of his reaction.
    vertical = pulse(u, 0.012, 0.117, 0.142, 0.242)
    wrist = sh + vec(
        -0.094 + 0.071 * vertical - 0.177 * left + 0.039 * push,
        -0.324 - 0.083 * push - 0.037 * left,
        -0.268 + 0.462 * up + 0.027 * np.sin(28 * u),
    )
    m = pinch_grip(
        t,
        -1,
        wrist,
        zr(deg(-9 - 17 * left + 12 * push))
        @ yr(deg(-17 + 15.8 * vertical - 20 * left + 12 * push))
        @ xr(deg(9.0 - 16 * up + 13 * push)),
        [-0.786, 0.25, -0.704],
        28.0,
        yr(0.161 * up) @ zr(0.18 * up),
        12.0 * up,
    )
    # A round handle lets the paper face stay broadside to the audience.
    shaft = m[:, :3, 2]
    x = unit(np.cross([0, 1.0, 0], shaft))
    disk = np.stack((x, np.cross(shaft, x), shaft), -1)
    t.fan = t.world @ rigid(disk @ zr(deg(-15.0 * left + 11 * push)), m[:, :3, 3])
    hang(t, 1, -0.04, -9.0, 0.022 * np.sin(t.phase))
    t.vocal = 0.847
    return t


def palm_gap(t):
    """Shaped collision probes for knuckles, fingertip pads and thenar eminences."""
    probes = {}
    for sign in (-1, 1):
        hand = side(sign)
        c = []
        rad = []
        for d in range(1, 6):
            for j in range(1, 4):
                key = f"Finger.{d}.{j}" + hand
                u, v = t.at(key), t.at(key, 1)
                c.extend((u, (u + v) * 0.5))
                r = [0.0137, 0.0113, 0.0116, 0.0103, 0.0093][d - 1] * [1, 0.856, 0.745][j - 1]
                rad.extend((r, r * 0.913))
                if j == 3:
                    c.append(v)
                    rad.append(0.0064)
        for d in range(2, 6):
            u = t.at("Wrist" + hand)
            v = t.at(f"Finger.{d}.1" + hand)
            c.extend([u * 0.6 + v * 0.4, u * 0.28 + v * 0.72])
            rad.extend([0.022, 0.019])
        probes[sign] = np.stack(c, 1)
    rad = np.array(rad) * sizes(t.who)
    d = probes[1][:, :, None] - probes[-1][:, None, :]
    # Minimise lateral clearance, even if a digit started on the wrong
    # side. A pure nearest-distance solve can keep thumbs interlocked.
    span = rad[None, None, :] + rad[None, :, None]
    left = span**2 - d[..., 1] ** 2 - d[..., 2] ** 2
    gap = np.where(left >= 0.0, d[..., 0] - np.sqrt(np.maximum(left, 0.0)), 1.0)
    return gap.min(axis=(1, 2))


def applaud(t, weight, rate=2.36, phase=0.0, hold=False):
    """Time the approach, palm impact and release independently of body sway."""
    u = t.u
    a = tau * rate * t.t + phase
    open_ = np.zeros_like(u) if hold else (0.5 - 0.5 * np.cos(a)) ** 0.869
    lift = np.broadcast_to(weight, (t.F,))
    # At 25 fps a clap can fall between two exposures. Give it a short
    # closed interval, without slowing the rest of the hand arc.
    posed = sweep(lift, 0.45, 0.87)
    open_ *= 1.0 - posed * (1.0 - sweep(open_, 0.046, 0.161))
    focus = t.at("Chest", 1) + vec(
        0.019 * np.sin(t.phase), -0.266 + 0.012 * np.sin(a), 0.014 + 0.012 * np.cos(a * 0.5)
    )
    if hold:
        focus = t.at("Skull", 1) + np.array([0.0, -0.235, -0.204])
    calls = []
    near = 0.034 + 0.103 * open_
    for s in (-1, 1):
        p = focus + vec(0.0, 0.015 * s, -0.073 + 0.012 * s + 0.019 * open_)
        rest = (
            t.at("Arm" + side(s)) + vec(s * 0.077, -0.241, -0.143)
            if t.seated
            else t.at("Arm" + side(s)) + [s * 0.062, -0.161, -0.312]
        )
        # Keep the senior guest's resting fingertips off the tabletop,
        # then blend back into the shared contact pose for the first clap.
        if t.who == "Senior" and t.shot in ("10", "26"):
            rest[:, 2] += 0.038
            # Leave an open channel between the two neighbours' palms.
            if s < 0:
                rest += mul(T(t.world[:, :3, :3]), [0.064, 0.0, 0.0])
        here = cross(rest, p, lift)
        here[:, 1] -= 0.079 * np.sin(pi * lift)
        out = unit(
            vec(
                -s * (0.028 + 0.28 * open_),
                -0.604 - 0.063 * s - 0.152 * (t.who == "Bob") + 0.186 * open_ * (t.who == "Senior"),
                0.818,
            )
        )
        low = [-0.16 * s, -1.0, -0.22] if t.seated else [-0.243 * s, -0.968, -0.441]
        aimdir = unit(cross(np.broadcast_to(low, here.shape), out, lift))
        h = Hand(t.who, s, "welcome", t.F).perform(gesture=True)
        B = frame(-aimdir, vec(0.024 * s, 0.571 + 0.098 * open_, 0.921))
        # Keep thumb pads to the outside, and articulate relaxed, nearly
        # straight fingers during contact. Preserve each measured length.
        # Give the web between index and thumb room to fold. Bob's
        # narrower palm needs a little more outward rotation at the base.
        thumb_x, thumb_z = (
            ((-0.112, 0.08, 0.24), (1.36, 0.714, 0.284))
            if t.who == "Bob"
            else ((-0.068, 0.142, 0.302), (1.28, 0.714, 0.284))
        )
        for digit in range(5):
            path = h.paths[:, digit]
            for j, span in enumerate(length(np.diff(h.p[digit], axis=0))):
                if digit == 0:
                    axis = vec(
                        s * (thumb_x[j] - 0.073 * open_),
                        -1.0,
                        thumb_z[j],
                    )
                else:
                    flex = (0.009, 0.057, 0.096)[j] + 0.008 * digit + 0.101 * open_
                    axis = vec(-s * flex, -1.0, (2.37 - digit) * (0.033 + 0.035 * open_))
                path[:, j + 1] = path[:, j] + unit(axis) * span
        poses = {k: B @ v for k, v in h.rotations().items()}
        clav = "Clavicle" + side(s)
        t.place(clav, zr(-s * 0.207 * lift) @ yr(-s * 0.07 * lift) @ t.R[clav])
        calls.append((s, here, poses))
    for step in range(4):
        if step == 3:
            # Measured extra width across both evaluated hands in mm.
            # The early clap while lifting Senior's thumbs needs more
            # clearance. Split the offset equally between the two wrists.
            pad = {"Junior": 8.15, "Lead": 8.39, "Senior": 8.85, "Pony": 5.60, "Bob": 3.69}[t.who]
            if t.who == "Lead" and hold:
                pad += 0.94 * sweep(lift, 1.0, 0.985) + 0.26
            if t.who == "Senior":
                pad += 2.35 * sweep(lift, 1.0, 0.99)
            near += pad * 0.0005 * posed * sweep(open_, 0.41, 0.056)
        for s, here, poses in calls:
            t.solve_arm(
                s,
                here + vec(s * near * lift, 0.0, 0.0),
                palm=poses["Wrist" + side(s)],
                hand_map=poses,
                pole=[s * 0.182, 0.107, -0.957],
                twirl=-20 * s * lift,
            )
        gap = palm_gap(t)
        if step == 3:
            break
        # Pull both hands apart along the lateral axis and solve the two
        # elbows again. Preserve small offsets between the different claps.
        strength = lift * sweep(open_, 0.295, 0.046)
        near += np.clip((0.00094 + 0.156 * open_ - gap) * strength * 0.5, -0.009, 0.013)
    t.clap_gap = gap


def neighbours(w, shot, who):
    from dining import park, react, wave

    t = Performance(w, shot, who, "11", lambda u: 0.015 + 0.153 * u)
    u = t.u
    k = t.index
    s = 1 if who in ("Junior", "Bob", "Host") else -1
    left = k % 2
    n = t.t
    dt = 0.069 if left else 0.123
    up = shot == "09"
    switch = shot == "26"
    wait = (
        track(
            [(0, 0.22), (0.181, 0.31), (0.56, 0.71), (0.689, 0.48), (0.783, 0.15), (1.0, 0.025)], u
        )
        if switch
        else 0.0
    )
    cue = sweep(u, 0.717 + dt * 0.4, 0.837 + dt * 0.41) if switch else sweep(u, dt, dt + 0.147)
    if shot == "27":
        cue = np.ones_like(u)
    nod = np.sin(7.9 * n + k * 1.1)
    laugh = (1.0 - wait) * (0.5 + 0.5 * cue)
    bob = np.sin(15.91 * n + 0.371 * k) * laugh
    if who in ("Bob", "Pony"):
        t.locate((-s * 0.594, -0.736, 0), s * 143)
        s = -s
    if who == "Host":
        t.head(16 + 4 * nod, -5.0 - 7.0 * wait + 3.36 * nod, 1.8 * nod, 0.33)
        wave(t, 1, 0.23, 0.42, 0.731, 0.986, 2.05)
        park(t, -1)
    else:
        t.sway(
            s * (6.22 + 3.31 * np.cos(n * 1.971 + 1.71 * k)),
            1.24 - 5.81 * laugh + 3.51 * wait + 2.063 * bob,
            -s * (1.8 + 2.24 * nod) + 0.65 * bob,
        )
        t.head(
            s * (19.6 + 3.37 * nod + 5.6 * cue),
            -4.0 + (18.3 if up else 3.176) + 4.2 * laugh - 9.41 * wait + 3.11 * nod,
            -s * 5.3 + 3.11 * bob,
            0.31,
        )
        if shot in ("10", "26", "27"):
            applause = cue if shot != "10" else sweep(u, dt * 0.49, dt + 0.137)
            applaud(t, applause, 2.136 + 0.069 * k, 0.674 * k)
        elif shot == "09" and who == "Junior":
            applaud(t, sweep(u, 0.242, 0.49), 2.61, 0.63)
        else:
            for side_ in (-1, 1):
                park(t, side_)
    t.acting(
        press=0.0,
        smile=0.379 + 0.576 * laugh,
        cheek=0.169 + 0.514 * laugh,
        brows=0.139 + 0.188 * cue + 0.114 * nod,
        jaw=0.082 + 0.483 * laugh + 0.138 * bob,
        look_up=-0.18 - 0.12 * wait + (0.531 if up else 0.161) * cue,
        look_x=s * (0.21 + 0.146 * np.cos(2.53 * n + k)),
        wide=0.061 + 0.058 * nod,
        round=0.109 * wait,
        blink=np.maximum(
            blink(u, 0.019 + 0.036 * k, 0.404 + 0.048 * k, 0.809 + 0.029 * k, width=2.86 / t.F),
            np.clip((laugh - 0.59) * (0.99 + 0.71 * nod), 0.0, 1.0),
        ),
        asym=0.132 * nod,
    )
    if shot == "27" and who in ("Bob", "Pony"):
        # Let the two near guests share the joke across the candle stubs,
        # catching each other's gaze a few frames apart.
        pause = 0.034 * (who == "Pony")
        meet = pulse(u, 0.166 + pause, 0.221 + pause, 0.267 + pause, 0.331 + pause)
        chuckle = pulse(u, 0.226 + pause, 0.292 + pause, 0.324 + pause, 0.391 + pause)
        t.head(
            s * (9.473 + 29.48 * meet + 2.761 * nod),
            1.26 + 3.173 * nod + 8.79 * chuckle,
            s * (3.2 * meet - 5.174 + 1.6 * nod),
            0.164,
        )
        t.acting(
            look_x=s * (0.066 + 0.382 * meet),
            look_up=0.043 - 0.179 * chuckle,
            smile=0.798 + 0.197 * chuckle,
            cheek=0.427 + 0.286 * chuckle,
            blink=np.maximum(
                blink(u, 0.133 + pause, 0.318 + pause, 0.619, 0.832, width=0.012), 0.683 * chuckle
            ),
            jaw=0.292 + 0.324 * chuckle + 0.143 * np.cos(t.phase * 4.43),
            brows=0.264 + 0.219 * meet,
            asym=0.173 * nod,
        )
    return t


def delivery(w):
    """Place the platter in the diners' eyeline. The server remains behind the near plane."""
    t = Performance(w, "10", "Host", "28d", lambda u: 0.031 + 0.17 * u)
    u = t.u
    carry = sweep(u, -0.082, 0.209)
    land = sweep(u, 0.101, 0.209)
    free = sweep(u, 0.207, 0.273)
    back = sweep(u, 0.224, 0.371)
    center = CAKE_POSITION + vec(
        -0.053 * (1.0 - carry), -0.554 * (1.0 - carry), 0.142 * (1.0 - land)
    )
    # Orient the server toward the centre of the platter. Cancel the
    # asymmetric shoulder turn from the standing toast, so each forearm
    # approaches the plate at the same height and clears the table.
    midplane = (t.at("Arm.L") + t.at("Arm.R")) * 0.5
    across = unit(t.at("Arm.L") - t.at("Arm.R"))
    forward = np.cross([0.0, 0.0, 1.0], across)
    spine = frame(forward, np.cross(across, forward))
    basis = zr(pi) @ T(spine)
    relative = vec(0.0, -0.566 - 0.446 * back, 0.266 + 0.087 * back)
    t.world = rigid(basis, center + relative - mul(basis, midplane))
    t.platter = center
    for sign in (-1, 1):
        h = Hand("Host", sign, "offer", t.F).perform(gesture=True)
        offset = vec(
            -sign * (0.166 + 0.093 * free),
            -0.194 + 0.012 * free - 0.464 * back,
            0.03545 - 0.00045 * free + 0.087 * back,
        )
        wrist = midplane + mul(T(basis), offset - relative)
        guide = vec(-sign * (0.259 + 0.058 * free), -0.397 - 0.446 * back, 0.09 + 0.087 * back)
        pole = mul(T(basis), guide - relative) + midplane - t.at("Arm" + side(sign))
        # The thumb curls over the outer lip. Four fingers support the
        # footed plate from below. Clear the rim before pulling back.
        for d in range(5):
            path = h.paths[:, d]
            for j, L in enumerate(length(np.diff(h.p[d], axis=0))):
                if d == 0:
                    axis = vec(
                        -sign * ((0.759, 0.318, -0.328)[j] + 0.089 * free - 0.041 * (1.0 - free)),
                        -1.0,
                        (0.667, -0.147, -0.783)[j],
                    )
                else:
                    axis = vec(
                        -sign
                        * (
                            (-0.017, 0.079, 0.14)[j]
                            + 0.027 * back
                            + (0.0057, 0.028, 0.039, 0.002)[d - 1] * (1.0 - free)
                        ),
                        -1.0,
                        (2.46 - d) * 0.022,
                    )
                path[:, j + 1] = path[:, j] + unit(axis) * L
        tilt = (
            T(basis)
            @ zr(pi)
            @ xr(-0.037 * (1.0 - free))
            @ zr(-sign * (0.064 + 0.138 * back))
            @ yr(sign * (pi * 0.5 - 0.112 * free))
        )
        r = {k: tilt @ v for k, v in h.rotations().items()}
        t.solve_arm(
            sign,
            wrist,
            palm=r["Wrist" + side(sign)],
            pole=pole,
            hand_map=r,
            twirl=-9 * sign,
        )
    return t


def birthday(w, shot):
    from dining import park, wave

    t = Performance(w, shot, "Lead", "11", lambda u: 0.011 + 0.16 * u)
    u = t.u
    n = t.t
    if shot == "10":
        # Read the number of candles, do a double take, then wave away the count.
        shock = pulse(u, 0.031, 0.131, 0.152, 0.304)
        read = pulse(u, 0.134, 0.252, 0.321, 0.462)
        no = pulse(u, 0.268, 0.412, 0.627, 0.782)
        laugh = sweep(u, 0.325, 0.503)
        thanks = sweep(u, 0.712, 0.923)
        head = track(
            [
                (0.0, -4.0),
                (0.122, -1.0),
                (0.237, 9.0),
                (0.386, -18.0),
                (0.526, 11.0),
                (0.637, -5.0),
                (0.738, 24.0),
                (0.834, 19.0),
                (0.964, -9.0),
                (1.0, -6.0),
            ],
            u,
        )
        t.sway(
            -2 + head * 0.241,
            -6.6 * shock + 11.21 * read - 5.4 * no + 6.08 * thanks + 1.24 * np.sin(n * 9.6),
            -4.36 * no + 4.1 * thanks + 1.27 * np.cos(t.phase),
        )
        t.head(
            head,
            -5 + 8.1 * shock - 12.17 * read + 9.52 * no - 4.11 * thanks + 1.7 * np.sin(n * 6.27),
            5.2 * no + 1.78 * np.cos(t.phase),
            0.16,
        )
        t.acting(
            press=0.0,
            smile=0.396 - 0.217 * shock + 0.527 * laugh,
            cheek=0.246 + 0.476 * laugh,
            wide=0.361 * shock,
            brows=0.134 + 0.57 * shock + 0.178 * no + 0.085 * np.sin(n * 6.33),
            blink=np.maximum(
                blink(u, 0.039, 0.218, 0.42, 0.59, 0.837, width=0.016),
                0.73 * pulse(u, 0.353, 0.437, 0.556, 0.65),
            ),
            jaw=0.137 + 0.32 * shock + 0.37 * laugh + 0.163 * np.sin(n * 14.0) * laugh,
            round=0.67 * shock,
            look_up=-0.296 + 0.212 * laugh - 0.187 * read,
            look_x=0.21 * np.sin(n * 7.0) * read + head * 0.012,
            asym=0.15 + 0.21 * np.cos(n * 2.1),
        )
        wave(t, -1, 0.276, 0.423, 0.637, 0.784, 6.93)
        park(t, 1)
        t.vocal = 0.811
    elif shot == "26":
        wish = pulse(u, 0.031, 0.187, 0.385, 0.503)
        breathe = pulse(u, 0.43, 0.521, 0.544, 0.617)
        blow = pulse(u, 0.531, 0.625, 0.725, 0.816)
        done = sweep(u, 0.752, 0.941)
        t.sway(
            0.86 * np.cos(n * 2.7) - 2.09 * wish,
            9.7 * wish - 8.18 * breathe + 18.62 * blow - 3.78 * done,
            1.395 * np.sin(n * 2.41) + 1.892 * done,
        )
        t.head(
            1.82 * np.cos(n * 2.7) + 16 * done,
            -9.0 - 10.4 * wish + 11.36 * breathe - 3.62 * blow + 14.2 * done,
            -0.93 - 2.0 * np.cos(n * 1.936) + 3.24 * done,
            0.083,
        )
        t.acting(
            smile=0.482 + 0.101 * wish - 0.451 * blow + 0.411 * done,
            cheek=0.264 + 0.28 * done + 0.225 * blow,
            wide=0.117 * breathe,
            brows=0.047 + 0.352 * breathe - 0.271 * blow + 0.26 * done,
            blink=np.maximum.reduce(
                [
                    blink(u, 0.064, 0.542, 0.891, width=0.018),
                    pulse(u, 0.103, 0.138, 0.376, 0.424),
                    0.698 * blow,
                ]
            ),
            jaw=0.138 - 0.136 * wish + 0.408 * breathe + 0.023 * blow + 0.428 * done,
            press=0.46 * wish,
            round=0.27 * breathe + 0.846 * blow,
            look_up=-0.316 + 0.24 * done,
            look_x=0.092 * np.sin(n * 2.136) + 0.067 * done,
            asym=0.13 * done,
        )
        lift = pulse(u, 0.012, 0.188, 0.374, 0.538)
        applaud(t, lift, 0.0, 0.0, hold=True)
        t.vocal = 0.831 * (1.0 - pulse(u, 0.032, 0.11, 0.758, 0.852))
    elif shot == "27":
        # A beat of disbelief, a grateful bow to each side, then join the applause.
        laugh = 0.5 + 0.5 * np.sin(12.61 * n)
        bow = pulse(u, 0.192, 0.284, 0.309, 0.382) + pulse(u, 0.518, 0.599, 0.619, 0.703)
        turn = track(
            [
                (0.0, 15.0),
                (0.143, -18.0),
                (0.296, -23.0),
                (0.449, 18.0),
                (0.588, 24.0),
                (0.734, 0.0),
                (0.907, -14.0),
                (1.0, 1.0),
            ],
            u,
        )
        ready = sweep(u, 0.835, 0.982)
        t.sway(
            0.427 * turn,
            -4.9 + 3.91 * laugh + 14.23 * bow + 6.14 * ready,
            2.314 * np.cos(3.357 * n),
        )
        t.head(
            turn,
            8.374 - 14.7 * bow - 14.3 * ready + 1.9 * np.sin(t.phase),
            -5.73 * np.cos(1.346 * n),
            0.143,
        )
        t.acting(
            press=0.0,
            smile=0.927 - 0.166 * bow,
            cheek=0.669 - 0.096 * bow,
            brows=0.214 + 0.261 * bow + 0.096 * np.cos(t.phase),
            jaw=0.427 + 0.237 * laugh - 0.204 * bow,
            wide=0.069 * ready,
            round=0.106 * bow,
            blink=np.maximum.reduce(
                [
                    blink(u, 0.12, 0.455, 0.664, 0.94, width=0.012),
                    0.79 * bow,
                    0.47 * (1.0 - ready) * laugh,
                ]
            ),
            look_up=-0.103 - 0.119 * bow - 0.172 * ready,
            look_x=0.014 * turn,
            asym=0.159 * np.cos(n * 3.66),
        )
        applaud(t, pulse(u, 0.327, 0.414, 0.827, 0.961), 2.284, 1.2)
        t.vocal = 0.863
    return t


def encore(w, shot):
    from gestures import number_one

    t = Performance(w, shot, "Lead", "11", lambda u: 0.019 + 0.117 * u)
    u = t.u
    second = shot == "28b"
    n = t.t
    time = pulse(
        u,
        -0.067 if second else -0.013,
        0.196 if second else 0.179,
        0.588 if second else 0.337,
        0.861 if second else 0.593,
    )
    smile = sweep(u, 0.268 if second else 0.31, 0.479)
    shrug = pulse(u, 0.476, 0.561, 0.589, 0.687)
    up = pulse(u, 0.56, 0.723, 0.914, 1.126) if not second else pulse(u, 0.324, 0.527, 0.592, 0.873)
    dip = np.sin(17 * u)
    t.sway(
        -10.6 * time + 4.93 * up,
        8.974 * time - 5.013 * smile + 1.34 * dip,
        -3.61 * time + 5.97 * up + 1.87 * np.cos(t.phase),
        vec(0.0, 0.0, 0.0131 * shrug),
    )
    t.head(
        17.08 * time - 24.5 * up + 7.339 * smile,
        -16.41 * time + 10.11 * smile + 1.914 * dip,
        4.16 * time - 11.271 * up + 4.1 * smile,
        0.181,
    )
    t.acting(
        smile=0.282 + 0.667 * smile,
        cheek=0.134 + 0.547 * smile,
        brows=0.207 + 0.264 * shrug + 0.14 * np.cos(12 * u),
        jaw=0.124 + 0.421 * smile + 0.156 * dip * up,
        round=0.221 * shrug,
        press=0.0,
        wide=0.165 * time,
        blink=np.maximum(
            blink(u, 0.031, 0.45, 0.853, width=0.027), 0.749 * pulse(u, 0.583, 0.69, 0.807, 0.927)
        ),
        look_x=0.217 * time - 0.176 * up + 0.095 * np.sin(n * 5.633),
        look_up=-0.123 - 0.374 * time + 0.22 * smile,
        asym=0.223 * dip,
    )
    # In the reprise both hands are up at the same time. Bring the
    # watch toward its own elbow as the other index rises to point at it.
    target = vec(
        0.194 - 0.16 * time + (0.036 * up * time if second else 0.0),
        -0.284 - 0.053 * time - 0.017 * np.sin(9.0 * u),
        0.842 + 0.187 * time + 0.024 * shrug,
    )
    direction = unit(vec(-0.237 - 0.724 * time, -1.0 + 0.763 * time, -0.094 + 0.147 * time))
    h = Hand(t.who, 1, "check", t.F).perform()
    palm = frame(-direction, vec(0.0, -0.514, 1.0)) @ yr(deg(-62.0 + 8 * time)) @ h.B
    t.solve_arm(
        1,
        target,
        palm=palm,
        twirl=-16.0 * time,
        pole=[0.871, 0.41, -0.73],
        shoulder=zr(-0.216 * time) @ yr(-0.17 * shrug),
    )
    # Strap frame from the wrist and the two ends of the forearm.
    wrist = t.at("Wrist.L")
    x = unit(t.at("Forearm.L") - wrist)
    z = unit(vec(0.0, -0.713 + 0.92 * time, 0.859))
    y = unit(np.cross(z, x))
    rot = np.stack((x, y, np.cross(x, y)), -1)
    # Centre the leather on the narrow forearm, clear of the thumb base
    # even when the wrist bends back to read the dial.
    t.watch = t.world @ rigid(rot, wrist + 0.022 * x)
    if second:
        high = vec(-0.17, -0.37, 1.001 + 0.018 * dip)
        out = unit(vec(0.84, -0.12, 0.531 + 0.14 * dip))
    else:
        high = t.at("Arm.R") + vec(
            -0.138 + 0.04 * np.sin(21 * u), -0.147, 0.225 + 0.034 * np.sin(17 * u)
        )
        out = unit(vec(0.181 + 0.121 * np.sin(17 * u), -0.204, 0.951))
    low = vec(-0.192, -0.294, 0.847 + 0.027 * shrug)
    dest = cross(low, high, up)
    dest[:, 1] -= 0.093 * np.sin(pi * up)
    direction = unit(cross(np.broadcast_to([0.2, -0.97, -0.183], out.shape), out, up))
    number_one(
        t,
        -1,
        dest,
        direction,
        up,
        [-0.651, 0.177, -0.78],
        17.0 * up,
        13.0 + 31 * up,
        relaxed=True,
    )
    t.vocal = 0.879
    return t


def sip(w, shot):
    from dining import park

    t = Performance(w, shot, "Lead", "11", lambda u: 0.035 + 0.131 * u)
    u = t.u
    n = t.t
    quiet = shot == "28c"
    if quiet:
        lift = 1.0 - sweep(u, -0.226, 0.357)
        turn = sweep(u, 0.13, 0.696)
        swallow = u * 0.0
        drink = u * 0.0
        tilt = drink
    else:
        lift = pulse(u, 0.038, 0.26, 0.405, 0.623)
        turn = sweep(u, 0.563, 0.891)
        swallow = pulse(u, 0.384, 0.442, 0.478, 0.516)
        drink = pulse(u, 0.215, 0.276, 0.391, 0.457)
        tilt = pulse(u, 0.213, 0.341, 0.363, 0.447)
    sigh = pulse(u, 0.471, 0.586, 0.642, 0.788)
    # At the window the eyes go first. Let the ribcage follow the head
    # as he turns past the guest sitting on the right.
    chest = 46.21 * sweep(u, 0.184, 0.749) if quiet else 33.62 * turn
    glance = 71.2 if quiet else 52.58
    t.sway(
        chest - 4.23 * drink,
        1.74 + 4.1 * lift - 4.11 * tilt - 5.28 * sigh,
        -1.623 * np.sin(2.3 * n) - 2.54 * turn,
    )
    t.head(
        -6.4 * lift + glance * turn + 4.737 * sigh,
        -5.0 + 14.63 * tilt + 11.316 * turn + 5.32 * swallow + 1.326 * np.sin(3.146 * n),
        -3.11 * drink + 4.31 * turn,
        0.137,
    )
    t.acting(
        smile=0.346 - 0.326 * drink + 0.19 * sigh + 0.347 * turn,
        cheek=0.244 + 0.171 * turn + 0.24 * swallow,
        blink=np.maximum.reduce(
            [
                blink(u, 0.054, 0.507, 0.754, width=2.86 / t.F),
                pulse(u, 0.186, 0.251, 0.391, 0.466) if not quiet else 0.32 * swallow,
            ]
        ),
        brows=0.16 + 0.17 * turn - 0.152 * drink + 0.061 * np.sin(3.23 * n),
        wide=0.094 * turn,
        jaw=0.133 + 0.177 * sigh - 0.064 * drink + 0.091 * turn,
        press=0.56 * swallow,
        round=0.121 + 0.563 * drink,
        look_up=-0.17 - 0.159 * lift + 0.34 * turn + 0.069 * np.sin(2.34 * n),
        asym=0.116 * np.cos(t.phase),
        look_x=-0.179 * lift
        + 0.309 * sweep(u, 0.527 if not quiet else 0.085, 0.752 if not quiet else 0.347),
    )
    park(t, 1)
    if quiet:
        # Continue the empty-handed gesture at the end of the watch shot.
        park(t, -1)
        t.vocal = 0.633
        return t
    # Lip edge measured from ring 16 of the pursed vowel. Align the nearest
    # point on the inner bevel, rather than aiming the wrist at the mouth.
    lip = t.at("Skull", 1) + mul(t.R["Skull"], [0.0, -0.1379, -0.0812])
    az = deg(-7.37 * lift + 1.41 * np.sin(2.11 * n))
    r = zr(az) @ xr(deg(-4.36 * lift - 15.81 * tilt - 1.171 * np.sin(3.01 * n) * lift))
    contact = lip - mul(r, [0.0, 0.0539, 0.0889])
    settle = vec(-0.076 + 0.055 * sigh, -0.427 - 0.011 * np.sin(n * 2.14), 0.817 + 0.019 * lift)
    center = cross(settle, contact, lift)
    center[:, 1] -= 0.058 * np.sin(pi * lift)
    center[:, 0] -= 0.027 * np.sin(pi * lift)
    # Turn the handle slightly toward the actor as he reaches.
    post = r @ zr(deg(9.38 + 38.2 * lift))
    pos = center - mul(post, [0.1202, 0.0, 0.0])
    t.amber(-1, pos, post, [-0.719, 0.228, -0.663])
    t.beer = point(t.world @ t.props[".R"], [0.1202, 0.0, 0.0])
    t.swallow = sweep(u, 0.32, 0.465)
    t.lip_error = length(
        t.beer + mul(t.world[:, :3, :3] @ r, [0.0, 0.0539, 0.0889]) - point(t.world, lip)
    )
    t.vocal = 0.858 * (1.0 - pulse(u, 0.139, 0.197, 0.485, 0.562))
    return t
