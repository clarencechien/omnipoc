"""Project all walk variants through one final lens. Include offscreen and occlusion caveats."""

import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from apply_take import compose_riverwalk, load
from alley import Alley
from doorway import Farewell
from line import Yesterday
from motion_guide import CAST, source
from motion_layers import compose, protected
from stage import setup


def camera_track(t):
    """Run the actual shot's goto, skipping construction of the cast and scenery."""
    scene, cam = setup(t.shot)
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    mode = Yesterday if t.shot == "23" else Farewell
    actor_free = object.__new__(mode)
    actor_free.s = scene
    actor_free.cam = cam
    actor_free.shot = t.shot
    actor_free.players = SimpleNamespace(pose=lambda i: None)
    actor_free.t = t
    actor_free.case = SimpleNamespace()
    actor_free.sliders = []
    views = []
    # The base class moves the snow, lamps and other alley shots. Farewell
    # sets its own lens and transform after the base call.
    with patch.object(Alley, "goto", lambda *args: None):
        for i in range(t.F):
            actor_free.goto(i + 1, i / (t.F - 1))
            bpy.context.view_layer.update()
            matrix = cam.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(), x=1280, y=720)
            views.append(np.array(matrix @ cam.matrix_world.inverted()))
            # Check the viewport transform with Blender's own normalized projection.
            p = t.world_at("Wrist.R")[i]
            q = world_to_camera_view(scene, cam, Vector(p))
            clip = views[-1] @ np.r_[p, 1]
            np.testing.assert_allclose((clip[:2] / clip[3] + 1) / 2, [q.x, q.y], atol=2e-6)
    return np.stack(views)


def image(t, views):
    result = {}
    tips = [k for k in t.parents if k.startswith("Finger.") and k.endswith((".3.L", ".3.R"))]
    free = [k for k in tips if not protected(t, k[-2:])]
    assert len(tips) == 10 and len(free) in (5, 10)
    for label, bones, end in [
        ("wrists", ["Wrist.L", "Wrist.R"], 0),
        ("fingertips", tips, 1),
        ("free_fingertips", free, 1),
        ("ankles", ["Foot.L", "Foot.R"], 0),
    ]:
        pts = np.stack([t.world_at(k, end) for k in bones], 1)
        points = np.concatenate([pts, np.ones_like(pts[:, :, :1])], 2)
        clip = points @ views.transpose(0, 2, 1)
        inside = (np.abs(clip[:, :, :3]) <= clip[:, :, 3:]).all(2)
        ndc = clip[:, :, :2] / clip[:, :, 3:]
        result[label] = (ndc * np.array([640.0, -360.0]) + [640.0, 360.0], inside, bones)
    return result


def measure(first, second):
    row = {}
    for key, (a, m, bones) in first.items():
        b, n, names = second[key]
        assert bones == names and (m & n).any()
        d = np.linalg.norm(a - b, axis=2)[m & n]
        i, j = np.argwhere(m & n)[d.argmax()]
        row[key] = dict(
            count=int(d.size),
            mean_px=round(float(d.mean()), 3),
            p95_px=round(float(np.percentile(d, 95)), 3),
            max_px=round(float(d.max()), 3),
            peak_frame=int(i) + 1,
            bone=bones[j],
        )
    return row


def run(work):
    compose_riverwalk()
    report = dict(
        pixels=[1280, 720],
        selection="Joint or fingertip-bone endpoint inside both frusta. No visibility or occlusion test.",
        takes={},
    )
    for shot, cast in CAST.items():
        lead = load(source(work, shot, "Lead"), work)
        view = camera_track(lead)
        for who in cast:
            base = source(work, shot, who)
            c = load(deepcopy(base), work / "control")
            h = load(deepcopy(base), work)
            final = load(deepcopy(base), work / "layers")
            positions = [
                image(t, view)
                for t in [
                    base,
                    c,
                    h,
                    compose(c, h, passes=0),
                    final,
                    compose(c, h, clearance=False),
                ]
            ]
            row = {
                key: measure(positions[i], positions[j])
                for key, i, j in [
                    ("original_to_control", 0, 1),
                    ("control_to_hybrid", 1, 2),
                    ("hybrid_to_layers", 2, 4),
                    ("wrist_filter_only", 3, 4),
                    ("coat_clearance_only", 5, 4),
                ]
            }
            report["takes"][shot + "-" + who] = row
    dest = work / "layers" / "on-screen.json"
    dest.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    run(p.parse_args(sys.argv[sys.argv.index("--") + 1 :]).work)
