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


def reference_layers(t, cache, scene, ob, drink, w, end, keys, raw, restored):
    """Hold every joint fixed and evaluate two pre-contact stages in Blender.

    The bone-only state is read upstream of the cached surface field. Add
    only the four force-driven bellies and intrinsic hand response for the
    middle state. Compare both with the actual evaluated production pose,
    including the thumb recovery and the compliant contact correction.
    """
    name = t.who
    with np.load(cache / (name + "-pads.npz")) as src:
        np.testing.assert_allclose(keys, src["coords"], rtol=0, atol=1.0e-6)
        indices, offsets = src["ids"], src["offsets"]
    with np.load(cache / (name + "-load.npz")) as src:
        profile = src["skin"]
    field = ob.modifiers["Volar pads | post contact"]
    was = field.show_viewport
    layer = np.zeros((t.F, len(keys), 7), dtype="<i2")
    quant_error = drive_error = profile_error = 0.0
    samples = []
    field.show_viewport = False
    try:
        for i in range(t.F):
            scene.frame_set(i + 1)
            graph = bpy.context.evaluated_depsgraph_get()
            mesh = ob.evaluated_get(graph).data
            if STRAIN in mesh.attributes or not np.allclose(
                keys, get_coords(mesh), atol=1.0e-6, rtol=0
            ):
                raise ValueError((name, i, "isolation changed material indexing"))
            post = np.asarray(drink.evaluated_get(graph).matrix_local)
            normal = read(mesh, "normal")
            xyz = read(mesh) * 1000
            base = (xyz - post[:3, 3] * 1000) @ post[:3, :3]
            total = base.copy()
            total[indices] += offsets[i] @ post[:3, :3] * 1000
            drive_error = max(drive_error, float(length(total - raw[i, :, :3]).max()))
            fibre = t.fibres
            delta = fibre.deform(i, xyz, normal, w, end)
            active = base + delta @ post[:3, :3]
            along = (xyz - fibre.wrist[i] * 1000) @ fibre.axis[i] / fibre.scale
            sections = (
                along < -15,
                (along >= -15) & (along < 16),
                (along >= 16) & (w[:, 0] > 0.5),
                (along >= 16) & (w[:, 0] <= 0.5),
            )
            extent = np.array([length(delta[group]).max() for group in sections])
            profile_error = max(profile_error, float(abs(extent - profile[i]).max()))
            final = restored[i, :, :3]
            sample = np.column_stack((base - final, active - final, dot(normal, delta)))
            if not np.isfinite(sample).all() or abs(sample).max() * RESOLUTION >= 32767:
                raise ValueError((name, i, "invalid alternate position"))
            layer[i] = np.rint(sample * RESOLUTION).astype("<i2")
            for original, part in ((base, layer[i, :, :3]), (active, layer[i, :, 3:6])):
                decoded = final + part / RESOLUTION
                quant_error = max(quant_error, float(length(decoded - original).max()))
            samples.append(
                [float(length(active - base).max()), float(length(raw[i, :, :3] - active).max())]
            )
    finally:
        field.show_viewport = was
    if drive_error > 0.001 or profile_error > 0.0002 or quant_error > 0.00434:
        raise ValueError((name, "reference layers", drive_error, profile_error, quant_error))
    # Differences relative to the decoded pose keep all three states
    # on one coordinate system. Store temporal deltas for compression.
    steps = layer.astype("<i4")
    steps[1:] = steps[1:] - steps[:-1]
    if abs(steps).max() > 32767:
        raise ValueError("Isolated motion out of range")
    checks = dict(
        components=7,
        peak_error_mm=round(quant_error, 7),
        max_recomposition_error_mm=round(drive_error, 7),
        max_skin_trace_error_mm=round(profile_error, 7),
        peak_layer_mm=np.max(samples, axis=0).round(4).tolist(),
    )
    return steps.astype("<i2"), checks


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
    layers, checks = reference_layers(
        t, cache, scene, ob, drink, w, end, keys, raw, np.concatenate((first[None], restored))
    )
    buffer = bytearray()
    for array in (first, tri, faces.astype("u1"), glass.astype("<f4"), hin, steps, layers):
        buffer.extend(array.tobytes())
        buffer.extend(bytes(-len(buffer) % 4))
    payload = zlib.compress(buffer, 6)
    dest.mkdir(parents=True, exist_ok=True)
    (dest / (name + ".bin")).write_bytes(payload)
    data = dict(
        name=name,
        layers=checks,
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
