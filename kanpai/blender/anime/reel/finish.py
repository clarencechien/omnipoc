"""Set lens trims and costume clearances in the portable stage files."""

from pathlib import Path
import bpy, sys

D = Path(__file__).resolve().parent
sys.path[:0] = [str(D), str(D.parent)]
import paint, wardrobe
from dynamics3d import family


def fit(sc):
    assert "fitted" not in sc
    sc.frame_set(1)
    cut = sc.name
    if cut == "30b":
        for o in sc.objects["Lead.Spine"].children:
            if family(o) == "Silk" and len(o.data.vertices) > 40:
                o.hide_render = True
                o.hide_set(True)
    else:
        sc.objects["Salaryman"].location.z = 0.035
        for o in sc.objects["Lead.Spine"].children:
            if family(o) == "Neck":
                o.scale.z *= 1.185
            if family(o) == "Silk":
                o.delta_location.z = 0.009
    detail = sc.objects["Detail"]
    detail.delta_location.z = 0.016 if cut == "30b" else 0.033
    for curve in detail.data.animation_data.action.fcurves:
        if curve.data_path == "lens":
            for point in curve.keyframe_points:
                for coord in (point.co, point.handle_left, point.handle_right):
                    coord.y *= 0.851 if cut == "30b" else 0.904
    sc["fitted"] = True
    sc["timing"] = "Original stage frames. Use shoot.py to sample the song and switch lenses."
    sc.frame_set(1)


if __name__ == "__main__":
    work = Path(sys.argv[sys.argv.index("--") + 1])
    (work / "final" / "shots").mkdir(parents=True, exist_ok=True)
    for cut in sys.argv[sys.argv.index("--") + 2 :]:
        bpy.ops.wm.open_mainfile(filepath=str(work / "shots" / f"{cut}.blend"), load_ui=False)
        fit(bpy.context.scene)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(
            filepath=str(work / "final" / "shots" / f"{cut}.blend"), compress=True
        )
