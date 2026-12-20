"""Separate fronts and backs meet on the fork curve of the rise."""

import numpy as np
from math import pi
from shapes import col, material, sample, vec, smooth, gauss, weight, thick, grid
from actor import bind, side
from needle import cloth, section, facing, piping, rows, angles, medallion

# Height, outside seam, inside seam, crease depth, seat depth. These are
# measurements of finished cloth, including the break above the shoe.
SEAMS = {
    "Pony": (
        535,
        [
            (415, 61.0, 0, 82, -24),
            (430, 65, 0, 83, -25),
            (453, 75, 0, 81, -30),
            (486, 84, 0, 80, -44),
            (518, 88, 0, 79, -45),
            (539, 89, 0.32, 78, -42),
            (562, 90, 1.65, 77, -40),
            (631, 91, 2.94, 76, -42),
            (737, 96, 2.32, 74, -48),
            (819, 99, 2.48, 71, -57),
            (899, 102, 3.7, 69, -59),
            (944, 103, 5.2, 67, -58),
            (946, 103.43, 5.3, 66.94, -58),
        ],
    ),
    "Junior": (
        626,
        [
            (493, 76, 0, 82, -42),
            (524, 83, 0, 83, -47),
            (581, 96, 0, 85, -55),
            (613, 98, 0, 82, -49),
            (647, 96, 2.8, 77, -43),
            (718, 92, 7.71, 67, -42),
            (803, 88, 14.1, 55, -43),
            (849, 86, 18.2, 47, -49),
            (885, 86.76, 18.69, 41, -54),
            (914, 87.76, 18.41, 38.11, -56.62),
            (971, 86.61, 18.86, 31.4, -56.32),
            (1019, 85.56, 19.42, 28.47, -55.45),
            (1054, 84.19, 21.24, 26.3, -57.28),
            (1081, 81.91, 23.0, 29.9, -55.3),
            (1101.3, 81.53, 24.6, 27.1, -54.8),
            (1103, 81.83, 24.6, 27.36, -55.13),
        ],
    ),
    "Lead": (
        643,
        [
            (512, 78, 0, 91, -43),
            (534, 85, 0, 91, -46),
            (587, 97, 0, 93, -55),
            (617, 99, 0, 88, -51),
            (648, 98, 0.36, 82, -46),
            (699, 93, 3.1, 74, -40),
            (787, 87, 10, 61, -37),
            (847, 84, 13, 53, -41),
            (884, 85, 14, 46, -44),
            (925, 85, 15, 41, -46),
            (994, 83, 16, 36, -45),
            (1043, 82, 18, 37, -43),
            (1071, 80, 20, 35.5, -42),
            (1089, 79, 21.6, 35.1, -41),
            (1107, 79, 21.1, 37.9, -40.5),
            (1109, 79.32, 21, 38.6, -40.6),
        ],
    ),
    "Senior": (
        612,
        [
            (499, 126, 0, 156, -80),
            (551, 140, 0, 161, -93),
            (584, 144, 0, 154, -92),
            (609, 143, 0, 146, -86),
            (646, 140, 2, 132, -77),
            (689, 136, 3.52, 122, -65),
            (736, 131, 5.63, 111, -67),
            (785, 123, 10.64, 94, -72),
            (825, 120, 14, 79, -74),
            (874, 118, 17, 68, -71),
            (895, 118, 18, 61, -69),
            (919, 113, 22, 55, -69),
            (939, 111, 24, 53, -61),
            (954, 110.51, 25, 51, -58),
            (955, 110.85, 25, 51.64, -58.67),
        ],
    ),
    "Host": (
        607,
        [
            (485, 99, 0, 110, -61),
            (533, 111, 0, 116, -71),
            (563, 120, 0, 123, -79),
            (601, 126, 0, 121, -85),
            (632, 130, 4, 115, -72),
            (688, 129, 10, 98, -66),
            (741, 126, 13, 78, -65),
            (792, 125, 18, 64, -74),
            (830, 126, 20, 56, -72),
            (861, 128, 23, 53, -74),
            (882, 125, 26, 48, -72),
            (897, 118, 32, 37, -66),
            (916, 123, 27, 42, -69),
            (932, 116, 33, 37, -65),
            (951, 112, 35, 33, -63),
            (954, 113, 34, 34, -64),
        ],
    ),
}
TONES = {"Pony": "503c35", "Lead": "222039", "Junior": "513b33", "Senior": "462135", "Host": "332925"}


