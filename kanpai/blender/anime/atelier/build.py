"""Apply the design sheets to the previous animated stages."""

import bpy, sys, json
from pathlib import Path

D = Path(__file__).resolve().parent
sys.path[:0] = [
    str(D),
    *(str(D.parent / q) for q in ("native", "cycles", "hero", "ensemble", "reel")),
    str(D.parent),
]
import articulation


def build(cut):
    bpy.ops.wm.open_mainfile(
        filepath=str(D.parent / "native" / "shots" / f"{cut}.blend"), load_ui=False
    )
    s = bpy.context.scene
    s.frame_set(1)
    stats = articulation.build(s)
    print("RIG", cut, stats["Rig.Lead.L"], flush=True)
    if "--rig" in sys.argv:
        for k in [".L", ".R"]:
            r = s.objects["Rig.Lead"]
            for f in (1, 35, s.frame_end):
                s.frame_set(f)
                print(
                    "CHECK",
                    k,
                    f,
                    (r.pose.bones["Hand" + k].head - r.pose.bones["Palm" + k].head).length,
                    (r.pose.bones["Cervical"].tail - r.pose.bones["Head"].head).length,
                    len(r.data.bones),
                    flush=True,
                )
        return
    import likeness, sets

    likeness.apply(s)
    sets.apply(s)
    s.frame_set(1)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(D / "shots" / f"{cut}.blend"), compress=True)
    (D / f"{cut}-wrists.json").write_text(json.dumps(stats, indent=2) + "\n")


if __name__ == "__main__":
    for cut in sys.argv[sys.argv.index("--") + 1 :]:
        if not cut.startswith("--"):
            build(cut)
