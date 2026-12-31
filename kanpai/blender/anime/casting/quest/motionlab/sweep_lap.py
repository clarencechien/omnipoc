"""Keep the coat over the seated thigh during the applause.

The front drapes over the trouser cap but the free side of the skirt has to
fall back around the hip. The adjustment is applied to both simulated layers
before mapping the pocket flap, welt, dart and hem to their moving supports.
"""

import argparse
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sweep_stage
from joints import smooth

FITTED = {"03", "09", "10", "11", "12", "13", "26", "27", "28a", "28b", "28c"}
# The desk pose already clears the lap without turning the corner.
# Measure it on set without changing its drape.
MEASURED = FITTED | {"19"}


def active(t):
    return t.who == "Senior" and t.shot in FITTED and t.seated


def return_fold(points, trim=0.036, fall=0.036):
    """Bend a free corner in material space, keeping the vent and seams."""
    _, n, m, _ = points.shape
    target = points.copy()
    for axis in (1, 2):
        eye = np.eye(points.shape[axis])
        bend = np.diff(eye, n=2, axis=0)
        relax = np.linalg.inv(eye + 3.4 * bend.T @ bend)
        layout = "rs,fsmk->frmk" if axis == 1 else "rs,fnsk->fnrk"
        target = np.einsum(layout, relax, target)
    u = np.linspace(0, 1, n)[:, None]
    v = np.linspace(0, 1, m)
    edge = smooth((u - 0.59) / 0.295) * smooth(v / 0.11) * smooth((0.655 - v) / 0.17)
    shift = target - points
    shift *= 0.043 / np.sqrt(0.043**2 + np.sum(shift * shift, axis=-1, keepdims=True))
    pressure = smooth((-target[..., 0] - 0.129) / 0.156)
    shift[..., 0] += trim * pressure
    shift[..., 1] += 0.49 * trim * pressure
    shift[..., 2] -= fall * pressure * smooth((u - 0.595) / 0.395)
    return shift * edge[None, :, :, None]


def settle(a, panels, outer, lining):
    if not active(a.take):
        return
    from deform import skin

    p = next(p for p in panels if p.name == "Coat forepart.R")
    posed = skin(a.take, p.grid, p.groups) + outer[:, p.assign]
    shift = return_fold(posed)
    for layer in (outer, lining):
        layer[:, p.assign] += shift


def pieces(actor):
    cloth = {}
    for o in actor.rig.children:
        if o.type != "MESH" or o.hide_render:
            continue
        if o.name.startswith(
            ("Coat forepart", "Lining | Coat forepart", "Pocket flap", "Trouser fronts")
        ):
            cloth[o.name.split(" | Senior")[0]] = o
    trousers = next(ob for name, ob in cloth.items() if name.startswith("Trouser fronts"))
    panels = {name: ob for name, ob in cloth.items() if ob != trousers}
    if len(panels) != 6:
        raise ValueError(sorted(cloth))
    return trousers, panels


def scan(trousers, panels, graph):
    from mathutils.bvhtree import BVHTree

    collisions = []
    legs = BVHTree.FromObject(trousers, graph)
    M = trousers.evaluated_get(graph).matrix_world
    for name, ob in panels.items():
        if not np.allclose(M, ob.evaluated_get(graph).matrix_world, atol=1e-6):
            raise ValueError((name, "Different transform"))
        count = len(legs.overlap(BVHTree.FromObject(ob, graph)))
        if count:
            collisions.append([name, count])
    return collisions


def validate(info):
    """Check both sides of the seated coat on the same evaluated frames."""
    rows = info["edge"]
    if not rows or [r[0] for r in rows] != info["frames"]:
        raise ValueError("Check the table on every lap frame")
    if info["intersections"]:
        raise ValueError(("Trousers", info["intersections"][:5]))
    if found := [(i, p) for i, _, p in rows if p]:
        raise ValueError(("Table", found[:5]))
    if "shirt" in info and any(side["review"] for side in info["shirt"]["sides"].values()):
        raise ValueError(("Shirt", info["shirt"]))


def inspect(work, shot, ticks=None, *, original=False, shirt=False):
    import bpy
    from unittest.mock import patch
    from contextlib import nullcontext
    from sweep_probe import takes, prepare, surface, table_tree, clearance
    from score import LENGTH
    from sweep_sections import source_time
    import applause, celebrate, finale

    controller = applause.applaud if shot == "27" else applause.STOCK
    with patch.object(celebrate, "applaud", controller), patch.object(
        finale, "applaud", controller
    ):
        t = next(t for t in takes(work, shot) if t.who == "Senior")
    import sweep_lap

    with patch.object(sweep_lap, "FITTED", set()) if original else nullcontext():
        fitting = sweep_lap.active(t)
        actor = prepare(t, work)
    trousers, panels = pieces(actor)
    scene = bpy.context.scene
    bench, _ = surface(t)
    solid = table_tree(bench)
    hits, edge, sides = [], [], []
    times = list(ticks or range(1, LENGTH[shot] + 1))
    if shirt:
        import sweep_shirt

        if times != list(range(1, LENGTH[shot] + 1)):
            raise ValueError("The shirt audit needs all edit ticks")
        landmarks = sweep_shirt.mark(actor)
    for i in times:
        now = source_time(i, t.F, LENGTH[shot])
        scene.frame_set(int(now), subframe=now - int(now))
        graph = bpy.context.evaluated_depsgraph_get()
        hits.extend([[i, name, count] for name, count in scan(trousers, panels, graph)])
        # An upward correction over the lap changes which vertices are near
        # the edge. Check the full outfit on this same graph, including trims.
        near = list(clearance(actor, graph, bench, solid))
        closest = min((mm for _, zone, mm, *_ in near if zone), default=None)
        edge.append([i, closest, [list(row) for row in near if row[3] or row[4]]])
        if shirt:
            notes = sweep_shirt.inspect(actor, landmarks, graph, min(t.F, round(now)))
            sides.append(dict(tick=i, shirt=notes))
        if i == times[0] or i % 25 == 0:
            print("LAP", shot, i, len(hits), sum(bool(e[2]) for e in edge), flush=True)
    return dict(
        edge=edge,
        **({"shirt": sweep_shirt.summary(sides, LENGTH[shot])} if shirt else {}),
        shot=shot,
        actor="Senior",
        keys=t.F,
        fitted=bool(fitting),
        panels=sorted(panels),
        frames=times,
        intersections=hits,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("shot")
    parser.add_argument("--ticks", type=int, nargs="+")
    parser.add_argument("--original", action="store_true")
    parser.add_argument(
        "--shirt", action="store_true", help="Also scan the side seams at all ticks"
    )
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    info = inspect(args.work, args.shot, args.ticks, original=args.original, shirt=args.shirt)
    with args.out.open("x") as f:
        json.dump(info, f, indent=2)
        f.write("\n")
    if args.strict:
        validate(info)
