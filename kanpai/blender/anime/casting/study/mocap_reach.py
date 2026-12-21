"""Drive the two left-arm IK rigs with an extract from CMU 22_13.

Run in Blender 4.3.2 with -- OUTPUT.blend [--pose Bob.blend]. This is a
shoulder-relative demonstration, separate from the movie's contact pass.
"""

import argparse
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
from ik_example import basic_human, posing

FPS = 25
FRAMES = 46
TRACKS = D.parents[1] / "mocap" / "centres.npz"


def direction(v):
    if v.length < 1e-5:
        raise ValueError("No stable bending plane. Choose a frame with the elbow slightly bent.")
    return v.normalized()


def bend(shoulder, elbow, wrist):
    """Elbow direction perpendicular to the line between shoulder and wrist."""
    axis = direction(wrist - shoulder)
    v = elbow - shoulder
    return direction(v - axis * v.dot(axis))


def read_clip():
    # centres.npz has the BVH's T-pose removed. Both characters face -Y.
    with np.load(TRACKS, allow_pickle=False) as db:
        tracks = [db["22_13_Left" + name] for name in ("Arm", "ForeArm", "Hand")]
    for f in range(FRAMES):
        i, remainder = divmod(f * 120, FPS)
        yield tuple(Vector(t[i]).lerp(Vector(t[i + 1]), remainder / FPS) for t in tracks)


def hand_basis(shoulder, elbow, wrist):
    """A frame on the forearm. These tracks contain no captured palm roll."""
    y = direction(wrist - elbow)
    x = direction((elbow - shoulder).cross(y))
    return Matrix((x, y, x.cross(y))).transposed()


def plan(rig, names):
    target, arm, forearm, hand = (rig.pose.bones[n] for n in names)
    s, e, w = arm.head.copy(), forearm.head.copy(), hand.head.copy()
    upper, lower = (e - s).length, (w - e).length
    span = upper + lower
    offset = hand_basis(s, e, w).transposed() @ target.matrix.to_3x3()
    for shoulder, elbow, wrist in read_clip():
        length = (elbow - shoulder).length + (wrist - elbow).length
        delta = (wrist - shoulder) * (span / length)
        axis = direction(delta)
        pole = bend(shoulder, elbow, wrist)
        # Adapt elbow height to the actor's upper-arm / forearm ratio.
        d = delta.length
        if not abs(upper - lower) < d < span:
            raise ValueError("Unreachable wrist. Move the shoulder or adjust the target.")
        x = (upper**2 - lower**2 + d**2) / (2 * d)
        joint = s + x * axis + math.sqrt(max(0, upper**2 - x**2)) * pole
        goal = s + delta
        rotation = hand_basis(s, joint, goal) @ offset
        yield goal, joint + pole * (span * 0.55), rotation, joint


def animate(rig, names, pole_name, poses):
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, FRAMES
    scene.render.fps, scene.render.fps_base = FPS, 1
    scene["motion_source"] = (
        "CMU 22_13 • mocap.cs.cmu.edu • NSF EIA-0196217 • left arm • samples 0–216 at 120 Hz"
    )
    peak = 1 + max(range(FRAMES), key=lambda f: poses[f][0].z)
    for f, title in [(1, "Lift"), (peak, "High wrist"), (FRAMES, "Lower")]:
        scene.timeline_markers.new(title, frame=f)
    target = rig.pose.bones[names[0]]
    target.rotation_mode = "QUATERNION"
    pole = rig.pose.bones[pole_name]
    previous = None
    for f, (wrist, hint, rotation, _) in enumerate(poses, 1):
        for bone, point in ((target, wrist), (pole, hint)):
            pose = rotation.to_4x4() if bone == target else bone.matrix.copy()
            pose.translation = point
            local = rig.convert_space(pose_bone=bone, matrix=pose, from_space="POSE", to_space="LOCAL")
            bone.location = local.translation
            bone.keyframe_insert("location", frame=f, group=bone.name)
            if bone == target:
                q = local.to_quaternion()
                if previous is not None and q.dot(previous) < 0:
                    q.negate()
                bone.rotation_quaternion = q
                bone.keyframe_insert("rotation_quaternion", frame=f, group=bone.name)
                previous = q
    for curve in rig.animation_data.action.fcurves:
        for key in curve.keyframe_points:
            key.interpolation = "LINEAR"
    print("CMU high wrist at", peak, flush=True)


def check(rig, names, poses):
    scene = bpy.context.scene
    lengths, wrist_mm, elbow_mm, planes, observed = [], [], [], [], []
    for f, (point, _, rotation, wanted) in enumerate(poses, 1):
        scene.frame_set(f)
        bones = rig.evaluated_get(bpy.context.evaluated_depsgraph_get()).pose.bones
        target, arm, forearm, hand = (bones[n] for n in names)
        s, e, w = arm.head, forearm.head, hand.head
        lengths.append(((e - s).length, (w - e).length))
        observed.append([list(e - s), list(w - s)])
        assert (target.head - point).length < 1e-5
        for i in (0, 1, 2):
            assert (hand.matrix.col[i].xyz.normalized() - rotation.col[i].normalized()).length < 0.001
        wrist_mm.append(1000 * (w - point).length)
        elbow_mm.append(1000 * (e - wanted).length)
        a, b = bend(s, e, w), bend(s, wanted, point)
        planes.append(math.degrees(math.atan2(a.cross(b).length, a.dot(b))))
    scene.frame_set(1)
    drift = 1000 * max(abs(row[i] - lengths[0][i]) for row in lengths for i in (0, 1))
    print(
        "CMU CHECK",
        rig.name,
        len(poses),
        "wrist mm",
        round(max(wrist_mm), 6),
        "elbow mm",
        round(max(elbow_mm), 6),
        "pole degrees",
        round(max(planes), 5),
        "segment drift mm",
        round(drift, 6),
        flush=True,
    )
    assert max(wrist_mm) < 0.5 and drift < 0.05
    assert max(planes) < 1.0 and max(elbow_mm) < 4.0
    return observed


def new_rig():
    rig, names = basic_human()
    cfg = rig.pose.bones["upper_arm_parent.L"]
    # Expose the pole and make its position independent of the moving hand.
    cfg["pole_vector"] = True
    cfg["pole_parent"] = 0
    rig.update_tag()
    return rig, names, "upper_arm_ik_target.L"


def main():
    if not bpy.app.background:
        raise RuntimeError("Use blender -b --factory-startup")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--pose", type=Path, help="Unanimated .blend from rigs.py")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    dest = args.output.resolve()
    if dest.suffix != ".blend" or dest.exists() or args.output.is_symlink():
        parser.error("Choose a new .blend file")
    if args.pose:
        if not args.pose.is_file():
            parser.error("Missing --pose input")
        rig, names = posing(args.pose.resolve())
        pole = "Pole Forearm.L"
    else:
        rig, names, pole = new_rig()
    bpy.context.scene.frame_set(1)
    label = rig.name
    poses = list(plan(rig, names))
    animate(rig, names, pole, poses)
    check(rig, names, poses)
    dest.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(dest), use_scripts=False)
    check(bpy.data.objects[label], names, poses)


if __name__ == "__main__":
    main()
