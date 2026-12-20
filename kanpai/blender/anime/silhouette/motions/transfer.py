"""Apply the UAL Drink trajectories to Lead's rig before skin, cloth and hand solve."""

from math import exp
from pathlib import Path
import subprocess, sys, json, tempfile
import bpy
from mathutils import Matrix, Vector
import numpy as np

D = Path(__file__).resolve().parent
A = D.parents[1]
sys.path[:0] = [str(D), str(A / "physique")]
from sample import read
import perform, library, clearance
import toast_timing as acting
from exposure import render


def rot(angle, axis):
    return Matrix.Rotation(angle, 4, axis)


def elbow(a, b, guide, u, v):
    # Intersection of the two bone-length spheres. Choose the point in
    # the source elbow's half-plane, without stretching the sleeve.
    axis = b - a
    d = axis.length
    assert abs(u - v) < d < u + v, d
    axis.normalize()
    foot = (u * u - v * v + d * d) / (2 * d)
    pole = guide - a
    cross = pole - axis * pole.dot(axis)
    assert cross.length > 0.02
    return a + axis * foot + cross.normalized() * (u * u - foot * foot) ** 0.5


def retarget(s, rigs):
    (rig,) = rigs
    bones = rig.pose.bones
    s.frame_set(1)
    s["palm_dorsal_out"] = True
    variation = s.get("acting_pass", False)
    if variation:
        times, keys = acting.timing(s.frame_end)
    else:
        times = keys = np.linspace(0, 3, s.frame_end)
    _, src = read("drink", keys)
    paths = {k: v[:, :3, 3] - v[0, :3, 3] for k, v in src.items()}
    # Reuse the target's resting head mount and neutral armature axes.
    basis = rot(np.pi / 2, "X")
    root0 = bones["Spine"].matrix @ basis.inverted()
    head0 = root0.inverted() @ bones["Head"].matrix
    tracks = {}
    centers = []

    def set_pose(key, m):
        bone = bones[key]
        options = {}
        if bone.parent:
            options.update(
                parent_matrix=poses[bone.parent.name], parent_matrix_local=bone.parent.bone.matrix_local
            )
        poses[key] = m
        rel = bone.bone.convert_local_to_pose(m, bone.bone.matrix_local, invert=True, **options)
        tracks.setdefault(key, []).append(rel)

    for i, t in enumerate(times):

        def delta(k, weights=(1, 1, 1)):
            return Vector(paths[k][i] * weights)

        def at(m, xyz):
            m = m.copy()
            m.translation = xyz
            return m

        poses = {}
        h = delta("hand_r")
        lift = h.z / 0.735
        hip = delta("pelvis")
        chest = delta("spine_03")
        turn = (delta("upperarm_r").y - delta("upperarm_l").y) / 0.36
        root = (
            rot(-0.07 - 0.35 * turn, "Z") @ rot(0.02 - 1.45 * chest.y, "X") @ rot(0.022 + chest.x, "Y")
        )
        root.translation = Vector((0.015, 0, 0.933)) + hip
        nod = exp(-(((t - 0.85) / 0.19) ** 2)) - 0.47 * exp(-(((t - 1.21) / 0.28) ** 2))
        mount = head0 @ rot(0.126 * lift - 0.085 * nod, "X") @ rot(0.16 + 0.19 * lift, "Y")
        turn_offset = 0
        if variation:
            root, mount, turn_offset = acting.posture(t, root, mount)
        set_pose("Spine", root @ basis)
        set_pose("Head", root @ mount)
        for side, suffix, sign in [("R", "r", -1), ("L", "l", 1)]:
            right = side == "R"
            shoulder = Vector((sign * 0.184, -0.014, 0.40)) + delta(
                "upperarm_" + suffix, (0.55, 0.28, 0.57)
            )
            arm = delta("lowerarm_" + suffix)
            if right:
                # The hand control sits at the mug handle. Constrain depth
                # and keep the glass upright, short of the actor's face.
                shoulder += Vector((0, -0.046, 0.054)) * lift
                wrist = Vector((-0.142, -0.304, 0.193)) + delta("hand_r", (0.43, 0.25, 0.57))
                wrist.y -= 0.085 * lift
                pole = Vector((-0.24, -0.072, 0.108)) + delta("lowerarm_r", (0.66, 1.03, 0.65))
                upper, fore = 0.31, 0.285
            else:
                wrist = Vector((0.271, -0.097, -0.142)) + delta("hand_l", (0.61, 0.55, 0.75))
                pole = Vector((0.26, 0.021, 0.12)) + arm * 0.66
                if variation:
                    wrist += acting.counter(t)
                    pole += acting.counter(t - 0.12) * 0.65
                upper, fore = 0.306, 0.267
            mid = elbow(shoulder, wrist, pole, upper, fore)
            for name, q in [("ClavicleTip", shoulder), ("Elbow", mid)]:
                set_pose(name + "." + side, root @ at(basis, q))
            if right:
                grip = rot(-0.965 + 0.166 * lift + 0.25 * h.x + turn_offset, "Z") @ basis
                set_pose("Hand.R", at(grip, root @ wrist))
            else:
                y = (wrist - mid).normalized()
                x = y.cross(Vector((1, -0.35, 0))).normalized()
                palm = Matrix([x, y, x.cross(y)]).transposed().to_4x4()
                set_pose("Hand.L", root @ at(basis, wrist))
                set_pose("Palm.L", root @ at(palm, wrist))
        centers.append((poses["Spine"].translation.x, poses["Hand.R"].translation.z))
    hip_x, hand_z = np.array(centers).T
    level = (hand_z - hand_z.min()) / np.ptp(hand_z)
    begin, end = [np.where(level > u)[0][-1] for u in (0.9, 0.1)]
    print(
        "RETURN",
        round(times[end] - times[begin], 3),
        "s",
        "HIP RANGE",
        round(np.ptp(hip_x) * 100, 2),
        "cm",
        flush=True,
    )
    for key, track in tracks.items():
        bone = bones[key]
        for fc in list(rig.animation_data.action.fcurves):
            if fc.data_path.startswith(bone.path_from_id() + "."):
                rig.animation_data.action.fcurves.remove(fc)
        prev = None
        bone.rotation_mode = "QUATERNION"
        for f, mat in enumerate(track, 1):
            tr, q, _ = mat.decompose()
            if prev and q.dot(prev) < 0:
                q.negate()
            prev = q
            bone.location = tr
            bone.rotation_quaternion = q
            bone.keyframe_insert("location", frame=f)
            bone.keyframe_insert("rotation_quaternion", frame=f)
    s.frame_set(1)


