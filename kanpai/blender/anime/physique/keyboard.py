"""Re-seat the two typing hands on their own keyboard, then refit the elbows."""

from mathutils import Vector
import numpy as np
from rigging import circle

TYPISTS = ("Lead", "Senior", "Junior")


def position(scene, rigs):
    specs = {}
    scene.frame_set(1)
    laptops = [o for o in scene.objects if o.name.startswith("Laptop")]
    for rig in rigs:
        if rig.name[4:] not in TYPISTS:
            continue
        hands = rig.pose.bones
        mid = rig.matrix_world @ ((hands["Hand.R"].head + hands["Hand.L"].head) * 0.5)
        laptop = min(laptops, key=lambda o: (mid - o.matrix_world.translation).length)
        local = laptop.matrix_world.inverted() @ rig.matrix_world
        for side in [".R", ".L"]:
            specs[rig, side] = (local, [])
    if not specs:
        return
    frames = range(1, scene.frame_end + 1)
    for f in frames:
        scene.frame_set(f)
        for (r, side), (local, poses) in specs.items():
            poses.append(
                [tuple(local @ r.pose.bones[b + side].head) for b in ["Sleeve", "Cuff", "Hand"]]
            )
    moves = {}
    for (r, side), (local, poses) in specs.items():
        seq = np.array(poses)
        old = seq[:, 2].copy()
        sign = np.sign(old[:, 0].mean())
        seq[:, 2, 0] = sign * 0.101 + (old[:, 0] - old[:, 0].mean()).clip(-0.009, 0.009) * 0.61
        seq[:, 2, 1] = -0.084 + (old[:, 1] - old[:, 1].mean()) * 0.7
        seq[:, 2, 2] = 0.092 + (old[:, 2] - old[:, 2].mean()) * 0.45
        elbow = circle(seq, 0.305, 0.282, int(sign), 0.095)
        moves[r, side] = (local.inverted(), seq[:, 2], elbow)
    for f in frames:
        scene.frame_set(f)
        for (r, side), (inverse, q, elbow) in moves.items():
            for k, point in [("Hand", q[f - 1]), ("Elbow", elbow[f - 1])]:
                b = r.pose.bones[k + side]
                m = b.matrix.copy()
                m.translation = inverse @ Vector(point)
                b.location = r.convert_space(
                    pose_bone=b, matrix=m, from_space="POSE", to_space="LOCAL"
                ).translation
                b.keyframe_insert("location", frame=f)
    scene.frame_set(1)
