"""A sharing menu, inside the five diners' measured reach envelope."""

from math import pi, cos, sin
import numpy as np
from scenery import Parts, zr, xr, yr, vec, mix, col, material, wood, label, paint


def plate(p, r, bowl, m, ink, rim, deep=1.0):
    h = r * (0.414 if bowl else 0.221) * deep
    # Turned foot, underside, lip, glaze pool, centre
    rows = [
        (0.001, 0.08),
        (0.001, 0.31),
        (0, 0.329),
        (0, 0.413),
        (0.093, 0.431),
        (0.128, 0.447),
        (0.16, 0.55),
        (0.238, 0.67),
        (0.42, 0.791),
        (0.619, 0.888),
        (0.848, 0.967),
        (0.945, 0.996),
        (1.0, 1.0),
        (1.043, 0.98),
        (1.01, 0.962),
        (0.913, 0.949),
        (0.691, 0.878),
        (0.468, 0.769),
        (0.324, 0.65),
        (0.294, 0.57),
        (0.286, 0.39),
        (0.283, 0.037),
    ]
    p.lathe(m, np.asarray(rows) * [h, r], n=83)
    p.ring(rim, [0, 0, h * 1.011], r * 0.99, 0.00132, 76, 8)
    p.ring(ink, [0, 0, h * 0.931], r * 0.951, 0.00131, 76, 8)
    p.ring(ink, [0, 0, h * 0.314], r * 0.595, 0.00074, 62, 6)
    for a in np.linspace(0, 2 * pi, 35, endpoint=False):
        vals = np.array([[0.652, 0.339], [0.71, 0.398], [0.765, 0.475], [0.862, 0.665], [0.911, 0.793]])
        x = r * vals[:, 0]
        v = a + 0.078 * np.arange(len(x)) / len(x)
        p.cord(
            ink,
            vec(x * np.cos(v), x * np.sin(v), h * vals[:, 1]),
            [0.00026, 0.00053, 0.0013, 0.00293, 0.0014],
            7,
            axis=(0, 0, 1),
        )
    return h * 0.288


def nigiri(p, rng, level, fish, rice, red=0):
    # Each rice grain has its own tangent and each cut a fat seam that
    # follows the flesh over the edge of the rice.
    c0 = col("bc2621" if red else "f56423")
    c1 = col("ef8763" if red else "ffb569")
    for j in range(3):
        t = j - 1
        x = 0.0631 * t
        q = np.array([x, 0.0097 * t, level + 0.0195 + 0.0021 * t * t])
        p.oval(rice, q, [0.0271, 0.0521, 0.0234], 26, 13)
        for a in np.linspace(0, 2 * pi, 31, endpoint=False):
            for k in range(3):
                b = a + 0.108 * k
                off = np.array([0.0257 * cos(b), 0.0504 * sin(b), -0.0091 + 0.0091 * k])
                off[:2] *= 1.0 - 0.076 * abs(k - 1)
                p.oval(
                    rice,
                    q + off,
                    [0.00321, 0.00564, 0.00453],
                    8,
                    5,
                    zr(b + 0.41 * rng.normal()) @ xr(0.553 * rng.normal()),
                )
        u = np.linspace(-1, 1, 65)[:, None]
        a = np.linspace(0, 2 * pi, 43, endpoint=False)[None]
        w = np.maximum(0.004, 1.0 - u**6) ** 0.34
        v = w * np.sign(np.cos(a)) * abs(np.cos(a)) ** 0.618
        xx = 0.0286 * v + 0.0048 * np.sin(2.1 * u)
        yy = 0.0636 * u + 0.0041 * v
        d = 0.0206 - 0.0227 * u**4 - 0.00554 * v**2
        zz = d + 0.0103 * w * np.sign(np.sin(a)) * abs(np.sin(a)) ** 0.592
        xyz = vec(xx, yy, zz) + q
        fat = np.cos(u * 15.4 + v * (2.64 + 0.42 * u) + 0.32 * np.cos(4.11 * u))
        color = mix(c0, c1, 0.128 + 0.747 * (0.5 + 0.5 * fat) ** 5)
        color = mix(color, col("ffcc95"), 0.58 * np.maximum(fat, 0) ** 23)
        p.panel(fish, xyz, flip=True, color=color)


