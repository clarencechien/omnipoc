"""Blender entry point for the rigged pilot."""

import sys
from pathlib import Path
import argparse
import bpy

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "full")]
import build
from timeline import cuts
from model import setup
from rig import Player, transfer
from cast import dress
import sets
from lights import setup_light

PILOT = ("11", "19", "28d", "30b")


def create(c, width):
    scene = setup(c["cut"], c["frames"], 25, width)
    scene.display.shading.show_specular_highlight = True
    scene.display.shading.curvature_ridge_factor = 0.08
    scene.display.shading.curvature_valley_factor = 0.85
    Player.instances.clear()
    for mod in (build.tavern, build.office, build.exterior):
        mod.Actor = Player
    build.build(c)
    actors = transfer(scene)
    for a in actors:
        dress(a, scene)
    if scene.name == "30b":
        sets.riverside(scene, actors[0])
    elif scene.name == "19":
        sets.office_set(scene)
    else:
        sets.izakaya(scene)
    scene.frame_set(1)
    return scene


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--only", nargs="+", choices=PILOT, default=PILOT)
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--test", action="store_true")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.width <= 0 or args.width % 32:
        p.error("--width must be a positive multiple of 32")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    for c in cuts():
        name = c["cut"]
        if name not in args.only:
            continue
        s = create(c, args.width)
        s.render.filepath = f"//frames/{name}/"
        bpy.context.preferences.filepaths.save_version = 0
        for area in bpy.context.screen.areas:
            if area.type == "VIEW_3D":
                v = area.spaces.active
                v.region_3d.view_perspective = "CAMERA"
                v.shading.color_type = "MATERIAL"
                v.overlay.show_overlays = False
        bpy.ops.wm.save_as_mainfile(filepath=str(out / f"{name}.blend"), compress=True)
        if args.test:
            setup_light(s)
            s.frame_set({"11": 62, "19": 48, "28d": 103, "30b": 75}[name])
            s.render.filepath = str(out / f"{name}.png")
            bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
