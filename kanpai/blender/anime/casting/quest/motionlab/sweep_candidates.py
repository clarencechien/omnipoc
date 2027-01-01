"""Find risky arm pairs before inspecting the dressed surfaces.

Blender -- WORK OUTPUT [--before]. A negative gap between the sample
spheres nominates a pair for a precise check. It does not prove contact.
"""

import argparse
from contextlib import nullcontext
from itertools import combinations
import json, sys
from pathlib import Path
from unittest.mock import patch
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sweep_nearby as nearby
import sweep_spacing, sweep_stage
import sweep_audit as audit
from joints import point, length
from score import LENGTH

ENSEMBLES = (
    "03",
    "09",
    "10",
    "11",
    "12",
    "13",
    "15",
    "17",
    "18",
    "19",
    "20",
    "21",
    "26",
    "27",
    "28a",
    "28b",
    "28c",
    "29a",
)
STRIKES = (("Bob.L", "Junior.R"), ("Pony.L", "Senior.R"))


def spheres(t, tag):
    # Conservative guide radii in millimetres for selecting shots only.
    tip = lambda k, n=0: 1000 * point(t.world, t.at(k + tag, n))
    s, e, w, p = [tip(v) for v in ("Arm", "Forearm", "Wrist", "Finger.3.1")]
    out = []
    categories = []
    r = []
    broad = t.who in ("Host", "Senior")

    def portion(a, b, n, start, end, title, make=True):
        q = np.linspace(0.0, 1.0, n, endpoint=make)
        categories.extend([title] * n)
        r.extend(start + q * (end - start))
        out.append((1 - q)[None, :, None] * a[:, None] + q[None, :, None] * b[:, None])

    portion(s, e, 9, 80 if broad else 69, 58 if broad else 50, "sleeve")
    portion(e, w, 8, 64 if broad else 54, 52 if broad else 47, "cuff")
    portion(w, p, 4, 32, 37, "palm")
    for i in range(1, 6):
        for bone in range(1, 4):
            n = f"Finger.{i}.{bone}"
            portion(tip(n), tip(n, 1), 2 if bone < 3 else 3, 13, 10, "finger", bone == 3)
    coords = np.concatenate(out, axis=1)
    frames = LENGTH[t.shot]
    # Linear broad phase only. The narrow phase evaluates subframes in Blender.
    time = np.arange(frames) * t.F / frames
    tick = np.floor(time).astype(int)
    u = (time - tick)[:, None, None]
    xyz = coords[tick] + u * (coords[np.minimum(t.F - 1, tick + 1)] - coords[tick])
    if (t.shot, t.who) == ("10", "Host"):
        xyz = xyz[:61]
    return xyz, np.array(r), categories


def nearest(arm, other):
    a, r, x = arm
    b, s, y = other
    n = min(len(a), len(b))
    a, b = a[:n], b[:n]
    ii = np.where(
        (np.maximum(a.min(1) - b.max(1), b.min(1) - a.max(1)) < r.max() + s.max()).all(1)
    )[0]
    results = {}
    if not len(ii):
        return results
    for k in range(0, len(ii), 32):
        items = ii[k : k + 32]
        left = a[items]
        right = b[items]
        measured = length(left[:, :, None, :] - right[:, None, :, :])
        gaps = measured - (r[:, None] + s)
        score = gaps.min((1, 2))
        for v in np.where(score < 0)[0]:
            i, j = np.unravel_index(np.argmin(gaps[v]), gaps[v].shape)
            kind = x[i] + "/" + y[j]
            results.setdefault(kind, []).append(
                (int(items[v] + 1), round(float(measured[v, i, j]), 1), round(float(score[v]), 1))
            )
    return results


def selection(work, k, control):
    import applause, celebrate, finale

    controller = applause.applaud if k == "27" else applause.STOCK
    with patch.object(celebrate, "applaud", controller), patch.object(
        finale, "applaud", controller
    ):
        cast = list(audit.takes(work, k))
    with nearby.before(k) if control and k in sweep_spacing.REVISED else nullcontext():
        for t in cast:
            sweep_stage.prepare(t, work)
    people = {t.who: {s: spheres(t, s) for s in (".R", ".L")} for t in cast}
    if len(people) < 2:
        raise ValueError((k, "Missing partner"))
    rows = {}
    for a, b in combinations(people, 2):
        for l, arm in people[a].items():
            for r, other in people[b].items():
                q = nearest(arm, other)
                if not q:
                    continue
                ticks = [v for group in q.values() for v in group]
                worst = min(ticks, key=lambda v: v[2])
                rows[a + l + "/" + b + r] = dict(
                    ticks=sorted(v[0] for v in ticks), deepest_tick=worst[0], proxy_mm=worst[2]
                )
    return rows


def verify(rows):
    if set(rows) != set(ENSEMBLES):
        raise ValueError("Check all ensemble scenes")
    for k, r in rows.items():
        measured = {frozenset(p) for p in nearby.PAIRS.get(k, ())}
        if k == "20":
            measured.update(frozenset(p) for p in STRIKES)
        for arm, record in r.items():
            ticks = record["ticks"]
            if (
                frozenset(arm.split("/")) not in measured
                or not ticks
                or ticks != sorted(set(ticks))
                or min(ticks) < 1
                or max(ticks) > LENGTH[k]
                or record["deepest_tick"] not in ticks
                or not np.isfinite(record["proxy_mm"])
                or record["proxy_mm"] > 0
            ):
                raise ValueError((k, arm, "Review the dressed actors together"))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--before", action="store_true")
    arg = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    rows = {}
    for k in ENSEMBLES:
        rows[k] = selection(arg.work, k, arg.before)
        print("ARMS", k, " ".join(rows[k]), flush=True)
    with arg.out.open("x") as f:
        json.dump(rows, f, indent=2, allow_nan=False)
        f.write("\n")
    verify(rows)
