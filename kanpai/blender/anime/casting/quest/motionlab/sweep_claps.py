"""Check each clapping performance at the final skin subdivision.

Blender -- WORK OUTPUT [--shots 27 26 ...]. The wrist keys can be correct
even if stylized fingers collide, or the nearest clap is still too wide.
"""

import argparse, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sweep_stage as stage
from score import LENGTH

CAST = {
    "09": ("Junior",),
    "10": ("Junior", "Senior"),
    "26": ("Lead", "Junior", "Senior"),
    "27": ("Lead", "Junior", "Senior", "Bob", "Pony"),
    "29a": ("Junior", "Bob", "Pony"),
}


def closest(rows):
    """One closest approach per continuous sub-20 mm window, on the edit clock."""
    result = []
    previous = 0
    for frame, mm in rows:
        if (
            type(frame) != int
            or frame <= previous
            or type(mm) not in (int, float)
            or not 0 <= mm <= 20
        ):
            raise ValueError("Invalid palm measurement")
        if not result or frame != previous + 1:
            result.append([frame, mm])
        elif mm < result[-1][1]:
            result[-1] = [frame, mm]
        previous = frame
    return result


def inspect(work, k):
    from unittest.mock import patch
    import applause, celebrate, finale
    from sweep_fives import as_hands
    from sweep_audit import takes
    from inspect_fives import Surface, near_contact
    from inspect_hands import Triangles

    controller = applause.applaud if k == "27" else applause.STOCK
    with patch.object(celebrate, "applaud", controller), patch.object(
        finale, "applaud", controller
    ):
        troupe = {t.who: t for t in takes(work, k) if hasattr(t, "clap_gap")}
    if set(troupe) != set(CAST[k]):
        raise ValueError((k, "Missing performer", list(troupe)))
    out = {}
    for name in CAST[k]:
        take = troupe[name]
        if take.F != LENGTH[k]:
            raise ValueError("Check the edit clock")
        stage.prepare(take, work)
        meshes = {tag: Triangles() for tag in ("Arm.L", "Arm.R")}
        hits = []
        near = []

        def both(i, a, graph):
            left, right = [Surface(a.surfaces[n], mesh, graph) for n, mesh in meshes.items()]
            if count := left.overlaps(right):
                hits.append([i, count])
                if len(hits) <= 4:
                    print("CLAP CONTACT", k, name, i, count, flush=True)
            elif not ((left.hi + 0.02 < right.lo).any() or (right.hi + 0.02 < left.lo).any()):
                gap = near_contact(left, right)
                if gap is not None:
                    near.append([i, gap])

        hands = as_hands(take, both=both)
        row = dict(**hands, overlap=hits, near_mm=near, peaks=closest(near))
        out[name] = row
        print(
            "CLAP",
            k,
            name,
            hands["frames"],
            len(hits),
            len(hands["intersections"]),
            len(row["peaks"]),
            row["peaks"][:3],
            flush=True,
        )
    return out


def check(shots):
    if set(shots) != set(CAST):
        raise ValueError("Incomplete applause test")
    pairs = 0
    for k, cast in CAST.items():
        if set(shots[k]) != set(cast):
            raise ValueError("Missing guest")
        for name, r in shots[k].items():
            n = LENGTH[k]
            if r["frames"] != n or r["overlap"] or r["intersections"]:
                raise ValueError((k, name, "Check hands and fingers"))
            peaks = closest(r["near_mm"])
            if (
                not peaks
                or r["near_mm"][-1][0] > n
                or r["peaks"] != peaks
                # The fitted senior palms already have 1.73 mm of clearance in 10.
                # Flag an actor who never gets that close, allowing for sampling.
                or min(x[1] for x in peaks) > 2.0
            ):
                raise ValueError((k, name, "Check approaching hands"))
            if (k, name) == ("29a", "Bob") and (peaks[0][0] != 89 or peaks[0][1] > 1.5):
                raise ValueError("Check the pickup on the first till clap")
            pairs += n
    return pairs


def describe(shots):
    """Keep the 1 mm goal explicit, including windows which did not reach it."""
    n = check(shots)
    windows = [
        distance
        for group in shots.values()
        for take in group.values()
        for tick, distance in take["peaks"]
    ]
    small = sum(d <= 1.0 for d in windows)
    larger = sum(d > 2.0 for d in windows)
    return (
        f"許願和拍手五鏡共 {n:,} 次[左右臂對查](kanpai-sweep-claps.json)，單手另查 {2*n:,} 個手部姿勢。"
        f"兩手靠近的 {len(windows)} 段裡，最近距離的取樣上界有 {small} 段達到 1 毫米以內，"
        f"{larger} 段超過 2 毫米，最大 {max(windows):.3f} 毫米。這是幾何距離，沒有量到壓力。"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--shots", nargs="+", choices=CAST)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    shots = args.shots or list(CAST)
    rows = {k: inspect(args.work, k) for k in shots}
    with args.output.open("x") as f:
        json.dump(rows, f, indent=2, allow_nan=False)
        f.write("\n")
    if set(shots) == set(CAST):
        print("CHECKED", check(rows))
