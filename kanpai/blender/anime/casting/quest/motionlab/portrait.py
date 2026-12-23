"""Optional six-person head for the reaction inserts. Units are head-space mm."""

import numpy as np
from face import Head
from shapes import slider, ctrlkey, gauss, smooth, mix, col, vec


class PortraitHead(Head):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for side in "lr":
            for name in ("close", "squeeze", "apple", "inner", "outer"):
                slider(self.ctrl, name + "_" + side, low=-1 if name in ("inner", "outer") else 0)
        if self.girl:
            # Measured against the front drawings. Keep the canthi inside the
            # socket perimeter and adjust the *actual* sphere around the new iris.
            self.C -= 2.2 if self.bob else 1.12
            self.A -= 0.4
            self.R *= 0.978 if self.bob else 0.969
            self.H -= 1.44 if self.bob else 1.95
            self.B += 0.61
            self.lift -= 2.78 if self.bob else 2.44
            self.eye_radius = self.A * 1.39
            self.M -= 1.44 if self.bob else 1.62
            self.corner -= 2.37
            self.depth *= 0.97
            self.roll *= 0.93
            self.Y -= 0.24 if self.bob else 0.29
            self.tip += 1.27 if self.bob else 1.26
            self.fold *= 0.5
            self.ball -= 1.38
            # More chin support under the lower lip, without widening the temple.
            rows = self.skull.copy()
            rows[12:18, 1] += [1.41, 1.25, 1.09, 1.56, 2.2, 0.71]
            rows[11:17, 2] += [0.65, 1.37, 1.66, 1.52, 0.95, 0.5]
            self.skull = rows
            self.mentum = (70.0, *self.mentum[1:])
            blush = next(n for n in self.peach.node_tree.nodes if n.type == "MIX_RGB")
            blush.inputs[2].default_value = (1.026, 0.826, 0.876, 1)
            self.glint.node_tree.nodes["Principled BSDF"].inputs[
                "Emission Strength"
            ].default_value = 3.63

    def eye(self, s):
        super().eye(s)
        if self.girl:
            # Fit convergence to the closer target, keeping each eye on
            # the same side of the shared mark as the head turns.
            name = "Gaze.L" if s == 1 else "Gaze.R"
            iris = next(
                child for child in self.parent.children_recursive if child.name.startswith(name)
            )
            for fc in iris.animation_data.drivers:
                if fc.array_index == 2:
                    fc.driver.expression = f"look_x*.332-({s*.073})"
                elif fc.array_index == 0:
                    fc.driver.expression = "-look_up*.238-.012"

    def bulge(self, x, r):
        d = super().bulge(x, r)
        if self.girl:
            d += 2.4 * gauss(x, 12.3) * gauss(r - self.tip + 7, 19)
            d += 1.36 * gauss(abs(x) - 13.1, 6.4) * gauss(r - self.tip - 4.8, 6.12)
            d -= 1.92 * gauss(abs(x) - 54, 31) * gauss(r - 32, 16)
        return d

    def skin_color(self, x, r, c=1):
        rgb = super().skin_color(x, r, c)
        if self.girl:
            roll = gauss(abs(x) - 56, 39) * gauss(r - 38, 35) * smooth(c / 0.7)
            return mix(rgb, col("ffc48b"), 0.24 * roll)
        return rgb

    def arc(self, c, t, blink=0, cheek=0, side=0):
        u, v = super().arc(c, t, blink, cheek, side)
        if self.girl:
            # The happy lower margin hugs the iris. Keep both canthi and
            # the common closed curve fixed during this correction.
            v += (1 - blink) * np.where(t < 0, -0.62 * cheek, -1.21 * cheek * (1 - c * c)) * abs(t)
        return u, v

    def blink_keys(self, ob, vs, pose, used=None):
        # One face, two independent lid intersections. The same splines drive
        # the wet rim, liner, lash fan, flick and folds on the correct side.
        shapes = [("Squint", pose(0, 1) - vs, "squeeze")]
        for i in range(1, 5):
            shut = pose(0.25 * i, 0) - vs
            w = f"max(0,1-abs(4*close-{i}))"
            shapes.extend(
                [
                    (f"Shut {i}", shut, w),
                    (f"Laugh {i}", pose(0.25 * i, 1) - vs - shut - shapes[0][1], w + "*squeeze"),
                ]
            )
        for sign, side in [(1, "l"), (-1, "r")]:
            mask = (vs[..., 0] * sign > 0)[..., None]
            if not mask.any():
                continue
            for name, delta, expr in shapes:
                q = vs + delta * mask
                e = expr.replace("close", "close_" + side).replace("squeeze", "squeeze_" + side)
                ctrlkey(
                    ob,
                    name + "." + side,
                    self.xyz(q if used is None else q[used]),
                    self.ctrl,
                    e,
                    f"close_{side} squeeze_{side}",
                )
        if used is None:
            return
        x, d, z = vs.T
        # Paired rim vertices coincide at full blink. Never move the
        # outer and inner loops independently at a closed seam.
        surface, _, _, sockets, _ = self.surface()
        support = np.ones_like(x)
        offset = len(surface)
        for s, edge in sockets.items():
            n, k = self.lid(surface[edge], s)[0].shape[:2]
            support[offset : offset + n * k] = np.repeat(1 - smooth(np.arange(n) / 11), k)
            offset += n * k
        # Pull the fat pad towards the lateral orbit. Preserve the lid margin
        # and vermilion rows, which are already keyed by the primary controls.
        for sign, side in [(1, "l"), (-1, "r")]:
            m = support * gauss(x - sign * 57, 26) * gauss(z - 36, 17) * smooth((d - 35) / 47)
            m *= smooth((z - 13) / 14) * smooth((self.Y - 14 - z) / 16)
            ctrlkey(
                ob,
                "Malar lift." + side,
                self.xyz((vs + vec(sign * 0.74 * m, 2.34 * m, -2.14 * m))[used]),
                self.ctrl,
                "apple_" + side,
                "apple_" + side,
            )
            b = (
                support
                * gauss(x - sign * self.C, 31)
                * gauss(z + 47 + self.lift * 0.7, 17)
                * smooth((d - 28) / 50)
            )
            b *= smooth((-z - self.lift - 19) / 19)
            f = smooth((sign * x - self.C + 22) / 48)
            for zone, factor in (("inner", 1 - f), ("outer", f)):
                channel = zone + "_" + side
                key = ctrlkey(
                    ob,
                    channel,
                    self.xyz((vs + vec(0, -0.58 * b * factor, -4.37 * b * factor))[used]),
                    self.ctrl,
                    channel,
                    channel,
                )
                key.slider_min = -1

    def eyebrow(self, s):
        start = set(self.parent.children)
        super().eyebrow(s)
        for ob in set(self.parent.children) - start:
            vs = np.empty((len(ob.data.vertices), 3), "f")
            ob.data.vertices.foreach_get("co", vs.ravel())
            x, d, z = (vs / self.axes).T
            f = smooth((s * x - self.C + 22) / 48)
            for zone, w in (("inner", 1 - f), ("outer", f)):
                channel = zone + ("_l" if s == 1 else "_r")
                dz = -w * (6.5 if zone == "inner" else 5.15)
                delta = vec(0, self.front(x, z + dz) - self.front(x, z), dz)
                key = ctrlkey(ob, channel, vs + self.xyz(delta), self.ctrl, channel, channel)
                key.slider_min = -1

    def oral(self):
        super().oral()
        if self.girl:
            teeth = next(o for o in self.parent.children if o.name.startswith("Maxillary arcade"))
            # Let the central incisors show on the first open smile.
            teeth.location.z -= self.scale * (1.02 if self.bob else 0.04)
            teeth.data.materials[0].node_tree.nodes["Principled BSDF"].inputs[
                "Emission Strength"
            ].default_value = 1.01

    def panel(self, name, p, mat, colors=None, **kwargs):
        if name.startswith("Sclera"):
            # Stop the unused white cap behind the upper orbital boundary,
            # especially under the thin skin in a three-quarter smile.
            r = self.eye_radius
            x, y, z = np.moveaxis(p, -1, 0)
            z = np.maximum(z, -self.H - 4.41)
            p = vec(x, np.sqrt(np.maximum(0.0001, r * r - x * x - z * z)), z)
        if self.girl and name.startswith("Limbus"):
            x, _, z = np.moveaxis(p, -1, 0)
            rho = np.hypot(x, z) / self.R
            colors = mix(colors, col("160702"), 1 - smooth((rho - 0.54) / 0.088))
            colors = colors * [1.10, 1.08, 1.04] + gauss(np.hypot(x, z) / self.R - 0.71, 0.139)[
                ..., None
            ] * smooth(z / self.R + 0.11)[..., None] * col("552a06")
        if self.girl and name.startswith("Maxillary"):
            colors = colors * [1, 0.745, 0.542]
        if self.girl and name == "Tongue":
            p = p + [0, 1.36, -1.74]
        return super().panel(name, p, mat, colors, **kwargs)

    def lips(self, outer, **pose):
        xyz, rgb = super().lips(outer, **pose)
        if self.girl:
            # A narrow painted contact line, not a gap between the teeth and lip.
            rgb[15:17] = mix(rgb[15:17], col("6e2214"), np.array([[0.64], [0.88]]))
            rgb[10:15] = mix(
                rgb[10:15], col("fc9464"), np.array([[0.15], [0.29], [0.32], [0.25], [0.16]])
            )
            # Relax the sharp cupid's bow into a broad upper lip and let
            # the smile reach the buccal corner without tugging the seam.
            jaw = pose.get("jaw", 0)
            a, _, r = outer.T
            theta = np.arctan2((r - self.Y) / 29, a / (self.M + 12))
            pull = abs(np.cos(theta)) ** 2
            rim = smooth((np.arange(len(xyz)) - 3) / 10)[:, None]
            xyz[:, :, 2] += rim * (jaw * 2.25 * pull - 0.81 * (1 - jaw) * np.sin(theta) ** 2)
            xyz[:, :, 1] -= rim * (1.52 * gauss(xyz[:, :, 2] - self.Y, 14.2))

        return xyz, rgb
