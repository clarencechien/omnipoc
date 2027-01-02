"""Measure both hands, the worn cuff and the watch against a raised glass.

Blender -- WORK OUTPUT [--actors Lead Junior ...] [--ticks 1 42 ...].
The overlap test uses every triangle. The distances are sampled upper bounds,
not a certificate of tangent contact and not the pressure on a finger.
"""

from pathlib import Path
from collections import Counter
import argparse, json, sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sweep_stage
from score import LENGTH

CARRY = {"Lead": ".R", "Junior": ".R", "Senior": ".L", "Bob": ".R", "Pony": ".L"}
PARTS = (
    "Tankard | foot",
    "Tankard | flutes",
    "Rim | rolled",
    "Rim | heavy base",
    "Tankard | handle",
    "Handle seat",
    "Handle seat",
)
TARGETS = {"handle": "Tankard | handle", "glass": "Tankard | flutes"}
SAMPLE = 96


def objects(a, tag):
    from sweep_foldcheck import part

    sleeve = "Set sleeve" if a.suit else "Lantern" if a.who == "Bob" else "Bunched sleeve"
    extras = (
        ("Sleeve hem", "Barrel cuff", "Shirt sleeve lining")
        if a.suit
        else ("Smocked cuff", "Cuff return")
    )
    result = {s: a.surfaces["Arm" + s] for s in (".L", ".R")}
    result.update({s: a.surfaces[s + tag] for s in (sleeve, *extras)})
    result["inside"] = part(a, "Lining | " + sleeve + tag)
    if a.suit:
        result["edge"] = a.cuff_edges[tag]
    if a.who == "Senior":
        from sweep_watchseat import confirm

        confirm(a)
        result.update(a.timepiece)
    return result


def parts(drink):
    result = {}
    for piece in drink.children:
        label = piece.name.split(".")[0]
        if label in PARTS:
            result[piece.name] = piece
    if Counter(n.split(".")[0] for n in result) != Counter(PARTS):
        raise ValueError(("Unexpected glass", sorted(result)))
    return result


def sample_groups(arm, mesh, tag):
    # Use interpolated skin weights on the same evaluated vertices used
    # for the triangle test. No dependence on mesh IDs in a reference pose.
    labels = {g.index: g.name for g in arm.vertex_groups}
    ids = [[] for _ in range(5)]
    for v in mesh.vertices:
        if not v.groups:
            continue
        group = max(v.groups, key=lambda r: r.weight)
        label = labels[group.group]
        if label.startswith("Finger.") and label.endswith(tag):
            ids[int(label.split(".")[1]) - 1].append(v.index)
    if min(map(len, ids)) < SAMPLE:
        raise ValueError(("Incomplete digit labels", list(map(len, ids))))
    return [np.asarray(v) for v in ids]


def near(vertices, markers, tree, center):
    # Shortlist a fixed number of vertices per digit by distance to the
    # vertical axis. The final distances are to the actual curved surface.
    radius = (vertices[:, 0] - center) ** 2 + vertices[:, 1] ** 2
    out = []
    for indices in markers:
        subset = indices[np.argpartition(radius[indices], SAMPLE - 1)[:SAMPLE]]
        gap = min(tree.find_nearest(p)[3] for p in vertices[subset])
        out.append(float(gap) * 1000)
    return out


def distances(rows):
    a = np.asarray(rows)
    if a.ndim != 2 or a.shape[1] != 5 or not np.isfinite(a).all() or a.min() < 0:
        raise ValueError("Check nearest glass samples")
    return np.percentile(a, [0, 50, 100], axis=0).T.round(4).tolist()


