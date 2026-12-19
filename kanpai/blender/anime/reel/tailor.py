import sys, json, argparse
from pathlib import Path
import bpy

D = Path(__file__).resolve().parent
sys.path[:0] = [str(D), str(D.parent)]
import paint
from dynamics3d import garments

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("cuts", nargs="+")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    for cut in args.cuts:
        bpy.ops.wm.open_mainfile(filepath=str(D.parent / "shots" / f"{cut}.blend"), load_ui=False)
        report = garments(bpy.context.scene, args.work / "solver.so")
        (args.work / f"{cut}-cloth.json").write_text(json.dumps(report, indent=2))
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(args.work / f"{cut}.blend"), compress=True)
