"""Follow the same skin vertices in the travelling handle's local coordinates."""

import argparse
import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from motion_guide import source
from apply_take import load, source_digest
from actor import Actor
from inspect_scarf import surfaces
from joints import point
from line import bag
from performer import bake, key_object
from studio import clear


def stats(x):
    return {
        k: round(float(v), 4)
        for k, v in zip(("median", "p95", "max"), np.percentile(abs(x), [50, 95, 100]), strict=True)
    }


def summary(p):
    # Rotation around the long axis is allowed as the briefcase swings.
    axial = p[:, :, 0] - p[0, :, 0]
    radius = np.linalg.norm(p[:, :, 1:], axis=2)
    radial = radius - radius[0]
    return dict(
        axial_drift_mm=stats(axial),
        radial_change_mm=stats(radial),
        change_in_handle_frame_mm=stats(np.linalg.norm(p - p[0], axis=2)),
    )


def run(work, out):
    s = clear()
    t = load(source(work, "23", "Lead"), work)
    s.frame_end = t.F
    a = Actor(t.who, detail=0.84, shot="23").setup(["skin"])
    bake(a, t, props=False)
    handle = bag()
    key_object(handle, t.case, "Grip")
    ob, tri = surfaces([("hand", a.surfaces["Arm.R"])])["hand"]
    traces = []
    nearest = []
    count = None
    for q in range((t.F - 1) * 4 + 1):
        s.frame_set(1 + q // 4, subframe=(q % 4) / 4.0)
        graph = bpy.context.evaluated_depsgraph_get()
        local = np.linalg.inv(np.asarray(handle.evaluated_get(graph).matrix_world))
        matrix = local @ np.asarray(ob.evaluated_get(graph).matrix_world)
        hand = 1000 * point(matrix, tri.read(ob, graph))
        radius = np.linalg.norm(hand[:, 1:], axis=1)
        # Central 110 mm of the 134 mm straight segment. Its nominal radius
        # in line.bag is 12.1 mm. Ignore the two bends, mounts and fasteners.
        inside = np.flatnonzero(abs(hand[:, 0]) < 55)
        if q == 0:
            ids = inside[abs(radius[inside] - 12.1) <= 0.6]
            count = len(hand)
            print(
                "WITNESSES",
                len(ids),
                count,
                np.round(np.percentile(radius[inside], [0, 0.01, 0.1, 1]), 2),
                flush=True,
            )
        if len(hand) != count or not len(ids):
            raise ValueError("No persistent near-handle skin vertices")
        nearest.append(float(radius[inside].min()))
        traces.append(hand[ids].copy())
    p = np.array(traces)
    test = p.copy()
    test[len(test) // 2, :, 0] += 20.0
    control = summary(test)["axial_drift_mm"]["max"]
    if control < 19.0:
        raise ValueError("20 mm slip was missed")
    result = dict(
        shot="23",
        pose=source_digest(t),
        part="Arm.R",
        frame="briefcase",
        fps=25,
        samples_hz=100,
        samples=len(p),
        vertex_count=count,
        reference_vertices=len(ids),
        nominal_radius_mm=12.1,
        reference_band_mm=0.6,
        straight_region_mm=[-55.0, 55.0],
        nearest_radius_range_mm=np.round([min(nearest), max(nearest)], 4).tolist(),
        center=summary(p[::4]),
        quarter_frame=summary(p),
        control_20mm=control,
        scope="Fixed material samples near the handle at frame 1. Local roll is free. Not force or pressure.",
    )
    out.write_text(json.dumps(result, indent=2) + "\n")
    print("HANDLE", result["quarter_frame"], result["nearest_radius_range_mm"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    run(**vars(p.parse_args(sys.argv[sys.argv.index("--") + 1 :])))
