"""Validate the actual written files by sampling the Blender BVH importer."""

import argparse
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from io_anim_bvh import import_bvh
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from apply_take import load
from motion_guide import B, CAST, source
from joints import length, point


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
    for i in range(1, take.F + 1):
        s.frame_set(i)
        bone_heads = np.stack([np.array(rig.pose.bones[k].head) for k in names])
        result.append(point(np.asarray(rig.matrix_world), bone_heads))
    distance = length(truth - np.stack(result)) * 1000
    j, k = np.unravel_index(distance.argmax(), distance.shape)
    record = dict(
        frames=take.F,
        bones=len(names),
        worst_frame=int(j) + 1,
        bone=names[k],
        max_position_difference_mm=round(float(distance.max()), 7),
    )
    print("IMPORT", shot, who, record, flush=True)
    if distance.max() > 0.01:
        raise ValueError("BVH positions did not survive import")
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
