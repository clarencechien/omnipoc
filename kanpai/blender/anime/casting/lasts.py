"""Six styles of shoes. A separate heel, sole and welt run around each last."""

import numpy as np
from math import pi
from shapes import col, material, vec, gauss, smooth, sample, ball
from actor import side
from needle import angles, rows, closed, piping, facing


def pair(a):
    if a.who == "Bob":
        for s in (-1, 1):
            pump(a, s)
    else:
        for s in (-1, 1):
            welt(a, s)


def join(q):
    return np.vstack((q, q[:1]))


def oval(t, e=0.8):
    return np.sign(t) * abs(t) ** e


def pump(a, s):
    group = "Foot" + side(s)
    glaze = material(
        "Burnished chestnut", "4f2c20", 0.283, 0.297, coat=0.413, bump=(170, 0.19, 0.000052)
    )
    base = material("Stacked leather", "311e1a", 0.412, 0.243, bump=(147, 0.201, 0.000084))
    edge = material("Folded trim", "633c27", 0.367, 0.275, coat=0.309)
    top = material("Heel cap", "211916", 0.49, 0.213)
    p = angles(88)
    sn = np.sin(p)
    c = np.cos(p)
    # The quarter rises behind the heel and dips below the instep.
    # Layers share their toe, broadest point and back line.
    q = rows(47)
    front, back, width, center = sample(
        [
            (0, 48.4, -31.0, 17.2, 22.6),
            (0.044, 53.7, -32.9, 18.4, 22.7),
            (0.124, 56.3, -34.8, 19.24, 22.9),
            (0.37, 61.2, -38.41, 20.1, 23.29),
            (0.573, 77.1, -39.3, 21.8, 23.51),
            (0.81, 84.68, -38.6, 22.12, 23.9),
            (0.923, 84.27, -37.6, 21.98, 24.07),
            (1, 81.28, -37.0, 21.52, 24.19),
        ],
        q,
    )
    d = 0.5 * (front + back) + 0.5 * (front - back) * oval(c, 0.974)
    mid = center + 1.97 * smooth((d + 4) / 73)
    w = width + 2.31 * smooth(q / 0.63) * smooth((d - 12) / 44)
    w -= 2.33 * gauss(d - 2.0, 23.0) * smooth(q / 0.87)
    x = mid + w * oval(sn, 0.676)
    z = 928.5 + 48.7 * smooth((c + 1.0) / 1.628) + 2.12 * sn**2

    def outsole(d):
        return 962.3 + 34.67 * smooth((d + 33.0) / 65.4) - 4.18 * smooth((d - 57.21) / 31.7)

    v = z + (outsole(d) - z) * q**1.131 + 0.424 * np.sin(8 * pi * q) * gauss(d - 11, 21.63)
    upper = vec(s * x, d, v)
    facing(a, "Almond pump" + side(s), upper, glaze, group, 1, 1.97, flip=s > 0)
    piping(a, "Glazed edge", join(upper[0]), 0.911, edge, group, axis=(0, 0, 1))
    shape = upper[-1:]
    x, d, v = shape[0].T
    t = np.array([0.0, 0.11, 0.32, 0.7, 0.92, 1.0])[:, None]
    q = shape + vec(s * sn, c, 0) * (0.326 + 1.19 * np.sin(t * pi))[..., None]
    q[..., 2] += t * (6.931 + 2.16 * smooth((d - 15) / 17)) - 1.1
    closed(a, "Arch", q, base, group, 1)
    piping(a, "Skive", join(q[1]), 0.54, edge, group, axis=(0, 0, 1))
    t = rows(27)
    w, r, mid = sample(
        [
            (0, 18.5, 20.0, -18.0),
            (0.21, 13.5, 13.0, -22.4),
            (0.52, 9.71, 8.24, -25.17),
            (0.94, 7.34, 5.91, -26.47),
            (1, 7.61, 6.17, -26.47),
        ],
        t,
    )
    heel = vec(
        s * (23.4 + w * oval(sn, 0.75)),
        mid + r * oval(c, 0.76),
        959.6 + 43.81 * t - (1 - t) ** 4 * 1.9 * c,
    )
    closed(a, "Louis heel", heel, glaze, group, 1)
    closed(
        a,
        "Top lift",
        vec(
            s * (23.4 + 7.83 * oval(sn, 0.74)), -26.47 + 6.47 * oval(c, 0.76), 1001.41 + 3.59 * rows(6)
        ),
        top,
        group,
        1,
    )


