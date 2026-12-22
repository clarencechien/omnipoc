"""Audit the private caches and publish only aggregate measurements."""

import argparse
from pathlib import Path
import json
import numpy as np
from sources import verify
from fingers import CHART, FPS


def read(path):
    return json.loads(path.read_bytes())


def inspect_folder(cache, work):
    deps = verify(cache)
    notices = Path(__file__).with_name("NOTICES.md").read_text(encoding="utf-8")
    for root in deps.values():
        for name in ("LICENSE", "NOTICE") if root.name == "handcraft" else ("LICENSE",):
            if (root / name).read_text(encoding="utf-8").strip() not in notices:
                raise ValueError(f"Missing notice for {root.name}/{name}")
    hand_report = read(work / "hands/catalog.json")
    motions = read(deps["handcraft"] / "library/catalog.json")
    names = [row["id"] for row in motions["takes"]]
    if (
        list(hand_report["clips"]) != names
        or hand_report["source_fps"] != 60
        or hand_report["hand_tracks"] != 128
        or hand_report["max_segment_drift_m"] > 1.0e-7
    ):
        raise ValueError("Handcraft catalog or dimensions")
    for key in names:
        count = hand_report["clips"][key]["frames"]
        with np.load(work / "hands" / (key + ".npz"), allow_pickle=False) as path:
            for side in ("l", "r"):
                v = path[side]
                if v.shape != (count, 5, 3, 3) or not np.allclose(
                    np.linalg.norm(v, axis=3), 1.0, atol=1.0e-6
                ):
                    raise ValueError(f"Invalid directions: {key} {side}")
    info = {k: v for k, v in hand_report.items() if k != "clips"}
    info["fittings"] = len(CHART) * info["hand_tracks"]
    info["wave"] = hand_report["clips"]["Wave"]
    data = dict(handcraft=info, actors={}, gesture=read(work / "wave.json"))
    for name in CHART:
        folder = work / name
        eyes = np.asarray(read(folder / "eyes.json"))
        if (
            eyes.shape != (125, 5)
            or not np.isfinite(eyes).all()
            or eyes[:, 2].max() < 0.9
            or eyes[:, 2].max() > 1.01
            or eyes[:, 2].min() < 0.0
        ):
            raise ValueError("Eye timing: " + name)
        trace = read(folder / "traced.json")
        hair = read(folder / "bindings.json")
        if (
            trace["actor"] != name
            or not 0 < hair["bound"] <= hair["length_pass"] <= trace["strandCount"]
        ):
            raise ValueError("Invalid hair counts: " + name)
        with np.load(folder / "links.npz", allow_pickle=False) as links:
            if (
                links["angle"].shape != (hair["bound"], 10)
                or not np.isfinite(links["angle"]).all()
                or links["lock_id"].min() < 0
                or links["lock_id"].max() >= int(links["locks"])
            ):
                raise ValueError("Invalid guide assignment: " + name)
        fit = read(folder / "fit.json")
        if (
            fit["actor"] != name
            or fit["max_anchor_shift_mm"] > 0.001
            or fit["max_shift_mm"] > 9.001
            or fit["passes_all"] != all(b >= a for a, b in fit["upper_body_iou"].values())
        ):
            raise ValueError("Unexpected garment correction: " + name)
        if name in data["gesture"]:
            g = data["gesture"][name]
            if (
                g["arms_block_eye"]
                or g["events"]
                or g["changed_bones"] != 15
                or g["wrist_delta_mm"] > 0.001
                or g["peak_finger"]["degrees"] > 19.0
                or g["join_error_mm"] > 0.001
            ):
                raise ValueError("Check gesture: " + name)
        data["actors"][name] = dict(
            humanoit=dict(
                fps=FPS,
                samples=len(eyes),
                closed_at=(np.flatnonzero(eyes[:, 2] > 0.8) + 1).tolist(),
            ),
            charbaby=fit,
            mesh2hair=hair,
        )
    if sorted(data["gesture"]) != ["Bob", "Pony"]:
        raise ValueError("Two actors required for the close-ups")
    return data


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("cache", type=Path)
    p.add_argument("work", type=Path)
    p.add_argument("dest", type=Path)
    args = p.parse_args()
    report = inspect_folder(args.cache, args.work)
    if args.dest.suffix.lower() != ".json":
        p.error("Choose a json file")
    args.dest.write_text(json.dumps(report, indent=2) + "\n")
    print(report["handcraft"]["fittings"], "hand fits")
    for name, row in report["actors"].items():
        print(name, row["charbaby"]["passes_all"], row["mesh2hair"]["bound"])
