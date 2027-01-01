"""A single folded bar towel in 08. The oak surface is local Z zero.

The winding cross section has two bends, three layers and a rolled edge.
Compress all layers together under the evaluated hand. Always start from
the same dry towel, including for out-of-order pickups. Geometry in mm.
"""

import numpy as np

REVISION = "folded cotton under palm v3"
FLOOR = 0.32
HALF = 2.25
RADIUS = 3.02
HIGH = FLOOR + 2 * HALF + 4 * RADIUS


def fold():
    """Sweep a closed section along an S. Return outward-facing end caps too."""
    r = RADIUS
    b = HALF + FLOOR
    arc = np.linspace(0, np.pi, 13)[1:]
    line = [(-116.0, b, 0.0)]
    # Keep the windows for two woven indigo stripes on the outer folds.
    for left, right, z, angle in [
        (-116, 119, b, 0.0),
        (119, -121, b + 2 * r, np.pi),
        (-121, 115, b + 4 * r, 0.0),
    ]:
        x = np.linspace(left, right, 70)
        if angle == 0.0:
            marks = np.array([91.0, 93.0, 97.0, 103.0])
            if z == b:
                marks = -marks
            x = np.sort(np.r_[x[np.min(abs(x[:, None] - marks), axis=1) > 1.3], marks])
        line.extend((q, z, angle) for q in x[1:])
        if right == 119:
            line.extend((119 + r * np.sin(t), z + r * (1 - np.cos(t)), t) for t in arc)
        elif right == -121:
            line.extend((-121 - r * np.sin(t), z + r * (1 - np.cos(t)), np.pi - t) for t in arc)
    cx, cz, tilt = np.asarray(line).T
    ny = 43
    steps = 6
    w = 73.0
    ys = np.linspace(-w, w, ny + 1)
    turn = np.linspace(0, np.pi, steps + 1)[1:-1]
    y = np.r_[ys, w + HALF * np.sin(turn), ys[::-1], -w - HALF * np.sin(turn)]
    h = HALF * np.r_[np.ones_like(ys), np.cos(turn), -np.ones_like(ys), -np.cos(turn)]
    x = cx[:, None] - np.sin(tilt)[:, None] * h
    z = cz[:, None] + np.cos(tilt)[:, None] * h
    xyz = np.stack((x, np.broadcast_to(y, x.shape), z), axis=2).reshape(-1, 3)
    n = len(y)
    grid = np.arange(n * len(line)).reshape(-1, n)
    a = grid[:-1]
    faces = (
        np.stack((a, a + n, np.roll(a + n, -1, 1), np.roll(a, -1, 1)), axis=2)
        .reshape(-1, 4)
        .tolist()
    )
    middle = 0.5 * (cz[1:] + cz[:-1])
    xmid = 0.5 * (cx[1:] + cx[:-1]) * np.sign(middle - HIGH / 2)
    stripes = ((91 < xmid) & (xmid < 93) | (97 < xmid) & (xmid < 103)) & (
        abs(middle - HIGH / 2) > 5.8
    )
    woven = np.flatnonzero(np.repeat(stripes, n))
    q = 2 * ny + steps
    closure = [[j, j + 1, q - j - 1, q - j] for j in range(ny)]
    closure.extend([list(range(ny, ny + steps + 1)), [*range(q, n), 0]])
    faces += closure + [[int(grid[-1, j]) for j in reversed(row)] for row in closure]
    return xyz, faces, woven


def height(x, y, skin):
    """Limit pile height near the palm, interpolating a local support grid."""
    a = np.asarray(skin)
    if a.ndim != 2 or a.shape[1] != 3 or not np.isfinite(a).all():
        raise ValueError("Need finite hand samples in the towel frame")
    # Above this limit the free folds already clear the hand.
    q = a[a[:, 2] < HIGH + 4].astype("f")
    if not len(q):
        raise ValueError("Palm missed the towel")
    if q[:, 2].min() < FLOOR + 2:
        raise ValueError("Check the hand against the bar")
    pitch = 4.0
    gy, gx = np.mgrid[-88:89:4, -144:145:4].astype("f")
    h = np.full_like(gx, HIGH + 2.0)
    # A shallow conical support spreads pressure across neighbouring fibres.
    # Chunk to bound working memory with a dense subdivided arm.
    for start in range(0, len(q), 200):
        u, v, z = q[start : start + 200].T
        distances = np.sqrt((gx[:, :, None] - u) ** 2 + (gy[:, :, None] - v) ** 2)
        h = np.minimum(h, np.min(z + 0.245 * distances, axis=2) - 1.12)
    ix = (x - gx[0, 0]) / pitch
    iy = (y - gy[0, 0]) / pitch
    j = iy.astype(int)
    i = ix.astype(int)
    if min(ix.min(), iy.min()) < 0 or j.max() + 1 >= h.shape[0] or i.max() + 1 >= h.shape[1]:
        raise ValueError("Cloth is outside the palm grid")
    left = h[j, i] * (1 - (iy - j)) + h[j + 1, i] * (iy - j)
    right = h[j, i + 1] * (1 - (iy - j)) + h[j + 1, i + 1] * (iy - j)
    return left + (right - left) * (ix - i)


