"""Isolate the forearm and hand weights of our own Blender characters.

Use exactly the same pronation angles as gnm_arms.py. Within the actor's
existing rig, compare linear vs. preserve-volume skinning and the current
split vs. all of the twist at the wrist. No change to rendered performances.
"""

from pathlib import Path
import sys
import argparse
import json

import bpy
from mathutils import Quaternion, Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gnm_arms import norm, section, save
from motion_guide import Q
from actor import Actor
from sizing import CHART
from studio import clear
from joints import point

SAMPLE = [0.9, 0.95, 1.0]


def rotate(actor, tag, axis, radians, split):
    # Express the same global axis in each joint's local rest basis. Children
    # inherit the accumulated twist. The hand always reaches the same pose.
    accumulated = (0.29, 0.88, 1.0) if split else (0.0, 0.0, 1.0)
    prev = 0.0
    for k, next_ in zip(("Forearm", "Twist", "Wrist"), accumulated):
        rest = actor.rig.data.bones[k + tag].matrix_local.to_3x3()
        joint = actor.rig.pose.bones[k + tag]
        joint.rotation_quaternion = Quaternion(
            rest.transposed() @ Vector(axis), float(radians * (next_ - prev))
        )
        prev = next_


def measure(actor, key, angle):
    tag = "." + key
    ob = actor.surfaces["Arm" + tag]
    for modifier in ob.modifiers:
        if modifier.type == "SUBSURF":
            modifier.levels = modifier.render_levels
        if modifier.type == "ARMATURE":
            bind = modifier
    if not bind.use_deform_preserve_volume:
        raise ValueError("Expected preserve volume")
    a, b = actor.xyz([actor.joints[k + tag][0] for k in ("Forearm", "Wrist")])
    axis = (b - a) / norm(b - a)
    centers = a + np.array(SAMPLE)[:, None] * (b - a)
    sections = {}
    curves = {}
    pose = None
    for name, preserve, split in [
        ("rest", True, True),
        ("linear_wrist", False, False),
        ("linear_split", False, True),
        ("dual_wrist", True, False),
        ("dual_split", True, True),
    ]:
        bind.use_deform_preserve_volume = preserve
        rotate(actor, tag, axis, np.deg2rad(0.0 if name == "rest" else angle), split)
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        matrix = np.asarray(actor.rig.evaluated_get(graph).pose.bones["Wrist" + tag].matrix)
        if not np.allclose(matrix[:3, 3], b, atol=1e-5):
            raise ValueError("Centre moved")
        if name != "rest":
            if pose is None:
                pose = matrix.copy()
            elif not np.allclose(matrix, pose, atol=1e-5):
                raise ValueError("Different hand pose")
        ev = ob.evaluated_get(graph)
        xyz = np.empty(len(ev.data.vertices) * 3, np.float32)
        ev.data.vertices.foreach_get("co", xyz)
        xyz = point(np.asarray(ev.matrix_world), xyz.reshape(-1, 3))
        ev.data.calc_loop_triangles()
        faces = np.empty(len(ev.data.loop_triangles) * 3, dtype=np.int32)
        ev.data.loop_triangles.foreach_get("vertices", faces)
        cuts = [section(xyz, faces.reshape(-1, 3), c, axis, contour=True) for c in centers]
        sections[name] = np.array([area for area, _ in cuts])
        curves[name] = [(1000 * curve).round(3).tolist() for _, curve in cuts]
    rest = sections.pop("rest")
    return curves, dict(
        test_roll_deg=angle,
        neutral_mm2=(1e6 * rest).round(2).tolist(),
        retained_area_pct={k: (100 * x / rest).round(2).tolist() for k, x in sections.items()},
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("work", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    obs = json.loads((args.work / "beat-arms.json").read_text())["arms"]
    data = {"fractions_from_elbow": SAMPLE, "test": "isolated peak roll from Lead, 27", "skin": {}}
    loops = {}
    for name in CHART:
        clear()
        a = Actor(name, detail=0.69, shot="27").setup(["skin"])
        row = {}
        loops[name] = {}
        for key in ["L", "R"]:
            peak = max(obs[key]["applied_roll_deg"], key=abs)
            loops[name][key], row[key] = measure(a, key, peak)
        data["skin"][name] = row
        print("WRIST", name, row["L"]["retained_area_pct"], flush=True)
    save(args.out, data)
    (args.work / "wrist-loops.json").write_text(
        json.dumps(loops, separators=(",", ":"), allow_nan=False)
    )
