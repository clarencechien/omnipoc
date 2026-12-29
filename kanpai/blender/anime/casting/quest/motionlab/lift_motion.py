"""28d. Lead the loaded reach from the shoulder girdle, with the wrist planted.

Authoring space is metres, +X to the actor's left, -Y forward and +Z up.
The editable blade is an animation control, not a calibrated muscle model.
"""

from types import SimpleNamespace

import numpy as np

from bones import side
from cheers_motion import take as recorded
from joints import T, aim, angle, around, length, lowpass, mul, smooth, triangle, unit, vec
from sizing import CHART

# Loaded side, lift (mm), additional reach (mm), lead (frames at 25 Hz),
# upward rotation w.r.t. the collar (deg), elbow opening (deg).
STYLE = {
    "Lead": (-1, 16.0, 5.4, 2.16, 16.8, 1.87),
    "Junior": (-1, 14.8, 6.4, 1.54, 17.4, 2.42),
    "Senior": (1, 14.2, 4.0, 2.51, 14.6, 1.36),
    "Host": (1, 16.6, 5.9, 1.96, 16.3, 1.82),
    "Bob": (-1, 9.4, 4.1, 1.93, 15.4, 1.54),
    "Pony": (1, 11.7, 4.8, 1.33, 16.2, 2.20),
}


def helper(who):
    """New bone from the acromion towards the inferior angle, in design units."""
    s = STYLE[who][0]
    c = CHART[who]
    origin = c.shoulder * [s, 1, 1]
    delta = c.shoulder[0] * np.array([-0.42 * s, -0.31, 0.69])
    return "Scapula" + side(s), origin, origin + delta, "Clavicle" + side(s)


def rhythm(t, upper):
    """In the rib frame, ignore forward body pitch and the actor's head turns."""
    s, rise, reach, lead, blade, spread = STYLE[t.who]
    f = np.arange(t.F)
    elevation = np.degrees(angle(mul(T(t.R["Chest"]), upper), [0, 0, -1]))
    progress = lowpass(smooth((elevation - 26.0) / 78.0), 5)
    # Shift the rising portion, and let the lower angle settle behind the
    # arm on the way down. Fade in from zero, without a twitch at reversal.
    early = np.interp(f + lead, f, progress)
    late = np.interp(f - 0.87 * lead, f, progress)
    speed = lowpass(np.gradient(progress), 5)
    coming = smooth(0.5 + 25.0 * speed)
    load = progress * 0.25 + 0.75 * (late + (early - late) * coming)
    sweep = lowpass(load + 0.81 * speed, 3)
    return SimpleNamespace(
        load=load,
        sweep=sweep,
        elevation=elevation,
        travel=vec(0, -reach * sweep, rise * load) * 0.001,
        roll=np.deg2rad(blade * (0.42 * load + 0.58 * progress)),
        spread=np.deg2rad(s * spread * (0.48 * progress + 0.69 * np.sin(np.pi * load))),
    )


def transfer(t):
    """Re-solve the elbow in the transported bend plane. Keep every prop key."""
    (tag,) = t.props
    s = STYLE[t.who][0]
    if tag != side(s) or t.shot != "28d" or hasattr(t, "lift_control"):
        raise ValueError("Expected the unmodified 28d grip on the specified side")
    c, u, e, r, h = (part + tag for part in ("Clavicle", "Arm", "Forearm", "Twist", "Wrist"))
    pivot, old, elbow, wrist = [t.at(k) for k in (c, u, e, h)]
    chest = t.R["Chest"]
    control = rhythm(t, elbow - old)
    collar = old - pivot
    # Solve elevation and protraction on a sphere about the sternum. The
    # local acromion moves, but the sternum, neck and contralateral arm stay put.
    rot = aim(collar, collar + mul(chest, control.travel))
    t.place(c, rot @ t.R[c])
    shoulder = t.joint(u)
    axis = wrist - shoulder
    transported = aim(wrist - old, axis)
    pole = mul(around(unit(axis), control.spread) @ transported, elbow - old)
    hinge, tip = triangle(shoulder, wrist, t.L(u), t.L(e) + t.L(r), pole)
    if length(tip - wrist).max() > 1e-8:
        raise ValueError("Reach outside elbow workspace")
    t.place(u, aim(elbow - old, hinge - shoulder) @ t.R[u])
    sweep = aim(wrist - elbow, wrist - hinge)
    for key in (e, r):
        t.place(key, sweep @ t.R[key])
    for key, target in ((e, hinge), (h, wrist)):
        if length(t.joint(key) - target).max() > 1e-7:
            raise ValueError("Lost a joint in the closed chain: " + key)
    # Independent upward rotation and trailing posterior tilt, about the
    # shoulder on the moving clavicle. Don't pass humeral twist into the back.
    plane = unit([0.81 * s, -0.59, 0.0])
    turn = around(mul(chest, np.cross([0, 0, -1], plane)), control.roll)
    tilt = around(chest[:, :, 0], -np.deg2rad(3.1) * lowpass(control.load, 8))
    control.rotation = tilt @ turn @ t.R[c]
    t.lift_control = control
    t.check()
    return t


def take(work, who):
    return transfer(recorded(work, who))


def rigged(t):
    """Add the deformation channel after the 51-link capture and eyeline checks."""
    key, a, b, parent = helper(t.who)
    if key in t.parents:
        raise ValueError("Duplicate shoulder control")
    c = CHART[t.who]
    t.rest[key] = (np.array([a, b]) - c.ground) * c.unit * [1, -1, -1]
    t.parents[key] = parent
    t.place(key, t.lift_control.rotation)
    if not np.isfinite(t.D[key]).all() or np.max(abs(np.linalg.det(t.R[key]) - 1)) > 1e-7:
        raise ValueError("Invalid blade rotation")
    return t


def solo(work, who):
    return rigged(take(work, who))
