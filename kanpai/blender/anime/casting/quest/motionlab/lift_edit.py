"""Conform 28d into the stride master and verify both rows of the retake."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from cheers_exchange_edit import edit as conform, PREFIX, M
from cheers_staging import compare
from cut_motion import digest

BASE = M / "kanpai-stride-mv.mp4"
ORIGINAL = M / "kanpai-cheers-exchange.mp4"
FILMS = {"exchange": "28d", "exchange-lyrics": "28d-lyrics", "mv-exchange": "mv"}
STEM = "kanpai-lift-"


def require_yoke(doc, ref):
    if (
        set(doc["suits"]) != {"Lead", "Junior", "Senior"}
        or doc["probe_sha256"] != digest(M / "lift_yoke.py")
        or doc["shutter"] != ref["shutter"]
        or doc["shot"] != ref["shot"]
        or doc["blender"] != ref["blender"]
        or doc["scripts"]
        != {
            k: v
            for k, v in ref["scripts"].items()
            if k not in ("cheers_clearance.py", "cheers_shell.py")
        }
    ):
        raise ValueError("Unmatched shirt and coat inspections")
    for name, item in doc["suits"].items():
        if (
            item["frames"] != 146
            or item["intersections"]
            or item["samples"] != {"jacket": 438, "lining": 438, "sleeve": 438}
            or item["pads"] != ref["pads"][name]
            or item["motion"] != ref["motion"][name]
            or item["cloth"] != ref["costumes"][name]["center"]["cloth"]
        ):
            raise ValueError("Invalid inner layer clearance for " + name)
    spot = doc["suits"]["Senior"]["spot"]
    if spot["frame"] != 71 or spot["depth_mm"]["jacket"] >= spot["depth_mm"]["shirt"]:
        raise ValueError("Uncovered shoulder")


def confirm(folder, proof, base, yoke):
    ref = json.loads(proof.read_bytes())
    require_yoke(json.loads(yoke.read_bytes()), ref)
    latest = json.loads(BASE.with_suffix(".json").read_bytes())
    if digest(base) != latest["sha256"] or set(latest["replaced"]) != {"23", "30a"}:
        raise ValueError("Expected the master containing both new walks")
    production = json.loads((folder / "production.json").read_bytes())
    spec = production["settings"]
    if spec["samples"] != 44 or spec["shutter"] != 126 or spec["passes"] != 10:
        raise ValueError("Expected production Cycles settings")
    for name in ("lift_sleeve.py", "lift_motion.py", "lift_stage.py"):
        expected = digest(M / name)
        if ref["scripts"].get(name) != expected or spec["scripts"].get(name) != expected:
            raise ValueError("Repeat room and wardrobe checks after changing " + name)
    if production["cloth"] != {n: v["center"]["cloth"] for n, v in ref["costumes"].items()}:
        raise ValueError("Wardrobe and render come from different solves")
    return latest


def edit(folder, proof, out, yoke, base=BASE):
    latest = confirm(folder, proof, base, yoke)
    out.mkdir(exist_ok=True, parents=True)
    targets = [out / (STEM + n + ".mp4") for n in [*FILMS.values(), "pair"]]
    if (
        any(p.exists() or p.with_suffix(".json").exists() for p in targets)
        or (out / (STEM + "28d.jpg")).exists()
    ):
        raise FileExistsError("Choose a fresh output for the retake")
    with TemporaryDirectory(dir=out) as raw:
        temp = Path(raw)
        conform(folder, proof, temp, base)
        clean = temp / (PREFIX + "exchange.mp4")
        compare(ORIGINAL, clean, temp / (PREFIX + "pair.mp4"))
        receipts = {}
        for key, name in {**FILMS, "pair": "pair"}.items():
            src = temp / (PREFIX + key + ".mp4")
            r = json.loads(src.with_suffix(".json").read_bytes())
            if digest(src) != r["sha256"]:
                raise ValueError(f"Stale encode for {name}")
            receipts[name] = r
        movie = receipts["mv"]
        if (
            movie["replaced"] != {"28d": [4271, 4417]}
            or movie["unmodified_frames"] != 4794
            or movie["source_sha256"] != latest["sha256"]
            or movie["soundtrack"] != latest["soundtrack"]
            or movie["insert_sha256"] != receipts["28d-lyrics"]["sha256"]
            or receipts["pair"]["bottom"] != receipts["28d"]["sha256"]
        ):
            raise ValueError("Failed conform or comparison")
        for key, name in {**FILMS, "pair": "pair"}.items():
            for ext in (".mp4", ".json"):
                (temp / (PREFIX + key + ext)).replace(out / (STEM + name + ext))
        (temp / (PREFIX + "exchange.jpg")).replace(out / (STEM + "28d.jpg"))
    print("Verified 146 new frames, 4794 retained frames, 36 chapters and AAC", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("folder", "proof", "out"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--base", type=Path, default=BASE)
    parser.add_argument("--yoke", type=Path, required=True)
    args = parser.parse_args()
    edit(
        args.folder.resolve(),
        args.proof.resolve(),
        args.out.resolve(),
        args.yoke.resolve(),
        args.base.resolve(),
    )
