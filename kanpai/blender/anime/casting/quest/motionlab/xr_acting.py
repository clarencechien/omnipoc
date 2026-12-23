"""Author in OpenXR units and retarget the deformed Google GNM landmarks.

This stage runs outside Blender. Only animation curves are needed to render.
"""

import argparse
import json
from pathlib import Path
import numpy as np
from face_signal import anchors, CHECKS, digest

# Original source frames, inclusive. The instrumental between the first
# two vocal phrases runs from master frame 270 to 498 (exclusive).
CUTS = {
    "Bob": (11, 58),
    "Pony": (43, 96),
    "Junior": (19, 48),
    "Senior": (18, 47),
    "Host": (25, 54),
    "Lead": (16, 51),
}
# Local offsets from each cut. Reaction, first smile, peak, release, held
# smile at end, lid closing interval, jaw opening and leading corner.
BEATS = {
    "Bob": (3, 13, 23, 39, 0.49, 25, 30, 0.83, 1),
    "Pony": (1, 8, 17, 34, 0.59, 18, 23, 0.92, -1),
    "Junior": (0, 6, 13, 24, 0.57, 5, 6, 0.68, -1),
    "Senior": (0, 7, 16, 25, 0.53, 17, 19, 0.43, 1),
    "Host": (0, 6, 15, 27, 0.48, 18, 20, 0.65, -1),
    "Lead": (1, 10, 20, 29, 0.61, 8, 9, 0.52, 1),
}


def rising(x, a, b):
    v = np.clip((x - a) / (b - a), 0, 1)
    return v * v * (3 - 2 * v)


def window(x, a, b, c, d):
    return rising(x, a, b) * rising(x, d, c)


def score(who):
    a, b, c, d, hold, start, end, jaw, sign = BEATS[who]
    n = CUTS[who][1] - CUTS[who][0] + 1
    x = np.arange(1, 103, dtype=float) - CUTS[who][0]
    surprise = window(x, a, a + 5, b, b + 8)
    joy = window(x, b, c, c + 4, d + 2)
    # Delay the jaw, give the laugh a second smaller rebound, then let
    # the corners stay up while the mouth is already closing.
    chuckle = window(x, b + 2, c, c + 3, d)
    echo = window(x, d - 1, d + 4, d + 5, n + 1) if d + 5 < n else np.zeros_like(x)
    intensity = 0.71 if who == "Senior" else 0.93 if who == "Lead" else 1.0
    resting = 0.32 if who == "Pony" else 0.17
    listen = window(x, 0, 4, a + 5, b + 2)
    ch = {"jaw_drop": jaw * chuckle + 0.17 * echo + 0.055 * listen}
    for side, s in [("l", sign), ("r", -sign)]:
        u = x + 0.92 * s
        close = window(x + 0.215 * s, start - 3.7, start - 0.34, end + 0.39, end + 5.2)
        if who == "Bob":
            close = np.maximum(close, window(x + 0.18 * s, 4, 6.5, 7.6, 11.2))
        smile = resting + (hold - resting) * rising(u, a + 1, b + 1)
        smile += (0.864 - hold) * window(u, b - 2, c - 1, c + 4, d + 3)
        smile += 0.048 * s * window(u, a, b, b + 2, c + 1) + 0.081 * echo
        pad = window(u - 0.7, b - 3, c + 1, c + 6, d + 5)
        values = {
            "lip_corner_puller": smile * intensity,
            "dimpler": 0.14 * pad + 0.12 * smile,
            "eyes_closed": close,
            "lid_tightener": (0.08 + 0.22 * smile + 0.53 * pad) * intensity,
            "cheek_raiser": (0.11 + 0.29 * smile + 0.52 * pad) * intensity,
            "upper_lid_raiser": 0.36 * surprise * (1 - close),
            "inner_brow_raiser": 0.045 + (0.46 + 0.093 * s) * surprise + 0.085 * echo,
            "outer_brow_raiser": 0.08
            + (0.55 - 0.11 * s) * window(u, a + 1, a + 6, b + 4, c + 2)
            + 0.21 * joy,
            "brow_lowerer": 0.087 * pad,
            "upper_lip_raiser": 0.137 * chuckle,
        }
        ch.update({f"{k}_{side}": np.clip(v, 0, 1) for k, v in values.items()})
    return ch