def expression(ctrl, scene):
    ctrl.animation_data_clear()
    for f, t in enumerate(np.linspace(0, 3, scene.frame_end), 1):
        smile = exp(-(((t - 1.36) / 0.97) ** 4))
        cue = exp(-(((t - 0.69) / 0.16) ** 2))
        blink = exp(-(((t - 0.245) / 0.051) ** 2)) + exp(-(((t - 2.388) / 0.058) ** 2))
        gaze = exp(-(((t - 0.19) / 0.23) ** 2)) + exp(-(((t - 2.54) / 0.27) ** 2))
        values = dict(
            jaw=0.018 + 0.15 * smile + 0.22 * cue,
            blink=blink,
            look_up=0.085 - 0.49 * gaze,
            look_x=0.08 - 0.41 * gaze,
            brows=0.032 + 0.29 * cue + 0.115 * smile,
            wide=0.28 * smile,
            round=0.0,
            smile=0.18 + 0.47 * smile,
        )
        if scene.get("acting_pass"):
            values = acting.expression(t * acting.DURATION / 3)
        for k, v in values.items():
            ctrl[k] = float(v)
            ctrl.keyframe_insert('["' + k + '"]', frame=f)


def main(work, mode, variation=False):
    work.mkdir(exist_ok=True, parents=True)
    bpy.ops.wm.open_mainfile(filepath=str(A / "atelier/shots/28d.blend"), load_ui=False)
    s = bpy.context.scene
    s["silhouette_fit"] = True
    if variation:
        s["acting_pass"] = True
    cast, _ = perform.build(s, ["Lead"], motion=retarget)
    expression(cast["Lead"], s)
    library.save(s, work, "Lead", write=False)
    s.camera.data.ortho_scale = 2.09
    root = s.objects["Lead.Spine"].matrix_world
    point = root @ Vector((-0.022, 0, -0.006))
    s.camera.location = point + root.to_quaternion() @ Vector((1.34, -3, 0.265))
    s.camera.rotation_euler = (point - s.camera.location).to_track_quat("-Z", "Y").to_euler()
    s.render.resolution_x = 512
    s.render.resolution_y = 664
    s.render.resolution_percentage = 100
    s.cycles.samples = 6 if variation else 4
    s.render.fps = 30
    count = round(30 * acting.DURATION) if variation else 90
    s.render.fps_base = count / s.frame_end
    frames = [1, 18, 35, 66, 123, 162] if mode == "test" else range(1, s.frame_end + 1)
    report = clearance.check(s, cast, frames)
    (work / "contacts.json").write_text(json.dumps(report))
    if mode == "test":
        for f in frames:
            s.frame_set(f)
            render(s, work / f"pose{f:03d}.png")
        return
    assert not any(sum(values.values()) for hand in report["Lead"].values() for values in hand.values())
    if mode == "save":
        bpy.context.preferences.filepaths.save_version = 0
        s.frame_set(1)
        bpy.ops.wm.save_as_mainfile(
            filepath=str(work / ("Performance.blend" if variation else "Toast.blend")), compress=True
        )
        return
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(count):
            s.frame_set(1 + round(i * (s.frame_end - 1) / count))
            render(s, Path(tmp) / f"{i:03d}.png")
            print("RENDERED", i, flush=True)
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-framerate",
                "30",
                "-i",
                tmp + "/%03d.png",
                "-c:v",
                "libx264",
                "-threads",
                "2",
                "-pix_fmt",
                "yuv420p",
                "-crf",
                "16",
                "-movflags",
                "+faststart",
                str(D / ("performance.mp4" if variation else "toast.mp4")),
            ],
            check=True,
        )


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :]
    variation = "acting" in args
    if variation:
        args.remove("acting")
    main(Path(args[0]).resolve(), args[1] if len(args) > 1 else "film", variation)
