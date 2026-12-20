"""Render one layered shot, including evaluated contact checks."""

import sys, json, bpy
from pathlib import Path

D = Path(__file__).resolve().parent
A = D.parent
sys.path[:0] = [str(D), str(A / "mocap"), str(A / "physique")]
import perform, clearance

sys.path[:0] = [str(D), str(A / "mocap")]
import retarget, fabric, beauty

work, shot, *options = sys.argv[sys.argv.index("--") + 1 :]
work = Path(work).resolve()
work.mkdir(exist_ok=True, parents=True)
bpy.ops.wm.open_mainfile(filepath=str(A / "atelier/shots" / (shot + ".blend")), load_ui=False)
s = bpy.context.scene
s["silhouette_fit"] = True
s["human_capture"] = s["sewn"] = True


def save(key, value):
    (work / (shot + "-" + key + ".json")).write_text(json.dumps(value, indent=2) + "\n")


def motion(s, rigs):
    save("capture", retarget.layer(s, rigs))


names = [name for name in options if name in ("Bob", "Lead", "Junior", "Pony", "Senior", "Host")]
cast, stats = perform.build(s, ["Lead"] if "solo" in options else names or None, motion=motion)
beauty.polish(s, cast)
save("patterns", fabric.patterns)
save("rig", stats)
audit = clearance.check(s, cast, [1, 54] if "look" in options else range(1, s.frame_end + 1))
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
        if name in ("Bob", "Pony"):
            poses += ["tailor-1"]
        if shot == "28d" and name == "Lead":
            poses += ["turn-54", "R-64", "r-64", "L-64", "tailor-1"]
        if "look" in options:
            poses = ["whole-54", "tailor-1"]
        if "palm" not in options:
            study.draw(s, work, [name] + poses)
        if shot == "28d" and name == "Lead" and "look" not in options:
            # The camera looking into his palm would otherwise see his jacket.
            # Keep the animated, subdivided hand. Only isolate it in the studio.
            for obj in s.objects["Rig.Lead"].children_recursive:
                if obj.type in {"MESH", "CURVE"}:
                    obj.hide_render = obj.name != "Hand skin Lead.L"
            study.draw(s, work, [name, "l-64"])
