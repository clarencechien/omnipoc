"""A local garment correction in metres. NumPy only so Blender can load it."""

import numpy as np


def gate(x, bounds, anchors):
    def ease(t):
        t = np.clip(t, 0.0, 1.0)
        return t * t * (3.0 - 2.0 * t)

    low, high = bounds
    amount = ease((x[:, 2] - low) / 0.074) * ease((high - x[:, 2]) / 0.081)
    # Protect the IK chain and hide the transition inside the surrounding cloth.
    for p in anchors:
        amount *= ease((np.linalg.norm(x - p, axis=1) - 0.012) / 0.052)
    return amount


def delta(x, field):
    out = np.zeros_like(x, dtype=float)
    for i in range(0, len(x), 2048):
        points = x[i : i + 2048]
        g = gate(points, field["bounds"], field["anchors"])
        r = points[:, None, :] - field["centres"][None, :, :]
        basis = np.exp(-0.5 * np.sum(r * r, axis=-1) / field["sigma"][None, :] ** 2)
        d = (basis @ field["weight"]) * g[:, None]
        d *= np.minimum(1.0, field["limit"] / np.maximum(np.linalg.norm(d, axis=-1), 1e-9))[
            :, None
        ]
        out[i : i + len(points)] = d
    return out


def apply(actor, file):
    """Deform outer cloth, linings and underlying skin in the same rest space."""
    field = dict(np.load(file, allow_pickle=False))
    # The cloth solver takes its sample grid from the sewing record. Merely
    # changing the visible mesh would lose the adjustment on the first tick.
    for index, (name, ob, design, *rest) in enumerate(actor.seams):
        x = actor.xyz(design).reshape(-1, 3)
        fitted = actor.art(x + delta(x, field)).reshape(design.shape)
        actor.seams[index] = (name, ob, fitted, *rest)
    largest = 0.0
    for ob in actor.rig.children:
        if ob.type != "MESH" or ob.hide_render:
            continue
        x = np.empty((len(ob.data.vertices), 3), np.float32)
        ob.data.vertices.foreach_get("co", x.ravel())
        if not len(x):
            continue
        matrix = np.asarray(ob.matrix_local)
        body = x @ matrix[:3, :3].T + matrix[:3, 3]
        d = delta(body, field)
        largest = max(largest, float(np.linalg.norm(d, axis=1).max()))
        local = d @ np.linalg.inv(matrix[:3, :3]).T
        if ob.data.shape_keys:
            for key in ob.data.shape_keys.key_blocks:
                xyz = np.empty_like(x)
                key.data.foreach_get("co", xyz.ravel())
                key.data.foreach_set("co", (xyz + local).astype("f").ravel())
        ob.data.vertices.foreach_set("co", (x + local).astype("f").ravel())
        ob.data.update()
    return largest
