"""Compare the old and new loaded shoulder in a tracking orthographic view.

Blender -- WORK CACHE CLEARANCE OUTPUT [--studio]
Run once for each take. Angles are relative to chest-local down. Distances
are projections of the finished material grid, before render subdivision.
"""

import argparse
import gc
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]
import shoulder_section as cap

ANGLE = 29
MIN_LIFT = 60
SAMPLES = 257


def rolloff(values):
    """Drop to a later trough. Ignore air before the first sleeve edge."""
    if np.isnan(values).any() or np.isposinf(values).any():
        raise ValueError("Invalid projected height")
    valid = np.flatnonzero(np.isfinite(values))
    if not len(valid) or valid[-1] != len(values) - 1 or (np.diff(valid) != 1).any():
        raise ValueError("Disconnected underarm contour")
    z = np.asarray(values)[valid]
    return round(float(np.max(np.maximum.accumulate(z) - z)), 2)


def inspect(sh, el, axes, sleeve, torso, seam, wall):
    """Report the top notch and an independent, arm-aligned lower profile."""

    def project(points):
        return (points.reshape(-1, 3).astype(float) - sh) @ axes * 1000

    x, y = project(el)[0]
    span = np.hypot(x, y)
    if x < 80:
        raise ValueError("Forearm hides the sleeve in this view")
    q = project(sleeve)
    grid = np.linspace(0, x / 2, SAMPLES)
    top = np.maximum(cap.upper(grid, q, seam), cap.upper(grid, project(torso), wall))
    # The underside is measured with +Y pointing away from the arm, down
    # in the image. A sloping straight tube contributes no extra depth.
    local = q @ np.array([[x, y], [y, -x]]) / span
    low = cap.upper(np.linspace(-0.35, 0.45, SAMPLES) * span, local, seam)
    return [cap.depth(top), rolloff(low)]


def describe(frames, values):
    peak = int(np.argmax(values))
    return dict(
        median_mm=round(float(np.median(values)), 2),
        p95_mm=round(float(np.percentile(values, 95)), 2),
        max_mm=float(values[peak]),
        frame=int(frames[peak]),
    )


