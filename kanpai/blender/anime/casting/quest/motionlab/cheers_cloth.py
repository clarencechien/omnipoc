"""28d | Ease the inside of the gathered knit as the free elbow folds.

Work in the dense material grid, after pose transfer and the two-layer
simulation. Both cloth sheets receive the same rail delta. The lining keeps
its independent tangential slip, contact projection and physical thickness.
"""

import numpy as np

from joints import angle, smooth


def projected_grid(t, panel, outer, weights):
    """Rebuild the outer warp grid on the dense, dual-quaternion bind."""
    from deform import skin

    p = skin(t, panel.q, weights)
    rows, cols = panel.q.shape[:2]
    ix, uv = panel.interpolator
    u, v = uv.T
    stencil = ((1 - u) * (1 - v), u * (1 - v), (1 - u) * v, u * v)
    ids = panel.assign.ravel()[ix]
    q = p.reshape(t.F, -1, 3)
    for j, b in enumerate(stencil):
        q += outer[:, ids[:, j]] * b[None, :, None]
    return q.reshape(t.F, rows, cols, 3)


def compress(q, bend):
    """Take up slack on the bent side only, fading away at the two seams."""
    rows, cols = q.shape[1:3]
    v = np.linspace(0.0, 1.0, rows)
    c = np.cos(np.arange(cols) * 2 * np.pi / cols - np.pi)
    lo = round(rows * 0.34)
    cross = smooth((c + 0.34) / 0.92)
    along = smooth((v - 0.27) / 0.22)
    anchor = q[:, lo : lo + 1]
    remaining = (v - v[lo]) / (1 - v[lo])
    chord = anchor + remaining[None, :, None, None] * (q[:, -1:] - anchor)
    gain = 0.44 * smooth((bend - 92) / 23)
    weight = gain[:, None, None] * along[None, :, None] * cross[None, None, :]
    out = (chord - q) * weight[..., None]
    out[:, (0, -1)] = 0.0
    return out


def ease(a, panel, outer, prior):
    delta = prior(a, panel, outer)
    if a.who != "Pony" or not panel.name.endswith(".R"):
        return delta
    t = a.take
    sh, el, wr = [t.at(k + ".R") for k in ("Arm", "Forearm", "Wrist")]
    bend = np.rad2deg(angle(el - sh, wr - el))
    weights = next(data[3] for data in a.seams if data[0] == panel.name)
    grid = projected_grid(t, panel, outer, weights)
    rail = grid + delta.reshape(grid.shape)
    add = compress(rail, bend)
    return delta + add.reshape(delta.shape).astype(delta.dtype)