def belt(a, clothmat):
    # The buckle is made of four rolled corners, pin and tongue with a
    # separate leather keeper. The seam loops come over both layers.
    spec = {
        "Bob": (406.3, 17.37, 55.4, 67.3, -37.8, "3e2319"),
        "Pony": (427.2, 16.91, 65.3, 84.5, -25.5, "4a2c20"),
        "Lead": (526.7, 21.8, 83.61, 93.61, -47.41, "361c15"),
        "Junior": (505.7, 21.62, 80.52, 85.21, -47.1, "4b2818"),
        "Senior": (521.4, 22.7, 137, 161, -87, "331818"),
    }
    if a.host:
        return
    v, h, w, f, b, tint = spec[a.who]
    hard = "Pelvis"
    trim = material("Conker leather", tint, 0.379, 0.32, coat=0.174, bump=(326, 0.226, 0.000134))
    hole = material("Buckle holes", "1a0f0e", 0.763, 0.11)
    gold = material("Brushed brass", "f2b75d", 0.236, 0.442, metal=0.829, coat=0.121)
    cotton = material("Saddle stitch", col(tint) * 2.9, 0.74, 0.12)
    p = angles(144)

    def strap(u, p):
        g = section(p, v + h * u, w + 1.96 * u, f + 1.24 * u, b - 1.56 * u, 0.841)
        g[..., 2] += 1.21 * np.sin(p) + 1.413 * np.cos(2 * p)
        return g

    radial = vec(np.sin(p), np.cos(p), 0)
    q = strap(rows(11) - 0.5, p)
    facing(a, "Leather belt", q, trim, hard, 1, 2.14)
    for j in [0.377, -0.377]:
        path = strap(j, p)[0] + radial[0] * 0.351
        piping(
            a,
            "Saddle stitch",
            np.vstack((path, path[:1])),
            0.16,
            cotton,
            hard,
            axis=(0, 0, 1),
            segments=5,
        )
    scale = h / 17.9
    s = np.linspace(-1, 1, 85)
    alpha = np.arange(80) * 2 * pi / 80
    rect = lambda u: np.sign(u) * abs(u) ** 0.23
    p = np.arcsin((13 * scale * rect(np.cos(alpha)) + 1.65) / w)
    z = 0.484 * rect(np.sin(alpha))
    q = strap(z, p)
    q[..., 1] += 3.367
    piping(a, "Buckle", np.vstack((q, q[:1])), 1.38 * scale, gold, hard, axis=(0, 1, 0), segments=10)
    pin = strap(0, np.arcsin(np.linspace(-8, 15, 20) * scale / w)) + [0, 4.22, 0]
    piping(a, "Pin", pin, 1.019 * scale, gold, hard)
    for j in [-1, -0.78, -0.52, -0.335]:
        medallion(
            a, "Punch", strap(0, j) + [0, 0.421, 0], 1.29, 0.609, hole, hard, (np.sin(j), np.cos(j), 0)
        )
    for j in [-2.37, -1.49, -0.743, -0.28, 0.69, 1.48, 2.36, pi]:
        p = j + np.linspace(-3.55 / w, 3.55 / w, 8)[None]
        u = (rows(18) - 0.5) * 1.324
        q = strap(u, p)
        q += vec(np.sin(p), np.cos(p), 0) * np.expand_dims(2.33 + 0.623 * np.cos(u * 5.41), -1)
        lie = trim if j == -0.28 else clothmat
        facing(a, "Keeper", q, lie, hard, 1, 1.996, loop=False)
        for i in [1, -2]:
            piping(a, "Bar tack", q[i], 0.462, lie, hard)


