"""Measure shoulder/wrist motion and authored gaze in the five-second take.

Use the gaze control rotation before the stylised flattening of each eye.
This is a staging check, not a perceptual test of eye contact.
"""

from pathlib import Path
import sys
import json
import numpy as np
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from five import Actor, PLAYERS, tick, clear, configure, camera, bake, blocking, COUNT

BONES = (
    "Pelvis", "Chest", "Neck", "Skull", "Clavicle.L", "Clavicle.R", "Arm.L",
    "Arm.R", "Forearm.L", "Forearm.R", "Wrist.L", "Wrist.R", "Foot.L", "Foot.R",
)


def angle(a, b):
    unit = lambda x: x / np.linalg.norm(x)
    return float(np.degrees(np.arccos(np.clip(unit(a) @ unit(b), -1, 1))))


def measure():
    scene = clear()
    cam = configure(scene)
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    actors = {}
    eyes = {}
    for who in PLAYERS:
        actor = Actor(who, shot="five").setup(("face",))
        actors[who] = actor
        bake(actor, blocking(actor))
        eyes[who] = [
            o for o in actor.anchor.children_recursive
            if o.name.startswith("Gaze.")
        ]
        assert len(eyes[who]) == 2
    source = json.loads((HERE / "five_pose.js").read_text().split("=", 1)[1].strip(";\n"))
    live = []
    peak = 0.0
    for f in range(1, COUNT + 1):
        pos = tick(f)
        scene.frame_set(int(pos), subframe=pos - int(pos))
        camera(cam, f)
        bpy.context.view_layer.update()
        cache = {}
        gaze = {}
        for k, (who, actor) in enumerate(actors.items()):
            world = actor.rig.matrix_world
            pose, R = {}, {}
            for bone in BONES:
                pb = actor.rig.pose.bones[bone]
                p = world @ pb.head
                scr = world_to_camera_view(scene, cam, p)
                xy = np.array([1280 * scr.x, 720 * (1 - scr.y)])
                expected = source["frames"][f-1][k][source["bones"].index(bone)][:2]
                peak = max(peak, float(np.abs(xy - expected).max()))
                pose[bone] = np.asarray(p) * 1000
                R[bone] = np.asarray((world @ pb.matrix).to_3x3())
            ctrl = {n: float(actor.ctrl[n]) for n in (
                "jaw", "cheek", "smile", "blink", "look_x", "look_up", "asym", "brows"
            )}
            # Eye centre and controller. Use the anatomical viewing direction
            # -Y before the SVD-scaled art-directed cornea is applied.
            eye = np.mean([np.asarray(x.matrix_world.translation) * 1000 for x in eyes[who]], axis=0)
            aim = np.mean([
                np.asarray(actor.anchor.matrix_world.to_3x3()
                           @ e.rotation_euler.to_matrix() @ Vector((0, -1, 0)))
                for e in eyes[who]], axis=0)
            assert 0.93 < np.linalg.norm(aim) < 1.01
            gaze[who] = (eye, aim)
            cache[who] = dict(xyz=pose, ctrl=ctrl, rotation=R)
        for who, other in (PLAYERS, PLAYERS[::-1]):
            eye, aim = gaze[who]
            ray = gaze[other][0] - eye
            cache[who]["eye"] = eye
            cache[who]["aim"] = aim
            cache[who]["aim_offset_deg"] = angle(aim, ray)
            cache[who]["yaw_from_stage_front_deg"] = np.degrees(np.arctan2(aim[0], -aim[1]))
            cache[who]["yaw_to_partner_deg"] = np.degrees(np.arctan2(ray[0], -ray[1]))
        live.append(cache)
    print("PROJECTION", peak, "px")
    if peak > 0.0505:
        raise ValueError("Rig differs from the released file")
    return live


def summary(rows):
    data = {}
    for who in PLAYERS:
        body = [r[who] for r in rows]
        start = body[0]
        samples = []
        for f, state in enumerate(body, 1):
            reference, now = start["xyz"], state["xyz"]
            delta = {bone: now[bone] - xyz for bone, xyz in reference.items()}
            dist = {name: float(np.linalg.norm(delta[name])) for name in BONES}
            lift = {name: float(delta[name][2]) for name in BONES}
            look = {k: round(float(state[k]), 3) for k in
                    ("aim_offset_deg", "yaw_from_stage_front_deg", "yaw_to_partner_deg")}
            turn = {}
            for k in ("Chest", "Skull", "Clavicle.L"):
                relative = state["rotation"][k] @ start["rotation"][k].T
                turn[k] = float(np.degrees(np.arccos(np.clip(0.5 * (np.trace(relative) - 1), -1, 1))))
            samples.append(dict(
                frame=f, gaze=look, controls={k: round(v, 4) for k, v in state["ctrl"].items()},
                moved_mm={k: round(v, 3) for k, v in dist.items()},
                rise_mm={k: round(v, 3) for k, v in lift.items()},
                turn_degrees={k: round(v, 3) for k, v in turn.items()},
            ))
        data[who] = samples
    return data


if __name__ == "__main__":
    out = Path(sys.argv[sys.argv.index("--")+1])
    result = summary(measure())
    with out.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, separators=(",", ":"), allow_nan=False)
    print("CHECKED", 2 * COUNT, "poses")
