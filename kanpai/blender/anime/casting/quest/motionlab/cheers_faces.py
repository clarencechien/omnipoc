"""28d | Expression-compatible head edits for the six tavern principals."""

import numpy as np

from izakaya_hair import LivelyHead
from shapes import col, gauss, mix, smooth

# Iris radius, alar width, mouth half-span in head-space mm, cheek radius,
# jaw taper, projected tip offset. Keep individual face shapes and silhouettes.
FORM = {
    "Bob": (1.045, 0.934, -1.5, 0.017, -0.021, -2.86),
    "Pony": (1.058, 0.918, -1.9, 0.016, -0.024, -3.1),
    "Junior": (1.046, 0.961, -2.31, 0.011, -0.015, -1.94),
    "Lead": (1.051, 0.991, -1.21, 0.018, 0.008, -1.22),
    "Host": (1.057, 0.972, 0.95, -0.008, 0.013, -1.12),
    "Senior": (1.036, 0.992, -1.72, -0.014, -0.018, -0.59),
}


class CloseHead(LivelyHead):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        iris, nose, mouth, *_ = FORM[self.who]
        self.R *= iris
        self.nose *= nose
        self.M += mouth
        if self.girl:
            self.C -= 0.72 if self.bob else 0.43
            self.tip -= 0.7
            self.fold *= 0.69
            self.depth *= 0.955
            self.corner -= 0.62
            self.nostril.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (
                *col("bc7050"),
                1.0,
            )
        else:
            self.fold *= 0.83
            self.depth *= {"Senior": 0.89, "Junior": 0.928, "Host": 0.945, "Lead": 0.971}[self.who]
        self.glint.node_tree.nodes["Principled BSDF"].inputs[
            "Emission Strength"
        ].default_value = 3.33
        # Warm reflected colour under the jaw. Keep the whites of the eyes
        # and the ears on separate materials.
        self.peach.node_tree.nodes["Principled BSDF"].inputs[
            "Subsurface Scale"
        ].default_value = 0.00366

    def section(self, r):
        w, f, b, distance, cap = super().section(r)
        a, angle = FORM[self.who][3:5]
        edge = smooth((r - 15.0) / 35.0) * (1.0 - cap)
        w *= 1.0 + edge * (a * gauss(r - 48, 26) + angle * gauss(r - 93, 22))
        return w, f, b, distance, cap

    def bulge(self, x, r):
        d = super().bulge(x, r)
        # Roll the underside of the nose into the philtrum. Use a broader
        # cheek beneath each eye and lose the highlight shelf near the lip.
        offset = FORM[self.who][-1]
        u = abs(x)
        d += offset * gauss(u, 19.1) * gauss(r - self.tip - 1.3, 12.8)
        if self.who in ("Junior", "Senior", "Lead"):
            # Preserve a visible bridge for glasses. Keep a rounded
            # plane between the tip and upper lip in three-quarter view.
            bulb = {"Junior": 3.42, "Senior": 6.48, "Lead": 3.65}[self.who]
            d -= bulb * gauss(u, 20.3) * gauss(r - self.tip - 1.57, 11.84)
            d -= 0.24 * bulb * gauss(u - 12.1, 6.9) * gauss(r - self.tip - 3.4, 6.5)
            d += 0.15 * bulb * gauss(u, 17) * gauss(r - self.tip - 12, 6.2)
        if self.who == "Host":
            # Earlier profile passes cumulatively moved the cook's tip
            # forward. Ease the crest and both alae together so the
            # nostril and cheek don't read as two separate bumps.
            d -= 10.63 * gauss(u, 23.5) * gauss(r - self.tip - 1.5, 11.4)
            d -= 1.81 * gauss(u - 11.9, 7.64) * gauss(r - self.tip - 2.1, 7.8)
            d += 1.37 * gauss(u, 17.8) * gauss(r - self.tip - 12.5, 6.3)
        d += (0.91 if self.girl else 0.52) * gauss(u - 53, 24) * gauss(r - 42, 23)
        d -= (1.24 if self.girl else 0.84) * gauss(u - 23, 27) * gauss(r - self.Y + 1.8, 13)
        return d

    def arc(self, c, t, blink=0, cheek=0, side=0):
        x, z = super().arc(c, t, blink, cheek, side)
        # Leave the endpoints fixed and always transform *both* sides
        # of the fully closed aperture by the same amount.
        belly = 1 - c * c
        z += (1 - blink) * belly * (0.56 + 0.69 * cheek) * np.maximum(-t, 0)
        z -= (1 - blink) * belly * (0.47 + 0.37 * cheek) * np.maximum(t, 0)
        if self.girl:
            # Keep a rounded crescent of the lower lid as the cheek rises.
            z += (1 - blink) * belly * (0.85 + 1.61 * cheek) * np.maximum(t, 0)
        elif self.who in ("Lead", "Host"):
            # Let the lower rim cross the iris when laughing without
            # swallowing its lower third at the start of a smile.
            factor = 1.0 if self.who == "Lead" else 0.86
            z += factor * (1 - blink) * belly * ((1.52 + 0.85 * cheek) * t + 0.42 * abs(t))
        elif self.who in ("Junior", "Senior"):
            z += (1 - blink) * 0.64 * belly * t
        z -= (0.21 if self.girl else 0.78) * blink * cheek * belly
        return x, z

    def skin_color(self, x, r, c=1):
        rgb = super().skin_color(x, r, c)
        # The shoji lights at the location have more red in the fill than
        # the reference booth. Preserve a rosy midtone on the shadow cheek.
        light = smooth(c / 0.6)
        pink = gauss(abs(x) - 53, 31) * gauss(r - 37, 21) * light
        tint = np.array([0.99, 1.024, 1.116]) if self.girl else np.array([1.0, 1.014, 1.078])
        tone = mix(rgb * tint, col("ff9584"), (0.18 if self.girl else 0.071) * pink)
        if self.girl:
            underside = gauss(r - self.tip - 7.1, 5.96) * gauss(x, 16.5) * light
            tone = mix(tone, col("fcaf81"), 0.37 * underside)
        return tone

    def lips(self, outer, **pose):
        xyz, rgb = super().lips(outer, **pose)
        x, _, r = outer.T
        theta = np.arctan2((r - self.Y) / 29.0, x / (self.M + 12))
        u = np.cos(theta)
        amount = smooth((np.arange(len(xyz)) - 4) / 11)[:, None]
        smile = pose.get("smile", 0)
        opening = pose.get("jaw", 0)
        # The tip of the smile travels back into the cheek. Both sides
        # share the same offsets at rest so the bilabial key can still seal.
        corner = gauss(abs(u) - 0.968, 0.22)
        xyz[:, :, 1] -= amount * (0.89 * smile + 0.44 * opening) * corner
        xyz[:, :, 2] += amount * (0.84 * opening - 0.45 * smile) * corner
        if self.girl:
            rgb[10:16] = mix(
                rgb[10:16], col("ef7864"), 0.28 * gauss(np.arange(10, 16)[:, None] - 13, 2.15)
            )
        return xyz, rgb

    def oral(self):
        super().oral()
        teeth = next(c for c in self.parent.children if c.name.startswith("Maxillary arcade"))
        teeth.data.materials[0].node_tree.nodes["Principled BSDF"].inputs[
            "Emission Strength"
        ].default_value = (0.779 if self.girl else 0.581)
        if self.girl:
            teeth.location.z -= self.scale * (1.85 if self.bob else 1.2)
            tongue = next(c for c in self.parent.children if c.name.startswith("Tongue"))
            tongue.data.materials[0].node_tree.nodes["Principled BSDF"].inputs[
                "Emission Strength"
            ].default_value = 0.251

    def glasses(self):
        # Fit the rim, inlay, lens and bridge as one assembly. Keep the
        # bends over the ears anchored, including through a laugh.
        previous = set(self.parent.children)
        super().glasses()
        lift = 4.91 if self.who == "Lead" else 2.58
        for part in set(self.parent.children) - previous:
            mesh = part.data
            xyz = np.empty((len(mesh.vertices), 3), "f")
            mesh.vertices.foreach_get("co", xyz.ravel())
            _, depth, height = (xyz / self.axes).T
            follow = smooth((depth - 22) / 86)
            if self.who == "Lead":
                # Open a little room at the upper edge of the acetate.
                extra = 1.77 * smooth((5 - height) / 27)
            else:
                extra = 0
            xyz[:, 2] += self.scale * (lift + extra) * follow
            mesh.vertices.foreach_set("co", xyz.ravel())
            mesh.update()

    def dressed_contour(self, q, tag):
        """Ease the band compression gradually across the chef's crown."""
        p = super().dressed_contour(q, tag)
        x, d, z = p.T
        if self.who == "Host":
            from cuts import fold_height

            # Both the supporting locks and every visible fibre follow
            # the same curve. Keep the wrap and the seam itself fixed.
            # The upper skull tapers to a point under the hair. Fit
            # against a second, wider ellipse for the outer silhouette
            # so the tips keep their width above the crown of the head.
            angle = np.arctan2(1.13 * x, d + 6.0)
            above = fold_height(angle) - z
            root = smooth((above - 16.5) / 11.5)
            width = 98.5 - 0.356 * np.maximum(-z - 78.0, 0.0)
            depth = 99.2 - 0.529 * np.maximum(-z - 100.0, 0.0)
            radius = np.hypot(x / width, np.maximum(0, d) / depth)
            excess = np.maximum(0, 1 - 1 / np.maximum(1e-3, radius))
            trim = 1 - 0.799 * root * np.minimum(excess, 0.17)
            veil = root * gauss(above - 29, 11.7) * (5.71 + 1.89 * np.sin(x * 0.133))
            tip = smooth((-z - 103) / 45)
            lean = np.sin(0.12 * x + 0.045 * d) * tip
            return np.stack(
                (x * trim + 3.84 * tip, d * trim - 1.13 * lean, z + veil + 3.06 * lean),
                axis=-1,
            )
        if self.who == "Lead":
            # Draw in the outer hair above the temples and soften the
            # straight lower edge where the fringe turns toward the ear.
            side = smooth((abs(x) - 76) / 42) * gauss(z + 55, 67)
            arc = smooth((d + 1) / 92) * gauss(z + 84, 60)
            return np.stack(
                (
                    x * (1 - 0.055 * side),
                    d + 2.3 * arc,
                    z + 5.14 * side * np.sin(x * 0.049) - 4.44 * arc,
                ),
                axis=-1,
            )
        return p

    def comb_locks(self, g):
        """Open up the ends of the larger locks without moving their roots.

        Fibre paths remain independent collision curves. Lofts only supply
        the dark, soft interior seen between individual hairs.
        """
        super().comb_locks(g)
        mass = 0.128 if self.girl else (0.065 if self.who in ("Host", "Senior") else 0.094)
        if g.tag in ("Tendril", "Root feathering", "Face framing"):
            mass *= 0.48
        offsets = []
        for i, (q, rgb, _) in enumerate(g.shells):
            spine = q.mean(1, keepdims=True)
            rad = q - spine
            size = np.linalg.norm(rad, axis=-1).max()
            t = np.linspace(0, 1, len(q))
            breaks = np.sin(0.91 * i + 4.27 * t)
            body = smooth((t - 0.08) / 0.53)
            edge = smooth((t - 0.43) / 0.51)
            fine = smooth((size - 1.4) / 8.0)
            amount = mass * fine * (body + 0.56 * edge) * (0.84 + 0.16 * breaks)
            q[:] = spine + rad * (1 - amount)[:, None, None]
            rgb *= (1 - 0.052 * body)[:, None, None]
            if self.who == "Senior":
                # Lift the near forelock away from the glasses, introducing
                # a changing S-curve along the temple. Translate each loft
                # and all of its real guides by exactly the same delta.
                x, d, z = spine[:, 0].T
                high = smooth((-z - 17) / 68)
                front = smooth((d - 8) / 91)
                side = smooth((abs(x) - 54) / 55)
                crest = gauss(x + 16, 67) * high * front
                wave = np.sin(1.9 * i + 7.2 * t) * (0.39 + 0.61 * fine)
                rim = side * gauss(z + 77, 47)
                sweep = smooth(t / 0.36)
                delta = sweep[:, None] * np.stack(
                    [
                        -6.57 * crest + 2.95 * rim * np.sign(x) * wave,
                        3.47 * crest + 2.62 * rim * wave,
                        -10.2 * crest - 2.8 * high * front + 4.61 * wave * rim,
                    ],
                    axis=-1,
                )
                q += delta[:, None]
                offsets.append(delta)
                rgb *= (0.937 + 0.071 * np.cos(2.81 * i + 2.22 * t))[:, None, None]
        if offsets:
            for (paths, _), ids in zip(g.strands, g.lock_index):
                for j, i in enumerate(ids):
                    paths[j] += offsets[i]
        # Shift the highlight from the broad lock to the surrounding
        # fibres on the cheek and fringe.
        g.warm *= np.array([1.038, 1.028, 1.032])
        g.light *= np.array([1.061, 1.049, 1.04])
