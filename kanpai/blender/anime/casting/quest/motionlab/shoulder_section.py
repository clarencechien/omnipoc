"""Measure the lifted sleeve of the 28d Exchange cast, before subdivision.

Blender -- WORK CACHE NEW_FOLDER. No scene or mesh in the movie is modified.
The measurements refer to a tracking side camera, not the cut's perspective.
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
AZIMUTHS = (22, 29, 36)
LAYERS = ("bind", "simulation", "finish")


def edges(rows, columns, mask=None):
    """Only edges incident on a live face. Never close an open coat front."""
    if mask is None:
        mask = np.ones((rows - 1, columns), dtype=bool)
    if mask.shape not in ((rows - 1, columns), (rows - 1, columns - 1)):
        raise ValueError("Face mask does not match the garment")
    r, c = np.nonzero(mask)
    a = r * columns + c
    b = r * columns + (c + 1) % columns
    return np.column_stack(
        (np.r_[a, a, b, a + columns], np.r_[b, a + columns, b + columns, b + columns])
    )


def upper(grid, points, lines):
    """Highest edge hit on each vertical scan line, or -inf outside the mesh."""
    a, b = points[lines].transpose(1, 0, 2)
    lo, hi = np.minimum(a[:, 0], b[:, 0]), np.maximum(a[:, 0], b[:, 0])
    good = (hi >= grid[0]) & (lo <= grid[-1]) & (hi - lo > 1e-9)
    start = np.searchsorted(grid, lo[good], side="left")
    count = np.searchsorted(grid, hi[good], side="right") - start
    # Visit only the scan lines crossed by each edge.
    i = np.arange(count.sum()) - np.repeat(np.cumsum(count) - count - start, count)
    q = np.repeat(a[good], count, axis=0)
    d = np.repeat((b - a)[good], count, axis=0)
    heights = np.full(len(grid), -np.inf)
    np.maximum.at(heights, i, q[:, 1] + d[:, 1] * (grid[i] - q[:, 0]) / d[:, 0])
    return heights


def depth(y):
    # Each surface has its own chord. The difference between depths is not
    # the distance from cloth to skin, nor a penetration or joint angle.
    if not np.isfinite(y).all():
        raise ValueError("Incomplete projected coverage")
    return round(float(np.max(np.linspace(y[0], y[-1], len(y)) - y)), 2)


def crown(q):
    """Largest local turn along the top warp in the upper fifth of the sleeve."""
    rows, cols = q.shape[:2]
    d = np.diff(q[:, round(0.75 * cols)].astype(float), axis=0)
    norms = np.linalg.norm(d, axis=1, keepdims=True)
    if np.any(norms <= 1e-9) or not np.isfinite(norms).all():
        raise ValueError("Collapsed warp")
    d /= norms
    cos = (d[:-1] * d[1:]).sum(1)[: round((rows - 1) / 5)]
    return round(float(np.rad2deg(np.arccos(np.clip(cos.min(), -1, 1)))), 2)


def projection(sign, azimuth):
    u = np.deg2rad(azimuth)
    axis = np.array([sign * np.cos(u), np.sin(u), 0.12])
    axis /= np.linalg.norm(axis)
    right = np.cross([0, 0, 1], axis)
    right /= np.linalg.norm(right)
    return np.column_stack((-sign * right, np.cross(axis, right)))


def profiles(sh, el, sign, model, layers, mask):
    """Measure in projected millimetres from shoulder to mid-upper-arm."""
    form, triangles = model
    surface = np.concatenate([triangles[:, (i, (i + 1) % 3)] for i in range(3)])
    arm, chest = layers["bind"]
    sleeve = edges(*arm.shape[:2])
    body = edges(*chest.shape[:2], mask=mask)
    results = {}
    for azimuth in AZIMUTHS:
        axes = projection(sign, azimuth)

        def project(v):
            return (v.reshape(-1, 3).astype(float) - sh) @ axes * 1000

        span = project(el)[0, 0] / 2
        if span <= 40:
            raise ValueError("Foreshortened arm in this view")
        grid = np.linspace(0, span, 257)
        stats = {
            "span_mm": round(float(span), 2),
            "form": depth(upper(grid, project(form), surface)),
        }
        for key, (arm, chest) in layers.items():
            cap = upper(grid, project(arm), sleeve)
            wall = upper(grid, project(chest), body)
            stats[key] = depth(np.maximum(cap, wall))
        results[str(azimuth)] = stats
    return results


def mannequin(actor, scene, frame, tag):
    """Use only chest and loaded shoulder. The far hand can cross this view."""
    import bpy
    from bones import DATA
    from joints import point

    actor.proxy.hide_set(False)
    scene.frame_set(frame)
    ob = actor.proxy.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = ob.data
    mesh.calc_loop_triangles()
    tri = np.empty((len(mesh.loop_triangles), 3), "i")
    mesh.loop_triangles.foreach_get("vertices", tri.ravel())
    coords = np.empty((len(mesh.vertices), 3), "f")
    mesh.vertices.foreach_get("co", coords.ravel())
    if len(coords) != len(DATA["weights"]):
        raise ValueError("Mannequin topology changed")
    ids = DATA["ids"][np.arange(len(coords)), DATA["weights"].argmax(1)]
    keep = np.isin(DATA["bones"][ids], ["Arm" + tag, "Clavicle" + tag, "Chest"])
    return point(np.asarray(ob.matrix_world), coords), tri[keep[tri].all(axis=1)]


def probe(work, cache, out, name, reference, stage):
    from cheers_cloth import projected_grid
    import drape
    import izakaya_cloth as cloth
    import izakaya_layers as tailor
    from deform import skin
    from joints import angle, length, mul
    from studio import clear
    from toast_audit import sample

    motion = work / "motion" / f"28d-{name}.npz"
    if stage.sha(motion) != reference["motion"][name]:
        raise ValueError("Different motion bake for " + name)
    if stage.sha(cache / (name + "-pads.npz")) != reference["pads"][name]:
        raise ValueError("Different grasp for " + name)
    scene = clear()
    t = stage.take(work, name)
    scene.frame_end = t.F
    (tag,) = t.props
    sign = 1 if tag == ".L" else -1
    sh, el = (t.at(k + tag) for k in ("Arm", "Forearm"))
    down = mul(t.R["Chest"], np.broadcast_to([0.0, 0.0, -1.0], (t.F, 3)))
    raised = np.rad2deg(angle(el - sh, down))
    peak = int(raised.argmax())
    if t.F != 146 or peak == 0:
        raise ValueError("Unexpected lift")
    pose = sample(t, tag)
    gap = length(t.at("Clavicle" + tag, 1) - sh)
    actor = stage.jacket(stage.Actor(name, detail=1, shot="28d")).setup(["skin", "clothes"])
    stage.bake(actor, t, world=False, props=False)
    stage.hands(actor, t, cache)
    stage.polish(actor)
    t.fit_sleeve = cloth.fit_sleeve
    panels, outer, inner, stats = drape.compute(actor, out, 4, 6)
    if stats != reference["costumes"][name]["center"]["cloth"]:
        raise ValueError("Different drape statistics for " + name)
    sleeve = next(p for p in panels if p.sleeve and p.name.endswith(tag))
    torso = next(p for p in panels if p.name == actor.inset[sign][0])
    index = [0, peak]
    take = SimpleNamespace(
        F=2,
        R={k: v[index] for k, v in t.R.items()},
        D={k: v[index] for k, v in t.D.items()},
    )

    def cloth_grid(panel, offsets):
        weights = next(row[3] for row in actor.seams if row[0] == panel.name)
        if offsets is None:
            return skin(take, panel.q, weights)
        return projected_grid(take, panel, offsets[index], weights)

    # Solve all 146 frames before sampling. Rebuild only the loaded sleeve's
    # dense corrective field, using the same Exchange callable as the movie.
    grids = {"bind": cloth_grid(sleeve, None), "simulation": cloth_grid(sleeve, outer)}
    wall = {"bind": cloth_grid(torso, None), "simulation": cloth_grid(torso, outer)}
    with patch.object(tailor, "prepare", return_value=None):
        cloth.finish(actor, panels, outer, inner)
    delta = tailor.ease(actor, sleeve, outer).reshape(t.F, *sleeve.q.shape)[index]
    grids["finish"] = cloth_grid(sleeve, outer) + delta
    wall["finish"] = cloth_grid(torso, outer)
    posed = {key: (grids[key][1], wall[key][1]) for key in LAYERS}
    body = mannequin(actor, scene, peak + 1, tag)
    return dict(
        arm=tag,
        frames=t.F,
        peak_frame=peak + 1,
        panel=sleeve.name,
        lift_deg=np.round(raised[index], 2).tolist(),
        peak_pose_rise_mm=round(float(pose["shoulder_rise_mm"][peak]), 2),
        peak_pose_advance_mm=round(float(pose["shoulder_advance_mm"][peak]), 2),
        max_clavicle_arm_gap_mm=round(float(gap.max()) * 1000, 6),
        top_warp_column=round(sleeve.q.shape[1] * 0.75),
        top_warp_turn_deg={key: [crown(q) for q in grids[key]] for key in LAYERS},
        projected_dip_mm=profiles(sh[peak], el[peak], sign, body, posed, actor.cuts[torso.name]),
    )


def run(work, cache, out):
    sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]
    import bpy
    from cheers_exchange import perform, table

    stage = table.stage
    record = M / "cheers-exchange-clearance.json"
    reference = json.loads(record.read_bytes())
    out.mkdir(parents=True, exist_ok=False)
    cast = {}
    with perform():
        for path, sha in stage.sources().items():
            if reference["scripts"].get(path) != sha:
                raise ValueError("Production file changed: " + path)
        for name in table.plan.MARKS:
            cast[name] = probe(work, cache, out, name, reference, stage)
            print(
                "PROFILE",
                name,
                cast[name]["peak_frame"],
                cast[name]["projected_dip_mm"]["29"],
                flush=True,
            )
            gc.collect()
    report = dict(
        shot="28d",
        blender=bpy.app.version_string,
        base_sha256=stage.sha(record),
        probe_sha256=stage.sha(Path(__file__)),
        view_azimuth_deg=list(AZIMUTHS),
        sample_frames="1, then max arm elevation relative to chest-local down",
        projected_dip="Max vertical drop below the endpoint chord, shoulder to half elbow reach",
        simulation="Fitted two-layer solve, before lining relaxation and dense sleeve correction",
        cast=cast,
    )
    (out / "cheers-shoulder.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("work", "cache", "out"):
        cli.add_argument(key, type=Path)
    opt = cli.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    run(opt.work, opt.cache, opt.out)
