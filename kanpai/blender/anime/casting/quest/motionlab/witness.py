"""A repeatable travelling camera that keeps the entire river performance visible."""

from pathlib import Path
import argparse
import sys

import bpy
import numpy as np
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from apply_take import load
from motion_guide import source
from line import bag, spectacles
from players import Troupe
from stage import setup, point_camera, lamp, Parts, mat
from studio import shoot


def set_up(work, take, preview):
    scene, camera = setup("23", (0.34, 0.45, 0.57), -0.36)
    troupe = Troupe(scene, work, preview)
    actor = troupe.add(take, detail=0.69, drinks=False)
    for ob in spectacles(actor):
        ob.hide_render = True
    prop = bag()
    # Marks on the floor give an unambiguous reference during the dolly.
    stage = Parts()
    floor = mat("Rain blue", "63828b", 0.51, 0.21)
    tape = mat("Inlaid graduation", "cfa772", 0.44, 0.22, metal=0.2)
    light = mat("Oyster", "b9cfcd", 0.51)
    stage.box(floor, (0.0, 0.0, -0.103), (31.0, 24.0, 0.202))
    stage.box(floor, (0.0, 4.6, 3.7), (31.0, 0.2, 7.5))
    for i in range(-20, 20):
        x = i * 0.25
        stage.box(
            tape if i % 4 else light,
            (x, -0.48, -0.0017),
            (0.006, 0.079 if i % 4 else 0.176, 0.0005),
        )
    stage.box(tape, (0.0, -0.474, -0.0017), (19.0, 0.0045, 0.0005))
    stage.bake("Survey")
    lamp(scene, "Silk", (2.84, -3.26, 4.68), (0.2, 0.0, 1.18), 642, (6.58, 2.4), (1.0, 0.8, 0.64))
    lamp(scene, "Rim", (-1.83, 1.8, 3.8), (0.0, 0.0, 1.4), 815, (5.32, 1.22), (1.0, 0.68, 0.41))
    lamp(scene, "Window", (-3.11, -2.68, 2.1), (0.0, 0.0, 1.32), 302, 4.5, (0.63, 0.80, 1.0))
    lamp(scene, "Wall", (1.25, 2.61, 1.4), (0.0, 4.59, 2.2), 204, (8.0, 0.8), (0.59, 0.85, 1.0))
    camera.data.dof.use_dof = False
    scene.cycles.max_bounces = 4
    scene["glow"] = 0.36
    return scene, camera, troupe, prop


def main():
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    modes = p.add_mutually_exclusive_group()
    modes.add_argument("--original", action="store_true")
    modes.add_argument("--control", action="store_true")
    p.add_argument("--draft", action="store_true")
    p.add_argument(
        "--fixed", action="store_true", help="Stationary 1024×576 camera, first 50 frames"
    )
    p.add_argument("--frames", type=int, nargs="+")
    p.add_argument("--width", type=int, default=640)
    p.add_argument("--samples", type=int, default=12)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    t = source(args.work, "23", "Lead")
    if not args.original:
        t = load(t, args.work / "control" if args.control else args.work)
    s, cam, players, prop = set_up(args.work, t, args.draft)
    s.cycles.samples = args.samples
    args.out.mkdir(parents=True, exist_ok=True)
    width, height = (1024, 576) if args.fixed else (args.width, args.width * 9 // 8)
    try:
        for i in args.frames or range(1, 51 if args.fixed else t.F + 1):
            players.pose(i)
            prop.matrix_world = Matrix(t.case[i - 1].tolist())
            focus = np.array([t.world[i - 1, 0, 3] + 0.062, -0.039, 0.869])
            if args.fixed:
                focus = np.array([-0.812, -0.039, 0.887])
                point_camera(cam, focus + [2.45, -6.48, 0.20], focus, 59.0, 13.5)
            else:
                point_camera(cam, focus + [2.86, -3.28, 0.246], focus, 69.5, 13.5)
            bpy.context.view_layer.update()
            dest = args.out / f"{i:04}.png"
            partial = dest.with_suffix(".partial.png")
            shoot(s, partial, width, height)
            partial.replace(dest)
            print("POSE", i, dest, flush=True)
    finally:
        players.close()


if __name__ == "__main__":
    main()
