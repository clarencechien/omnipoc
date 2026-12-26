"""Separation bounds for two convex shells, in the units of the input mesh.

A positive projected gap certifies separation even when a query runs out
of iterations. An upper bound is a pair of points in the convex hulls,
not necessarily two points on the polygonal surfaces.
"""

from itertools import combinations

import numpy as np


def closest(points):
    """Return the closest point to zero on a simplex and its active vertices."""
    best = float("inf")
    active = None
    for n in range(1, min(4, len(points)) + 1):
        for subset in combinations(points, n):
            v = subset[0]
            if n > 1:
                x = np.stack(subset[1:]) - v
                try:
                    t = np.linalg.solve(x @ x.T, -x @ v)
                except np.linalg.LinAlgError:
                    continue
                if np.min(t) < 0.0 or t.sum() > 1.0:
                    continue
                v = v + t @ x
            score = v @ v
            if score < best:
                best, pos, active = score, v, subset
    if active is None:
        raise ValueError("Invalid support simplex")
    return pos, active


def separation(a, b, tolerance=1.0e-6, iterations=64):
    """GJK distance interval. Return zero for overlapping hulls at convergence."""
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    if (
        any(
            v.ndim != 2 or v.shape[1] != 3 or not len(v) or not np.isfinite(v).all()
            for v in (a, b)
        )
        or tolerance <= 0
        or iterations < 1
    ):
        raise ValueError("Incomplete shell or invalid tolerance")
    z = b.mean(0) - a.mean(0)
    face = ()
    lower = 0.0
    for _ in range(iterations):
        upper = float(np.linalg.norm(z))
        if upper - lower <= tolerance:
            return lower, upper
        direction = z / upper
        p = b[np.argmin(b @ direction)] - a[np.argmax(a @ direction)]
        lower = max(lower, float(p @ direction))
        if upper - lower <= tolerance:
            return lower, upper
        z, face = closest((*face, p))
    return lower, float(np.linalg.norm(z))
