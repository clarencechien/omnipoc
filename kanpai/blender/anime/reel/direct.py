from pathlib import Path
import sys, json, argparse, bpy

D = Path(__file__).resolve().parent
sys.path[:0] = [str(D), str(D.parent)]
import paint, wardrobe
from faces import single
from cast3d import lead, TAKES


def assemble(work, cut, fast):
    bpy.ops.wm.open_mainfile(filepath=str(work / f"{cut}.blend"), load_ui=False)
    sc = bpy.context.scene
    report = {"Lead": lead(sc, work / "solver.so", fast)}
    if not fast:
        from company import colleagues

        report.update(colleagues(sc, work / "solver.so"))
    if cut == "30b" and not fast:
        from winter import adjust, test

        sc.objects["Salaryman"].location.z = 0.022
        wrap = adjust(sc)
        assert not test(sc, wrap)
    old = sc.camera
    single(sc, *TAKES[cut][:2])
    sc.camera.name = "Detail"
    sc.camera = old
    old.name = "Master"
    sc.frame_set(1)
    bpy.context.preferences.filepaths.save_version = 0
    folder = work / ("test" if fast else "shots")
    folder.mkdir(exist_ok=True)
    (folder / f"{cut}.json").write_text(json.dumps(report, indent=2))
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / f"{cut}.blend"), compress=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("cuts", nargs="+")
    p.add_argument("--test", action="store_true")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    for cut in args.cuts:
        assemble(args.work, cut, args.test)
