"""Place shot changes on the original Blender timeline and expose rig controls."""

from pathlib import Path
import sys
import bpy

D = Path(__file__).resolve().parent
sys.path[:0] = [str(D), str(D.parent / "ensemble")]
from fitting import finish
from lining import fit
from beats import BOUNDS, timing, TAKES


def cameras(s):
    a, b = BOUNDS[s.name]
    begin, count = timing(s.name)
    previous = None
    for i in range(b - a):
        cam = "Detail" if begin <= i < begin + count else "Master"
        if cam != previous:
            f = 1 + round(i * s.frame_end / (b - a))
            marker = s.timeline_markers.new(cam, frame=f)
            marker.camera = s.objects[cam]
            previous = cam
    for o in s.objects:
        if o.type == "ARMATURE":
            o.hide_viewport = False
            o.hide_set(False)
            o.show_in_front = True
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                view = area.spaces.active
                view.overlay.show_overlays = False
                view.region_3d.view_perspective = "CAMERA"
                view.shading.color_type = "MATERIAL"
    s.frame_set(1)
    s.camera = next(m.camera for m in s.timeline_markers if m.frame == 1 and m.camera)


if __name__ == "__main__":
    work = Path(sys.argv[sys.argv.index("--") + 1])
    bpy.context.preferences.filepaths.save_version = 0
    for cut in sys.argv[sys.argv.index("--") + 2 :] or TAKES:
        bpy.ops.wm.open_mainfile(
            filepath=str((work / "shots" / f"{cut}.blend").resolve()), load_ui=False
        )
        s = bpy.context.scene
        finish(s)
        fit(s)
        cameras(s)
        print(cut, [(m.camera.name, m.frame) for m in s.timeline_markers if m.camera], flush=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(D / "shots" / f"{cut}.blend"), compress=True)
