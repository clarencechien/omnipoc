"""Keyboard travel for 04. Fit each key independently in world millimetres.

The key is guided by the *surface* of the evaluated fingers. The bottom
rim of the skirt stays seated, lettering and the top bevel move together.
Do not depend on rendering frames in order.
"""

import numpy as np

REVISION = "keycaps and legends v1"
TRAVEL = 4.5
# r, j, centre x, centre y, half width, half depth. See workplace.Desk.hardware.
LAYOUT = tuple(
    (r, j, (j - 7) * 22.7, -417 - 23 * r, 8.5, 8.5)
    for r in range(5)
    for j in range(15)
    if r or j <= 3 or j >= 11
) + (
    (0, 7, 0.0, -417.0, 75.5, 8.5),
)


def pressure(hands):
    """Leave 0.25 mm above the raised lettering at the closest vertex."""
    q = np.asarray(hands, dtype=float)
    if q.ndim != 2 or q.shape[1] != 3 or not len(q) or not np.all(np.isfinite(q)):
        raise ValueError("Need the posed hands in mm")
    out = np.zeros(len(LAYOUT))
    # Include a small strip beyond the cap for the edges of skin triangles.
    x, y, z = q[(np.abs(q[:, 0]) < 181.0) & (np.abs(q[:, 1] + 466.0) < 75.0) & (q[:, 2] < 758.5)].T
    if not len(z):
        return out
    for k, (r, j, c, d, a, b) in enumerate(LAYOUT):
        keep = (np.abs(x - c) < a + 0.65) & (np.abs(y - d) < b + 0.65)
        if not np.any(keep):
            continue
        out[k] = 758.5 - z[keep].min()
        if out[k] > TRAVEL:
            raise ValueError(("Finger beyond keyboard travel", r, j, out[k]))
    return out


def travel_mm(stroke):
    return [
        [r, j, round(float(d), 4)]
        for d, (r, j, *_) in zip(stroke, LAYOUT, strict=True)
        if d >= 0.0001
    ]


def align(q, size):
    """Keep the ordering of the stock meshes only if the layout still agrees."""
    n = len(LAYOUT) - (size == 8)
    if size not in (8, 144) or q.shape != (n * size, 3) or not np.all(np.isfinite(q)):
        raise ValueError("Keyboard topology changed")
    g = q.reshape(n, size, 3)
    center = (g.min(1) + g.max(1)) * 0.5
    expected = np.array([[x, y, 755.0] for _, _, x, y, _, _ in LAYOUT[:n]])
    if size == 8:
        expected += [-3.0, -2.0, 3.1]
    if not np.allclose(center, expected, atol=0.001, rtol=0.0):
        raise ValueError("Check key layout or terminal location")
    return g


def displace(base, stroke):
    if (
        np.shape(stroke) != (len(LAYOUT),)
        or not np.all(np.isfinite(stroke))
        or np.any(stroke < 0.0)
        or np.any(stroke > TRAVEL)
    ):
        raise ValueError("Bad switch displacement")
    new = base.copy()
    move = np.clip((base[..., 2] - 752.0) / 5.0, 0.0, 1.0)
    new[..., 2] -= stroke[: len(base), None] * move
    return new.reshape(-1, 3)


def install(stage):
    import bpy
    from shapes import setco
    from izakaya_palm import read
    from sweep_probe import cast_of
    from joints import point
    import sweep_desk

    actor = cast_of(stage)["Lead"]
    if not hasattr(actor.take, "desk_release"):  # original diagnostic pass
        return
    if actor.take.desk_release != sweep_desk.REVISION or hasattr(stage, "key_revision"):
        raise ValueError("Check calibrated typing sequence")
    components = []
    for title, size in (("ABS | charcoal", 144), ("Letters", 8)):
        (o,) = [
            obj
            for obj in stage.s.objects
            if obj.name.startswith("Terminals | " + title) and obj.type == "MESH"
        ]
        if not np.allclose(np.asarray(o.matrix_world), np.eye(4)):
            raise ValueError("Expected office coordinates")
        components.append((o.data, align(read(o.data) * 1000.0, size)))
    arms = [actor.surfaces["Arm" + s] for s in sweep_desk.BEATS]
    original = stage.goto

    def pose(i, u):
        original(i, u)
        g = bpy.context.evaluated_depsgraph_get()
        skin = [o.evaluated_get(g) for o in arms]
        hands = np.vstack([point(np.asarray(o.matrix_world), read(o.data)) for o in skin]) * 1000.0
        stroke = pressure(hands)
        for mesh, base in components:
            setco(mesh.vertices, displace(base, stroke) * 0.001)
            mesh.update()
        stage.keyboard_tick = i
        stage.depressed = travel_mm(stroke)

    stage.goto = pose
    stage.key_revision = REVISION
