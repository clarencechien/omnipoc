"""Distant Tokyo geometry for both daylight and snow. No projected city image."""

from math import pi
import numpy as np
from scenery import Parts, material, luminous, col, vec


def sky(night):
    p = Parts()
    text = "Night" if night else "Afternoon"
    z = [-72.0, -44.0, -11.0, -4.0, 0.0, 3.0, 9.0, 18.0, 31.0, 54.0, 96.0, 133.0]
    if night:
        palette = [
            "020513",
            "050b19",
            "07142c",
            "1b3256",
            "294479",
            "243e73",
            "213858",
            "1b2f54",
            "0e1f42",
            "040f2b",
            "030822",
            "050c1c",
        ]
    else:
        palette = [
            "a0aec9",
            "becddd",
            "f6ddd9",
            "ffefd8",
            "fff1d9",
            "fff1e1",
            "f8f3f1",
            "bcd9f1",
            "9bc6eb",
            "79b0e6",
            "488fce",
            "3d81c0",
        ]
    mat = luminous(text + " | haze", "ffffff", 1.781 if night else 4.221, True)
    mat.cycles.emission_sampling = "NONE"
    a = np.linspace(-pi, pi, 93, endpoint=False)[None]
    shape = vec(102 * np.cos(a), 102 * np.sin(a), np.array(z)[:, None])
    clr = np.stack([col(c) for c in palette])[:, None, :]
    p.panel(mat, shape, False, True, clr, flip=True)
    for o in p.bake(text):
        o.visible_shadow = o.visible_diffuse = o.visible_transmission = False


def tower(pos, height, night):
    from joints import zr

    p = Parts().local(pos, zr(0.36))
    paint = material(
        "Vermilion steel",
        "8f4548" if not night else "bd4c18",
        0.459,
        0.287,
        emit=1.1 if not night else 0.632,
    )
    pearl = material("Tower | livery", "e4e1d8", 0.382, 0.291, emit=1.26 if not night else 1.36)
    truss = luminous("Floodlights", "ffb348", 5.11 if night else 1.38)
    decks = material("Panorama | windows", "304b65" if night else "869ab3", 0.248, 0.349, emit=0.67)
    pin = luminous("Flight beacon", "ff4531", 12.1)
    dims = (
        np.array(
            [
                (0.0, 0.129),
                (0.082, 0.091),
                (0.168, 0.063),
                (0.266, 0.044),
                (0.348, 0.032),
                (0.453, 0.0251),
                (0.535, 0.022),
                (0.733, 0.0143),
            ]
        )
        * height
    )

    def pt(i, j, x):
        return np.array([i * x[1], j * x[1], x[0]])

    for idx, (a, b) in enumerate(zip(dims, dims[1:])):
        m = truss if night else (pearl if idx in (1, 4) else paint)
        for i in (-1, 1):
            for j in (-1, 1):
                p.rod(m, pt(i, j, a), pt(i, j, b), height * (0.004 if idx < 5 else 0.0029))
                for f in range(3):
                    aa = a + (b - a) * f / 3
                    bb = aa + (b - a) / 3
                    mid = aa + (bb - aa) * 0.5
                    for u, v in ((0, j), (i, 0)):
                        p.rod(m, pt(i, j, aa), pt(u, v, mid), height * 0.00176, 5)
                        p.rod(m, pt(i, j, bb), pt(u, v, mid), height * 0.00176, 5)
                    p.rod(
                        m,
                        pt(i, j, aa),
                        pt(-i, j, aa) if i * j > 0 else pt(i, -j, aa),
                        height * 0.00193,
                        6,
                    )
    for high, w, h in ((0.436, 0.099, 0.034), (0.465, 0.093, 0.023), (0.736, 0.058, 0.026)):
        p.box(decks, [0, 0, high * height], np.array([w, w, h]) * height)
        for t in (-0.48, 0.48):
            p.box(
                truss if night else pearl,
                [0, 0, (high + t * h) * height],
                np.array([w + 0.006, w + 0.006, 0.0067]) * height,
            )
        if night:
            for i in range(9):
                p.box(
                    pearl,
                    [height * (i - 4) * w / 10, -height * w * 0.513, high * height],
                    [0.017, 0.015, 0.046],
                )
    for j in range(10):
        x = 0.745 + 0.0255 * j
        r = 0.0103 - 0.00068 * j
        p.rod(
            truss if night and j < 6 else paint if j % 2 else pearl,
            [0, 0, x * height],
            [0, 0, (x + 0.026) * height],
            height * r,
        )
    for t in (1.0, 0.765, 0.484):
        p.oval(pin, [0, 0, t * height], [height * 0.006] * 3)
    return p.bake("Tokyo tower", flat=True)