def probe(work, cache, directory, ref, name, stage, studio):
    import drape
    import izakaya_cloth as cloth
    import izakaya_layers as layers
    from cheers_cloth import projected_grid
    from joints import angle, length
    from studio import clear
    from toast_audit import sample

    for path, key in [
        (work / "motion" / f"28d-{name}.npz", "motion"),
        (cache / f"{name}-pads.npz", "pads"),
    ]:
        if stage.sha(path) != ref[key][name]:
            raise ValueError(f"Other {key} input for {name}")
    scene = clear()
    t = stage.take(work, name)
    (tag,) = t.props
    sign = 1 if tag == ".L" else -1
    scene.frame_end = t.F
    sh, el = [t.at(bone + tag) for bone in ("Arm", "Forearm")]
    elevation = np.degrees(angle(el - sh, -t.R["Chest"][:, :, 2]))
    base = json.loads((M / "cheers-shoulder.json").read_bytes())["cast"][name]
    first = base["peak_frame"] - 1
    peak = int(np.argmax(elevation))
    if t.F != 146 or elevation[first] < MIN_LIFT or base["arm"] != tag:
        raise ValueError("Unknown take")
    actor = stage.jacket(stage.Actor(name, detail=1, shot="28d")).setup(["skin", "clothes"])
    stage.bake(actor, t, world=False, props=False)
    stage.hands(actor, t, cache)
    stage.polish(actor)
    t.fit_sleeve = cloth.fit_sleeve
    panels, outer, inner, stats = drape.compute(actor, directory, 4, 6)
    if stats != ref["costumes"][name]["center"]["cloth"]:
        raise ValueError("Drape differs from the room pass for " + name)
    sleeve = next(p for p in panels if p.sleeve and p.name.endswith(tag))
    torso = next(p for p in panels if p.name == actor.inset[sign][0])
    with patch.object(layers, "prepare", return_value=None):
        cloth.finish(actor, panels, outer, inner)
    delta = layers.ease(actor, sleeve, outer).reshape(t.F, *sleeve.q.shape)
    mask = actor.cuts[torso.name]
    seam = cap.edges(*sleeve.q.shape[:2])
    wall = cap.edges(*torso.q.shape[:2], mask=mask)

    def posed(panel, idx):
        snap = SimpleNamespace(
            F=len(idx), R={k: v[idx] for k, v in t.R.items()}, D={k: v[idx] for k, v in t.D.items()}
        )
        weights = next(row[3] for row in actor.seams if row[0] == panel.name)
        return projected_grid(snap, panel, outer[idx], weights)

    chosen = np.flatnonzero(elevation >= MIN_LIFT)
    frames = {}
    hero = {}
    for start in range(0, len(chosen), 12):
        indices = chosen[start : start + 12]
        arms = posed(sleeve, indices) + delta[indices]
        fronts = posed(torso, indices)
        for i, q, p in zip(indices, arms, fronts):
            views = cap.AZIMUTHS if i in (first, peak) else (ANGLE,)
            result = {
                str(u): inspect(sh[i], el[i], cap.projection(sign, u), q, p, seam, wall)
                for u in views
            }
            frames[int(i + 1)] = result[str(ANGLE)]
            if len(views) > 1:
                hero[str(i + 1)] = result
            if i == first and studio:
                np.savez_compressed(
                    directory / (name + ".npz"),
                    tag=tag,
                    frame=i + 1,
                    sleeve=q - sh[i],
                    torso=p - sh[i],
                    mask=mask,
                )
    upper, lower = np.array(list(frames.values())).T
    pose = sample(t, tag)
    return dict(
        arm=tag,
        bones=len(t.R),
        frames=t.F,
        panel=sleeve.name,
        max_clavicle_arm_gap_mm=round(
            1000 * float(np.max(length(t.at("Clavicle" + tag, 1) - sh))), 6
        ),
        original_peak=first + 1,
        peak=peak + 1,
        peak_deg=round(float(elevation[peak]), 2),
        rise_at_original_peak_mm=round(float(pose["shoulder_rise_mm"][first]), 2),
        advance_at_original_peak_mm=round(float(pose["shoulder_advance_mm"][first]), 2),
        peaks_mm=hero,
        raised_frames=len(chosen),
        notch=describe(list(frames), upper),
        underarm=describe(list(frames), lower),
    )


def run(work, cache, proof, out, studio=False):
    import bpy
    import lift_stage
    from cheers_sections import persist

    ref = json.loads(proof.read_bytes())
    revised = "lift_motion.py" in ref["scripts"]
    stage = lift_stage.table.stage
    kind = "lift" if revised else "exchange"
    perform = lift_stage.perform if revised else lift_stage.exchange.perform
    out.mkdir(parents=True, exist_ok=True)
    records = {}
    with perform():
        for key, sha in stage.sources().items():
            if ref["scripts"].get(key) != sha:
                raise ValueError("Production source differs: " + key)
        for name in lift_stage.table.plan.MARKS:
            doc = probe(work, cache, out, ref, name, stage, studio)
            records[name] = doc
            print("PROFILE", name, doc["peak"], doc["peaks_mm"], flush=True)
            gc.collect()
    report = dict(
        shot="28d",
        take=kind,
        blender=bpy.app.version_string,
        clearance_sha256=stage.sha(proof),
        scripts={
            k: stage.sha(M / k)
            for k in ["lift_profile.py", "shoulder_section.py", "cheers-shoulder.json"]
        },
        peak_views=list(cap.AZIMUTHS),
        tracking_view=ANGLE,
        raised_min_deg=MIN_LIFT,
        samples=SAMPLES,
        peak_columns=["notch_mm", "underarm_mm"],
        notch="Depth below the chord from shoulder to half projected elbow reach",
        underarm="Largest outward crest to subsequent trough along -0.35 to +0.45 of projected upper arm length",
        cast=records,
    )
    persist(out / (kind + "-profile.json"), report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("work", "cache", "proof", "out"):
        p.add_argument(k, type=Path)
    p.add_argument("--studio", action="store_true")
    run(**vars(p.parse_args(sys.argv[sys.argv.index("--") + 1 :])))
