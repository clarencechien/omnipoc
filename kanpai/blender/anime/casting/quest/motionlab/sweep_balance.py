"""Bounded least-squares fits for planted, swinging and suspended limbs."""

import numpy as np


def fit_system(h, value, result, hold, floor_at):
    """Solve Hx=b with equality pins and optional sample-wise lower bounds."""
    n = len(value)
    lower = np.zeros(n, bool)
    for _ in range(2 * n + 1):
        bound = hold | lower
        free = ~bound
        if free.any():
            rhs = value[free] - h[free][:, bound] @ result[bound]
            result[free] = np.linalg.solve(h[free][:, free], rhs)
        if floor_at is None:
            return result
        hit = free & (result < floor_at - 1.0e-10)
        if hit.any():
            lower |= hit
            result[hit] = floor_at[hit]
            continue
        gradient = h @ result - value
        release = lower & (gradient < -1.0e-9)
        if not release.any():
            return result
        lower[np.argmin(np.where(release, gradient, np.inf))] = False
    raise ValueError("Unresolved clearance constraint")


def fair_curve(source, smoothness, fixed=None, floor_at=None):
    """Minimize pose error and uneven changes of velocity and acceleration.

    Only a free sample can move. Use the active constraints on the sole and
    floor to handle a step up. Solve on the capture clock, once per take.
    """
    value = np.asarray(source, dtype=float)
    n = len(value)
    eye = np.eye(n)
    hold = np.zeros(n, bool) if fixed is None else np.asarray(fixed, dtype=bool)
    d2 = np.diff(eye, n=2, axis=0)
    d3 = np.diff(d2, axis=0)
    h = eye + smoothness * (d2.T @ d2 + 1.7 * (d3.T @ d3))
    result = value.copy()
    if floor_at is not None:
        floor_at = np.broadcast_to(floor_at, (n,))
        if np.any(hold & (value < floor_at - 1e-10)):
            raise ValueError("Contact below stage")
    return fit_system(h, value, result, hold, floor_at)


def settle_knees(
    root, hips, feet, floors, bones, *, gain=0.011, bias=4.7, weight=0.65, iterations=5
):
    """Share the deceleration of a leg between the suspended foot and the hip.

    Three blocks of unknowns, in metres. Positive values lower the pelvis
    or lift a swinging foot. A support is fixed exactly. A free foot must
    clear its own stair, and a straight knee must keep some reserve.
    """
    n = len(root)
    eye = np.eye(n)
    total = 3 * n
    d = hips - feet
    vertical = d[:, :, 2]
    horizontal = np.sum(d[:, :, :2] ** 2, axis=2)
    a, b = bones[:, 0:1], bones[:, 1:2]
    ab = a * b
    rest = horizontal - a * a - b * b
    limit = np.sqrt(2 * ab * np.cos(np.deg2rad(10.1)) - rest)
    bound = np.maximum((vertical - limit).max(0), -0.0165)
    gap = feet[:, :, 2] - floors
    held = gap < 0.002
    free = np.maximum(0.0033 - gap, vertical - limit - bound)
    minimum = np.concatenate([bound, free.ravel()])
    lock = np.r_[np.zeros(n, bool), held.ravel()]
    d2 = np.diff(eye, n=2, axis=0)
    d3 = np.diff(d2, axis=0)
    curve = d2.T @ d2 + 1.45 * (d3.T @ d3)
    blocks = [slice(j * n, (j + 1) * n) for j in range(3)]
    h0 = np.zeros((total, total))
    rhs0 = np.zeros(total)
    # Displacement, root and ankle acceleration penalties.
    h0[:n, :n] = eye + bias * curve
    rhs0[:n] = bias * curve @ root[:, 2]
    for j, sel in enumerate(blocks[1:]):
        h0[sel, sel] = weight * eye + 0.06 * curve
        rhs0[sel] = -0.06 * curve @ feet[j, :, 2]
    x = np.zeros(total)
    x[:n] = np.maximum(0, bound)
    for _ in range(iterations):
        h, rhs = h0.copy(), rhs0.copy()
        for j, sel in enumerate(blocks[1:]):
            change = x[:n] + x[sel]
            r = vertical[j] - change
            flex = np.arccos(np.clip((rest[j] + r * r) / (2 * ab[j]), -0.999999, 0.999999))
            # Local linearization of the law of cosines.
            slope = r / (ab[j] * np.maximum(0.16, np.sin(flex)))
            mat = gain * slope[:, None] * curve
            value = mat @ (slope * change - flex)
            normal = mat * slope[None, :]
            for group in (blocks[0], sel):
                rhs[group] += value
                h[group, sel] += normal
                h[group, :n] += normal
        y = fit_system(h, rhs, x.copy(), lock, minimum)
        x = 0.81 * y + 0.19 * x
    return -x[:n], x[n:].reshape(2, n)