def skirt(a):
    fabric = cloth("Barathea skirt", "443435", "wool")
    thread = cloth("Dart", "392b2b")
    t = rows(93)
    p = angles(144)
    v, w, f, b = sample(
        [
            (0, 393.5, 54, 66, -37),
            (0.064, 416, 56.1, 68, -39),
            (0.124, 432, 65, 69, -42),
            (0.203, 460, 79, 73, -51),
            (0.331, 503, 91, 77, -61),
            (0.519, 566, 103, 82, -69),
            (0.704, 638, 116, 92, -78),
            (0.98, 750, 133, 105, -90),
            (1, 756, 134, 106, -91),
        ],
        t,
    )
    f1 = np.sin(p)
    co = np.cos(p)
    phi = p + 0.047 * np.sin(4 * p + 2 * t) + 0.023 * np.sin(2 * p - 1.14 * t)
    drape = 1.41 * np.sin(8 * phi + 0.43) * np.cos(5 * phi) + 2.51 * np.cos(7 * phi - 0.127)
    drape -= 4.92 * gauss(abs(phi) - 0.584, 0.119) + 3.84 * gauss(abs(phi) - 0.971, 0.127)
    drape += 3.88 * np.cos(10 * phi + 0.776) * np.sin(4 * phi - 0.63)
    seam = gauss(abs(phi) - 0.624, 0.016) + gauss(abs(phi) - 2.583, 0.02)
    hem = gauss(t - 0.989, 0.018)
    off = 1.24 * drape * smooth((t - 0.135) / 0.937) - seam * 1.24 + 0.621 * hem
    q = section(p, v, w, f, b, 0.838) + vec(f1, co, 0) * off[..., None]
    q[..., 2] += (-7.25 * f1**2 - 2.2 * np.sin(6 * phi) * np.cos(4 * phi + 1)) * smooth(
        (t - 0.312) / 0.688
    )

    def hanging(q):
        x = q[..., 0].ravel()
        v = q[..., 2].ravel()
        # The bridge at centre front and rear shares both legs. The outer
        # panels have their own knee so the hem can change direction.
        u = smooth((x + 52) / 104)
        drop = smooth((v - 442) / 158)
        calf = 0.718 * smooth((v - 653) / 149)
        return {
            "Pelvis": 1 - drop,
            "Thigh.L": (drop - calf) * u,
            "Thigh.R": (drop - calf) * (1 - u),
            "Shin.L": calf * u,
            "Shin.R": calf * (1 - u),
        }

    facing(a, "Eight gore skirt", q, fabric, hanging, 1, 1.412, sim=True, parts=8)
    for j in [-0.612, 0.612, 2.55, -2.55, pi]:
        seam = q[:, int(round((j + pi) * 72 / pi)) % 144]
        piping(a, "French seam", seam, 0.568 if j != pi else 0.768, thread, hanging)
    edge = q[-1]
    piping(a, "Turned hem", np.vstack((edge, edge[:1])), 0.931, fabric, hanging, axis=(0, 0, 1))
    belt(a, fabric)


def leg_weights(a, q):
    x, _, z = q.reshape(-1, 3).T
    c = a.block
    leg = smooth((z - c.hip[2] + 68.0) / 131)
    knee = smooth((z - c.knee[2] + 78) / 149)
    ankle = 0.321 * smooth((z - c.ankle[2] + 37) / 68)
    cross = 12 + 24 * smooth((c.hip[2] + 48 - z) / 51)
    on_left = smooth((x + cross) / (2 * cross))
    on_left = on_left + (np.where(x > 0, 1, 0) - on_left) * smooth((z - c.hip[2] - 38) / 42)
    result = {"Pelvis": 1 - leg}
    for side_name, w in [(".L", on_left), (".R", 1 - on_left)]:
        result["Thigh" + side_name] = (leg - knee) * w
        result["Shin" + side_name] = (knee - ankle) * w
        result["Foot" + side_name] = ankle * w
    return result


