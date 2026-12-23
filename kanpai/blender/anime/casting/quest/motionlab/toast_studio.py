"""Render one 28d toast in local space, locked lens and light for both takes."""

import sys, argparse
from pathlib import Path

M = Path(__file__).resolve().parent
sys.path[:0] = [str(M), str(M.parent), str(M.parents[1]), str(M.parents[1] / "study")]
from character_studio import configure, clear, lights, shoot, Actor, CharacterHead
from mathutils import Vector
from studio import point
from performer import bake, check
from toast_acting import ACCENT, acting, frames as cut_frames
from sleeve_fit import fit


def photograph(work, path, name, offsets, width, samples, old=False, front=False, pair=False):
    s = clear()
    configure(s, samples)
    s.cycles.device = "CPU"
    s.cycles.max_bounces = 4
    s.cycles.diffuse_bounces = 2
    s.render.use_simplify = True
    s.render.simplify_subdivision_render = 1
    t = acting(work, name, improved=not old)
    a = Actor(name, detail=1, shot="28d").setup(head_type=CharacterHead)
    if not old:
        fit(a, t)
    bake(a, t, world=False)
    frames = [ACCENT[name] + j for j in offsets] if offsets else list(cut_frames(name))
    check(s, a, [1, frames[0], ACCENT[name], frames[-1], t.F], world=False)
    side = 1 if ".L" in t.props else -1
    center = t.at("Skull", 1)[ACCENT[name] - 1].copy()
    scale = a.scale * a.block.zoom * 1000
    lights(s, center, scale)
    if name == "Junior" or (name == "Bob" and (old or pair)):
        # Junior and Bob’s original gesture place the knuckles across the
        # plane of the near bounce card. Back it up along its own normal.
        # Keep its angular extent and illuminance at the face constant.
        bounce = s.objects["Bounce"]
        pivot = Vector(center)
        bounce.location = pivot + 1.44 * (bounce.location - pivot)
        bounce.data.size *= 1.44
        bounce.data.energy *= 1.44**2
    offset, az, frame_width = {
        "Bob": (0.078, 25, 0.875),
        "Pony": (0.026, 23, 0.902),
        "Lead": (0.04, 24, 0.925),
        "Junior": (0.035, 26, 0.923),
        "Host": (0.057, 24, 0.972),
        "Senior": (0.067, 29, 0.936),
    }[name]
    if front:
        center += [offset * side, -0.175, -0.20]
    else:
        # From the holding side the hand leads the rim and the elbow
        # stays readable across the whole lift. Share this lens across A/B.
        az, frame_width = {
            "Bob": (-52, 0.841),
            "Pony": (-51, 0.86),
            "Lead": (-49, 0.901),
            "Junior": (-50, 0.887),
            "Senior": (-55, 0.933),
            "Host": (-52, 0.918),
        }[name]
        center += [0.105 * side, -0.254, -0.179]

    point(s, *center, az=-side * az, elev=4, scale=frame_width)
    for i in frames:
        angle = "front-" if front else "pair-" if pair else ""
        dest = path / (angle + name + ("-before-" if old else "-after-") + f"{i:03}.jpg")
        s.frame_set(i)
        shoot(s, dest, width, width, quality=97)
        print("POSE", dest, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("names", nargs="*")
    p.add_argument("--samples", type=int, default=6)
    p.add_argument("--width", type=int, default=480)
    p.add_argument(
        "--offsets",
        nargs="+",
        type=int,
        help="Offsets relative to accent. Default renders each entire insert.",
    )
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--front", action="store_true")
    mode.add_argument("--before", action="store_true")
    mode.add_argument(
        "--pairs",
        action="store_true",
        help="Original gesture at accent and any matched relights for the comparison sheet",
    )
    opt = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    opt.out.mkdir(exist_ok=True, parents=True)
    for n in opt.names or ACCENT:
        if opt.pairs:
            # In the reel Bob's corrected arm clears the original light.
            # The comparison must move it back for BOTH side exposures.
            photograph(opt.work, opt.out, n, [0], opt.width, opt.samples, old=True)
            if n == "Bob":
                photograph(opt.work, opt.out, n, [0], opt.width, opt.samples, pair=True)
            continue
        photograph(opt.work, opt.out, n, opt.offsets, opt.width, opt.samples, opt.before, opt.front)
