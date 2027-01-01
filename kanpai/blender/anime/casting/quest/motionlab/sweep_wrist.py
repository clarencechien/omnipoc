"""Fit the right shirt opening seen in the card and badge close-ups.

The shirt, piping and its turned edge come from a single 16 x 68 grid.
Use minimum clearance at each station, not the mean around the whole wrist.
All distances in the fitting records are in millimetres.
"""

import argparse
from pathlib import Path
import sys, json
from unittest.mock import patch
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sweep_stage  # Sets up sibling animation modules outside Blender.
from cheers_tailoring import ROWS

SHOTS = ("07", "17")
# Relative to the initial 0.856 cut, after contact and subdivision.
# fmt: off
SECTORS={
    "17": [
        [7.03, 6.86, 5.1, 4.41, 4.41, 4.42, 4.4, 4.42, 6.11, 8.77, 10.7, 10.8, 9.32, 7.44, 6.19, 5.98, 6.41],
        [8.17, 7.36, 5.53, 4.5, 4.43, 4.43, 4.41, 5.11, 7.07, 9.58, 11.97, 13.21, 12.02, 9.91, 8.12, 7.64, 7.77],
        [8.4, 7.39, 5.59, 5.15, 5.02, 4.93, 5.01, 6.5, 8.39, 10.42, 12.66, 14.32, 14.14, 12.04, 9.83, 8.9, 8.68],
        [7.82, 6.64, 5.69, 5.83, 6.31, 4.38, 3.75, 3.53, 4.27, 7.03, 12.97, 15.27, 15.94, 13.79, 11.29, 8.97, 8.21],
    ],
    "07": [
        [6.2, 5.81, 4.65, 4.3, 4.37, 4.42, 4.43, 5.1, 7.71, 10.92, 13.16, 12.91, 11.08, 9.11, 7.8, 6.92, 6.51],
        [7.11, 6.37, 4.99, 4.34, 4.37, 4.48, 5.0, 6.3, 8.76, 11.95, 14.85, 15.7, 13.93, 11.71, 9.82, 8.43, 7.73],
        [7.33, 6.46, 5.01, 4.64, 4.77, 5.2, 5.99, 7.38, 9.65, 12.13, 14.44, 17.28, 16.32, 14.15, 11.81, 9.9, 8.4],
        [6.57, 5.84, 4.9, 4.97, 5.83, 6.62, 7.46, 6.92, 4.8, 4.88, 6.79, 10.08, 13.63, 16.13, 13.62, 11.06, 8.08],
    ],
}
# fmt: on
REVISION = "fitted right barrel v2"


def measure_sectors(samples):
    a = np.asarray(samples)
    if a.ndim != 3 or a.shape[1:] != (len(ROWS), 68) or len(a) == 0 or not np.isfinite(a).all():
        raise ValueError("Missing cuff measurement")
    groups = np.roll(a, 2, axis=-1).reshape(len(a), len(ROWS), 17, 4)
    return np.round(groups.min(axis=(0, 3)), 2)


def periodic(row):
    # The spoke for each sector is half a column before the sector index.
    # Smooth the interpolated allowances in both directions across the seam.
    samples = np.interp((np.arange(68) + 0.5) / 4, np.arange(17), row, period=17)
    return np.convolve(
        np.pad(samples, (3, 3), mode="wrap"),
        np.array([1.0, 2.0, 3.0, 4.0, 3.0, 2.0, 1.0]) / 16,
        "valid",
    )


def take_in(q, axes, amount):
    if q.shape != (16, 68, 3) or amount.shape != (16, 68) or not np.isfinite(q).all():
        raise ValueError("Incorrect shirt panel")
    # Preserve each stitch height on the slanted rim. Only the width and
    # depth of the opening change. The shirt panel is in drawing units.
    radial = q - q.mean(axis=1, keepdims=True)
    radial[:, :, 2] = 0
    radius = np.linalg.norm(radial * np.abs(axes), axis=2) * 1000.0
    if not np.all(radius > amount + 9.0):
        raise ValueError("Check sleeve scale")
    return q - radial * (amount / radius)[..., None]


def trim(stations, *, limit=9.3):
    """Fair the 17 sectors around each row and interpolate down the sleeve."""
    s = np.asarray(stations)
    if s.shape != (len(ROWS), 17) or not np.isfinite(s).all() or s.min() < 0:
        raise ValueError("Expected four complete rings")
    if not np.isfinite(limit) or not 0 < limit <= 15:
        raise ValueError("Check cuff allowance")
    cut = np.clip((s - 4.9) * 0.89, 0.0, limit)
    around = np.stack([periodic(v) for v in cut])
    along = np.column_stack([np.interp(np.arange(16), ROWS, r) for r in around.T])
    # Let the cuff taper progressively, with no crease at a sampling ring.
    w = np.array([1.0, 2.0, 3.0, 2.0, 1.0]) / 9.0
    return np.stack(
        [np.convolve(np.pad(row, (2, 2), mode="edge"), w, "valid") for row in along.T], axis=1
    )


def shape(actor, label, q):
    if actor.who == "Lead" and actor.shot in SECTORS and label == "Barrel cuff.R":
        q[:] = take_in(q, actor.axes, trim(SECTORS[actor.shot]))
        actor.fitted_barrel = REVISION


