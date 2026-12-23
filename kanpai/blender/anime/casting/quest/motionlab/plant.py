"""Shoe contact constraints in set coordinates for the two horizontal paths."""

import numpy as np

from joints import (
    T,
    aim,
    angle,
    around,
    length,
    lowpass,
    mul,
    partial,
    rotvec,
    smooth,
    unit,
    vec,
    xr,
    zr,
)
from players import cross, sweep


def direction(x):
    return around(x, length(x))


def filtered(angles, passes=2):
    """Low-pass in tangent space about a nearby frame, away from the pi seam."""
    if not passes:
        return angles
    base = angles[len(angles) // 2]
    return direction(lowpass(rotvec(angles @ T(base)), passes)) @ base


def mix_delta(original, prediction, amount, cap, passes=3):
    """Blend a bounded, smoothed global rotation residual."""
    v = lowpass(rotvec(prediction @ T(original)), passes)
    r = length(v)
    max_r = np.deg2rad(cap)
    return around(v, amount * max_r * np.tanh(r / max_r)) @ original


def floor(t):
    z = {"23": -0.002, "30a": 0.0035}[t.shot]
    return z - t.world[:, 2, 3]


def gaps(t, soles):
    return np.array(
        [
            t.at("Foot" + tag)[:, 2]
            + (t.R["Foot" + tag][:, 2] @ soles[t.who + tag].T).min(1)
            - floor(t)
            for tag in (".L", ".R")
        ]
    )


def solve(t, root, rotations, feet, sole_rot, poles, polish=True):
    """Keep both targets while preventing a knee snap near full extension."""
    offsets = {}
    ceilings = []
    for tag in feet:
        a, b = "Thigh" + tag, "Shin" + tag
        off = offsets[tag] = mul(rotations, t.rest[a][0] - t.rest["Pelvis"][0])
        reach = (t.L(a) + t.L(b)) * 0.9978
        horizontal = length((root + off - feet[tag])[:, :2])
        if (horizontal >= reach).any():
            raise ValueError("Step exceeds available leg length")
        ceilings.append(feet[tag][:, 2] - off[:, 2] + np.sqrt(reach**2 - horizontal**2))
    limit = np.minimum(*ceilings)
    # Smooth minimum without relaxing the geometric upper bound. Spread
    # the lowering either side of extension, before solving both legs.
    height = root[:, 2].copy()
    for i in range(3 if polish else 1):
        if not polish:
            height = np.minimum(height, limit)
            break
        height = -np.logaddexp(-height / 0.004, -limit / 0.004) * 0.004
        if i < 2:
            height = lowpass(height, 2)
    root[:, 2] = height
    t.place("Pelvis", rotations, root)
    for tag, foot in feet.items():
        a, b = "Thigh" + tag, "Shin" + tag
        hip = root + offsets[tag]
        axis = unit(foot - hip)
        radius = length(foot - hip)
        d = (radius**2 + t.L(a) ** 2 - t.L(b) ** 2) / (2 * radius)
        perpendicular = unit(np.cross(axis, np.cross(poles[tag], axis)))
        h = np.sqrt(np.maximum(0.0, t.L(a) ** 2 - d**2))
        knee = hip + axis * d[:, None] + perpendicular * h[:, None]
        upper = aim(t.bone(a), knee - hip)
        t.place(a, upper)
        t.place(b, aim(mul(upper, t.bone(b)), foot - knee) @ upper)
        t.place("Foot" + tag, sole_rot[tag])
        if length(t.at("Foot" + tag) - foot).max() > 1.0e-7:
            raise ValueError("IK did not hold the ankle")


def step_in(t, soles):
    """Add a compact final left step instead of freezing a mid-stride pose.

    This is a directed change to the guide for the river take. Preserve the
    last right heel strike. At the new mark favour the loaded side, then
    release a little with the breath just before the smile.
    """
    f = np.arange(t.F)
    land = sweep(f, 71, 88)
    post = sweep(f, 61, 89)
    turning = sweep(f, 64, 94)
    inhale = sweep(f, 82, 97) - sweep(f, 98, 117)
    root = t.at("Pelvis")
    root[:, 1] -= 0.178 * post + 0.017 * inhale
    root[:, 0] -= 0.032 * (sweep(f, 64, 78) - sweep(f, 79, 96)) + 0.011 * post
    root[:, 2] += 0.041 * sweep(f, 71, 88) + 0.005 * inhale
    original = t.R.copy()
    pelvis = original["Pelvis"]
    pelvis = mix_delta(pelvis, zr(0.105 + 0.024 * inhale), turning, 55)
    feet, rot, poles = {}, {}, {}
    for side, tag in [(1, ".L"), (-1, ".R")]:
        shoe = "Foot" + tag
        v = feet[tag] = t.at(shoe)
        r = original[shoe]
        if side == 1:
            # Release from the toe, swing inside the original stride, and
            # arrive with the heel first. The other leg keeps its mark.
            flat = zr(np.full(t.F, 0.035))
            pitch = 0.224 * (sweep(f, 69, 76) - sweep(f, 76, 83))
            pitch -= 0.094 * (sweep(f, 79, 85) - sweep(f, 85, 90))
            r = mix_delta(r, flat, sweep(f, 66, 71), 80)
            r = zr(0.12 * land) @ r @ xr(pitch)
            path = mul(t.world[0, :3, :3].T, t.world[:, :3, 3] - t.world[0, :3, 3])
            start = v[68] + path[68]
            dest = np.array([0.099, -0.141, 0.13]) + path[-1]
            p = start + (dest - start) * land[:, None] - path
            p[:, 0] += 0.009 * np.sin(np.pi * land)
            v[68:, :2] = p[68:, :2]
            height = 0.046 * np.sin(np.pi * sweep(f, 71, 87)) ** 1.3
            blend = sweep(f, 65, 69)
        else:
            r = mix_delta(r, zr(np.full(t.F, -0.033)), sweep(f, 70, 78), 75)
            height = 0.0
            blend = sweep(f, 69, 74)
        rot[tag] = r
        poles[tag] = vec(side * 0.084 + 0.079 * turning, -1.0, 0.0)
        base = floor(t) - (r[:, 2] @ soles[t.who + tag].T).min(1)
        v[:, 2] = cross(v[:, 2], base + 0.00075 + height, blend)
    solve(t, root, pelvis, feet, rot, poles)
    for k in t.parents:
        if k != "Pelvis" and not k.startswith(("Thigh", "Shin", "Foot")):
            t.place(k, original[k])


def anchor_xy(xy, r, vertices, contact):
    """Integrate the moving heel/toe pivot on adjacent planted frames.

    The surface point that was lowest at the previous instant is held
    stationary. Interpolate the tiny residual translation through flight.
    """
    ids = np.argmin(r[:, 2] @ vertices.T, axis=1)
    before = vertices[ids[:-1]]
    drift = np.diff(xy, axis=0) + mul(np.diff(r, axis=0), before)[:, :2]
    corrections = np.zeros_like(xy)
    spans = np.flatnonzero(np.diff(np.r_[0, contact, 0])).reshape(-1, 2)
    if not len(spans):
        raise ValueError("Never found a support interval")
    for start, stop in spans:
        piece = corrections[start:stop]
        piece[1:] = -np.cumsum(drift[start : stop - 1], axis=0)
        piece -= np.median(piece, axis=0)
    valid = np.flatnonzero(contact)
    for j in range(2):
        corrections[:, j] = np.interp(np.arange(len(xy)), valid, corrections[valid, j])
    return xy + corrections


def legs(t, mapping, soles, root, prediction, contact):
    """Use neural swing shape, pelvis and knee direction, respect set marks."""
    path = mapping.path
    original = t.at("Pelvis")
    raw = root.copy()
    # In each actor's units rather than the model's absolute rest height.
    delta = lowpass(raw - original, 4)
    range_ = np.array([0.032, 0.036, 0.026])
    root = lowpass(original + np.tanh(delta / range_) * range_ * [0.88, 0.83, 0.69], 2)
    hips = mix_delta(t.R["Pelvis"], prediction[:, 0], 0.79, 16)
    hips = filtered(hips, 2)
    gap = gaps(t, soles)
    gaps_after = []
    feet, rot, poles = {}, {}, {}
    for side, tag, i, index in [(1, ".L", 22, 0), (-1, ".R", 26, 1)]:
        a, b, shoe = [x + tag for x in ("Thigh", "Shin", "Foot")]
        vertices = soles[t.who + tag]
        predicted_hip = raw + mul(prediction[:, 0], t.rest[a][0] - t.rest["Pelvis"][0])
        top = mul(prediction[:, i], t.bone(a))
        bottom = mul(prediction[:, i + 1], t.bone(b))
        arc = predicted_hip + top + bottom
        ankle = t.at(shoe)
        weight = smooth((gap[index] - 0.003) / 0.034)
        swing = 1 - contact[:, 2 * index : 2 * index + 2].mean(1)
        mix = weight * (0.25 + 0.65 * swing)
        # Retain the captured heel roll at takeoff and landing.
        r = mix_delta(t.R[shoe], prediction[:, i + 2], 0.68 * mix, 33)
        r = rot[tag] = filtered(r, 4)
        target = feet[tag] = ankle + path
        delta = lowpass(arc - ankle, 2)
        bound = np.array([0.019, 0.066])
        target[:, :2] += mix[:, None] * bound * np.tanh(delta[:, :2] / bound)
        target[:, :2] = cross(target[:, :2], lowpass(target[:, :2], 2), weight)
        clear = np.maximum(0.0, gap[index] - 0.0025)
        high = clear + 0.037 * mix * np.tanh(delta[:, 2] / 0.037)
        clear = cross(clear, lowpass(high, 2), weight)
        clear[gap[index] <= 0.003] = 0.0
        gaps_after.append(clear)
        base = floor(t) - (r[:, 2] @ vertices.T).min(1)
        target[:, 2] = base + 0.00075 + clear
        target[:, :2] = anchor_xy(target[:, :2], r, vertices, clear < 0.0023)
        target -= path
        # Guide yaw with the bent knee. At extension the cross product
        # becomes ill-conditioned and the anatomical pole takes over.
        forward = vec(side * 0.086, -1.0, 0.0)
        pole = unit(np.cross(top + bottom, np.cross(top, top + bottom)))
        poles[tag] = lowpass(cross(forward, pole, 0.48 * sweep(angle(top, bottom), 0.21, 0.69)), 4)
    from balance import optimize

    optimize(t, root, hips, feet, poles, np.stack(gaps_after, axis=1))
    solve(t, root, hips, feet, rot, poles, polish=False)
