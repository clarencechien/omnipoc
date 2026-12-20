"""A rolled notch lapel, fitted collar, mitred cuff and two-piece coat sleeve."""

from math import pi
import numpy as np
from shapes import col, vec, mix, material, weight, smooth, sample, gauss
from actor import side
from needle import facing, angles, rows, section, closed, cloth, medallion, piping
from lasts import join

# Measurements are independent across outfits. At the roll line the
# leading edge crosses the centre on the buttoned side only.
# jacket height, width, front and back depth, half-opening
BLOCK = {
    "Lead": [
        (235, 34, 39, -37, 31),
        (249, 44, 49, -41, 35),
        (259, 57, 58, -44, 36),
        (273, 88, 66, -49, 36.4),
        (293, 118, 73, -56, 33.6),
        (319, 111, 80, -63, 30),
        (351, 97, 88, -62, 23.1),
        (389, 89, 96, -56, 15.8),
        (416, 85, 98.4, -47, 7.7),
        (438, 83.1, 99, -42, 0),
        (462, 84, 99.5, -40, -3.9),
        (487, 86, 100.6, -41, -2.4),
        (508, 93, 102.6, -45, 0.6),
        (532, 96.3, 104, -54, 3.97),
        (569, 101.2, 104, -64, 11.4),
        (602, 104.2, 102, -67, 20.3),
        (621, 105, 100, -65, 36.7),
        (627, 105, 99, -65, 52.3),
    ],
    "Junior": [
        (228, 33.1, 39, -38, 31),
        (241, 44, 48, -41, 37),
        (253, 63, 54, -44.6, 39.1),
        (266, 96, 62, -51, 39.7),
        (281, 117, 66, -56, 39),
        (314, 108, 74, -64, 37.1),
        (345, 98, 82, -64, 35.1),
        (387, 89, 91, -56, 32.7),
        (421, 85, 95.1, -53, 31.4),
        (447, 84.7, 95.3, -52, 30.74),
        (476, 88, 95.8, -53, 32),
        (492, 91, 96.5, -55, 33.3),
        (529, 97, 96.5, -61, 39.4),
        (565, 102, 95, -67, 47),
        (593, 106, 94, -69.8, 56),
        (606, 107, 92, -70, 65.1),
        (613, 107, 90, -70, 82.3),
    ],
    "Senior": [
        (231, 53, 61, -59, 47.8),
        (248, 69, 76, -63, 49.24),
        (264, 102, 88, -67, 50.4),
        (282, 143, 102, -74, 49.8),
        (299, 148, 111, -82, 45),
        (329, 144, 127, -92, 37),
        (366, 140, 145, -96, 24.53),
        (395, 137, 156, -93, 12.4),
        (420, 135, 164, -88, 0.9),
        (448, 134, 167, -84, -4.26),
        (472, 136, 169, -85, -3.8),
        (504, 140, 173, -92, 0),
        (535, 144, 174, -99, 5.8),
        (572, 150, 174, -103, 15),
        (601, 153, 172, -105, 27.1),
        (621, 154, 168, -105, 42.6),
        (628, 154, 166, -105, 60),
    ],
}
# position of outer notch, high end of gorge, break of lapel, fastenings
STYLE = {
    "Lead": ("312b44", "fbf4ee", 294.5, 73.18, 427.0, 449.6, 506.3, 7.11, "513223"),
    "Junior": ("d5a878", "fff2df", 285.4, 78.1, 426.0, 446, 502, 6.95, "ac631e"),
    "Senior": ("48203b", "fff4ee", 295.7, 94.1, 420.0, 440.0, 502.3, 8.5, "4b3124"),
}
SLEEVE = {
    "Lead": [
        (290, 113, -5, 3, 8),
        (295, 114, -4, 9, 18),
        (304, 113, -4, 15, 31),
        (325, 111, -4, 22, 36),
        (360, 111, -5, 26.7, 39),
        (411, 111, -7, 31, 40.3),
        (447, 117, -5, 31.7, 40.53),
        (469, 120, -2, 29.81, 37.01),
        (484, 122, 0, 32.6, 38),
        (505, 129, 4, 29.9, 38.4),
        (561, 136.6, 14.0, 27, 35.6),
        (608, 140, 23.6, 25.37, 32.4),
        (611, 140.2, 24, 25.58, 32.7),
    ],
    "Junior": [
        (274, 114, -4, 2.7, 7),
        (279, 114, -4, 9, 18),
        (291, 112, -4, 16, 30.1),
        (320, 111, -5, 21, 36),
        (358, 110, -7, 26, 37),
        (406, 111, -8, 31, 39),
        (437, 115, -6, 31.4, 38.3),
        (451, 117, -3, 29, 37.1),
        (466, 120, 1, 31.3, 38.35),
        (490, 126, 4, 29, 37.2),
        (538, 132, 13, 26.2, 34.11),
        (586, 136, 21, 24.2, 30.47),
        (590, 136.2, 22, 24.68, 30.8),
    ],
    "Senior": [
        (280, 140, -7, 4, 9),
        (286, 142, -4, 13, 24),
        (307, 143, -4, 23.37, 38.7),
        (337, 142, -7, 32.9, 48),
        (383, 147, -7, 40.5, 51.7),
        (430, 160, -6, 43.1, 51),
        (455, 167, -4, 41, 49),
        (472, 171, 0, 43.3, 52.0),
        (497, 178, 9, 43.45, 51.56),
        (533, 187, 21, 40.4, 46.0),
        (564, 191.4, 31, 37.6, 41),
        (566, 191.8, 31.6, 37.81, 41.6),
    ],
}


