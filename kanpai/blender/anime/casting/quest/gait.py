"""Retarget paths by support points and limb lengths rather than translating a standing rig."""

import numpy as np
from players import Performance, cross, sweep, track, pulse, deg, blink, ortho, retime
from joints import (
    T,
    rigid,
    mul,
    point,
    length,
    vec,
    unit,
    xr,
    yr,
    zr,
    aim,
    triangle,
    frame,
    around,
    lowpass,
    angle,
)
from bones import side
from handpose import Hand


def walk(w, shot, who, action=None):
    donor = Performance(w, shot, "Lead", "30b", action)
    if who == "Lead":
        return donor
    t = Performance(w, shot, who, "28d", lambda u: 0.014 + 0.019 * u)
    t.walk = True
    t.toast = False
    scale = sum(t.L(k) for k in ("Thigh.R", "Shin.R")) / sum(
        donor.L(k) for k in ("Thigh.R", "Shin.R")
    )
    t.world = donor.world.copy()
    t.world[:, :2, 3] *= scale
    dz = t.rest["Foot.R"][0, 2]
    dz0 = donor.rest["Foot.R"][0, 2]
    pelvis = donor.at("Pelvis") * scale + vec(0.0, 0.0, dz - scale * dz0)
    t.place("Pelvis", donor.R["Pelvis"], pelvis)
    for k in t.parents:
        if k == "Pelvis":
            continue
        if k.startswith(("Thigh", "Shin", "Foot")):
            continue
        # Preserve the distinct shoulder widths but share the phase of the pendulum swing.
        t.place(k, donor.R[k])
    for sign in [-1, 1]:
        thigh, shin, shoe = [k + side(sign) for k in ("Thigh", "Shin", "Foot")]
        target = donor.at(shoe) * scale + vec(0.0, 0.0, dz - scale * dz0)
        if who == "Senior" and shot == "30a":
            # Keep the longer toe box clear as the back foot swings forward.
            shoe_profile = (
                np.array([[94.4, -120.8], [-159.0, -120.45], [-170.0, -119.85], [-244.4, -112.66]])
                * 0.001
            )
            floor = -(donor.R[shoe][:, 2, 1:] @ shoe_profile.T).min(1)
            speed = length(np.gradient(donor.world_at(shoe), axis=0))
            target[:, 2] = np.maximum(target[:, 2], floor + 0.005 * sweep(speed, 0.004, 0.058))
        root = t.joint(thigh)
        delta = root[:, 0] - donor.at(thigh)[:, 0] * scale
        target[:, 0] += np.median(delta)
        knee, end = triangle(
            root,
            target,
            t.L(thigh),
            t.L(shin),
            np.array([sign * 0.081, -1.0, 0.012]),
            straight=0.99994,
        )
        a = aim(t.bone(thigh), knee - root)
        t.place(thigh, a)
        t.place(shin, aim(mul(a, t.bone(shin)), end - knee) @ a)
        t.place(shoe, donor.R[shoe])
    return t


def toe_off(t):
    """Separate the departing or landing shoe from the ground during travel."""
    # The planted shoe stays still in world space while the hip advances.
    # During a transfer only lift the faster foot. The other shoe keeps
    # its captured support pose and its heel or toe pivot.
    speeds = {}
    for sign in (-1, 1):
        xy = t.world_at("Foot" + side(sign))[:, :2]
        step = length(np.diff(xy, axis=0))
        speeds[sign] = np.maximum(np.r_[0.0, step], np.r_[step, 0.0])
    for sign in (-1, 1):
        thigh, shin, shoe = [k + side(sign) for k in ("Thigh", "Shin", "Foot")]
        speed = speeds[sign]
        gain = sweep(speed, 0.004, 0.022) * sweep(speed - speeds[-sign], 0.0, 0.012)
        target = t.at(shoe) + vec(0.0, 0.0, 0.0042 * gain)
        hip = t.joint(thigh)
        joint = t.joint(shin)
        knee, end = triangle(hip, target, t.L(thigh), t.L(shin), joint - hip, 0.99999)
        upper = aim(joint - hip, knee - hip) @ t.R[thigh]
        lower = aim(t.at(shoe) - joint, end - knee) @ t.R[shin]
        moving = (gain > 0.0)[:, None, None]
        t.place(thigh, np.where(moving, upper, t.R[thigh]))
        t.place(shin, np.where(moving, lower, t.R[shin]))
        t.place(shoe, t.R[shoe])


