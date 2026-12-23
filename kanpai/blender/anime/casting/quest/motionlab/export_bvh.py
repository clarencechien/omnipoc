"""Export the shot rigs through RGB MoCap's generic BVH channel writer."""

import argparse
import json
from pathlib import Path
import sys

import numpy as np
from scipy.spatial.transform import Rotation

from apply_take import load
from motion_guide import B, CAST, source
from joints import T, mul

RGB_COMMIT = "02d07f104cec54d2896d242fb2f6acb262263ecd"


def write_take(t, path):
    from mocap.source_bvh import continuous_angles, write_channels

    names = list(t.parents)
    if names[0] != "Pelvis" or any(t.parents[k] not in names[:i] for i, k in enumerate(names) if i):
        raise ValueError("Expected parent-first Casting rig")
    parents = np.array([names.index(t.parents[k]) if t.parents[k] else -1 for k in names])
    # Y-up in metres, -Z forward in Blender's BVH importer. Include scene
    # placements so the five independent files can be imported together.
    origins = np.stack([t.rest[k][0] for k in names])
    rest = mul(B, origins - origins[0])
    ends = mul(B, np.stack([t.bone(k) for k in names]))
    roots = mul(B, t.world_at(names[0]))
    local = np.stack([t.R[k] for k in names], axis=1)
    global_r = B @ t.world[:, None, :3, :3] @ local @ B.T
    local = global_r.copy()
    local[:, 1:] = T(global_r[:, parents[1:]]) @ global_r[:, 1:]
    euler = (
        Rotation.from_matrix(local.reshape(-1, 3, 3)).as_euler("ZXY").reshape(t.F, len(names), 3)
    )
    for i in range(len(names)):
        euler[:, i] = continuous_angles(euler[:, i])
    write_channels(
        path,
        names,
        parents,
        rest,
        ends,
        roots,
        np.rad2deg(euler),
        ["ZXY"] * len(names),
        25,
        exclusive=True,
    )
    read = Rotation.from_euler("ZXY", euler.reshape(-1, 3)).as_matrix().reshape(local.shape)
    if abs(read - local).max() > 1.0e-6:
        raise ValueError("Euler conversion lost rotation")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("rgb_source", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    sys.path.insert(0, str(args.rgb_source))
    args.out.mkdir(parents=True, exist_ok=True)
    for shot, cast in CAST.items():
        for who in cast:
            take = load(source(args.work, shot, who), args.work)
            write_take(take, args.out / f"{shot}-{who}.bvh")
