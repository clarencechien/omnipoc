"""Photograph one 28d pose through the existing master and pair cameras on CPU."""

import argparse
import gc
import sys
from pathlib import Path
from types import SimpleNamespace

D = Path(__file__).resolve().parent
sys.path[:0] = [str(D), str(D.parent), str(D.parents[1]), str(D.parents[1] / "study")]

from art import dress
from blocking import CAST
from character_studio import Actor, CharacterHead, fabric
from lens import lens, expose
from location import load
from performer import bake, check
from sleeve_fit import fit
from studio import shoot
from toast_acting import acting

CAMERAS = {"ensemble": 112, "bob-junior": 53, "pony-host": 67, "lead-senior": 90}


def photograph(work, dest, frame, views):
    s = load("28d")
    s.cycles.device = "CPU"
    # The set file has 162 animation keys. Performance has already
    # resampled those keys to the final 146 ticks used in the edit.
    s.frame_end = 146
    s.render.use_simplify = True
    s.render.simplify_subdivision_render = 1
    s.cycles.max_bounces = 4
    s.cycles.diffuse_bounces = 2
    company = SimpleNamespace(old=set(s.objects), actors={})
    for name in CAST:
        take = acting(work, name)
        a = Actor(name, detail=1, shot="28d").setup(head_type=CharacterHead)
        fit(a, take)
        bake(a, take, world=True)
        company.actors[name] = a
        gc.collect()
        print("DRESSED", name, flush=True)
    fabric()
    for a in company.actors.values():
        check(s, a, [frame])
    cam = lens(s)
    stage = dress(s, company)
    at = frame
    s.frame_set(frame)
    stage.pose(frame, at)
    dest.mkdir(parents=True, exist_ok=True)
    for view in views:
        # Only the camera mark changes. All six players and their drinks
        # stay at one instant, in the original set's world coordinates.
        expose(s, cam, company.actors, CAMERAS[view], at)
        # The new extensions put both outside hands beyond the old 44 mm
        # frame. Keep the pair's position and eyeline, leave space for fingers.
        cam.data.shift_y = 0.0
        if view == "lead-senior":
            cam.data.lens = 35.5
            cam.data.shift_y = -0.037
        master = view == "ensemble"
        s.cycles.samples = 12 if master else 8
        path = dest / f"kanpai-toast-{view}.jpg"
        shoot(s, path, 1280 if master else 960, 720 if master else 540, quality=98)
        print("SHOT", path, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--frame", type=int, choices=range(1, 147), default=63, metavar="FRAME")
    p.add_argument("--views", nargs="+", choices=CAMERAS, default=list(CAMERAS))
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    photograph(args.work, args.dest, args.frame, args.views)
