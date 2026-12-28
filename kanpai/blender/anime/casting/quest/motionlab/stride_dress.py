"""Apply only individually verified ankle changes, then check the dressed group.

The movement, all shoe soles, Bob's pumps and scarf keys are left intact.
Use an independent Blender process from the original spacing comparison.
"""

import argparse
import json
from pathlib import Path
import sys

M = Path(__file__).resolve().parent
sys.path.insert(0, str(M))
from stride_stage import fingerprint, read, sha
from stride_cuff import install

WEARERS = ("Lead", "Pony", "Junior", "Senior")
OFFSET = [-0.175, 0.0, 0.175]


def assignment(work):
    group = read(work / "stride-group.json")
    result = {}
    chosen = []
    for who in WEARERS:
        d = read(work / "ankles" / (who + ".json"))
        if (
            d["shot"] != "30a"
            or d["actor"] != who
            or d["frames"] != 72
            or d["samples"] != 216
            or d["checks_each"] != 432
            or d["offsets"] != OFFSET
            or d["pose"] != group["actors"][who]["pose"]
            or d["algorithm"] != sha(M / "stride_cuff.py")
        ):
            raise ValueError(f"Wrong actor or stale ankle test for {who}")
        for tag in ("before", "after"):
            if sorted({v[0] for v in d["hits"][tag]}) != d["intersects"][tag]:
                raise ValueError("Check per-frame totals")
        if d["hits"]["before"]:
            if d["hits"]["after"]:
                raise ValueError(f"Revisit {who}'s trouser fit")
            chosen.append(who)
        result[who] = d
    if "Lead" not in chosen:
        raise ValueError("Missing the departing lead's ankle change")
    return dict(actors=chosen, checks=result, unchanged_pumps="Bob")


def identifies(wardrobe):
    return fingerprint(
        dict(
            wardrobe=wardrobe,
            scripts={
                k: sha(M / (k + ".py"))
                for k in (
                    "stride_neighbors",
                    "stride_dress",
                    "stride_cuff",
                    "stride_cuff_check",
                    "stride_shoes",
                )
            },
        )
    )


def verified(work):
    wardrobe = assignment(work)
    poses = {k: r["pose"] for k, r in read(work / "stride-group.json")["actors"].items()}
    result = read(work / "dressed.json")
    neighbours = result["neighbours"]
    pair = read(work / "shoes.json")
    if (
        result["wardrobe"] != identifies(wardrobe)
        or result["pair"] != pair
        or neighbours["poses"] != poses
        or neighbours["frame_numbers"] != list(range(1, 73))
        or neighbours["offsets"] != OFFSET
        or neighbours["samples"] != 216
        or neighbours["actor_pairs"] != 10
        or len(neighbours["narrow_phase"]) != 10
        or neighbours["checks"] <= 0
        or neighbours["hits"]
    ):
        raise ValueError("Review the full dressed cast")
    return dict(**wardrobe, neighbours=neighbours, verification=result["wardrobe"])


def run(work):
    from stride_neighbors import inspect
    from stride_shoes import run as test_shoes

    clothes = assignment(work)
    install(clothes["actors"])
    print("FITTED ACTORS", clothes["actors"], flush=True)
    target = work / "shoes-dressed.json"
    test_shoes(work, target)
    if read(target) != read(work / "shoes.json"):
        raise ValueError("Unexpected footwear or signature change")
    group = work / "neighbors-dressed.json"
    inspect(work, group, 1)
    result = dict(wardrobe=identifies(clothes), neighbours=read(group), pair=read(target))
    (work / "dressed.json").write_text(json.dumps(result, indent=2) + "\n")
    verified(work)
    print("WARDROBE CHECKED", clothes["actors"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    run(**vars(parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])))
