"""Set-in sleeves fitted to an actual opening in each front/back yoke.

The drafting grid remains rectangular so its UVs survive tailoring. Unused
faces inside the armscye are removed. The insertion seam follows the same
contour and rig weights as the edge of the opening.
"""

from math import pi
import numpy as np
from shapes import vec, smooth, mix
from actor import side

# Crown and underarm rows, side column and half width (notch locations).
# The women's bodies are a closed loop, the tailored coats and wrap have
# separate left and right foreparts.
CUTS = {
    "Bob": (8, 25, 161, 13),
    "Pony": (10, 29, 230, 17),
    "Lead": (15, 33, 48, 13),
    "Junior": (15, 31, 46, 13),
    "Senior": (16, 38, 48, 13),
    "Host": (12, 31, 37, 11),
}


def linear(q, r, c):
    a = np.clip(np.floor(r).astype(int), 0, len(q) - 2)
    b = np.clip(np.floor(c).astype(int), 0, q.shape[1] - 2)
    low = mix(q[a, b], q[a, b + 1], c - b)
    high = mix(q[a + 1, b], q[a + 1, b + 1], c - b)
    return mix(low, high, r - a)


def openings(a, name, q, loop):
    rows, n = q.shape[:2]
    r, c = np.indices((rows, n), float)
    mask = np.ones((rows - 1, n if loop else n - 1), bool)
    for s in (-1, 1):
        if not loop and not name.endswith(side(s)):
            continue
        i, j, k, L = CUTS[a.who]
        if loop and s < 0:
            k = n - k
        limit = (i + j) * 0.5
        y = (r - limit) * 2 / (j - i)
        z = (c - k) / L
        box = np.maximum(abs(y), abs(z))
        circle = np.hypot(y, z)
        shrink = (1 - box / np.maximum(circle, 1.0e-6)) * (1 - smooth((box - 1) / 0.52))
        q[:] = linear(q, r - y * shrink * (j - i) * 0.5, c - z * shrink * L)
        mask[i:j, k - L : k + L] = False
        boundary = np.isclose(box, 1)
        theta = np.arctan2(-y[boundary], -z[boundary] * (s if loop else 1.0))
        order = np.argsort(theta)
        # Ease the seam over the clavicle. Preserve the darts and ribbing
        # outside the eased section.
        path = q[boundary][order].copy()
        vertices = np.flatnonzero(boundary)[order]
        for _ in range(3):
            path = 0.54 * path + 0.23 * (np.roll(path, -1, axis=0) + np.roll(path, 1, axis=0))
        q.reshape(-1, 3)[vertices] = path
        a.inset[s] = (name, path, theta[order], vertices)
    a.cuts[name] = mask
    return mask


def prepare(a, s, q):
    body, path, theta, indices = a.inset[s]
    n, m = q.shape[:2]
    p = np.linspace(-pi, pi, m, endpoint=False)
    seam = np.array([np.interp(p, theta, v, period=2 * pi) for v in path.T]).T
    # The inside seam starts lower than the crown. Distribute the excess
    # over the upper sleeve instead of crumpling it into the axilla.
    yr = q[..., 2].mean(axis=1)
    t = np.linspace(0, 1, n)[:, None]
    start = (seam[:, 2] - yr[0]) / (yr[-1] - yr[0])
    start = np.clip(start, 0.016, 0.415)[None, :]
    shift = np.minimum(0.916, np.maximum(0.49, 2.08 * start))
    f = t + start * (1 - smooth(t / shift))
    r = f * (n - 1)
    out = linear(q, r, np.broadcast_to(np.arange(m), r.shape))
    # Reduce gather towards the side seam. Tangent at the crown runs
    # across the shoulder, then rounds into a descending upper sleeve.
    u = np.sin(p)[None]
    v = np.cos(p)[None]
    width = a.block.shoulder[0]
    amp = 0.218 + 0.155 * (1 - u) * 0.5
    kernel = 1 - smooth(t / amp)
    out += (seam - out[0])[None] * kernel[..., None]
    outer = smooth((u + 0.08) / 1.08)
    upward = np.sin(pi * np.minimum(1.0, t / 0.233)) ** 1.07
    out[..., 2] -= 0.062 * width * outer * upward
    out[..., 0] += s * 0.042 * width * outer * upward
    out[..., 1] += 0.027 * width * v * upward
    if a.who == "Bob":
        pit = smooth((u + 0.67) / 1.33)
        out += (
            vec(u * s, v, -outer)
            * ((0.73 * np.sin(12.7 * p + 0.42 * s) + 0.786 * np.sin(17 * p)) * pit * upward)[..., None]
        )
    # A narrow turned allowance just inside the join. Both rings have
    # identical weights and the same rest seam, without a floating cap.
    q = out
    wall = a.torso(q)
    moving = a.sleeve(q, s)
    pit_side = smooth((0.49 - u) / 1.3)
    # Bias-cut yoke. The shorter underside turns with the arm earlier
    # than the longer outside edge. Keep the cap registered to the top.
    mix_amount = np.broadcast_to(smooth(t / (0.199 - 0.109 * pit_side)), (n, m)).ravel()
    groups = {
        k: wall.get(k, 0) * (1.0 - mix_amount) + moving.get(k, 0) * mix_amount
        for k in sorted(set(wall) | set(moving))
    }
    return q, groups


def dart(a, s, q, skin, j, thread):
    from needle import piping

    # Densely sampled sleeve darts share their panel's skinning along
    # the whole seam. A generic arm weight cannot follow the armscye.
    def follow(p):
        return {k: np.repeat(w.reshape(q.shape[:2])[:, j], p.shape[1]) for k, w in skin.items()}

    piping(a, "Sleeve seam" + side(s), q[:, j], 0.637, thread, follow)


def overcast(a, s, q, mat):
    from needle import piping
    from lasts import join

    p = q[0]
    line = join(p)
    piping(
        a,
        "Sleeve insertion" + side(s),
        line,
        0.641 if not a.male else 0.924,
        mat,
        a.torso,
        1,
        axis=(1, 0, 0),
    )
