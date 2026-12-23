"""Check both posed sleeves on all six actors without rendering in Blender."""

import argparse
import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [
    str(p) for p in (HERE, HERE.parent, HERE.parent.parent, HERE.parent.parent / "study")
]

from actor import Actor
from blocks import panels
from joints import angle, length, unit
from performer import bake
from sleeve_fit import KNIT_EASE, fit
from studio import clear
from toast_performance import performance


def vertices(ob, graph):
    data = ob.evaluated_get(graph).data.vertices
    v = np.empty(len(data) * 3, dtype="f")
    data.foreach_get("co", v)
    return v.reshape(-1, 3)


def sample(scene, actor, pieces, darts, frames, enabled):
    for ob in actor.rig.children:
        for m in ob.modifiers:
            if m.name.startswith("Motion | Playback") or m.name == KNIT_EASE:
                m.show_viewport = enabled
    tracks = {p.name: [] for p in pieces}
    error = 0.0
    for i in frames:
        scene.frame_set(int(i))
        graph = bpy.context.evaluated_depsgraph_get()
        for p in pieces:
            cloth = vertices(p.ob, graph).reshape(p.q.shape)
            tracks[p.name].append(cloth)
            if p.name in darts:
                stitch = vertices(darts[p.name], graph).reshape(len(cloth), -1, 3).mean(axis=1)
                deviation = length(cloth - stitch[:, None]).max(axis=0).min()
                error = max(error, 1000 * float(deviation))
    if error >= 0.01:
        raise ValueError(f"Sleeve topstitch drifted {error} mm")
    return {k: np.asarray(v) for k, v in tracks.items()}, error


def profile(actor, p, x, indices):
    # Measure the change of direction along an entire circumference. Sample
    # the same 25 intervals across different sleeve lengths and all columns.
    t = actor.take
    side = p.name[-2:]
    sh, el = (t.at(k + side)[indices] for k in ("Arm", "Forearm"))
    radial = length(np.cross(x - sh[:, None, None], unit(el - sh)[:, None, None]))
    r = p.rows / (len(p.q) - 1)
    d = np.diff(x[:, p.rows], axis=1)
    turn = np.rad2deg(angle(d[:, :-1], d[:, 1:]))
    middle = np.interp(actor.block.elbow[2], actor.art(p.grid)[..., 2].mean(1), r)
    grain = np.diff(x, axis=1)
    local = np.rad2deg(angle(grain[:, :-1], grain[:, 1:]))
    return {
        "cap_dense_turn_p95_deg": np.percentile(local[:, : int(len(p.q) * 0.28)], 95),
        "cap_turn_p95_deg": np.percentile(turn[:, r[1:-1] <= 0.28], 95),
        "elbow_turn_p95_deg": np.percentile(turn[:, abs(r[1:-1] - middle) < 0.15], 95),
        "back_peak_mean_mm": 1000 * radial[:, p.rows[1:7], 0].max(axis=1).mean(),
    }


def audit(work, who):
    scene = clear()
    t = performance(work, who)
    scene.frame_end = t.F
    a = Actor(who, detail=0.69, shot=t.shot).setup(parts=("clothes",))
    pieces = [p for p in panels(a) if p.sleeve]
    start = time.perf_counter()
    fit(a, t)
    elapsed = time.perf_counter() - start
    for p in pieces:
        knit = p.ob.modifiers.get(KNIT_EASE)
        assert (knit is not None) == (who == "Pony")
        if knit is not None:
            assert knit.type == "SMOOTH"
            assert [m.type for m in p.ob.modifiers][-2:] == ["SMOOTH", "SOLIDIFY"]
    bake(a, t, props=False, world=False)
    darts = {
        p.name: ob
        for p in pieces
        for ob in a.rig.children
        if ob.name.startswith("Sleeve seam" + p.name[-2:])
    }
    visible = {p.ob for p in pieces} | set(darts.values())
    for ob in a.rig.children:
        if ob not in visible:
            ob.hide_viewport = True
        for m in ob.modifiers:
            if m.type in {"SUBSURF", "SOLIDIFY"}:
                m.show_viewport = False
    frames = np.arange(1, t.F + 1)
    raw, raw_error = sample(scene, a, pieces, darts, frames, False)
    fitted, fitted_error = sample(scene, a, pieces, darts, frames, True)
    result = {
        "fit_seconds": round(elapsed, 3),
        "frames": t.F,
        "dart_error_mm": max(raw_error, fitted_error) if darts else None,
        "cache_xyz_bytes": 12 * len(a.sleeve_cache.data.vertices) * t.F,
    }
    for p in pieces:
        shift = length(raw[p.name] - fitted[p.name]) * 1000
        assert np.isfinite(shift).all() and shift.max() > 0.01
        assert shift[:, [0, -1]].max() < 0.01
        metrics = dict(
            max_shift_mm=shift.max(),
            seam_shift_mm=shift[:, [0, -1]].max(),
            armhole_shift_mm=shift[:, 0].max(),
            cuff_shift_mm=shift[:, -1].max(),
        )
        for name, measurements in (("raw", raw), ("fitted", fitted)):
            metrics[name] = profile(a, p, measurements[p.name], frames - 1)
        # A correction can hide a lump on the sparse grid while adding
        # small kinks between control rings. Check both sampling scales.
        for key in ("cap_turn_p95_deg", "cap_dense_turn_p95_deg"):
            if metrics["fitted"][key] >= metrics["raw"][key]:
                raise ValueError(f"{who} {p.name} regressed on {key}")
        result[p.name] = metrics
    result["holding"] = next(iter(t.props))
    return json.loads(json.dumps(result, default=float))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("work", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    data = {}
    for name in ("Lead", "Junior", "Senior", "Bob", "Pony", "Host"):
        data[name] = audit(args.work, name)
        print(name, data[name], flush=True)
    if args.output:
        args.output.write_text(json.dumps(data, indent=2) + "\n")
