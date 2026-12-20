"""Wrist roll, palmar arch and finger arcs. All local distances in millimetres."""

import numpy as np


def unit(v):
    return v / np.maximum(1.0e-9, np.linalg.norm(v, axis=-1, keepdims=True))


def palm(x, z, u, j, sign, grip, typing, wrist, scale, pressure, breath):
    # An oval wrist opens into separate thenar and hypothenar masses. Set
    # the MCPs on a transverse arch, with the fifth metacarpal dropped.
    width = [33, 30, 26, 26, 30, 35, 38, 39, 39.5, 40][j]
    height = [28, 25, 20, 17, 17, 16, 14.5, 13, 11.4, 9.6][j]
    xx = width * x * (1 - 0.14 * z * z)
    thenar = 7.7 * np.exp(-(((x + 0.6) / 0.43) ** 2) - ((u - 0.4) / 0.32) ** 2)
    outside = 3.5 * np.exp(-(((x - 0.72) / 0.35) ** 2) - ((u - 0.43) / 0.37) ** 2)
    arch = 4.4 * x * x * max(0, u) ** 1.2
    h = height * z * (1 - 0.23 * x * x) - (thenar + outside) * (0.5 - 0.5 * z) - arch
    # Gentle dorsal relief of the metacarpals, fading into the wrist.
    h += 1.12 * np.cos(4 * np.pi * x + np.pi) * max(0, z) * np.exp(-(((u - 0.79) / 0.34) ** 2))
    if not grip:
        forward = 61 * u - (8.6 * x * x + 3.1 * x) * max(0, u) ** 3
        # Project the wrist onto the axis of the forearm. Preserve a
        # nonzero width even when the wrist bends away from the palm.
        q = np.broadcast_to([-sign * xx, max(0, forward), h], wrist.shape).copy() * scale
        q[:, 2] += breath * x
        if typing:
            q[:, 2] *= -1
        if u < 0:
            q += wrist * (-u * 82)
        return q
    # Orient the whole wrist cross-section across the forearm, then
    # smoothly roll it into the vertical finger stack beside the handle.
    back = unit(wrist * 0.78 + np.array([-0.22 * sign, 0, 0]))
    axis = unit(np.cross(np.array([0, 0, -sign]), back))
    depth = -unit(np.cross(back, axis)) * sign
    C = back * (65 - 56 * u)
    start = C - axis * xx + depth * h
    # At full reach the knuckles remain behind the handle while the
    # fingertips wrap behind it. The thumb originates on the upper side.
    offset = [-81, -73, -64, -56, -50, -44, -38, -32, -27, -23][j]
    base = [-31, -30, -27, -24, -21, -17, -12, -7, -2, 2][j]
    spread = 1.025
    end = np.broadcast_to(
        [sign * (offset - 0.69 * h), -xx * spread - 11 * (1 - u), base + 0.66 * h], wrist.shape
    ).copy()
    end[:, 0] -= sign * pressure * 1.42
    mix = np.clip((u + 0.23) / 0.89, 0, 1)
    mix = mix * mix * (3 - 2 * mix)
    return start * (1 - mix) + end * mix


