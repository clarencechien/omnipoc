"""Check the six evaluated Blender rigs at every edit centre.

Local joint offsets are measured from the parent bind frames. In particular
the hips, shoulders, and all five knuckles are offset joints, not branches
that should start at the end of the parent bone.
"""

from pathlib import Path
import json, sys

import numpy as np

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D))
from actor import Actor
from performer import bake
from blocking import Take
from studio import clear
from joints import point, dot, unit, length


def frame_angles(r):
    c = (np.trace(r, axis1=-2, axis2=-1) - 1.0) * 0.5
    return np.degrees(np.arccos(np.clip(c, -1, 1)))


def arc(u, v):
    return np.degrees(np.arccos(np.clip(dot(unit(u), unit(v)), -1, 1)))


def turn(s, t):
    a = Actor(t.who)
    bake(a, t, props=False)
    r = a.rig
    names = list(r.pose.bones.keys())
    assert len(names) == 51
    parent = {b.name: b.parent.name for b in r.pose.bones if b.parent}
    bind = np.array([r.data.bones[k].matrix_local for k in names], dtype=float)
    raw = np.array([r.data.bones[k].length for k in names], dtype=float)
    ticks = np.arange(t.output) * t.F / t.output
    data = []
    for x in ticks:
        s.frame_set(int(x) + 1, subframe=x - int(x))
        world = np.asarray(r.matrix_world)
        data.append(world @ np.array([b.matrix for b in r.pose.bones], dtype=float))
    pose = np.array(data)
    assert np.isfinite(pose).all()
    rot = pose[:, :, :3, :3]
    top = pose[:, :, :3, 3]
    limb = rot[:, :, :, 1] * raw[None, :, None]
    welds = []
    for name, prev in parent.items():
        kid, par = names.index(name), names.index(prev)
        anchor = (np.linalg.inv(bind[par]) @ bind[kid])[:3, 3]
        welds.append(length(top[:, kid] - point(pose[:, par], anchor)))

    def axis(k):
        return limb[:, names.index(k)]

    def orient(k):
        j = names.index(k)
        return rot[:, j] @ bind[j, :3, :3].T

    angle_step = frame_angles(rot[1:] @ rot[:-1].swapaxes(-2, -1))
    f, p = np.unravel_index(angle_step.argmax(), angle_step.shape)
    head_swing = frame_angles(orient("Skull") @ orient("Chest").swapaxes(-2, -1))
    measures = {}
    support = {}

    def include(label, v):
        measures.setdefault(label, []).append(v)

    for side in (".L", ".R"):
        include("arm_elevation", arc(-axis("Chest"), axis("Arm" + side)))
        include("elbow", arc(axis("Arm" + side), axis("Forearm" + side)))
        include("wrist", arc(axis("Twist" + side), axis("Wrist" + side)))
        include("knee", arc(axis("Thigh" + side), axis("Shin" + side)))
        for j in range(1, 6):
            for i in (1, 2):
                include("finger", arc(axis(f"Finger.{j}.{i}" + side), axis(f"Finger.{j}.{i+1}" + side)))
        # Check world drift only in complete flat-foot contact intervals.
        # Toe-offs and heel strikes are not meant to be fixed.
        name = "Foot" + side
        anchor = point(t.world, t.at(name))
        flat = np.abs(anchor[:, 2] - t.rest[name][0, 2] - t.footrest) < 0.00021
        left = np.floor(ticks).astype(int)
        right = np.minimum(np.ceil(ticks).astype(int), t.F - 1)
        use = flat[left] & flat[right] & (length(anchor[left] - anchor[right]) < 0.0001)
        errors = length(top[:, names.index(name)] - anchor[left])[use]
        assert len(errors)
        if not t.walk:
            assert len(errors) == t.output and length(anchor - anchor[:1]).max() < 0.00001
        support[side] = dict(edits=len(errors), max_drift_mm=round(float(errors.max() * 1000), 5))
    return dict(
        edits=t.output,
        joints=len(parent) * t.output,
        max_joint_error_mm=round(float(np.max(welds) * 1000), 6),
        max_length_error_mm=round(float(np.max(np.abs(length(limb) - raw)) * 1000), 6),
        neck_rotation_deg=round(float(head_swing.max()), 3),
        angles_deg={k: np.round([np.min(v), np.max(v)], 3).tolist() for k, v in measures.items()},
        feet=support,
        fastest=dict(bone=names[p], edit=int(f + 2), degrees=round(float(angle_step[f, p]), 3)),
    )


def main():
    work = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    motion = work / "motion"
    reports = {}
    for src in sorted(motion.glob("*-*.npz")):
        shot, name = src.stem.split("-")
        s = clear()
        t = Take(motion, shot, name)
        flag = turn(s, t)
        reports[src.stem] = flag
        print("RIG", src.stem, json.dumps(flag), flush=True)
    assert len(reports) == 18
    (work / "skeleton.json").write_text(json.dumps(reports, indent=2) + "\n")


if __name__ == "__main__":
    main()
