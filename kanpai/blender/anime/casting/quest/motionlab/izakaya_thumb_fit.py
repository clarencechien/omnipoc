"""Recalibrate the thumb-index support approximation for a new hand sculpt.

Blender: -P izakaya_thumb_fit.py -- /path/to/work /path/to/samples [Bob ...]
Python: python3 izakaya_thumb_fit.py /path/to/work /path/to/samples [Bob ...]  (requires scipy)

Produces candidates for izakaya_motion.THUMB_SUPPORT. Never edit the live rig
or use these swept poses for rendering. Rebake the contact field and test
the final mesh with izakaya_probe after choosing a new calibration.
"""

import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]

import izakaya_motion as motion
from joints import around, length


def sweep(t, side):
    """Rotate about the handle with precisely the same pivot as oppose()."""
    axis = t.props[side][:, :3, 2]
    sign = 1 if side == ".R" else -1
    if t.who in ("Lead", "Junior"):
        weights, step, count = (0, 0.32, 1), 1.35, 14
    else:
        weights, step, count = (0.28, 0.28, 1), 2.2, 12
    turn = step * (np.arange(t.F) // 2 % count)
    for i, weight in enumerate(weights, 1):
        bone = f"Finger.1.{i}" + side
        t.place(bone, around(axis, -sign * np.deg2rad(turn * weight)) @ t.R[bone])
    return turn


def measure(work, root, who):
    import bpy
    from actor import Actor
    from inspect_hands import Triangles
    from izakaya_palm import volume, weights
    from izakaya_probe import Opposition
    from performer import bake
    from studio import clear

    scene = clear()
    # Sample without the very correction being calibrated. Restore the
    # solver even when the take or source recording fails validation.
    with patch.object(motion, "oppose", lambda t, tag: None):
        t = motion.take(work, who)
    scene.frame_end = t.F
    (side,) = t.props
    actor = Actor(who, shot="28d").setup(["skin"])
    turn = sweep(t, side)
    volume(actor, t)
    bake(actor, t, world=False)
    obj = actor.surfaces["Arm" + side]
    tri = Triangles()
    result = []
    # Measure in local handle space, in mm, to avoid a position-dependent
    # tolerance at the farthest point of the reach.
    axes = np.array([1 if side == ".R" else -1, 1, 1])
    for i in range(0, t.F, 2):
        scene.frame_set(i + 1)
        graph = bpy.context.evaluated_depsgraph_get()
        verts = tri.read(obj, graph)
        if i == 0:
            w, distal = weights(obj, obj.evaluated_get(graph).data)
            checks = Opposition(w.argmax(1), distal, tri.polys)
        prop = t.props[side][i]
        points = ((verts - prop[:3, 3]) @ prop[:3, :3]) * 1000 * axes
        gap, ix, pad = checks.skin(points)
        result.append(
            dict(
                frame=i + 1,
                turn_deg=round(float(turn[i]), 2),
                gap_mm=round(gap, 3),
                crossings=len(pad.overlap(ix)),
            )
        )
    root.mkdir(parents=True, exist_ok=True)
    path = root / (who + ".json")
    path.write_text(json.dumps(dict(actor=who, points=result), indent=2, allow_nan=False) + "\n")
    print("SAMPLED", who, len(result), path, flush=True)


def regress(anchors, measured, valid):
    from scipy.optimize import least_squares

    p, v, q, x = anchors

    def error(coeff):
        u, b, gain, intercept = coeff
        gap = length((p + u * (v - p)) - (q + b * (x - q)))
        return (gap * gain - intercept - measured)[valid]

    start = [0.52, 0.97, 1, 14]
    bounds = ([0, 0.2, 0.45, 4], [1.3, 1.28, 1.4, 30])
    if np.count_nonzero(valid) < 10 or np.ptp(measured[valid]) < 0.25:
        raise ValueError("Insufficient clearance range in non-intersecting samples")
    fit = least_squares(error, start, bounds=bounds)
    if not fit.success or np.linalg.matrix_rank(fit.jac) < 4:
        raise ValueError(fit.message)
    return fit.x, error(fit.x)


def calibrate(work, who, rows):
    with patch.object(motion, "oppose", lambda t, tag: None):
        t = motion.take(work, who)
    (side,) = t.props
    turn = sweep(t, side)
    frames = np.arange(0, t.F, 2)
    if [r["frame"] for r in rows] != (frames + 1).tolist() or not np.allclose(
        [r["turn_deg"] for r in rows], turn[frames], rtol=0, atol=1e-5
    ):
        raise ValueError("Sample sequence changed, run the Blender sweep again")
    segments = [
        t.at(f"Finger.{digit}.3" + side, end)[frames] * 1000 for digit in (1, 2) for end in (0, 1)
    ]
    gap = np.array([r["gap_mm"] for r in rows])
    keep = np.array([r["crossings"] == 0 for r in rows])
    coeff, err = regress(segments, gap, keep)
    return dict(
        anchors=np.round(coeff, 5).tolist(),
        used=len(err),
        samples=len(rows),
        worst_error_mm=round(float(np.max(abs(err))), 5),
        rms_mm=round(float(np.sqrt(np.mean(err**2))), 5),
    )


if __name__ == "__main__":
    sampling = "bpy" in sys.modules
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("root", type=Path)
    p.add_argument("cast", nargs="*")
    if not sampling:
        p.add_argument(
            "--report", type=Path, help="Save the pose sweep and the candidate coefficients"
        )
    fits = {}
    options = p.parse_args(sys.argv[sys.argv.index("--") + 1 :] if sampling else None)
    for who in options.cast or motion.MOTIF:
        if who not in motion.MOTIF:
            p.error("Unknown character")
        if sampling:
            measure(options.work, options.root, who)
        else:
            sample = json.loads((options.root / (who + ".json")).read_bytes())
            if sample["actor"] != who:
                raise ValueError("Incorrect sampled actor")
            report = calibrate(options.work, who, sample["points"])
            fits[who] = {**report, "points": sample["points"]}
            print(who, json.dumps(report))
    if not sampling and options.report:
        data = dict(
            description="Calibration only. Each pose sweeps thumb flexion about the post before contact deformation. Exclude samples with crossings from the fit. The final pose and mesh are checked separately.",
            actors=fits,
        )
        options.report.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
