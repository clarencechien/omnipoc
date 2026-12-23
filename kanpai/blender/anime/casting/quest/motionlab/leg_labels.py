"""Optional left/right continuity pass for 25 Hz walking takes.

Fits only an identity choice per frame; no coordinates are synthesized.
The first detection defines the side labels. The input is two corresponding
sets of image points, not the known 3D pose. A standing side view may hide
both hips but still show the knees and ankles.
"""

from itertools import product
from pathlib import Path
import argparse
import json
import shutil

import numpy as np
from rgb_check import neutral_ids, sampling
from rgb_motion import framing


def consistent_sides(left, right, scale):
    """Track the signed knee-to-knee and ankle-to-ankle vectors.

    Translation drops out of the pair differences. Normalize by crop
    height and prefer small second differences over time. Alternating legs
    cross on the screen, so sorting x coordinates is incorrect.
    """
    if left.shape != right.shape or left.shape[1:] != (2, 3):
        raise ValueError("Expected two detections (knee, ankle) per side")
    n = len(left)
    if scale.shape != (n,) or not np.all(scale > 0) or not np.isfinite(left + right).all() or n < 3:
        raise ValueError("Invalid scale, points or duration")
    vectors = (left[..., :2] - right[..., :2]) / scale[:, None, None]
    confidence = np.clip(np.minimum(left[..., 2], right[..., 2]), 0.10, 1.0)
    # Start with the detector labels. A label switch pays the cost of a
    # 10% jump in the separation, measured as a fraction of the crop.
    paths = {(0, 0): (0.0, [0, 0]), (0, 1): (0.01, [0, 1])}
    signs = np.array([1.0, -1.0])

    def energy(v, w):
        return (np.sum(v**2, axis=1) * w).mean()

    for i in range(2, n):
        current = {}
        score = confidence[i - 2 : i + 1].min(0)
        for prev, now, first in product((0, 1), repeat=3):
            if (first, prev) not in paths:
                continue
            p = signs[first] * vectors[i - 2]
            q = signs[prev] * vectors[i - 1]
            r = signs[now] * vectors[i]
            cost, path = paths[first, prev]
            cost += energy(r - 2 * q + p, score) + 0.18 * energy(r - q, score)
            cost += 0.01 * (prev != now) + 0.00016 * now
            cand = (cost, path + [now])
            if (prev, now) not in current or cand < current[prev, now]:
                current[prev, now] = cand
        paths = current
    return np.asarray(min(paths.values())[1], bool)


def relabel(points, ids, scale):
    n = round(len(points) * 25 / 30)
    at = sampling(n, len(points))
    index = np.floor((np.arange(len(points)) + 0.5) * 25 / 30).astype(int)
    legs = [
        [ids.index(s + k) for k in ("Shin", "Foot", "ToeBase", "ToeEnd")] for s in ("Left", "Right")
    ]
    a, b = [points[at][:, j[:2]] for j in legs]
    swap = consistent_sides(a, b, scale[at])
    output = points.copy()
    frames = np.nonzero(swap[index])[0]
    li, ri = legs
    if len(frames):
        output[np.ix_(frames, li + ri)] = points[np.ix_(frames, ri + li)]
    return output, np.flatnonzero(swap) + 1


def prepare(work, fixed):
    src = work / ("rgb-fixed" if fixed else "rgb")
    dst = src.with_name(src.name + "-paired")
    ids, _ = neutral_ids(work)
    with np.load(src / "keypoints.npz", allow_pickle=False) as z:
        points, digest = z["points"], str(z["digest"])
    meta = json.loads((src / "keypoints.json").read_text())
    _, boxes, _ = framing(len(points), fixed)
    corrected, frames = relabel(points, ids, boxes[:, 2])
    if digest != meta["rgb_sha256"]:
        raise ValueError("Detection metadata does not match the take")
    print("Flipped leg labels", src.name, frames.tolist(), flush=True)
    if not len(frames):
        return
    dst.mkdir(exist_ok=True)
    if (dst / "motion.npz").exists():
        raise FileExistsError("Use a new folder for a different test")
    meta["lower_leg_swap_frames_25hz"] = frames.tolist()
    np.savez_compressed(dst / "keypoints.npz", points=corrected, digest=digest)
    (dst / "keypoints.json").write_text(json.dumps(meta, indent=2) + "\n")
    for file in ("pose.npz", "pose.json"):
        if (src / file).is_file():
            shutil.copyfile(src / file, dst / file)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    a = p.parse_args()
    for fixed in (False, True):
        prepare(a.work, fixed)
