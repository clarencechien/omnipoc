"""Measure the shirt opening, inner jacket return and wrist independently.

Blender -- WORK OUTPUT [--redraft]. The optional redraft reconstructs the
sector minima in two fittings. Use --sip for the subsequent drink with
the same right sleeve as the clink, --watch for the two gestures opposite the watch.
"""

import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sweep_stage
import sweep_barrel as cut
from sweep_sections import source_time
from score import LENGTH
from cheers_tailoring import ROWS

STRAIGHT = (1, 8, 17, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 41, 52, 62, 74, 88, 98, 105, 116)
AROUND = (
    1,
    6,
    9,
    11,
    15,
    17,
    23,
    26,
    29,
    35,
    40,
    48,
    53,
    57,
    62,
    70,
    75,
    79,
    85,
    91,
    103,
    108,
    117,
)
TRIAL = {
    "11": (1, 24, 29, 31, 32, 52, 77, 97, 116),
    "28a": (1, 9, 17, 29, 40, 53, 62, 81, 105, 117),
}


def dress(work, shot, who, stage):
    from sweep_audit import takes
    from sweep_probe import prepare
    from sweep_wrist import take_in

    t = next(t for t in takes(work, shot) if t.who == who)
    if isinstance(stage, str) and stage == "both":
        a = prepare(t, work)
        from sweep_office import REVISION as work_jacket

        valid = (
            getattr(a, "working_jacket", None) == work_jacket
            if cut.office(shot, who)
            else getattr(a, "clink_barrel", None) == cut.version(shot)
        )
        if not valid or not hasattr(a, "jacket_offset"):
            raise ValueError("The actor is wearing an earlier sleeve")
        return a
    if not isinstance(stage, np.ndarray) and stage != "stock":
        raise ValueError("Expected the original sleeve or its trial shirt")

    def shirt(a, name, q):
        if isinstance(stage, np.ndarray) and name == "Barrel cuff" + cut.side(shot, who):
            q[:] = take_in(q, a.axes, stage)

    with patch.object(cut, "tailor_panel", shirt), patch.object(
        cut, "move_button", lambda a, label, c: c
    ):
        return prepare(t, work)


def gauge(a, tag):
    """Cache the named meshes. Re-evaluate once per pose for both wrists."""
    from mathutils.bvhtree import BVHTree
    from sweep_foldcheck import part
    from izakaya_palm import read

    if tag not in (".R", ".L"):
        raise ValueError("Unknown cuff side")
    shot, who = a.shot, a.who
    arm = a.surfaces["Arm" + tag]
    shirt = a.surfaces["Barrel cuff" + tag]
    pieces = dict(
        shirt=shirt,
        facing=a.surfaces["Shirt sleeve lining" + tag],
        edge=a.cuff_edges[tag],
        sleeve=part(a, "Set sleeve" + tag),
        inside=part(a, "Lining | Set sleeve" + tag),
        hem=part(a, "Sleeve hem" + tag),
    )
    pairs = [(p, "arm") for p in pieces] + [
        (p, q) for p in ("shirt", "facing", "edge") for q in ("sleeve", "inside", "hem")
    ]

    def sample(i, graph):
        forearm = arm.evaluated_get(graph)
        pose = np.asarray(forearm.matrix_world)
        trees = {"arm": BVHTree.FromObject(arm, graph)}
        for name, ob in pieces.items():
            if not np.allclose(ob.evaluated_get(graph).matrix_world, pose, atol=1e-6):
                raise ValueError((shot, who, i, name, "Not in the wrist's coordinate system"))
            trees[name] = BVHTree.FromObject(ob, graph)
        watch = None
        if who == "Senior" and tag == ".L" and hasattr(a, "watch_seat"):
            from sweep_watchseat import contacts as measure_watch

            watch = measure_watch(a, graph, trees, pose, i)
        contacts = {}
        centers = []
        for p, q in pairs:
            hits = trees[p].overlap(trees[q])
            if hits:
                contacts[p + "/" + q] = len(hits)
                if q == "arm":
                    centers.extend([tuple(forearm.data.polygons[j].center) for _, j in hits])
        points = read(shirt.evaluated_get(graph).data)[: 16 * 68].reshape(16, 68, 3)[list(ROWS)]
        hem = read(pieces["hem"].evaluated_get(graph).data)[: 16 * 68].reshape(16, 68, 3)[-1]

        def distance(key, samples):
            tree = trees[key]
            return [round(float(tree.find_nearest(p)[-1]) * 1000, 3) for p in samples]

        center = points[-1].mean(axis=0)
        span = np.linalg.norm(np.asarray(centers) - center, axis=1) * 1000 if centers else None
        nearest = [round(float(v), 1) for v in (span.min(), span.max())] if centers else []
        return dict(
            tick=i,
            d=[distance("arm", row) for row in points],
            nearest=nearest,
            touch=contacts,
            under=distance("arm", hem),
            lip=distance("shirt", hem),
            **({"watch": watch} if watch is not None else {}),
        )

    return sample


