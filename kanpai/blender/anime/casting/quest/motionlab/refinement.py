"""Third cast fitting. Shape the jaw and eyes before pose keys and hair binding."""

import numpy as np
from likeness import LikenessHead
from shapes import smooth, gauss, mix, col, vec

# Cheek / jaw / chin width multipliers, extra height, lower-face depth,
# nose scale, mouth height, mouth half span. Distances in head-space mm.
PROFILES = {
    "Lead": (0.931, 0.885, 0.907, 7.3, 3.2, 1.15, 0.8, 0.1),
    "Junior": (0.962, 0.953, 0.973, -4.2, 3.3, 1.13, -5.9, -1.8),
    "Senior": (0.966, 0.942, 0.971, 6.7, -5.5, 1.19, 0.5, 1.8),
    "Host": (1.025, 1.013, 1.008, 4.2, -4.2, 1.27, 2.2, -0.9),
    "Bob": (1.013, 1.006, 0.953, -2.3, -1.3, 1.06, 1.8, 1.3),
    "Pony": (1.009, 1.015, 0.993, 2.1, -2.8, 1.12, 1.6, 1.3),
}


class RefinedHead(LikenessHead):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        name = self.who
        _, _, _, height, reach, nose, level, span = PROFILES[name]
        skull = self.skull.copy()
        z = skull[:, 0].copy()
        skull[:, 0] += height * smooth((z - 59) / (z[-1] - 59))
        skull[:, 2] += reach * smooth((z - 65) / 51)
        self.skull = skull
        self.mentum = (self.mentum[0], self.mentum[1] + reach, *self.mentum[2:])
        self.nose *= nose
        self.Y += level
        self.M += span
        if self.girl:
            self.H -= 0.08 if self.bob else 0.13
            self.B += 1.26
            self.C -= 1.71 if self.bob else 1.29
            self.R -= 0.18
            self.dip -= 1.05
            self.lift -= 1.31
            self.fold *= 0.85
            self.corner -= 0.57
            self.depth *= 1.068
            self.roll *= 0.822
        else:
            self.R += {"Lead": -0.43, "Junior": 0.53, "Host": 0.5, "Senior": 0.34}[name]
            self.tip += {"Lead": 1.7, "Junior": -4.5, "Host": 0.7, "Senior": 1.35}[name]
            self.depth *= {"Lead": 0.94, "Junior": 1.064, "Host": 1.056, "Senior": 1.125}[name]
            self.corner += {"Lead": -1.4, "Junior": -0.4, "Host": 0.65, "Senior": 0.25}[name]
            if name == "Senior":
                self.C += 1.38
                self.A += 1.33
                self.H += 1.27
                self.eye_radius = self.A * 1.39
            if name == "Junior":
                self.C -= 1.3
                self.lift -= 0.4

    def section(self, r):
        w, f, b, d, cap = super().section(r)
        cheek, jaw, chin = PROFILES[self.who][:3]
        # Leave the orbits, hairline and hinge alone. Use continuous
        # tangents between the three silhouette measurements.
        k = 1 + (cheek - 1) * smooth((r - 15) / 38)
        k += (jaw - cheek) * smooth((r - 53) / 37)
        k += (chin - jaw) * smooth((r - 90) / 31)
        return w * k, f, b, d, cap

    def bulge(self, x, r):
        d = super().bulge(x, r)
        u = abs(x)
        if self.girl:
            # Preserve cheek volume just behind the moving smile.
            d += gauss(u - 51, 23) * gauss(r - 45, 20) * 2.3
            d -= 1.75 * gauss(u, 35) * gauss(r - self.Y, 19)
            d += 1.7 * gauss(u - 9, 9) * gauss(r - self.tip - 2, 6)
        else:
            mass = {"Lead": -2.83, "Junior": 0.97, "Senior": -2.4, "Host": 4.2}[self.who]
            d += mass * gauss(u - 59, 28) * gauss(r - 61, 31)
            d += (
                (2.9 if self.who in ("Senior", "Host") else 1.3)
                * gauss(u, 20)
                * gauss(r - self.tip + 3, 10)
            )
        return d

    def skin_color(self, x, r, c=1):
        tone = super().skin_color(x, r, c)
        blush = gauss(abs(x) - 55, 31) * gauss(r - 40, 24) * smooth(c / 0.72)
        tone = mix(tone, col("ffae72"), blush * (0.24 if self.girl else 0.20))
        return tone * np.array([1.0, 0.989, 0.917] if self.girl else [1.04, 1.013, 0.912])

    def arc(self, c, t, blink=0, cheek=0, side=0):
        u, v = super().arc(c, t, blink, cheek, side)
        if self.girl:
            # Keep a rounded lower lid in the listening pose. The outer
            # lash line sweeps into the closed arc without separating it.
            v += (
                (1 - blink) * np.where(t < 0, -1.35 * c, 0.28 * (1 - c * c) - 1.99 * cheek) * abs(t)
            )
            v += blink * cheek * (2.3 * abs(c) ** 2 - 2.17 * gauss(c - 0.13, 0.65) - 1.54 * c)
            u += 1.2 * blink * cheek * c
        elif self.who == "Senior":
            v += blink * cheek * 1.75 * abs(c)
        return u, v

    def lips(self, outer, **pose):
        xyz, rgb = super().lips(outer, **pose)
        x, _, z = outer.T
        t = np.arctan2((z - self.Y) / 29, x / (self.M + 12))
        a, b = np.cos(t), np.sin(t)
        opened = pose.get("jaw", 0)
        smile = pose.get("smile", 0)
        w = smooth((np.arange(len(xyz)) - 3) / 11)[:, None]
        if self.girl:
            # Flatten the closed seam, then let the bottom lip swing down
            # in a U. The commissures follow the apple of each cheek.
            xyz[:, :, 2] += w * (
                (1 - opened) * (1.07 * a * a - 0.58)
                + opened * (1.32 * abs(a) ** 3 - 0.25 * b * b * (b < 0))
            )
            xyz[:, :, 1] -= w * (0.73 + 2.57 * abs(a) ** 2) * (0.33 + 0.67 * smile)
            xyz[:, :, 0] -= w * a * (1.98 * opened)
            rgb[13:17] = mix(rgb[13:17], col("993417"), 0.61 * gauss(abs(a) - 0.93, 0.143))
            rgb[10:16] = mix(
                rgb[10:16], col("f48c56"), 0.21 * gauss(np.arange(10, 16)[:, None] - 13, 2.5)
            )
        elif self.who in ("Host", "Junior", "Senior"):
            # Ease the upper lip over the incisor edge at the laugh peak.
            cover = {"Host": 1.75, "Junior": 2.05, "Senior": 1.23}[self.who]
            xyz[:, :, 2] += w * opened * cover * np.maximum(0, -b) ** 1.63
        elif self.who == "Lead":
            xyz[:, :, 2] += w * (2.35 * abs(a) ** 2 - 0.4) * (1 - opened)
        return xyz, rgb

    def panel(self, name, p, *args, **kwargs):
        # The bob has a continuous dark inner layer. Keep it behind the
        # outer locks as the nape narrows, with a soft return at the ends.
        if name == "Turned-under bob":
            x, d, z = np.moveaxis(p, -1, 0)
            neck = smooth((z + 125) / 120)
            ends = smooth((z - 34) / 84)
            p = vec(
                x * (1 - 0.117 * neck - 0.044 * ends),
                d + smooth((-d - 41) / 114) * neck * (28 + 15 * ends),
                z - (26 + 3 * np.cos(0.055 * x)) * ends,
            )
        return super().panel(name, p, *args, **kwargs)

    def parting(self, g):
        super().parting(g)
        if not self.bob:
            return
        # Little curls return towards the nape between the dark inner layer
        # and the swept outer row. Vary their length around the perimeter.
        for side in (-1, 1):
            for j in range(14):
                a = 0.06 + j * 0.112
                k = np.sin(3.84 * j + side * 0.6)
                points = []
                for t, w, z, radius in (
                    (0, 3, -74, 112),
                    (0.27, 7, -4, 139),
                    (0.58, 9, 58, 146),
                    (0.78, 6.7, 97, 127),
                    (0.91, 4, 116, 101),
                    (1, 0.1, 108, 76),
                ):
                    theta = a + 0.19 * np.sin(t * 4.8 + 0.2 * j) + 0.24 * t
                    x = side * (radius + k * 6) * np.cos(theta)
                    d = -59 - (radius * 0.79 + k * 6) * np.sin(theta) - 8 * t
                    points.append((x, d, z + (12 * k - 4) * t * t, w * (0.89 + 0.16 * k)))
                g.lock(
                    points,
                    0.43,
                    (side * np.cos(a), -np.sin(a), 0),
                    tone=0.63 + 0.19 * k,
                    fine=0.91,
                    fuzz=0.79,
                )

    def comb_locks(self, groom):
        super().comb_locks(groom)
        if not self.girl:
            return
        tag = groom.tag
        groups = []
        for i, (q, rgb, uv) in enumerate(groom.shells):
            center = q.mean(axis=1)
            x, d, z = center.T
            t = np.linspace(0, 1, len(x))
            free = smooth(t / 0.21)
            side = smooth((abs(x) - 66) / 60)
            back = smooth((-d - 48) / 118)
            wave = np.sin(i * 2.4 + t * 5.1)
            if tag == "High pony":
                # Keep the tie intact. Stagger the waves across the locks
                # and narrow their envelope, not just the individual ends.
                gate = smooth((z + 113) / 123)
                fall = smooth((z + 13) / 209)
                dx = (-0.158 * (x + 81) + 10.6 * wave) * gate
                dy = (0.205 * (-192 - d) + 16 * np.sin(3.9 * i + z / 45)) * gate
                dz = (14 * wave - 14) * fall
                thin = 0.18 + 0.11 * fall
            elif tag.startswith("Tendril"):
                thin = 0.16
                dx = dy = dz = 0 * x
            else:
                outer = smooth((z + 114) / 118)
                hem = smooth((z - 32) / 79)
                if self.bob:
                    dx = -np.sign(x) * side * outer * (6.5 + 3.3 * hem - 1.8 * wave)
                    dy = back * outer * (15.7 + 13 * hem) + 2.65 * wave * side
                    dz = -(5.1 + 6.7 * back - 5.8 * wave) * hem
                else:
                    dx = -np.sign(x) * side * (5.3 - 1.83 * wave)
                    dy = back * outer * 9.9 + side * wave * 2.4
                    dz = side * (3.1 * wave + 3.6)
                thin = 0.12 + 0.17 * side + 0.083 * back
                if tag in ("Face framing", "Fringe ends"):
                    thin = 0.23
                if tag == "Coiffure":
                    thin *= 0.82
            scale = 1 - thin * free
            delta = free[:, None] * vec(dx, dy, dz)
            q[:] = center[:, None] + delta[:, None] + (q - center[:, None]) * scale[:, None, None]
            groups.append((center, delta, scale))
            rgb *= np.array([1.11, 1.065, 1.01])
        for (lines, radii), ids in zip(groom.strands, groom.lock_index):
            for j, i in enumerate(ids):
                center, delta, scale = groups[i]
                lines[j] = center + delta + (lines[j] - center) * scale[:, None]
                radii[j] *= 0.89
