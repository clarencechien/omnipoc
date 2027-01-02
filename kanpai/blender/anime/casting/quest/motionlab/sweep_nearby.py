"""Check the other actor's arms in the same world, at the camera clock.

Blender -- WORK OUTPUT SHOT [--before] [--ticks 1 62 ...]
The two striking hands in 20 have a separate contact test in sweep_fives.
Here we also inspect the *other* pair on each side of the board.
"""

import argparse
from collections import Counter
from contextlib import nullcontext
from pathlib import Path
import json, sys
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sweep_stage, sweep_audit as audit, sweep_spacing
from score import LENGTH

PAIRS = {
    "10": [["Lead.R", "Junior.L"], ["Lead.L", "Senior.R"]],
    "26": [["Lead.R", "Junior.L"], ["Lead.L", "Senior.R"]],
    "20": [["Pony.R", "Senior.L"], ["Bob.R", "Junior.L"]],
    "11": [["Lead.R", "Junior.L"]],
    "28a": [["Lead.R", "Junior.L"]],
    "29a": [["Bob.L", "Pony.R"]],
}


def counts(k, label):
    watch = 19 if label == "Senior.L" else 0
    glass = 7 if k in ("11", "28a") else 0
    return (5 if label[:-2] in ("Pony", "Bob") else 7) + watch + glass


def expected(k):
    return {"/".join(pair): [counts(k, label) for label in pair] for pair in PAIRS[k]}


class DeformedTriangles:
    """One mesh at one evaluated frame, including the current quad diagonals.

    The vertex count can stay constant while Blender changes a diagonal or
    the face order of the lining produced by Geometry Nodes. Keep the array
    compact until an overlapping bounding box actually needs a BVH.
    """

    def read(self, ob, graph):
        import numpy as np

        mesh = ob.evaluated_get(graph).data
        self.polys = np.empty((len(mesh.loop_triangles), 3), np.int32)
        mesh.loop_triangles.foreach_get("vertices", self.polys.ravel())
        xyz = np.empty((len(mesh.vertices), 3), "f")
        mesh.vertices.foreach_get("co", xyz.ravel())
        return xyz

    def tree(self, vertices):
        from mathutils.bvhtree import BVHTree

        return BVHTree.FromPolygons(vertices.tolist(), self.polys.tolist(), all_triangles=True)


def pose_surfaces(items):
    from inspect_scarf import surfaces

    return {name: (ob, DeformedTriangles()) for name, (ob, _) in surfaces(items).items()}


def arm_surfaces(a, tag):
    from sweep_tankard import parts, PARTS
    from sweep_foldcheck import part
    from glassware import Stein

    suit = a.suit
    sleeve = "Set sleeve" if suit else ("Lantern" if a.who == "Bob" else "Bunched sleeve")
    extras = (
        ("Sleeve hem", "Barrel cuff", "Shirt sleeve lining")
        if suit
        else ("Smocked cuff", "Cuff return")
    )
    group = {v: a.surfaces[v + tag] for v in ("Arm", sleeve, *extras)}
    group["lining"] = part(a, "Lining | " + sleeve + tag)
    if suit:
        group["edge"] = a.cuff_edges[tag]
    if a.who == "Senior" and tag == ".L":
        group.update(getattr(a, "timepiece", {}))
    if tag in a.take.props and a.shot in ("11", "28a"):
        parent = a.drinks[tag]
        Stein(a, a.take, tag, parent)
        allparts = parts(parent)
        for i, n in enumerate(PARTS):
            key = next(k for k in allparts if k.split(".")[0] == n)
            group[f"glass {i}"] = allparts.pop(key)
    return pose_surfaces(group.items())


