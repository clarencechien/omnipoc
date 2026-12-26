"""28d at the long table. Fixed floor marks and a 25 Hz, five-angle camera.

All six rigs stay in the room and in every ray type for the entire take.
Distances are metres, the third value of each floor mark is yaw in degrees.
"""

import numpy as np

from izakaya_lens import ALL
from joints import rigid, smooth, unit, zr

# Solve the closest approach in each pair with a constant yaw and a floor
# translation. Do not key a root to drag two mugs together. The existing toe
# plants, handle grip, skin, fabric, hair and beer all travel as one body.
MARKS = {
    "Bob": (-1.655738, 0.379976, 54.0),
    "Senior": (-0.969662, 0.748088, -12.0),
    "Junior": (-0.378552, 0.954859, 20.0),
    "Lead": (0.396552, 0.821141, -35.0),
    "Pony": (0.994304, 0.666741, 5.0),
    "Host": (1.800569, 0.245138, -79.0),
}

# Filming order differs from seating order. Each close two-shot holds
# through the approach. Bob's eyes open again before the third reverse.
PAIRS = (
    ("Junior", "Lead"),
    ("Bob", "Senior"),
    ("Pony", "Host"),
)
CUTS = (
    ("invite", 1, 30, ALL),
    ("centre", 31, 59, PAIRS[0]),
    ("left", 60, 80, PAIRS[1]),
    ("right", 81, 106, PAIRS[2]),
    ("together", 107, 146, ALL),
)

# Each knot contains camera X/Y/Z, the aim point X/Y/Z and focal length.
# Follow the eyes and mugs with the focus plane, leaving headroom for the
# lopsided laughs and space at the bottom for both lines of the song.
LENSES = {
    "invite": (
        (-0.228, -3.715, 1.565, 0.016, 0.316, 1.097, 35.46),
        (-0.032, -3.534, 1.399, 0.028, 0.325, 1.149, 34.357),
        4.92,
    ),
    "centre": (
        (0.204, -1.686, 1.724, 0.009, 0.548, 1.379, 52.46),
        (0.139, -1.349, 2.142, 0.001, 0.468, 1.489, 51.54),
        5.7,
    ),
    "left": (
        (-0.471, -1.744, 1.813, -1.257, 0.227, 1.326, 53.28),
        (-0.506, -1.673, 1.664, -1.228, 0.239, 1.336, 53.38),
        5.87,
    ),
    "right": (
        (0.402, -1.619, 1.756, 1.24, 0.266, 1.388, 53.68),
        (0.631, -1.585, 1.813, 1.217, 0.273, 1.39, 51.95),
        6.05,
    ),
    "together": (
        (-0.059, -3.358, 2.29, 0.023, 0.326, 1.207, 34.08),
        (0.274, -3.562, 2.526, 0.042, 0.312, 1.115, 35.044),
        4.17,
    ),
}


def world(name):
    x, y, yaw = MARKS[name]
    return rigid(zr(np.deg2rad(yaw)), np.array([x, y, 0.0]))


def view(tick):
    frame = int(np.floor(tick + 0.5))
    for row in CUTS:
        if row[1] <= frame <= row[2]:
            return row
    raise ValueError(f"Frame {tick} is outside 28d")


def mark(tick):
    # izakaya_stage uses the fourth value to control visibility. The
    # camera can focus on two faces without removing their neighbours.
    return (*view(tick)[:3], ALL)


def path(tick):
    shot, start, end, _ = view(tick)
    t = (tick - start) / (end - start)
    u = 0.55 * t + 0.45 * smooth(t)
    a, b, stop = LENSES[shot]
    p = (1.0 - u) * np.asarray(a) + u * np.asarray(b)
    return p[:3], p[3:6], float(p[6]), stop


def project(tick, points):
    eye, target, lens, _ = path(tick)
    axis = unit(target - eye)
    right = unit(np.cross(axis, [0, 0, 1]))
    down = np.cross(axis, right)
    v = np.asarray(points) - eye
    depth = v @ axis
    if np.any(depth <= 0.0):
        raise ValueError("Behind the lens")
    screen = v @ np.stack((right, down), axis=1)
    return 0.5 + screen / depth[..., None] * (lens / 36) * np.array([1, 16 / 9])


def project_features(marks, frame):
    return {k: project(frame, v[frame - 1]) for k, v in marks.items()}


def expose(scene, camera, actors, tick, frame):
    from location import point_camera

    shot, _, _, subjects = view(tick)
    eye, target, lens, stop = path(tick)
    u = np.clip(frame - 1, 0.0, 145.0)
    i = min(int(u), 144)

    def sample(name, key):
        p = actors[name].marks[key]
        return p[i] + (p[i + 1] - p[i]) * (u - i)

    sharp = np.mean(
        [0.716 * sample(n, "eye") + 0.284 * sample(n, "cup") for n in subjects], axis=0
    )
    point_camera(camera, eye, target, lens, stop, sharp)
    return shot
