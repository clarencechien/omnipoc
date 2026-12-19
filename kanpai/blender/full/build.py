"""Blender background entry point. See README for examples."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from timeline import cuts
import bpy
from model import setup
import tavern
import office
import exterior
import details


def build(c):
    k = c["stage"]
    if k in ("04", "06", "07", "17", "18", "19", "20"):
        return office.office(k)
    if k in ("01", "02", "14", "alley", "exit"):
        return exterior.alley(k)
    if k in ("16", "22"):
        return exterior.railway(k)
    if k in ("23", "walk"):
        return exterior.river(k)
    if k in ("05", "25"):
        return details.bar(k == "05")
    if k == "15":
        return details.clinic()
    if k == "24":
        return details.mirror()
    if k == "29":
        tavern.register()
    else:
        tavern.party(k)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--only", nargs="+")
    parser.add_argument("--width", type=int, default=640)
    parser.add_argument("--save", action="store_true")
    parser.add_argument("--render", choices=["none", "sheet", "movie"], default="sheet")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.width <= 0 or args.width % 32:
        parser.error("--width must be a positive multiple of 32")
    out = args.out.resolve()
    out.mkdir(exist_ok=True, parents=True)
    plan = list(cuts(25))
    if args.only and set(args.only) - {c["cut"] for c in plan}:
        parser.error("unknown cut")
    (out / "cuts.json").write_text(json.dumps(plan, indent=2, ensure_ascii=False))
    for c in plan:
        name = c["cut"]
        if args.only and name not in args.only:
            continue
        print("BUILD", name, flush=True)
        s = setup(name, c["frames"], 25, args.width)
        build(c)
        s.frame_set(1)
        s.render.filepath = f"//frames/{name}/"
        if args.save:
            bpy.context.preferences.filepaths.save_version = 0
            for area in bpy.context.screen.areas:
                if area.type == "VIEW_3D":
                    area.spaces.active.region_3d.view_perspective = "CAMERA"
                    area.spaces.active.shading.color_type = "MATERIAL"
                    area.spaces.active.overlay.show_overlays = False
            bpy.ops.wm.save_as_mainfile(filepath=str(out / f"{name}.blend"), compress=True)
        if args.render == "sheet":
            for j, f in enumerate((1, s.frame_end // 2, s.frame_end)):
                s.frame_set(f)
                s.render.filepath = str(out / f"{name}_{j}.png")
                bpy.ops.render.render(write_still=True)
        if args.render == "movie":
            s.render.filepath = str(out / f"{name}/####")
            bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
