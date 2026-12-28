"""Film the six transfers with native geometry, simulated cloth and a moving shutter.

In Blender: -- WORK FRAMES [--frames 1 11 ...]. Unchanged frames are resumable.
"""

import argparse
import hashlib
import json
from pathlib import Path
import sys
import time

M = Path(__file__).resolve().parent
Q, K = M.parent, M.parents[1]
sys.path[:0] = [str(p) for p in (M, Q, K, K / "study")]

from score import BOUNDS, LENGTH
from stride_camera import setup, pose

COUNT = LENGTH["23"]
POSE = "1a8798c93ec905e94b6565695d6f4a877a06038facecfe7cd07bf343e56c6c1c"
PNG = bytes.fromhex("89504e470d0a1a0a0000000d4948445200000500000002d0")
CHECKS = ("stride.json", "case.json", "check-23.json", "swing/23-Lead.json")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def inputs(work):
    motion, case, shoes, arms = [read(work / p) for p in CHECKS]
    sole = shoes["Lead"]
    if (
        motion["pose"] != POSE
        or motion["frames"] != COUNT
        or motion["archive_sha256"] != sha(work / "bakes/23-Lead.npz")
        or motion["framing"]["after"]["cropped"]
        or motion["after"]["shared_frames"] != [11, 21, 31, 40, 50, 60]
    ):
        raise ValueError("Not the approved stride")
    if (
        case["frames"] != COUNT
        or case["pairs"] != 12876
        or case["intersections"]
        or arms["frames"] != COUNT
        or arms["take"] != POSE
        or arms["checks"] != 4524
        or arms["hits"]
        or sole["frames"] != COUNT
        or sole["frames_with_both_shoes_above_3mm"]
        or sole["minimum_clearance_mm"] < 0
        or sole["peak_planted_motion_mm"] > 0.02
    ):
        raise ValueError("Missing or failed case, hand or foot check")
    return dict(motion=motion, case=case, shoes=sole, arms=arms)


def sources():
    files = [
        M / (name + ".py")
        for name in (
            "stride_take",
            "stride_camera",
            "stride_stage",
            "gait_trial",
            "plant",
            "apply_take",
            "tailoring",
            "textiles",
            "motion_guide",
            "applause",
        )
    ]
    files += [
        Q / (name + ".py")
        for name in ("commute", "line", "players", "stage", "shoot", "score", "gait", "vowels")
    ]
    files += [
        K / (name + ".py")
        for name in (
            "actor",
            "drape",
            "performer",
            "deform",
            "studio",
            "shutter",
            "groom3",
            "wisp",
            "light",
            "recover",
            "joints",
            "shapes",
            "location",
            "river",
        )
    ]
    files += [K / "cloth.cpp", K / "strand.cpp"]
    return {str(p.relative_to(K)): sha(p) for p in files}


def settings(work, samples, blender):
    return dict(
        shot="23",
        engine="CYCLES",
        device="CPU",
        width=1280,
        height=720,
        fps=25,
        frames=COUNT,
        samples=samples,
        shutter=126,
        passes=9,
        blender=blender,
        checks={k: sha(work / k) for k in CHECKS},
        sources=sources(),
        textiles={p.name: sha(p) for p in sorted((work / "textiles").glob("*.jpg"))},
    )


def fingerprint(spec):
    return hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()


def validate(img, row, index, stamp):
    with img.open("rb") as f:
        if f.read(len(PNG)) != PNG:
            raise ValueError(f"Wrong PNG dimensions at {img}")
    if (
        row["frame"] != index
        or row["master"] != BOUNDS["23"][0] + index
        or row["settings_sha256"] != stamp
        or row["sha256"] != sha(img)
        or row["bytes"] != img.stat().st_size
    ):
        raise ValueError(f"Wrong or stale frame {img}")
    h = row["hair"]
    if (
        h["frame"] != index
        or h["audit_pairs"] <= 0
        or any(h[k] for k in ("after", "peak_after_um", "over_50um", "over_100um"))
    ):
        raise ValueError(f"Check fibre contact on {img}")
    return row


