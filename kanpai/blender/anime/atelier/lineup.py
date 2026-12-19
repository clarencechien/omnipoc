"""Reframe an actual six-person pose to show the full cast from shoes to crowns."""

import sys, argparse, json
from pathlib import Path
from mathutils import Vector
import bpy, numpy as np

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parent / "native"))
import render

work = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
original = render.output


def full_length(s, dest, worker, tmp):
    c = s.camera
    c.animation_data_clear()
    c.data.animation_data_clear()
    c.data.dof.use_dof = False
    c.constraints.clear()
    c.location = (0.02, -5.565, 1.15)
    c.rotation_euler = (Vector((0.02, 0.34, 0.94)) - c.location).to_track_quat("-Z", "Y").to_euler()
    c.data.lens = 52
    c.data.sensor_width = 36
    c.data.shift_x = 0
    c.data.shift_y = 0
    bpy.context.view_layer.update()
    m = (
        c.calc_matrix_camera(bpy.context.evaluated_depsgraph_get(), x=1280, y=720)
        @ c.matrix_world.normalized().inverted()
    )
    data = {}

    def project(p):
        q = m @ p.to_4d()
        return [(q.x / q.w + 1) * 640, (1 - q.y / q.w) * 360]

    for r in [o for o in s.objects if o.type == "ARMATURE"]:
        data[r.name] = {
            b.name: [project(r.matrix_world @ v) for v in (b.head, b.tail)] for b in r.pose.bones
        }
    (work / "lineup.json").write_text(json.dumps(data))
    original(s, dest, worker, tmp)


render.output = full_length
render.expose(argparse.Namespace(work=work, out=work / "lineup", frames=[64], samples=12), "28d")