def motion(grip, typing, sign, thumb, digit, first, scale, wave, pressure, t, xyz, original):
    if grip:
        close = 0.65 * pressure - 0.27 * wave
        if thumb:
            # Pivot through the saddle joint and lay the distal pad
            # diagonally over the handle rather than curling it upwards.
            path = [
                first,
                xyz(sign * (-39 + 0.5 * wave), 45 + 0.6 * wave, -28),
                xyz(-sign * 16, 46, -26 + close),
                xyz(sign * (7 - 1.9 * close), 32.5 - 2.4 * close, -17 + close),
            ]
            return np.stack(path, 1), [-sign * 0.25, 1, 0.17]
        lift = [29.1, 10.5, -8.0, -25.8][digit]
        d = [0.1, 1.3, -0.24, -1.3][digit]
        y = lift + (0.65 - 0.12 * digit) * wave
        path = [
            first,
            xyz(sign * (-5 + wave * 0.72), y + 1.7, 22.2 + d - 0.65 * close),
            xyz(sign * (15.8 + d), y + 0.4, 15.5 + d - 1.6 * close),
            xyz(sign * (20.6 + 0.5 * d - 0.54 * close), y - 2.8 + wave, -6.41 - 1.1 * close - 2.45 * d),
        ]
        return np.stack(path, 1), [0, -1, 0]
    if typing:
        return original, [0, 1, 0] if thumb else [-sign, 0, 0]
    accent = 0.52 + 0.36 * wave + 0.12 * np.sin(14 * t + 1.3 * sign)
    if thumb:
        path = [
            first,
            scale * xyz((51 - 2 * accent) * sign, 29, -9 - 5 * accent),
            scale * xyz((63 - 4 * accent) * sign, 51, -16 - 10 * accent),
            scale * xyz((69 - 10 * accent) * sign, 71, -20 - 12 * accent),
        ]
        return np.stack(path, 1), [0, 1, 0]
    path = [first]
    lengths = [[30, 19, 15.6], [33, 22, 16.5], [31, 20, 15], [24, 15.5, 13]][digit]
    spread = [0.086, 0.02, -0.022, -0.077][digit]
    bend = [0.07, 0.15, 0.265, 0.38][digit]
    for j, length in enumerate(lengths):
        flex = [0.043, 0.255, 0.51][j] + bend * (0.61 + j * 0.51) + (0.125 + 0.044 * j) * wave
        splay = sign * (spread * (1 - 0.22 * j) + 0.024 * wave)
        curved = np.stack([splay, np.cos(flex), -np.sin(flex)], -1)
        # Keep part of the original gesture, with progressively stronger
        # coupling of middle and terminal joints on ring and little fingers.
        tangent = unit(original[:, j + 1] - original[:, j])
        arc = unit(curved * 0.77 + tangent * 0.23)
        path.append(path[-1] + arc * scale * length)
    return np.stack(path, 1), [-sign, 0, 0]


def frames(fwd, verts, mouth):
    # Use the two actual socket directions, then parallel transport the
    # section axes. A fixed world guide can flip around the bent thumb.
    x = verts[mouth[6]] - verts[mouth[14]]
    up = verts[mouth[10]] - verts[mouth[2]]
    columns = []
    for v in fwd.transpose(1, 0, 2):
        x = unit(x - v * np.sum(x * v, axis=1, keepdims=True))
        columns.append(x)
    across = np.stack(columns, axis=1)
    above = unit(np.cross(across, fwd))
    above *= np.sign((above[:, 0] * up).sum(1))[:, None, None]
    return across, above


def fillet(path, steps):
    """Integrate piecewise linear tangent interpolation. Distribute
    curvature around each IP joint without flipping the pad surface."""
    d = np.diff(path, axis=1)
    t = steps[None, :, None]
    pts = path[:, 0:1] + d[:, 0:1] * t
    velocity = np.broadcast_to(d[:, 0:1], pts.shape).copy()
    for joint in [1, 2]:
        turn = d[:, joint : joint + 1] - d[:, joint - 1 : joint]
        start = t - joint + 0.5
        velocity += turn * np.clip(start, 0, 1)
        pts += turn * (0.5 * np.clip(start, 0, 1) ** 2 + np.maximum(0, start - 1))
    return pts, unit(velocity)


def pigment(hand, mat, col):
    """Paint restrained circulation on knuckles and fingertips in rest space."""
    m = hand.data
    palette = m.color_attributes.new(name="Skin accents", type="FLOAT_COLOR", domain="POINT")
    values = np.ones((len(m.vertices), 4), dtype="f")
    values[:, :3] = col
    # The five 16 x 16 loops follow the palm. The two joint rings and
    # fingertip pads get a warmer tint than the metacarpals.
    i = np.arange(16)

    def curve(x, w):
        return np.exp(-(((i - x) / w) ** 2))

    blush = 0.086 * curve(4, 1.8) + 0.074 * curve(9, 1.5) + 0.136 * curve(14, 2.8)
    values[-1280:, :3] *= 1 + np.tile(np.repeat(blush, 16), 5)[:, None] * np.array([0.38, -0.87, -0.54])
    palette.data.foreach_set("color", values.ravel())
    nodes = mat.node_tree.nodes
    if not nodes.get("Skin accents"):
        attr = nodes.new("ShaderNodeVertexColor")
        attr.name = attr.layer_name = "Skin accents"
        mat.node_tree.links.new(attr.outputs["Color"], nodes["Principled BSDF"].inputs["Base Color"])
