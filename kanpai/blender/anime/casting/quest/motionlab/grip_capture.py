"""Extract the evaluated holding arm and glass handle for the offline 28d inspector.

The camera is removed. Each sample is expressed in the post frame in mm.
Store a reference pose and fine temporal differences, not a synthetic hand.
"""

import argparse
import hashlib
import json
from pathlib import Path
import sys
import zlib

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]

import bpy
import numpy as np

from actor import Actor
from grip_finish import STRAIN, polish
from grip_motion import take
from grip_tissue import hands, signature
from izakaya_lens import ALL
from izakaya_palm import get_coords, read, weights, post_radius
from joints import dot, length, unit
from performer import bake
from studio import clear

RESOLUTION = 200.0


def triangles(mesh):
    data = np.empty((len(mesh.loop_triangles), 3), "i4")
    mesh.loop_triangles.foreach_get("vertices", data.ravel())
    if data.max() >= 65536 or data.min() < 0:
        raise ValueError("Hand viewer requires 16-bit local indices")
    return data.astype("<u2")


def report_mesh(work, cache, dest, name):
    scene = clear()
    t = take(work, name)
    scene.frame_end = t.F
    (side,) = t.props
    a = Actor(name, detail=1, shot="28d").setup(["skin"])
    bake(a, t, world=False)
    hands(a, t, cache)
    polish(a)
    ob = a.surfaces["Arm" + side]
    drink = a.drinks[side]
    handle = next(c for c in drink.children if c.name.startswith("Tankard | handle"))
    scene.frame_set(1)
    graph = bpy.context.evaluated_depsgraph_get()
    r = post_radius(a, side, graph)
    h = handle.evaluated_get(graph).data
    glass = read(h) * 1000
    hin = triangles(h)
    values = []
    keys = None
    for i in range(t.F):
        scene.frame_set(i + 1)
        g = bpy.context.evaluated_depsgraph_get()
        mesh = ob.evaluated_get(g).data
        post = np.asarray(drink.evaluated_get(g).matrix_local)
        p = (read(mesh) - post[:3, 3]) @ post[:3, :3] * 1000
        x = np.empty(len(p), "f")
        mesh.attributes[STRAIN].data.foreach_get("value", x)
        if keys is None:
            keys = get_coords(mesh)
            tri = triangles(mesh)
            w, end = weights(ob, mesh)
            group = w.argmax(1)
            # The palm reaction below the web is distinct from the loaded
            # distal phalanx on the opposite side of the same post.
            faces = group + 1
            sign = 1 if side == ".R" else -1
            palm = (group == 0) | ((p[:, 0] * sign < -0.29 * r) & (group > 1))
            faces[palm & (p[:, 2] < 0)] = 1
            faces[palm & (p[:, 2] >= 0)] = 0
            fore = unit(t.at("Wrist" + side)[0] - t.at("Forearm" + side)[0])
            x0 = read(mesh) - t.at("Wrist" + side)[0]
            faces[(group == 0) & (x0 @ fore < -0.007)] = 7
            # Export actor-specific geometry only. No wardrobe, head,
            # sleeve proxy or watch is included in this cutaway view.
            if len(set(faces)) != 8:
                raise ValueError("Missing mesh region")
        elif not np.allclose(keys, get_coords(mesh), rtol=0, atol=1.0e-6):
            raise ValueError("Material indexing changed")
        values.append(np.column_stack((p, x * 1000)))
    raw = np.stack(values)
    first = raw[0].astype("<f4")
    increments = np.diff(np.rint((raw - first) * RESOLUTION).astype("i4"), axis=0)
    if np.max(np.abs(increments)) > 32767 or not np.isfinite(raw).all():
        raise ValueError("Unencodable motion sample")
    steps = increments.astype("<i2")
    restored = first + np.cumsum(steps, axis=0) / RESOLUTION
    error = length(restored[:, :, :3] - raw[1:, :, :3]).max()
    if error > 0.00434 or np.min(length(restored[:, :, :2]) - r) < 0.025:
        raise ValueError(("Decoded positions out of range", error))
    buffer = bytearray()
    for array in (first, tri, faces.astype("u1"), glass.astype("<f4"), hin, steps):
        buffer.extend(array.tobytes())
        buffer.extend(bytes(-len(buffer) % 4))
    payload = zlib.compress(buffer, 6)
    dest.mkdir(parents=True, exist_ok=True)
    (dest / (name + ".bin")).write_bytes(payload)
    data = dict(
        name=name,
        side=side,
        frames=t.F,
        scale=RESOLUTION,
        radius=r,
        vertex_count=len(first),
        face_count=len(tri),
        handle_count=len(glass),
        handle_faces=len(hin),
        bytes=len(buffer),
        compressed_bytes=len(payload),
        peak_error_mm=round(float(error), 6),
        sha256=hashlib.sha256(payload).hexdigest(),
        signature=signature(t),
        pads_sha256=hashlib.sha256((cache / (name + "-pads.npz")).read_bytes()).hexdigest(),
    )
    (dest / (name + ".json")).write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    print("CAPTURE", name, len(payload), data["peak_error_mm"], flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("work", "cache", "out"):
        p.add_argument(key, type=Path)
    p.add_argument("--cast", nargs="+", choices=ALL)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    for name in args.cast or ALL:
        report_mesh(args.work, args.cache, args.out, name)
