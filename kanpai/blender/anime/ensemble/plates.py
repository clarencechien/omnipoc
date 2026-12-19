"""Re-render the old close-up sets and supporting cast, with an opening for the new hero."""

import argparse, sys
import bpy
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from beats import ROOT, TAKES, source_frames
from paint import Film, gl
from faces import single
from PIL import Image, ImageFilter


def plates(cut, ctx, out, width):
    first, last, _ = TAKES[cut]
    bpy.ops.wm.open_mainfile(filepath=str(ROOT.parent / "shots" / (cut + ".blend")), load_ui=False)
    scene = bpy.context.scene
    single(scene, first, last)
    for ob in scene.objects["Lead"].children_recursive:
        if ob.type == "MESH":
            ob.hide_render = True
    if cut in ("11", "28d"):
        if cut == "28d":
            scene.objects["Wool.004"].hide_render = False
        for joint in ("Lead.Hand.R", "Lead.Cuff.R", "Lead.Elbow.R"):
            for ob in scene.objects[joint].children_recursive:
                if ob.type == "MESH" and not ob.get("preview_only"):
                    ob.hide_render = False
    temp = out / cut
    temp.mkdir(parents=True, exist_ok=True)
    film = Film(ctx, scene, width, 1.08)
    frames = source_frames(cut)
    h = width * 9 // 16
    rows = (len(frames) + 5) // 6
    atlas = Image.new("RGB", (width * 6, h * rows))
    for j, f in enumerate(frames):
        path = temp / f"{f:04}.png"
        if not path.exists():
            film.draw(f, temp)
        with Image.open(path) as plate:
            tile = plate.filter(ImageFilter.GaussianBlur(width * 0.00165))
            atlas.paste(tile, (width * (j % 6), h * (rows - 1 - j // 6)))
    atlas.save(out / (cut + ".jpg"), quality=95, subsampling=0)
    del film


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--only", choices=TAKES, nargs="+", default=list(TAKES))
    p.add_argument("--width", type=int, default=960)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    ctx = gl.create_standalone_context(backend="egl")
    for cut in args.only:
        plates(cut, ctx, args.out, args.width)
