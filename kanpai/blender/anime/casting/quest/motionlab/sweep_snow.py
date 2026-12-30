"""Check the actual snow mesh and each loaded shoe on the cut's 145 exposures.

blender -b -P sweep_snow.py -- WORK OUTPUT.json
"""

import argparse
import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sweep_audit import takes, stage, joins
from sweep_sections import source_time
from inspect_steps import soles
from joints import point
from score import LENGTH
from studio import clear
from river import track, snow_surface, print_terms


def indices(mesh, footprints):
    """Pick the snow vertices under this shoe's heel and ball."""
    samples = np.empty((len(mesh.vertices), 3), "f")
    mesh.vertices.foreach_get("co", samples.ravel())
    picks = []
    for frame, tag, x, y, heading, _ in footprints:
        forward = np.array([np.cos(heading), np.sin(heading)])
        side = np.array([-forward[1], forward[0]]) * (1 if tag == ".L" else -1)
        for along, across in [(-0.014, 0.006), (0.133, 0.022)]:
            target = [x, y] + along * forward + across * side
            distance = np.linalg.norm(samples[:, :2] - target, axis=1)
            if distance.min() > 0.0065:
                raise ValueError(("No snow below the boot", frame, tag))
            picks.append(int(distance.argmin()))
    if len(set(picks)) != len(picks):
        raise ValueError("Two footprints on the same snow sample")
    return picks


def inspect(work):
    t = next(t for t in takes(work, "30b") if t.who == "Lead")
    stage.prepare(t, work)
    scene = clear()
    scene.frame_end = t.F
    if not hasattr(t, "audit"):
        t.audit = lambda: joins(t)
    with stage.sleeve.pattern():
        groups = soles(scene, t)
    track(scene, t, snow_surface())
    ob = scene.objects["Fresh powder"]
    steps = t.powder_steps
    if len(steps) != scene["Footprints"] or [p[0] for p in steps[2:]] != t.transfers["landings"]:
        raise ValueError("Lost a support phase")
    picks = indices(ob.data, steps)
    heights, residuals, times = [], [], []
    out = LENGTH[t.shot]
    for i in range(1, out + 1):
        tick = source_time(i, t.F, out)
        times.append(tick)
        scene.frame_set(int(tick), subframe=tick - int(tick))
        graph = bpy.context.evaluated_depsgraph_get()
        ground = ob.evaluated_get(graph).data.vertices
        heights.append([ground[j].co.z * 1000 for j in picks])
        for tag, parts in groups.items():
            p = np.concatenate(
                [
                    point(np.asarray(shoe.evaluated_get(graph).matrix_world), tri.read(shoe, graph))
                    for shoe, tri in parts
                ]
            )
            low = p[p[:, 2] < 0.002]
            if not len(low):
                continue
            # Test the whole supporting patch against the contour used by
            # the actual snow shader geometry. Include fractional landings.
            sign = 1 if tag == ".L" else -1
            contour = [
                print_terms(low[:, 0], low[:, 1], x, y, direction, sign)[2]
                for f, s, x, y, direction, _ in steps
                if s == tag and f <= tick + 1
            ]
            residuals.append(float(np.max(np.min(contour, axis=0))))
    heights = np.asarray(heights).reshape(out, len(steps), 2)
    if not np.isfinite(heights).all() or not residuals or max(residuals) > 1.11:
        raise ValueError(("A supporting foot has no impression beneath it", max(residuals)))
    if np.diff(heights, axis=0).max() > 0.01 or heights[-1].max() > 2.0:
        raise ValueError(("Snow rebounded or did not settle", heights[-1].round(3).tolist()))
    records = []
    for j, (f, tag, x, y, heading, pressure) in enumerate(steps):
        ankle = heights[:, j]
        heel, toe = np.argmax(ankle < 2.0, axis=0) + 1
        if toe < heel or f > 1 and np.any(ankle[np.array(times) <= f - 3] < 12):
            raise ValueError(("Premature pressure", f, tag))
        records.append(
            dict(
                source=f,
                side=tag,
                xy_m=[round(x, 5), round(y, 5)],
                settled_at=[int(heel), int(toe)],
                compacted_mm=ankle[-1].round(3).tolist(),
            )
        )
    return dict(
        shot=t.shot,
        frames=out,
        samples=t.F,
        initial=2,
        new=len(steps) - 2,
        loaded_shoes=len(residuals),
        worst_contour=round(max(residuals), 5),
        impressions=records,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("report", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    report = inspect(args.work)
    with args.report.open("x", encoding="utf-8") as file:
        file.write(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print("POWDER", report["frames"], report["new"], report["loaded_shoes"], flush=True)