def measure(work, shot, who, ticks, stage):
    import bpy

    a = dress(work, shot, who, stage)
    probe = gauge(a, cut.side(shot, who))
    data = []
    for i in ticks:
        now = source_time(i, a.take.F, LENGTH[shot])
        bpy.context.scene.frame_set(int(now), subframe=now - int(now))
        row = probe(i, bpy.context.evaluated_depsgraph_get())
        data.append(row)
        if i % 25 == 0:
            print("BARREL", who, shot, i, row["touch"], row["nearest"], flush=True)
    return dict(shot=shot, who=who, readings=data)


def reconstruction(work):
    from sweep_wrist import measure_sectors, trim

    raw = {}
    shirts = {}
    for who in cut.SIDES:
        keys = ["11", "28a"] if who == "Lead" else ["28a"]
        raw[who] = [measure(work, k, who, STRAIGHT if k == "11" else AROUND, "stock") for k in keys]
        allowance = trim(measure_sectors([r["d"] for s in raw[who] for r in s["readings"]]))
        k = keys[0]
        shirts[who] = measure(work, k, who, TRIAL[k], allowance)
    return cut.calibrate(raw, shirts)


def range_mm(values):
    array = np.asarray(values)
    if not array.size or not np.isfinite(array).all() or array.min() <= 0:
        raise ValueError("Missing opening distances")
    return [round(float(v), 3) for v in (array.min(), np.median(array), array.max())]


def summarize(take, ticks):
    rows = take["readings"]
    if [r["tick"] for r in rows] != list(ticks):
        raise ValueError("Wrong fitting clock")
    contacts = []
    for r in rows:
        if (
            np.shape(r["d"]) != (4, 68)
            or np.shape(r["under"]) != (68,)
            or np.shape(r["lip"]) != (68,)
        ):
            raise ValueError("Incomplete folded cuff")
        if r["touch"]:
            if (
                set(r["touch"]) - {"sleeve/arm", "inside/arm"}
                or not r["nearest"]
                or r["nearest"][0] <= 150
            ):
                raise ValueError(
                    (
                        "Check wrist or shirt",
                        take["who"],
                        take["shot"],
                        r["tick"],
                        r["touch"],
                        r["nearest"],
                    )
                )
            contacts.append([r["tick"], r["nearest"][0]])
    return dict(
        ticks=[ticks[0], ticks[-1]],
        checked=len(rows),
        shirt_mm=range_mm([r["d"] for r in rows]),
        edge_mm=range_mm([r["d"][-1] for r in rows]),
        jacket_to_shirt_mm=range_mm([r["lip"] for r in rows]),
        jacket_to_arm_mm=range_mm([r["under"] for r in rows]),
        upper_contact_ticks=[i for i, _ in contacts],
        closest_upper_contact_mm=min((u for _, u in contacts), default=None),
    )


