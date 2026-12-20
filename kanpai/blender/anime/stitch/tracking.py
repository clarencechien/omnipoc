"""Retarget anatomical flexion from the recorded Generic Hands to the actor's palm frame."""

from pathlib import Path
import numpy as np

CLIP = np.load(Path(__file__).with_name("fingers.npy")).astype(float)


def channels(scene, who, side, grip, typing):
    p = ["Lead", "Junior", "Senior", "Bob", "Pony", "Host"].index(who)
    t = np.linspace(0, 1, scene.frame_end)
    # The recording contains an open gesture and a single closing motion.
    # Resample in seconds with a different lead-in for each role.
    if grip:
        index = np.interp(
            t - 0.009 * p, [0, 0.17, 0.30, 0.46, 0.65, 0.95, 1], [16, 20, 24, 29, 38, 27, 26]
        )
    elif typing:
        index = 13.8 - 10.7 * np.cos((8.2 + 0.36 * p) * t + 0.46 * p + (side == ".L") * 0.82)
    elif scene.name == "30b":
        index = 15 - 10.2 * np.cos(t * 2 * np.pi * 6 + (side == ".L") * np.pi)
    else:
        index = np.interp(t - 0.013 * p, [0, 0.18, 0.45, 0.63, 0.8, 1], [8, 18, 25, 22, 14, 5])
    i = np.floor(index).astype(int)
    a = (index - i)[:, None, None, None]
    Q = CLIP[int(side == ".L")]
    q = (1 - a) * Q[i] + a * Q[i + 1]
    q /= np.linalg.norm(q, axis=-1, keepdims=True)
    # Local Z is the flexion hinge. Thumb saddle has a coupled opposition.
    bend = -2 * np.arctan2(q[..., 2], q[..., 3])
    spread = 2 * np.arctan2(q[..., 1], q[..., 3])
    bend[:, 4, 0] -= 0.35 * spread[:, 4, 0]
    return np.stack((np.unwrap(bend, axis=0), np.unwrap(spread, axis=0)), axis=-1)


def curves(path, tracks, digit, sign, grip, typing):
    flex, spread = tracks[:, digit].transpose(2, 0, 1)
    flex = np.clip(flex, -0.5, 1.67)
    spread = np.clip(spread, -1.27, 1.27)
    result = [path[:, 0]]
    # Local rotation increments accumulate along a phalange chain.
    # Constrain motion when a pad is already wrapped around the handle.
    if grip:
        inc = (flex - flex.mean(0)) * (0.019 if digit < 4 else 0.009)
        a, b = 0, 2
        inc *= sign
    else:
        inc = (flex - flex.mean(0)) * (0.23 if not typing else 0.11)
        if not typing:
            inc += np.array([0.058, 0.096, 0.067]) if digit < 4 else 0.02
        if digit == 3:
            inc[:, 0] *= 0.2
        if digit == 4:
            inc *= 0.52
        if typing:
            inc *= -1
        a, b = 1, 2
    for j, v in enumerate(np.diff(path, axis=1).transpose(1, 0, 2)):
        theta = -inc[:, : j + 1].sum(1)
        d = v.copy()
        d[:, a] = v[:, a] * np.cos(theta) - v[:, b] * np.sin(theta)
        d[:, b] = v[:, a] * np.sin(theta) + v[:, b] * np.cos(theta)
        if not grip:
            lateral = spread[:, j] - spread[:, j].mean()
            d[:, 0] += sign * (2.2 if digit == 4 else 0.98) * lateral
            d *= np.linalg.norm(v, axis=-1, keepdims=True) / np.maximum(
                1e-9, np.linalg.norm(d, axis=-1, keepdims=True)
            )
        result.append(result[-1] + d)
    return np.stack(result, axis=1)


def pads(x, z, u, grip, typing, sign, point):
    # Palm pads, dorsal knuckles and the hollow between the two eminences.
    f = np.exp(-(((u - 0.43) / 0.32) ** 2))
    swell = f * (
        3.9 * np.exp(-(((x + 0.55) / 0.33) ** 2))
        + 2.6 * np.exp(-(((x - 0.67) / 0.29) ** 2))
        - 0.63 * np.exp(-((x / 0.26) ** 2))
    )
    dorsal = (0.5 + 0.5 * np.cos(4 * np.pi * x + np.pi)) * np.exp(-(((u - 0.84) / 0.17) ** 2))
    depth = 1.18 * z * f + 1.25 * dorsal * max(z, 0) - swell * max(-z, 0)
    if grip:
        depth *= np.clip((x + 0.96) / 0.65, 0, 1) * 0.62
        point[:, 0] -= sign * depth * 0.68
        point[:, 2] += depth * 0.68
    else:
        point[:, 2] += depth * (-1 if typing else 1)
    return point


def pad_shape(u, h, grip, thumb):
    relief = (
        0.119 * np.exp(-(((u - 2.71) / 0.33) ** 2))
        + 0.087 * np.exp(-(((u - 1.44) / 0.37) ** 2))
        + 0.081 * np.exp(-(((u - 0.59) / 0.32) ** 2))
    )
    relief -= 0.039 * (np.exp(-(((u - 1) / 0.093) ** 2)) + np.exp(-(((u - 2) / 0.09) ** 2)))
    if grip:
        relief *= 0.53 if not thumb else 0.32
    return 1 + relief * (1 - 0.47 * h)
