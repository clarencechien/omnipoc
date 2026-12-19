"""Render saved .blend files using the pilot's Workbench lighting."""

import argparse
from pathlib import Path
import sys
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lights import setup_light


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--shots", type=Path, default=Path(__file__).resolve().parent / "shots")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument(
        "--only", nargs="+", default=["11", "19", "28d", "30b"], choices=["11", "19", "28d", "30b"]
    )
    p.add_argument("--samples", action="store_true", help="Only first, middle and last frame")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    for name in args.only:
        bpy.ops.wm.open_mainfile(
            filepath=str(args.shots.resolve() / f"{name}.blend"), load_ui=False
        )
        scene = bpy.context.scene
        assert scene.name == name
        setup_light(scene)
        folder = args.out.resolve() / "frames" / name
        folder.mkdir(parents=True, exist_ok=True)
        scene.render.image_settings.file_format = "PNG"
        if args.samples:
            for f in [1, (scene.frame_end + 1) // 2, scene.frame_end]:
                scene.frame_set(f)
                scene.render.filepath = str(folder / f"{f:04}.png")
                bpy.ops.render.render(write_still=True)
        else:
            scene.render.filepath = str(folder / "####")
            bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
