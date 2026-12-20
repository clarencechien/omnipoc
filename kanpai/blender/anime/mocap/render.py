"""Render one layered shot, including evaluated contact checks."""

import sys, json, bpy
from pathlib import Path

D = Path(__file__).resolve().parent
A = D.parent
sys.path[:0] = [str(D), str(A / "physique")]
import perform, clearance

sys.path.insert(0, str(D))
import retarget

work, shot, *options = sys.argv[sys.argv.index("--") + 1 :]
work = Path(work).resolve()
work.mkdir(exist_ok=True, parents=True)
bpy.ops.wm.open_mainfile(filepath=str(A / "atelier/shots" / (shot + ".blend")), load_ui=False)
s = bpy.context.scene
s["silhouette_fit"] = True
s["human_capture"] = True


def save(key, value):
    (work / (shot + "-" + key + ".json")).write_text(json.dumps(value, indent=2) + "\n")


def motion(s, rigs):
    save("capture", retarget.layer(s, rigs))


cast, stats = perform.build(s, ["Lead"] if "solo" in options else None, motion=motion)
save("rig", stats)
audit = clearance.check(s, cast, range(1, s.frame_end + 1))
save("contacts", audit)
if "actor" in options:
    import library

    assert shot == "28d" and "solo" in options
    library.save(s, work, "Lead")
elif "export" in options:
    perform.prev.export(s, work, shot)
elif "test" not in options:
    perform.prev.expose(s, cast, work, [int(o) for o in options if o.isdigit()])
if "gallery" in options:
    import study

    s.use_nodes = False
    s.render.resolution_percentage = 100
    s.render.use_sequencer = False
    initial = {obj: obj.hide_render for obj in s.objects}
    for name in (cast if shot == "28d" else ["Lead"]):
        for o in s.objects:
            o.hide_render = initial.get(o, True)
        poses = ["whole-1", "whole-54"] if shot == "28d" else ["keys-59"]
        if shot == "28d" and name == "Lead":
            poses += ["turn-54", "R-64", "r-64", "tailor-1"]
        study.draw(s, work, [name] + poses)
