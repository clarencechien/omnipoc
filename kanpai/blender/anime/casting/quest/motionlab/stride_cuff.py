"""Let the top of the sock follow the shin. Shoes keep their original foot weights."""

import numpy as np


def fit(ankle, knee, side, points):
    q = np.asarray(points).copy()
    z = q[..., 2]
    high = np.clip((ankle[2] - z + 9.0) / 37.0, 0.0, 1.0)
    high = high**2 * (3 - 2 * high)
    # Below the ankle anchor, keep the existing connection to the shoe.
    # Above the joint, centre the knitted tube on the lower leg's rest axis.
    y = np.clip((ankle[2] - z) / (ankle[2] - knee[2]), 0.0, 1.0)
    axis = ankle[:2] + y[..., None] * (knee[:2] - ankle[:2])
    axis[..., 0] *= 1 if side == ".L" else -1
    center = q[..., :2].mean(axis=1, keepdims=True)
    # Ease out 9% of the radius towards the portion inside the leather
    # where the static tube grazed the rear of the moving trouser hem.
    taper = np.clip((z - ankle[2] + 16.0) / 29.0, 0.0, 1.0)
    taper = taper**2 * (3 - 2 * taper)
    q[..., :2] -= 0.09 * taper[..., None] * (q[..., :2] - center)
    q[..., :2] += high[..., None] * (axis - center)
    return q, {"Shin" + side: high.ravel(), "Foot" + side: (1.0 - high).ravel()}


def install(actors=("Lead",)):
    import lasts

    previous = lasts.closed

    def closed(a, name, q, mat, weights, sub=1, paint=None):
        if name == "Ankle" and a.who in actors:
            if weights not in ("Foot.L", "Foot.R"):
                raise ValueError("Changed binding on ankle")
            q, weights = fit(a.block.ankle, a.block.knee, weights[-2:], q)
        return previous(a, name, q, mat, weights, sub, paint)

    lasts.closed = closed
