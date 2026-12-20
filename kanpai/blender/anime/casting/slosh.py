"""First free-surface mode for a cylindrical glass, driven by each animated handle."""

import numpy as np
from joints import mul, T, point, lowpass, smooth


def solve(track, tag, center, radius, depth):
    dt = track.output / (25.0 * track.F)
    m = track.world @ track.props[tag]
    pos = point(m, np.asarray(center))
    a = np.diff(pos, n=2, axis=0) / dt**2
    a = lowpass(np.vstack((a[:1], a, a[-1:])), 3)
    effective = mul(T(m[:, :3, :3]), np.array([0.0, 0.0, -9.80665]) - a)
    slope = effective[:, :2] / np.maximum(6.4, -effective[:, 2:])
    # First root of the derivative of J1 for a circular container.
    k = 1.84118 / radius
    omega = np.sqrt(9.80665 * k * np.tanh(k * depth))
    height = slope[0].copy()
    velocity = np.zeros(2)
    result = []
    for target in slope:
        for _ in range(6):
            velocity += dt / 6.0 * ((target - height) * omega**2 - 0.639 * omega * velocity)
            height += dt / 6.0 * velocity
        # Leave room for the head and contain the foam inside the lip.
        result.append(height / (1.0 + np.linalg.norm(height / 0.186) ** 2) ** 0.5)
    return np.array(result)


def animated(ob, center, profile):
    from performer import keys

    q = np.empty((len(ob.data.vertices), 3), "f")
    ob.data.vertices.foreach_get("co", q.ravel())
    delta = q - np.asarray(center)
    weight = smooth((delta[:, 2] + 0.044) / 0.091)
    weight *= 1 - 0.37 * smooth((delta[:, 2] - 0.073) / 0.042)
    ob.shape_key_add(name="Pour", from_mix=False)
    for i, axis in enumerate(["Across", "Fore and aft"]):
        v = q.copy()
        v[:, 2] += delta[:, i] * weight
        key = ob.shape_key_add(name=axis, from_mix=False)
        key.slider_min = -1.0
        key.data.foreach_set("co", v.ravel())
        keys(ob.data.shape_keys, "value", profile[:, i], "Free surface", key)