def inspect(work, who, ticks, *, shot="21"):
    if shot != "21" and (shot, who) != ("13", "Lead"):
        raise ValueError("Check how the guest holds this mug")
    import bpy
    from inspect_hands import Triangles
    from sweep_probe import takes, prepare
    from glassware import Stein
    from joints import point

    t = next(t for t in takes(work, shot) if t.who == who)
    a = prepare(t, work)
    tag = CARRY[who]
    if set(a.drinks) != {tag} or t.F != LENGTH[shot]:
        raise ValueError("Check drink and edit frame")
    parent = a.drinks[tag]
    glass = Stein(a, t, tag, parent)
    bodies = objects(a, tag)
    vessel = parts(parent)
    for ob in vessel.values():
        for mod in ob.modifiers:
            if mod.type == "SUBSURF":
                mod.levels = mod.render_levels
    scene = bpy.context.scene
    meshes = {n: Triangles() for n in bodies}
    # The seven rigid pieces do not include the animated liquid or spray.
    solids = {}
    local = {}
    groups = None
    streams = {k: [] for k in TARGETS}
    hits = []
    count = 0
    for tick in ticks:
        scene.frame_set(tick)
        graph = bpy.context.evaluated_depsgraph_get()
        inv = np.linalg.inv(np.array(parent.evaluated_get(graph).matrix_world))
        for name, ob in vessel.items():
            matrix = inv @ np.array(ob.evaluated_get(graph).matrix_world)
            if name not in solids:
                q = Triangles()
                solids[name] = q.tree(point(matrix, q.read(ob, graph)))
                local[name] = matrix
            elif not np.allclose(matrix, local[name], atol=2e-6, rtol=0):
                raise ValueError(("Non-rigid mug", tick, name))
        for label, ob in bodies.items():
            item = ob.evaluated_get(graph)
            vertices = point(inv @ np.array(item.matrix_world), meshes[label].read(ob, graph))
            shape = meshes[label].tree(vertices)
            for name, tree in solids.items():
                overlap = shape.overlap(tree)
                if overlap:
                    hits.append([tick, label, name, len(overlap)])
                    if len(hits) <= 4:
                        print("GLASS CONTACT", who, hits[-1], flush=True)
                count += 1
            if label == tag:
                if groups is None:
                    groups = sample_groups(ob, item.data, tag)
                for k, name in TARGETS.items():
                    streams[k].append(
                        near(
                            vertices,
                            groups,
                            solids[name],
                            0.0 if k == "handle" else glass.center[0],
                        )
                    )
        if tick % 50 == 0:
            print("GLASS", who, tick, count, len(hits), flush=True)
    out = dict(
        tag=tag,
        frames=len(ticks),
        ticks=[min(ticks), max(ticks)],
        layers=sorted(bodies),
        tests=count,
        overlap=hits,
        upper_mm={k: distances(v) for k, v in streams.items()},
    )
    print("GLASS CHECK", who, count, len(hits), out["upper_mm"], flush=True)
    return out


def layer_names(who):
    from cheers_tailoring import WATCH

    required = {".R", ".L", "inside"}
    if who in ("Bob", "Pony"):
        required.update(
            ("Smocked cuff", "Cuff return", "Lantern" if who == "Bob" else "Bunched sleeve")
        )
    else:
        required.update(("Set sleeve", "Sleeve hem", "Barrel cuff", "Shirt sleeve lining", "edge"))
        if who == "Senior":
            required.update(WATCH)
    return required


def confirm_hold(who, tag, row, n):
    """Validate hand and clothing coverage against the seven solids on the take clock."""
    layers = set(row["layers"])
    expected = len(layer_names(who))
    if (
        row["tag"] != tag
        or row["frames"] != n
        or row["ticks"] != [1, n]
        or layers != layer_names(who)
        or len(row["layers"]) != expected
        or row["overlap"]
        or row["tests"] != n * len(PARTS) * expected
    ):
        raise ValueError((who, "Check the hands against the glass"))
    if set(row["upper_mm"]) != set(TARGETS):
        raise ValueError("Missing finger samples")
    for series in row["upper_mm"].values():
        p = np.asarray(series)
        if (
            p.shape != (5, 3)
            or not np.isfinite(p).all()
            or p.min() < 0
            or np.any(np.diff(p, axis=1) < 0)
        ):
            raise ValueError("Check five finger distances")
    return row["tests"]


def check(report):
    if (
        report["shot"] != "21"
        or sorted(report["parts"]) != sorted(PARTS)
        or report["samples"] != SAMPLE
        or set(report["actors"]) != set(CARRY)
    ):
        raise ValueError("Incomplete mug test")
    n = LENGTH["21"]
    count = 0
    for who, tag in CARRY.items():
        count += confirm_hold(who, tag, report["actors"][who], n)
    return count


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--actors", nargs="+", choices=CARRY)
    p.add_argument("--ticks", nargs="+", type=int)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    ticks = args.ticks or range(1, LENGTH["21"] + 1)
    report = dict(
        shot="21",
        parts=list(PARTS),
        samples=SAMPLE,
        actors={who: inspect(args.work, who, ticks) for who in args.actors or CARRY},
    )
    with args.output.open("x") as f:
        json.dump(report, f, indent=2, allow_nan=False)
        f.write("\n")
    if args.ticks is None and args.actors is None:
        print("CHECKED", check(report))


if __name__ == "__main__":
    main()
