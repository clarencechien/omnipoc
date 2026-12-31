"""Evaluate the complete working sleeve on the three Lead inserts.

The cosmetic hem is a separate object. Compare it with both simulated
layers, then test contact with the watch or the other hand in arm space.
"""

import argparse, json, sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_audit import takes
from sweep_roll import CONTACT, AMOUNT, WORKING
from joints import unit
from score import LENGTH

SHELL = (
    "Set sleeve.L",
    "Lining | Set sleeve.L",
    "Sleeve hem.L",
    "Barrel cuff.L",
    "Shirt sleeve lining.L",
)
OPPOSITE = (
    "Arm.R",
    "Set sleeve.R",
    "Barrel cuff.R",
    "Sleeve hem.R",
    "Lining | Set sleeve.R",
    "Shirt sleeve lining.R",
)


def local_vertices(ob, graph, reference):
    target = ob.evaluated_get(graph)
    mesh = target.data
    pts = np.empty((len(mesh.vertices), 3), "f")
    mesh.vertices.foreach_get("co", pts.ravel())
    change = np.asarray(reference.matrix_world.inverted() @ target.matrix_world)
    return pts @ change[:3, :3].T + change[:3, 3]


def mesh_tree(ob, graph, reference, *, free_hand=False):
    from mathutils.bvhtree import BVHTree

    vertices = local_vertices(ob, graph, reference)
    mesh = ob.evaluated_get(graph).data
    triangles = np.empty((len(mesh.loop_triangles), 3), np.int32)
    mesh.loop_triangles.foreach_get("vertices", triangles.ravel())
    if free_hand:
        above = np.empty(len(vertices), "f")
        mesh.attributes["at_wrist"].data.foreach_get("value", above)
        triangles = triangles[(above[triangles] > -12).all(axis=1)]
        if not len(triangles):
            raise ValueError("Free hand has no faces")
    return vertices, BVHTree.FromPolygons(vertices, triangles, all_triangles=True)


def part(actor, label):
    found = [
        o
        for o in actor.rig.children
        if o.type == "MESH" and not o.hide_render and o.name.startswith(label)
    ]
    if len(found) != 1:
        raise ValueError((label, "Expected one sleeve part", len(found)))
    return found[0]


def require_keys(actor):
    for name in SHELL:
        mesh = part(actor, name).data
        if not mesh.shape_keys or "Gather" not in mesh.shape_keys.key_blocks:
            raise ValueError((name, "The roll did not reach the fabric"))
        if mesh.shape_keys.key_blocks["Gather"].relative_key != mesh.shape_keys.reference_key:
            raise ValueError((name, "Roll must be independent of the shoulder key"))


def measure(work, k, ticks=None):
    import bpy
    from mathutils import Matrix, Vector
    from sweep_probe import prepare
    import party

    t = next(t for t in takes(work, k) if t.who == "Lead")
    a = prepare(t, work, dress=k == "17")
    drivers = []
    other = {}
    if k == "17":
        other = {name: part(a, name) for name in OPPOSITE}
    else:
        fit = party.wristwatch(drivers, t, a)
        for root, _ in drivers:
            for ob in root.children_recursive:
                if ob.type == "MESH" and not ob.hide_render:
                    other[ob.name] = ob
        if not other:
            raise ValueError("Missing watch geometry")
    coat = {name: part(a, name) for name in SHELL}
    require_keys(a)
    left = part(a, "Arm.L")
    barriers = {}
    if k == "17":
        # Sample the relaxed fingers from the same side of the wrist as
        # the knuckle test. Only the other arm and front clothing count.
        from sweep_lap import pieces

        legs, panels = pieces(a)
        barriers = {"Trouser fronts": legs, **panels}
        q = left.data.attributes.new("at_wrist", "FLOAT", "POINT")
        z = a.art(np.array([v.co for v in left.data.vertices]))[:, 2]
        q.data.foreach_set("value", (z - a.block.wrist[2]).astype("f"))
    rows = []
    for i in ticks or range(1, t.F + 1):
        bpy.context.scene.frame_set(i)
        for root, track in drivers:
            root.matrix_world = Matrix(track[i - 1].tolist())
        if k != "17":
            fit(i, (i - 1) / (t.F - 1))
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        wrist = t.at("Wrist.L")[i - 1]
        axis = unit(t.at("Forearm.L")[i - 1] - wrist)
        ref = left.evaluated_get(graph)
        targets = {s: mesh_tree(o, graph, ref) for s, o in other.items()}
        row = dict(
            tick=i,
            shift_mm=round(float(t.roll[i - 1] * AMOUNT * 1000), 4) if k == "17" else 58.0,
            cuff_mm={},
            contacts=[],
        )
        if barriers:
            _, fingers = mesh_tree(left, graph, ref, free_hand=True)
            checks = {
                **targets,
                **{name: mesh_tree(ob, graph, ref) for name, ob in barriers.items()},
            }
            for label, (_, tree) in checks.items():
                hits = fingers.overlap(tree)
                if hits:
                    row["contacts"].append(["Left hand", label, len(hits)])
        for name, ob in coat.items():
            verts, surface = mesh_tree(ob, graph, ref)
            row["cuff_mm"][name] = round(float(np.min((verts - wrist) @ axis) * 1000), 4)
            for label, (cloud, tree) in targets.items():
                hits = surface.overlap(tree)
                if hits:
                    row["contacts"].append([name, label, len(hits)])
            if k == "17" and name == SHELL[0] and CONTACT[0] - 1 <= i <= CONTACT[1] + 1:
                # An upper bound on the gap, from actual subdivided vertices.
                hand = targets["Arm.R"][0]
                end = t.at("Finger.1.3.R", 1)[i - 1]
                thumb = hand[np.linalg.norm(hand - end, axis=-1) < 0.025]
                if not len(thumb):
                    raise ValueError(("Missing thumb", i))
                row["pad_mm"] = round(
                    1000 * min(surface.find_nearest(Vector(p))[-1] for p in thumb), 4
                )
        rows.append(row)
        if i % 25 == 0 or row["contacts"] or ticks:
            print(
                "CUFF",
                k,
                i,
                list(row["cuff_mm"].values()),
                row.get("pad_mm"),
                row["contacts"][:3],
                flush=True,
            )
    return dict(
        shot=k,
        against=list(other),
        rows=rows,
        free_hand_against=[*other, *barriers] if barriers else [],
    )


