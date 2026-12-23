"""Guide the SOMA predictor with the existing CMU-derived Kanpai performances."""

from pathlib import Path
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
Q = HERE.parent
sys.path[:0] = [str(d) for d in (Q, Q.parent, Q.parent / "study")]
from joints import T, mul, aim, yr, zr, vec, length, partial, smooth
from players import ortho, retime
from soma_bridge import fk

# Blender actor space is Z up, -Y forward. SOMA is Y up, +Z forward.
B = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, -1.0, 0.0]])
NAMES = (
    "Pelvis",
    "Lumbar",
    "Chest",
    "Chest",
    "Neck",
    "Neck",
    "Skull",
    "Skull",
    "Skull",
    "Skull",
    "Clavicle.L",
    "Arm.L",
    "Forearm.L",
    "Wrist.L",
    "Wrist.L",
    "Wrist.L",
    "Clavicle.R",
    "Arm.R",
    "Forearm.R",
    "Wrist.R",
    "Wrist.R",
    "Wrist.R",
    "Thigh.L",
    "Shin.L",
    "Foot.L",
    "Foot.L",
    "Thigh.R",
    "Shin.R",
    "Foot.R",
    "Foot.R",
)
CAST = {"23": ["Lead"], "30a": ["Junior", "Pony", "Lead", "Senior", "Bob"]}


def source(work, shot, who):
    from commute import riverwalk
    from gait import homeward

    if who not in CAST[shot]:
        raise ValueError((shot, who))
    return riverwalk(work) if shot == "23" else homeward(work, who)


def rotations(a, u):
    return ortho(retime(a, u))


class Mapping:
    def __init__(self, t, rest):
        self.t, self.rest = t, rest
        self.scale = (t.L("Thigh.L") + t.L("Shin.L")) / (
            length(rest[23] - rest[22]) + length(rest[24] - rest[23])
        )
        self.offset = np.repeat(np.eye(3)[None], len(rest), 0)
        for i in (11, 12, 13, 17, 18, 19, 22, 23, 26, 27):
            axis = B.T @ (rest[i + 1 + int(i in (13, 19))] - rest[i])
            self.offset[i] = aim(axis, t.bone(NAMES[i]))
        self.offset[14:16] = self.offset[13]
        self.offset[20:22] = self.offset[19]
        self.floor = (t.rest["Foot.L"][0, 2] / self.scale) + rest[22, 1] - 0.087
        self.path = mul(t.world[0, :3, :3].T, t.world[:, :3, 3] - t.world[0, :3, 3])
        if not np.allclose(t.world[:, :3, :3], t.world[0, :3, :3]):
            raise ValueError("Guide expects constant camera-independent travel heading")

    def to_soma(self, root, angles):
        r = B @ angles @ self.offset @ B.T
        p = mul(B, (root + self.path) / self.scale) - [0.0, self.floor, 0.0]
        return p, r

    def from_soma(self, p, r):
        delta = mul(B.T, p + [0.0, self.floor, 0.0]) * self.scale - self.path
        return delta, B.T @ r @ B @ T(self.offset)

    def guide(self):
        t = self.t
        angles = np.stack([t.R[k] for k in NAMES], axis=1)
        angles[:, 2] = partial(t.R["Chest"] @ T(t.R["Lumbar"]), 0.5) @ t.R["Lumbar"]
        angles[:, 5] = partial(t.R["Skull"] @ T(t.R["Neck"]), 0.5) @ t.R["Neck"]
        root = t.at("Pelvis")
        return self.to_soma(root, angles)

    def predict(self, model, spans):
        t = self.t
        p, r = self.guide()
        n = int(round(t.t[-1] * 30)) + 1
        u = np.linspace(0.0, 1.0, n)
        root, rot = retime(p, u), rotations(r, u)
        guides = fk(self.rest, root, rot)
        out_p, out_r = root.copy(), rot.copy()
        contact = np.zeros((n, 4))
        logs = []
        i = 3
        for tokens in spans:
            j = i + tokens * 4 - 7
            assert j + 3 < n
            keys = np.r_[i - 3 : i + 1, j : j + 4]
            pr, rr, c, info = model.predict(guides[keys], rot[keys], tokens)
            out_p[i : j + 1], out_r[i : j + 1], contact[i : j + 1] = pr, rr, c
            logs.append(dict(info, guide_keys_30hz=keys.tolist()))
            i = j
        contact[:3] = contact[3]
        contact[i + 1 :] = contact[i]
        pos, angles = self.from_soma(retime(out_p, t.u), rotations(out_r, t.u))
        return pos, angles, retime(contact, t.u), logs