def travel(t, start, heading=90.0):
    diff = t.world[:, 0, 3] - t.world[0, 0, 3]
    t.locate(np.asarray(start) + mul(zr(deg(heading)), vec(0.0, -diff, 0.0)), heading)
    return t


def support(t, origin, orientation, width=0.331):
    """Balance a parcel with both palms turned up. Do not scale the fingers."""
    for s in (-1, 1):
        h = Hand(t.who, s, "carry", t.F).perform(gesture=True)
        # Pad side is -s*X in glove space. Elevate the thumb around the file edge.
        x = unit(np.array([-s * 0.452, -0.892, -0.057]))
        B = frame(-x, np.array([s * 0.82, -0.56, -0.045]))
        wrist = origin + mul(orientation, np.array([s * (width * 0.5 + 0.018), 0.097, -0.026]))
        for d in range(1, 5):
            a = h.paths[:, d, 0]
            for j, segment in enumerate(np.diff(h.p[d], axis=0)):
                bend = (0.091, 0.027, -0.008)[j] + 0.026 * np.sin(3 * t.phase + d)
                ray = unit(vec(-s * bend, -1.0, (2.5 - d) * 0.065))
                a = a + ray * length(segment)
                h.paths[:, d, j + 1] = a
        fingers = {k: orientation @ B @ v for k, v in h.rotations().items()}
        t.solve_arm(
            s,
            wrist,
            hand_map=fingers,
            palm=fingers["Wrist" + side(s)],
            twirl=s * 6.24,
            pole=[s * 0.551, 0.106, -0.928],
        )
    # Take the midpoint between the driven knuckles, preserving the authored tilt.
    pad = 0.5 * (t.at("Finger.3.1.L", 1) + t.at("Finger.3.1.R", 1))
    delta = mul(T(orientation), pad - origin)
    base = origin + mul(orientation, vec(delta[:, 0], delta[:, 1] + 0.014, delta[:, 2] + 0.0092))
    t.stack = t.world @ rigid(orientation, base)


def steady(work, shot="06", who="Lead"):
    t = walk(work, shot, who, lambda u: 0.021 + 0.871 * u)
    u = t.u
    recover = sweep(u, 0.463, 0.718)
    strain = 1.0 - recover
    wobble = pulse(u, 0.047, 0.219, 0.383, 0.487)
    w = np.sin(t.phase * 3.06) * wobble
    lean = 8.1 * strain + 2.57 * w
    t.sway(1.4 * np.sin(t.phase * 1.23), lean, -5.0 * w + 1.32 * np.cos(t.phase * 2))
    t.head(
        -14.0 - 17.3 * recover - 6.42 * w,
        -8.5 * strain + 4.42 * recover + 3.0 * w,
        -5.3 * w + 3.5 * recover,
        0.114,
    )
    t.acting(
        smile=0.076 + 0.636 * recover,
        cheek=0.118 + 0.446 * recover,
        round=0.334 * strain + 0.217 * wobble,
        jaw=0.192 + 0.22 * wobble + 0.067 * np.sin(4 * t.phase),
        brows=-0.31 * strain + 0.853 * wobble + 0.183 * recover,
        wide=0.511 * wobble + 0.03,
        blink=blink(u, 0.137, 0.417, 0.615, 0.912, width=0.02),
        look_x=-0.112 - 0.264 * recover - 0.15 * w,
        look_up=-0.315 * strain + 0.271 * recover - 0.13 * w,
        press=0.176 * strain,
        asym=0.101 + 0.184 * recover,
    )
    z = t.at("Pelvis")[:, 2]
    origin = vec(
        0.026 * w, -0.304 - 0.088 * strain - 0.019 * wobble, z + 0.218 + 0.038 * strain + 0.026 * w
    )
    rotation = (
        zr(deg(3.3 * np.sin(1.76 * t.phase)))
        @ xr(deg(-5.62 - 2.41 * w))
        @ yr(deg(7.1 * w + 1.47 * np.cos(t.phase * 3)))
    )
    support(t, origin, rotation)
    if shot == "06":
        t.vocal = 0.71 + 0.164 * recover
    return t


