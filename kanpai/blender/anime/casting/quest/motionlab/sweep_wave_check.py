"""Review the left sleeve and wrist in both close-ups in the office.

Elbow folds and wrist taper come from the final posed surfaces. Probe both
cuff lips. The narrow end of a sleeve is often separate from the outer cloth.
"""

import sys, json
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sweep_stage
import sweep_wave as wave
from sweep_sections import source_time, arm_points, compass, loop

CUTS = {"Bob": (29, 53), "Pony": (54, 73)}
LENGTH = 116
FIELDS = [
    "tick",
    "overlaps",
    "cuff_min_mm",
    "cuff_avg_mm",
    "cuff_max_mm",
    "width_mm",
    "wrist_mm",
    "crease_deg",
    "elbow_shell_pairs",
    "along_sleeve_deg",
]


def spread(tree, ring, count=48):
    center, compass_points = compass(ring, count)
    dist = np.array([tree.ray_cast(center, d, 0.175)[3] for d in compass_points], float)
    if not np.isfinite(dist).all():
        raise ValueError("Missed an arm section")
    a, b = np.split(dist, 2)
    return float(np.median(a + b) * 1000)


def fold(ob, graph):
    # Ignore rolled edges and shoulders. Measure angles between neighbouring
    # face normals across the elbow, with subdivision, before colour and light.
    me = ob.evaluated_get(graph).data
    band = me.attributes["wave_band"]
    u = np.empty(len(me.vertices), "f")
    band.data.foreach_get("value", u)
    p = np.empty(len(me.loops), "i")
    q = np.empty(len(me.loops), "i")
    sz = np.empty(len(me.polygons), "i")
    n = np.empty((len(me.polygons), 3), "f")
    me.polygons.foreach_get("normal", n.ravel())
    me.polygons.foreach_get("loop_total", sz)
    me.loops.foreach_get("edge_index", p)
    me.loops.foreach_get("vertex_index", q)
    flat = np.repeat(np.arange(len(sz)), sz)
    mid = (u[q] > 0.588) & (u[q] < 0.917)
    visible = p[mid]
    keys, ix, cnt = np.unique(visible, return_index=True, return_counts=True)
    buf = np.flatnonzero(mid)
    left = buf[ix[cnt == 2]]
    right = buf[len(buf) - 1 - np.unique(visible[::-1], return_index=True)[1][cnt == 2]]
    if len(left) < 800 or not np.all(p[left] == p[right]):
        raise ValueError(("Too little cloth", len(left)))
    cosine = np.sum(n[flat[left]] * n[flat[right]], axis=1)
    # A knitted rib can have a sharp side even where the sleeve is
    # straight. Edges across the fabric compare normals along its length.
    across = np.abs(u[q[left]] - u[q[right]]) < 0.0001
    if np.count_nonzero(across) < 400:
        raise ValueError("Check the sleeve grain")

    def angle(x):
        return round(float(np.degrees(np.arccos(np.clip(np.quantile(x, 0.005), -1, 1)))), 4)

    return angle(cosine), angle(cosine[across])


def shell_pairs(sleeve, graph, tree):
    # Test both sides of the solidified cloth. Pairs sharing a vertex
    # describe a sewn surface. Count a crossing once even if both hit.
    me = sleeve.evaluated_get(graph).data
    height = np.empty(len(me.vertices), "f")
    me.attributes["wave_band"].data.foreach_get("value", height)
    faces = me.polygons
    hits = 0
    for i, j in tree.overlap(tree):
        if i >= j:
            continue
        ids = faces[i].vertices[:]
        others = faces[j].vertices[:]
        if not set(ids).isdisjoint(others):
            continue
        if max(height[list(ids)].max(), height[list(others)].max()) >= 0.52:
            hits += 1
    return hits


def inspect(actor, pair, lining):
    import bpy
    from mathutils.bvhtree import BVHTree

    graph = bpy.context.evaluated_depsgraph_get()
    a, sleeve = pair
    trim = [
        next(ob for ob in actor.rig.children if ob.name.startswith(name + ".L"))
        for name in ("Cuff return", "Smocked cuff")
    ]
    skin, top, inner, lip, band = [BVHTree.FromObject(x, graph) for x in (a, sleeve, lining, *trim)]
    overlap = [
        len(h.overlap(g))
        for h, g in [(top, inner), (inner, skin), (top, skin), (lip, skin), (band, skin)]
    ]
    rings = arm_points(a, graph)
    center, directions = compass(loop(*rings, 1.345), 48)

    def reach(h):
        return np.asarray([h.ray_cast(center, x, 0.155)[3] for x in directions], float)

    ease = 1000 * (reach(lip) - reach(skin))
    if not np.isfinite(ease).all():
        raise ValueError("Check both sides of the cuff")
    diameters = [spread(skin, loop(*rings, r)) for r in [1.515, 1.99]]
    crease, lengthwise = fold(sleeve, graph)
    v = [ease.min(), ease.mean(), ease.max(), *diameters]
    return [
        overlap,
        *[round(float(x), 4) for x in v],
        crease,
        shell_pairs(sleeve, graph, top),
        lengthwise,
    ]


