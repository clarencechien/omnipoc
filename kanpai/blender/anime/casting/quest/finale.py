"""Second and last chorus. Accelerate into the jump, then linger on the toast."""

from math import pi, tau
import numpy as np
from joints import (
    vec,
    xr,
    yr,
    zr,
    point,
    rigid,
    mul,
    T,
    frame,
    unit,
    aim,
    angle,
    length,
    triangle,
    lowpass,
)
from bones import side
from players import Performance, cross, sweep, pulse, track, blink, deg
from gestures import hang, number_one
from celebrate import pinch_grip, applaud


def reprise(w, name):
    # The same five original handle locks, now approaching the beat from
    # half-extension. The audible kan-pai starts at frame three.
    path = [
        (0.0, 0.208),
        (0.083, 0.325),
        (0.129, 0.404),
        (0.168, 0.453),
        (0.463, 0.571),
        (0.647, 0.672),
        (0.849, 0.813),
        (1.0, 0.903),
    ]
    t = Performance(w, "28a", name, "11", path, keep=True)
    k = t.index
    u = t.u
    shout = pulse(u, 0.009, 0.089, 0.242, 0.31)
    laugh = pulse(u, 0.356 + 0.021 * k, 0.613 + 0.021 * k, 0.748, 0.943)
    lead = name == "Lead"
    owner = name == "Host"
    t.head(
        (2.38 + 3.87 * np.sin(t.phase)) * (1.0 if lead else 0.429),
        3.1 + 5.19 * shout + 5.73 * laugh * (1.0 if lead else 0.614),
        2.3 * np.sin(t.phase),
        0.756 if not lead else 0.491,
    )
    t.acting(
        press=0.015,
        smile=0.671 + 0.247 * shout + 0.188 * laugh,
        cheek=0.391 + 0.278 * laugh + 0.145 * shout,
        look_up=t.controls["look_up"] + 0.089 * shout,
        look_x=t.controls["look_x"] * 0.963,
        jaw=0.22 + 0.341 * shout + 0.24 * laugh + 0.114 * np.sin(k + u * 31),
        round=0.08 + 0.12 * shout,
        brows=0.211 + 0.271 * shout + 0.053 * np.sin(t.phase),
        asym=0.18 * np.sin(t.phase),
        blink=np.maximum(
            blink(u, 0.26 + 0.049 * k, 0.713 + 0.059 * k, width=0.024),
            laugh * (0.421 if lead else 0.829),
        ),
        wide=0.079 * shout,
    )
    t.vocal = 0.962 if lead else (0.64 if not owner else 0.386)
    return t


def parabola(t, who):
    """Centred vertical ballistic arc with two short ramps for knees and ankles.

    t is shot time. Return ascent and load in metres, the silhouette and
    the velocity break entering the crouch. Preserve shoe positions at rest.
    """
    x = t.t
    start = 1.638 + {"Lead": 0.0, "Junior": 0.094, "Senior": 0.161}[who]
    span = {"Lead": 0.472, "Junior": 0.374, "Senior": 0.271}[who]
    # The last few seconds of the cheer slow down at the top of the arc.
    q = (x - start) / span
    local = np.where(q < 0.21, q, np.where(q < 2.03, 0.21 + (q - 0.21) * 0.319, 0.79058 + q - 2.03))
    inside = np.clip(local, 0.0, 1.0)
    air = 4 * inside * (1.0 - inside)
    height = air * 9.81 * span * span / 8
    # Anticipation before launch and weight uptake at landing.
    land = start + span * 2.23942
    load = pulse(x, start - 0.539, start - 0.237, start - 0.179, start)
    load += pulse(x, land, land + 0.127, land + 0.183, land + 0.631)
    return height, air, load, land


