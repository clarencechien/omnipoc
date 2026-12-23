"""Check the actual evaluated orbital and lip meshes through each insert."""

from pathlib import Path
import json
import sys
import bpy
import numpy as np

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
from reaction import CUTS, RefinedHead, blocking, apply, Actor, check, bake
from studio import clear
from inspect_face import borders, mesh_positions, Spectacles


def inspect(work, who):
    s = clear()
    lo, hi = CUTS[who]
    t = blocking(work, who)
    apply(t, json.loads((D / "xr-curves.json").read_bytes())["actors"])
    a = Actor(who, detail=1, shot="03").setup(parts=("face",), head_type=RefinedHead)
    return measure(s, a, t, lo, hi)


def measure(s, a, t, lo, hi, *, world=True, full_check=False):
    """Evaluate the visible loops on a baked take, in skull-local millimetres."""
    ob, mouth, eyes = borders(a)
    bake(a, t, world=world, props=False)
    frames = range(lo, hi + 1) if full_check else [lo, (lo + hi) // 2, hi]
    error = check(s, a, frames, world=world)
    glass = Spectacles(a, ob, bpy.context.evaluated_depsgraph_get())
    seam = []
    gap = []
    margins = []
    issues = []
    closures = []
    closed_count = dict.fromkeys(eyes, 0)
    open_count = dict.fromkeys(eyes, 0)
    for i in range(lo, hi + 1):
        s.frame_set(i)
        g = bpy.context.evaluated_depsgraph_get()
        mesh = mesh_positions(ob.evaluated_get(g))
        if not np.all(np.isfinite(mesh)):
            raise ValueError((a.who, i, "nonfinite mesh"))
        glass.check(ob, g, i)
        skull = a.anchor.evaluated_get(g).matrix_world.inverted()
        c = a.ctrl.evaluated_get(g)
        lips = mouth.measure(mesh)
        if lips.min() < -0.01:
            issues.append([i, "lips", float(lips.min())])
        gap.append([float(lips.min()), float(lips.max())])
        if c["jaw"] < 0.005:
            closures.append((float(lips.max()), i))
        for side, border in eyes.items():
            closed = c["close_" + side[-1].lower()]
            hits, dist, glints = border.band.measure(mesh, closed, g, skull)
            if hits or glints:
                issues.append([i, side, len(hits), glints])
            iris = bpy.data.objects["Limbus | chestnut" + side].evaluated_get(g)
            center = skull @ (iris.matrix_world @ iris.data.vertices[0].co)
            span, margin = border.measure(mesh, center)
            if span.min() < -0.01:
                issues.append([i, side, "overlap", float(span.min())])
            if closed == 1:
                seam.append((float(dist), i, side))
                closed_count[side] += 1
            if closed < 0.08:
                margins.append((margin, i, side))
                open_count[side] += 1
    result = dict(
        source_frames=[lo, hi],
        eyes_tested=(hi - lo + 1) * 2,
        eyes_fully_closed=len(seam),
        max_seam_mm=round(max(seam)[0], 6) if seam else None,
        min_open_pupil_clearance_mm=round(min(margins)[0], 4) if margins else None,
        lip_range_mm=np.round([np.min(gap), np.max(gap)], 4).tolist(),
        relaxed_lip_gap_mm=round(max(closures)[0], 4) if closures else None,
        lid_or_lip_issues=issues,
        glasses=glass.hits,
    )
    if full_check:
        result.update(
            max_bake_error=round(error, 8),
            eyes_closed_by_side=closed_count,
            eyes_open_by_side=open_count,
            max_seam_at=max(seam)[1:] if seam else None,
            min_clearance_at=min(margins)[1:] if margins else None,
            max_relaxed_gap_at=max(closures)[1] if closures else None,
            glasses_tests=glass.samples,
        )
    return result


if __name__ == "__main__":
    work, dest, *who = sys.argv[sys.argv.index("--") + 1 :]
    data = {}
    for name in who or CUTS:
        data[name] = inspect(Path(work), name)
        print("VALIDATE", name, data[name], flush=True)
    Path(dest).write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    for row in data.values():
        assert not row["lid_or_lip_issues"] and not row["glasses"]
        assert row["min_open_pupil_clearance_mm"] > 0 and row["max_seam_mm"] < 0.001
