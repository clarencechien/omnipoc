"""One render per final exposure. Master and detail share a single 3D stage."""

from pathlib import Path
import sys, argparse

D = Path(__file__).resolve().parent
sys.path[:0] = [str(D), str(D.parent), str(D.parent / "ensemble")]
import bpy
from paint import Film, gl
from beats import TAKES, BOUNDS, timing


def schedule(cut):
    a, b = BOUNDS[cut]
    offset, count = timing(cut)
    return [
        (
            1 + round(i * TAKES[cut][2] / (b - a)),
            "Detail" if offset <= i < offset + count else "Master",
        )
        for i in range(b - a)
    ]


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("cuts", nargs="+", choices=TAKES)
    p.add_argument("--frames", nargs="+", type=int)
    p.add_argument("--width", type=int, default=1280)
    p.add_argument("--ss", type=float, default=1.12)
    p.add_argument("--out", default="frames")
    p.add_argument("--force", action="store_true")
    p.add_argument("--master", action="store_true")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.width % 32 or args.width < 128 or not 1 <= args.ss <= 4:
        p.error("Use a width divisible by 32 and ss in [1,4].")
    if args.master and args.out == "frames":
        args.out = "master"
    ctx = gl.create_standalone_context(backend="egl")
    for cut in args.cuts:
        folder = args.work / args.out / cut
        folder.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.open_mainfile(filepath=str(args.work / "shots" / f"{cut}.blend"), load_ui=False)
        sc = bpy.context.scene
        film = Film(ctx, sc, args.width, args.ss)
        order = schedule(cut)
        for j in args.frames or range(1, len(order) + 1):
            if j < 1 or j > len(order):
                p.error(f"Frame {j} outside the edit for {cut}")
            src, angle = order[j - 1]
            sc.camera = sc.objects["Master" if args.master else angle]
            dest = folder / f"{j:04}.png"
            if args.force or not dest.exists():
                temp = folder / "temp"
                temp.mkdir(exist_ok=True)
                film.draw(src, temp)
                (temp / f"{src:04}.png").replace(dest)
        del film