def progression(stock, shirt, dressed):
    """Compare three real fittings at the same point in the camera arc."""
    result = {}
    for label, take in (("stock", stock), ("shirt", shirt), ("both", dressed)):
        if (take["shot"], take["who"]) != ("11", "Lead"):
            raise ValueError("Compare the same take and arm")
        readings = [row for row in take["readings"] if row["tick"] == 29]
        reading = summarize(dict(take, readings=readings), [29])
        result[label] = {
            key: reading[key] for key in ("shirt_mm", "jacket_to_shirt_mm", "jacket_to_arm_mm")
        }
    if result["shirt"]["shirt_mm"][2] >= result["stock"]["shirt_mm"][2] or result["both"][
        "jacket_to_shirt_mm"
    ][2] >= min(result["stock"]["jacket_to_shirt_mm"][2], result["shirt"]["jacket_to_shirt_mm"][2]):
        raise ValueError("Check both rings at the bottom of the frame")
    return dict(shot="11", who="Lead", tick=29, fittings=result)


def publish(measured, trials):
    result = {}
    for shot in ("11", "28a"):
        result[shot] = {}
        ticks = range(23, 74) if shot == "11" else range(1, LENGTH[shot] + 1)
        for who, side in cut.SIDES.items():
            take = measured[shot, who]
            if take["shot"] != shot or take["who"] != who:
                raise ValueError("Swapped the working arm")
            result[shot][who] = dict(arm=side, **summarize(take, ticks))
    return dict(
        order="min, median, max in mm. Shirt at four rows, edge at last row, jacket at the inside return.",
        contact="The wrist check rejects overlapping shirt layers and arm contact within 150 mm of the cuff centre. The listed upper contacts are separate mesh intersections farther up the arm. A surface visibility test is also needed.",
        revision=cut.REVISION,
        comparison=progression(*trials, measured["11", "Lead"]),
        shots=result,
    )


def rib_fitting(work):
    from sweep_wrist import measure_sectors, trim

    ticks = (
        1,
        12,
        16,
        20,
        23,
        28,
        32,
        35,
        38,
        41,
        44,
        48,
        49,
        51,
        56,
        60,
        63,
        68,
        70,
        73,
        76,
        78,
        81,
        85,
        89,
        92,
        93,
        96,
        99,
        103,
        106,
        108,
        112,
        116,
    )
    raw = measure(work, "24", "Lead", ticks, "stock")["readings"]
    grid = measure_sectors([r["d"] for r in raw])
    band = measure(work, "24", "Lead", ticks, trim(grid))["readings"]
    lip, skin = (
        cut.sectors([r[label] for r in band]).round(3).tolist() for label in ("lip", "under")
    )
    return dict(
        shot="24", side=".L", shirt_mm=grid.tolist(), coat_to_shirt_mm=lip, coat_to_arm_mm=skin
    )


def working_sleeve(work, shot):
    """Follow the hand up to the face and back down."""
    name, tick = cut.POSES[shot]
    clock = range(1, LENGTH[shot] + 1)
    result = dict(shot=shot, who="Lead", side=cut.side(shot, "Lead"), pattern=cut.version(shot))
    for stage in ("stock", "both"):
        take = measure(work, shot, "Lead", clock, stage)
        result[stage] = summarize(take, clock)
        result[stage][name] = summarize(dict(take, readings=[take["readings"][tick - 1]]), [tick])
    cut.check_sleeve(shot, result)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("output", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--redraft", action="store_true")
    mode.add_argument("--sip", action="store_true")
    mode.add_argument("--watch", action="store_true")
    mode.add_argument("--rib-cut", action="store_true")
    mode.add_argument("--mirror", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.sip:
        result = working_sleeve(args.work, "13")
    elif args.watch:
        result = {k: working_sleeve(args.work, k) for k in ("12", "28b")}
    elif args.rib_cut:
        result = rib_fitting(args.work)
    elif args.mirror:
        result = working_sleeve(args.work, "24")
    elif args.redraft:
        result = reconstruction(args.work)
    else:
        measured = {}
        for shot in ("11", "28a"):
            clock = range(23, 74) if shot == "11" else range(1, LENGTH[shot] + 1)
            for who in cut.SIDES:
                measured[shot, who] = measure(args.work, shot, who, clock, "both")
        trials = [
            measure(args.work, "11", "Lead", [29], stage)
            for stage in ("stock", cut.pattern("Lead")[0])
        ]
        result = publish(measured, trials)
    with args.output.open("x") as file:
        json.dump(result, file, indent=2, allow_nan=False)
        file.write("\n")
