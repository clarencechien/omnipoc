"""Reopen the saved studio asset. Test actual posed skin, including subdivision."""

import json, sys
from pathlib import Path
import bpy
import bmesh
from mathutils.bvhtree import BVHTree

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parent / "sculpt"))
from exposure import render


def tree(ob, graph):
    ev = ob.evaluated_get(graph)
    bm = bmesh.new()
    bm.from_mesh(ev.data)
    bm.transform(ev.matrix_world)
    tree = BVHTree.FromBMesh(bm, epsilon=0)
    bm.free()
    return tree


def check(s, work):
    rig = s.objects["Rig.Lead"]
    assert not bpy.data.libraries
    assert [o for o in s.objects if o.type == "ARMATURE"] == [rig]
    written = {}
    mug = next(o for o in s.objects["Lead.Hand.R"].children if o.name.startswith("Mug"))
    handle = next(o for o in mug.children if o.name.startswith("Handle"))
    assert not handle.hide_render
    for side in [".R", ".L"]:
        arm = s.objects["Hand skin Lead" + side]
        assert not arm.hide_render
        assert any(m.type == "ARMATURE" and m.object == rig for m in arm.modifiers)
        for kind in ["Ray", "Index", "Middle", "Ring", "Little", "Thumb"]:
            for j in range(1, 5 if kind == "Ray" else 4):
                name = f"{kind}.{j}" + side
                assert name in arm.vertex_groups and name in rig.pose.bones
                assert not rig.data.bones[name].hide
                assert any(
                    f.data_path == rig.pose.bones[name].path_from_id("rotation_quaternion")
                    for f in rig.animation_data.action.fcurves
                )
    for f in [1, 32, 54, 64, 81, 120, s.frame_end]:
        s.frame_set(f)
        graph = bpy.context.evaluated_depsgraph_get()
        hand = tree(s.objects["Hand skin Lead.R"], graph)
        faces = len(hand.overlap(tree(handle, graph)))
        glass = sum(
            len(hand.overlap(tree(part, graph)))
            for part in mug.children_recursive
            if part.type == "MESH" and part != handle and not part.hide_render
        )
        written[f] = {"finger_handle_pairs": faces, "finger_glass_pairs": glass}
    print("Contact", written, flush=True)
    (work / "studio.json").write_text(json.dumps(written, indent=2) + "\n")
    s.frame_set(54)
    s.render.resolution_percentage = 65
    s.cycles.samples = 6
    render(s, work / "studio.png")


if __name__ == "__main__":
    check(bpy.context.scene, Path(sys.argv[-1]))
