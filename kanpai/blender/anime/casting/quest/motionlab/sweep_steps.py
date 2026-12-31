"""Check the actual animated ankle meshes at the presentation time of each cut.

Reuse the sole and heel geometry of inspect_steps, including both shoe styles.
30b evaluates the frame clock used by sequence.Company. The measurements in
sweep_audit are on the solver clock and need this independent playback check.
"""

from contextlib import nullcontext
from itertools import combinations
from pathlib import Path
import argparse, json, sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_audit import takes, stage, joins
from sweep_gait import WALK, SIDES, shoe, contact_spans
from joints import length, point
from score import LENGTH


def height(k, vertices):
    if k == "22":
        from inspect_steps import elevation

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
                    minimum_mm=round(float(low[i]), 3),
                    support=(
                        "heel"
                        if heel[i] == low[i]
                        else "forefoot" if forefoot[i] == low[i] else "middle"
                    ),
                    heel_mm=round(float(heel[i]), 3),
                    forefoot_mm=round(float(forefoot[i]), 3),
                )
            )
    return dict(
        transitions=phases,
        max_pitch_step_deg=round(float(np.max(np.abs(np.diff(pitch)))), 3),
        max_pitch_acceleration_deg_per_frame2=round(float(np.max(np.abs(np.diff(pitch, 2)))), 3),
    )


class ShoeTrack:
    """Read the angle of the drawn sole even between two animation keys.

    The heel and outsole have constant topology. Identify their regions
    on the first displayed frame, then use the positions Blender evaluated
    at each presentation time. Reject an index change or a deforming sole.
    """

    def __init__(self, points, ankle, rotation):
        local = (points - ankle) @ rotation
        self.heel = local[:, 1] > 0.015
        self.forefoot = local[:, 1] < -0.172
        if not self.heel.any() or not self.forefoot.any():
            raise ValueError("Refit the shoe regions for this character")
        self.centered = local - local.mean(0)
        if np.linalg.matrix_rank(self.centered) != 3:
            raise ValueError("Need the thickness of the outsole")
        self.inverse = np.linalg.pinv(self.centered)
        self.worst_mm = 0.0

    def sample(self, points, z):
        if points.shape != self.centered.shape:
            raise ValueError("Changed shoe topology")
        centered = points - points.mean(0)
        rt = self.inverse @ centered
        error = float(length(centered - self.centered @ rt).max() * 1000)
        if (
            not np.isfinite(error)
            or error > 0.025
            or np.linalg.det(rt) < 0
            or not np.allclose(rt.T @ rt, np.eye(3), atol=0.0001)
        ):
            raise ValueError(("The shoe regions moved relative to one another", error))
        self.worst_mm = max(self.worst_mm, error)
        gaps = 1000 * np.array([z.min(), z[self.heel].min(), z[self.forefoot].min()])
        return gaps, np.rad2deg(np.arctan2(rt[1, 2], rt[2, 2]))


def measure(t):
    import bpy
    from inspect_steps import soles
    from studio import clear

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
    walking = t.shot in WALK
    if walking:
        tracks = {}
        clearance = np.zeros((out, 2, 3))
        pitch = np.zeros((out, 2))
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
            if walking:
                if index == 0:
                    ankle, rotation = shoe(t, tag)
                    tracks[tag] = ShoeTrack(p, ankle[0], rotation[0])
                clearance[index, j], pitch[index, j] = tracks[tag].sample(p, z)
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
        if walking:
            result = roll_report(clearance[:, j], pitch[:, j])
            result["max_rigid_error_mm"] = round(tracks[tag].worst_mm, 6)
            rows[tag]["roll"] = result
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


def ledger(original, updated):
    """Rebuild the published movement summary from the two Blender passes."""
    from sweep_edit import SOURCE

    if set(original) != WALK | {"20", "21"} or set(original) != set(updated):
        raise ValueError("Expected all walks, pivots and jumps")
    require_support(updated)
    rows = {}
    for k in sorted(original):
        old, new = original[k], updated[k]
        if not old["actors"] or set(old["actors"]) != set(new["actors"]):
            raise ValueError((k, "Different casts"))
        rows[k] = {}
        for label, take in (("original", old), ("updated", new)):
            if take["original"] != (label == "original"):
                raise ValueError((k, "Check the baseline switch"))
            for who, actor in take["actors"].items():
                if (
                    actor["frames"] != LENGTH[k]
                    or actor["keys"] != old["actors"][who]["keys"]
                    or set(actor["sides"]) != set(SIDES)
                ):
                    raise ValueError((k, who, "Invalid shoe coverage"))
            shoes = [s for a in take["actors"].values() for s in a["sides"].values()]
            rows[k][label] = dict(
                actor_frames=LENGTH[k] * len(take["actors"]),
                peak_slip_mm=max(s["max_contact_slip_mm"] for s in shoes),
                shoes_below_floor=sum(len(s["through_floor"]) for s in shoes),
            )
    return dict(
        clock="Blender at 25 fps, one-based output frames",
        baseline_master=SOURCE,
        summary=rows,
        original=original,
        updated=updated,
    )


def publish():
    parser = argparse.ArgumentParser(description=ledger.__doc__)
    parser.add_argument("stock", type=Path)
    parser.add_argument("updated", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = ledger(json.loads(args.stock.read_bytes()), json.loads(args.updated.read_bytes()))
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(data, out, allow_nan=False, indent=2)
        out.write("\n")


if __name__ == "__main__" and "--" not in sys.argv:
    publish()
elif __name__ == "__main__":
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
