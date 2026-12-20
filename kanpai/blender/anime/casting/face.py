"""Facial construction and motion in a head space with the eye line at row zero."""

from math import pi
from mathutils import Matrix
import numpy as np
from shapes import (
    Model,
    material,
    sample,
    col,
    vec,
    gauss,
    mix,
    weight,
    grid,
    ball,
    tube,
    smooth,
    blank,
    ctrlkey,
    slider,
    driver,
)

# cheek / zygomatic half-width, mandible, eye orbit centre, eye half-width,
# lid peak, lower lid, inner canthus drop, limbus radius, mouth half-width, smile line,
# forehead to chin depth shift, nose, complexion, vermilion and brow tones
DIM = {
    "Bob": (
        96.8,
        78,
        49.12,
        28.06,
        18.02,
        15.28,
        11.14,
        18.17,
        35.67,
        76.17,
        -2.5,
        0.966,
        "ffae67",
        "e77055",
        "68392a",
    ),
    "Pony": (
        94.43,
        77.5,
        47.57,
        28.02,
        18.16,
        15.35,
        10.96,
        17.85,
        38.27,
        78.84,
        1.6,
        0.953,
        "ffac60",
        "e56f4b",
        "703d2d",
    ),
    "Lead": (
        88.0,
        77,
        39.3,
        22.73,
        15.34,
        12.2,
        10.4,
        14.44,
        40.34,
        75.8,
        2,
        1.01,
        "ffab5b",
        "c35b36",
        "39201a",
    ),
    "Junior": (
        87.1,
        75.1,
        43,
        24.29,
        16.26,
        13.4,
        12.0,
        14.32,
        41.16,
        76.4,
        -5,
        0.98,
        "ffaf5a",
        "d96549",
        "4a281b",
    ),
    "Senior": (
        86,
        87,
        36.8,
        18.4,
        10.36,
        6.88,
        5.54,
        10.61,
        41.57,
        63.77,
        9.7,
        1.155,
        "e3934d",
        "a4492e",
        "524341",
    ),
    "Host": (
        90.4,
        86.74,
        37.81,
        22.06,
        16.21,
        11.87,
        8.15,
        13.72,
        44.58,
        65.82,
        12.64,
        1.21,
        "ec9144",
        "bc5131",
        "381f12",
    ),
}


# (row, temporal radius, front, back), fitted to a common eye to chin interval of 130.
def cranium(d):
    w, j = d.W, d.J
    z = d.chin
    v = d.age
    if d.who == "Senior":
        return [
            (-127, 2, -12, -19),
            (-121, 32, 24, -63),
            (-111, 56, 65, -97),
            (-91, 73, 95, -121),
            (-67, 83, 110, -132),
            (-46, 88, 118, -134),
            (-28, 90, 121, -131),
            (-11, 89, 119, -128),
            (4, 88, 117, -125),
            (16, 91, 119, -116),
            (31, 94, 123, -103),
            (53, 94.5, 127, -85),
            (71, 92.5, 129, -65),
            (84, 89, 132.8, -39),
            (96, 82, 137, -16),
            (110, 68, 139, 18),
            (120, 51, 134, 54),
            (126, 33, 126, 74),
            (129, 18, 118, 92),
            (130.25, 0.7, 106, 105),
        ]
    if d.who == "Host":
        return [
            (-120, 2, -13, -18),
            (-115, 28, 21, -66),
            (-103, 57, 65, -98),
            (-84, 75, 94, -114),
            (-65, 83, 110, -125),
            (-47, 87, 119, -127),
            (-26, 88, 121, -129),
            (-13, 87, 118, -126),
            (1, 85, 117, -123),
            (24, 85.6, 122, -115),
            (43, 86.5, 123, -98),
            (68, 86, 126, -64),
            (84, 82.1, 128, -44),
            (96, 77, 130, -21),
            (106, 68, 131.4, 4),
            (114, 55, 131.7, 33),
            (119.3, 42, 129, 67),
            (122.1, 24, 123, 93),
            (123.25, 0.7, 112, 111),
        ]
    return [
        (-174, 2, -15, -20),
        (-168, w * 0.331, 28, -65),
        (-151, w * 0.664, 68, -106),
        (-118, w * 0.902, 104, -130),
        (-82, w * 1.013, 117, -140),
        (-53, w * 1.042, 122, -142),
        (-33, w * 1.032, 123, -140),
        (-15, w * 0.999, 119.5, -137),
        (1, w * 0.985, 117.5, -133),
        (17, w * 1.012, 120, -126),
        (32, w * 1.009, 121.9, -114),
        (47, w * 0.998, 121.3, -93),
        (65, w * 0.955 + v * 6, 120.5, -73),
        (82, 0.452 * w + 0.465 * j + v * 4, 120 + z * 0.25, -46),
        (93, j * 0.885 + v * 4, 118 + z * 0.65, -22),
        (105, j * 0.726 + v * 5, 118 + z * 0.91, 9),
        (116, j * 0.567 + v * 5, 117 + z, 38),
        (124, j * 0.386, 114 + z, 66),
        (128.8, j * 0.197, 107 + z, 88 + z * 0.75),
        (130.25, 0.7, 100.1 + z, 99 + z),
    ]