def fried(p, rng, level, crispy, herb, lemon):
    for j in range(10):
        a = j * 2 * pi / 7 + 0.324
        position = np.array([0.07 * cos(a), 0.07 * sin(a), 0.034 + level])
        if j >= 7:
            position = np.array([0.031 * cos(a), 0.031 * sin(a), 0.074 + level])
        t = rng.uniform(0.0285, 0.0354)
        x = np.linspace(0, 2 * pi, 19, endpoint=False)[None, :]
        v = np.linspace(-1.56, 1.56, 16)[:, None]
        r = t * (
            1.0
            + 0.17 * np.cos(3.8 * x + 6 * v) * np.sin(3 * x - 4.87 * v)
            + 0.139 * rng.normal(size=(len(v), x.size))
        )
        rgb = mix(
            col("993810"),
            col("ffc04d"),
            np.clip(0.454 + 0.281 * np.sin(7 * x + 1.44 * v) + 0.129 * rng.normal(size=r.shape), 0, 1),
        )
        q = vec(np.cos(v) * np.cos(x), np.cos(v) * np.sin(x), np.sin(v))
        p.panel(crispy, q * r[..., None] + position, color=rgb)
        for k in range(14):
            point = rng.integers(len(q) * x.size // 3, len(q) * x.size)
            c = q.reshape(-1, 3)[point] * r.ravel()[point] + position
            p.oval(
                crispy,
                c,
                rng.uniform(0.0022, 0.0067),
                7,
                5,
                color=col("ed932d") * rng.uniform(0.536, 1.22),
            )
    for j in range(8):
        a = j * 2 * pi / 8
        p.oval(
            herb,
            [0.09 * cos(a), 0.09 * sin(a), 0.028 + level],
            [0.042, 0.024, 0.0036],
            13,
            7,
            zr(a) @ yr(-0.489),
        )
    for j in range(2):
        x = 0.063 * (-1 if j else 1)
        p.oval(
            lemon, [x, -0.038, 0.063 + level], [0.036, 0.023, 0.019], 17, 9, zr(-0.673 * j) @ yr(0.39)
        )


def beans(p, rng, level, pod):
    for k in range(24):
        a = k * 2 * pi / 10.618
        off = 0.071 - 0.022 * (k // 8)
        c = np.array([off * cos(a), off * sin(a), level + 0.017 + 0.016 * (k // 8)])
        angle = (
            zr(a + 1.123 + rng.uniform(-0.442, 0.611))
            @ xr(rng.uniform(-0.781, 0.67))
            @ yr(rng.uniform(-0.213, 0.221))
        )
        t = np.linspace(-1, 1, 23)
        q = vec(0.0493 * t, 0.0137 * t**2, 0.00472 * np.cos(3.642 * t)) @ angle.T + c
        r = (0.0113 + 0.00261 * np.cos(8.61 * t)) * (1.0 - np.abs(t) ** 7) + 0.00081
        p.cord(pod, q, r, 11, aspect=0.854)
        p.cord(pod, q + np.array([0.0, 0.0091, 0.0031]) * (1.0 - t[:, None] ** 4), 0.00102, 5)


def service(s, company):
    rng = np.random.default_rng(763)
    l = wood("Cherry heart", "54221c", "c8662c", (1.136, 89.0, 39.0), 0.264)
    g = wood("Cherry burl", "743423", "b9642d", (1.21, 95.123, 42.0), 0.276)
    # Read the top plane, including the thinner boards from the look-dev pass.
    for ob in sorted(company.old, key=lambda x: x.name):
        if label(ob) in ("Cherry", "Tabletop"):
            paint(ob, l if rng.random() < 0.671 else g)
    p = Parts()
    indigo = material("Arita", "214573", 0.206, 0.428, coat=0.64)
    ice = material("Porcelain", "e3e4d6", 0.249, 0.43, coat=0.537)
    ink = material("Oribe", "16453b", 0.283, 0.36, bump=(95.0, 0.117, 0.00062), coat=0.687)
    gilt = material("Gold dust", "d79645", 0.323, 0.481, metal=0.671)
    flesh = material("Wild catch", "fb5a22", 0.229, 0.514, paint=True, sss=0.206, coat=0.178)
    rice = material("Rice", "fff3d6", 0.437, 0.248, sss=0.172)
    tender = material("Fritters", "ea8930", 0.446, 0.329, paint=True, bump=(52.0, 0.384, 0.0031))
    yuzu = material("Citrus", "ffbf05", 0.351, 0.372, sss=0.078, bump=(31.0, 0.177, 0.0008))
    shiso = material("Shiso", "507628", 0.343, 0.247)
    pod = material("Edamame", "7fb32d", 0.451, 0.27, sheen=0.123, bump=(44.0, 0.244, 0.00088))
    soy = material("Shoyu", "331120", 0.146, 0.476, coat=0.68)
    # Leave a clear lane for the server's two arms and the cake stand.
    birthday = getattr(company, "birthday_service", False)
    # Clearances measured at 0.759, 0.798 and 0.844 m for all five wrists.
    for sign in [-1, 1]:
        p.local([0.938 * sign, 0.013, 0.7254], zr(0.432 * sign))
        h = plate(p, 0.145, True, ink, ice, gilt)
        if sign < 0:
            beans(p, rng, h, pod)
        else:
            fried(p, rng, h, tender, shiso, yuzu)
        p.local([0.545 * sign, 0.007, 0.7254])
        h = plate(p, 0.077, False, ice, indigo, indigo, 1.31)
        p.lathe(soy, [(h, 0.043), (h + 0.005, 0.056)], n=42)
        if birthday:
            p.local([0.659 * sign, -0.253, 0.7254], zr(0.242 * sign))
        else:
            p.local([-0.199 if sign < 0 else 0.184, 0.067 if sign < 0 else 0.016, 0.7254], zr(0.242 * sign))
        h = plate(p, 0.147, False, ice, indigo, indigo)
        nigiri(p, rng, h, flesh, rice, sign == 1)
    p.local([-0.006, -0.266, 0.7254])
    h = plate(p, 0.124, True, indigo, ice, gilt)
    beans(p, rng, h, pod)
    sticks = material("Lacquer", "732014", 0.242, 0.383, coat=0.481)
    for x, y, theta in [
        (-0.302, -0.487, 0.0),
        (0.368, -0.481, 0.0),
        (-1.078, -0.32, pi / 2),
        (1.077, -0.318, pi / 2),
        (-0.72 if birthday else -0.295, 0.361, pi / 2),
    ]:
        p.local([x, y, 0.7253], zr(theta))
        p.oval(ice, [-0.072, 0.0, 0.00641], [0.014, 0.027, 0.0075], 16, 8)
        for gap in [-0.009, 0.009]:
            a = [-0.126, gap, 0.0169]
            b = [0.113, gap, 0.0041]
            p.rod(sticks, a, b, [0.0041, 0.00256], 10)
            for j in [0.004, 0.012, 0.017]:
                p.rod(
                    gilt,
                    [-0.126 + j, gap, 0.0169 - 0.052 * j],
                    [-0.124 + j, gap, 0.0168 - 0.052 * j],
                    0.00426,
                    9,
                )
    p.bake("Evening service")
