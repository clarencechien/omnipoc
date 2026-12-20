"""Material points and cut indices common to pattern making and the cloth solver."""

from pathlib import Path
import numpy as np

D = Path(__file__).resolve().parent
BANK = D / "data" / "patterns.npz"


def steps(start, stop, extras, count):
    # Place a sample precisely at each notch, keeping cells large enough
    # on either side for stable shear directions.
    borders = np.unique([start, stop] + [x for x in extras if start < x < stop])
    values = [[start]]
    pitch = (stop - start) / count
    for a, b in zip(borders, borders[1:]):
        n = min(b - a, max(1, int(round((b - a) / pitch))))
        values.append(np.rint(np.linspace(a, b, n + 1)[1:]).astype(int))
    return np.concatenate(values)


def panels(a):
    from armscye import CUTS

    for name, ob, design, w, thickness, parts, loop in a.seams:
        yield Block(a, name, ob, design, w, thickness, parts, loop)


class Block:
    def __init__(self, a, name, ob, design, w, thickness, parts, loop):
        from armscye import CUTS

        self.name, self.ob = name, ob
        self.associated = a
        self.key = a.who + "-" + name
        if a.shot == "30b" and name.startswith(("Coat forepart", "Shirt front")):
            self.key = "Snow-" + name
        self.q = a.xyz(design)
        n, m = design.shape[:2]
        self.pants = name in a.pieces
        self.skirt = name == "Eight gore skirt"
        self.blouse = name in ("Gathered blouse", "Cardigan")
        self.sleeve = name.startswith(("Set sleeve", "Indigo sleeve", "Bunched sleeve", "Lantern"))
        self.opening = name in a.cuts
        self.loop = loop
        self.thickness = thickness * a.scale
        self.surface_index = a.pieces.get(name, np.arange(n * m).reshape(n, m))
        R, C = [], []
        if self.opening:
            i, j, k, L = CUTS[a.who]
            R = [i, j]
            centers = [k, m - k] if loop else [k]
            C = [h + u for h in centers for u in (-L, L)]
        if self.pants:
            R = [a.rise]
        pitch = (
            (34, 12)
            if self.pants
            else (
                (27, 7)
                if self.skirt
                else (
                    (19, 7)
                    if name.startswith("Ribbon")
                    else (25, 13) if self.sleeve else (24, 22) if self.blouse else (28, 13)
                )
            )
        )
        self.rows = steps(0, n - 1, R, pitch[0])
        offset = m // 4 if self.blouse else 0
        wrap = m if loop else m - 1
        bound = offset + np.rint(np.linspace(0, wrap, parts + 1)).astype(int)
        self.chunks = []
        indexes = []
        for k, (lo, hi) in enumerate(zip(bound, bound[1:])):
            cols = steps(lo, hi, C + [j + m for j in C], pitch[1])
            indexes.extend(cols[:-1])
            self.chunks.append((len(indexes) - len(cols) + 1, len(indexes) + 1))
        indexes.append(bound[-1])
        self.seq = np.array(indexes, dtype=int)
        self.cols = self.seq % m
        self.site = np.ix_(self.rows, self.cols)
        self.grid = self.q[self.site]
        self.indices = self.surface_index[self.site]
        self.groups = {
            k: np.broadcast_to(np.asarray(val).reshape(-1), (n * m,)).reshape(n, m)[self.site]
            for k, val in w.items()
        }
        self.valid = np.ones((len(self.rows) - 1, len(self.cols) - 1), bool)
        if self.opening:
            self.valid = a.cuts[name][np.ix_(self.rows[:-1], self.cols[:-1])]
        # Original surface samples for transferring both layers back
        # to the render mesh after rigging.
        self.interpolator = interpolate(self.rows, self.seq, n, m, loop)

    def pattern(self, k):
        i, j = self.chunks[k]
        return self.grid[:, i:j], self.valid[:, i : j - 1]

    def get(self, k):
        return self.key + "-" + str(k + 1)


def indices(axis, samples):
    low = np.searchsorted(axis, samples, side="right").clip(1, len(axis) - 1) - 1
    t = (samples - axis[low]) / (axis[low + 1] - axis[low])
    return low, t


def interpolate(rows, seq, n, m, loop):
    vals = np.arange(m)
    if loop:
        vals = (vals - seq[0]) % m + seq[0]
    i, v = indices(rows, np.arange(n))
    j, u = indices(seq, vals)
    count = len(seq)
    idx = i[:, None] * count + j
    ids = idx[..., None] + np.array([0, 1, count, count + 1])
    uv = np.stack(np.broadcast_arrays(u, v[:, None]), -1)
    return ids.reshape(-1, 4), uv.reshape(-1, 2)