class Head(Model):
    def __init__(self, who, parent, scale, *, detail=1):
        super().__init__(parent, scale)
        self.who = who
        self.girl = who in ("Bob", "Pony")
        self.bob = who == "Bob"
        self.age = int(who == "Senior")
        self.detail = detail
        (
            self.W,
            self.J,
            self.C,
            self.A,
            self.H,
            self.B,
            self.I,
            self.R,
            self.M,
            self.Y,
            self.chin,
            self.nose,
            self.skin,
            self.lip,
            self.hue,
        ) = DIM[who]
        self.F = 1 if self.girl else 0
        self.tip = {
            "Senior": 23.4,
            "Pony": 37.81,
            "Bob": 40.44,
            "Lead": 42.21,
            "Junior": 40.63,
            "Host": 29.48,
        }[who]
        self.skull = cranium(self)
        if self.girl:
            rows = np.array(self.skull)
            rows[10:19, 1] = (
                np.array([1.009, 0.993, 0.936, 0.851, 0.758, 0.614, 0.451, 0.303, 0.161]) * self.W
            )
            rows[13:19, 0] += np.array([0.711, 1.76, 2.31, 2.61, 1.74, 1.28])
            rows[12:19, 2] += np.array([0.886, 1.29, 1.784, 2.543, 1.697, 0.87, 0.36])
            rows[:, 0] -= (2.86 if self.bob else 6.14) * smooth((rows[:, 0] - 82.0) / 48.0)
            self.skull = rows
        if self.age:
            rows = np.array(self.skull, dtype=float)
            rows[:, 3] *= 0.826
            rows[:, 2] -= gauss(rows[:, 0] - 109, 25) * 8.65
            rows[:, 2] += gauss(rows[:, 0] - 55, 17) * 2.83
            rows[:, 1] += gauss(rows[:, 0] - 55, 33) * 3.37 - gauss(rows[:, 0] - 97, 24) * 4.17
            rows[:, 2] -= gauss(rows[:, 0] - 105, 22) * 4.78
            rows[-6:, 0] -= np.arange(6) * 1.46
            rows[-1, 0] = 124.91
            rows[-2, 0] = 123.84
            rows[-3, 0] = 121.7
            # Rounded chin in front of the submental fold. The narrow
            # lower rings turn back towards the throat.
            rows[:, 2] += 6.47 * gauss(rows[:, 0] - 87.2, 18.2) - 7.83 * gauss(
                rows[:, 0] - 116.8, 14.23
            )
            rows[-4:, 2] = [113.4, 107.29, 101.9, 96.89]
            rows[-2:, 3] = [88.1, 95.6]
            rows[-6:, 0] -= np.array([0.6, 1.9, 2.47, 2.78, 3.1, 3.16])
            self.skull = rows
        if who in ("Lead", "Junior"):
            sections = np.array(self.skull)
            sections[:, 1] += (
                gauss(sections[:, 0] - 103, 26)
                * (3.126 if who == "Lead" else 3.474)
                * smooth((130 - sections[:, 0]) / 9)
            )
            sections[:, 3] *= 0.913 if who == "Lead" else 0.967
            sections[:, 1] -= (1.43 if who == "Lead" else 1.116) * gauss(sections[:, 0] - 66, 28.2)
            sections[:, 2] += 1.38 * gauss(sections[:, 0] - 99, 23)
            if who == "Lead":
                sections[:, 0] += 15.5 * smooth((-sections[:, 0] - 65) / 109) - 2.44 * smooth(
                    (sections[:, 0] - 96) / 35
                )
            self.skull = sections
        if who == "Host":
            rows = np.array(self.skull, dtype=float)
            rows[:, 1] += gauss(rows[:, 0] - 44, 35) * 4.51 - gauss(rows[:, 0] - 107, 24.1) * 4.66
            # The cook has a deep chin with a soft forward roll.
            # Match the three-quarter smile and the measured jaw in profile.
            rows[:, 2] += 3.41 * gauss(rows[:, 0] - 111, 21) + 1.08 * gauss(rows[:, 0] - 87, 14)
            rows[:, 0] += 9.22 * smooth((rows[:, 0] - 71) / 53)
            self.skull = rows
        # Keep a recognisable smile even with the same performance input.
        self.corner, self.depth, self.roll, self.fold = {
            "Bob": (3.34, 0.989, 0.872, 0.698),
            "Pony": (2.716, 1.014, 0.866, 0.611),
            "Senior": (1.77, 0.931, 0.917, 1.013),
            "Host": (1.527, 1.053, 0.891, 1.18),
            "Junior": (1.81, 1.096, 0.912, 0.662),
            "Lead": (1.38, 0.967, 1.093, 0.753),
        }[who]
        self.dip = (5.65 if self.bob else 4.69) if self.girl else 3.3
        self.eye_radius = self.A * 1.39
        self.eye_depth = 0.603 if self.girl else 0.688
        self.tilt = 0.407 if self.girl else 0.382
        self.ball = 111.21 if self.girl else 113.24
        self.ctrl = blank("Expression " + who, parent, loc=self.xyz((0, 0, -251)))
        self.ctrl["portrait"] = who
        for name in [
            "jaw",
            "smile",
            "brows",
            "cheek",
            "blink",
            "wide",
            "round",
            "look_x",
            "look_up",
            "asym",
        ]:
            slider(self.ctrl, name, low=-1 if name in ["brows", "look_up", "look_x", "asym"] else 0)
        self.tint = col(self.skin)
        self.peach = material(
            "Dermis | " + who,
            self.skin,
            0.478,
            0.228,
            paint=True,
            sss=0.233,
            bump=(297, 0.21, 0.000057),
        )
        # Only the dark oral pigment picks up a small, warm transmitted
        # component. It keeps the inside of a rounded vowel readable at
        # oblique camera angles where the rear palate is occluded.
        tree = self.peach.node_tree
        shader = tree.nodes.get("Principled BSDF")
        paint = next(n for n in tree.nodes if n.type == "VERTEX_COLOR")
        occlusion = tree.nodes.new("ShaderNodeMapRange")
        occlusion.location = (-314, 532)
        for j, v in enumerate([0.019, 0.087, 1.33, 0.0], 1):
            occlusion.inputs[j].default_value = v
        tree.links.new(paint.outputs[0], occlusion.inputs[0])
        shader.inputs["Emission Color"].default_value = (*col("5a1912"), 1.0)
        tree.links.new(occlusion.outputs[0], shader.inputs["Emission Strength"])
        if hasattr(self.peach.cycles, "emission_sampling"):
            self.peach.cycles.emission_sampling = "NONE"
        self.skinmat = material("Helix | " + who, self.skin, 0.505, 0.217, sss=0.174)
        self.brow = material("Eyebrow | " + who, self.hue, 0.60, 0.15)
        self.lash = material("Lashes | " + who, "29100c", 0.58, 0.16)
        self.sclera = material("Sclera", "f1dccd", 0.322, 0.166, sss=0.06)
        self.iris = material("Honey iris", "61321e", 0.281, 0.127, paint=True, coat=0.134)
        self.glint = material("Corneal catch", "fff8ed", 0.2, 0.24, emit=2.7)
        self.nostril = material("Naris", "bd6639" if self.girl else "b15b2a", 0.73, 0.065)

    def setup(self):
        print("Face start", self.who, flush=True)
        self.face()
        print("Skull mesh", self.who, flush=True)
        self.oral()
        for side in (-1, 1):
            self.eye(side)
            self.eyebrow(side)
            self.ear(side)
            self.naris(side)
        if self.who in ("Lead", "Senior"):
            self.glasses()
        print("Eyes, ears and mouth", self.who, flush=True)
        return self.ctrl

    def bulge(self, x, r):
        a = np.abs(x)

        def g(h, v, w, y):
            return gauss(a - h, w) * gauss(r - v, y)

        k = self.nose
        mid = self.tip
        nose = 6.18 * k * g(0, mid - 27, 11.8 * k, 32.3)
        nose += 16.15 * k * g(0, mid, 15.76 * k, 12.6 * k)
        nose += 5.6 * g(0, mid - 11, 12.4 * k, 17.1 * k)
        nose += 11.81 * k * g(13.2 * k, mid + 4.1, 5.9 * k, 6.25)
        nose += 7.1 * g(0, mid + 6.9, 6.7 * k, 7.5)
        nose -= 2.2 * g(8.95 * k, mid + 8, 4.5 * k, 2.65)
        nose -= 1.6 * g(16.4 * k, mid + 10, 4.3, 5.3)
        nose -= 1.25 * g(0, mid + 18, 3.8, 7.3)
        cheek = 5.26 * g(self.W * 0.564, 35.6, 36, 27) + 1.77 * g(30, 42, 55, 24)
        cheek += 4.1 * g(self.C, -37, 33, 18) - 3.1 * g(self.C, -8, 25, 17)
        if self.age:
            cheek += 6.46 * g(55, 38, 26, 27) + 4.64 * g(0, 86, 31, 15) - 1.82 * g(0, 75, 32, 8)
            cheek -= 3.2 * gauss(a - (22 + 0.88 * (r - 31)), 4.16) * gauss(r - 43, 13)
            cheek += 2.13 * g(33, 15, 25, 7) - 2.01 * gauss(
                r - 20 + 0.013 * (a - 36) ** 2, 2.55
            ) * gauss(a - 36, 24)
            nose = (
                0.442 * nose
                + 10.41 * g(0, 30, 20.84, 15.6)
                + 4.94 * g(14.21, 34, 7.52, 8)
                + 2.21 * g(0, 47, 15, 13)
            )
        elif self.who == "Host":
            cheek += 8.57 * g(57, 37, 26, 22) + 2.73 * g(0, 100, 36, 16)
            nose = (
                0.559 * nose
                + 7.2 * g(5, 36, 20.3, 15)
                + 2.43 * g(0, 50, 21, 9)
                + 2.24 * g(14, 39, 6.9, 8.2)
            )
            cheek += 2.25 * g(37, 15, 22, 8) - 1.75 * gauss(
                r - 20 + 0.009 * (a - 38) ** 2, 2.53
            ) * gauss(a - 38, 24)
            cheek -= 0.93 * gauss(r - 24 + 0.007 * (a - 47) ** 2, 1.71) * gauss(a - 52, 17)
            cheek -= 2.336 * gauss(a - (26 + 0.86 * (r - 38)), 4.892) * gauss(r - 48.0, 11)
        else:
            nose *= 0.494 if self.girl else 0.557
            nose += 4.55 * g(0, mid - 0.32, 14.29, 14.1) + 1.67 * g(11, mid + 4, 5.9, 6.26)
            nose += 1.42 * g(0, mid + 14.1, 15, 8.74)
            if self.girl:
                nose = (
                    nose * 0.931
                    + 1.683 * g(13.37 * k, mid + 3.66, 5.31, 5.6)
                    + 1.742 * g(0, mid - 2.67, 12, 14.3)
                )
                nose -= 0.811 * g(13.33 * k, mid + 8.92, 4.71, 2.81)
                cheek += 1.872 * g(62.12, 29, 28, 26)
            cheek += 1.76 * g(58, 37, 24, 21)
        # Round the tip, forming a short columella. Ease to the philtrum
        # before the upper lip instead of tapering to a sharp point.
        nose += 1.34 * g(0, mid, 10, 8) - 1.36 * g(0, mid, 6, 4.76)
        # Alar sulcus and the break below the bulb. The lower plane
        # catches bounced light while the cheek rolls away from the nose.
        nose += 1.93 * g(0, mid - 4, 9.4, 8.3) - 1.324 * g(18.77 * k, mid + 4, 3.9, 7.41)
        nose -= (0.967 if self.girl else 1.063) * g(11, mid + 10, 10.4, 3.24)
        if self.girl:
            nose = (
                0.888 * nose + 1.211 * g(0, mid + 12, 16, 8.23) + 1.416 * g(0, mid + 2.43, 10.83, 7.131)
            )
        if not self.girl:
            nose += 1.43 * g(13.7 * k, mid + 2.2, 5.91, 5.51)
            nose -= 0.392 * g(0, mid + 10, 13.6, 4.1)
            # Carry the bridge down onto a distinct rounded tip. Its
            # lateral wings flow out of the cheek rather than ending
            # in a single dark horizontal crease below the glasses.
            deep = self.age or self.who == "Host"
            radius = 16.44 if deep else 13.45
            nose = 0.826 * nose + (7.51 if deep else 4.16) * g(0, mid + 1.46, radius, 12.71)
            nose += 2.37 * g(0, mid + 6.7, 7.8, 6.59) + 2.07 * g(15 * k, mid + 1.04, 6.7, 7.69)
            nose -= 0.811 * g(9.64 * k, mid + 8.57, 5.61, 2.87)
            nose += 0.996 * g(0, mid + 13.16, 16.11, 7.412) + 0.94 * g(0, mid - 3.68, 14.38, 10.3)
            nose = (
                (0.696 if deep else 0.73) * nose
                + (6.85 if deep else 4.69) * g(0, mid - 0.23, 17.0 * k, 15.4)
                + 1.64 * g(15 * k, mid, 7.21, 8.41)
            )
            if self.who == "Lead":
                nose += 2.66 * g(0.0, mid - 0.31, 14.447, 12.62) + 0.821 * g(
                    14.78, mid + 5.691, 6.13, 6.93
                )
            if self.who == "Host":
                nose = (
                    0.395 * nose
                    + 12.84 * g(0.0, mid + 1.44, 20.13, 15.82)
                    + 3.37 * g(14.37, mid + 2.87, 7.4, 8.96)
                )
                nose += 2.72 * g(0.0, mid - 9.0, 11.6, 17.13) - 0.712 * g(10.1, mid + 8.9, 6.63, 3.17)
            if self.age:
                nose += 2.73 * g(0.0, mid - 1.2, 17.63, 13.57) + 1.26 * g(18, mid + 4.23, 7.11, 7.642)
            if self.age:
                nose = (
                    0.287 * nose
                    + 15.11 * g(0, mid, 20.73, 15.31)
                    + 4.27 * g(0, mid - 12.0, 11.72, 20.8)
                )
                nose += 2.22 * g(0, mid + 6.0, 11.2, 8.0) + 1.27 * g(13.21, mid + 5.21, 7.93, 8.21)
                nose -= 0.819 * g(9.23, mid + 8.52, 6.98, 3.78)
            if deep:
                cheek += 2.46 * g(51.0, 36, 23.0, 16.3) + 1.38 * g(64, 22, 21, 12.75)
        mouth = 5.26 * g(0, self.Y, 36, 19) - 1.16 * g(0, self.Y + 16, 19, 6.3)
        mouth -= (2.812 if self.girl else 5.32) * g(self.M + 1, self.Y - 9, 5.8, 6.4)
        # A shallow S curve in profile: bridge to tip, philtrum,
        # vermilion, labiomental fold, then the front edge of the chin.
        if self.girl:
            nose = 0.697 * nose + 6.662 * g(0, mid + 1.45, 14.94, 12.21)
            nose += 3.18 * g(0, mid - 7.65, 12.44, 22.81) + 1.08 * g(12, mid + 4.21, 7.17, 7.4)
            nose += 2.218 * g(0, mid + 12.89, 14.72, 12.9) + 0.915 * g(14.78, mid + 4.21, 5.16, 7.8)
            mouth += 2.156 * g(0, self.Y - 0.44, 28.61, 16.83) - 0.965 * g(0, self.Y + 14, 17.21, 7.81)
            mouth -= 3.017 * g(0, 113.0, 35.24, 23.0) + 2.58 * g(0, 123, 37.0, 9.18)
            nose += 1.728 * g(0, mid + 6.0, 12.0, 5.6) - 0.57 * g(0, mid - 1.0, 5.0, 5.0)
            if self.bob:
                nose += 1.85 * g(1.0, mid + 0.3, 15.7, 13.43) + 1.293 * g(12.3, mid + 4.11, 5.83, 6.81)
                mouth -= 0.671 * g(0.0, self.Y, 22.0, 19.0)
                nose += 0.483 * g(0.0, mid - 8.5, 11.0, 8.11) - 2.692 * g(0.0, mid + 3.25, 10.28, 6.94)
                mouth += 2.318 * g(0.0, 105.0, 28.0, 10.13) - 1.18 * g(0.0, 121.0, 24.0, 8.46)
            if not self.bob:
                nose += 1.73 * g(0, mid - 0.17, 15.32, 14.74) + 1.34 * g(12, mid + 4.47, 6.4, 5.62)
                nose += 0.789 * g(0, mid - 8.0, 13.82, 9.2) - 2.423 * g(0.0, mid + 3.6, 11.62, 7.21)
                mouth += 1.674 * g(0.0, 102.0, 29.0, 9.61) - 0.988 * g(0.0, 119.0, 29.0, 7.86)
        elif not self.age and self.who != "Host":
            nose = (
                0.818 * nose
                + 5.23 * g(0, mid - 4.0, 15.76, 19.45)
                + 2.738 * g(0, mid + 5.0, 15.11, 11.81)
                + 0.84 * g(13.5, mid + 4.57, 8.21, 7.84)
            )
            mouth += 2.531 * g(0, self.Y + 0.3, 25.73, 14.91) - 1.18 * g(0, self.Y + 16.81, 18, 7.19)
            mouth -= 1.93 * g(0, 118.0, 31.71, 19.6)
            if self.who == "Lead":
                nose = nose * 0.831 + 2.37 * g(0, mid - 8.0, 16.26, 11.3)
            if self.who == "Junior":
                mouth += 4.37 * g(0, 111.0, 42, 14.11)
        return nose + cheek + mouth

    def calc(self, x, r, c):
        w, f, b = sample(self.skull, r)
        d = (b + f) * 0.5 + (f - b) * 0.5 * np.where(
            c < 0, c, np.maximum(0.0001, c) ** (0.769 - 0.073 * self.age)
        )
        return d + self.bulge(x, r) * smooth(c / 0.52)

    def front(self, x, r):
        w, _, _ = sample(self.skull, r)
        return self.calc(x, r, np.sqrt(weight(1 - (x / w) ** 2)))

    def skin_color(self, x, r, c=1):
        a = np.abs(x)

        def g(u, v, w, h):
            return gauss(a - u, w) * gauss(r - v, h) * smooth(c / 0.54)

        p = mix(
            self.tint,
            col("ff6041"),
            (0.584 if self.girl else 0.468) * g(self.W * 0.644, 38, 35, 27)
            + (0.147 if self.girl else 0.159) * g(0, self.Y * 0.61, 20, 15),
        )
        p = mix(p, col("d77154"), 0.338 * g(self.C, -6, 29, 26) + 0.081 * g(11, self.Y * 0.69, 9, 4))
        p = mix(p, col("f58e6a"), 0.21 * g(0, self.Y, 42, 24) + 0.21 * g(0, 119, 58, 23))
        p = mix(p, col("ffcf92"), 0.27 * g(0, -61, 45, 45))
        ymid = self.tip
        p = mix(
            p,
            col("da8250"),
            (0.173 if self.girl else 0.103) * g(10.2 * self.nose, ymid + 9, 9.85, 3.69)
            + 0.081 * g(18 * self.nose, ymid + 4, 4.13, 6.16),
        )
        p = mix(
            p,
            col("ffe8b7"),
            0.401 * g(2.6, ymid + 8.47, 5.76, 3.14) + 0.267 * g(13.2, ymid + 1.3, 4.61, 3.817),
        )
        p = mix(p, col("ffb976"), 0.316 * g(8.97, ymid + 11.0, 17.948, 4.382))
        p = mix(p, col("ffcf8c"), 0.439 * g(6.84, ymid - 4.5, 8.7, 4.44))
        if not self.girl:
            p = mix(p, col("ffe1a6"), 0.59 * g(4.38, ymid - 4.6, 6.51, 3.163))
            p = mix(p, col("f29462"), 0.271 * g(5.0, ymid + 5.0, 15.18, 6.711))
        if self.age:
            p = mix(
                p,
                col("bf6033"),
                0.337 * g(7, ymid + 8.0, 21.14, 7.54) + 0.251 * g(19.1, ymid + 5.0, 7.26, 10.11),
            )
            p = mix(p, col("c87346"), 0.351 * g(0, 117, 72, 23) + 0.114 * g(0, 69, 49, 9))
        if self.who in ("Lead", "Junior"):
            p = mix(p, col("a54523"), 0.321 * g(self.M + 0.84, self.Y - 10.61, 3.82, 2.93))
            p = mix(p, col("ac4d2b"), 0.236 * g(13.0, ymid + 8.73, 9.76, 3.21))
        if self.age or self.who == "Host":
            if self.who == "Host":
                p = mix(
                    p, col("c75633"), 0.26 * g(12.0, ymid + 6.6, 14.6, 4.43) + 0.133 * g(56, 42, 27, 17)
                )
            crease = gauss(r - 20 + (0.013 if self.age else 0.009) * (a - 37) ** 2, 1.98) * gauss(
                a - 37, 22
            )
            p = mix(p, col("a85134"), 0.633 * crease * smooth(c / 0.54))
            p = mix(p, col("ffb986"), 0.27 * g(34, 16, 20, 4))
        if self.girl:
            p = mix(p, col("ffdec1"), 0.74 * g(3.4, self.tip - 1.9, 4.6, 2.17))
            p = mix(
                p,
                col("963919"),
                (0.767 if self.bob else 0.558) * g(self.M + 0.51, self.Y - 8.86, 3.85, 2.93),
            )
        return p

    def surface(self):
        # Individual curves feed the skull and all boundaries. The orbit and
        # oral opening share vertices with their concentric supports.
        ang = np.linspace(-pi, pi, 192, endpoint=False)
        r = np.unique(
            np.r_[
                np.linspace(self.skull[0][0] + 1, -70, 17),
                np.linspace(-65, 101, 93),
                np.linspace(103, 130, 17),
                -44,
                33,
                39,
                43,
                47,
                55,
                92,
                103,
                110,
            ]
        )
        # Stop at this character's chin, including the pinched rings
        # before the pole. A single fixed row count left a dangling tip
        # on shorter jaws and an abrupt planar cap on longer ones.
        end = self.skull[-1][0]
        r = np.unique(
            np.r_[r[r < end - 2.0], end - 2.0, end - 0.846, end - 0.34, end - 0.129, end - 0.021]
        )
        r = r[:, None]
        w, _, _ = sample(self.skull, r)
        x = w * np.sin(ang)
        c = np.cos(ang)
        d = self.calc(x, r, c)
        tint = self.skin_color(x, r, c)
        # Bring the jaw hinge up and forward under the ear.
        v = r - (1.9 if self.girl else 3.8) * smooth((r - 63) / 53) * (1 - smooth(c / 0.86)) * smooth(
            (end - r) / 22
        )
        rows, n = x.shape
        mask = np.ones((rows - 1, n), bool)
        ids = np.arange(rows * n).reshape(rows, n)

        def opening(left, right, top, bottom):
            l = n // 2 + left
            h = n // 2 + right
            i = np.searchsorted(r[:, 0], top)
            j = np.searchsorted(r[:, 0], bottom)
            mask[i:j, l:h] = False
            return np.r_[ids[i, l:h], ids[i:j, h], ids[j, h:l:-1], ids[j:i:-1, l]]

        sockets = {}
        for side in [-1, 1]:
            edge = 36 if self.girl else 32
            sockets[side] = opening(*sorted([side * 3, side * edge]), -44, 33 if not self.age else 27)
        oral = opening(-24, 24, 43 if not self.age else 32, min(self.Y + 31, 110))
        faces = np.array(grid(rows, n)).reshape(rows - 1, n, 4)[mask].tolist()
        faces.extend([list(ids[0, ::-1]), list(ids[-1])])
        return vec(x, d, v).reshape(-1, 3), tint.reshape(-1, 3), faces, sockets, oral

    def eye_surface(self, u, r):
        # Elliptical cornea in a sheared frame, following the temporal slope.
        R = self.eye_radius
        return (
            self.ball
            - self.tilt * u
            + self.eye_depth * (np.sqrt(np.maximum(0, R * R - u * u - r * r)) - R)
        )

    def arc(self, c, t, blink=0, cheek=0):
        up = t < 0
        a = abs(t)
        # Endpoints at the medial canthus and the lash flick. The lower lid
        # comes up first with the cheek, forming a crescent in a laugh.
        inner = self.I
        outer = inner - 2 * self.dip
        line = (outer + inner) * 0.5 - self.dip * c
        top = line - (self.H + (outer + inner) * 0.5 - (5.8 if self.girl else 2.6) * c) * a**0.94
        lower = line + (self.B - (outer + inner) * 0.5 + 1.71 * c) * a**1.27
        arc = np.where(up, top, lower)
        arc -= cheek * np.where(up, -1.332, 6.34 if self.girl else 4.668) * a
        closed = line + a * (3.6 - (13.9 if self.age else 16.6) * cheek)
        v = arc + (closed - arc) * blink
        u = self.A * c
        return u, v

    def lid(self, outer, s, blink=0, cheek=0):
        # Adjacent facial loops run continuously from eye rim to temple.
        x0, _, z0 = outer.T
        ang = np.arctan2((z0 - 2) / 32, (s * x0 - self.C) / (self.A + 13))
        c, t = np.cos(ang), np.sin(ang)
        u, v = self.arc(c, t, blink, cheek)
        q = []
        rgb = []
        for f in [
            0.959,
            0.875,
            0.768,
            0.629,
            0.48,
            0.355,
            0.26,
            0.194,
            0.14,
            0.09,
            0.056,
            0.027,
            0.009,
            0,
            -0.018,
            -0.062,
            -0.12,
        ]:
            h = max(0, f)
            x = s * (self.C + u) * (1 - h) + h * x0
            z = v * (1 - h) + h * z0
            eye = self.eye_surface(s * x - self.C, z)
            front = self.front(x, z)
            rim = eye + 0.93 + 0.38 * blink
            tangent = 0.5 * (rim + front + np.sqrt((rim - front) ** 2 + 3.9))
            blend = smooth((h + 0.002) / 0.41)
            d = rim * (1 - blend) + tangent * blend
            d += gauss(h - 0.13, 0.13) * np.abs(t) * np.where(t < 0, 1.92, 1.332)
            d += min(f, 0) * 46
            # Prevent pinching along the outer boundary where the skull
            # normal turns toward the ear.
            d = (1 - smooth((h - 0.67) / 0.321)) * d + smooth((h - 0.67) / 0.321) * front
            q.append(vec(x, d, z))
            color = self.skin_color(x, z)
            skin_fall = gauss(h - 0.232, 0.153) * np.maximum(t, 0) * (0.197 if self.age else 0.076)
            color = mix(color, col("b45942"), skin_fall)
            if self.girl:
                color = mix(color, col("f48155"), gauss(h - 0.319, 0.094) * np.maximum(t, 0) * 0.394)
            tint = mix(col("ae5038"), col("ed9270"), smooth((t + 0.76) / 1.40))
            rgb.append(
                mix(
                    color,
                    tint,
                    weight(0.76 * (1 - smooth((h + 0.015) / 0.34)) + 0.21 * gauss(h, 0.035)),
                )
            )
        return np.array(q), np.array(rgb)

    def jaw_drop(self, x, d, z):
        w = smooth((z - (self.Y - 7)) / 35) * smooth((d + 56) / 138)
        return vec(0, -4.9 * w, (13.65 if not self.age else 10.4) * w)

    def lips(self, outer, jaw=0, smile=0, rounding=0, wide=0, asym=0):
        a, b, r = outer.T
        angle = np.arctan2((r - self.Y) / 29, a / (self.M + 12))
        c, t = np.cos(angle), np.sin(angle)
        v = abs(t)
        half = self.M + 2.56 * smile + 3.17 * wide + (0.79 if self.age else 1.61) * jaw - 21 * rounding
        rim_x = c * half
        corner = (
            self.Y
            - (6.07 + (5.43 + self.corner) * smile + 1.73 * wide - 4.8 * rounding)
            - jaw * (0.13 + self.corner * 0.39)
            + c * asym * 5.09
        )
        # Keep rounded vowels open laterally. A smile should not pull an
        # O up into two sharp corners when keys overlap on the soundtrack.
        corner += 1.047 * self.F + 0.79 + rounding * (5.1 + 15 * jaw + 3.91 * smile)
        center = self.Y + 0.843 - 0.19 * smile
        z = corner + (center - corner) * (1 - abs(c) ** (2.16 if self.girl else 2.37))
        z -= (1.54 if self.who == "Lead" else 1.11) * gauss(1 - abs(c), 0.093)
        if self.who in ("Lead", "Junior"):
            z -= (1.37 - 0.62 * jaw) * smile * gauss(abs(c) - 0.839, 0.239)
        z -= jaw * (1.0 - rounding) * gauss(c, 0.51) * weight(-t * 2.73) * (0.92 if self.girl else 0.56)
        z += 0.232 * t + 0.468 * gauss(c, 0.164) - 0.266 * gauss(abs(c) - 0.25, 0.19)
        z += jaw * (
            np.where(t < 0, -10.41, 33.83 * self.depth) * v ** (np.where(t < 0, 1.47, 2.39) * self.roll)
            + 2.11 * v * v * c * c
        )
        z -= jaw * weight(-t * 3) * 2.492 * gauss(c, 0.56)
        # A soft horseshoe instead of a flat line from tooth to tooth.
        z += jaw * (1.0 - rounding) * weight(-t * 2.9) * (2.78 - 4.93 * abs(c) ** 1.66)
        if self.girl:
            z += jaw * (1 - rounding) * (0.86 * c * c + 1.43 * v * weight(t * 4))
            z -= jaw * (1 - rounding) * 1.87 * gauss(abs(c) - 0.864, 0.269)
            z += 0.41 * t * v * (1.0 - jaw) * (1.0 - rounding)
            z -= 1.31 * smile * gauss(1 - abs(c), 0.095) * (1.0 - rounding)
        circular = self.Y + 1.32 + jaw * 11.23 + (2.0 + 23.01 * jaw) * t
        z = z * (1.0 - rounding) + rounding * circular
        rest = z.copy()
        for _ in range(4):
            rest = z - jaw * self.jaw_drop(rim_x, 120.0, rest)[:, 2]
        points = []
        paint = []
        for f in [
            0.966,
            0.885,
            0.79,
            0.69,
            0.606,
            0.525,
            0.45,
            0.38,
            0.32,
            0.26,
            0.21,
            0.159,
            0.116,
            0.083,
            0.053,
            0.024,
            0,
            -0.03,
            -0.065,
            -0.13,
            -0.29,
            -0.54,
            -0.81,
            -1,
        ]:
            h = max(f, 0)
            x = rim_x * (1 - h) + h * a
            row = rest * (1 - h) + h * r
            radius = weight(v * 2.2)
            # Soft roll at the vermilion border. The lip surfaces retreat
            # toward a closed buccal cavity behind the upper teeth.
            base = self.front(x, row)
            # Match the unposed outer rim exactly, including its jaw hinge.
            base += (b - self.front(a, r)) * smooth((h - 0.41) / 0.59)
            push = gauss(h - 0.133, 0.171) * (1.647 + 0.537 * t) * radius
            if self.girl:
                push = push * 0.74 + gauss(h - 0.161, 0.148) * (0.434 + 0.514 * t) * radius
            # The zygomaticus pulls the corners out and back, and compresses
            # the cheek above the crease. Its strength varies by character.
            corner_fold = gauss(h - 0.021, 0.314) * gauss(1 - abs(c), 0.093) * self.fold
            push -= corner_fold * (1.46 + 2.72 * smile + 1.96 * jaw) * (1.0 - 0.943 * rounding)
            # On a pursed vowel the mouth rolls forward as a continuous
            # oval. Carry its lower arc clear of the fixed crease on the
            # chin. Otherwise the far edge hooks inwards in profile.
            purse = rounding * smooth((0.71 - h) / 0.65)
            if rounding:
                dome = self.front(np.zeros_like(x), self.Y + 0.721 + 0 * x)
                extent = np.hypot(x - rim_x, row - rest)
                purse *= gauss(extent, 11.441)
                base += purse * (dome - base - 1.62 * c * c)
                push += purse * (2.852 + 2.87 * c * c + 1.63 * weight(t * 2.8))
                push += purse * gauss(h - 0.132, 0.16) * 1.33 * (1.0 - radius)
            elif self.girl:
                push -= 0.784 * gauss(h - 0.124, 0.17) * radius * gauss(c, 0.436)
            d = base + push + min(0, f) * 47
            pos = vec(x, d, row) + jaw * self.jaw_drop(x, base, row)
            pos[:, 1] += jaw * weight(-t * 2.6) * smooth((0.57 - h) / 0.45)
            if f < 0:
                pos[:, 2] -= f * t * (7 + 6 * jaw)
                pos[:, 0] += f * c * 3
            points.append(pos)
            clr = mix(
                self.skin_color(x, row),
                col(self.lip),
                (0.172 + (0.787 if self.girl else 0.468) * radius)
                * (1 - smooth((h - (0.166 if self.girl else 0.108)) / (0.242 if self.girl else 0.148))),
            )
            clr = mix(
                clr, col("58160d"), (0.964 - 0.149 * weight(t)) * (1 - smooth((f + 0.012) / 0.073))
            )
            if self.girl:
                clr = mix(clr, col("441600"), 0.83 * gauss(1 - abs(c), 0.081) * gauss(h - 0.02, 0.144))
                clr = mix(
                    clr,
                    col("fff3d2"),
                    0.379 * gauss(h - 0.14, 0.04) * gauss(c - 0.109, 0.138) * weight(t),
                )
                if self.bob:
                    clr = mix(
                        clr, col("5f1608"), 0.857 * gauss(1 - abs(c), 0.109) * gauss(h - 0.021, 0.133)
                    )
                    clr = mix(
                        clr,
                        col("ffd8a3"),
                        0.552 * gauss(h - 0.153, 0.071) * gauss(c + 0.11, 0.377) * weight(t),
                    )
                    clr = mix(
                        clr,
                        col("b84e35"),
                        0.623
                        * gauss(h - 0.005, 0.078)
                        * smooth((t - 0.141) / 0.631)
                        * smooth((f + 0.046) / 0.041),
                    )
            clr = mix(clr, col("b14021"), 0.39 * corner_fold)
            clr = mix(clr, col("391012"), 1 - smooth((f + 0.24) / 0.21))
            paint.append(clr)
        return np.asarray(points), np.asarray(paint)

    def face(self):
        vs, pigment, faces, sockets, oral = self.surface()
        vs = list(vs)
        colors = list(pigment)

        def stitch(rings, paint, edge):
            start = len(vs)
            ids = np.arange(start, start + rings.size // 3).reshape(rings.shape[:2])
            for ring in ids:
                faces.extend(np.stack((edge, np.roll(edge, -1), np.roll(ring, -1), ring), -1).tolist())
                edge = ring
            vs.extend(rings.reshape(-1, 3))
            colors.extend(paint.reshape(-1, 3))
            return ids

        lids = {}
        for s, edge in sockets.items():
            o = np.asarray(vs)[edge]
            ids = stitch(*self.lid(o, s), edge)
            lids[s] = o, ids
        o = np.asarray(vs)[oral]
        m = stitch(*self.lips(o), oral)
        i = len(vs)
        faces.extend([(a, b, i) for a, b in zip(m[-1], np.roll(m[-1], -1))])
        vs.append([0, 62, self.Y + 4])
        colors.append(col("300d11"))
        vs = np.asarray(vs)
        used, indices = np.unique([k for f in faces for k in f], return_inverse=True)
        lookup = np.zeros(len(vs), int)
        lookup[used] = np.arange(len(used))
        faces = [[int(lookup[i]) for i in f] for f in faces]
        ob = self.mesh(
            "Face | orbital and oral rings", vs[used], faces, self.peach, np.array(colors)[used], 0
        )
        x, d, r = vs.T

        def target(label, delta, expr=None, deps=None):
            return ctrlkey(ob, label, self.xyz((vs + delta)[used]), self.ctrl, expr, deps)

        for label in ["jaw", "smile", "round", "wide", "asym"]:
            mask = smooth((d - 15) / 70) * gauss(abs(x) - 56, 26) * gauss(r - 38, 26)
            if label == "jaw":
                delta = self.jaw_drop(x, d, r)
                delta[-1] = [0, 0, 11]
            elif label == "smile":
                # Smile compresses the cheek, raising the outer third
                # and pressing in at the lower nasolabial line.
                pinch = (
                    gauss(abs(x) - self.M - 3, 6.41) * gauss(r - self.Y + 10.2, 9.75) * smooth(d / 81.0)
                )
                delta = vec(
                    1.74 * np.sign(x) * mask, 3.68 * mask - 0.81 * pinch, -4.332 * mask - 0.84 * pinch
                )
                for _, ids in lids.values():
                    delta[ids] *= np.linspace(1, 0, len(ids))[:, None, None] ** 2
            else:
                delta = np.zeros_like(vs)
            # The cheek travels across the orbital / oral boundary. Preserve
            # its displacement up to the inner rings or the edge pulls into
            # a visible step in grazing light when smiling.
            offset = (
                delta[m] * smooth((np.arange(len(m))[::-1, None, None] - 13.0) / 8)
                if label == "smile"
                else 0.0
            )
            delta[m] = (
                self.lips(o, **{("rounding" if label == "round" else label): 1})[0] - vs[m] + offset
            )
            k = target(label, delta)
            if label == "asym":
                k.slider_min = -1
        # Correct lip contact at wide-open vowels and puckering.
        for a, b in [("jaw", "rounding"), ("jaw", "smile"), ("jaw", "wide"), ("smile", "rounding")]:
            delta = np.zeros_like(vs)
            delta[m] = (
                self.lips(o, **{a: 1, b: 1})[0]
                - self.lips(o, **{a: 1})[0]
                - self.lips(o, **{b: 1})[0]
                + vs[m]
            )
            bname = b if b != "rounding" else "round"
            target(a + " + " + bname, delta, a + "*" + bname, a + " " + bname)

        def lid_pose(blink, cheek):
            result = vs.copy()
            for s, (outer, ids) in lids.items():
                result[ids] = self.lid(outer, s, blink, cheek)[0]
            return result

        self.blink_keys(ob, vs, lid_pose, used)
        # The brow pad and glabella travel with the hairline of the brow.
        amp = gauss(abs(x) - self.C, 33) * gauss(r + 48, 18) * smooth(d / 85)
        brow = vec(0, -1.32 * amp, -7.7 * amp)
        for _, ids in lids.values():
            brow[ids] *= np.linspace(1, 0, len(ids))[:, None, None] ** 2
        key = target("Brow pad", brow, "brows", "brows")
        key.slider_min = -1

    def blink_keys(self, ob, vs, pose, used=None):
        def add(label, delta, expression):
            q = vs + delta
            if used is not None:
                q = q[used]
            ctrlkey(ob, label, self.xyz(q), self.ctrl, expression, "blink cheek")

        # In-between shapes wrap the cornea; the last shape has zero aperture.
        up = pose(0, 1) - vs
        add("Squint", up, "cheek")
        for i in range(1, 5):
            w = i / 4.0
            shut = pose(w, 0) - vs
            f = f"max(0,1-abs(4*blink-{i}))"
            add("Shut %d" % i, shut, f)
            add("Laugh %d" % i, pose(w, 1) - vs - shut - up, f + "*cheek")

    def eye(self, s):
        tag = ".L" if s == 1 else ".R"
        r = self.eye_radius
        size = self.R
        shear = np.eye(3)
        shear[1, 1] = self.eye_depth
        shear[1, 0] = s * self.tilt
        u, w, v = np.linalg.svd(shear)
        if np.linalg.det(u) < 0:
            u[:, 0] *= -1
            v[0] *= -1
        orbit = blank(
            "Orbit" + tag, self.parent, self.xyz([s * self.C, self.ball - r * self.eye_depth, 0])
        )
        orbit.scale = w
        orbit.rotation_euler = Matrix(u).to_euler()
        axis = blank("Axes" + tag, orbit)
        axis.rotation_euler = Matrix(v).to_euler()
        iris = blank("Gaze" + tag, axis)
        driver(iris, "rotation_euler", self.ctrl, f"look_x*.365-({s*.038})", "look_x", 2)
        driver(
            iris,
            "rotation_euler",
            self.ctrl,
            (
                "-look_up*.285-.041"
                if self.bob
                else "-look_up*.285-.019" if self.girl else "-look_up*.285+.006"
            ),
            "look_up",
            0,
        )
        theta = np.linspace(0, pi * 2, 76, endpoint=False)[None]
        phi = np.linspace(0.0001, 1.0, 30)[:, None] * np.arcsin(
            (1.033 + 0.14 * weight(-np.cos(theta))) * self.A / r
        )

        def sphere(a, b):
            return vec(np.sin(a) * np.cos(theta) * b, np.cos(a) * b, np.sin(a) * np.sin(theta) * b)

        self.panel("Sclera" + tag, sphere(phi, r), self.sclera, caps=False, parent=axis, sub=0)
        rho = np.array(
            [
                0.0005,
                0.3,
                0.445,
                0.467,
                0.502,
                0.515,
                0.558,
                0.603,
                0.662,
                0.723,
                0.776,
                0.828,
                0.85,
                0.89,
                0.932,
                0.963,
                0.995,
                1.007,
            ]
        )[:, None]
        sun = np.maximum(0, np.sin(theta))
        val = (
            0.158
            + 0.423 * sun
            + 0.052 * np.sin(56 * theta + 0.26 * rho)
            + 0.11 * np.sin(27 * theta + 4.55 * rho)
        )
        amber = mix(col("361309"), col("7c3f20"), weight(val))
        amber = mix(amber, col("ba713e"), 0.352 * gauss(rho - 0.699, 0.215) * sun**2)
        color = mix(amber, col("240f0b"), smooth((rho - 0.753) / 0.214))
        color = mix(color, col("140809"), 1 - smooth((rho - 0.473) / 0.103))
        depth = r + 0.11 + 1.01 * (1 - rho * rho)
        self.panel(
            "Limbus | chestnut" + tag,
            sphere(np.arcsin(rho * size / depth), depth),
            self.iris,
            color,
            sub=1,
            parent=iris,
            caps=False,
            flip=False,
        )
        for ax, az, rad in [(0.255, -0.376, 0.135), (-0.532, 0.457, 0.023)]:
            x, z = ax * size, az * size
            d = np.sqrt((r + 0.855) ** 2 - x * x - z * z)
            self.oval(
                "Corneal glint" + tag,
                [x, d + 0.165, z],
                [rad * size, rad * size * 0.49, rad * size],
                self.glint,
                parent=iris,
                rows=9,
                cols=12,
            )

        # Moving dark liner and separate tapering cilia ride the upper rim.
        def liner(blink=0, cheek=0):
            angle = np.linspace(-pi, 0, 69)[None]
            c = np.cos(angle)
            t = np.sin(angle)
            u, z = self.arc(c, t, blink, cheek)
            f = np.array([-0.22, -0.05, 0.32, 0.84, 1.13])[:, None]
            width = (1.18 + abs(t) ** 0.71 * (2.16 + 2.15 * c)) * (
                (1.666 + 0.496 * blink)
                if self.girl
                else (0.957 + blink * (0.762 if self.age else 0.556))
            )
            if self.age:
                width = width * (1 - 0.716 * blink) + (0.83 + 4.67 * abs(t) ** 0.85) * (0.716 * blink)
            d = self.eye_surface(u, z) + 2.19 + 0.66 * blink + 2.3 * np.sin(pi * f * 0.72)
            return vec(s * (u + self.C), d, z - f * width)

        v = liner()
        ob = self.panel("Upper lid margin" + tag, v, self.lash, sub=1, loop=False, flip=s < 0)
        self.blink_keys(ob, v, liner)
        if self.girl:

            def lashes(blink=0, cheek=0):
                margin = liner(blink, cheek)
                groups = []
                for a in [32, 38, 44, 49, 54, 59, 63, 65]:
                    root = margin[2, a] + [0, 1.69, -0.18 - 1.01 * blink]
                    k = (a - 31) / 34
                    f = np.linspace(0, 1, 7)
                    off = vec(
                        s * (4.16 * k + 10.57 * k * k) * f,
                        (12.7 + 2.7 * k) * f + 1.9 * np.sin(pi * f),
                        -(13.94 - 2.51 * k) * f**1.22 + 2.9 * f * blink,
                    )
                    groups.append(
                        tube(
                            root + off,
                            (1.071 + 1.436 * k**3) * (1.045 - f**1.18),
                            6,
                            axis=(1, 0, 0),
                            depth=0.63,
                        )
                    )
                return np.stack(groups).reshape(-1, 3)

            vs = lashes()
            fs = []
            for i in range(len(vs) // 42):
                fs.extend([[k + i * 42 for k in f] for f in grid(7, 6, True, True)])
            ob = self.mesh("Lash fan" + tag, vs, fs, self.lash, sub=1)
            self.blink_keys(ob, vs, lashes)
        if self.girl:
            crease = material("Orbital fold", "ad4924", 0.61, 0.11)

            def fold(blink=0, cheek=0, lower=False):
                angles = np.linspace(0, 1, 35)
                th = (1 if lower else -1) * pi * (0.119 + (0.53 if lower else 0.682) * angles)
                c, t = np.cos(th), np.sin(th)
                u, z = self.arc(c, t, blink, cheek)
                fall = np.sin(angles * pi) ** 0.52
                shift = 0.83 if lower else -9.24
                v = z + shift * fall
                x = s * (self.C + u)
                eye = self.eye_surface(u, v) + 0.93 + 0.38 * blink
                if lower:
                    d = eye + 1.524 + fall * 0.432
                else:
                    skin = self.front(x, v)
                    d = np.maximum(eye + 1.8, skin + 1.94 * abs(t)) + 0.587 * fall
                d -= blink * 5.5
                return tube(vec(x, d, v), 0.086 + (0.786 if lower else 0.811) * fall, 6, (0, 1, 0))

            for lower in [True, False]:

                def arc(b, k):
                    return fold(b, k, lower)

                vs = arc(0, 0)
                ob = self.panel("Lower lid" if lower else "Crease", vs, crease, caps=True, sub=1)
                self.blink_keys(ob, vs, arc)

            def wing(blink=0, cheek=0):
                f = np.array([0, 0.3, 0.59, 0.89, 1.04])
                u, z = self.arc(np.cos(f * 0.28), -np.sin(f * 0.28), blink, cheek)
                d = self.eye_surface(u, z) + 2.93
                root = vec(s * (self.C + u - 0.47 - blink), d, z + 0.39 - 1.39 * blink)
                tip = root[0] + [(9.98 + 2.93 * blink) * s, 6.73, -3.19 + blink * 1.77]
                t = np.linspace(0, 1, 9)[:, None]
                q = mix(root[None], tip, t)
                q[:, :, 2] += np.sin(t * pi) * 1.23
                return q

            vs = wing()
            ob = self.panel("Flick", vs, self.lash, sub=1, loop=False, flip=s < 0)
            self.blink_keys(ob, vs, wing)

    def eyebrow(self, s):
        # Light taper at both ends, with a different pitch for each character.
        tip = {"Bob": -37, "Pony": -38, "Lead": -29, "Junior": -36, "Host": -31, "Senior": -28}[
            self.who
        ]
        inner = (
            (-45.4 if self.bob else -44.6)
            if self.girl
            else (-35.5 if self.who in ("Senior", "Host") else -41)
        )
        offset = {"Junior": -3, "Senior": -4, "Host": -4}.get(self.who, 0)
        w = (
            (4.941 if self.bob else 5.42)
            if self.girl
            else (6.13 if self.who in ("Lead", "Junior") else 6.21)
        )
        f = np.linspace(0, 1, 29)
        x, r, b = sample(
            [
                (0, 11.8, inner, 0.043),
                (0.156, 18, inner - 2, 0.697),
                (0.37, 35, inner - 5, 1),
                (0.61, 52, inner - 6, 0.79),
                (0.78, 63, inner - 4, 0.47),
                (1, 76 if self.girl else 70, tip, 0.015),
            ],
            f,
        )
        r = r + offset - (6.034 if self.girl else 6.19) * np.sin(pi * f) ** 2.21 + 7.086 * f**1.43
        if self.who == "Senior":
            r += 6.64 + 10.91 * f - 5.74 * np.sin(pi * f)
            x += 3.11 * smooth((0.414 - f) / 0.39)
            b += 0.261 * gauss(f - 0.092, 0.123)
        if self.who == "Lead":
            r += 2.96 * (1.0 - f) ** 4 - 0.98 * np.sin(pi * f)
            x += 1.83 * smooth((0.37 - f) / 0.36)
            b += 0.156 * gauss(f - 0.997 * 0.121, 0.149)
        if self.who == "Host":
            r += 9.47 * f + 4.46 - 1.68 * gauss(f - 0.632, 0.36)
            b += 0.146 * gauss(f - 0.401, 0.251)
            x += 3.22 * smooth((0.51 - f) / 0.49)
            b += 0.245 * gauss(f - 0.07, 0.197)

        def arch(k):
            z = r - k * (11.4 - 6.7 * f)
            d = self.front(x, z) + 1.0
            return tube(vec(s * x, d, z), b * w, 10, (0, 1, 0), 0.49)

        vs = arch(0)
        ob = self.panel("Brow arch", vs, self.brow, caps=True, sub=1)
        for side in (-1, 1):
            ctrlkey(
                ob,
                "Raise" if side > 0 else "Lower",
                self.xyz(arch(side)),
                self.ctrl,
                f"max(0,({side})*(brows+({s*.28})*asym))",
                "brows asym",
            )
        # Fine brow hairs share the raised and lowered poses of the pad.
        if self.detail:
            rng = np.random.default_rng(33 + s)
            ids = rng.integers(0, len(x) - 3, 183)
            phi = rng.uniform(-1.27, 1.13, len(ids))
            change = rng.uniform(-0.38, 0.35, len(ids))
            offs = phi[:, None] + (change[:, None] - 0.64 * phi[:, None]) * np.linspace(0, 1, 5)
            span = ids[:, None] + np.linspace(0, 3, 5, dtype=int)
            tip = np.array([0.061, 0.316, 0.229, 0.127, 0.021])[None]

            def hairs(k):
                dx = x[span] + np.linspace(-2.63, 1.92, 5)[None]
                dy = r[span] - k * (11.4 - 6.7 * f[span]) + 1.183 * w * b[span] * np.sin(offs)
                depth = self.front(dx, dy) + 1.24 + w * b[span] * 0.516 * np.cos(offs)
                p = vec(s * dx, depth, dy)
                t = np.linspace(0, 2 * pi, 5, endpoint=False)
                return (p[:, :, None] + tip[:, :, None, None] * vec(0, np.sin(t), np.cos(t))).reshape(
                    -1, 3
                )

            fs = (np.arange(len(ids))[:, None, None] * 25 + np.asarray(grid(5, 5, True))[None]).reshape(
                -1, 4
            )
            mat = material("Brow detail", col(self.hue) * 1.552, 0.62, 0.116)
            ob = self.mesh("Brow feathering", hairs(0), fs.tolist(), mat, recalc=False)
            for side in (-1, 1):
                ctrlkey(
                    ob,
                    "Arch" if side > 0 else "Relax",
                    self.xyz(hairs(side)),
                    self.ctrl,
                    f"max(0,({side})*(brows+({s*.28})*asym))",
                    "brows asym",
                )

    def ear(self, s):
        a = np.linspace(0, 2 * pi, 40, endpoint=False)[None]
        f = np.array(
            [
                0.018,
                0.19,
                0.32,
                0.446,
                0.529,
                0.61,
                0.679,
                0.72,
                0.77,
                0.82,
                0.917,
                0.992,
                0.975,
                0.84,
                0.63,
                0.07,
            ]
        )[:, None]
        form = np.array([4, 5, 10, 12, 11, 9, 11, 14, 18, 19, 18, 12, 6, 1, -4, -9])[:, None]
        u = 24.8 * f * np.cos(a) - 6.2 * f * np.sin(a)
        r = 34.7 + 33.95 * f * np.sin(a)
        extra = (2.31 if self.bob else 2.1) if self.girl else 0
        x = self.W + 1.62 + extra + 2.71 * self.age + 0.719 * u + 0.732 * (form - 6)
        d = (22.21 if self.girl else 26.86) + extra - 0.812 * u + 0.637 * (form - 6)
        forward = -9.68 if self.age else -4.13 if self.who == "Host" else 0.0
        lateral = 6.83 if self.age else 4.47 if self.who == "Host" else 0.0
        if self.bob:
            x -= 0.139 * u + 2.12
            r = 36.0 + 0.94 * (r - 34.7)
            d -= 2.14
        if self.who == "Pony":
            x -= 0.161 * u + 3.04
            r = 36.31 + 0.91 * (r - 34.7)
            d -= 0.96
        d += forward
        x += lateral
        shade = weight(0.81 * gauss(f, 0.58) + 0.125 * (1 - smooth((f - 0.5) / 0.4)))
        color = mix(self.tint, col("bf452d"), shade + 0 * a)
        self.panel("Pinna", vec(s * x, d, r), self.peach, color, sub=1, caps=True)
        self.oval(
            "Lobe",
            (s * (self.W + 0.671 + extra + lateral), 26 + extra + forward, 56),
            (9.92, 10.07, 10.83),
            self.skinmat,
        )
        self.oval(
            "Tragus",
            (s * (self.W + 2.05 + extra + lateral), 32.55 + extra + forward, 38.5),
            (4.32, 4.43, 7.17),
            self.skinmat,
        )
        if self.girl:
            mat = material(
                "Pearl" if self.bob else "Gold",
                "fff1e8" if self.bob else "ffb526",
                0.228,
                0.36,
                metal=0.18 if self.bob else 0.833,
                coat=0.375,
                emit=0.061 if self.bob else 0.205,
            )
            cx = self.W + 1.61 + extra
            if self.bob:
                self.oval("Pearl ear stud", (s * cx, 36 + extra, 63), (8.86, 8.46, 8.86), mat)
            else:
                self.oval("Gold ear stud", (s * cx, 39.4 + extra, 57.91), (4.82, 4.44, 5.23), mat)
                for k in range(5):
                    t = k * 2 * pi / 5
                    self.oval(
                        "Petal",
                        (s * (cx + 3.733 * np.cos(t)), 40.59 + extra, 63.74 + 3.71 * np.sin(t)),
                        (3.697, 3.694, 4.12),
                        mat,
                        sub=0,
                        rows=9,
                        cols=12,
                    )

    def naris(self, s):
        f = np.linspace(0, 1, 13)
        x = (5.96 + 7.96 * f) * self.nose
        z = self.tip + 8.41 - 1.96 * np.sin(f * pi) - 0.34 * f
        p = vec(x * s, self.front(x, z) + 0.28, z)
        self.tube(
            "Naris",
            p,
            0.29 + (1.088 if self.age else 0.756 if self.girl else 0.839) * np.sin(f * pi) ** 0.65,
            self.nostril,
            1,
            6,
        )

    def oral(self):
        tooth = material(
            "Milk glass | enamel", "ffebd2", 0.343, 0.176, sss=0.131, emit=0.459 if self.girl else 0.348
        )
        tongue = material(
            "Tongue", "cf5848", 0.495, 0.217, sss=0.161, emit=0.307 if self.girl else 0.264
        )
        # A curved upper arcade. Near-contiguous incisors, softer scallops at the corners.
        xs = np.linspace(-self.M * 1.361, self.M * 1.361, 98)[:, None]
        a = np.linspace(0, 2 * pi, 20, endpoint=False)[None]
        low = (
            self.Y
            - 0.033 * self.M
            - 4.98 * (xs / self.M) ** 2
            - (0.619 if self.girl else 1.481) * np.cos(pi * xs / 14.67) ** 14
            + 0.41 * np.sin(np.pi * xs / 30.0)
        )
        if self.bob:
            low -= 0.829 + 0.47 * np.sin(np.pi * xs / 30.0)
        tall = 13.0
        z = low - 0.5 * tall + 0.5 * tall * np.sign(np.sin(a)) * abs(np.sin(a)) ** 0.43
        d = (
            116.2
            + (7.46 if self.who in ("Senior", "Host") else 0.73)
            - 0.01162 * xs**2
            + 2.682 * np.cos(a)
            - (0.544 if self.girl else 0.926) * np.cos(pi * xs / 14.67) ** 16
        )
        teeth = self.panel("Maxillary arcade", vec(xs, d, z), tooth, sub=1, caps=True)
        # A short vowel shows the front teeth before the jaw drops all
        # the way. The labials seal them and /o/ and /u/ cover them.
        ctrlkey(
            teeth,
            "Vowel clearance",
            self.xyz(vec(xs, d - 4.32, z - 10.23)),
            self.ctrl,
            "round",
            "round",
        )
        ctrlkey(
            teeth,
            "Dental show",
            self.xyz(vec(xs, d + 0.16, z + 3.07)),
            self.ctrl,
            "min(1,jaw*5)*(1-jaw*.79)*(1-round)*(1-.18*blink)",
            "jaw round blink",
        )
        tongue_p = ball(
            [0, 109 if self.who in ("Senior", "Host") else 97, self.Y + (15.42 if self.girl else 13.0)],
            [34.7, 15.4, 12.16 if self.girl else 11.07],
            20,
            32,
        )
        tongue_p[:, :, 2] += 1.027 * gauss(tongue_p[:, :, 0], 4.33)
        ob = self.panel("Tongue", tongue_p, tongue, sub=1, caps=True)
        ctrlkey(ob, "Lower", self.xyz(tongue_p + [0, -2.3, 11.96]), self.ctrl, "jaw", "jaw")
        ctrlkey(
            ob,
            "Articulate",
            self.xyz(tongue_p + [0, 1.6, -5.42]),
            self.ctrl,
            "min(1,jaw*5)*(1-jaw)*(1-round*.69)",
            "jaw round",
        )
        # A recessed warm bounce at the back of the oral cavity. The fall-off
        # darkens the occlusion under the upper teeth at every opening.
        t = np.linspace(0, 1, 27)[:, None]
        u = np.linspace(-1, 1, 43)[None]
        z = (self.Y - 22) + t * 59
        q = vec(u * (self.M + 3), 81.1 - 11 * u * u, z)
        pigment = mix(col("30090b"), col("bb3926"), 0.94 * smooth((t - 0.122) / 0.767) * gauss(u, 1.19))
        bounce = material("Palate | transmitted red", "80241c", 0.63, 0.13, paint=True)
        tree = bounce.node_tree
        bs = tree.nodes.get("Principled BSDF")
        tree.links.new(
            next(n for n in tree.nodes if n.type == "VERTEX_COLOR").outputs[0],
            bs.inputs["Emission Color"],
        )
        bs.inputs["Emission Strength"].default_value = 1.181
        ob = self.panel("Back of oral cavity", q, bounce, pigment, loop=False)
        ob.visible_diffuse = False

    def glasses(self):
        from eyewear import glasses

        glasses(self)
