"""Re-shoot whole visible frames in 23 after the sock fit.

The original render can finish undisturbed. Reuse its close-up only after
the whole ankle envelope has cleared the bottom of the tracking camera.
Never substitute a crop or interpolate the walk.
"""

import argparse
from itertools import product
import json
import os
from pathlib import Path
import sys

import numpy as np

M = Path(__file__).resolve().parent
sys.path.insert(0, str(M))
import stride_stage as base
from stride_camera import project, track
from stride_stage import POSE, COUNT, fingerprint, read, sha
from apply_take import load, source_digest
from motion_guide import source
from sizing import CHART

RADIUS = 0.185
GUARD = 56


def visibility(t):
    """Sweep a generous world-space box around each foot joint. Pixels from top."""
    if source_digest(t) != POSE or t.F != COUNT:
        raise ValueError("Different performance")
    tips = t.world_at("Skull", 1)
    centres = np.stack([t.world_at("Foot" + s) for s in (".L", ".R")], axis=1)
    # Bone heads coincide at ankle, so rotation of either rigid end preserves
    # the distance to this point. Include one full frame of travel either way.
    rest_radius = CHART["Lead"].unit * np.linalg.norm([30, 32, 42])
    travel = np.linalg.norm(np.diff(centres, axis=0), axis=2)
    if rest_radius + 0.175 * float(travel.max()) > RADIUS:
        raise ValueError("Recheck the exposure bounds")
    corners = np.array(list(product((-RADIUS, RADIUS), repeat=3)))
    low = []
    for i in range(COUNT):
        j = np.clip(np.arange(i - 1, i + 2), 0, COUNT - 1)
        xyz = (centres[j, :, None, :] + corners[None, None, :, :]).reshape(-1, 3)
        low.append(min(float(project(track(tips[f], f + 1), xyz)[:, 1].min()) for f in j))
    through = max((i + 1 for i, y in enumerate(low) if y < 720 + GUARD), default=0)
    if not 64 <= through < COUNT or min(low[through:]) < 720 + GUARD:
        raise ValueError("Recheck headroom and ankles")
    return dict(
        first_reused=through + 1,
        margin_px=round(min(low[through:]) - 720, 2),
        guard_px=GUARD,
        box_radius_m=RADIUS,
        projected_min_y_px=[round(y, 2) for y in low],
    )


def scripts():
    return {
        f.name: sha(f)
        for f in (
            Path(__file__),
            M / "stride_cuff.py",
            M / "stride_cuff_check.py",
            base.K / "lasts.py",
            base.K / "trousers.py",
            base.K / "needle.py",
            base.K / "sizing.py",
        )
    }


def check_cuff(result):
    if (
        result["shot"] != "23"
        or result["actor"] != "Lead"
        or result["pose"] != POSE
        or result["frames"] != COUNT
        or result["samples"] != 3 * COUNT
        or result["checks_each"] != 6 * COUNT
        or result["offsets"] != [-0.175, 0.0, 0.175]
        or result["algorithm"] != sha(M / "stride_cuff.py")
        or not result["hits"]["before"]
        or 50 not in result["intersects"]["before"]
        or result["hits"]["after"]
        or result["intersects"]["after"]
    ):
        raise ValueError("Review the ankle checks")


def receipts(folder):
    info = read(folder / "production.json")
    opt = info["settings"]
    proof = info["sock_fit"]
    original = proof["original_settings"]
    check_cuff(proof["test"])
    if (
        opt != {**original, "sock_fit": fingerprint(proof)}
        or original["sources"] != base.sources()
        or proof["scripts"] != scripts()
        or original["device"] != "CPU"
        or original["engine"] != "CYCLES"
        or original["frames"] != COUNT
        or original["shutter"] != 126
        or original["shot"] != "23"
        or original["fps"] != 25
        or info["checks"]["motion"]["pose"] != POSE
    ):
        raise ValueError("Different camera or wardrobe")
    first = proof["visibility"]["first_reused"]
    if (
        not 64 < first <= COUNT
        or proof["visibility"]["margin_px"] < GUARD
        or min(proof["visibility"]["projected_min_y_px"][first - 1 :]) < 720 + GUARD
    ):
        raise ValueError("Unexpected crop")
    stamps = [fingerprint(opt), fingerprint(original)]
    rows = []
    for i in range(1, COUNT + 1):
        row = read(folder / f"{i:04}.json")
        base.validate(folder / f"{i:04}.png", row, i, stamps[int(i >= first)])
        if i >= first and row["sha256"] != proof["close_up_sha256"][str(i)]:
            raise ValueError("Different close-up")
        rows.append(row)
    if len({r["sha256"] for r in rows}) != COUNT:
        raise ValueError("Repeated frame")
    return info, rows


