"""Palm frames, articulated metacarpals and retained Ultraleap joint motion."""

from pathlib import Path
from types import SimpleNamespace
import sys
import numpy as np
from bones import side, DATA, CHART
from joints import T, vec, mul, length, frame, aim, zr, xr, smooth, bell, lowpass

sys.path.append(str(Path(__file__).resolve().parents[1] / "stitch"))
from tracking import channels

D = Path(__file__).resolve().parent / "data"


def flat(who, s):
    c = CHART[who]
    i = 0 if s == 1 else 15
    p = DATA[who + "_fingers"][i : i + 15].reshape(5, 3, 2, 3)
    P = np.concatenate((p[:, :, 0], p[:, 2:3, 1]), axis=1)
    P = (P - c.wrist * [s, 1.0, 1.0]) * c.unit * [1, -1, -1]
    B = T(frame(-P[1:, 0].mean(0), P[1, 0] - P[-1, 0]))
    return B, P @ B.T


def sizes(who):
    # Curved handles scaled to each character's glove size.
    return {"Bob": 0.868, "Pony": 0.902, "Junior": 0.974, "Lead": 1.0, "Senior": 1.147, "Host": 1.206}[
        who
    ]


STEIN_RADIUS = 55.7  # outer radius in mm


def handle_size(who):
    k = sizes(who)
    return 12.33 * k, 67.3 * k, 64.5 * k


def post_size(who):
    """Allowance for compressed fingertips on the minimum grip diameter."""
    r, h, s = handle_size(who)
    return r - {"Senior": 0.798, "Host": 0.804}.get(who, 0.284), h, s


def rest_grip(who):
    k = sizes(who)
    # Wrist offset in mm, grip yaw, then five sets of absolute phalanx
    # bearings in the palm frame (azimuth measured from distal, elevation).
    return np.r_[
        -26.4 * k,
        89.1 * k,
        -0.55 * k,
        0.0,
        [57.8, 17.0, 78.0, 18.0, 8.0, -6.0] if who == "Senior" else [59.6, 25.0, 83.0, 18.0, 8.0, -6.0],
        [64.0, 8.0, -66.0, -91.0] if who == "Senior" else [61.0, 0.0, -76.0, -91.0],
        [58.0, -4.0, -75.0, -92.0],
        [58.0, -5.0, -75.0, -89.0],
        [59.0, -7.0, -76.0, -94.0],
    ]


def grip_config(who):
    import json

    book = D / "grip.json"
    if book.is_file():
        return np.array(json.loads(book.read_text())[who], dtype=float)
    return rest_grip(who)


def grip(who, s, p, config, flex, spread):
    """The handle space is centred on the long vertical section.
    A right hand has the glass on its positive X side. The left is mirrored.
    Return the wrist and MCP frame and the absolute segment directions.
    """
    n = len(flex)
    k = sizes(who)
    a = np.asarray(config)
    # Incoming recorded flexion survives the static constraint as a
    # squeeze, primarily on the distal joints. Do not ungrasp the prop.
    drive = (flex - flex.mean(axis=0, keepdims=True)).clip(-1, 1)
    yaw = -s * np.deg2rad(a[3])
    B = np.broadcast_to(zr(yaw), (n, 3, 3)).copy()
    off = np.broadcast_to(a[:3] * 0.001 * [-s, 1, 1], (n, 3)).copy()
    v = np.diff(p, axis=1)
    L = length(v)
    start = (p[:, 0] @ B[0].T) + off[0]
    paths = []
    for i, base in enumerate(start):
        if i == 0:
            bearings = np.deg2rad(a[4:7])[None] + np.cumsum(
                drive[:, i] * [0.015, 0.029, 0.037], axis=-1
            )
            tilt = np.deg2rad(a[7:10])[None] - 0.026 * drive[:, i]
            # Thumb angles are measured from the positive X direction.
            ray = vec(
                -s * np.cos(bearings) * np.cos(tilt), -np.sin(bearings) * np.cos(tilt), np.sin(tilt)
            )
        else:
            x = 10 + 4 * (i - 1)
            bearings = np.deg2rad(a[x : x + 3])[None] - np.cumsum(
                drive[:, i] * [0.012, 0.019, 0.036], axis=-1
            )
            tilt = np.deg2rad(a[x + 3] + 90.0) + drive[:, i] * 0.005
            # Bearing 90 is distal, zero traverses the front of the grip.
            ray = vec(
                -s * np.cos(bearings) * np.cos(tilt), -np.sin(bearings) * np.cos(tilt), np.sin(tilt)
            )
        paths.append(
            np.concatenate(
                [np.broadcast_to(base, (n, 1, 3)), base + np.cumsum(ray * L[i, :, None], axis=1)],
                axis=1,
            )
        )
    return off, B, np.stack(paths, axis=1)


