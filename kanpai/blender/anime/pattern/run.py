"""The new edition is built in memory on the existing editable stages."""

from pathlib import Path
import sys, json, argparse, ctypes as C, subprocess
import bpy

D = Path(__file__).resolve().parent
sys.path[:0] = [
    str(D),
    *(str(D.parent / p) for p in ("atelier", "native", "hero", "cycles", "ensemble", "reel")),
]
from settle import settle
import render

sys.path.insert(0, str(D))
from stagecraft import name
from sets import soft
import faces, sweeps, sewing, gestures

base = render.configure
expose = render.output


def setup(s, w, spp):
    base(s, w, spp)
    stats = {}
    lib = C.CDLL(str(work / "contact.so"))
    for r in [o for o in s.objects if o.type == "ARMATURE"]:
        who = r.name[4:]
        head = (
            s.objects["Salaryman"]
            if who == "Lead"
            else next(o for o in s.objects[who + ".Head"].children if name(o) == "Portrait")
        )
        ref = faces.fit(s, head, who)
        sweeps.style(s, head, who)
        sewing.fit(s, who)
        gestures.hands(s, r, who)
        stats[who] = dict(guide=ref)
    s.frame_set(1)
    bpy.context.view_layer.update()
    for who, row in stats.items():
        row["settle"] = settle(s.objects["Strands " + who], lib)
    if s.name in ("28d", "11"):
        soft((-0.64, 1.38, 2.23), (0, 0.15, 1.61), 109, (1, 0.58, 0.27), 0.74)
        soft((0.32, -1.48, 1.854), (0, 0.12, 1.52), 33, (1, 0.77, 0.52), 1.44)
    elif s.name == "19":
        soft((1.82, -0.64, 2.23), (0.84, -1.45, 1.16), 92, (1, 0.56, 0.253), 0.86)
    (work / (s.name + "-fit.json")).write_text(json.dumps(stats, indent=2) + "\n")
    print("FITTED", s.name, list(stats), flush=True)


def trial(s, dest, worker, tmp):
    expose(s, dest, worker, tmp)
    subprocess.run(
        ["convert", str(dest), "-quality", "96", str(dest.with_suffix(".jpg"))], check=True
    )
    dest.unlink()


def main():
    global work
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("cut")
    p.add_argument("--frames", nargs="+", type=int)
    p.add_argument("--spp", type=int, default=4)
    p.add_argument("--audit", action="store_true")
    p.add_argument("--export", type=Path)
    p.add_argument("--studio", action="store_true")
    p.add_argument("--film", action="store_true")
    p.add_argument("--folder", default="stills")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    work = args.work.resolve()
    render.configure = setup
    if args.export or args.audit:
        bpy.ops.wm.open_mainfile(
            filepath=str(work / "shots" / (args.cut + ".blend")), load_ui=False
        )
        s = bpy.context.scene
        s.frame_set(1)
        setup(s, 1280, 16)
        if args.audit:
            import rig_check, jaw

            report = rig_check.inspect(s, weighted_digits=True, output=work)
            report["lead_jaw_contacts"] = jaw.audit(s)
            (work / (s.name + "-audit.json")).write_text(json.dumps(report, indent=2) + "\n")
            assert max(report["max_gap_mm"].values()) < 0.05
    if args.export:
        s.frame_set(1)
        args.export.mkdir(parents=True, exist_ok=True)
        dest = (args.export / f"{args.cut}.blend").resolve()
        if dest.parent == (work / "shots").resolve():
            raise ValueError("Choose a separate output directory")
        bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)
    elif args.film:
        import film

        film.movie(work, args.cut)
    elif args.studio:
        import headshots

        assert args.cut == "28d"
        render.output = lambda s, dest, worker, tmp: headshots.photograph(
            s, dest.parent, worker, tmp, trial
        )
        render.expose(
            argparse.Namespace(work=work, out=work / args.folder, frames=[2], samples=args.spp),
            args.cut,
        )
    elif not args.audit:
        render.output = trial
        render.expose(
            argparse.Namespace(
                work=work, out=work / args.folder, frames=args.frames or [1], samples=args.spp
            ),
            args.cut,
        )


if __name__ == "__main__":
    main()