def lower_body(t, air, anc):
    """Two-link leg IK. Anchor the feet through launch and touchdown."""
    for sign in (-1, 1):
        tag = side(sign)
        thigh, shin, shoe = [k + tag for k in ("Thigh", "Shin", "Foot")]
        p = t.joint(thigh)
        bias = (0.118 if sign == 1 else 0.065) * (0.58 if t.who == "Senior" else 1.0)
        target = anc[tag] + vec(
            0.046 * sign * air, 0.117 * air + bias * air, 0.049 * air + bias * air
        )
        knee, end = triangle(
            p,
            target,
            t.L(thigh),
            t.L(shin),
            [0.21 * sign, -1.0, 0.09],
            straight=0.99991,
            flex=0.111,
        )
        r = aim(t.bone(thigh), knee - p)
        t.place(thigh, r)
        t.place(shin, aim(mul(r, t.bone(shin)), end - knee) @ r)
        t.place(shoe, xr(air * 0.392) @ yr(air * sign * 0.16) @ t.R[shoe])
        if "Toe" + tag in t.parents:
            t.place("Toe" + tag, t.R[shoe])


def jump_lens(i, u, hero):
    """Shared camera rail for projection checks and the Cycles shot."""
    if i <= 97:
        up = sweep(u, 0.119, 0.21) - sweep(u, 0.286, 0.426)
        return (
            1.986,
            (-0.23 + 0.411 * u, -3.677 - 0.142 * up, 1.681 + 0.569 * up),
            (0.0, 0.531, 1.389 + 0.118 * up),
            38.62 - 1.51 * up,
            8.7,
            (0.0, 0.217, 1.541),
        )
    if i <= 142:
        return 0.743, (-0.231, -1.169, 1.463), hero + [-0.021, -0.083, -0.041], 50.23, 5.2, hero
    v = (i - 143) / 82.0
    return (
        1.974,
        (0.817 - 1.173 * v, -3.591 - 0.213 * v, 2.25 - 0.083 * v),
        (0.014, 0.268, 1.38),
        37.31 + 2.613 * v,
        7.8,
        (0.0, 0.586, 1.451),
    )