def homeward(w, name):
    """Stagger both footfalls and eye lines after the group leaves the restaurant."""
    j = ("Junior", "Pony", "Lead", "Senior", "Bob").index(name)
    phase = (0.017, 0.166, 0.094, 0.296, 0.396)[j]
    rate = (0.486, 0.509, 0.48, 0.478, 0.511)[j]
    t = walk(w, "30a", name, lambda u: phase + rate * u)
    u = t.u
    # Paving tops vary by 6 mm. Bob takes the last step to the left
    # of the raised grate beside the threshold.
    start = [
        (-0.011, 1.312, 0.0046),
        (0.525, 0.591, 0.0055),
        (1.071, 0.013, 0.0046),
        # Senior starts 12 cm farther back, beyond the loose scarf fringe.
        (0.92124, -0.87704, 0.0043),
        (1.908, -0.875, 0.0046),
    ][j]
    heading = (-155.1, -152.3, -148.7, -155.7, -154.9)[j]
    travel(t, start, heading)
    toe_off(t)
    lift = pulse(u, -0.119, 0.371, 0.554, 1.113)
    smile = sweep(u, 0.126, 0.569)
    home = name == "Lead"
    tail = name == "Bob"
    backward = 1.0 if tail else (-0.44 if home else 0.37)
    look = lift * backward
    t.sway(look * 19.1, 2.17 - 3.28 * smile, 2.1 * np.sin(t.phase) + 2.0 * look)
    t.head(
        look * 46.9 + (9.0, -8.0, 8.0, 14.0, 5.0)[j],
        1.751 + 4.2 * smile + 2.4 * np.cos(t.phase),
        5.234 * look - 2.81 * np.sin(t.phase),
        0.221,
    )
    t.acting(
        press=0.019,
        jaw=0.232 + 0.157 * np.sin(t.t * 8.16 + j) + 0.163 * smile,
        smile=0.562 + 0.284 * smile,
        blink=blink(u, 0.061 + 0.049 * j, 0.631 + 0.067 * j, width=0.034),
        cheek=0.349 + 0.181 * smile,
        brows=0.181 + 0.139 * np.cos(t.phase),
        round=0.135 + 0.061 * np.cos(t.phase),
        asym=0.111 * np.sin(t.phase),
        look_x=0.09 + 0.314 * look,
        look_up=0.111 * smile - 0.084 * np.cos(t.phase),
    )
    if tail:
        a = 0.68 + 0.32 * np.cos(t.t * 11.41)
        sh = t.at("Arm.L")
        here = sh + vec(
            0.131 + 0.079 * a,
            -0.204 - 0.047 * np.cos(t.phase),
            0.197 + 0.04 * np.sin(t.phase * 1.31),
        )
        t.solve_arm(
            1,
            here,
            amount=0.532 + 0.468 * lift,
            open_hand=True,
            direction=vec(-0.327 + 0.846 * a, -0.127, 0.939),
            roll=32.0 + 13.0 * a,
            pole=[0.616, 0.29, -0.608],
            twirl=-25.0 * lift,
            arc=0.167,
            shoulder=yr(-0.188 * lift),
        )
    return t