def pants(a):
    c = a.block
    fabric = cloth("Flannel", TONES[a.who], "wool" if a.suit else "twill")
    seam = material("Pressed yarn", col(TONES[a.who]) * 0.82, 0.72, 0.116)
    rise, table = SEAMS[a.who]
    top, end = table[0][0], table[-1][0]
    y = np.unique(
        np.r_[np.linspace(top, end, 106), rise, np.linspace(rise - 37, rise + 24, 26), end - 1, end - 3]
    )
    v = y[:, None]
    w, i, f, b = sample(table, v)
    k = np.searchsorted(y, rise)

    # The interior edges are welded by index, from fly to saddle, the
    # inseam from saddle to cuff and outseam from waist to cuff.
    def cut(s, front):
        t = np.linspace(0, 1, 49)[None]
        theta = t * pi
        leg = smooth((v - rise + 63.0) / 84.0)
        leg = leg + (1 - leg) * smooth((v - rise + 31.0) / 31.0) * gauss(t, 0.367)
        opening = (1 - smooth((v - rise + 46) / 46)) * gauss(t, 0.34)
        mid = (f + b) * 0.5
        radius = (f - b) * 0.5
        x = w * np.sin(theta * 0.5) * (1 - leg) + leg * (
            i * weight((v - rise) / 25)
            + (w - i * weight((v - rise) / 25)) * (0.5 - 0.5 * np.cos(theta))
        )
        depth = np.cos(theta * 0.5) ** 0.871 * (1 - leg) + np.sin(theta) ** 0.877 * leg
        crease = gauss(t - 0.5, 0.036) * smooth((v - top - 9) / (rise - top + 29))
        wrinkle = (0.624 + 0.395 * np.sin(3.85 * theta + v * 0.02)) * gauss(v - c.knee[2] - 21, 47)
        falloff = gauss(v - end + 58, 39)
        if a.who == "Pony":
            falloff *= 0.23
            wrinkle *= 0.33
        phi = theta - (np.pi / 2)
        variation = 0.624 * np.cos(6 * theta + 0.894 * s + 0.007 * v) * np.sin(theta)
        wave = gauss(t - 0.523, 0.393)
        load = wave * (
            wrinkle * (2.12 * np.sin(0.161 * v + theta * 4 + s) + 0.667 * np.cos(0.276 * v - theta * 3))
        )
        load += (
            wave
            * falloff
            * (4.16 * np.sin(0.157 * v + 2.09 * theta + 2 * s) + 1.184 * np.cos(0.267 * v - theta * 2))
        )
        if a.host:
            load *= 1.812
        shape = (variation + load + 1.984 * crease) * np.sin(theta)
        d = mid + front * (radius * depth + shape)
        if a.host:
            cover = smooth((v - 475) / 56) * smooth((733 - v) / 91)
            d -= cover * (15.76 + 8.42 * gauss(v - 606, 61)) * smooth((d + 12) / 91)
            x *= 1.0 - 0.049 * cover
        x += np.sin(phi) * (shape + 0.721 * np.sin(0.13 * v + s) * falloff * 2 * np.sin(theta))
        hem = smooth((v - end + 75) / 71)
        z = v + hem * (
            1.36 * np.sin(theta * 2) * np.sin(4 * theta + 1.3 * s)
            + (0.63 if a.who == "Pony" else -5.1) * front * np.sin(theta)
        )
        z += gauss(t, 0.219) * gauss(v - rise, 27) * -9.0
        return vec(x * s, d, z)

    index = {}
    points = []
    faces = []
    cuts = []
    for s in [-1, 1]:
        for front in [1, -1]:
            q = cut(s, front)
            index_grid = np.empty(q.shape[:2], int)
            for row in range(len(y)):
                for j in range(q.shape[1]):
                    token = (row, s, front, j)
                    if j == 0:
                        token = (row, (0 if row <= k else s), (front if row < k else 0), j)
                    if j == q.shape[1] - 1:
                        token = (row, s, 0, j)
                    if token not in index:
                        index[token] = len(points)
                        points.append(q[row, j])
                    index_grid[row, j] = index[token]
            name = ("Front trouser" if front == 1 else "Back trouser") + side(s)
            a.pieces[name] = index_grid
            cuts.append(name)
            faces += index_grid.ravel()[grid(*q.shape[:2], loop=False, flip=s * front > 0)].tolist()

            def skin(q):
                return leg_weights(a, q)

            if front > 0:
                piping(a, "Outseam" + side(s), q[:, -1], 0.692, seam, skin, axis=(0, 1, 0))
                piping(a, "Iron crease" + side(s), q[round(0.593 * k) :, 24], 0.472, fabric, skin)
            if a.who == "Pony" and front < 0:
                r = np.searchsorted(y, 455)
                patch = q[r - 1 : r + 2, 6:25] + [0, -1.41, 0]
                facing(a, "Jetted back pocket", patch, fabric, skin, 1, 1.0, loop=False, flip=s < 0)
                piping(a, "Pocket welt", patch[0], 0.842, seam, skin)
    q = np.asarray(points)
    ob = a.mesh("Trouser fronts and backs | " + a.who, q, faces, fabric, sub=1)
    bind(ob, a.rig, leg_weights(a, q))
    thick(ob, a.scale * 1.28, -0.8)
    ob["rise"] = rise
    a.surfaces["Trousers"] = ob
    a.rise = k
    for name in cuts:
        p = q[a.pieces[name]]
        a.seams.append((name, ob, p, leg_weights(a, p), 1.28, 1, False))
    belt(a, fabric)


def dress_bottom(a):
    if a.who == "Bob":
        skirt(a)
    else:
        pants(a)
    from lasts import pair

    pair(a)
