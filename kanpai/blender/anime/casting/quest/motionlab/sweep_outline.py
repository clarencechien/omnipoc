"""Measure the loaded shoulder using the close-up camera in shot 11.

Blender -- WORK OUTPUT. The 2D contour comes from evaluated 3D triangles.
It does not include depth of field, shading or an inference about hidden skin.
"""

import argparse
import json
from pathlib import Path
import sys
from unittest.mock import patch
from contextlib import nullcontext

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sweep_stage
from sweep_sections import source_time

GRID = np.arange(423, 550, 3)
MESHES = (
    "Coat forepart.R",
    "Facing",
    "Set sleeve.R",
    "Lining | Set sleeve.R",
    "Sleeve insertion.R",
    "Waist dart",
)


def top(vertices, faces, grid=GRID):
    """Hit projected edges between vertices, including the seam allowance."""
    x = vertices[:, 0][faces]
    inside = (x.min(1) <= grid[-1]) & (x.max(1) > grid[0])
    triangles = vertices[faces[inside], :2]
    start = triangles.reshape(-1, 2)
    end = np.roll(triangles, 1, axis=1).reshape(-1, 2)
    lo = np.minimum(start[:, 0], end[:, 0])
    hi = np.maximum(start[:, 0], end[:, 0])
    result = np.full(len(grid), np.inf)
    for i, u in enumerate(grid):
        cross = (lo <= u) & (u < hi)
        if cross.any():
            p = start[cross]
            d = end[cross] - p
            result[i] = np.min(p[:, 1] + (u - p[:, 0]) * d[:, 1] / d[:, 0])
    return result


def contour(mesh, graph, view, grid=GRID):
    obj = mesh.evaluated_get(graph)
    data = obj.data
    m = view @ np.asarray(obj.matrix_world)
    vertices = np.empty((len(data.vertices), 3), "f")
    data.vertices.foreach_get("co", vertices.ravel())
    w = vertices @ m[3, :3] + m[3, 3]
    if w.min() <= 0:
        raise ValueError("Section behind the camera")
    xy = (vertices @ m[:2, :3].T + m[:2, 3]) / w[:, None]
    faces = np.empty((len(data.loop_triangles), 3), np.int32)
    data.loop_triangles.foreach_get("vertices", faces.ravel())
    return top((1 + xy * [1, -1]) * [640, 360], faces, grid)


def metrics(y):
    """Projected turn across 9 px, and rise above the inside shoulder line."""
    if y.shape != GRID.shape or not np.all(np.isfinite(y)) or y.min() < 0 or y.max() > 720:
        raise ValueError("Frame no longer covers the shoulder")
    slope = np.degrees(np.arctan(np.diff(y) / 3))
    turn = np.abs(slope[3:] - slope[:-3])
    peak = float(turn.max())
    height = float(y[-1] - y[GRID >= 441].min())
    return dict(turn_deg=round(peak, 2), rise_px=round(height, 2))


def inspect(work, previous):
    import bpy
    from sweep_probe import takes, prepare
    from score import LENGTH
    from lens import expose
    from location import camera

    t = next(t for t in takes(work, "11") if t.who == "Lead")

    def first_take(t, tag, height):
        return np.zeros_like(height)

    with patch.object(sweep_stage.motion, "cup_relief", first_take) if previous else nullcontext():
        actor = prepare(t, work)
    scene = bpy.context.scene
    scene.name = "11"
    cam = camera(scene)
    cam.data.dof.use_dof = False
    meshes = [
        obj
        for obj in actor.rig.children
        if obj.type == "MESH" and not obj.hide_render and obj.name.startswith(MESHES)
    ]
    if any(not any(obj.name.startswith(name) for obj in meshes) for name in MESHES):
        raise ValueError("Check meshes at the seam")
    rows = []
    for i in range(1, 33):
        frame = source_time(i, t.F, LENGTH["11"])
        scene.frame_set(int(frame), subframe=frame - int(frame))
        # Focus comes from the eyes. The perspective matrix needs only the
        # camera transform and focal length, so omit the face and hair.
        expose(scene, cam, {}, i, frame)
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        lens = cam.evaluated_get(graph)
        view = np.array(
            lens.calc_matrix_camera(graph, x=1280, y=720) @ lens.matrix_world.inverted()
        )
        y = np.min([contour(mesh, graph, view) for mesh in meshes], 0)
        rows.append(dict(tick=i, **metrics(y)))
    return rows


def main():
    from sequence import compact_pages

    compact_pages(14)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    data = dict(shot="11", actor="Lead", side=".R", samples_px=GRID.tolist())
    for key in ("initial", "revised"):
        rows = inspect(args.work, key == "initial")
        data[key] = rows
        print("OUTLINE", key, rows[29], max(row["turn_deg"] for row in rows), flush=True)
    with args.out.open("x") as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
