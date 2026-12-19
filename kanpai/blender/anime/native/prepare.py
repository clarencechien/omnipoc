import sys, ctypes as C, json
from pathlib import Path
import bpy

D = Path(__file__).resolve().parent
sys.path[:0] = [
    str(D),
    *(str(D.parent / q) for q in ("cycles", "hero", "ensemble", "reel")),
    str(D.parent),
]
from groom720 import setup
from stagecraft import configure


def build(work, cut):
    bpy.ops.wm.open_mainfile(
        filepath=str(D.parent / "cycles" / "shots" / f"{cut}.blend"), load_ui=False
    )
    s = bpy.context.scene
    s.frame_set(1)
    configure(s, 1280, 3)
    s.objects["Detail"].data.dof.aperture_fstop = 5.2
    lib = C.CDLL(str(work / "contact.so"))
    info = setup(s, lib)
    print("HAIR", cut, info["Combed Lead"], flush=True)
    (work / (cut + "-groom.json")).write_text(json.dumps(info, indent=2))
    from character import perform

    perform(s, work)
    s.frame_set(1)
    bpy.context.preferences.filepaths.save_version = 0
    (work / "shots").mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(work / "shots" / f"{cut}.blend"), compress=True)
    print("BUILT", cut, flush=True)


if __name__ == "__main__":
    work, *cuts = sys.argv[sys.argv.index("--") + 1 :]
    for cut in cuts:
        build(Path(work).resolve(), cut)