def gauge(work, k, initial=False, ticks=None):
    import bpy
    from mathutils.bvhtree import BVHTree
    from sweep_audit import takes
    from sweep_probe import prepare
    from sweep_foldcheck import part
    import sweep_wrist
    import sweep_barrel
    from izakaya_palm import read

    t = next(t for t in takes(work, k) if t.who == "Lead")
    with patch.object(
        sweep_wrist, "shape", (lambda *a: None) if initial else sweep_wrist.shape
    ), patch.object(sweep_barrel, "office", (lambda *a: False) if initial else sweep_barrel.office):
        a = prepare(t, work)
    if getattr(a, "fitted_barrel", None) != (None if initial else REVISION):
        raise ValueError("Check sleeve selection")
    arm = a.surfaces["Arm.R"]
    shirt = a.surfaces["Barrel cuff.R"]
    pieces = {
        "shirt": shirt,
        "facing": a.surfaces["Shirt sleeve lining.R"],
        "edge": a.cuff_edges[".R"],
        "sleeve": part(a, "Set sleeve.R"),
        "inside": part(a, "Lining | Set sleeve.R"),
        "hem": part(a, "Sleeve hem.R"),
    }
    pairs = [(p, "arm") for p in pieces] + [
        (p, q) for p in ("shirt", "facing", "edge") for q in ("sleeve", "inside", "hem")
    ]
    rows = []
    for i in ticks or range(1, t.F + 1):
        bpy.context.scene.frame_set(i)
        graph = bpy.context.evaluated_depsgraph_get()
        skin = BVHTree.FromObject(arm, graph)
        pose = np.asarray(arm.evaluated_get(graph).matrix_world)
        trees = {"arm": skin}
        for name, ob in pieces.items():
            if not np.allclose(ob.evaluated_get(graph).matrix_world, pose, atol=1.0e-6):
                raise ValueError(("Object space changed", name))
            trees[name] = BVHTree.FromObject(ob, graph)
        contacts = {}
        for p, q in pairs:
            hits = trees[p].overlap(trees[q])
            if hits:
                contacts[p + "/" + q] = len(hits)
        points = read(shirt.evaluated_get(graph).data)[: 16 * 68].reshape(16, 68, 3)[list(ROWS)]
        d = np.array([[skin.find_nearest(p)[-1] * 1000 for p in row] for row in points])
        if ticks or i % 25 == 0 or contacts:
            print(
                "WRIST",
                k,
                i,
                contacts,
                "near",
                round(float(d.min()), 3),
                "lip",
                np.percentile(d[-1], [0, 50, 100]).round(2),
                flush=True,
            )
        rows.append([i, contacts, d.round(3).tolist()])
    return rows


def report(k, rows):
    from score import LENGTH

    if [i for i, _, _ in rows] != list(range(1, LENGTH[k] + 1)):
        raise ValueError((k, "Incomplete wrist check"))
    d = np.asarray([r[-1] for r in rows])
    edge = d[:, -1, :]
    return dict(
        frames=len(rows),
        vertices=len(rows) * len(ROWS) * 68,
        intersects=[[i, c] for i, c, _ in rows if c],
        min_mm=round(float(d.min()), 3),
        sector_min_mm=measure_sectors(d).tolist(),
        opening_mm=dict(
            zip(("min", "median", "max"), np.percentile(edge, [0, 50, 100]).round(3).tolist())
        ),
        widest_at=int(edge.max(axis=1).argmax() + 1),
    )


def compare(initial, revised):
    from score import LENGTH

    if set(initial) != set(revised) or set(initial) != set(SHOTS) or set(SECTORS) != set(SHOTS):
        raise ValueError("Require both right wrist close-ups")
    for k in SHOTS:
        a, b = initial[k], revised[k]
        for scan in (a, b):
            if scan["frames"] != LENGTH[k] or scan["vertices"] != LENGTH[k] * 68 * len(ROWS):
                raise ValueError((k, "Check every cuff row"))
            if scan["intersects"] or scan["min_mm"] < 3.0:
                raise ValueError((k, "Inspect the cuff facing or the sleeve lining"))
        if not np.allclose(SECTORS[k], a["sector_min_mm"], atol=0.03, rtol=0):
            raise ValueError((k, "The reference fitting changed"))
        if any(b["opening_mm"][key] >= a["opening_mm"][key] for key in ("median", "max")):
            raise ValueError((k, "The opening did not get closer to the wrist"))
    return dict(
        revision=REVISION,
        side=".R",
        rows=list(ROWS),
        columns=68,
        checks="Final subdivision. Six panels against skin plus three shirt surfaces against each of three jacket layers per tick.",
        initial=initial,
        revised=revised,
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    if "--" not in sys.argv:
        p.add_argument("initial", type=Path)
        p.add_argument("revised", type=Path)
        p.add_argument("out", type=Path)
        args = p.parse_args()
        data = compare(json.loads(args.initial.read_bytes()), json.loads(args.revised.read_bytes()))
        with args.out.open("x") as output:
            json.dump(data, output, indent=2, allow_nan=False)
            output.write("\n")
        return
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("shots", choices=SHOTS, nargs="+")
    p.add_argument("--ticks", nargs="+", type=int)
    p.add_argument("--initial", action="store_true")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    data = {}
    for k in args.shots:
        raw = gauge(args.work, k, args.initial, args.ticks)
        data[k] = raw if args.ticks else report(k, raw)
    with args.out.open("x") as output:
        json.dump(data, output, indent=2, allow_nan=False)
        output.write("\n")


if __name__ == "__main__":
    main()