class Hand:
    def __init__(self, who, s, shot, n):
        self.who = who
        self.sign = s
        self.tag = side(s)
        self.n = n
        self.shot = shot
        self.B, self.p = flat(who, s)
        self.unit = sizes(who)

    def perform(self, holding=False, typing=False, gesture=False):
        scene = SimpleNamespace(name=self.shot, frame_end=self.n)
        recorded = channels(scene, self.who, self.tag, holding, typing)
        # Recording order index to little, thumb; skeleton order thumb first.
        raw = recorded[:, [4, 0, 1, 2, 3]]
        self.raw = raw
        flex = lowpass(np.clip(raw[..., 0], -0.36, 1.63), 2)
        spread = lowpass(np.clip(raw[..., 1], -1.23, 1.23), 2)
        n, p, s = self.n, self.p, self.sign
        if holding:
            self.off, self.basis, self.paths = grip(self.who, s, p, grip_config(self.who), flex, spread)
        else:
            self.off = np.zeros((n, 3))
            self.basis = np.broadcast_to(np.eye(3), (n, 3, 3))
            self.paths = self.free(flex, spread, typing, gesture)
        return self

    def free(self, flex, spread, typing, gesture):
        n, p, s = self.n, self.p, self.sign
        paths = []
        # Natural opening and closing, relative to slightly flexed neutral
        # phalanges. Rotate into the fingertip tangent, keeping nail roll.
        t = np.linspace(0, 1, n)
        legible = gesture or self.shot == "28d"
        if gesture:
            u = t - (0.176 if self.who == "Pony" else 0.0)
            wave = smooth((u - 0.153) / 0.113) * (1.0 - smooth((u - 0.585) / 0.163))
        if self.shot == "30b":
            strength = 0.216
        elif legible:
            strength = 0.41
        else:
            strength = 0.298
        for i in range(5):
            idx = i - 1
            path = [np.broadcast_to(p[i, 0], (n, 3))]
            move = flex[:, i] - flex[:, i].mean(0)
            drift = spread[:, i] - spread[:, i].mean(0)
            if i == 0:
                direction = np.diff(p[i], axis=0)
                joint = move * np.array([0.32, 0.51, 0.48])
                bend = np.cumsum(joint, axis=1) * (0.175 if typing else 1)
                if typing:
                    # Open the first web space with the MCP abducted, so
                    # the thumb pad hovers just in front of the space bar.
                    extension = aim(p[0, -1] - p[0, 0], np.array([s * 0.038, -0.797, 0.595]))
                    direction = direction @ extension.T
                for j, d in enumerate(direction):
                    rotate = zr(-s * (bend[:, j] + (0.011 if typing else -0.083))) @ xr(
                        0.093 * drift[:, j] + (0.009 if typing else -0.091)
                    )
                    if gesture:
                        rotate = xr(-0.166 * wave) @ rotate
                    if self.who == "Pony" and self.shot == "28d":
                        # Roll the thumb above the closing index rather
                        # than meeting its middle phalanx on the inside.
                        cover = smooth((t - 0.196) / 0.153) * (1 - smooth((t - 0.894) / 0.106))
                        rotate = xr(-0.139 * cover) @ rotate
                    path.append(path[-1] + mul(rotate, d))
            else:
                joint_length = length(np.diff(p[i], axis=0))
                bend = move * strength
                if typing:
                    # Splayed hovering fingers. The current key switches
                    # between fingers with a short overlapping lead-in.
                    tap = 9.421 * t + (0.631 if s > 0 else 0.1) + (0.213 * idx)
                    impulse = bell(np.sin(np.pi * tap), 0.354)
                    self.__dict__.setdefault("taps", {})[i] = impulse
                    bend = (
                        0.129 * move
                        + np.array([-0.124, 0.39, 0.265])
                        + impulse[:, None] * [0.272, 0.109, 0.068]
                    )
                else:
                    bend += np.array([0.09, 0.267, 0.16]) + idx * np.array([0.053, 0.039, 0.04])
                    if self.shot == "11" and self.who != "Host":
                        # The index reaches, the last two fingers fold a little
                        # earlier against the wood.
                        support = 0.5 + 0.5 * np.cos(t * 9.328 + idx * 0.41 + 0.817 * s)
                        bend += np.array([-0.045, 0.038, 0.051]) + idx * np.array(
                            [-0.018, 0.014, 0.006]
                        )
                        bend += support[:, None] * np.array([0.015, 0.078, 0.027])
                    elif self.shot == "28d":
                        # A cascade toward the little finger in the free hand.
                        bend += np.array([0.044, 0.101, 0.076]) + idx * np.array([0.014, 0.022, 0.02])
                        f = smooth((t - 0.195 - 0.026 * idx) / 0.199)
                        if self.who == "Pony":
                            k = f * (1.0 - 0.63 * smooth((t - 0.873) / 0.127))
                            bend += k[:, None] * (
                                np.array([0.409, 0.642, 0.442]) - idx * np.array([0.031, 0.026, 0.021])
                            )
                        elif self.who in ("Bob", "Senior", "Lead"):
                            bend -= f[:, None] * np.array([0.056, 0.101, 0.057])
                    elif self.shot == "30b":
                        bend += np.array([0.05, 0.141, 0.099])
                    elif gesture:
                        # The source is an unscripted hand recording. Keep
                        # the stagger between digits, ease out of a grasp
                        # during the open part of each wave, then relax.
                        opened = np.array([-0.019, 0.065, 0.038]) + idx * np.array(
                            [0.012, 0.013, 0.009]
                        )
                        opening = opened + 0.098 * np.tanh(move * 1.561)
                        bend = bend * (1.0 - wave[:, None]) + opening * wave[:, None]
                bend = np.cumsum(bend, axis=1)
                fan = np.array([0.086, 0.013, -0.046, -0.117])[idx]
                if gesture:
                    fan = fan * (1.0 + 0.613 * wave)
                if self.shot == "11" and self.who != "Host":
                    fan *= 0.717
                fan = fan + (drift[:, 0] * 0.087).clip(-0.057, 0.057)
                for j, d in enumerate(joint_length):
                    b = bend[:, j]
                    z = fan * (1 - 0.18 * j)
                    ray = vec(-s * np.sin(b) * np.cos(z), -np.cos(b) * np.cos(z), np.sin(z))
                    path.append(path[-1] + d * ray)
            paths.append(np.stack(path, axis=1))
        return np.stack(paths, axis=1)

    def rotations(self):
        # Use parallel transport along each digit. Repeating a world-space
        # look-at independently for all three bones would flip the nails.
        rest = np.diff(self.p, axis=1)
        aim_at = np.diff(self.paths, axis=2)
        out = {"Wrist" + self.tag: self.basis @ self.B}
        for i in range(5):
            R = self.basis
            for j in range(3):
                R = aim(mul(R, rest[i, j]), aim_at[:, i, j]) @ R
                out[f"Finger.{i+1}.{j+1}" + self.tag] = R @ self.B
        return out

    def apply(self, take, R):
        for name, local in self.rotations().items():
            take.place(name, R @ local)
