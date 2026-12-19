"""Registration marks on the front / profile / rear production boards.
In order: centre of hair, half span and crown row for each view, then eye
row, chin, outer cheek width, eyes, nose, lip, front part and nape.
The last counts are in PNG pixels. Depth is measured on the right-facing profile.
"""

import bpy
import numpy as np
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MARKS = {
    "Lead": ((241, 93, 22), (623, 91, 22), (1071, 92, 22), 142, 226, 110, 48, 173, 190, 271, 224),
    "Junior": ((252, 98, 15), (644, 99, 15), (1056, 96, 15), 135, 210, 102, 45, 161, 176, 246, 207),
    "Senior": (
        (282, 104, 17),
        (711, 88, 16),
        (1254, 102, 16),
        143,
        247,
        154,
        54,
        168,
        191,
        313,
        220,
    ),
    "Bob": ((309, 103, 20), (726, 99, 20), (1228, 101, 20), 135, 206, 106, 54, 161, 177, 294, 214),
    "Pony": ((299, 76, 15), (764, 77, 16), (1239, 77, 15), 119, 188, 101, 46, 146, 160, 291, 177),
    "Host": ((295, 80, 15), (725, 83, 15), (1239, 79, 15), 129, 222, 131, 48, 152, 173, 302, 199),
}
# Front and rear armscye half widths and chest depth, front and rear waist
# half widths, waist and hem levels. Sleeve volume is separate from the chest.
CUT = {
    "Lead": (117, 116, 80, 84, 87, 449, 627),
    "Junior": (112, 117, 76, 86, 89, 504, 612),
    "Senior": (145, 146, 118, 134, 134, 443, 630),
    "Bob": (76, 75, 65, 57, 57, 404, 756),
    "Pony": (77, 78, 63, 62, 63, 421, 945),
    "Host": (145, 148, 105, 120, 121, 487, 742),
}
# Fringe contour (front view), from the left temple to the right temple
EDGE = {
    "Lead": [
        (158, 144),
        (181, 132),
        (205, 110),
        (235, 83),
        (260, 76),
        (287, 83),
        (307, 128),
        (327, 145),
    ],
    "Junior": [
        (161, 132),
        (195, 123),
        (217, 81),
        (246, 69),
        (262, 117),
        (270, 80),
        (299, 109),
        (338, 146),
    ],
    "Senior": [
        (184, 149),
        (205, 139),
        (233, 85),
        (268, 70),
        (301, 68),
        (326, 75),
        (352, 105),
        (364, 153),
    ],
    "Bob": [
        (220, 177),
        (255, 137),
        (276, 102),
        (292, 78),
        (312, 116),
        (316, 91),
        (333, 115),
        (350, 120),
        (373, 141),
        (399, 186),
    ],
    "Pony": [
        (226, 127),
        (247, 102),
        (282, 63),
        (300, 59),
        (318, 101),
        (328, 78),
        (353, 101),
        (371, 136),
    ],
    "Host": [(221, 123), (246, 89), (277, 75), (335, 68), (356, 98), (371, 130)],
}


def board(who):
    path = ROOT / "refs" / (who + ".png")
    image = bpy.data.images.load(str(path))
    w, h = image.size
    buf = np.empty((h, w, 4), "f")
    image.pixels.foreach_get(buf.ravel())
    bpy.data.images.remove(image)
    return buf[::-1, :, :3].copy()


def outline(img, guide, eye, who, view):
    # March in from the margins to measure colour silhouettes on both sides.
    cx, half, top = guide
    bg = img[:eye, 5:25].mean((0, 1))
    rows = np.arange(top + 2, eye)
    x = np.arange(cx - half - 6, cx + half + 7)
    window = img[rows[:, None], x]
    solid = np.linalg.norm(window - bg, axis=2) > 0.21
    a = x[solid.argmax(1)]
    b = x[len(x) - 1 - solid[:, ::-1].argmax(1)]
    widths = np.where(solid.any(1), (b - a) / 2.0, 0)
    # Do not use the ponytail or chef's knot as a measure of scalp thickness.
    return np.clip(np.percentile(widths, 86), 0.82 * half, half * 1.015)
