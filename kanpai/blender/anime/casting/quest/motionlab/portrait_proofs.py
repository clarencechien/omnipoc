"""Reproduce the two three-pose sheets with the same skeleton and the new head."""

import sys
from pathlib import Path

D = Path(__file__).resolve().parent
sys.path[:0] = [str(D), str(D.parents[1])]
import argparse
from actor import Actor
from performer import lip_contact
from likeness import LikenessHead
from refinement import RefinedHead
from studio import clear, configure, key, shoot, lamp, point
from viewer import frames


def photograph(folder, who, samples, cast=False, turns=False, head=RefinedHead):
    s = clear()
    configure(s, samples)
    a = Actor(who, detail=1).setup(head_type=head)
    center = a.xyz(a.block.head)
    scale = a.scale * a.block.zoom * 1000
    key(s, center, scale)
    lamp(
        s,
        "Silk",
        center + [0, -0.56 * scale, 0.13 * scale],
        center,
        3.5 * scale**2,
        0.6 * scale,
        (1, 0.77, 0.49),
    )
    lip_contact(a)
    folder.mkdir(parents=True, exist_ok=True)
    poses = ["cast"] if cast else ["soft:0", "open:0", "laugh:-28" if who == "Bob" else "laugh:-27"]
    if turns:
        # Use the same pose throughout. Turn the rig under a stationary key,
        # with the camera centered on the skull instead of the hairstyle.
        poses = [f"soft:{degree}" for degree in (60, 30, 0, -30, -60)]
    for where in poses:
        frames(s, a, where, 1.0)
        # Reuse the library's smile poses across head sculpts. Light and
        # lens remain fixed while the closed pose turns on the neck.
        ctrl = a.ctrl
        ctrl["press"] = float(ctrl["jaw"] == 0)
        for side in ("l", "r"):
            ctrl["close_" + side] = ctrl["blink"]
            ctrl["squeeze_" + side] = ctrl["cheek"]
            ctrl["apple_" + side] = ctrl["cheek"]
            ctrl["inner_" + side] = 0.06
            ctrl["outer_" + side] = 0.13
        ctrl.update_tag()
        s.frame_set(s.frame_current)
        dest = folder / (who + "-" + where.replace(":", "-") + ".jpg")
        size = 720
        if turns:
            c = a.block
            target = a.xyz((0, 0, c.eye + 44 * c.zoom))
            point(s, *target, scale=556 * c.zoom * c.unit)
            size = 480
        shoot(s, dest, size, size, quality=98)
        print("EXPOSED", dest, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("samples", type=int)
    group = p.add_mutually_exclusive_group()
    group.add_argument("--cast", action="store_true")
    group.add_argument("--turns", action="store_true", help="Matched XR and likeness turntables")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    names = ["Bob", "Pony"]
    if args.cast:
        names += ["Lead", "Junior", "Senior", "Host"]
    for name in names:
        if args.turns:
            for version, head in [("likeness", LikenessHead), ("refined", RefinedHead)]:
                photograph(args.folder / version, name, args.samples, turns=True, head=head)
        else:
            photograph(args.folder, name, args.samples, args.cast)