def jump(w, name):
    if name == "Host":
        t = Performance(w, "21", name, "11", lambda u: 0.049 + 0.83 * u)
        t.head(9.0 + 6.0 * np.sin(t.phase), 2.0 + 6.9 * np.sin(t.phase * 2), -3.76, 0.642)
        t.acting(
            blink=blink(t.u, 0.078, 0.324, 0.567, 0.93, width=0.016),
            smile=0.78 + 0.163 * np.sin(t.phase) ** 2,
            cheek=0.51 + 0.219 * np.sin(t.phase) ** 2,
            press=0.0,
            jaw=0.284 + 0.184 * np.cos(t.phase * 3),
        )
        t.vocal = 0.493
        return t
    t = Performance(w, "21", name, "28d", lambda u: 0.017 + 0.139 * u)
    u = t.u
    ix = ("Junior", "Lead", "Senior", "Bob", "Pony").index(name)
    back = ix < 3
    s = (-1, -1, 1, -1, 1)[ix]
    # Open the foreground pair toward each other. Their cups must miss both
    # rear faces in projection during the jump as well as on the landing.
    x, y, yaw = [
        (-0.846, 0.871, 12.6),
        (-0.028, 1.01, -3.17),
        (0.838, 0.889, -14.0),
        (-0.952, -0.688, 107.1),
        (0.932, -0.739, -108.3),
    ][ix]
    rising = track(
        [
            (0.0, 0.011),
            (0.097, 0.46),
            (0.143, 0.317),
            (0.189, 1.0),
            (0.302, 0.947),
            (0.354, 0.767),
            (0.413, 0.883),
            (0.483, 0.472),
            (0.559, 0.716),
            (0.631, 0.421),
            (0.711, 0.973),
            (0.829, 0.676),
            (0.946, 0.864),
            (1.0, 0.482),
        ],
        u - 0.009 * ix,
    )
    rising = lowpass(rising, 11)
    cheer = pulse(u, 0.073, 0.178, 0.346, 0.477) + pulse(u, 0.623, 0.743, 0.892, 1.143)
    jump, air, crouch, land = parabola(t, name) if back else (0.0 * u, 0.0 * u, 0.0 * u, 0.0)
    anc = {side(a): t.at("Foot" + side(a)) for a in (-1, 1)}
    t.locate(vec(x, y, jump), yaw)
    n = t.t
    t.sway(
        -s * 7.71 * cheer + 3.8 * np.sin(t.phase),
        3.6 + 11.0 * crouch - 8.1 * rising - 6.1 * air,
        s * (3.5 - 6.37 * rising) - 3.341 * np.cos(t.phase),
        vec(0.022 * np.sin(t.phase), 0.023 * crouch, -0.113 * crouch),
    )
    lower_body(t, lowpass(air**1.51, 2), anc)
    t.head(
        -s * (14.1 * (ix != 1) + 3.7 * np.sin(t.phase))
        + (11.4 * np.sin(n * 2.3) if ix == 1 else 0.0),
        1.3 + 6.51 * air + 4.6 * cheer + 2.16 * np.cos(t.phase * 1.8),
        -4.1 * s + 3.7 * np.cos(t.phase),
        0.166,
    )
    t.acting(
        press=0.0,
        smile=0.64 + 0.262 * cheer + 0.096 * air,
        cheek=0.39 + 0.326 * cheer + 0.109 * air,
        jaw=0.351 + 0.321 * cheer + 0.143 * np.sin(n * 13.3 + ix),
        round=0.049 + 0.215 * (1.0 - cheer),
        blink=np.maximum(
            blink(
                u,
                0.113 + 0.011 * ix,
                0.325 + 0.018 * ix,
                0.574 + 0.013 * ix,
                0.881 + 0.02 * ix,
                width=0.014,
            ),
            0.374 * air + 0.264 * cheer,
        ),
        brows=0.139 + 0.436 * cheer + 0.077 * np.cos(t.phase),
        look_up=0.143 + 0.173 * air,
        look_x=-s * 0.146 + 0.18 * np.cos(t.phase),
        asym=0.217 * np.cos(t.phase),
    )
    tag = side(s)
    clavicle = yr(-s * 0.293 * rising) @ zr(-s * 0.179 * rising)
    sh = t.at("Arm" + tag)
    # Bring the stein upwards away from the face. A slight global tilt
    # follows the arc, keeping the crown of foam over the glass.
    reach = vec(
        s * (0.064 + 0.151 * rising + 0.028 * np.cos(t.phase)),
        -0.319 + 0.171 * rising,
        -0.173 + (0.501 if back else 0.473) * rising + 0.032 * np.sin(t.phase * 1.89),
    )
    orientation = (
        zr(deg(s * (3.0 + 13.0 * rising)))
        @ yr(deg(s * (1.738 + 7.161 * rising)))
        @ xr(deg(-4.0 * air))
    )
    pole = vec(s * (0.62 + 0.098 * rising), 0.189 + 0.636 * rising, -0.742 + 1.39 * rising)
    pinch_grip(t, s, sh + reach, orientation, pole, 33.0, clavicle, -s * 16.84 * rising)
    # Empty hand folds into a second fist under the elbow.
    # The two adjacent elbows tuck inward as the rear pair land.
    tuck = (
        pulse(np.arange(1, t.F + 1), 58.0, 70.0, 76.0, 84.0) if name in ("Lead", "Senior") else 0.0
    )
    sh = t.at("Arm" + side(-s))
    dst = sh + vec(
        -s * (0.083 + 0.037 * np.sin(t.phase) - 0.016 * tuck),
        -0.251 + 0.074 * rising,
        -0.211 + 0.237 * rising + 0.054 * np.sin(t.phase * 1.46),
    )
    pinch_grip(
        t,
        -s,
        dst,
        yr(deg(-s * 28.0)) @ xr(deg(-32.0 + 13 * rising)),
        vec(-s * (0.72 - 0.11 * tuck), 0.324, -0.76),
        28.0,
    )
    t.props.pop(side(-s))
    t.vocal = 0.949 if ix == 1 else 0.797
    return t