def press(rest, hand, travel):
    """Slight drag at the loose hem, then compression normal to the bar."""
    if not np.isfinite(travel) or abs(travel) > 1:
        raise ValueError("Check towel motion")
    x, y, z = rest.T
    side = x / 125
    near = y / 76
    corner = side * np.maximum(0.0, (abs(near) - 0.81) / 0.19) ** 2
    u = x - 4.1 * corner - 2.6 * travel * near**2 + 1.55 * np.sin(3.1 * near + 1.4 * side)
    v = (
        y
        + 0.72 * np.sin(0.095 * x + near)
        + 0.8 * np.cos(0.158 * x - 2.1 * near)
        + 0.8 * side
        + 1.7 * side**2 * (z / HIGH - 0.5)
    )
    # Turn under the loose front corner under the fourth glass (tick
    # 36, X=113..120 mm). Keep the opposite end beneath the thumb.
    end = np.clip((u - 81.0) / 41.0, 0.0, 1.0)
    v *= 1.0 - 0.173 * end**2 * (3.0 - 2.0 * end) * (np.minimum(v, 0) / 78.0) ** 2
    ripple = (
        0.68 * np.sin(0.117 * x - 0.043 * y + travel) + 0.45 * np.cos(0.176 * x + 0.062 * y)
    ) * near**2
    natural = HIGH + ripple + 0.46 * np.cos(0.045 * y - 0.032 * x)
    ceiling = height(u, v, hand)
    # Smooth minimum around the contact boundary. Never let smoothing
    # push the cloth above the envelope or back through the hand.
    top = np.minimum(natural, ceiling) - 0.25 * np.maximum(0, 1.0 - abs(natural - ceiling)) ** 2
    w = FLOOR + (z - FLOOR) * ((top - FLOOR) / (HIGH - FLOOR))
    if np.min(top) <= FLOOR or not np.isfinite(w).all():
        raise ValueError("Towel compressed through the wood")
    return np.column_stack((u, v, w))


def install(stage):
    import bpy
    from shapes import geom, material, setco
    from sweep_probe import cast_of
    from izakaya_palm import read
    from joints import point

    arm = cast_of(stage)["Host"].surfaces["Arm.L"]
    root = stage.towel
    (old,) = [o for o in root.children if o.type == "MESH"]
    if not old.name.startswith("Tenugui | Ivory towel"):
        raise ValueError("Check stock towel geometry")
    rest, faces, pattern = fold()
    cotton = geom(
        "Folded tenugui", rest * 0.001, faces, old.data.materials[0], parent=root, recalc=False
    )
    fabric = cotton.data
    stripe = material("Selvedge | indigo", "48617b", 0.66, sheen=0.29, bump=(147, 0.25, 0.00035))
    fabric.materials.append(stripe)
    for i in pattern:
        fabric.polygons[int(i)].material_index = 1
    old.hide_render = True
    drive = np.tanh(np.gradient(stage.contact[:, 0]) / 0.008)
    original = stage.goto

    def pose(i, u):
        original(i, u)
        g = bpy.context.evaluated_depsgraph_get()
        body = arm.evaluated_get(g)
        matrix = np.linalg.inv(np.asarray(root.evaluated_get(g).matrix_world)) @ np.asarray(
            body.matrix_world
        )
        hand = point(matrix, read(body.data)) * 1000
        shaped = press(rest, hand, drive[i - 1])
        setco(fabric.vertices, shaped * 0.001)
        fabric.update()
        stage.pressed_tick = i

    stage.goto = pose
    stage.hand_towel = cotton
    stage.towel_revision = REVISION