def inspect(work, k, ticks):
    import bpy
    from sweep_probe import prepare
    from inspect_fives import Surface
    from sweep_sections import source_time

    spec = PAIRS[k]
    cast = {t.who: t for t in audit.takes(work, k)}
    table = None
    groups = {}
    for name in sorted(set(label[:-2] for pair in spec for label in pair)):
        t = cast[name]
        actor = prepare(t, work, scene=table)
        table = bpy.context.scene
        keep = set()
        for side in sorted(set(tail[-2:] for pair in spec for tail in pair if tail[:-2] == name)):
            group = arm_surfaces(actor, side)
            keep.update(v[0] for v in group.values())
            groups[name + side] = group
        for mesh in actor.rig.children:
            if mesh.type == "MESH" and mesh not in keep:
                mesh.hide_set(True)
    coverage = {"/".join(pair): [len(groups[n]) for n in pair] for pair in spec}
    print("LIMBS", k, coverage, flush=True)
    if coverage != expected(k):
        raise ValueError((k, "Incomplete geometry", coverage))
    hits = []
    for i in ticks:
        u = source_time(i, table.frame_end, LENGTH[k])
        table.frame_set(int(u), subframe=u - int(u))
        graph = bpy.context.evaluated_depsgraph_get()
        seen = {
            name: {key: Surface(*q, graph) for key, q in group.items()}
            for name, group in groups.items()
        }
        for left, right in spec:
            for x, v in seen[left].items():
                for y, w in seen[right].items():
                    if n := v.overlaps(w):
                        hits.append([i, left, right, x, y, n])
        if i % 36 == 0:
            print("STEP", k, i, len(hits), flush=True)
    for left, right in spec:
        rows = [v for v in hits if v[1:3] == [left, right]]
        c = Counter((v[3], v[4]) for v in rows)
        print(
            "COLLISIONS", k, left, right, len(set(h[0] for h in rows)), c.most_common(5), flush=True
        )
    return dict(shot=k, coverage=coverage, ticks=list(ticks), hits=hits)


def total(record, k, *, before=False):
    if (
        record["shot"] != k
        or record["ticks"] != list(range(1, LENGTH[k] + 1))
        or record["coverage"] != expected(k)
        or not isinstance(record["hits"], list)
    ):
        raise ValueError((k, "Check time and both actors' meshes"))
    hits = record["hits"]
    if before:
        affected = {row[0] for row in hits}
        if not affected or k not in sweep_spacing.REVISED:
            raise ValueError((k, "Missing control intersections"))
        keys = set()
        for frame, a, b, left, right, count in hits:
            key = (frame, a, b, left, right)
            if (
                frame not in record["ticks"]
                or [a, b] not in PAIRS[k]
                or not left
                or not right
                or type(count) != int
                or count < 1
                or key in keys
            ):
                raise ValueError((k, key, "Invalid contact"))
            keys.add(key)
        return len(affected)
    if hits:
        raise ValueError((k, "Review inter-actor contact", hits[:2]))
    return sum(a * b for a, b in expected(k).values()) * LENGTH[k]


def shirt_seam(path, shot):
    import sweep_clink, sweep_shirt

    item = sweep_clink.read(path)
    if (item["shot"], item["actor"]) != (shot, "Senior"):
        raise ValueError("Wrong shirt")
    sweep_clink.check_clock(item, LENGTH[shot])
    return sweep_shirt.summary(item["results"], LENGTH[shot])


def validate_seam(data, k, *, control=False):
    if data["frames"] != LENGTH[k] or set(data["sides"]) != {".R", ".L"}:
        raise ValueError((k, "Incomplete seam coverage"))
    for tag, side in data["sides"].items():
        expected = []
        if control and (k, tag) == ("20", ".L"):
            expected = [[84, 1]]
        if control and (k, tag) == ("10", ".R"):
            expected = [[49, 10], [59, 1], [70, 1], [80, 1], [81, 1], [136, 1]]
        if type(side["tested"]) != int or side["tested"] <= 0 or side["review"] != expected:
            raise ValueError((k, tag, "Recheck the side of the shirt"))


