"""Check evaluated meshes, finger contacts and acting curves in the four saved shots."""

import sys
from pathlib import Path
from itertools import combinations

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "cast"))
from verify import check, COUNTS
from timeline import cuts


def owner(o):
    while o and o.type != "ARMATURE":
        o = o.parent
    return o.name if o else None


def check_shot(folder, c):
    name = c["cut"]
    # The existing test reopens the file and measures the clink, feet, projected
    # head centre, crossed hands, bone continuity and mug tilt in every frame.
    assert check(folder, c)
    s = bpy.context.scene
    garments = [o for o in s.objects if o.name.split(".")[0] in ("Wool", "Trouser") and o.modifiers]
    assert len(garments) == COUNTS[name][0] * 2 + (2 if name == "30b" else 0)
    mugs = [o for o in s.objects if o.name.startswith("Mug")]
    typists = ["Rig.Lead", "Rig.Senior", "Rig.Junior"]
    tips = (
        [
            (o, owner(o))
            for o in s.objects
            if o.name.startswith("Digit")
            and o.parent.parent.name.startswith("Finger joint")
            and owner(o) in typists
        ]
        if name == "19"
        else []
    )
    if tips:
        assert len(tips) == 24
    faces = [o for o in s.objects if o.name.split(".")[0] == "Face"]
    assert len(faces) == COUNTS[name][0]
    blink = [o for o in s.objects if o.name.startswith("Lid pivot")]
    assert len(blink) == len(faces) * 2
    shut = set()
    contacts = {k: set() for k in typists}
    near = float("inf")
    gap = 0
    clearance = 1
    for f in range(1, s.frame_end + 1):
        s.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        for o in garments:
            m = o.evaluated_get(dg).data
            bone = o.vertex_groups[2].name
            xyz = np.empty((len(m.vertices), 3), "f")
            m.vertices.foreach_get("co", xyz.ravel())
            assert np.isfinite(xyz).all(), (o.name, f)
            # Last ring ends just inside the wrist/ankle. Check it tracks the joint.
            dist = (o.parent.pose.bones[bone].head - Vector(xyz[-18:].mean(0))).length
            gap = max(gap, dist)
            assert dist < 0.018, (o.name, f, dist)
            if name in ("11", "19"):
                M = np.array(o.matrix_world)
                x, y, z = (xyz @ M[:3, :3].T + M[:3, 3]).T
                mask = (
                    (abs(x) < 1.23) & (abs(y) < 0.55)
                    if name == "11"
                    else (abs(x) < 0.58) & (y > -2.175) & (y < 1.475)
                )
                if np.any(mask):
                    clearance = min(clearance, float(z[mask].min() - 0.721))
        shut.update(o.name for o in blink if o.scale.z < 0.04)
        for tip, who in tips:
            pos = tip.matrix_world @ Vector((0, 0, 0.5))
            if 0.758 < pos.z < 0.761 and 0.285 < abs(pos.x) < 0.445:
                contacts[who].add(f)
            assert pos.z > 0.757, (tip.name, f, pos.z)
        for a, b in combinations(mugs, 2):
            v = a.matrix_world.translation - b.matrix_world.translation
            if abs(v.z) < 0.19:
                near = min(near, v.xy.length)
    print(name, "max cuff offset mm", round(gap * 1000, 2), "eyelids", len(shut), flush=True)
    assert len(shut) == len(blink)
    if name in ("11", "19"):
        print(name, "sleeve clearance over main table mm", round(1000 * clearance, 2), flush=True)
        assert clearance >= 0
    if mugs:
        print(name, "nearest mug centres mm", round(near * 1000, 2), flush=True)
    if name == "11":
        assert near >= 0.1279, "Mug walls cross"
    if name == "19":
        print(
            "Frames with a fingertip at key height",
            {k: len(v) for k, v in contacts.items()},
            flush=True,
        )
        assert all(len(v) >= 5 for v in contacts.values())


if __name__ == "__main__":
    folder = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    for c in cuts():
        if c["cut"] in COUNTS:
            check_shot(folder, c)
