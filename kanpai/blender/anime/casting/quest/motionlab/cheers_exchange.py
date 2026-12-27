"""Retake the table dialogue with independent eyes and fine hair.

Run inside Blender. The stage files of the original table pass stay pinned.
"""

from contextlib import contextmanager, nullcontext
from pathlib import Path
import sys
from unittest.mock import patch
import numpy as np

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]
import cheers_faces
import cheers_table as table
import cheers_sight as sight
from cheers_lens import dialogue
from cheers_flow import comb
from cheers_tailoring import shirts
from shapes import col, driver, gauss, slider, smooth

# Iris scale, upper and lower lid cover, tip setback, mouth half-span,
# vowel depth, and incisor show. Lengths are in the design coordinates.
FACE = {
    "Junior": (1.055, 1.25, 0.51, 3.20, -3.42, 1.14, 5.18),
    "Lead": (1.045, 0.68, 0.45, 4.74, -1.1, 1.078, 3.58),
    "Senior": (1.041, 0.25, 0.18, 1.97, -1.12, 1.11, 5.05),
    "Pony": (1.046, 0.59, 0.5, 1.53, -2.64, 1.108, 2.38),
    "Bob": (1.056, 0.82, 0.52, 1.48, -1.77, 1.078, 2.16),
    "Host": (1.042, 0.66, 0.21, 1.63, -0.83, 1.062, 4.32),
}


