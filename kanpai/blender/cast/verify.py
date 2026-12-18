"""Evaluate the saved rigs, mug contacts and planted feet without rendering."""

from pathlib import Path
import sys
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "full"))
from timeline import cuts

# Expected rig count and number of drinks attached to hands.
COUNTS = {"11": (6, 5), "19": (5, 0), "28d": (6, 6), "30b": (1, 0)}


def check(folder, cut):
    name = cut["cut"]
    bpy.ops.wm.open_mainfile(filepath=str(folder / f"{name}.blend"), load_ui=False)
    s = bpy.context.scene
    assert s.name == name and s.camera and not bpy.data.libraries
    assert (s.frame_start, s.frame_end, s.render.fps) == (1, cut["frames"], 25)
    rigs = [o for o in s.objects if o.type == "ARMATURE"]
    mugs = [o for o in s.objects if o.name.startswith("Mug")]
    assert (len(rigs), len(mugs)) == COUNTS[name]
    spans = []
    for rig in rigs:
        bones = rig.pose.bones
        shoulders = "Clavicle.L" in bones
        assert len(bones) == (22 if shoulders else 18) and rig.animation_data.action
        links = [
            (b, bones[c.subtarget]) for b in bones for c in b.constraints if c.type == "STRETCH_TO"
        ]
        assert len(links) == (10 if shoulders else 8)
        spans.extend(links)
    lead = s.objects["Rig.Lead"]
    issues = {}
    planted = {}
    contacts = 0
    max_slide = 0

    def flag(label):
        issues.setdefault(label, []).append(f)

    for f in range(1, s.frame_end + 1):
        s.frame_set(f)
        head = lead.matrix_world @ lead.pose.bones["Head"].head
        pos = world_to_camera_view(s, s.camera, head)
        if not (0 < pos.x < 1 and 0 < pos.y < 1 and pos.z > 0):
            flag("Lead out of frame")
        for bone, target in spans:
            if not (bone.tail - target.head).length < 0.0001:
                flag("disconnected " + bone.name)
        for rig in rigs:
            controls = rig.pose.bones
            inv = controls["Spine"].matrix.inverted()
            if (inv @ controls["Hand.L"].head).x < (inv @ controls["Hand.R"].head).x:
                flag("crossed hands " + rig.name)
        for mug in mugs:
            if (mug.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized().z < 0.997:
                flag("tilted mug")
        if name == "11" and f == s.frame_end // 2:
            centers = [m.matrix_world @ Vector((0, 0, 0.084)) for m in mugs]
            gaps = [min((p - q).length for q in centers if q is not p) - 0.128 for p in centers]
            print("Rim gaps (mm)", [round(1000 * g, 2) for g in gaps])
            if any(abs(g) > 0.008 for g in gaps):
                flag("missed clink")
        if name == "30b":
            for side in ("Foot.L", "Foot.R"):
                point = lead.matrix_world @ lead.pose.bones[side].head
                if abs(point.z - 0.09) < 1e-5:
                    if side in planted:
                        contacts += 1
                        max_slide = max(max_slide, (point - planted[side]).length)
                    planted[side] = point
                else:
                    planted.pop(side, None)
    if name == "30b":
        print("Planted frame pairs", contacts, "worst slide (mm)", round(max_slide * 1000, 4))
        assert contacts >= 130 and max_slide < 0.001
    print(
        "QA",
        name,
        s.frame_end,
        "frames",
        len(rigs),
        "rigs",
        {k: (min(v), max(v)) for k, v in issues.items()},
        flush=True,
    )
    return not issues


if __name__ == "__main__":
    folder = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    results = [check(folder, c) for c in cuts() if c["cut"] in COUNTS]
    if len(results) != len(COUNTS) or not all(results):
        raise RuntimeError("Check the QA lines above")
