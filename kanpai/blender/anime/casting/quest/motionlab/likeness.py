"""Second portrait sculpt. Edit the rest cage before baking any expression keys."""

import numpy as np
from portrait import PortraitHead
from shapes import vec, gauss, smooth, mix, col

# Half-width corrections at the cheek, jaw and chin, then chin radius,
# displacement of the chin in profile and vertical length in head-space mm.
OFFSETS = {
    "Bob": (0.2, -1.6, -2.6, 55, -3.1, -1.8),
    "Pony": (0.1, -0.9, -2.9, 57, -3.6, -2.6),
    "Lead": (-1.5, -4.9, -5.2, 57, -3.8, -3.4),
    "Junior": (1.8, -1.6, -4.3, 58, -1.4, -5.1),
    "Senior": (1.3, 0.9, -5.4, 119, 2.5, -2.2),
    "Host": (2.3, -1.5, -6.2, 81, -6.3, 4.8),
}


class LikenessHead(PortraitHead):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        name = self.who
        cheek, angle, chin, radius, reach, height = OFFSETS[name]
        rows = self.skull.copy()
        z = rows[:, 0].copy()
        edge = smooth((z - 21) / 27) * smooth((z[-1] - z) / 14)
        rows[:, 1] += edge * (
            cheek * gauss(z - 48, 24) + angle * gauss(z - 87, 22) + chin * gauss(z - 110, 19)
        )
        rows[:, 2] += reach * smooth((z - 74) / 51)
        rows[:, 0] += height * smooth((z - 69) / (z[-1] - 69))
        self.skull = rows
        self.mentum = (radius, self.mentum[1] + reach, *self.mentum[2:])
        if self.girl:
            self.tip -= 1.30
            self.nose *= 0.95
            self.lift += 2.9 if self.bob else 2.3
            self.R += 1.12 if self.bob else 1.1
            self.H += 2.7 if self.bob else 1.7
            self.B += 1.05
            self.C += 1.85 if self.bob else 1.96
            self.M += 2.16 if self.bob else 2.33
            self.corner += 1.42
            self.Y += 1.22
            self.roll *= 1.07
            self.depth *= 1.016
            self.fold *= 0.59
        else:
            # The graduate's cheeks are high. The two older faces have
            # different tapers even at their widest smile.
            self.M += {"Lead": -2.7, "Junior": 2, "Senior": 2.2, "Host": 1.0}[name]
            self.Y += {"Lead": -1.3, "Junior": -2.3, "Senior": -2.45, "Host": -2.4}[name]
            self.depth *= {"Lead": 0.98, "Junior": 1.055, "Senior": 1.03, "Host": 1.17}[name]
            self.roll *= 1.04
            self.corner -= 1.65 if name in ("Senior", "Host") else 0.93
            self.nose *= 0.91 if name == "Junior" else 0.96
            self.fold *= 0.67
            if name == "Senior":
                self.depth *= 1.09
                self.Y -= 1.6
                self.tip += 0.6
            if name == "Host":
                self.Y -= 1.4
                self.lift += 1.62
                self.depth *= 1.045
            self.R += 0.62 if name in ("Lead", "Host") else 0.3
            if name == "Junior":
                self.C -= 1.35
                self.lift += 1.63

    def section(self, r):
        w, f, b, gap, amount = super().section(r)
        # Blend the width guides through a single continuous arc. Its
        # tangent is horizontal at the chin and vertical at the cheek.
        z = self.skull[-1, 0]
        width, power = {
            "Lead": (89.0, 1.88),
            "Junior": (89.0, 1.73),
            "Host": (94.0, 1.99),
            "Senior": (99.0, 2.03),
            "Bob": (95.5, 1.58),
            "Pony": (94.0, 1.58),
        }[self.who]
        u = np.clip((r - 44) / (z - 44), 0, 1)
        target = width * np.sqrt(np.maximum(0, 1 - u**power))
        w = w + smooth((r - 43) / 39) * (0.32 if self.girl else 0.82) * (target - w)
        return w, f, b, gap, amount

    def surface(self):
        mesh, tint, faces, sockets, oral = super().surface()
        x, d, z = mesh.T
        # The mandibular angle runs upwards under the near ear in a
        # three-quarter view. Leave the lips, sockets and chin pole anchored.
        extent = {"Lead": 5.4, "Junior": 5.7, "Host": 6.5, "Senior": 4.8, "Bob": 5.8, "Pony": 7.3}[
            self.who
        ]
        side = smooth((91 - d) / 85) * smooth((z - 43) / 62) * smooth((self.skull[-1, 0] - z) / 23)
        side[oral] = 0
        mesh[:, 2] -= side * extent
        return mesh, tint, faces, sockets, oral

    def bulge(self, x, r):
        d = super().bulge(x, r)
        u = abs(x)
        # Remove the shelf below the nose and round the zygomatic plane.
        cheek = {"Lead": 1.0, "Junior": 2.25, "Host": 2.1, "Senior": 1.9, "Bob": 1.55, "Pony": 1.9}[
            self.who
        ]
        d += cheek * gauss(u - 55, 23) * gauss(r - 46, 18)
        if self.girl:
            d -= 3.05 * gauss(u, 19) * gauss(r - self.tip + 3, 16)
            d -= 1.46 * gauss(u, 46) * gauss(r - self.Y, 25)
        if self.who == "Host":
            d += 2.6 * gauss(u, 25) * gauss(r - self.tip, 15)
        return d

    def skin_color(self, x, r, c=1):
        rgb = super().skin_color(x, r, c)
        w = smooth(c / 0.6) * gauss(abs(x) - 56, 32) * gauss(r - 39, 24)
        rgb = mix(rgb, col("ff9063"), w * (0.49 if self.girl else 0.13))
        if not self.girl:
            light = gauss(x, 22) * gauss(r - self.tip - 5, 14) * smooth(c / 0.65)
            rgb = mix(rgb, col("ffc17f"), light * 0.34)
        return rgb

    def lips(self, outer, **pose):
        xyz, rgb = super().lips(outer, **pose)
        a, _, r = outer.T
        th = np.arctan2((r - self.Y) / 29, a / (self.M + 12))
        c, t = np.cos(th), np.sin(th)
        seal = smooth((np.arange(len(xyz)) - 4) / 11)[:, None]
        drop = pose.get("jaw", 0)
        if self.girl:
            # Keep the upper line of the open smile calm. Give the
            # lower lip a gently rounded sweep instead of a pointed V.
            xyz[:, :, 2] += seal * (
                0.85 * gauss(c, 0.53) * (1 - drop)
                + drop * (4.48 * abs(c) ** 3 + 1.37 * t**2 * (t > 0))
            )
            # Narrow only the closed lip. Roll the smile back into the
            # cheek as the mouth opens. Leave the inner cavity deep.
            xyz[:, :, 0] -= seal * c * (3.3 - 3.4 * drop)
            xyz[:, :, 1] -= seal * (1.09 + 1.78 * drop * abs(c) ** 2)
            rgb[12:17] = mix(rgb[12:17], col("a43515"), gauss(abs(c) - 0.92, 0.132) * 0.36)
            rgb[9:16] = mix(
                rgb[9:16], col("eb7950"), gauss(np.arange(9, 16)[:, None] - 13, 2.4) * 0.22
            )
        else:
            xyz[:, :, 2] += seal * (1.89 * drop * abs(c) ** 2)
        return xyz, rgb

    def arc(self, c, t, blink=0, cheek=0, side=0):
        u, v = super().arc(c, t, blink, cheek, side)
        if self.girl:
            # Draw out the outer canthus on a closed smile. The upper and
            # lower margins share the same displacement at the seam.
            u += blink * (1.56 * c + 2.12 * smooth(c))
            v += blink * cheek * (2.47 * gauss(c, 0.71) + 2.17 * c)
        return u, v

    def parting(self, g):
        # Fine, swept ends on the outside of the volume. Coordinates here
        # are in dressed head space. Keep roots underneath the crown.
        if self.bob:
            tracks = [
                [
                    (-28, 76, -165, 3),
                    (-24, 135, -150, 7),
                    (-19, 155, -107, 6),
                    (-15, 160, -72, 4),
                    (-8, 154, -47, 2),
                    (8, 145, -32, 0.08),
                ],
                [
                    (-20, 85, -164, 4),
                    (-13, 131, -151, 8),
                    (-5, 156, -109, 7),
                    (4, 162, -73, 5),
                    (18, 153, -46, 3),
                    (38, 140, -32, 0.06),
                ],
                [
                    (-16, 89, -165, 4),
                    (-2, 138, -142, 8),
                    (14, 156, -96, 9),
                    (31, 159, -67, 6),
                    (46, 151, -53, 3),
                    (64, 138, -47, 0.09),
                ],
                [
                    (-34, 89, -160, 2),
                    (-42, 134, -135, 7),
                    (-54, 155, -96, 6),
                    (-72, 145, -67, 4),
                    (-88, 136, -55, 2),
                    (-111, 108, -47, 0.08),
                ],
            ]
        else:
            tracks = [
                [
                    (-14, 86, -166, 4),
                    (6, 142, -154, 8),
                    (15, 154, -120, 8),
                    (21, 162, -83, 6),
                    (30, 155, -55, 3),
                    (49, 137, -37, 0.1),
                ],
                [
                    (-9, 83, -161, 4),
                    (13, 134, -156, 8),
                    (28, 162, -116, 9),
                    (37, 164, -88, 6),
                    (52, 148, -57, 3),
                    (71, 130, -47, 0.09),
                ],
                [
                    (-18, 81, -161, 3),
                    (-41, 138, -148, 6),
                    (-55, 150, -119, 5),
                    (-68, 146, -95, 5),
                    (-91, 136, -72, 2),
                    (-111, 104, -49, 0.13),
                ],
            ]
        # An outer line of strands follows the cheek and curves back
        # underneath the bob. The tied style curves upwards at the temple.
        if self.bob:
            for sign in (-1, 1):
                for j in range(4):
                    k = 3.1 * j
                    path = [
                        (26, 88, -151, 4),
                        (59 + k, 137, -123, 3.8),
                        (93 + k, 133, -69, 4.2),
                        (123 + k, 107, -24, 3.4),
                        (151 + k, 61, 13, 2.9),
                        (156 + k, 32, 52, 2.2),
                        (138 + k, 16, 86, 1.5),
                        (102 + k, 5, 106, 0.09),
                    ]
                    tracks.append(
                        [
                            (sign * x, d - k * 1.3, z + 0.32 * k, w * (0.32 if j % 2 else 0.85))
                            for x, d, z, w in path
                        ]
                    )
        else:
            for j in range(3):
                path = [
                    (-14, 74, -167, 4),
                    (-34, 127, -147, 8),
                    (-61, 148, -108, 6),
                    (-94, 119, -72, 4),
                    (-117, 63, -64, 3),
                    (-121, 13, -78, 2),
                    (-114, -47, -100, 0.09),
                ]
                tracks.append(
                    [
                        (x - j * 3.7, d - 3 * j, z + j * 8.1, w * (1 if j == 0 else 0.45))
                        for x, d, z, w in path
                    ]
                )
        for i, track in enumerate(tracks):
            for j in (-1, 0, 1):
                path = [
                    (x + j * (1 + 0.83 * k), d + 1.52 * j, z - 1.67 * j, w * (0.19 if j else 1.0))
                    for k, (x, d, z, w) in enumerate(track)
                ]
                g.lock(path, 0.34, tone=0.63 + 0.11 * np.sin(2.6 * i + j), fine=1.52, fuzz=0.78)

    def dressed_contour(self, q, tag):
        if not self.girl or tag in ("High pony", "Fringe ends") or tag.startswith("Tendril"):
            return q
        x, d, z = q.T
        side = smooth((abs(x) - 85) / 60)
        if self.bob:
            # Pull the low corners back towards the nape and carry the
            # fringe away from the line of sight on the far side.
            lower = side * smooth((z - 13) / 109)
            x = x - np.sign(x) * 11 * lower
            z = z + 0.9 * side * gauss(z - 35, 55) - 1.7 * lower
            veil = gauss(x - 46, 44) * smooth((d - 88) / 52) * gauss(z + 56, 41)
            x = x + veil * 10
            z = z - 9.1 * veil
        else:
            z = z + 9 * side * gauss(z + 22, 56)
        return vec(x, d, z)

    def comb_locks(self, groom):
        if not self.girl:
            return
        tag = groom.tag
        fine = tag in (
            "Crown wisps",
            "Whorl",
            "Hairline veil",
            "Root feathering",
            "Parting",
            "Fringe ends",
        )
        tail = tag == "High pony"
        groups = []
        for i, (q, rgb, uv) in enumerate(groom.shells):
            center = q.mean(axis=1)
            x, d, z = center.T
            t = np.linspace(0, 1, len(center))
            fringe = smooth((d - 50) / 62) * gauss(z + 75, 67) * gauss(abs(x) - 33, 80)
            edge = smooth((abs(x) - 75) / 54) * gauss(z - 32, 94)
            free = smooth(t / 0.22)
            if tag == "Fringe ends":
                thin = 0.1
                shift = vec(0 * t, 0 * t, 0 * t)
            elif tail:
                thin = 0.15 + 0.11 * smooth((z - 12) / 147)
                swing = smooth((z + 103) / 111)
                along = (z + 14) / 36
                smooth_center = center.copy()
                for _ in range(12):
                    smooth_center[1:-1] = 0.25 * (
                        smooth_center[2:] + 2 * smooth_center[1:-1] + smooth_center[:-2]
                    )
                shift = (
                    smooth_center
                    - center
                    + vec(
                        (2 + 0.043 * (-80 - x) + 9 * np.sin(along + 0.74 * i)) * swing,
                        (8 + 0.124 * (-230 - d) + 9 * np.sin(along + 0.3 * i)) * swing,
                        -9 * free,
                    )
                )
            elif self.bob:
                thin = 0.045 + 0.33 * fringe + 0.075 * edge
                shift = vec(
                    (np.tanh((x + 9) / 25) * 7.5 - 1.9) * fringe - np.sign(x) * edge * 3.1,
                    -2.91 * fringe,
                    -8.9 * fringe + 5.0 * edge,
                )
            else:
                thin = 0.09 + 0.25 * fringe + 0.102 * edge
                shift = vec(
                    13.6 * fringe * np.tanh((x + 4) / 19) - np.sign(x) * 3.71 * edge,
                    -3.8 * fringe,
                    -7.4 * fringe - 4.6 * edge,
                )
            k = 1 - (0.11 if fine else thin) * free
            move = shift * (0.66 if fine else 1.0)
            groups.append((center, move, k))
            q[:] = center[:, None] + move[:, None] + (q - center[:, None]) * k[:, None, None]
            rgb *= np.array([1.14, 1.08, 0.94]) if self.bob else np.array([1.04, 1.09, 1.01])
        for (paths, radii), ids in zip(groom.strands, groom.lock_index):
            for j, i in enumerate(ids):
                center, delta, k = groups[i]
                paths[j] = center + delta + (paths[j] - center) * k[:, None]
                radii[j] *= 0.87
        shader = groom.color.node_tree.nodes["Principled BSDF"]
        shader.inputs["Roughness"].default_value = 0.425
        for node in groom.color.node_tree.nodes:
            if node.type == "BUMP":
                node.inputs["Strength"].default_value = 0.279
        shader.inputs["Emission Strength"].default_value = 0.15