def project(pose, zero, cal, cmd):
    """Transfer normalized motion, never the neutral human face shape."""
    y = pose[:, :, 1] - zero[:, 1]
    jaw = np.clip((y[:, 62] - y[:, 66]) / cal["jaw"], 0, 1)
    corners = []
    out = {}
    for side, outer, inner, upper, lower, corner in (
        ("l", 25, 22, [43, 44], [46, 47], 54),
        ("r", 18, 21, [37, 38], [40, 41], 48),
    ):
        close = cmd["eyes_closed_" + side]
        opening = -y[:, upper].mean(1) / cal["shut"]
        # Preserve the exact closure pose and the relaxed endpoint.
        out["close_" + side] = np.where(
            close == 1, 1, np.clip(0.58 * opening + 0.42 * close, 0, 0.991)
        )
        lift = y[:, lower].mean(1) / cal["squint"]
        out["squeeze_" + side] = np.clip(0.88 * lift + 0.12 * cmd["cheek_raiser_" + side], 0, 1)
        out["inner_" + side] = np.clip(y[:, inner] / cal["inner"], -0.7, 0.85)
        out["outer_" + side] = np.clip(y[:, outer] / cal["outer"], -0.7, 0.85)
        # The sparse landmarks do not sample the cheek bone. Keep the
        # author's cheek control and blend in the adjacent lower lid.
        out["apple_" + side] = 0.81 * cmd["cheek_raiser_" + side] + 0.19 * out["squeeze_" + side]
        corners.append((y[:, corner] + jaw * cal["drag"]) / cal["pull"])
    left, right = corners
    out.update(
        smile=np.clip(0.5 * (left + right), 0, 1),
        asym=np.clip(0.94 * (right - left), -0.32, 0.32),
        blink=0.5 * (out["close_l"] + out["close_r"]),
        cheek=0.5 * (out["apple_l"] + out["apple_r"]),
        jaw=np.clip(0.84 * jaw + 0.16 * cmd["jaw_drop"], 0, 1),
    )
    return out


def generate(model_path, sparse_path):
    from gnm.shape import gnm_numpy

    for f, name in [(model_path, "gnm_openxr_head.npz"), (sparse_path, "head_sparse_68.txt")]:
        if digest(f) != CHECKS[name]:
            raise ValueError("Unverified calibration source: " + name)
    model = gnm_numpy.GNM.from_custom_file(str(model_path))
    table = np.loadtxt(sparse_path).reshape(68, 3, 2)

    def measure(**v):
        coeff = np.zeros(model.expression_dim)
        for name, value in v.items():
            coeff[model.expression_names.index(name)] = value
        return anchors(model(expression=coeff), table) * 1000

    zero = measure()

    def unit(name):
        v = {name + "_" + side: 1 for side in "lr"} if name != "jaw_drop" else {name: 1}
        return (measure(**v) - zero)[:, 1]

    j = unit("jaw_drop")
    cal = dict(
        jaw=j[62] - j[66],
        drag=-j[54],
        pull=unit("lip_corner_puller")[54],
        inner=unit("inner_brow_raiser")[22],
        outer=unit("outer_brow_raiser")[25],
        shut=-unit("eyes_closed")[[43, 44]].mean(),
        squint=unit("lid_tightener")[[46, 47]].mean(),
    )
    if min(cal.values()) < 1:
        raise ValueError(cal)
    result = {"source": digest(model_path), "unit_mm": cal, "actors": {}}
    for who in CUTS:
        cmd = score(who)
        poses = np.stack([measure(**{k: a[i] for k, a in cmd.items()}) for i in range(102)])
        values = project(poses, zero, cal, cmd)
        result["actors"][who] = {k: np.round(x, 6).tolist() for k, x in values.items()}
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for k in ("model", "anchors", "dest"):
        p.add_argument(k, type=Path)
    args = p.parse_args()
    result = generate(args.model, args.anchors)
    args.dest.write_text(json.dumps(result, allow_nan=False, separators=(",", ":")) + "\n")
    print(result["unit_mm"])