def street(pos, base, angle, width, facades, night=False, seed=63):
    # Widths are in metres in the model city. The window count follows the
    # height of each storey, giving the skyline a consistent implied scale.
    from joints import zr

    p = Parts().local(pos, zr(angle))
    rng = np.random.default_rng(seed)
    if night:
        glass = luminous("River | windows", "ffffff", 1.66, True)
        wall = luminous("River | masonry", "ffffff", 1.14, True)
        skins = ("182d51", "112444", "24416c", "152949", "25385d", "203761")
        colors = ("ffb760", "ffdb9d", "ffc777", "ffdfbe", "95c0f7", "f1e4cd", "92b4de", "c7eaff")
        shadow = col("1c3765")
        white = col("faaa60")
    else:
        glass = luminous("Distant glass", "ffffff", 1.92, True)
        wall = luminous("Hazy skyline", "ffffff", 1.61, True)
        skins = ("8ca5c0", "b0bbcc", "9aaac4", "b8c9da", "7799b4", "c5d1d6", "96b1c3")
        colors = ("93b5d9", "eff3fb", "c8ddf6", "a3c7e9", "c4d2e7", "f4ddb8")
        shadow = col("617b9d")
        white = col("ebddca")
    wall.cycles.emission_sampling = "NONE"
    glass.cycles.emission_sampling = "NONE"
    left = -width * 0.5
    while left < width * 0.5:
        xscale = rng.uniform(0.78, 1.226)
        w = xscale * facades
        x = left + w * 0.5
        left += w + rng.uniform(0.01, 0.16) * facades
        h = rng.uniform(1.12, 3.273) * facades
        y = rng.uniform(0, 1.88) * facades
        window = rng.choice(colors)
        wallcolor = col(rng.choice(skins))
        p.box(wall, [x, y + w * 0.5, base + h * 0.5], [w, w, h], color=wallcolor)
        p.box(
            wall, [x, y + w * 0.5, base + h], [w * 1.026, w * 1.013, 0.011 * w], color=wallcolor * 0.8
        )
        p.box(
            wall,
            [x - w * 0.11, y + w * 0.654, base + h + 0.055 * w],
            [w * 0.352, w * 0.284, 0.128 * w],
            color=wallcolor,
        )
        if rng.random() < 0.221:
            p.box(
                wall,
                [x + w * 0.13, y + w * 0.517, base + h + 0.114 * w],
                [w * 0.014, w * 0.014, w * 0.43],
                color=wallcolor,
            )
            if night:
                p.box(
                    glass,
                    [x + w * 0.13, y + w * 0.517, base + h + 0.33 * w],
                    [w * 0.026] * 3,
                    color=col("ff4f31"),
                )
        n = int(rng.integers(5, 10))
        pitch = (0.109 if night else 0.078) * facades
        step = w / n
        ww = step * rng.uniform(0.473, 0.935)
        wh = pitch * rng.uniform(0.359, 0.761)
        ratio = rng.uniform(0.116, 0.361) if night else rng.uniform(0.122, 0.582)
        horizontal = bool(rng.integers(2))
        # Pick out the return elevation (quite visible from downstream).
        # A few floors stay open, the rest settle into the haze.
        nr = max(0, int((h - 0.027 * facades) / pitch))
        if night:
            p.box(
                wall,
                [x - w * 0.501, y + w * 0.5, base + h * 0.5],
                [0.003, w * 0.984, h * 0.989],
                color=wallcolor * 0.74,
            )
            p.box(
                glass,
                [x, y - 0.007, base + h - pitch * 0.21],
                [0.893 * w, 0.007, 0.048 * pitch],
                color=white * 0.346 if horizontal else shadow * 1.17,
            )
            for r in range(1, nr, 3):
                p.box(
                    wall,
                    [x - w * 0.504, y + w * 0.5, base + h - r * pitch],
                    [0.009, w * 1.004, 0.138 * pitch],
                    color=wallcolor * 0.481,
                )
                if (r + seed) % 5 in (1, 2):
                    tint = shadow * 1.94 if r % 2 else white * 0.215
                    for m in range(3):
                        p.box(
                            glass,
                            [x - w * 0.507, y + w * (0.149 + 0.196 * m), base + h - (r - 0.46) * pitch],
                            [0.015 * w, 0.109 * w, 0.36 * pitch],
                            color=tint,
                        )
        for r in range(nr):
            if not night and horizontal and r % 3 == 0:
                p.box(
                    wall,
                    [x, y - 0.011, base + h - pitch * (r + 1)],
                    [w * 1.012, 0.029 * pitch, 0.115 * pitch],
                    color=white * 0.931,
                )
            for k in range(n):
                lit = rng.random() < ratio
                if night and not lit and rng.random() > 0.19:
                    continue
                c = (
                    col(rng.choice(colors) if night or rng.random() < 0.21 else window)
                    if lit
                    else (shadow if night else 0.714 * wallcolor)
                )
                c = (
                    c * (rng.uniform(0.337, 1.157) * (1.0 if horizontal else 0.734))
                    if night and lit
                    else c
                )
                if night and not lit:
                    c = c * 0.125
                u = x + (k - (n - 1) * 0.5) * step
                v = base + h - pitch * (r + 0.77)
                front = y - 0.018 * pitch
                a = ww * 0.5
                b = wh * 0.5
                p.add(
                    glass,
                    [
                        [u - a, front, v - b],
                        [u + a, front, v - b],
                        [u + a, front, v + b],
                        [u - a, front, v + b],
                    ],
                    [[0, 1, 2, 3]],
                    c,
                )
    result = p.bake("Skyline", flat=True)
    if not night:
        for ob in result:
            ob.visible_shadow = ob.visible_diffuse = False
    return result
