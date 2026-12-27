"""Balance the two profiles at the table without moving the glasses.

Yaw the camera on a circular track around the original aim. Drift back to
the rims as the two guests lean in. Keep height and focal changes smooth
between the two shutter boundaries of each exposure.
"""

from contextlib import contextmanager
from unittest.mock import patch
import numpy as np

import cheers_blocking as table
from joints import smooth, zr

# Horizontal orbit, relative camera height, lens gain at the beginning
# and end of each two-shot. Both wide shots retain the original dolly.
TRACK = {
    "centre": ((-12.85, -0.02, 1.01), (-9.1, -0.125, 1.01)),
    "left": ((0.0, 0.0, 1.0), (4.32, -0.047, 1.01)),
    "right": ((4.2, -0.02, 1.0), (-9.13, -0.045, 1.0)),
}
original = table.path


def path(tick):
    eye, aim, mm, stop = original(tick)
    shot, first, last, _ = table.view(tick)
    if shot not in TRACK:
        return eye, aim, mm, stop
    s = (tick - first) / (last - first)
    a, b = map(np.asarray, TRACK[shot])
    turn, lift, gain = a + (b - a) * (0.5 * s + 0.5 * smooth(s))
    offset = zr(np.deg2rad(turn)) @ (eye - aim)
    offset[2] += lift
    return aim + offset, aim, float(mm * gain), stop


@contextmanager
def dialogue():
    with patch.object(table, "path", path):
        yield