def summary(take):
    k = take["shot"]
    rows = take["rows"]
    if (k, "Lead") not in WORKING or [r["tick"] for r in rows] != list(range(1, LENGTH[k] + 1)):
        raise ValueError((k, "Missing cuff frames"))
    if not take["against"] or (k == "17" and set(take["against"]) != set(OPPOSITE)):
        raise ValueError((k, "Check the contact objects"))
    gaps = {}
    distances = []
    for r in rows:
        tick = r["tick"]
        v = r["cuff_mm"]
        if set(v) != set(SHELL) or r["contacts"] or not np.isfinite(list(v.values())).all():
            raise ValueError((k, tick, "Inspect garment contact", r["contacts"]))
        distances.append([v[n] for n in SHELL])
        if k == "17" and CONTACT[0] <= tick <= CONTACT[1]:
            bound = r["pad_mm"]
            if not 0 <= bound < 1:
                raise ValueError((k, tick, "Thumb is off the sleeve", bound))
            gaps[str(tick)] = bound
    q = np.asarray(distances)
    spread = float(np.max(np.ptp(q[:, :3], axis=1)))
    if spread > 2.5:
        raise ValueError((k, "Cuff detached", spread))
    if k == "17":
        expected = 1000 * AMOUNT
        shift = np.array([r["shift_mm"] for r in rows])
        if not np.allclose(q[-1] - q[0], expected, atol=1) or not np.allclose(
            q - q[0], shift[:, None], atol=1
        ):
            raise ValueError("Wrong roll distance")
    elif q[:, 0].min() < 68:
        raise ValueError((k, "Watch not uncovered"))
    return dict(
        frames=len(rows),
        surfaces=SHELL,
        obstacles=take["against"],
        **(
            {"left_hand_against": take["free_hand_against"]}
            if take.get("free_hand_against")
            else {}
        ),
        overlaps=[],
        first_mm=distances[0],
        last_mm=distances[-1],
        max_seam_spread_mm=round(spread, 4),
        thumb_gap_upper_mm=gaps,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("shots", nargs="+", choices=sorted(k for k, _ in WORKING))
    parser.add_argument("--ticks", nargs="+", type=int)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    result = {}
    for k in args.shots:
        scan = measure(args.work, k, args.ticks)
        result[k] = scan if args.ticks else summary(scan)
        if k == "17" and not args.ticks:
            import sweep_fives
            from sweep_stage import prepare

            lead = next(t for t in takes(args.work, k) if t.who == "Lead")
            prepare(lead, args.work)
            hands = sweep_fives.as_hands(lead)
            if hands["intersections"]:
                raise ValueError(("Check finger self-contact", hands))
            result[k]["hands"] = hands
    with args.output.open("x") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")