def prior_tail(prior, first):
    """For a fresh build, require every retained PNG and no discarded wide shot."""
    if not 64 < first <= COUNT:
        raise ValueError("Unexpected close-up boundary")
    original = read(prior / "production.json")
    spec = original["settings"]
    if spec["samples"] < 18:
        raise ValueError("Close-up sampling changed")
    stamp = fingerprint(spec)
    old = []
    for i in range(first, COUNT + 1):
        p = prior / f"{i:04}.png"
        old.append(base.validate(p, read(p.with_suffix(".json")), i, stamp))
    if len({r["sha256"] for r in old}) != COUNT - first + 1:
        raise ValueError("Repeated close-up")
    return original, old


def render(work, prior, folder, report, tail_only=False):
    import bpy
    import stride_cuff
    from apply_take import treatment
    from shoot import make

    checks = read(report)
    check_cuff(checks)
    visible = visibility(load(source(work, "23", "Lead"), work))
    first = visible["first_reused"]
    original, old = prior_tail(prior, first) if tail_only else base.receipts(prior)
    spec = original["settings"]
    if (
        spec != base.settings(work, spec["samples"], bpy.app.version_string)
        or base.inputs(work) != original["checks"]
    ):
        raise ValueError("The first pass used a different setup")
    if folder.resolve() == prior.resolve():
        raise ValueError("Keep the first pass intact")
    folder.mkdir(parents=True, exist_ok=True)
    fit = dict(
        original_settings=spec,
        visibility=visible,
        test=checks,
        scripts=scripts(),
        close_up_sha256={str(r["frame"]): r["sha256"] for r in old if r["frame"] >= first},
    )
    opt = dict(**spec, sock_fit=fingerprint(fit))
    info = {**original, "settings": opt, "sock_fit": fit}
    manifest = folder / "production.json"
    if manifest.exists() and read(manifest) != info:
        raise ValueError("Another performance in this folder")
    if not manifest.exists():
        manifest.write_text(json.dumps(info, indent=2) + "\n")
    stamp = fingerprint(opt)
    for i in range(first, COUNT + 1):
        for suffix in ("png", "json"):
            path = folder / f"{i:04}.{suffix}"
            src = prior / path.name
            if not path.exists():
                os.link(src, path)
            elif sha(src) != sha(path):
                raise ValueError("Different original frame")
    order = dict.fromkeys([50, 1, 40, 60, first - 1, *range(1, first)])
    todo = []
    for i in order:
        img = folder / f"{i:04}.png"
        meta = img.with_suffix(".json")
        if img.exists() or meta.exists():
            if not meta.exists():
                part = img.with_suffix(".part.json")
                base.validate(img, read(part), i, stamp)
                part.replace(meta)
            base.validate(img, read(meta), i, stamp)
        else:
            todo.append(i)
    if todo:
        treatment(work)
        stride_cuff.install()
        stage = make("23", work)
        try:
            if source_digest(stage.t) != POSE:
                raise ValueError("Walk changed during binding")
            s = stage.s
            s.cycles.device = "CPU"
            s.cycles.samples = spec["samples"]
            s.cycles.use_animated_seed = False
            s.render.image_settings.compression = 50
            base.setup(stage, spec["shutter"])
            if read(work / "cloth/23-Lead.json") != original["cloth"]:
                raise ValueError("Cloth changed")
            print("FITTED", len(todo), first, visible["margin_px"], flush=True)
            for i in todo:
                base.issue(folder, stage, i, stamp)
        finally:
            stage.close()
    receipts(folder)
    print("FITTED DONE", COUNT, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("work", "prior", "folder", "report"):
        p.add_argument(name, type=Path)
    p.add_argument(
        "--tail-only",
        action="store_true",
        help="For a clean build, only frame 84 onward is needed in the prior directory.",
    )
    render(**vars(p.parse_args(sys.argv[sys.argv.index("--") + 1 :])))
