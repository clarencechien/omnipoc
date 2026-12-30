"""Apply the two hip socket fit from stride_load on variable-length walks.

Run the SciPy solve in the system interpreter, separate from Blender's
numerical libraries. Only exchange measured joint arrays, not pickles.
"""

from pathlib import Path
import sys
import numpy as np
from joints import length, point


class Segment:
    def __init__(self, data):
        self.world = data["world"]
        self.F = len(self.world)
        self.R = {"Pelvis": data["rotation"]}
        self.rest = {k[5:]: data[k] for k in data if k.startswith("rest_")}
        self.head = {k[5:]: data[k] for k in data if k.startswith("head_")}

    def at(self, key):
        return self.head[key]

    def L(self, key):
        p, q = self.rest[key]
        return length(q - p)

    def world_at(self, key):
        return point(self.world, self.at(key))


def solve(data):
    from stride_load import loading

    support = data["support"]
    steps = []
    for j, m in enumerate(support):
        for ix in np.flatnonzero(np.diff(m.astype(int)) > 0) + 1:
            steps.append((ix, 1 - 2 * j))
    steps.sort()
    if len(steps) < 2:
        raise ValueError("Too few transfers")
    k, sign = np.array(steps).T
    if np.any(np.diff(sign) == 0):
        raise ValueError("Two steps on the same foot")
    # Preserve the fractional phase at a cut into or out of the walk.
    t = Segment(data)
    times = np.arange(t.F)
    phase = np.interp(times, k, np.arange(len(k)))
    period = np.median(np.diff(k))
    phase += (np.minimum(times - k[0], 0) + np.maximum(times - k[-1], 0)) / period
    rr, hips = loading(t, k, sign[0], phase)
    return rr, hips, k, sign


if __name__ == "__main__":
    with np.load(Path(sys.argv[1])) as data:
        rr, p, k, sign = solve(data)
    np.savez(sys.argv[2], rotation=rr, root=p, arrival=k, side=sign)
