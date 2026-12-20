"""Vectorised rigid transforms for the complete shot. Coordinates are local metres."""

import numpy as np


def length(p):
    return np.linalg.norm(p, axis=-1)


def unit(p):
    return p / np.maximum(length(p)[..., None], 1.0e-10)


def vec(*xyz):
    return np.stack(np.broadcast_arrays(*xyz), axis=-1)


def dot(x, y):
    return np.einsum("...i,...i->...", x, y)


def mul(m, v):
    return (m @ np.asarray(v)[..., None])[..., 0]


def T(r):
    return np.swapaxes(r, -1, -2)


def point(m, p):
    return mul(m[..., :3, :3], p) + m[..., :3, 3]


def smooth(x):
    t = np.clip(x, 0, 1)
    return t * t * (3 - 2 * t)


def ease(a, b, x):
    return smooth((x - a) / (b - a))


def bell(x, k):
    return np.exp(-((x / k) ** 2))


def crossmat(axis):
    a, b, c = np.moveaxis(np.asarray(axis), -1, 0)
    return np.stack((vec(0, -c, b), vec(c, 0, -a), vec(-b, a, 0)), axis=-2)


def around(axis, theta):
    a = crossmat(unit(np.asarray(axis)))
    return (
        np.eye(3) + np.sin(theta)[..., None, None] * a + (1 - np.cos(theta))[..., None, None] * (a @ a)
    )


def xr(v):
    return around([1, 0, 0], v)


def yr(v):
    return around([0, 1, 0], v)


def zr(v):
    return around([0, 0, 1], v)


def aim(a, b):
    u, v = unit(np.asarray(a)), unit(np.asarray(b))
    x = np.cross(u, v)
    c = dot(u, v)
    S = crossmat(x)
    # Shortest swing. Handle the exact antipode as a half turn.
    R = np.eye(3) + S + (S @ S) / np.maximum(1.0e-12, 1 + c)[..., None, None]
    if np.min(c) < -0.99999999:
        other = np.eye(3)[np.argmin(abs(u), axis=-1)]
        R = np.where((c < -0.99999999)[..., None, None], around(np.cross(u, other), np.pi), R)
    return R


def frame(y, z):
    y = unit(y)
    x = unit(np.cross(y, z))
    return np.stack((x, y, np.cross(x, y)), axis=-1)


def twist(a, b, axis):
    # Difference between two anatomical frames, around an already aligned limb.
    v = b @ T(a)
    c = np.trace(v, axis1=-1, axis2=-2) - 1
    d = vec(v[..., 2, 1] - v[..., 1, 2], v[..., 0, 2] - v[..., 2, 0], v[..., 1, 0] - v[..., 0, 1])
    return np.arctan2(dot(unit(axis), d), c)


def rigid(r, loc):
    out = np.zeros(np.broadcast_shapes(r.shape[:-2], np.shape(loc)[:-1]) + (4, 4))
    out[..., :3, :3] = r
    out[..., :3, 3] = loc
    out[..., 3, 3] = 1
    return out


def lowpass(x, n=1):
    v = x.copy()
    for _ in range(n):
        v[1:-1] = 0.54 * v[1:-1] + 0.23 * (v[2:] + v[:-2])
    return v


def angle(a, b):
    return np.arccos(np.clip(dot(unit(a), unit(b)), -1, 1))


def triangle(p, q, a, b, pole, straight=0.999, flex=0.16):
    """Distance-preserving two link IK, including a soft maximum reach."""
    ray = q - p
    u = unit(ray)
    r = length(ray)
    far = (a + b) * straight
    near = max(abs(a - b) + 1.0e-4, (a + b) * flex)
    width = 0.006
    r = np.where(r > far - width, far - width * np.exp(-np.maximum(0, r - far + width) / width), r)
    r = np.maximum(near, r)
    x = 0.5 * (r * r + a * a - b * b) / r
    y = np.sqrt(np.maximum(0, a * a - x * x))
    off = unit(pole - dot(pole, u)[..., None] * u)
    return p + x[..., None] * u + y[..., None] * off, p + r[..., None] * u


def rotvec(r):
    c = (np.trace(r, axis1=-2, axis2=-1) - 1) * 0.5
    axis = vec(r[..., 2, 1] - r[..., 1, 2], r[..., 0, 2] - r[..., 2, 0], r[..., 1, 0] - r[..., 0, 1])
    return unit(axis) * np.arccos(np.clip(c, -1, 1))[..., None]


def partial(r, k):
    v = rotvec(r)
    return around(v, length(v) * k)
