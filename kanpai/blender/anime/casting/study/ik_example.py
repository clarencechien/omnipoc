"""Test one shoulder-relative reach on Rigify or a Kanpai posing rig.

Run as a background Blender script with -- OUTPUT.blend [--pose Bob.blend].
No add-on preferences are saved. The movie does not use this example.
"""

from pathlib import Path
import argparse
import sys

import bpy
from mathutils import Vector


def basic_human():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if "rigify" not in bpy.context.preferences.addons:
        bpy.ops.preferences.addon_enable(module="rigify")
    bpy.ops.object.armature_basic_human_metarig_add()
    meta = bpy.context.object
    bpy.ops.pose.rigify_generate()
    rig = bpy.context.object
    assert rig is not meta
    meta.hide_set(True)
    settings = rig.pose.bones["upper_arm_parent.L"]
    settings["IK_FK"] = 0.0
    settings["IK_Stretch"] = 0.0
    # In Rigify 4.3 this property limits the distance to the target.
    # Both the pole and no-pole solvers still permit changes in bone
    # length. Disable that freedom on this arm for this exercise only.
    forearm = rig.pose.bones["MCH-forearm_ik.L"]
    solvers = [c for c in forearm.constraints if c.type == "IK"]
    if len(solvers) != 2:
        raise ValueError("Expected the two forearm IK constraints in Blender 4.3 Basic Human")
    for constraint in solvers:
        constraint.use_stretch = False
    rig.update_tag()
    return rig, ("hand_ik.L", "DEF-upper_arm.L", "DEF-forearm.L", "DEF-hand.L")


def posing(path):
    # Open the untouched output of rigs.py, never an animated export.
    bpy.ops.wm.open_mainfile(filepath=str(path), use_scripts=False)
    (rig,) = [o for o in bpy.context.scene.objects if o.type == "ARMATURE" and "Wrist_ik_L" in o]
    if rig.animation_data and rig.animation_data.action:
        raise ValueError("Choose an unanimated posing rig from rigs.py")
    rig["Wrist_ik_L"] = 1.0
    rig.update_tag()
    return rig, ("Reach Wrist.L", "Arm.L", "Forearm.L", "Wrist.L")


def animate(rig, names):
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, 51
    scene.render.fps, scene.render.fps_base = 25, 1
    scene.frame_set(1)
    control, upper, lower, hand = (rig.pose.bones[name] for name in names)
    shoulder, elbow, wrist = upper.head.copy(), lower.head.copy(), hand.head.copy()
    span = (elbow - shoulder).length + (wrist - elbow).length
    # Both armatures face -Y, with the character's left in +X.
    # The target is measured in arm lengths, in armature space.
    lifted = shoulder + Vector((0.41, -0.57, -0.42)) * span
    if (lifted - wrist).length < span * 0.2:
        raise ValueError("Rest and target too close for this test")
    pose = control.matrix.copy()
    for frame, amount, title in ((1, 0, "Rest"), (20, 1, "Reach"), (30, 1, "Hold"), (51, 0, "Return")):
        pose.translation = wrist.lerp(lifted, amount)
        local = rig.convert_space(pose_bone=control, matrix=pose, from_space="POSE", to_space="LOCAL")
        control.location = local.translation
        control.keyframe_insert("location", frame=frame, group=control.name)
        scene.timeline_markers.new(title, frame=frame)
    scene.frame_set(1)
    return wrist, lifted


def check(rig, names, wrist, lifted):
    scene = bpy.context.scene
    errors, lengths = [], []
    for frame in range(1, 52):
        scene.frame_set(frame)
        graph = bpy.context.evaluated_depsgraph_get()
        bones = rig.evaluated_get(graph).pose.bones
        goal, upper, lower, hand = (bones[name] for name in names)
        lengths.append(((lower.head - upper.head).length, (hand.head - lower.head).length))
        error = (hand.head - goal.head).length
        errors.append(1000 * error)
        if frame in (1, 20, 30, 51):
            wanted = wrist if frame in (1, 51) else lifted
            assert (goal.head - wanted).length < 0.00001, (frame, goal.head, wanted)
    scene.frame_set(1)
    drift = 1000 * max(abs(row[i] - lengths[0][i]) for row in lengths for i in (0, 1))
    print(
        "IK CHECK",
        rig.name,
        "51 frames, max wrist error (mm)",
        round(max(errors), 5),
        "max segment length change (mm)",
        round(drift, 6),
        flush=True,
    )
    assert max(errors) < 0.5, max(errors)
    assert drift < 0.05, drift


def main():
    if not bpy.app.background:
        raise RuntimeError("Use blender -b --factory-startup")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--pose", type=Path, help="Input from rigs.py. Omit to try Rigify Basic Human.")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    dest = args.output.resolve()
    if dest.suffix != ".blend" or dest.exists() or args.output.is_symlink():
        parser.error("Choose a new .blend file")
    if args.pose and not args.pose.is_file():
        parser.error("Missing --pose input")
    rig, names = posing(args.pose.resolve()) if args.pose else basic_human()
    label = rig.name
    wrist, lifted = animate(rig, names)
    check(rig, names, wrist, lifted)
    dest.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(dest), use_scripts=False)
    check(bpy.data.objects[label], names, wrist, lifted)


if __name__ == "__main__":
    main()
