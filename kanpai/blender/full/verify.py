"""Reopen saved shots and inspect evaluated motion, including camera cuts."""

import sys
from pathlib import Path
from mathutils import Vector
import bpy
from bpy_extras.object_utils import world_to_camera_view

sys.path.insert(0, str(Path(__file__).resolve().parent))
from timeline import cuts


def in_frame(s, head):
    pos = world_to_camera_view(s, s.camera, head.matrix_world.translation)
    return 0 < pos.x < 1 and 0 < pos.y < 1 and pos.z > 0


def clipped(o, table, radius):
    point = table.matrix_world.inverted() @ o.matrix_world.translation
    return all(abs(v) < 0.5 + radius / d for v, d in zip(point, table.dimensions))


def check(folder, c):
    name = c["cut"]
    bpy.ops.wm.open_mainfile(filepath=str(folder / f"{name}.blend"), load_ui=False)
    s = bpy.context.scene
    assert s.camera and s.frame_start == 1 and s.frame_end == c["frames"] and s.render.fps == 25
    roots = [o for o in s.objects if o.name.split(".")[0] == "Torso"]
    tables = [o for o in s.objects if o.name.startswith("Tabletop")]
    cast = []
    for b in roots:
        children = {o.name.split(".")[0]: o for o in b.children}
        cast.append((b.parent.name, children["Head"], children["Right hand"], children["Left hand"]))
    mugs = [o for o in s.objects if o.name.startswith("Mug")]
    issues = {}

    def flag(k):
        issues.setdefault(k, []).append(f)

    for f in range(1, s.frame_end + 1):
        s.frame_set(f)
        for who, head, right, left in cast:
            if who in ("Lead", "Flashback", "Home") and not in_frame(s, head):
                flag("frame " + who)
            if left.location.x < right.location.x:
                flag("cross " + who)
            for hand in (left, right):
                if any(clipped(hand, table, 0.065) for table in tables):
                    flag("palm/table " + who)
        if c["stage"] == "11":
            assert len(mugs) == 5
            if any((m.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized().z < 0.999 for m in mugs):
                flag("tilt")
            if f == s.frame_end // 2:
                centers = [m.matrix_world.translation for m in mugs]
                for p in centers:
                    nearest = min((p - q).length for q in centers if q is not p)
                    if abs(nearest - 0.128) > 0.008:
                        flag("missed clink")
    print("QA", name, {k: (min(v), max(v), len(v)) for k, v in issues.items()}, flush=True)
    return not issues


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :]
    result = [check(Path(args[0]), c) for c in cuts() if len(args) == 1 or c["cut"] in args[1:]]
    if not result or not all(result):
        raise RuntimeError("See QA lines above")
