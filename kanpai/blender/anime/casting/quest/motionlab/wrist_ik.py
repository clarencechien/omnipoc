"""Refine GEM-X arms from single-camera detections and exact actor lengths.

All points are in calibrated pinhole camera coordinates. Input is the
raw retargeted shoulder, elbow and wrist sequence in metres, the six
screen detections with confidence and the intrinsics. No reference
animation, wrist-gap prior, known strike times, depth map or hand mask.
"""

import numpy as np
from scipy.signal import savgol_filter


def magnitude(x):
    return np.linalg.norm(x, axis=-1, keepdims=True)


def normalize(v):
    size = magnitude(v)
    if np.any(size < 1.0e-8):
        raise ValueError("Cannot form an axis from coincident joints")
    return v / size


def shoulders(pose, current, neutral):
    """Damp clavicle rotation relative to the predicted chest by half.

    In this frontal shot, carrying the full estimated rotation to the
    cartoon rig pinches the shoulder span. Preserve both clavicle lengths
    and translate each arm chain by its new shoulder's displacement.
    """
    if current.shape != pose[:, :2].shape or current.shape != neutral.shape:
        raise ValueError("Need a clavicle vector per shoulder")
    if not np.allclose(magnitude(current), magnitude(neutral), rtol=1.0e-5, atol=1.0e-7):
        raise ValueError("Clavicle lengths must agree")
    updated = magnitude(neutral) * normalize(current + neutral)
    return pose + np.tile(updated - current, (1, 3, 1))


def joint_pair(shoulder, elbow, wrist, elbow_hint, wrist_target):
    """Closest elbow on the constant-length circle for the proposed hand."""
    arm = magnitude(elbow - shoulder)
    fore = magnitude(wrist - elbow)
    base = wrist_target - shoulder
    axis = normalize(base)
    distance = np.clip(magnitude(base), np.abs(arm - fore) + 1.0e-6, arm + fore - 1.0e-6)
    mid = (arm**2 - fore**2 + distance**2) / (2 * distance)
    radius = np.sqrt(np.maximum(0, arm**2 - mid**2))

    def across(v):
        return v - axis * (v * axis).sum(-1, keepdims=True)

    pole = across(elbow_hint - shoulder)
    pole = np.where(magnitude(pole) > 1.0e-6, pole, across(elbow - shoulder))
    return shoulder + axis * mid + normalize(pole) * radius, shoulder + axis * distance


def solve_camera(pose, rays):
    """Least squares translation for two fixed shoulder anchors.

    X + tx = rx * (Z + tz), independently for horizontal and vertical.
    The two ray slopes must differ since the shoulder span sets scale.
    """
    ab = pose[:, :2]
    slope = rays[:, :2, :2]
    rhs = ab[..., [2]] * slope - ab[..., :2]
    delta = slope - slope.mean(1, keepdims=True)
    denom = np.sum(delta**2, axis=(1, 2))
    if np.any(denom < 1.0e-6):
        raise ValueError("Shoulders overlap in projection")
    z = -np.sum(delta * rhs, axis=(1, 2)) / denom
    xy = (rhs + slope * z[:, None, None]).mean(1)
    xyz = np.column_stack([xy, z])
    # The calibrated dolly and torso move more slowly than the hands.
    return savgol_filter(xyz, 7, 2, axis=0) if len(pose) >= 7 else xyz


def solve(pose, observed, K):
    if (
        pose.ndim != 3
        or pose.shape[1:] != (6, 3)
        or observed.shape != pose.shape
        or K.shape != (len(pose), 3, 3)
    ):
        raise ValueError("Need six measured points and one camera per frame")
    if not np.isfinite(pose + observed).all() or not np.isfinite(K).all():
        raise ValueError("Need finite observations")
    if observed[:, :2, 2].min() < 0.25:
        raise ValueError("Both shoulders must be visible to set scale")
    pixel = np.concatenate([observed[..., :2], np.ones_like(observed[..., 2:])], axis=-1)
    rays = pixel @ np.linalg.inv(K).transpose(0, 2, 1)
    offset = solve_camera(pose, rays)
    camera = pose + offset[:, None]
    if np.any(camera[..., 2] <= 0.1):
        raise ValueError("Poor camera scale estimate")
    # Pull only in the image plane. Depth and elbow side come from the model.
    delta = rays * camera[..., [2]] - camera
    trust = np.clip((observed[..., 2:] - 0.2) / 0.55, 0.0, 1.0)
    hints = pose + trust * delta
    s, e, w = np.split(pose, 3, axis=1)
    b, t = joint_pair(s, e, w, hints[:, 2:4], hints[:, 4:])
    return np.concatenate([s, b, t], axis=1), offset


def retarget(t, rotations, arms, observed, K):
    """Neutral offsets come from the destination rig, not its animation."""
    from joints import mul

    rest = np.array([t.rest["Arm." + s][0] - t.rest["Clavicle." + s][0] for s in "LR"])
    current = mul(np.stack([rotations["Clavicle." + s] for s in "LR"], 1), rest)
    neutral = mul(rotations["Chest"][:, None], rest)
    relaxed = shoulders(arms, current, neutral)
    corrected, shift = solve(relaxed, observed, K)

    # Verify all three segments on both sides. Distance is computed in
    # double precision; the bound is for the analytic solver only.
    def bones(seq):
        s, e, w = np.split(seq, 3, axis=1)
        return magnitude(np.concatenate([s - (arms[:, :2] - current), e - s, w - e], axis=1))

    discrepancy = float(np.max(np.abs(bones(corrected) - bones(arms))))
    if discrepancy > 1.0e-6:
        raise ValueError("Unexpected change of an armature segment")
    raw_span = magnitude(arms[:, 0] - arms[:, 1])
    new_span = magnitude(corrected[:, 0] - corrected[:, 1])
    summary = dict(
        method="Half clavicle rotation, calibrated shoulder scale and two-link IK",
        raw_shoulder_span_mean_mm=round(float(raw_span.mean()) * 1000, 2),
        adjusted_shoulder_span_mean_mm=round(float(new_span.mean()) * 1000, 2),
        peak_length_change_mm=round(discrepancy * 1000, 8),
        mean_camera_offset_m=np.round(shift.mean(0), 4).tolist(),
    )
    return corrected, summary
