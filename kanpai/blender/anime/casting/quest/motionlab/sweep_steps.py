"""Check the actual animated ankle meshes at the presentation time of each cut.

Reuse the sole and heel geometry of inspect_steps, including both shoe styles.
30b evaluates the frame clock used by sequence.Company. The measurements in
sweep_audit are on the solver clock and need this independent playback check.
"""

from contextlib import nullcontext
from itertools import combinations
from pathlib import Path
import argparse, json, sys
import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_audit import takes, stage, joins
from sweep_gait import WALK, SIDES, shoe, contact_spans
from inspect_steps import soles, elevation
from joints import length, point
from studio import clear
from score import LENGTH


def height(k, vertices):
    if k == "22":
        return elevation(k, vertices)
    if k == "02":
        x = np.abs(vertices[:, 0])
        level = np.full(len(vertices), 0.0035)
        level[abs(x - 2.017) < 0.078] = 0.019
        level[abs(x - 2.23) < 0.115] = 0.1055
        level[vertices[:, 0] >= 2.69] = 0.209
        return level
    return 0.0


def roll_report(clearance, pitch):
    """List what is actually supporting the foot as it loads and releases."""
    low, heel, forefoot = clearance.T
    spans = contact_spans(low < 2.0)
    phases = []
    for begin, end in spans:
        for i, phase in ((begin, "landing"), (end - 1, "release")):
            if i == 0 or i == len(low) - 1:
                continue
            phases.append(
                dict(
                    phase=phase,
                    frame=int(i + 1),
                    pitch_deg=round(float(pitch[i]), 2),
                    heel_mm=round(float(heel[i]), 3),
                    forefoot_mm=round(float(forefoot[i]), 3),
                )
            )
    return dict(
        transitions=phases,
        max_pitch_step_deg=round(float(np.max(np.abs(np.diff(pitch)))), 3),
        max_pitch_acceleration_deg_per_frame2=round(float(np.max(np.abs(np.diff(pitch, 2)))), 3),
    )


def measure(t):
    scene = clear()
    scene.frame_end = t.F
    if not hasattr(t, "audit"):
        t.audit = lambda: joins(t)
    with stage.sleeve.pattern() if hasattr(t, "shoulders") else nullcontext():
        groups = soles(scene, t)
    out = LENGTH[t.shot]
    gaps = np.zeros((out, 2))
    skid = np.zeros_like(gaps)
    axes = np.arange(24) * np.pi / 24
    projection = np.stack([np.cos(axes), np.sin(axes)])
    bounds = {t.who + side: np.zeros((out, 2, len(axes))) for side in SIDES}
    previous = {}
    chase = t.shot == "22"
    if chase:
        if t.F != out or t.who != "Lead":
            raise ValueError("Refit running shoe samples to the new actor or clock")
        axes = {s: shoe(t, s) for s in SIDES}
        clearance = np.zeros((out, 2, 3))
    for index in range(out):
        tick = 1 + index * t.F / out
        scene.frame_set(int(tick), subframe=tick - int(tick))
        graph = bpy.context.evaluated_depsgraph_get()
        for j, tag in enumerate(SIDES):
            parts = groups[tag]
            p = np.concatenate(
                [
                    point(np.asarray(o.evaluated_get(graph).matrix_world), tri.read(o, graph))
                    for o, tri in parts
                ]
            )
            z = p[:, 2] - height(t.shot, p)
            gaps[index, j] = z.min() * 1.0e3
            if chase:
                # Classify the visible mesh by distance along the moving
                # shoe in the Lead's ankle frame. The toe faces local -Y.
                ankle, orientation = axes[tag]
                y = (p - ankle[index]) @ orientation[index, :, 1]
                clearance[index, j] = 1e3 * np.array(
                    [z.min(), z[y > 0.015].min(), z[y < -0.172].min()]
                )
            if index and gaps[index - 1, j] < 2.0 and gaps[index, j] < 2.0:
                v, q = previous[tag]
                skid[index, j] = length(p[v, :2] - q) * 1.0e3
            ix = np.argmin(z)
            previous[tag] = (ix, p[ix, :2])
            xy = p[:, :2] @ projection
            bounds[t.who + tag][index] = 1.0e3 * np.stack([xy.min(0), xy.max(0)])
    rows = {}
    for j, tag in enumerate(SIDES):
        rows[tag] = dict(
            low_mm=round(float(gaps[:, j].min()), 4),
            contact_ticks=int((gaps[:, j] < 2).sum()),
            max_contact_slip_mm=round(float(skid[:, j].max()), 4),
            worst_tick=int(skid[:, j].argmax() + 1),
            slide_over_1mm=(np.flatnonzero(skid[:, j] > 1) + 1).tolist(),
            through_floor=(np.flatnonzero(gaps[:, j] < -0.05) + 1).tolist(),
        )
        if chase:
            R = axes[tag][1]
            pitch = np.rad2deg(np.arctan2(R[:, 2, 1], R[:, 2, 2]))
            rows[tag]["roll"] = roll_report(clearance[:, j], pitch)
    return dict(frames=out, keys=t.F, sides=rows, air_ticks=int((gaps.min(1) > 2.0).sum())), bounds


