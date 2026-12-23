"""Head fitting for the CPU performance study. All corrections travel with the rig."""

import numpy as np
from shapes import col, gauss, mix, smooth, vec
from refinement import RefinedHead

# Iris scale, interocular half-spacing, tip and mouth row changes, jaw height
# change in the artist's coordinates, and smile aperture scale.
FIT = {
    "Lead": (0.916, 1.4, 1.45, 0.55, -2.2, 0.96),
    "Junior": (0.932, 1.53, 0.94, -0.14, 0.6, 0.967),
    "Senior": (0.96, 0.18, 1.13, 0.18, -0.7, 1.01),
    "Host": (0.916, 1.29, 3.48, 1.54, -0.25, 1.018),
    "Bob": (0.913, 2.3, 2.54, -3.15, -0.52, 0.953),
    "Pony": (0.921, 2.48, 2.62, -0.87, -0.1, 1.006),
}


class CharacterHead(RefinedHead):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        n = self.who
        iris, spacing, tip, mouth, height, opening = FIT[n]
        self.R *= iris
        self.C += spacing
        self.Y += mouth
        self.tip += tip
        self.depth *= opening
        r = self.skull.copy()
        r[:, 0] += height * smooth((r[:, 0] - 63) / (r[-1, 0] - 63))
        self.skull = r
        self.nose *= 1.006 if self.girl else 1.033
        self.lift -= 1.13 if self.girl else 0.1
        self.fold *= 0.6 if self.girl else 0.71
        if n == "Junior":
            self.M += 2.38
        if n == "Lead":
            self.M += 1.63
            self.corner += 0.77
        if self.girl:
            self.M += 2.42 if self.bob else 3.05
            self.dip -= 0.52
            self.H += 0.24
            self.roll *= 0.91
        shader = self.peach.node_tree.nodes["Principled BSDF"]
        shader.inputs["Subsurface Scale"].default_value = 0.00317
        self.glint.node_tree.nodes["Principled BSDF"].inputs[
            "Emission Strength"
        ].default_value = 3.15

    def section(self, r):
        w, f, b, d, k = super().section(r)
        edge = gauss(r - 87, 32) * smooth((r - 18) / 34)
        w *= (
            1
            + edge
            * dict(Lead=0.048, Junior=0.028, Senior=0.037, Host=0.026, Bob=0.031, Pony=0.023)[
                self.who
            ]
        )
        return w, f, b, d, k

    def bulge(self, x, r):
        u = abs(x)
        s = super().bulge(x, r)
        # Blend the nasolabial shelf into the upper lip and taper the
        # cheek around the smile. Leave the lip boundary and eyelids intact.
        s += gauss(u, 18) * gauss(r - self.tip - 2, 9) * 1.55
        s += gauss(u - 14, 9) * gauss(r - self.tip, 9) * 1.62
        s -= gauss(u - 52, 26) * gauss(r - 55, 27) * (3.15 if self.who == "Host" else 1.67)
        s += gauss(u - 40, 23) * gauss(r - self.Y + 1, 11) * 1.4
        return s

    def skin_color(self, x, r, c=1):
        rgb = super().skin_color(x, r, c)
        face = smooth(c / 0.71)
        if self.who == "Lead":
            warm = [1.02, 0.895, 0.667]
        else:
            warm = [1.07, 0.915, 0.644]
        rgb = rgb * warm
        # Keep a flushed cheek but carry warmth onto the underside of the chin.
        rgb = mix(rgb, col("ff9666"), 0.22 * face * gauss(abs(x) - 57, 30) * gauss(r - 41, 25))
        return rgb

    def eye(self, s):
        super().eye(s)
        tag = ".L" if s == 1 else ".R"
        iris = next(c for c in self.parent.children_recursive if c.name.startswith("Gaze" + tag))
        for f in iris.animation_data.drivers:
            if f.array_index == 2:
                f.driver.expression = f"look_x*.35-({s*.043})"
            elif f.array_index == 0:
                f.driver.expression = "-look_up*.255+.013"
        # Work on every key, including the closure/squeeze combinations.
        if self.girl:
            lashes = next(c for c in self.parent.children if c.name.startswith("Lash fan" + tag))
            for key in lashes.data.shape_keys.key_blocks:
                vs = np.empty(len(key.data) * 3, "f")
                key.data.foreach_get("co", vs)
                q = vs.reshape(-1, 7, 6, 3)
                root = q[:, :1].mean(axis=2, keepdims=True)
                scale = np.linspace(0.64, 1.025, len(q))[:, None, None, None]
                q[:] = root + (q - root) * scale
                key.data.foreach_set("co", vs)
                key.id_data.update_tag()

    def eyebrow(self, s):
        children = set(self.parent.children)
        super().eyebrow(s)
        brow, feathers = (
            sorted(set(self.parent.children) - children, key=lambda ob: ob.name)
            if self.detail
            else ((set(self.parent.children) - children).pop(), None)
        )
        # Deform brow body and individual brow hairs in the same coordinates.
        thin = 0.208 if self.girl else 0.095
        for i, key in enumerate(brow.data.shape_keys.key_blocks):
            vs = np.empty((len(key.data), 3), "f")
            key.data.foreach_get("co", vs.ravel())
            axis = (vs / self.axes).reshape(29, 10, 3).mean(1)
            for ob in (brow, feathers):
                if ob is None:
                    continue
                data = ob.data.shape_keys.key_blocks[i].data
                p = np.empty((len(data), 3), "f")
                data.foreach_get("co", p.ravel())
                x, d, z = (p / self.axes).T
                ref = np.interp(abs(x), abs(axis[:, 0]), axis[:, 2])
                dz = -thin * (z - ref) + (-0.3 if self.girl else -0.28) * gauss(abs(x) - 24, 21)
                dd = self.front(x, z + dz) - self.front(x, z)
                p += self.xyz(vec(0 * x, dd, dz))
                data.foreach_set("co", p.ravel())
                key.id_data.update_tag()

    def arc(self, c, t, blink=0, cheek=0, side=0):
        u, v = super().arc(c, t, blink, cheek, side)
        if not self.age:
            # Let the lower lid cradle the pupil instead of opening a white
            # margin at the bottom. Never move one lip of a closed eyelid alone.
            v -= (1 - blink) * np.maximum(t, 0) ** 1.19 * (0.47 + 1.49 * cheek)
        v += blink * cheek * (0.96 * abs(c) ** 1.63 - 1.14 * gauss(c, 0.64))
        return u, v

    def lips(self, outer, **pose):
        xyz, rgb = super().lips(outer, **pose)
        a, _, r = outer.T
        th = np.arctan2((r - self.Y) / 29, a / (self.M + 12))
        c, t = np.cos(th), np.sin(th)
        edge = smooth((np.arange(len(xyz)) - 4) / 10)[:, None]
        jaw = pose.get("jaw", 0)
        # Round the lower vermilion. Soften the central mouth line and
        # keep the two creases at the corners when the lips touch.
        xyz[:, :, 2] += edge * (
            (1 - jaw) * (0.97 - 1.75 * c * c) + jaw * (1.02 * abs(c) ** 4 - 0.71)
        )
        xyz[:, :, 1] -= edge * (1.33 + 1.78 * c * c)
        rgb[9:15] = mix(
            rgb[9:15],
            col("e57f48"),
            (0.28 if self.girl else 0.2) * gauss(np.arange(9, 15)[:, None] - 13, 2),
        )
        if self.girl:
            rgb[11:15] = mix(rgb[11:15], col("f07452"), 0.36 * gauss(c, 0.74))
        rgb[15:17] = mix(rgb[15:17], col("632011"), 0.57 * gauss(abs(c) - 0.935, 0.16))
        return xyz, rgb

    def oral(self):
        super().oral()
        ob = next(c for c in self.parent.children if c.name.startswith("Tongue"))
        # Rebase all shape keys to the *same* rounded tongue. The old base
        # carried a girls-only offset absent from Lower and Articulate.
        keys = ob.data.shape_keys.key_blocks
        for i, key in enumerate(keys):
            q = np.empty(len(key.data) * 3, "f")
            key.data.foreach_get("co", q)
            p = q.reshape(-1, 3)
            if self.girl and i == 0:
                p -= self.xyz([0, 1.36, -1.74])
            p[:, 0] *= 1.115
            p += self.xyz([0, -2.45, 3.93 if self.girl else 3.1])
            key.data.foreach_set("co", q)
        shader = ob.data.materials[0].node_tree.nodes["Principled BSDF"]
        shader.inputs["Base Color"].default_value = (*col("bf5443"), 1)
        shader.inputs["Emission Strength"].default_value = 0.195
        teeth = next(c for c in self.parent.children if c.name.startswith("Maxillary arcade"))
        teeth.data.materials[0].node_tree.nodes["Principled BSDF"].inputs[
            "Emission Strength"
        ].default_value = 0.774

    def panel(self, name, p, *args, **kwargs):
        if name == "Turned-under bob":
            x, d, z = np.moveaxis(p, -1, 0)
            fill = gauss(z - 21, 83) * smooth((abs(x) - 80) / 56)
            p = vec(x + fill * np.sign(x) * 15, d + fill * 13, z)
        return super().panel(name, p, *args, **kwargs)

    def comb_locks(self, g):
        super().comb_locks(g)
        # Use one deformation per traced lock, including its guide fibres.
        # Avoid sharpening the part or exposing the roots through the canopy.
        groups = []
        for i, (q, rgb, _) in enumerate(g.shells):
            center = q.mean(1)
            x, d, z = center.T
            t = np.linspace(0, 1, len(z))
            free = smooth(t / 0.29)
            wave = np.sin(i * 2.91 + t * 3.8)
            side = smooth((abs(x) - 68) / 65)
            front = smooth((d - 50) / 55)
            edge = side * gauss(z - 32, 88)
            tip = smooth((z - 47) / 67)
            if self.bob:
                # The cut is widest below the ears. Tuck the tips back
                # toward the nape and keep a dark mass behind the wisps.
                fill = (0.8 + 0.36 * wave) * edge
                mantle = smooth((x - 79) / 51) * smooth((z + 84) / 91)
                dx = np.sign(x) * fill * (12.9 - 18.5 * tip) - mantle * 6.8
                dy = 3.7 * fill + 11 * tip * side + 17 * mantle
                dz = (
                    -tip * side * (5.1 + wave * 6)
                    + front * gauss(x - 41, 44) * gauss(z + 62, 18) * 7
                )
                width = 1 + 0.15 * edge + 0.10 * mantle
                rgb *= [0.69, 0.71, 0.86]
            elif self.girl:
                fringe = gauss(x - 37, 34) * gauss(z + 75, 57) * front
                dx = -fringe * 16 + side * (3 + 3 * wave)
                dy = fringe * 8.3
                dz = fringe * 16 + (z + 71) * 0.039
                width = 1 - 0.08 * front
                rgb *= [0.65, 0.75, 0.87]
            else:
                fringe = gauss(x - 45, 40) * gauss(z + 49, 58) * front
                if self.who == "Junior":
                    dx, dy, dz = -7 * fringe, 3.1 * fringe, -3 * fringe
                elif self.who == "Lead":
                    dx, dy, dz = 5 * wave * edge, 2 * side, 6 * side * wave
                else:
                    dx, dy, dz = 0 * x, 0 * x, 3 * wave * side
                rgb *= [0.70, 0.73, 0.84] if not self.age else [0.69, 0.68, 0.78]
                width = 1 - 0.047 * front
            delta = free[:, None] * vec(dx, dy, dz)
            q[:] = center[:, None] + delta[:, None] + (q - center[:, None]) * width[:, None, None]
            groups.append((center, delta, width))
        for (paths, _), ids in zip(g.strands, g.lock_index):
            for j, i in enumerate(ids):
                center, delta, width = groups[i]
                paths[j] = center + delta + (paths[j] - center) * width[:, None]