def collect(folder, out):
    """Pack complete Blender runs only. Keep the raw list of earlier intersections."""

    def read(stem):
        return json.loads((folder / (stem + ".json")).read_bytes())

    before = {k: read(k + "-before") for k in sorted(sweep_spacing.REVISED)}
    dress = {k: read(k) for k in PAIRS}
    result = dict(
        before=before,
        dressed=dress,
        candidates={"before": read("candidates-before"), "dressed": read("candidates")},
        board_seam={
            "before": shirt_seam(folder / "seam-before.json.gz", "20"),
            "dressed": shirt_seam(folder / "seam.json.gz", "20"),
        },
        cake_seam={
            "before": shirt_seam(folder / "cake-before.json", "10"),
            "dressed": shirt_seam(folder / "cake.json", "10"),
        },
    )
    check(result)
    with out.open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")
    return result


def check(result):
    import sweep_candidates as candidates

    controls = result["before"]
    revised = result["dressed"]
    if set(controls) != sweep_spacing.REVISED or set(revised) != set(PAIRS):
        raise ValueError("Missing a neighbour")
    earlier = result["candidates"]["before"]
    updated = result["candidates"]["dressed"]
    for rows in (earlier, updated):
        candidates.verify(rows)
    for k in earlier:
        if k not in controls and earlier[k] != updated[k]:
            raise ValueError((k, "Unexpected change to control gestures"))
    validate_seam(result["board_seam"]["before"], "20", control=True)
    validate_seam(result["board_seam"]["dressed"], "20")
    validate_seam(result["cake_seam"]["before"], "10", control=True)
    validate_seam(result["cake_seam"]["dressed"], "10")
    prior = sum(total(row, k, before=True) for k, row in controls.items())
    pairs = sum(total(row, k) for k, row in revised.items())
    for k, control in controls.items():
        for _, a, b, *_ in control["hits"]:
            if f"{a}/{b}" not in earlier[k] and f"{b}/{a}" not in earlier[k]:
                raise ValueError((k, "Keep identified contacts in the control"))
    return prior, pairs


def check_cake(reports):
    from sweep_sections import require_fit

    ticks = list(range(1, LENGTH["10"] + 1))
    if set(reports) != set(sweep_spacing.SEATS):
        raise ValueError("The birthday reverse needs both guests")
    for name, row in reports.items():
        if (
            row["who"] != name
            or row["shot"] != "10"
            or row["ticks"] != ticks
            or len(set(row["surfaces"])) != 10
            or row["props"] != len(ticks) * 10 * 41
            or row["between_hands"] != len(ticks) * 25
            or row["arm_rays"]
            or row["desk"]
            or row["intersections"]
        ):
            raise ValueError((name, "Check hands, sleeves, cake and table"))
        require_fit(row["sections"], len(ticks))
        audit.impact_bounds(row["nearest_mm"])
    sweep_spacing.check_seam(reports["Senior"]["shirt"])
    validate_seam(reports["Senior"]["armholes"], "10")


def require(takes, result, applause):
    check_cake(applause)
    prior, pairs = check(result)
    if result["cake_seam"]["dressed"] != applause["Senior"]["armholes"]:
        raise ValueError("Use the same birthday fitting for the shirt and both arms")
    for k in sweep_spacing.REVISED:
        sweep_spacing.require_settings(k, takes[k]["settings"])
    frames = sum(LENGTH[k] for k in PAIRS)
    return (
        f"[相鄰角色](kanpai-sweep-nearby.json)的 {len(PAIRS)} 鏡共 {frames:,} 格，"
        f"比較 {pairs:,} 對表面。第 10、20 鏡原有 {prior} 格手臂或袖子相交，"
        "調整後所列組合沒有相交。擊掌的兩隻手另外量接觸距離。"
    )


def before(k):
    return patch.object(sweep_spacing, {"10": "seat", "20": "pass_by"}[k], return_value=None)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("shot", choices=PAIRS)
    p.add_argument("--ticks", nargs="+", type=int)
    p.add_argument("--before", action="store_true")
    opts = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    k = opts.shot
    if opts.before and k not in sweep_spacing.REVISED:
        p.error("No earlier spacing control for this shot")
    with before(k) if opts.before else sweep_stage.fitting(k):
        row = inspect(opts.work, k, opts.ticks or range(1, LENGTH[k] + 1))
    with opts.output.open("x") as f:
        json.dump(row, f, indent=2)
        f.write("\n")
    if not opts.ticks:
        total(row, k, before=opts.before)
