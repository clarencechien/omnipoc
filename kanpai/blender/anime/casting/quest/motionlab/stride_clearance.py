"""Blender check at shutter open, centre, and close, including the other walkers."""

import argparse
from itertools import combinations
import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from motion_guide import CAST, source
from apply_take import load, source_digest
from inspect_steps import soles, elevation
from joints import point
from studio import clear

ANGLE = 126
SAMPLES = np.asarray([-1.0, 0.0, 1.0]) * ANGLE / 720.0
THETA = np.arange(36) * np.pi / 36.0
AXES = np.array([np.cos(THETA), np.sin(THETA)])


def read(t):
    scene = clear()
    scene.frame_end = t.F
    pieces = soles(scene, t)
    moments = (np.arange(1, t.F + 1)[:, None] + SAMPLES).ravel()
    height = np.empty((len(moments), 2))
    bounds = {}
    for name in pieces:
        bounds[t.who + name] = np.empty((len(moments), 2, len(THETA)))
    for i, moment in enumerate(moments):
        tick = int(np.floor(moment))
        scene.frame_set(tick, subframe=float(moment - tick))
        g = bpy.context.evaluated_depsgraph_get()
        for j, (name, meshes) in enumerate(pieces.items()):
            v = np.concatenate(
                [
                    point(np.asarray(ob.evaluated_get(g).matrix_world), tri.read(ob, g))
                    for ob, tri in meshes
                ]
            )
            height[i, j] = 1000 * (v[:, 2] - elevation(t.shot, v)).min()
            q = 1000 * v[:, :2] @ AXES
            bounds[t.who + name][i] = [q.min(0), q.max(0)]
    h = height.min(1)
    report = dict(
        pose=source_digest(t),
        samples=len(h),
        min_clearance_mm=round(float(h.min()), 4),
        max_lower_sole_mm=round(float(h.max()), 4),
        worst_sample=round(float(moments[h.argmin()]), 4),
        penetration_samples=int((h < 0).sum()),
        flight_samples=int((h >= 3).sum()),
    )
    print("EXPOSURE", t.who, report, flush=True)
    return report, bounds


def compare(boxes):
    """Positive projection gap is a lower bound on horizontal separation."""
    result = {}
    for a, b in combinations(boxes, 2):
        x = boxes[a]
        y = boxes[b]
        gap = np.maximum(x[:, 0] - y[:, 1], y[:, 0] - x[:, 1]).max(1)
        key = "same_actor" if a[:-2] == b[:-2] else "different_actors"
        d = result.setdefault(key, dict(checks=0, minimum_mm=1e6, unseparated=0))
        d["checks"] += len(gap)
        d["unseparated"] += int((gap <= 0).sum())
        if gap.min() < d["minimum_mm"]:
            i = int(gap.argmin())
            d.update(
                minimum_mm=round(float(gap[i]), 4),
                pair=[a, b],
                worst_sample=round(float(i // 3 + 1 + SAMPLES[i % 3]), 4),
            )
    return result


def run(work, shot):
    actors = {}
    bounds = {}
    for who in CAST[shot]:
        t = load(source(work, shot, who), work)
        actors[who], flat = read(t)
        bounds.update(flat)
    pairs = compare(bounds)
    result = dict(
        shot=shot,
        shutter_deg=ANGLE,
        offsets=SAMPLES.tolist(),
        actors=actors,
        projected_sole_and_heel_separation=pairs,
    )
    (work / ("exposure-" + shot + ".json")).write_text(json.dumps(result, indent=2) + "\n")
    print("SEPARATION", shot, pairs, flush=True)
    if any(a["penetration_samples"] or a["flight_samples"] for a in actors.values()) or any(
        x["unseparated"] for x in pairs.values()
    ):
        raise ValueError("Review the shutter samples and projected footprints")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("shot", choices=sorted(CAST))
    run(**vars(p.parse_args(sys.argv[sys.argv.index("--") + 1 :])))