def till(w, name):
    """Read down the slip, do a double take, then point to yourself."""
    from gestures import sheet_grip

    t = Performance(w, "29a", name, "28d", lambda u: 0.03 + 0.236 * u)
    u = t.u
    snap = pulse(u, 0.322, 0.391, 0.464, 0.576)
    read = sweep(u, 0.207, 0.392)
    lifted = sweep(u, 0.031, 0.234)
    cheer = sweep(u, 0.477, 0.703)
    laugh = cheer * (0.54 + 0.46 * np.cos(t.t * 10.41 + t.index))
    if name == "Host":
        t.locate((-1.626, 0.519, 0.0), 43.1)
        t.sway(
            -3.1 + 7.113 * lifted + 1.11 * np.cos(t.phase),
            2.915 + 3.14 * lifted - 4.1 * cheer,
            -3.84 * lifted + 1.937 * cheer,
        )
        t.head(
            16.7 - 6.47 * lifted + 14.847 * cheer,
            -4.1 - 6.39 * (read - cheer) + 2.164 * np.sin(t.phase * 2.6),
            -3.41 + 1.612 * np.cos(t.phase),
            0.134,
        )
        t.acting(
            press=0.018,
            smile=0.391 + 0.254 * lifted + 0.284 * cheer,
            cheek=0.28 + 0.431 * cheer,
            blink=np.maximum(
                blink(u, 0.041, 0.266, 0.497, 0.777, 0.937, width=0.016), 0.491 * cheer
            ),
            jaw=0.188 + 0.138 * np.sin(t.phase * 3.9) + 0.284 * cheer,
            brows=0.13 + 0.332 * lifted - 0.193 * cheer,
            round=0.081,
            look_x=0.217 + 0.221 * lifted,
            look_up=-0.241 + 0.178 * lifted,
            asym=0.129,
        )
        hand = vec(
            0.317 + 0.081 * lifted,
            -0.372 - 0.064 * lifted,
            1.251 + 0.155 * lifted + 0.025 * np.cos(t.phase * 1.42),
        )
        rot = zr(deg(-26.8 + 2.0 * lifted + 2.13 * np.cos(t.phase))) @ xr(
            deg(2.113 * np.sin(t.phase))
        )
        h = sheet_grip(
            t,
            1,
            hand,
            T(t.world[:, :3, :3]) @ rot,
            pole=[0.06, 1.1, -0.21],
            twirl=-13.7 * lifted,
            receipt=True,
            shoulder=yr(-0.19 * lifted) @ zr(-0.178 * lifted),
        )
        t.receipt = rigid(rot, point(t.world, h) + mul(rot, [0.112, 0.0, 0.054]))
        target = vec(
            -0.23 + 0.043 * lifted,
            -0.369 - 0.033 * cheer,
            1.086 + 0.047 * lifted + 0.027 * np.cos(t.phase),
        )
        t.solve_arm(
            -1,
            target,
            pole=[-0.71, 0.441, -0.452],
            roll=37.0,
            direction=[0.23, -0.93, -0.05],
            open_hand=True,
        )
    elif name == "Lead":
        t.locate((-0.116, 0.268, 0.0), -58.0)
        down = read - sweep(u, 0.391, 0.541)
        me = pulse(u, 0.41, 0.529, 0.651, 0.883)
        echo = track(
            [
                (0.0, 0.0),
                (0.391, 0.0),
                (0.491, 1.0),
                (0.554, 0.762),
                (0.629, 0.988),
                (0.839, 0.46),
                (1.0, 0.31),
            ],
            u,
        )
        t.sway(
            4.326 - 10.75 * lifted + 18.818 * echo,
            4.1 + 12.749 * down - 22.123 * echo - 3.473 * laugh,
            -3.53 * lifted + 7.132 * echo + 1.232 * np.cos(t.phase),
        )
        t.head(
            -8.784 - 12.362 * lifted + 19.0 * cheer,
            -4.274 - 21.47 * down + 9.79 * cheer + 4.131 * laugh,
            4.246 * down - 7.217 * me + 2.271 * np.cos(t.phase),
            0.149,
        )
        t.acting(
            press=0.0,
            smile=0.291 - 0.202 * read + 0.827 * cheer,
            cheek=0.163 + 0.49 * cheer + 0.13 * laugh,
            jaw=0.108 + 0.513 * snap + 0.481 * cheer + 0.138 * cheer * np.sin(t.phase * 5.13),
            wide=0.821 * snap + 0.16 * down,
            brows=0.152 + 0.638 * snap + 0.184 * laugh,
            round=0.098 + 0.689 * snap,
            blink=np.maximum(
                blink(u, 0.143, 0.309, 0.519, 0.774, 0.95, width=0.015), 0.673 * cheer
            ),
            look_x=-0.147 - 0.213 * lifted + 0.29 * cheer,
            look_up=-0.08 - 0.436 * down + 0.216 * me,
            asym=0.177 * np.cos(t.phase),
        )
        arm = t.at("Arm.R")
        chest = t.at("Chest", 1)
        here = cross(
            arm + vec(-0.074, -0.09, -0.416),
            chest + vec(-0.198, -0.288, -0.049 + 0.063 * np.sin(t.phase)),
            me,
        )
        here[:, 1] -= 0.13 * np.sin(me * pi)
        axis = unit(vec(0.134 + 0.846 * me, -0.893 + 1.27 * me, -0.41 + 0.419 * me))
        number_one(
            t, -1, here, axis, me, [-0.719, 0.223, -0.633], 17.1 * me, 12.5 * me, self_point=True
        )
        # Let the other hand hover outside the jacket as the torso recoils.
        sh = t.at("Arm.L")
        palm = sh + vec(
            0.051 + 0.026 * me,
            -0.193 - 0.06 * me,
            -0.383 + 0.116 * me + 0.019 * cheer * np.sin(t.phase),
        )
        t.solve_arm(
            1,
            palm,
            roll=-5.0,
            direction=[-0.426, -0.179, -0.881],
            pole=[0.662, 0.46, -0.634],
            bend=5.1,
        )
        t.vocal = 0.893
    else:
        k = ("Junior", "Bob", "Pony").index(name)
        t.locate((0.611 + 0.636 * k, 0.651 - 0.148 * k, 0.0), -32.0 - 11.0 * k)
        delay = 0.014 + 0.041 * k
        t.sway(
            4.922 * np.sin(t.phase) - 6.52 * read,
            3.361 + 6.0 * snap - 7.1 * cheer + 3.416 * laugh,
            4.13 * np.cos(t.phase),
        )
        t.head(
            -13.0 - 4.063 * np.sin(t.phase),
            2.3 - 15.711 * snap + 6.321 * cheer + 4.188 * laugh,
            4.736 * np.cos(t.phase * 1.12),
            0.221,
        )
        t.acting(
            press=0.03,
            smile=0.41 + 0.29 * lifted + 0.286 * cheer,
            cheek=0.224 + 0.452 * cheer,
            blink=np.maximum(
                blink(u, 0.056 + delay, 0.371 + delay, 0.701 + delay, 0.901 + delay, width=0.014),
                0.58 * laugh,
            ),
            jaw=0.212 + 0.436 * cheer + 0.103 * np.cos(t.phase * 3.0),
            wide=0.286 * snap,
            brows=0.081 + 0.314 * lifted,
            look_x=-0.26 - 0.116 * snap,
            look_up=-0.21 * snap + 0.101 * cheer,
            round=0.087 + 0.298 * snap,
            asym=0.177 * np.cos(t.phase),
        )
        applaud(t, sweep(u, 0.31 + delay, 0.486 + delay), 2.09 + 0.173 * k, 0.719 * k)
        t.vocal = 0.53
    return t
