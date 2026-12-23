"""Offline motion polish on a whole take, while keeping support pins exact."""

import numpy as np
from scipy.optimize import minimize
from joints import mul, length, unit, smooth


def second(a):
    return a[2:] + a[:-2] - 2 * a[1:-1]


def transpose_second(d):
    z = np.zeros((len(d) + 2,) + d.shape[1:])
    z[:-2] += d
    z[1:-1] -= 2 * d
    z[2:] += d
    return z


def optimize(t, root, hips, feet, poles, clear):
    """Vary pelvis and *unplanted* ankles jointly. The last IK pass retains
    exact segment lengths. Derivatives of the leg solve are frame-local.
    """
    tags = [".L", ".R"]
    target = np.stack([root, *(feet[tag] for tag in tags)], axis=1)
    h = np.stack([mul(hips, t.rest["Thigh" + s][0] - t.rest["Pelvis"][0]) for s in tags], axis=1)
    ref = np.stack([poles[tag] for tag in tags], axis=1)
    a, b = (np.array([t.L(k + s) for s in tags]) for k in ("Thigh", "Shin"))
    limit = 0.995 * (a + b)
    # Whiten the unknowns with tolerances in metres.
    sigma = np.empty_like(target)
    sigma[:, 0] = [0.005, 0.010, 0.012]
    sigma[:, 1:] = smooth((clear - 0.0024) / 0.016)[..., None] * [0.008, 0.026, 0.019]
    bounds = np.zeros_like(target) - 2.35
    bounds[:, 1:, 2] = np.maximum(
        bounds[:, 1:, 2], (0.0029 - clear) / np.maximum(1.0e-9, sigma[:, 1:, 2])
    )
    bounds[sigma <= 1.0e-9] = 0.0
    bounds[:, 1:, 2] = np.minimum(bounds[:, 1:, 2], 0.0)

    def bones(d):
        r = length(d)
        axis = d / r[..., None]
        # Smooth continuation of the analytic IK until the barrier drives
        # the candidate back below reach.
        r = limit - 0.002 * np.logaddexp(0.0, (limit - r) / 0.002)
        x = (a * a - b * b + r * r) / (2 * r)
        y = np.sqrt(a * a - x * x)
        pole = unit(ref - axis * np.sum(axis * ref, axis=-1, keepdims=True))
        thigh = axis * x[..., None] + pole * y[..., None]
        shin = axis * r[..., None] - thigh
        return np.concatenate((thigh / a[:, None], shin / b[:, None]), axis=-1)

    eye = np.eye(3) * 1.0e-6

    # Encourage near-extension over the loaded foot. Allow the stance
    # knee to flex under load between the two transitions.
    stance = 1 - smooth(clear / 0.009)
    natural = 0.989 * (a + b)
    target[:, 0, 2] += 0.009

    def objective(v):
        q = v.reshape(target.shape)
        pose = target + sigma * q
        delta = pose[:, 1:] - pose[:, :1] - h
        # Position regularity. Keep the head path calm during weight transfer.
        accel = second(pose)
        scales = np.array([[0.006, 0.006, 0.0038], [0.008, 0.021, 0.012], [0.008, 0.021, 0.012]])
        gradient = transpose_second(accel / scales**2)
        loss = (v @ v) + np.sum((accel / scales) ** 2)
        # Limit abrupt acceleration of both bones and high angular speeds.
        base = bones(delta)
        da = second(base)
        scale2 = 0.021**2
        loss += np.sum(da**2) / scale2
        dg = transpose_second(da / scale2)
        velocity = np.diff(base, axis=0).reshape(t.F - 1, 2, 2, 3)
        speeds = length(velocity)
        excess = np.maximum(0.0, speeds - 0.162)
        loss += np.sum((excess / 0.014) ** 2)
        dv = ((excess / 0.014**2)[..., None] * unit(velocity)).reshape(t.F - 1, 2, 6)
        dg[1:] += dv
        dg[:-1] -= dv
        # Local derivative, evaluated for all frames and both legs at once.
        perturbed = bones(delta[None] + eye[:, None, None, :])
        grad = np.einsum("ntjk,tjk->tjn", (perturbed - base) / 1.0e-6, dg)
        bend = (length(delta) - natural) * stance
        loss += np.sum((bend / 0.006) ** 2)
        grad += ((bend * stance) / 0.006**2)[..., None] * unit(delta)
        reach = np.maximum(0.0, length(delta) - limit)
        loss += np.sum((reach / 0.00055) ** 2)
        grad += (reach / 0.00055**2)[..., None] * unit(delta)
        gradient[:, 1:] += grad
        gradient[:, 0] -= grad.sum(1)
        return loss * 0.5, (q + sigma * gradient).ravel()

    result = minimize(
        objective,
        np.zeros(target.size),
        jac=True,
        method="L-BFGS-B",
        bounds=list(zip(bounds.ravel(), np.full(target.size, 2.35))),
        options=dict(ftol=2.0e-8, maxiter=350, gtol=0.0001),
    )
    if not result.success:
        raise RuntimeError(f"Balance solve failed for {t.who}: {result.message}")
    adjusted = target + result.x.reshape(target.shape) * sigma
    root[:] = adjusted[:, 0]
    for i, tag in enumerate(tags):
        feet[tag][:] = adjusted[:, i + 1]
