"""Validate the actual written files by sampling the Blender BVH importer."""

import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from io_anim_bvh import import_bvh
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from apply_take import load, source_digest
from motion_guide import B, CAST, source
from joints import T, length, point


def inspect(work, folder, shot, who):
    take = load(source(work, shot, who), work)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.fps = 25
    s.frame_end = take.F
    path = folder / f"{shot}-{who}.bvh"
    status = import_bvh.load(
        bpy.context,
        str(path),
        rotate_mode="QUATERNION",
        global_matrix=Matrix(B.T.tolist()).to_4x4(),
    )
    if status != {"FINISHED"}:
        raise ValueError(status)
    rig = bpy.context.active_object
    names = list(take.parents)
    if set(rig.pose.bones.keys()) != set(names):
        raise ValueError(f"Incorrect bones in {path}")
    truth = np.stack([take.world_at(k) for k in names], 1)
    result = []
    turn = []
    tips = [k for k in names if k.startswith("Finger.") and k.endswith((".3.L", ".3.R"))]
    if len(tips) != 10:
        raise ValueError("Missing fingertip bones")
    imported_tips = []
    rest = np.stack([np.array(rig.data.bones[k].matrix_local)[:3, :3] for k in names])
    axes = np.asarray(rig.matrix_world)[:3, :3]
    # Blender gives each bone its own rest axes. Remove those axes before
    # comparing the deformation. Heads alone cannot detect a twist or a
    # lost rotation channel on a terminal phalanx.
    for i in range(1, take.F + 1):
        s.frame_set(i)
        bone_heads = np.stack([np.array(rig.pose.bones[k].head) for k in names])
        result.append(point(np.asarray(rig.matrix_world), bone_heads))
        ends = np.stack([np.array(rig.pose.bones[k].tail) for k in tips])
        imported_tips.append(point(np.asarray(rig.matrix_world), ends))
        posed = np.stack([np.array(rig.pose.bones[k].matrix)[:3, :3] for k in names])
        turn.append(axes @ posed @ T(rest) @ axes.T)
    truth_tips = np.stack([take.world_at(k, 1) for k in tips], 1)
    ends = length(truth_tips - np.stack(imported_tips)) * 1000
    truth_turn = take.world[:, None, :3, :3] @ np.stack([take.R[k] for k in names], 1)
    # Remove float32 length/orthogonality noise before measuring tiny rotations.
    u, _, v = np.linalg.svd(np.stack(turn))
    error = (u @ v) @ T(truth_turn)
    if not np.all(np.linalg.det(error) > 0):
        raise ValueError("Reflection in imported pose")
    omega = np.rad2deg(np.arccos(np.clip((np.trace(error, axis1=-2, axis2=-1) - 1) * 0.5, -1, 1)))
    distance = length(truth - np.stack(result)) * 1000
    j, k = np.unravel_index(distance.argmax(), distance.shape)
    record = dict(
        frames=take.F,
        bones=len(names),
        worst_frame=int(j) + 1,
        bone=names[k],
        max_position_difference_mm=round(float(distance.max()), 7),
        max_rotation_difference_deg=round(float(omega.max()), 7),
        max_wrist_rotation_difference_deg=round(
            float(omega[:, [names.index("Wrist.L"), names.index("Wrist.R")]].max()), 7
        ),
        max_fingertip_difference_mm=round(float(ends.max()), 7),
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        take=source_digest(take),
    )
    print("IMPORT", shot, who, record, flush=True)
    if (
        not np.isfinite([distance.max(), omega.max(), ends.max()]).all()
        or max(distance.max(), omega.max(), ends.max()) >= 0.01
    ):
        raise ValueError("BVH transforms did not survive import")
    return record


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("folder", type=Path)
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    result = {
        shot + "-" + name: inspect(a.work, a.folder, shot, name)
        for shot, names in CAST.items()
        for name in names
    }
    (a.folder / "blender-check.json").write_text(json.dumps(result, indent=2) + "\n")
