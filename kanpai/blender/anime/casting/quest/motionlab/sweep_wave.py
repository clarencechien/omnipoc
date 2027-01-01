"""Shape the exposed flexor side of the arm when the left hand waves.

Pose-space corrective on the original skinned forearm, between the turned
cuff and the wrist. Keep the hand position, turn the radius and articulate
the thumb. Fit both the knit and blouse through the return to the desk.
"""

import numpy as np
from joints import unit, smooth, angle

CAST = ("Bob", "Pony")
REVISION = "wave | thumb and return v4"


THUMB = {"Bob": (-14.0, 16.0, -26.0), "Pony": (0.0, 5.0, -11.0)}


def adjust(t):
    if t.shot != "19" or t.who not in CAST:
        return
    from sweep_gesture import coordinates
    from joints import around, lowpass, length

    if ".L" in t.props or hasattr(t, "wave_thumb"):
        raise ValueError("Hands free for the greeting")
    wrist = t.at("Wrist.L")
    forearm = wrist - t.at("Forearm.L")
    high = (wrist - t.at("Arm.L"))[:, 2]
    opening = lowpass(smooth((high + 0.052) / 0.157), 6)
    # Start to open before the hand reaches the horizontal. The pronation
    # of the pink sleeve would otherwise conceal the thumb on the return.
    spin, fan, lift = THUMB[t.who]
    _, inside, forward = coordinates(t, ".L")
    spread = around(inside, np.radians(fan * opening)) @ around(forward, np.radians(lift * opening))
    roll = around(forearm, np.radians(spin * opening))
    if spin:
        for key, w in (("Forearm.L", 0.24), ("Twist.L", 0.78)):
            t.place(key, around(forearm, np.radians(w * spin * opening)) @ t.R[key])
        t.place("Wrist.L", roll @ t.R["Wrist.L"])
    for d in range(1, 6 if spin else 2):
        for j in range(1, 4):
            key = f"Finger.{d}.{j}.L"
            t.place(key, (roll @ spread if d == 1 else roll) @ t.R[key])
    drift = length(t.at("Wrist.L") - wrist).max() * 1000
    if not drift < 0.001:
        raise ValueError(("Changed wrist position", drift))
    t.wave_thumb = dict(roll_deg=spin, fan_deg=fan, lift_deg=lift, drift_mm=round(float(drift), 6))
    return t.wave_thumb


def load(t):
    shoulder, elbow, hand = (t.at(k + ".L") for k in ("Arm", "Forearm", "Wrist"))
    bend = np.degrees(angle(elbow - shoulder, hand - elbow))
    # Keep pressure off the cuff while the arm rests on the table.
    raised = smooth((hand[:, 2] - shoulder[:, 2]) / 0.109)
    return raised * (0.78 + 0.22 * smooth((bend - 40.0) / 48.0))


def pad(xyz, elbow, wrist, who):
    if who not in CAST:
        raise ValueError(who)
    axis = wrist - elbow
    core = xyz - elbow
    u = (core @ axis) / (axis @ axis)
    outward = unit(core - u[:, None] * axis)
    # The two cuffs finish at different distances down the radius. Leave
    # the turned-in edge loose and restore the taper below it.
    bob = who == "Bob"
    start, end = (0.240, 0.492) if bob else (0.208, 0.528)
    recover = smooth((u - start) / (end - start))
    tendon = 1.0 - smooth((u - 0.428) / 0.514)
    radial = 0.91 + 0.135 * outward[:, 0] - 0.085 * outward[:, 1]
    depth = (0.00545 if bob else 0.0056) * recover * tendon * radial
    return depth[:, None] * outward


def fit(a):
    if a.take.shot != "19" or a.who not in CAST:
        return
    if hasattr(a, "wave_pad"):
        raise ValueError("The wave was already dressed")
    if not hasattr(a.take, "wave_thumb"):
        raise ValueError("Keep the thumb open over the full wave")
    from performer import keys

    arm = a.surfaces["Arm.L"]
    trigger = load(a.take)
    # Forearm ends at the twist joint, near the middle of the forearm.
    elbow, wrist = a.take.rest["Forearm.L"][0], a.take.rest["Wrist.L"][0]
    base = np.array([v.co for v in arm.data.vertices])
    if not arm.data.shape_keys:
        arm.shape_key_add(name="Basis", from_mix=False)
    brush = arm.shape_key_add(name="Raise | forearm", from_mix=False)
    brush.relative_key = arm.data.shape_keys.reference_key
    brush.data.foreach_set("co", (base + pad(base, elbow, wrist, a.who)).astype("f").ravel())
    keys(arm.data.shape_keys, "value", trigger, "Wave", brush)
    import sweep_dart

    a.wave_curve = sweep_dart.bind(a)
    a.wave_pad = REVISION


def confirm(actors):
    if any(getattr(actors.get(k), "wave_pad", None) != REVISION for k in CAST):
        raise ValueError("Recheck both raised arms")
    return REVISION