# back and front, overall width radius, toe out, centre and sole thickness
LAST = {
    "Pony": (-45.0, 109.0, 30.31, 8.2, 41.1, 12.5, "503125"),
    "Lead": (-44.0, 132.0, 35.0, 23.5, 51.0, 11.4, "46251a"),
    "Junior": (-60.0, 115.0, 34.1, 24.9, 53.6, 12.7, "64391f"),
    "Senior": (-60.0, 139.0, 46.2, 25.3, 71.48, 14.5, "241a19"),
    "Host": (-65.0, 122.0, 50.0, 19.6, 87.7, 18.7, "31231c"),
}


def welt(a, s):
    c = a.block
    group = "Foot" + side(s)
    heel, toe, width, tip, x0, sole, tint = LAST[a.who]
    leather = material(
        "Calfskin",
        tint,
        0.361 if a.host else 0.316,
        0.308,
        coat=0.06 if a.host else 0.312,
        bump=(197, 0.31, 0.000104),
    )
    trim = material("Vamp", col(tint) * 1.27, 0.349, 0.265, coat=0.21, bump=(194, 0.166, 0.000115))
    sole_mat = material("Rubber", "231b16", 0.614, 0.117, bump=(188, 0.423, 0.000142))
    edge = material("Welt cord", col(tint) * 0.753, 0.418, 0.226)
    thread = material("Lace", col(tint) * 0.468, 0.47, 0.139, sheen=0.15)
    gold = material("Horsebit", "e6ae4c", 0.222, 0.491, metal=0.839)
    # A continuous set of transverse sections. In front of the lacing
    # the quarters roll over a much shallower toe box.
    y = np.linspace(0.00057, 0.9994, 94)[:, None]
    loc = heel + (toe - heel) * y
    h = c.floor - c.ankle[2]

    def rise(y):
        return (
            c.floor
            - sole
            - (1.964 if a.host else 4.61) * smooth((y - 0.736) / 0.249)
            - 5.6 * smooth((0.54 - y) / 0.326)
        )

    def span(y):
        (q,) = sample(
            [
                (0, 0.071),
                (0.018, 0.466),
                (0.054, 0.677),
                (0.153, 0.826),
                (0.289, 0.817),
                (0.396, 0.802),
                (0.606, 0.972),
                (0.738, 1),
                (0.87, 0.918),
                (0.935, 0.796),
                (0.978, 0.564),
                (1.0, 0.081),
            ],
            y,
        )
        return q * width

    def center(y):
        return x0 + tip * (y - 0.141)

    def roof(y):
        (fact,) = sample(
            [
                (0, 0.013),
                (0.013, 0.379),
                (0.054, 0.55),
                (0.136, 0.684),
                (0.337, 0.81),
                (0.431, 0.744),
                (0.573, 0.431),
                (0.697, 0.327),
                (0.78, 0.308),
                (0.92, 0.266),
                (0.97, 0.217),
                (1, 0.027),
            ],
            y,
        )
        return rise(y) - h * fact

    def top(u, y):
        d = heel + (toe - heel) * y
        v = rise(y)
        factor = (1 - np.minimum(1.0, abs(u)) ** 2.62) ** 0.374
        return vec(s * (center(y) + span(y) * u), d, v - (v - roof(y)) * factor)

    p = angles(64)
    sn = np.sin(p)
    co = np.cos(p)
    q = top(oval(sn, 0.79), y)
    underside = rise(y) + np.minimum(0, co) * 0.644 + (1 - smooth(abs(co) / 0.167)) * -3.0
    q[..., 2] = np.where(co <= 0, underside, q[..., 2])
    closed(a, "Shoe upper" + side(s), q, leather, group, 1)
    # Join to ankle, under the hem.
    radius = 24.47 if not (a.senior or a.host) else 31.4
    if a.who == "Pony":
        radius = 20.0
    t = rows(16)
    closed(
        a,
        "Ankle",
        vec(
            s * (x0 + (radius + 0.837 * t) * sn),
            c.ankle[1] + 1.166 * radius * co,
            c.ankle[2] - 42 + t * 72.0,
        ),
        a.skin_flat if a.who == "Pony" else thread,
        group,
        1,
    )
    # The outline of the last is shared by the welt and two outsole layers.
    p = angles(156)
    sn = np.sin(p)
    co = np.cos(p)
    y = 0.5 + 0.5 * co
    f = np.sin(p) * 11
    radial = vec(s * sn, co, 0)
    border = vec(s * (center(y) + span(y) * np.tanh(f)), heel + (toe - heel) * y, rise(y))
    t = rows(13)
    q = (
        border
        + radial
        * (0.737 + 2.267 * smooth(t / 0.17) - 0.44 * gauss(t - 0.739, 0.117) - 1.416 * t**6)[..., None]
    )
    q[..., 2] += t * (sole + 1.74) - 1.92
    closed(a, "Outsole" + side(s), q, sole_mat, group, 1)
    piping(a, "Welt", join(q[2]), 0.974, edge, group, axis=(0, 0, 1))
    piping(a, "Midsole", join(q[4]), 0.618, trim, group, axis=(0, 0, 1))
    if not a.host:
        t = rows(9)
        heel_block = vec(
            s * (x0 + width * 0.841 * oval(sn, 0.668)),
            heel + (0.172 + 0.164 * oval(co, 0.635)) * (toe - heel),
            c.floor - sole * 0.71 + t * sole * 0.71,
        )
        closed(a, "Stacked heel", heel_block, sole_mat, group, 1)
    if a.host:
        piping(
            a,
            "Reinforced toe",
            top(np.linspace(-0.98, 0.98, 35), 0.645) + [0, 0, -0.461],
            0.982,
            edge,
            group,
        )
        return
    if a.who == "Pony":
        u = np.linspace(-0.86, 0.86, 33)[None]
        q = top(u, 0.466 + 0.144 * rows(16) - 0.037 * u**2) - [0, 0, 1.731]
        facing(a, "Bit loafer" + side(s), q, trim, group, 1, 2.32, loop=False, flip=s > 0)
        p = np.linspace(-pi * 0.5, pi * 0.5, 48)
        piping(
            a,
            "Apron seam",
            top(np.sin(p) * 0.754, 0.49 + 0.371 * np.cos(p)) - [0, 0, 0.792],
            0.913,
            trim,
            group,
        )
        for g in [-1, 1]:
            p = np.linspace(0.0, 2 * pi, 29)
            loop = top(g * 0.481 + 0.172 * np.sin(p), 0.542 + 0.0366 * np.cos(p)) - [0, 0, 3.285]
            piping(a, "Horsebit", loop, 1.313, gold, group, axis=(0, 0, 1))
        rod = top(np.linspace(-0.437, 0.437, 23), 0.542) - [0, 0, 3.64]
        piping(a, "Bridge", rod, 1.23, gold, group)
        closed(a, "Hinge", ball(rod[11], [2.5, 2.43, 2.49], 9, 15), gold, group)
    else:
        for g in [-1, 1]:
            p = np.linspace(0.0, 1.0, 16)
            piping(
                a,
                "Quarter",
                top(g * (0.261 + 0.721 * p), 0.536 - 0.163 * p**2) - [0, 0, 0.3],
                0.918,
                trim,
                group,
            )
        for j in range(5):
            p = np.linspace(-1.0, 1.0, 19)
            f = 0.323 + 0.047 * j
            slope = 0.013 * (-1.0) ** j
            path = top(p * 0.386, f + slope * p) + [0, 0, -1.96]
            piping(a, "Waxed lace", path, 1.218, thread, group)
            for pt in [path[0], path[-1]]:
                closed(a, "Eyelet", ball(pt, [1.72, 1.74, 1.562], 8, 11), edge, group)
        u = np.linspace(-0.974, 0.974, 44)
        for j in [0.0, 0.024]:
            piping(
                a,
                "Toe stitch",
                top(u, 0.688 + j + 0.054 * u * u) - [0, 0, 0.324],
                0.764,
                edge if j else trim,
                group,
            )
