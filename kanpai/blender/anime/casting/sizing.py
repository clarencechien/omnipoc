"""Neutral positions in the pixels of the six turnarounds, never screen coordinates in a shot."""

from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class Block:
    height: float
    crown: int
    floor: int
    eye: int
    chin: int
    ear: int
    nape: tuple
    chest: tuple
    waist: tuple
    shoulder: tuple
    elbow: tuple
    wrist: tuple
    hip: tuple
    knee: tuple
    ankle: tuple
    palm: float
    neck: float
    arm: tuple
    calf: tuple

    def __post_init__(self):
        for name in ("shoulder", "elbow", "wrist", "hip", "knee", "ankle"):
            object.__setattr__(self, name, np.asarray(getattr(self, name), float))
        for name in ("nape", "chest", "waist"):
            object.__setattr__(self, name, np.array([0, *getattr(self, name)], float))

    @property
    def unit(self):
        return self.height / (self.floor - self.crown)

    @property
    def zoom(self):
        return (self.chin - self.eye) / 130.0

    @property
    def head(self):
        return np.array([0.0, self.ear, self.eye])

    @property
    def pivot(self):
        return np.array([0.0, self.ear + 0.0, self.eye + 62 * self.zoom])

    @property
    def pelvis(self):
        return self.hip * [0, 1, 1]

    @property
    def ground(self):
        return np.array([0.0, self.ankle[1], self.floor])


# (x, depth, row) of the joint centre. The turnarounds have different canvas
# sizes, aspect ratios, scarf and shoe heights. Depth is measured from the
# profile's central axis. A wrist here is the radiocarpal joint, not a prop.
CHART = {
    "Bob": Block(
        1.625,
        19,
        1005,
        135,
        207,
        4,
        (2, 240),
        (6, 315),
        (12, 404),
        (76, -5, 277),
        (101, -10, 396),
        (125, 8, 520),
        (39, 4, 492),
        (33, 2, 740),
        (21, -9, 920),
        95,
        23.3,
        (21, 18, 16, 11.15),
        (31, 29, 14.6),
    ),
    "Pony": Block(
        1.663,
        14,
        1008,
        119,
        188,
        12,
        (12, 222),
        (16, 301),
        (26, 421),
        (75, 1, 271),
        (89, 3, 384),
        (111, 16, 507),
        (42, 15, 504),
        (42, 16, 733),
        (40, 5, 936),
        98,
        22.54,
        (21, 17, 15, 10.5),
        (32, 28, 16),
    ),
    "Lead": Block(
        1.811,
        21,
        1173,
        143,
        227,
        7,
        (4, 259),
        (11, 360),
        (22, 505),
        (101, -1, 324),
        (121, -5, 466),
        (140, 25, 626),
        (45, 15, 597),
        (50, 11, 851),
        (52, -5, 1091),
        108,
        31.1,
        (26.4, 20, 22, 15.33),
        (38, 31, 19.4),
    ),
    "Junior": Block(
        1.776,
        17,
        1166,
        134,
        210,
        12,
        (8, 250),
        (10, 367),
        (18, 487),
        (101, 0, 304),
        (118, 3, 449),
        (137, 23, 604),
        (46, 8, 581),
        (51, 0, 837),
        (54, -16, 1091),
        108,
        29.9,
        (25.6, 19.74, 21, 15.21),
        (37, 31, 18.6),
    ),
    "Senior": Block(
        1.686,
        18,
        1009,
        143,
        253,
        -8,
        (2, 263),
        (17, 362),
        (36, 482),
        (128, -1, 337),
        (167, -2, 455),
        (192, 34, 583),
        (62, 22, 559),
        (69, 18, 768),
        (71, -3, 938),
        106,
        46,
        (34, 30, 32, 23.8),
        (47, 43, 24),
    ),
    "Host": Block(
        1.768,
        13,
        1013,
        128,
        221,
        -2,
        (1, 241),
        (9, 338),
        (20, 479),
        (133, -2, 304),
        (177, -2, 436),
        (196, 23, 561),
        (65, 10, 550),
        (77, 2, 748),
        (86, -10, 935),
        109,
        52,
        (42, 40, 41, 24.8),
        (46, 41, 23),
    ),
}