def test(work, who, ticks=None):
    import bpy
    from unittest.mock import patch
    import sweep_probe as p, sweep_sections as s

    t = next(x for x in p.takes(work, "19") if x.who == who)
    with patch.object(wave, "fit", lambda actor: None):
        a = p.prepare(t, work)
    both = p.arm_grain(a)
    pair = both[".L"]
    lining = s.linings(a, both)[".L"]
    ob = pair[-1]
    n = len(ob.data.vertices)
    attr = ob.data.attributes.new("wave_band", "FLOAT", "POINT")
    attr.data.foreach_set("value", np.repeat(np.linspace(0.0, 1.0, 77, dtype="f"), n // 77))
    lo, hi = CUTS[who]
    result = dict(samples=t.F)
    for mode in ("control", "current"):
        if mode == "current":
            wave.fit(a)
        rows = []
        for i in ticks or range(1, LENGTH + 1):
            now = source_time(i, t.F, LENGTH)
            bpy.context.scene.frame_set(int(now), subframe=now - int(now))
            row = [i, *inspect(a, pair, lining)]
            rows.append(row)
            if (
                i % 15 == 0
                or i in (44, 60, lo, hi)
                or any(row[1])
                or (mode == "current" and row[8])
            ):
                print("ELBOW", who, mode, *row, flush=True)
        result[mode] = rows
    return result


def check(report):
    if (
        report["revision"] != wave.REVISION
        or report["fields"] != FIELDS
        or set(report["actors"]) != set(CUTS)
    ):
        raise ValueError("Use the left arm of both office colleagues")
    result = {}
    for name, (lo, hi) in CUTS.items():
        group = report["actors"][name]
        if group["samples"] != 118:
            raise ValueError("The office scene has 118 motion samples")
        for kind in ("control", "current"):
            data = group[kind]
            if [r[0] for r in data] != list(range(1, LENGTH + 1)):
                raise ValueError(("Check the film clock", name, kind))
            for i, hits, gap, avg, limit, arm, carpus, crease, pairs, along in data:
                if hits != [0] * 5 or not (
                    0 < gap <= avg <= limit < 36 and 30 < arm < 70 and 30 < carpus < 50
                ):
                    raise ValueError((name, i, "Check cloth, cuff and wrist"))
                if type(pairs) != int or pairs < 0 or (kind == "current" and pairs):
                    raise ValueError((name, i, "Check the shell for self-intersections"))
                if any(v is None or not 0 <= v < 180 for v in (crease, along)):
                    raise ValueError("Review the elbow turn")
        first, last = [np.array([r[2:] for r in group[k]], float) for k in ("control", "current")]
        if np.max(abs(last[:, 4] - first[:, 4])) > 0.003:
            raise ValueError("Wrist taper drift")
        old, new = first[lo - 1 : hi], last[lo - 1 : hi]
        if (
            np.any(old[:, 6] <= 0)
            or np.any(new[:, 3] <= old[:, 3])
            or np.any(new[:, 1] >= old[:, 1])
        ):
            raise ValueError("Restore volume short of the carpus")
        result[name] = dict(
            diameters=[np.median(v[:, 3]) for v in (old, new)],
            min_gap=new[:, 0].min(),
            gaps=[np.median(v[:, 1]) for v in (old, new)],
        )
        crease = [np.median(v[:, 5]) for v in (old, new)]
        if not crease[1] < crease[0]:
            raise ValueError("Ease the raised sleeve in motion")
        result[name]["fold"] = crease
        result[name]["along"] = [np.median(v[:, 7]) for v in (old, new)]
        result[name]["self"] = [int(np.count_nonzero(v[:, 6])) for v in (first, last)]
    return result


def require(take, report):
    info = check(report)
    ticks = take["wave_ticks"]
    if ticks != list(range(1, LENGTH + 1)):
        raise ValueError("Keep both greetings in the cut")
    versions = {p.get("wave") for p in take["settings"]}
    if versions != {wave.REVISION}:
        raise ValueError("Use the matching sleeve and arm")
    b, p = [info[k]["diameters"] for k in wave.CAST]
    return (
        "[辦公室揮手](kanpai-sweep-wave.json)的兩個近景共 45 格。"
        f"短髮女生抬手時前臂中段的直徑中位數從 {b[0]:.1f} 增至 {b[1]:.1f} 毫米，"
        f"馬尾女生從 {p[0]:.1f} 增至 {p[1]:.1f} 毫米。"
        "手腕截面維持不變。整鏡 116 格重拍，兩人各查 116 格，左臂、袖子與袖口的五組表面檢查通過，肘部到袖口未檢出外布自交。"
    )


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--who", choices=wave.CAST, nargs="+", default=wave.CAST)
    p.add_argument("--ticks", type=int, nargs="+")
    opts = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    report = dict(
        revision=wave.REVISION,
        fields=FIELDS,
        actors={who: test(opts.work, who, opts.ticks) for who in opts.who},
    )
    opts.out.write_text(json.dumps(report, indent=1) + "\n")
    if not opts.ticks and set(opts.who) == set(wave.CAST):
        print(check(report))