class ExchangeHead(cheers_faces.CloseHead):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        gain, _, _, _, width, depth, _ = FACE[self.who]
        self.R *= gain
        self.M += width
        self.depth *= depth
        self.corner -= 1.24 if self.who == "Junior" else 0.53
        eye = (
            self.scale * self.C,
            self.scale * (self.ball - self.eye_radius * self.eye_depth),
            self.scale * self.lift,
            self.eye_depth,
            self.tilt,
        )
        np.testing.assert_allclose(eye, sight.ORBITS[self.who], rtol=0, atol=1e-7)
        for s in ("l", "r"):
            slider(self.ctrl, "aim_h_" + s, 0, -0.4, 0.4)
            slider(self.ctrl, "aim_v_" + s, 0, -0.26, 0.26)
        self.sclera.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (
            *col("f5ddc9"),
            1.0,
        )

    def calc(self, x, r, c):
        d = super().calc(x, r, c)
        if self.who in ("Senior", "Host"):
            # A single soft tip from the bridge into the nostril wings.
            # A long flat section read as a second nose in profile.
            z = r - self.tip
            height = 154.8 if self.who == "Senior" else 150.72
            cap = height - 0.052 * (z + 0.59) ** 2 - 0.0304 * x * x
            cap += 0.59 * gauss(abs(x) - 13.5, 5.5) * gauss(z - 3.2, 5.1)
            blend = (
                smooth((25.2 - abs(x)) / 12.1) * smooth((17.65 - abs(z)) / 8.3) * smooth(c / 0.72)
            )
            return d + 0.934 * blend * (cap - d)
        if self.who not in ("Bob", "Pony", "Junior"):
            return d
        # Roll the brow plane over the upper orbit, including the short
        # span at the temple. Leave the closed seam, pupil and animated
        # glints in place. The same surface supports the brows and lids.
        u = abs(x) - self.C
        v = r + self.lift
        wrap = smooth(c / 0.50) * smooth((-v - 2.4) / 10) * smooth((v + self.H + 14) / 7)
        wrap *= smooth((self.A + 10 - abs(u)) / 6) * smooth(
            (self.eye_radius + 2.0 - np.hypot(u, v)) / 4.5
        )
        pad = self.eye_surface(u, r) + 1.62 - d
        return d + wrap * 0.5 * (pad + np.sqrt(pad * pad + 0.48))

    def panel(self, name, p, *args, **kwargs):
        if name.startswith("Sclera") and self.who == "Junior":
            # His right temporal cap used to project outside the lid.
            # End the white beyond the canthus in both eyes. The parent
            # rebuilds spherical depth before applying the orbital shear.
            p = p.copy()
            x = p[:, :, 0]
            excess = np.maximum(0.0, abs(x) - self.A)
            x += np.sign(x) * (1.8 * np.tanh(excess / 1.8) - excess)
        return super().panel(name, p, *args, **kwargs)

    def arc(self, c, t, blink=0, cheek=0, side=0):
        x, v = super().arc(c, t, blink, cheek, side)
        upper, lower = FACE[self.who][1:3]
        # Let the lower lid follow the lifting cheek. Both edges meet
        # exactly on the existing closed-lid shape, including on a laugh.
        cover = (1 - blink) * (1 - c * c) * (1 - 0.39 * cheek)
        v += cover * (upper * np.maximum(-t, 0) - lower * np.maximum(t, 0))
        laugh = (1 - blink) * cheek * (1 - c * c)
        v += laugh * (1.88 if self.who == "Junior" else 0.96) * t
        return x, v

    def eye(self, s):
        super().eye(s)
        suffix = ".L" if s == 1 else ".R"
        gaze = next(
            c for c in self.parent.children_recursive if c.name.startswith("Gaze" + suffix)
        )
        # Same sheared sclera and animated highlight. Drive the two
        # independent visual axes by the calibrated control angles.
        for f in gaze.animation_data.drivers:
            axis = {2: "h", 0: "v"}[f.array_index]
            (var,) = f.driver.variables
            var.name = "aim_angle"
            var.targets[0].data_path = '["aim_' + axis + "_" + suffix[-1].lower() + '"]'
            f.driver.expression = ("-" if axis == "v" else "") + "aim_angle"

    def bulge(self, x, r):
        original = super().bulge(x, r)
        tip = FACE[self.who][3]
        # Soften the sharp apex in profile without flattening the bridge.
        middle = gauss(x, 18.9) * gauss(r - self.tip - 1.0, 10.63)
        underside = gauss(x, 13.7) * gauss(r - self.tip - 8.4, 7.2)
        d = original - tip * middle + 0.38 * tip * underside
        if self.girl:
            # Ease the alae with the tip when shortening the profile.
            # The nostril outline and the underlying skin share front().
            setback = 3.36 if self.bob else 4.27
            d -= setback * gauss(x, 23.2) * gauss(r - self.tip - 2.25, 11.3)
            d -= 1.86 * gauss(abs(x) - 11.9, 6.41) * gauss(r - self.tip - 2.85, 6.6)
            d += 0.67 * gauss(x, 15.7) * gauss(r - self.tip - 12.4, 6.2)
        if self.who == "Junior":
            d -= 2.91 * gauss(x, 19.3) * gauss(r - self.tip - 6.0, 8.47)
        return d

    def lips(self, outer, **pose):
        xyz, rgb = super().lips(outer, **pose)
        a, _, r = outer.T
        theta = np.arctan2((r - self.Y) / 29, a / (self.M + 12))
        c, t = np.cos(theta), np.sin(theta)
        # Lift the inside of the upper lip on broad vowels. At a closure
        # both edges remain on the authored lip seam, even at full smile.
        jaw = pose.get("jaw", 0)
        spread = 1 - pose.get("rounding", 0)
        amount = smooth((np.arange(len(xyz)) - 4) / 11)[:, None]
        upper = np.maximum(-t, 0) ** 1.36
        lift = {
            "Junior": 4.33,
            "Lead": 2.55,
            "Pony": 2.76,
            "Bob": 2.17,
            "Senior": 3.25,
            "Host": 3.04,
        }[self.who]
        xyz[:, :, 2] -= amount * jaw * spread * lift * upper
        xyz[:, :, 2] += amount * jaw * spread * (0.86 + 1.3 * abs(c) ** 5) * abs(c) ** 3
        return xyz, rgb

    def oral(self):
        super().oral()
        teeth = next(c for c in self.parent.children if c.name.startswith("Maxillary arcade"))
        # Fit the arch to the older faces in depth. In an oblique
        # view the inner lip used to hide half the front teeth.
        teeth.location.y -= self.scale * {"Senior": 5.56, "Host": 3.38}.get(self.who, 0.0)
        initial = teeth.location.z
        move = FACE[self.who][-1] * self.scale
        driver(
            teeth,
            "location",
            self.ctrl,
            f"{initial}-({move})*min(1,max(0,(jaw-.06)*5.3))*(1-round)*(1-press)",
            "jaw round press",
            2,
        )
        teeth.data.materials[0].node_tree.nodes["Principled BSDF"].inputs[
            "Emission Strength"
        ].default_value = (0.95 if self.girl else 0.94)

    def comb_locks(self, g):
        super().comb_locks(g)
        comb(g, self.who)


@contextmanager
def perform(*, refit=True):
    with patch.object(cheers_faces, "CloseHead", ExchangeHead), patch.object(
        table, "partners", sight.company
    ), dialogue(), table.dinner(), (shirts() if refit else nullcontext()):
        original = table.stage.sources

        def sources():
            return {
                **original(),
                **{
                    p: table.stage.sha(M / p)
                    for p in (
                        "cheers_sight.py",
                        "cheers_lens.py",
                        "cheers_flow.py",
                        "cheers_tailoring.py",
                        "cheers_exchange.py",
                        "cheers_exchange_check.py",
                    )
                },
            }

        with patch.object(table.stage, "sources", sources):
            yield


if __name__ == "__main__":
    opt = table.options(__doc__)
    with perform():
        table.stage.task(opt)