def receipts(folder):
    production = read(folder / "production.json")
    spec = production["settings"]
    if (
        spec["shot"] != "23"
        or spec["frames"] != COUNT
        or spec["width"] != 1280
        or spec["height"] != 720
        or spec["engine"] != "CYCLES"
        or spec["device"] != "CPU"
        or spec["fps"] != 25
        or spec["shutter"] != 126
        or spec["passes"] != 9
        or spec["samples"] < 18
        or spec["sources"] != sources()
        or production["checks"]["motion"]["pose"] != POSE
    ):
        raise ValueError("Invalid production settings")
    stamp = fingerprint(spec)
    rows = [
        validate(folder / f"{i:04}.png", read(folder / f"{i:04}.json"), i, stamp)
        for i in range(1, COUNT + 1)
    ]
    if len(set(r["sha256"] for r in rows)) != COUNT:
        raise ValueError("Repeated image")
    return production, rows


def issue(folder, stage, i, stamp):
    from studio import shoot

    start = time.monotonic()
    hair = pose(stage, i)
    img = folder / f"{i:04}.png"
    temp = img.with_suffix(".part.png")
    meta = img.with_suffix(".json")
    shoot(stage.s, temp, 1280, 720, denoise=True)
    row = dict(
        frame=i,
        master=BOUNDS["23"][0] + i,
        settings_sha256=stamp,
        seconds=round(time.monotonic() - start, 3),
        hair=hair,
        bytes=temp.stat().st_size,
        sha256=sha(temp),
    )
    validate(temp, row, i, stamp)
    pending = meta.with_suffix(".part.json")
    pending.write_text(json.dumps(row) + "\n")
    temp.replace(img)
    pending.replace(meta)
    print("KFRAME", json.dumps(row), flush=True)


def render(work, folder, samples, frames):
    import bpy
    from apply_take import treatment, source_digest
    from shoot import make

    indices = frames or list(range(1, COUNT + 1))
    if samples < 18 or not all(1 <= i <= COUNT for i in indices):
        raise ValueError("Invalid frame or sample count")
    checks = inputs(work)
    spec = settings(work, samples, bpy.app.version_string)
    stamp = fingerprint(spec)
    folder.mkdir(parents=True, exist_ok=True)
    manifest = folder / "production.json"
    if manifest.exists() and read(manifest)["settings"] != spec:
        raise ValueError("Different production in this folder")
    todo = []
    for i in dict.fromkeys(indices):
        img = folder / f"{i:04}.png"
        meta = img.with_suffix(".json")
        if img.exists() or meta.exists():
            if not meta.exists():
                interrupted = img.with_suffix(".part.json")
                validate(img, read(interrupted), i, stamp)
                interrupted.replace(meta)
            validate(img, read(meta), i, stamp)
        else:
            todo.append(i)
    if not todo:
        print("VERIFIED", len(indices), flush=True)
        return
    treatment(work)
    stage = make("23", work)
    try:
        if source_digest(stage.t) != POSE:
            raise ValueError("The photographed rig is not the verified take")
        s = stage.s
        s.cycles.device = "CPU"
        s.cycles.samples = samples
        s.cycles.use_animated_seed = False
        s.render.image_settings.compression = 50
        setup(stage, spec["shutter"])
        cloth = read(work / "cloth/23-Lead.json")
        if cloth["frames"] != COUNT or cloth["layers"] != 2 or cloth["max_seam_mm"] > 0.01:
            raise ValueError("Clothing did not solve for the whole shot")
        info = dict(settings=spec, checks=checks, cloth=cloth)
        if manifest.exists():
            if read(manifest) != info:
                raise ValueError("Simulation or motion changed on restart")
        else:
            manifest.write_text(json.dumps(info, indent=2) + "\n")
        print("READY", len(todo), spec["device"], samples, stamp, flush=True)
        for i in todo:
            issue(folder, stage, i, stamp)
    finally:
        stage.close()
    print("DONE", len(todo), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--samples", type=int, default=64)
    parser.add_argument("--frames", type=int, nargs="+")
    render(**vars(parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])))
