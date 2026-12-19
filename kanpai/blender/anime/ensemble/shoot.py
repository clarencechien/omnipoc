"""Build each shot, save an editable self-contained scene and shoot in Cycles."""

import argparse, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT.parent / "hero")]
from performance import animate, pack_track, save_take
from build import make, studio, output
from anatomy import Pose
from hair import groom
from beauty import refine
from beats import TAKES, timing, audio_filter
from stage import pose, backing, light, staging, winter
import bpy


def shoot(cut, args):
    offset, count = timing(cut)
    if args.input:
        bpy.ops.wm.open_mainfile(
            filepath=str((args.input / (cut + ".blend")).resolve()), load_ui=False
        )
        sc = bpy.context.scene
    else:
        sc, root, h, mats = make(Pose(smile=0, brow=0, skew=0, up=0))
        groom(h, mats)
        studio(sc, args)
        animate(sc, h, lambda f: pose(cut, f), cut, count, offset)
        refine(sc)
        staging(sc, cut)
        if cut == "30b":
            winter(sc)
        light(sc, cut)
        backing(sc, cut, args.plates / (cut + ".jpg"))
        sc.name = cut
        if not args.test:
            from drape import simulate

            simulate(sc, cut)
        if args.audio:
            pack_track(sc, args.audio, audio_filter(cut))
        if args.save:
            args.save.mkdir(parents=True, exist_ok=True)
            save_take(sc, args.save / (cut + ".blend"), (1600, 900))
    if not args.out:
        return
    dest = args.out / cut
    dest.mkdir(parents=True, exist_ok=True)
    if sc.sequence_editor:
        track = sc.sequence_editor.sequences["Toast"].sound
        (dest / "mix.wav").write_bytes(track.packed_file.data)
    sc.render.resolution_x = args.width
    sc.render.resolution_y = args.width * 9 // 16
    sc.cycles.samples = args.samples
    for f in args.frames or range(1, count + 1):
        assert 1 <= f <= count
        sc.frame_set(f)
        params = argparse.Namespace(out=dest / f"{f:04}.png", oidn=args.oidn)
        if not params.out.is_file() or args.force:
            output(sc, params)
            print("Take", cut, f, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--plates", type=Path)
    p.add_argument("--out", type=Path)
    p.add_argument("--input", type=Path)
    p.add_argument("--save", type=Path)
    p.add_argument("--audio", type=Path)
    p.add_argument("--frames", type=int, nargs="+")
    p.add_argument("--only", choices=TAKES, nargs="+", default=list(TAKES))
    p.add_argument("--samples", type=int, default=6)
    p.add_argument("--width", type=int, default=800)
    p.add_argument("--oidn", action="store_true")
    p.add_argument("--test", action="store_true")
    p.add_argument("--force", action="store_true")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    for cut in args.only:
        shoot(cut, args)
