"""Offline constrained contact fit against the actual MakeHuman palm.
The solve uses millimetres and the same rigid dual-quaternion blend as the bind.
"""

from pathlib import Path
import json, sys
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from scipy.spatial import cKDTree
from handpose import grip, flat, rest_grip, handle_size, sizes
from bones import CHART, DATA
from joints import length, aim, mul


def qmul(a, b):
    ax, ay, az, aw = np.moveaxis(a, -1, 0)
    bx, by, bz, bw = np.moveaxis(b, -1, 0)
    return np.stack(
        (
            ax * bw + aw * bx + ay * bz - az * by,
            ay * bw + aw * by + az * bx - ax * bz,
            az * bw + aw * bz + ax * by - ay * bx,
            aw * bw - ax * bx - ay * by - az * bz,
        ),
        -1,
    )


def deformed(q, G, R, O):
    real = Rotation.from_matrix(R).as_quat()
    pure = np.pad(O, ((0, 0), (0, 1)))
    trans = qmul(pure, real)
    # The input weights do not bridge opposite sides of a wrist. Align
    # neighbouring rotations to the hand frame to avoid quaternion jumps.
    phase = np.where(real[:, 3] < 0, -1.0, 1.0)[:, None]
    d = G @ (real * phase)
    t = G @ (trans * phase)
    norm = length(d)[:, None]
    d = d / norm
    t = t / norm
    x = Rotation.from_quat(d).apply(q)
    return x + qmul(t, d * [-1, -1, -1, 1])[:, :3]


class Form:
    def __init__(self, who):
        self.who = who
        c = CHART[who]
        B, self.p = flat(who, -1)
        a = (DATA[who] - c.wrist * [-1.0, 1.0, 1.0]) * c.unit * [1000, -1000, -1000]
        labels = DATA["bones"][DATA["ids"]]
        mask = (a[:, 0] < 120) & (a[:, 2] < 5) & (a[:, 2] > -285)
        names = ["Wrist.R"] + [f"Finger.{i}.{j}.R" for i in range(1, 6) for j in range(1, 4)]
        G = np.stack([(DATA["weights"] * (labels == k)).sum(1) for k in names], axis=1)
        mask &= G.sum(1) > 0.51
        self.q = a[mask] @ B.T
        self.G = G[mask].astype(float)
        self.G[:, 0] += 1 - self.G.sum(1)
        self.label = self.G.argmax(1)
        self.digit = (self.label + 2) // 3
        self.vectors = np.diff(self.p, axis=1)
        self.rad, self.height, self.space = handle_size(who)
        self.k = sizes(who)
        self.groups = [self.digit == i for i in range(6)]
        self.ctrl = rest_grip(who)
        self.dist = []
        # Each pose is allowed to depart from anatomical neutral only
        # inside these design limits. A larger cost keeps the MCP above
        # the post and the thumb on the opposite side of the index finger.
        self.scale = np.r_[
            2.61, 4.15, 3.11, 4.5, 12.1, 14.2, 19.0, 8.0, 9.0, 12.0, np.tile([7.0, 10.0, 16.0, 2.6], 4)
        ]
        self.scale[:3] *= self.k
        if who == "Senior":
            self.scale[4:7] *= 0.35
            self.scale[10:13] *= 0.62
        self.track = np.zeros((1, 5, 3))

    def pose(self, config):
        off, R, q = grip(self.who, -1, self.p, config, self.track, self.track)
        directions = np.diff(q[0], axis=1)
        A = np.broadcast_to(R[0], (5, 3, 3)).copy()
        M = np.empty((5, 3, 3, 3))
        for j in range(3):
            A = aim(mul(A, self.vectors[:, j]), directions[:, j]) @ A
            M[:, j] = A
        pos = q[0, :, :3] - mul(M, self.p[:, :3])
        rot = np.concatenate([R, M.reshape(-1, 3, 3)])
        loc = np.concatenate([off, pos.reshape(-1, 3)]) * 1000
        return deformed(self.q, self.G, rot, loc)

    def gaps(self, q):
        r, h, s = self.rad, self.height, self.space
        x, y, z = q.T
        a = np.sqrt(x * x + y * y) - r
        b = np.sqrt(np.minimum(x, 0) ** 2 + y * y + (abs(z) - h) ** 2) - r
        # The underside and upper handle fillets meet the wall of the mug.
        return np.min(a), np.min(b), s - max(x), np.array([a[t].min() for t in self.groups])

    def residual(self, x):
        config = self.ctrl + x * self.scale
        q = self.pose(config)
        r, h, s = self.rad, self.height, self.space
        u, v, w = q.T
        a = np.sqrt(u * u + v * v) - r
        b = np.sqrt(np.minimum(u, 0) ** 2 + v * v + (abs(w) - h) ** 2) - r
        d = np.array([a[t].min() for t in self.groups])
        targets = np.array([0.72, 0.82, 0.73, 0.82, 0.95, 1.18])
        dist = (d - targets) * [0.73, 0.81, 1.0, 1.0, 1.0, 0.846]
        between = [length(q[p] - q[t]) for p, t in self.dist]
        # Controls are soft, surface clearance is expensive.
        safe = 0.0
        if self.who == "Senior":
            # Non-local contact between first web and terminal index
            # pad can be missed by a nearest vertex pairing alone.
            first = q[self.label == 3]
            index = q[self.label == 6]
            safe = np.minimum(first[:, 0].mean() - index[:, 0].mean() - 24.1, 0)
        return np.r_[
            x,
            2.1 * safe,
            dist * 1.29,
            np.minimum(a - 0.56, 0.0) * 4.0,
            np.minimum(b - 3.0, 0.0) * 2.7,
            np.maximum(u - s + 4.0, 0) * 3.0,
            np.minimum(np.array(between) - 2.21, 0) * 1.93,
        ]

    def neighbours(self, q):
        self.dist = []
        for i in range(1, 6):
            v = np.flatnonzero(self.digit == i)
            test = np.flatnonzero((self.digit > i) & (self.label % 3 != 1))
            if not len(test):
                continue
            dist, ix = cKDTree(q[v]).query(q[test])
            candidates = sorted(zip(dist, v[ix], test))
            self.dist.extend([(a, b) for d, a, b in candidates[:27] if d < 4.2])

    def fit(self):
        x = np.zeros_like(self.ctrl)
        for k in range(4):
            q = self.pose(self.ctrl + x * self.scale)
            self.neighbours(q)
            old = x.copy()
            sol = least_squares(
                self.residual,
                x,
                bounds=(-2.46, 2.46),
                max_nfev=58,
                ftol=0.000004,
                xtol=0.000009,
                gtol=0.00001,
            )
            x = sol.x
            pose = self.ctrl + x * self.scale
            q = self.pose(pose)
            a, b, c, d = self.gaps(q)
            print(
                self.who,
                k,
                len(self.dist),
                int(sol.cost),
                np.round(d, 2),
                round(b, 2),
                round(c, 2),
                flush=True,
            )
            if length(x - old) < 0.005:
                break
        return pose


if __name__ == "__main__":
    target = Path(__file__).with_name("data") / "grip.json"
    book = json.loads(target.read_text()) if target.is_file() else {}
    for name in sys.argv[1:] or CHART:
        book[name] = Form(name).fit().round(6).tolist()
        target.write_text(json.dumps(book, indent=2) + "\n")
