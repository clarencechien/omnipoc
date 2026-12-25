"""28d CPU production, with the new performance isolated from older editions.

blender -b --factory-startup -t 4 -P grip_stage.py -- prepare WORK CACHE
blender -b --factory-startup -t 4 -P grip_stage.py -- inspect WORK CACHE
blender -b --factory-startup -t 4 -P grip_stage.py -- stage WORK CACHE FOLDER
blender -b --factory-startup -t 4 -P grip_stage.py -- hands WORK CACHE SIDES
"""

import argparse
from contextlib import contextmanager, ExitStack
import gc
import json
from pathlib import Path
import sys
from unittest.mock import patch

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]

import drape
import izakaya_stage as stage
import izakaya_palm as palm
import izakaya_probe as probe
import izakaya_section as section
import toast_detail as detail
from grip_finish import polish
from grip_motion import take
from grip_muscles import colliders
from grip_tissue import prepare, hands
from izakaya_refine import CheckedHair
from izakaya_lens import ALL


@contextmanager
def performance():
    """Supply this cast to the original camera, cloth solver and geometry probes."""
    original = stage.sources
    current = drape.colliders

    def sources():
        selected = [
            "grip_" + key + ".py"
            for key in (
                "stage",
                "finish",
                "detail",
                "tissue",
                "motion",
                "load",
                "muscles",
                "contact",
            )
        ]
        selected.append("izakaya_refine.py")
        return {**original(), **{k: stage.sha(M / k) for k in selected}}

    def envelope(actor):
        return colliders(actor, current(actor))

    with ExitStack() as stack:
        for module, settings in (
            (drape, dict(colliders=envelope)),
            (palm, dict(hands=hands)),
            (probe, dict(take=take, hands=hands)),
            (section, dict(take=take)),
            (stage, dict(take=take, hands=hands, polish=polish, Hair=CheckedHair, sources=sources)),
            (detail, dict(sources=sources)),
        ):
            stack.enter_context(patch.multiple(module, **settings))
        yield


def check_face(work, cache, name):
    from actor import Actor
    from inspect_character import validate
    from inspect_reaction import measure
    from izakaya_hair import LivelyHead
    from studio import clear

    scene = clear()
    t = take(work, name)
    scene.frame_end = t.F
    a = Actor(name, detail=1, shot="28d").setup(parts=("face",), head_type=LivelyHead)
    report = measure(scene, a, t, 1, t.F, world=False, full_check=True)
    validate(name, report)
    (cache / (name + "-face.json")).write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print("FACE", name, json.dumps(report), flush=True)


def inspect(opt, name):
    if opt.job in ("inspect", "section"):
        profiles = section.check(opt.work, opt.cache, name)
        (opt.cache / (name + "-section.json")).write_text(
            json.dumps(profiles, indent=2, allow_nan=False) + "\n"
        )
        print(
            "WRIST",
            name,
            profiles["grip"]["peak_width_change_mm"],
            profiles["grip"]["peak_depth_change_mm"],
            flush=True,
        )
    if opt.job in ("inspect", "face"):
        check_face(opt.work, opt.cache, name)
    if opt.job in ("inspect", "cloth"):
        from grip_exposure import surfaces

        surfaces(opt, name)
    elif opt.job == "contact" or opt.quick:
        probe.test(opt.work, opt.cache, name, opt)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "job",
        choices=("prepare", "inspect", "cloth", "contact", "face", "section", "stage", "hands"),
    )
    for k in ("work", "cache"):
        parser.add_argument(k, type=Path)
    parser.add_argument("out", type=Path, nargs="?")
    parser.add_argument("--cast", choices=ALL, nargs="+")
    parser.add_argument("--samples", type=int)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--shutter", type=float, default=126.0)
    parser.add_argument("--passes", type=int, default=10)
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--frames", nargs="+", type=int, choices=range(1, 147), metavar="FRAME")
    parser.add_argument("--offsets", nargs="+", type=int)
    parser.add_argument("--step", type=int, default=1)
    for k in ("overhead", "redo", "verbose", "quick"):
        parser.add_argument("--" + k, action="store_true")
    opt = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    opt.samples = opt.samples if opt.samples is not None else (48 if opt.job == "stage" else 28)
    opt.review_first = True
    opt.baseline = opt.before = False
    opt.cloth = opt.job in ("inspect", "cloth")
    if opt.job in ("hands", "stage") and not opt.out:
        parser.error("A new render directory is required")
    if (
        not 0 <= opt.shutter <= 320
        or opt.width % 16
        or min(opt.samples, opt.jobs, opt.passes, opt.width, opt.step) < 1
    ):
        parser.error("Invalid exposure or step")
    if opt.job == "stage" and opt.cast:
        parser.error("The ensemble uses all six characters")
    opt.cache.mkdir(exist_ok=True, parents=True)
    with performance():
        if opt.job == "stage":
            stage.task(opt)
            return
        for name in opt.cast or ALL:
            if opt.job == "hands":
                detail.roll(opt, name)
            else:
                if opt.job == "prepare":
                    prepare(opt.work, name, opt.cache)
                inspect(opt, name)
            gc.collect()


if __name__ == "__main__":
    main()
