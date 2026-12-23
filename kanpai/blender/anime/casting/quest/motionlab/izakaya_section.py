"""Check the actual wrist silhouette, including armature and pressure correctives.

Sample the final mesh with a stack of planes crossing the carpus. Angles
alone cannot tell whether the skinned wrist pinches during a lift.
"""

from pathlib import Path
import argparse
import json
import sys
import numpy as np

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]

from handpose import sizes
from joints import unit, dot, length
from izakaya_motion import palm_frame, take
from izakaya_lens import ALL

SECTIONS = np.array([-36.0, -24.0, -12.0, 0.0, 12.0, 24.0, 36.0])


def basis(t, side):
    v, r, _ = palm_frame(t, side)
    o = t.at("Wrist" + side)
    fore = unit(o - t.at("Forearm" + side))
    normal = unit(fore + v)
    span = unit(r - dot(normal, r)[:, None] * normal)
    depth = unit(np.cross(normal, span))
    return o, np.stack((normal, span, depth), axis=-1)


def slice_width(q, edges, levels):
    """Exact crossings of mesh edges with planes in the wrist frame."""
    x = q[:, 0]
    a, b = edges.T
    low, high = x[a], x[b]
    active = (np.maximum(low, high) >= levels[0]) & (np.minimum(low, high) <= levels[-1])
    a, b = a[active], b[active]
    points = []
    for section in levels:
        selection = (x[a] < section) != (x[b] < section)
        i, j = a[selection], b[selection]
        if len(i) < 4:
            raise ValueError(f"No closed section at {section}")
        v = (section - x[i]) / (x[j] - x[i])
        cut = q[i, 1:] + v[:, None] * (q[j, 1:] - q[i, 1:])
        bounds = np.stack([cut.min(0), cut.max(0)])
        points.append(np.r_[bounds[1] - bounds[0], bounds.mean(0)])
    return np.array(points)


def sweep(actor, scene, tag):
    import bpy
    from izakaya_palm import read

    t = actor.take
    base, r = basis(t, tag)
    scale = sizes(t.who)
    target = SECTIONS * scale
    ob = actor.surfaces["Arm" + tag]
    values = []
    for i in range(t.F):
        scene.frame_set(i + 1)
        g = bpy.context.evaluated_depsgraph_get()
        m = ob.evaluated_get(g).data
        q = ((read(m) - base[i]) * 1000.0) @ r[i]
        edges = np.empty((len(m.edges), 2), "i4")
        m.edges.foreach_get("vertices", edges.ravel())
        values.append(slice_width(q, edges, target))
    p = np.stack(values)
    width = p[:, :, 0]
    depth = p[:, :, 1]
    axis = p[:, :, 2:]
    # Distance from the wrist section centre to the midline between the
    # neighbouring cuts. Preserve deliberately asymmetrical wrist shapes.
    kink = length(axis[:, 3] - (axis[:, 2] + axis[:, 4]) * 0.5)

    def limits(a):
        return np.stack([a.min(0), a.max(0)]).round(3).tolist()

    if not np.all(np.isfinite(p)) or min(width.min(), depth.min()) <= 0:
        raise ValueError((t.who, tag))
    return dict(
        side=tag,
        samples=t.F,
        offsets_mm=target.round(3).tolist(),
        width_mm=limits(width),
        depth_mm=limits(depth),
        peak_center_offset_mm=round(float(kink.max()), 4),
        peak_center_change_mm=round(float(length(np.diff(axis[:, 3], axis=0)).max()), 4),
        peak_width_change_mm=round(float(np.max(np.abs(np.diff(width[:, 3])))), 4),
        peak_depth_change_mm=round(float(np.max(np.abs(np.diff(depth[:, 3])))), 4),
    )


def check(work, cache, name):
    from actor import Actor
    from performer import bake
    from izakaya_palm import hands
    from studio import clear

    scene = clear()
    t = take(work, name)
    scene.frame_end = t.F
    a = Actor(name, detail=1, shot="28d").setup(["skin"])
    bake(a, t, world=False)
    hands(a, t, cache)
    (tag,) = t.props
    free = ".L" if tag == ".R" else ".R"
    return dict(grip=sweep(a, scene, tag), free=sweep(a, scene, free))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("cache", type=Path)
    p.add_argument("cast", nargs="*")
    opts = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    for name in opts.cast or ALL:
        result = check(opts.work, opts.cache, name)
        (opts.cache / (name + "-section.json")).write_text(
            json.dumps(result, allow_nan=False, indent=2) + "\n"
        )
        for tag, record in result.items():
            print(
                "WRIST",
                name,
                tag,
                *(v for k, v in record.items() if k.startswith("peak_")),
                flush=True,
            )