def separation(boxes):
    out = {}
    for a, b in combinations(boxes, 2):
        x, y = boxes[a], boxes[b]
        gap = np.maximum(x[:, 0] - y[:, 1], y[:, 0] - x[:, 1]).max(1)
        key = "own" if a[:-2] == b[:-2] else "neighbour"
        r = out.setdefault(key, dict(checks=0, min_mm=1.0e8, candidates={}))
        r["checks"] += len(gap)
        if gap.min() < r["min_mm"]:
            r.update(min_mm=round(float(gap.min()), 4), pair=[a, b], tick=int(gap.argmin() + 1))
        if gap.min() <= 0:
            r["candidates"][a + " / " + b] = (np.flatnonzero(gap <= 0) + 1).tolist()
    return out


def run(work, out, shots, *, baseline=False):
    report = {}
    for k in shots or sorted(WALK | {"20", "21"}):
        all_feet = {}
        players = {}
        for t in takes(work, k):
            if baseline:
                if t.who == "Host" or (k in WALK and t.who not in stage.walkers(k)):
                    continue
            else:
                stage.prepare(t, work)
                if not hasattr(t, "footwork"):
                    continue
            stats, bounds = measure(t)
            players[t.who] = stats
            all_feet.update(bounds)
            print(
                "FEET",
                k,
                t.who,
                stats["frames"],
                [(row["low_mm"], row["max_contact_slip_mm"]) for row in stats["sides"].values()],
                flush=True,
            )
        if not all_feet:
            raise ValueError("Expected stepping action")
        gaps = separation(all_feet)
        print("WIDTH", k, {n: v["min_mm"] for n, v in gaps.items()}, flush=True)
        report[k] = dict(actors=players, separation=gaps, original=baseline)
        out.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")


def require_support(proof):
    """Gate release on the actual foot meshes sampled at the edit clock.

    A nonpositive 2D bound is only a candidate. Review it in 3D and revise
    the test if an intended overstep has sufficient vertical separation.
    """
    failures = []
    for k, record in proof.items():
        for who, stats in record["actors"].items():
            if stats["frames"] != LENGTH[k]:
                failures.append((k, who, "incomplete playback"))
            for tag, foot in stats["sides"].items():
                for key in ("through_floor", "slide_over_1mm"):
                    if foot[key]:
                        failures.append((k, who, tag, key, foot[key]))
        for pair in record["separation"].values():
            if pair["candidates"]:
                failures.append((k, "inspect projections", pair["candidates"]))
    if failures:
        raise ValueError(failures)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("shots", nargs="*")
    p.add_argument("--strict", action="store_true")
    p.add_argument(
        "--baseline",
        action="store_true",
        help="Measure the stock motion on the same physical surfaces and output clock",
    )
    opts = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    run(opts.work, opts.out, opts.shots, baseline=opts.baseline)
    if opts.strict:
        require_support(json.loads(opts.out.read_bytes()))
