"""Common pose-space helpers. Distances in metres."""

import numpy as np
from forms import mesh, material, grain, grid
from character import keyshape


def hide(o):
    o.hide_render = True
    o.hide_set(True)


def surf(tag, parent, q, mat, loop=True, sub=1, thick=0, reverse=False, hidden=False):
    faces = grid(*q.shape[1:3], loop, reverse)
    ob = mesh(tag, parent, q[0], faces, mat, sub)
    keyshape(ob, q.reshape(len(q), -1, 3))
    if thick:
        m = ob.modifiers.new("Turned cloth", "SOLIDIFY")
        m.offset = 0
        m.thickness = thick
    if hidden:
        hide(ob)
    return ob


def weave(tag, col, sheen=0.18, scale=180):
    mat = material(tag, col, 0.60)
    grain(mat, scale, 0.00071, 0.44)
    bs = mat.node_tree.nodes["Principled BSDF"]
    bs.inputs["Sheen Weight"].default_value = sheen
    bs.inputs["Specular IOR Level"].default_value = 0.24
    return mat


def sigmoid(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def gauss(v, w):
    return np.exp(-((v / w) ** 2))


def skin_matrices(r, pose):
    return {
        (r, k): v @ np.linalg.inv(np.array(r.data.bones[k].matrix_local))
        for k, v in pose.items()
        if k in r.data.bones
    }


def local_pose(p, k):
    return (np.linalg.inv(p["root"]) @ p[k])[:, :3, 3]


def pbd(fit, inner, normal, loose, weight=0.005):
    """Reduced cloth coordinates along the surface normal. Project the
    gap to the underlying layer at every substep. A membrane couples the
    warp and weft. Damped inertia carries motion from frame to frame."""
    rad = fit - inner
    gap = np.sum(rad * normal, -1)
    acc = np.gradient(np.gradient(fit, axis=0), axis=0) * 625
    load = -np.sum(acc * normal, -1) - 9.81 * normal[..., 2]
    load = load.clip(-38, 38)
    x = np.zeros(fit.shape[1:3])
    v = x.copy()
    result = []
    for f in range(len(fit)):
        for _ in range(3):
            lap = np.roll(x, 1, 1) + np.roll(x, -1, 1) - 2 * x
            warp = np.diff(x, axis=0)
            lap[:-1] += warp
            lap[1:] -= warp
            v = 0.815 * v + (0.089 * lap - 0.065 * x + weight * load[f] / 30) * loose
            nex = np.maximum(x + v, 0.0022 - gap[f])
            nex = np.clip(nex, -0.016, 0.023)
            v = nex - x
            x = nex
        result.append(x.copy())
    out = fit + normal * np.asarray(result)[..., None]
    return out
