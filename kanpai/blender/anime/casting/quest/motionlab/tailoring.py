"""Fit the posed sleeve head, before the two-layer cloth solve."""

import numpy as np

from motion_guide import Q
from joints import length, smooth, unit
from players import Performance


def cap_delta(points, shoulder, elbow, row, col):
    """Keep the neck of the sleeve sewn and match the fall of the upper arm.

    Each column runs from a point on the armhole to the cuff. A fixed
    limit in world space would cut through bent or rotated arms. Use the
    radial profile a little below the deltoid on the same posed sleeve.
    """
    if len(row) < 14 or points.shape[1:3] != (len(row), len(col)):
        raise ValueError("Expected a two-dimensional set-in sleeve")
    axis = unit(elbow - shoulder)
    span = length(elbow - shoulder)
    relative = points - shoulder[:, None, None]
    z = np.einsum("ftci,fi->ftc", relative, axis)
    radial = relative - z[..., None] * axis[:, None, None]
    size = length(radial)
    shape = span[:, None, None]
    x = z / shape
    t = row[None, :, None]
    # Match the outer and forward meridians. The shorter underarm seam
    # needs its ease to avoid pinching the torso during a lift.
    outer = np.sin(2 * np.pi * col - np.pi)[None, None, :]
    gate = 0.19 + 0.81 * smooth((outer + 0.89) / 1.1)
    base = np.exp(-0.5 * ((row - 0.324) / 0.048) ** 2)
    body = np.einsum("ftc,t->fc", size, base / base.sum())[:, None]
    allowance = shape * (0.01 - 0.009 * smooth((0.255 - x) / 0.29))
    over = size - body - allowance
    more = 0.5 * (over + np.sqrt(over**2 + (0.008 * shape) ** 2))
    taper = smooth(t / 0.123) * smooth((0.38 - t) / 0.18)
    trim = 0.94 * gate * taper * more * smooth((x + 0.28) / 0.31)
    q = points - unit(radial) * trim[..., None]
    # Regularise changes of slope along the grain. Use actual row spacing
    # as the sampling grid rounds the notches to whole pattern vertices.
    step = np.diff(row) * (len(row) - 1)
    grad = np.diff(np.eye(len(row)), axis=0) / step[:, None]
    curve = np.diff(grad, axis=0)
    resistance = smooth(row / 0.08) * smooth((0.46 - row) / 0.21)
    system = np.eye(len(row)) + 3.8 * resistance[:, None] * (curve.T @ curve)
    filtered = np.einsum("ij,fjck->fick", np.linalg.inv(system), q)
    refined = q + (0.6 + 0.4 * gate[..., None]) * (filtered - q)
    # Close the circumference across the duplicate final column. Use a
    # periodic bending energy on nonuniformly spaced pattern notches.
    smoothed = round_rings(refined, col, 1.05)
    refined += (0.53 + 0.47 * gate)[..., None] * (smoothed - refined)
    d = (refined - points) * (smooth(t / 0.08) * smooth((0.454 - t) / 0.121))[..., None]
    limit = 0.065 * shape
    return d * np.minimum(1.0, limit / np.maximum(1.0e-10, length(d)))[..., None]


def round_rings(points, col, power):
    step = (np.diff(col) % 1.0) * (len(col) - 1)
    if col[0] != col[-1] or np.any(step < 0.01):
        raise ValueError("A sleeve needs one closed ring per row")
    eye = np.eye(len(step))
    grad = (np.roll(eye, -1, axis=0) - eye) / step[:, None]
    curve = grad - np.roll(grad, 1, axis=0)
    low = np.linalg.inv(eye + power * (curve.T @ curve))
    filtered = np.einsum("ij,frjk->frik", low, points[:, :, :-1])
    return np.concatenate((filtered, filtered[:, :, :1]), axis=2)


def relax_lining(a, panels, outer, inner):
    """Round the short folds left by a compressed sleeve head.

    The two simulated layers move together. Keep the shell-to-lining
    thickness, the armhole, the cuff and the moving elbow bend.
    """
    from deform import skin

    for p in panels:
        if not p.name.startswith("Set sleeve"):
            continue
        row = p.rows / (len(p.q) - 1)
        col = p.cols / p.q.shape[1]
        posed = skin(a.take, p.grid, p.groups) + outer[:, p.assign]
        step = np.diff(row) * (len(row) - 1)
        grad = np.diff(np.eye(len(row)), axis=0) / step[:, None]
        curve = np.diff(grad, axis=0)
        low = np.linalg.inv(np.eye(len(row)) + 1.12 * (curve.T @ curve))
        released = round_rings(posed, col, 1.6)
        released = np.einsum("ij,fjck->fick", low, released)
        weight = smooth(row / 0.1) * smooth((0.45 - row) / 0.16) * 0.84 + 0.46 * smooth(
            (row - 0.32) / 0.12
        ) * smooth((0.65 - row) / 0.13)
        delta = (released - posed) * weight[None, :, None, None]
        d = length(delta)
        delta *= np.minimum(1.0, 0.0054 / np.maximum(1.0e-10, d))[..., None]
        delta[:, :, -1] = delta[:, :, 0]
        outer[:, p.assign] += delta
        inner[:, p.assign] += delta


def fit_sleeve(t, panel, raw):
    if not panel.name.startswith("Set sleeve"):
        return raw
    tag = panel.name[-2:]
    delta = cap_delta(
        raw,
        t.at("Arm" + tag),
        t.at("Forearm" + tag),
        panel.rows / (len(panel.q) - 1),
        panel.cols / panel.q.shape[1],
    )
    return raw + delta


def install():
    Performance.fit_sleeve = staticmethod(fit_sleeve)
    Performance.finish_hem = staticmethod(relax_lining)