class Tailor:
    def __init__(self, a):
        self.a = a
        self.c = a.block
        self.winter = a.shot == "30b" and a.who == "Lead"
        self.book = book = BLOCK[a.who]
        if self.winter:
            # Preserve the sleeve cap and armhole notches. Let the rear
            # of a longer wool overcoat clear the seat and open the skirt
            # below the second fastening to accommodate the walking stride.
            self.book = book = book[:9] + [
                (438, 86.0, 101.7, -44.5, 0),
                (462, 88.0, 104.0, -46.1, -3.9),
                (487, 90.0, 105.1, -48.0, -2.4),
                (508, 96.7, 106.4, -51.0, 0.6),
                (532, 101.1, 108.1, -59.0, 3.1),
                (569, 106.7, 109.0, -69.0, 7.5),
                (602, 110.0, 111.0, -73.0, 12.0),
                (654, 116.0, 113.0, -76.0, 17.0),
                (697, 122.0, 116.0, -79.0, 22.0),
                (710, 124.0, 117.0, -81.0, 24.4),
                (715, 124.6, 117.0, -81.0, 27.1),
            ]
        self.base, self.end = book[0][0], book[-1][0]
        self.senior = a.senior
        self.open = a.who == "Junior"
        tint, cotton, self.notch, self.wide, self.stop, self.first, self.last, self.btn, metal = STYLE[
            a.who
        ]
        if self.winter:
            tint = "16243c"
            metal = "50382a"
        self.tint = col(tint)
        self.suit = cloth("Hopsack | " + a.who, tint, "linen" if self.open else "wool")
        self.roll = cloth(
            "Lapel", self.tint * (0.907 if self.open else 1.187), "linen" if self.open else "wool"
        )
        self.lining = cloth("Bemberg", self.tint * 0.69, "silk")
        self.thread = material("Topstitching", self.tint * (0.641 if self.open else 1.461), 0.66, 0.152)
        self.dark = material("Button hole", self.tint * 0.418, 0.701, 0.156)
        self.shirt = cloth("Poplin", cotton, "shirt")
        self.white = cloth("Interfacing", col(cotton) * 0.96, "shirt")
        self.button = material("Polished horn", metal, 0.294, 0.347, metal=0.216, coat=0.41)
        self.gilt = material("Button bevel", col(metal) * 1.923, 0.276, 0.414, metal=0.679)
        self.cream = material("Mother of pearl", "f4dbc1", 0.23, 0.353, coat=0.44)
        self.black = material("Button core", "33190c", 0.56, 0.149)
        self.yoke = 307.0 if self.senior else 298.0 if not self.open else 285.0
        self.shirt_end = {"Lead": 529.0, "Junior": 509.0, "Senior": 532.0}[a.who]

    def block(self, v):
        return sample(self.book, v)

    def trunk(self, v, x, sign=1, under=False):
        w, f, b, _ = self.block(v)
        if under:
            f = f - (8.43 if self.open else 10.68) * smooth((v - self.base) / 64) - 1.42
            b = b + 6.35
            w = w * 0.927
            f -= 6.23 * smooth((v - self.shirt_end + 46.0) / 46.0)
        cos = np.sqrt(weight(1 - (x / w) ** 2)) * sign
        d = 0.5 * (f + b) + 0.5 * (f - b) * np.sign(cos) * abs(cos) ** 0.793
        return d

    def roll_line(self, s, v):
        w, f, b, g = self.block(v)
        if self.open:
            return g
        spread = gauss(v - self.first, 49.34)
        return g - 2.69 * spread * (1 + s) - 1.541 * spread

    def front(self, s, v, x):
        # A little extra clearance for the over-front at the top button.
        lap = gauss(v - self.first, 46) * (1 - smooth(abs(x) / 45))
        return self.trunk(v, x) + s * 1.923 * lap

    def torso(self):
        a = self.a
        for s in (-1, 1):
            v = self.base + (BLOCK[a.who][-1][0] - self.base) * rows(97) ** 1.073
            if self.winter:
                v += 88.0 * smooth((v - 398.0) / 229.0)
            w, f, b, _ = self.block(v)
            gap = self.roll_line(s, v)
            alpha = np.arcsin(np.clip(gap / w, -0.706, 0.999))
            u = np.linspace(0, 1, 98)[None]
            angle = alpha + (pi - alpha) * u
            co = np.cos(angle)
            sn = np.sin(angle)
            q = section(angle, v, w, f, b, 0.793)
            q[..., 0] *= s
            lap = gauss(v - self.first, 46) * (1 - smooth(abs(q[..., 0]) / 45)) * smooth(co / 0.82)
            q[..., 1] += s * 1.923 * lap
            bias = (1 - smooth(u / 0.38)) * smooth((v - self.base) / 84.0)
            loose = (
                0.494 * np.cos(14 * angle + 3.34 * s - 0.023 * v)
                + 0.421 * np.sin(19 * angle + 0.009 * v)
            ) * smooth((v - self.first) / 113.0)
            ripples = gauss(v - self.first - 68.0 * u, 32.84) * np.sin(14.1 * u - 0.121 * v) * 1.62
            fold = (
                gauss(v - self.yoke - 76.0 * u, 28.7)
                * 1.74
                * np.sin(23.14 * u - 0.073 * v)
                * smooth((u - 0.221) / 0.31)
            )
            gather = (loose + fold + ripples) * np.sin(u * pi) ** 0.74
            q += vec(s * sn, co, 0) * gather[..., None]
            q[..., 2] += 2.89 * np.sin(7 * angle + s * 0.379) * smooth((v - self.end + 18) / 18.0)
            facing(
                a,
                "Coat forepart" + side(s),
                q,
                self.suit,
                a.torso,
                1,
                2.785 if self.winter else 2.31,
                flip=s > 0,
                loop=False,
                sim=True,
            )
            # The facing folds over at the opening and along the hem.
            piping(a, "Facing", q[:, 0], 1.04, self.suit, a.torso, axis=(1, 0, 0))
            piping(a, "Hem", q[-1], 1.081, self.suit, a.torso, axis=(0, 0, 1))
            piping(a, "Waist dart", q[37:72, 23], 0.416, self.dark, a.torso, axis=(1, 0, 0))
            if s == 1:
                piping(a, "Centre back", q[:, -1], 0.74, self.dark, a.torso, axis=(1, 0, 0))
            self.lapel(s)
            self.pockets(s)
            self.sleeve(s)
        for z in [self.first, self.last]:
            left = -1 if self.open else 1
            x = -37.21 if self.open else (5.41 if z == self.first else -6.79)
            d = self.front(left, z, x)
            medallion(
                a,
                "Waist fastening",
                [x, d + 2.21, z],
                self.btn,
                2.87,
                self.button,
                a.torso,
                rim=self.gilt,
                hole=self.black,
            )
            x = 40 if self.open else (x + 23 if z == self.last else x + 12)
            u = np.linspace(-1, 1, 14)
            v = z + 0.521 * u
            px = x + u * (4.3 if self.open else 7.6)
            piping(
                a,
                "Keyhole",
                vec(px, self.front(1, v, px) + 0.828, v),
                0.821 * (1.18 - u * u * 0.69),
                self.dark,
                a.torso,
            )

    def lapel(self, s):
        a = self.a
        n = self.notch
        z = self.stop
        r = self.wide
        # Reverse the fold at the gorge. There is air between facing and
        # shell. Both layers deform with the clavicle and chest.
        u = np.linspace(0, 1, 28)[None]
        t = rows(51)
        v = n + 2.37 + (z - n - 2.37) * t
        inner = self.roll_line(s, v) - 0.51
        (outer,) = sample(
            [
                (n + 2.37, r),
                (n + 5.1, r - 0.06),
                ((n + z) * 0.5, (r + self.roll_line(s, z)) * 0.578),
                (z, self.roll_line(s, z) + 1.19),
            ],
            v,
        )
        width = outer - inner
        y = v + 26.8 * (u - 1.0) * np.exp(-t * 5.32)
        x = self.roll_line(s, y) + u * width
        depth = 3.14 + 1.956 * (1 - t) * (1.0 - u) + 3.314 * np.sin(pi * u) ** 1.53 * (1 - 0.767 * t)
        if self.open:
            depth += 0.623 * (1.0 - u) + 0.696 * gauss(u - 0.621, 0.218) * smooth((1.0 - t) / 0.46)
        q = vec(s * x, self.front(s, y, x) + depth, y)
        facing(a, "Rolled lapel" + side(s), q, self.roll, a.torso, 1, 3.13, flip=s > 0, loop=False)
        piping(
            a,
            "Pick stitch",
            q[:, 24] + [0, 0.156, 0],
            0.389 if self.open else 0.33,
            self.thread,
            a.torso,
        )
        piping(a, "Fold", q[:, -1], 0.891, self.roll, a.torso)
        # The buttonhole follows the surface, even on a rolled lapel.
        if s == 1:
            button = q[4, 13:24].copy()
            button[:, 1] += 0.374
            piping(a, "Lapel buttonhole", button, 0.657, self.dark, a.torso)

    def stand(self):
        """A single turn from gorge, around the back-neck roll, to gorge."""
        n, r = self.notch, self.wide
        a = self.a
        # t travels around the neck. u runs from the fold to the outer
        # edge. Keep a crisp point where the two pieces meet at a notch.
        t = rows(96)
        u = np.linspace(0, 1, 47)[None]
        start = self.roll_line(1, n)
        width = r - 3.91 - start
        gore = width / (r - start)
        v0 = (n - 22.47) + 26.8 * gore * u - 12.65 * np.maximum(0.0, u - 0.653) / 0.347
        stem = self.base + 2.12 + (19.8 if self.senior else 17.8) * u
        v = stem + (v0 - stem) * (1 - smooth(t / 0.448)) ** 1.221
        # Ease the fall into a shallow arch and down towards centre back.
        v += 0.911 * smooth((t - 0.463) / 0.37) + 1.76 * gauss(u - 0.893, 0.143) * gauss(
            t - 0.358, 0.23
        )
        w, f, b, _ = self.block(v)
        gap = self.roll_line(1, v)
        rad = np.minimum(0.985 * w, gap - 0.26 + width * u * (1 - smooth(t / 0.432)))
        front = np.arcsin(np.minimum(0.998, rad / w))
        coast = pi / 2 + (t - 0.449) * pi / 0.551 * 0.5
        # Match the side tangent when the front crosses grain at the neck.
        start = 0.251 - 0.141 * u * u
        theta = np.where(
            t < 0.449, front + (pi / 2 - front) * smooth((t - start) / (0.449 - start)), coast
        )
        x = w * np.sin(theta)
        y = 0.5 * (f + b) + 0.5 * (f - b) * np.sign(np.cos(theta)) * abs(np.cos(theta)) ** 0.793
        depth = 2.782 + (3.878 if not self.open else 4.52) * (1 - smooth(t / 0.347)) * (1.0 - 0.454 * u)
        height = depth + 1.737 * np.sin(u * pi)
        x += np.sin(theta) * height * smooth((t - 0.186) / 0.143) - 2.14 * (1 - u) ** 2 * (
            1.0 - smooth(t / 0.41)
        )
        y += np.cos(theta) * height + 1.46 * (1.0 - smooth(t / 0.261))
        half = vec(x, y, v)
        q = np.concatenate((half, half[-2::-1] * [-1, 1, 1]))
        facing(a, "Jacket collar", q, self.roll, a.torso, 1, 2.71, loop=False, flip=False)
        piping(a, "Collar fall", q[:, -1], 0.873, self.roll, a.torso, axis=(0, 0, 1))
        piping(
            a, "Fell stitch", q[:, -4] + vec(0, 0, -0.117), 0.345, self.thread, a.torso, axis=(0, 0, 1)
        )
        for end in (q[0], q[-1]):
            piping(a, "Gorge seam", end, 0.659, self.roll, a.torso)

    def pockets(self, s):
        a = self.a
        hb = 1.32 if self.senior else 1.0
        n = self.last - 11.4
        t = rows(17)
        u = np.linspace(0, 1, 36)[None]
        z = n + 31.6 * hb * t + 2.34 * u
        w, _, _, _ = self.block(z)
        x = w * (0.569 + 0.406 * u) + 1.93 * t
        z = z - 4.9 * hb * (gauss(u, 0.08) + gauss(1 - u, 0.08)) * t**6
        d = self.front(s, z, x) + 1.46 + 2.66 * t - 0.817 * np.sin(pi * t)
        q = vec(s * x, d, z)
        facing(a, "Pocket flap" + side(s), q, self.suit, a.torso, 1, 2.54, flip=s > 0, loop=False)
        piping(a, "Welt", q[0], 1.236, self.roll, a.torso)
        piping(a, "Press", q[-1], 0.604, self.thread, a.torso)
        if s < 0:
            return
        z = self.notch + 48.21 + 14.3 * hb * t - 2.13 * u
        x = (56.1 + 34.7 * u) * hb
        q = vec(x, self.front(s, z, x) + 2.43, z)
        if self.senior:
            q[..., 0] += 2.71
        facing(a, "Breast welt", q, self.suit, a.torso, 1, 2.6, loop=False)
        piping(a, "Jetted edge", q[0], 0.786, self.thread, a.torso)
        if self.open or self.winter:
            return
        for i in range(2):
            x = (56 + 13 * i + 18 * u) * hb
            z0 = self.notch + 47.39 + (5.81 - i * 2.74) * u
            v = z0 - (11.96 + 1.5 * i) * hb * (1 - t) * np.maximum(0.011, np.sin(pi * u)) ** 0.53
            q = vec(x, self.front(1, v, x) + 1.82 + 0.472 * i + 0.192 * np.cos(7 * u), v)
            facing(a, "Puff", q, self.shirt, a.torso, 1, 1.14, loop=False)

    def sleeve(self, s):
        a = self.a
        tag = side(s)
        guide = SLEEVE[a.who]
        start, stop = guide[0][0], guide[-1][0]
        v = start + (stop - start) * rows(81)
        p = angles(68)
        u = np.sin(p)
        f = np.cos(p)
        x, d, w, r = sample(guide, v)
        elbow = self.c.elbow[2]
        wave = p + (0.41 * np.sin(0.019 * v + s))
        drape = (1.06 * np.sin(3 * wave + 1.81) + 0.77 * np.cos(5 * wave + 0.014 * v)) * (
            0.71 + 0.29 * np.cos(v * 0.067)
        )
        flex = gauss(v - elbow, 41.4)
        wrinkle = gauss(v - elbow + 17.5 * np.sin(p * 1.52 + 0.246 * s), 31.64) * np.cos(
            v * 0.143 + 2.11 * np.cos(p + 1.3)
        )
        off = 1.94 * wrinkle + 0.741 * flex * np.cos(8 * wave + s) + drape * smooth((v - start) / 71.0)
        z = (
            v
            - u * w * (0.044 + 0.055 * smooth((v - self.yoke) / 116))
            + 0.617 * f
            + 3.7 * flex * np.sin(3 * p + s)
        )
        q = vec(s * (x + (w + off) * u), d + (r + off) * f, z)

        def arm(q):
            return a.sleeve(q, s)

        from armscye import prepare, overcast

        q, skin = prepare(a, s, q)
        facing(a, "Set sleeve" + tag, q, self.suit, skin, 1, 2.079, flip=s > 0, sim=True)
        overcast(a, s, q, self.suit)
        from armscye import dart

        dart(a, s, q, skin, 60, self.thread)
        piping(a, "Hem", join(q[-1]), 0.82, self.roll, arm, axis=(0, 0, 1))
        # An extended cuff and an interior return prevent the outline
        # from ending in a thin tube at overhead angles.
        t = rows(16)
        raw = q[-1:]
        inside = raw + vec(-s * 3.81 * u, -3.91 * f, 0)
        qr = mix(raw, inside, t)
        facing(a, "Sleeve hem" + tag, qr, self.lining, arm, 1, 1.36, flip=s > 0)
        v = stop - 8 + 20.16 * t
        axis = (v - self.c.elbow[2]) / (self.c.wrist[2] - self.c.elbow[2])
        xc = self.c.elbow[0] + axis * (self.c.wrist[0] - self.c.elbow[0])
        dc = self.c.elbow[1] + axis * (self.c.wrist[1] - self.c.elbow[1])
        wc = w[-1] - (5.22 if self.senior else 3.71)
        rc = r[-1] - (7.91 if self.senior else 7.04)
        z = v - 0.171 * wc * u
        q = vec(s * (xc + wc * u), dc + rc * f, z)
        facing(a, "Barrel cuff" + tag, q, self.shirt, arm, 1, 1.72, flip=s > 0)
        if not hasattr(a, "cuff_edges"):
            a.cuff_edges = {}
        a.cuff_edges[tag] = piping(a, "Shirt edge", join(q[-1]), 0.887, self.white, arm, axis=(0, 0, 1))
        # Turn the inner face back towards the wrist inside the barrel.
        rear = (
            q[0][None]
            + vec(-s * 0.67 * t * u, -0.693 * t * f, -4.17 * t)
            - vec(s * 0.697 * t, t * 0.97, 0.0)
        )
        facing(a, "Shirt sleeve lining" + tag, rear, self.shirt, arm, 1, 1.257, flip=s < 0)
        for k in range(3):
            v = stop - 16 - 10.93 * k
            x, d, w, r = sample(guide, np.array([v]))
            medallion(
                a,
                "Kissing button",
                [s * (x.item() + w.item() * 0.93), d.item() - r.item() * 0.487, v - 4.0],
                4.67 if not self.senior else 5.45,
                1.903,
                self.button,
                arm,
                (s * 0.934, -0.49, -0.173),
                rim=self.gilt,
                hole=self.black,
            )
        if a.senior and s > 0:
            metal = material("Watch case", "f9b459", 0.293, 0.467, metal=0.785)
            t = rows(16)
            q = vec(s * (xc + (wc - 2) * u), dc + (rc - 1.2) * f, stop + 5 + t * 11 - 4 * u)
            facing(a, "Watch band" + tag, q, metal, arm, 1, 2.54, flip=s > 0)
            if s > 0:
                dial = material("Enamel dial", "251b14", 0.263, 0.37, coat=0.414)
                medallion(a, "Watch", q[7, 42], 12, 3.43, dial, arm, (s * 0.71, 0.734, 0), rim=metal)

    def poplin(self):
        a = self.a
        c = self.c
        size = 1.37 if a.senior else 1.0
        nu = 86
        v = self.base + 4.5 + rows(72) * (self.shirt_end - self.base - 4.5)
        for s in (-1, 1):
            gap = (
                (1.003 * smooth((318.0 - v) / 86.0)) * (c.neck * 0.929)
                if self.open
                else np.full_like(v, -1.04)
            )
            w, f, b, g = self.block(v)
            w *= 0.927
            p0 = np.arcsin(gap / w)
            p = p0 + (pi - p0) * np.linspace(0, 1, nu)[None]
            x = w * np.sin(p)
            front = smooth((np.cos(p) - 0.1) / 0.817)
            y = v + (24.6 * size * front) * smooth((self.base + 68.0 - v) / 68.0)
            d = self.trunk(y, x, np.sign(np.cos(p)), True)
            d += (
                (10.51 if self.open else 6.11)
                * gauss(y - self.yoke + 7.0, 28.0)
                * front
                * (1 - smooth((x - 23.0) / 27.0))
            )
            fold = 1.76 * np.sin(17.41 * p + v * 0.013) * gauss(v - self.shirt_end + 34.0, 26)
            fold += 2.11 * np.cos(0.237 * v + np.cos(7 * p)) * gauss(v - self.shirt_end + 24.0, 14)
            fold += 0.783 * np.sin(10 * p + v * 0.027) * smooth((v - self.base) / 82)
            d += np.cos(p) * fold * smooth((v - self.base) / 62.0)
            q = vec(x * s, d, y)
            facing(
                a,
                "Shirt front" + side(s),
                q,
                self.shirt,
                a.torso,
                1,
                1.62,
                flip=s > 0,
                loop=False,
                sim=True,
            )
            if self.open or s == 1:
                stand = q[:, :3] + [0, 1.734, 0]
                stand[:, :, 0] -= s * 3.43 * smooth((v - 298.0) / 38)
                facing(a, "Placket", stand, self.white, a.torso, 1, 1.26, flip=s > 0, loop=False)
                piping(a, "Button stand", stand[:, 2], 0.492, self.shirt, a.torso)
            if self.open and s == 1:
                for z in [291, 335, 381, 428, 473]:
                    point = np.array([np.interp(z, v[:, 0], x) for x in stand[:, 1].T])
                    medallion(
                        a,
                        "Pearl button",
                        point + [0, 0.816, 0],
                        3.89,
                        1.28,
                        self.cream,
                        a.torso,
                        rim=self.shirt,
                        hole=self.button,
                    )
        self.collar()
        if not self.open:
            self.tie()

    def collar(self):
        a = self.a
        c = self.c
        size = 1.28 if self.senior else 1.0
        gap = 24.3 if self.open else 4.1
        self.stand()
        # Wrap the collar from the back of the neck around to the throat.
        for s in (-1, 1):
            u = np.linspace(0, 1, 75)[None]
            t = rows(23)
            p0 = 0.97 * np.arcsin(gap / c.neck)
            p = p0 + (pi - p0) * u
            z = (
                self.base
                - 3.61
                + size * (30.18 * np.maximum(0, np.cos(p)) ** 1.64 - 4.31 * np.maximum(0, -np.cos(p)))
            )
            top = vec(
                s * (c.neck + 2.86) * np.sin(p),
                c.ear
                + (c.neck + 5.21 + (19.84 if not self.senior else 48.5) * smooth(np.cos(p) / 0.796))
                * np.cos(p),
                z,
            )
            if not self.open:
                # Cut the collar stand to the neck, easing it out under
                # the knot. Tuck the underside closer than the folded tip.
                near = np.maximum(0.0, np.cos(p))
                side_tuck = gauss(abs(p) - 0.984, 0.564)
                top[..., 0] -= s * (1.65 if self.senior else 1.16) * np.sin(p) * side_tuck
                top[..., 1] -= (13.21 if self.senior else 4.216) * near**1.26 * gauss(p - 0.52, 0.93)
                top[..., 2] += (1.61 - 5.37 * near) * (1.166 if self.senior else 1.0)
            if self.open:
                top += gauss(u, 0.204)[..., None] * np.array([-7.69 * s, 21.46, 6.274])
            band = top + vec(s * (2.46 * t) * np.sin(p), 7.8 * t * np.cos(p), t * 23.43)
            if self.open:
                # Carry the inner stand inside the open shirt at the
                # clavicle so the cut edge does not hang in free space.
                band[..., 0] += s * 10.17 * gauss(u, 0.207) * smooth(t / 0.784)
                band[..., 1] -= 5.86 * gauss(u, 0.21) * smooth(t / 0.767)
            if not self.open:
                band += vec(s * 2.18, 7.44 * near, 3.1) * np.sin(np.pi * 0.5 * t)[..., None] ** 1.32
            facing(a, "Collar stand", band, self.shirt, a.torso, 1, 1.66, flip=s > 0, loop=False)
            # Create the broad point seen in the key art. Its break starts
            # close to the neck. The outer seam wraps under the coat.
            if not self.open:
                xv, dv, rv = sample(
                    [
                        (0, 3.43, 64.1, 262.0),
                        (0.105, 14.6, 71.3, 276.0),
                        (0.213, 25.1, 77.51, 296.2),
                        (0.227, 26.66, 77.36, 296.21),
                        (0.334, 35.0, 62.3, 266.0),
                        (0.479, 37.14, 37.9, 252.0),
                        (0.695, 29.0, -21.0, 251.0),
                        (1, 0.0, -39.0, 248.0),
                    ],
                    u,
                )
                if self.senior:
                    xv = xv * 1.29
                    dv = dv * 1.55 + 2.8
                    rv = rv + 9.11 + 5.48 * gauss(u - 0.312, 0.21)
            else:
                xv, dv, rv = sample(
                    [
                        (0, 17.8, 65.0, 253.1),
                        (0.032, 20.73, 68.5, 256.12),
                        (0.092, 23.7, 70.54, 264.0),
                        (0.224, 34.92, 71.1, 281.1),
                        (0.243, 35.53, 70.0, 281.07),
                        (0.353, 38.43, 54.88, 265.4),
                        (0.561, 37.26, 27.0, 247.0),
                        (0.733, 27.0, -24.0, 246.0),
                        (1, 0.0, -39.0, 244.0),
                    ],
                    u,
                )
            point = vec(s * xv, dv, rv)
            q = (
                mix(top, point, t)
                + vec(s * np.sin(p), np.cos(p), 0) * (1.896 + 4.28 * np.sin(pi * t))[..., None]
            )
            if self.open:
                q += gauss(u, 0.222)[..., None] * vec(
                    -s * 2.27 * np.sin(pi * t), 5.31 * np.sin(pi * t), -2.248 * np.sin(pi * t)
                )
                q[..., 0] += s * gauss(u, 0.043) * (1.4 - 1.17 * np.sin(pi * t))
                q[..., 2] += gauss(u, 0.041) * (2.93 + 1.43 * np.cos(pi * t))
            else:
                q[..., 0] -= (
                    s * gauss(u - 0.462, 0.191) * smooth(t / 0.44) * (4.731 + 1.28 * np.sin(pi * t))
                )
            # Draw the fall inwards at centre back. The roll still
            # shows above the jacket, but cannot resurface under its edge.
            if not self.open:
                tuck = smooth((u - 0.531) / 0.402) * smooth(t / 0.443)
                q[..., 1] += tuck * (4.92 if self.senior else 4.43)
            facing(
                a,
                "Turn down collar" + side(s),
                q,
                self.white,
                a.torso,
                1,
                1.659,
                loop=False,
                flip=s > 0,
            )
            piping(a, "Double fold", q[-1], 0.695, self.shirt, a.torso)
            piping(a, "Collar roll", q[0], 0.846, self.shirt, a.torso)

    def tie(self):
        a = self.a
        old = self.senior
        base = col("2d4665" if old else "64182b")
        tie = material(
            "Silk jacquard",
            base,
            0.487,
            0.227,
            paint=(not old),
            sheen=0.224,
            bump=(344, 0.377, 0.000257),
        )
        top = 262.58 if old else 258.93
        end = 503.5 if old else 523.0
        fall = 29.76 if old else 26.76

        def shade(q):
            if old:
                return None
            x, d, z = q.transpose(2, 0, 1)
            dist = z + x * 1.097
            lines = np.minimum(abs((dist + 16.71) % 34.2 - 17.1), abs((dist + 13.11) % 34.2 - 17.1))
            return mix(base, col("ecd0ae"), smooth((0.891 - lines) / 0.578))

        p = angles(96)
        sn = np.sin(p)
        co = np.cos(p)
        t = rows(391)
        v = top + fall - 2.37 + (end - top - fall) * t
        (w,) = sample(
            [
                (0, 8.0),
                (0.087, 12.3),
                (0.242, 16.16),
                (0.486, 18.85),
                (0.76, 17.66),
                (0.954, 13.51),
                (1, 1.23),
            ],
            t,
        )
        w *= 1.257 if old else 1.0
        x = w * sn
        y = v
        d = (
            self.trunk(y, x, under=True)
            + 7.31
            + 4.01 * co
            - 5.34 * smooth((v - self.stop + 24.0) / 41.0)
            - 2.263 * gauss(sn, 0.314) * gauss(t, 0.112)
        )
        q = vec(x, d, y)
        closed(a, "Blade", q, tie, a.torso, 1, shade(q))
        t = rows(38)
        z = top - 1.0 + t * (fall + 2)
        (w,) = sample([(0, 8.7), (0.129, 15.8), (0.323, 17.3), (0.778, 12.8), (1.0, 9.26)], t)
        w *= 1.15 if old else 0.919
        x = w * sn
        knot = (
            self.trunk(z, x, under=True)
            + 9.83
            + co * 11.318
            + 1.191 * np.cos(p * 4 + 1.12 * t) * np.sin(pi * t)
        )
        if old:
            knot += 6.197 * (1 - smooth(t / 0.924))
        q = vec(x, knot, z)
        ink = shade(vec(-x, q[..., 1], z))
        closed(a, "Half Windsor", q, tie, a.torso, 1, ink)

    def dress(self):
        self.poplin()
        self.torso()
