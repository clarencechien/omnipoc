"""Run in background Blender on the actual saved files."""

from pathlib import Path
import sys, json
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from beats import TAKES, timing, FPS
from voice import SCORE


def geometry(ob, transform):
    mesh = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    values = np.empty((len(mesh.vertices), 3), "f")
    mesh.vertices.foreach_get("co", values.ravel())
    mat = np.array(transform @ ob.matrix_world)
    return mesh, values @ mat[:3, :3].T + mat[:3, 3]


def triangles(o, transform):
    mesh, verts = geometry(o, transform)
    return BVHTree.FromPolygons(verts, [p.vertices[:] for p in mesh.polygons])


def check(cut):
    s = bpy.context.scene
    off, n = timing(cut)
    assert (s.name, s.frame_start, s.frame_end, s.render.fps) == (cut, 1, n, FPS)
    strip = s.sequence_editor.sequences["Toast"]
    assert strip.sound.packed_file and strip.frame_final_duration == n
    assert any(im.packed_file and im.name.startswith(cut + ".jpg") for im in bpy.data.images)
    face = s.objects["Face"]
    chest = s.objects["Breath"]
    h = s.objects["Head turn"]
    counts = {o.name: len(o.data.curves) for o in h.children if o.type == "CURVES"}
    garments = ["Blazer", "Loose blade", "Lapel", "Lapel.001"]
    if cut == "30b":
        garments.append("Scarf end")
    for name in garments:
        assert len(s.objects[name].data.shape_keys.key_blocks) == n + 1
    face.modifiers["Finish"].show_viewport = False
    s.frame_set(1)
    rest = chest.matrix_world.inverted()
    fixed = {
        name: triangles(s.objects[name], rest)
        for name in ("Collar", "Collar.001", "Shirt stand", "Back collar", "Four in hand")
    }
    for ob in s.objects:
        if ob.name.split(".")[0] == "Scarf":
            fixed[ob.name] = triangles(ob, rest)
    mesh = face.data
    indices = np.empty(len(mesh.loops), dtype=np.int32)
    mesh.loops.foreach_get("vertex_index", indices)
    assert len(indices) == len(mesh.polygons) * 4
    indices = indices.reshape(-1, 4)
    lips = []
    eyes = []
    hits = []
    shoulders = []
    for f in range(1, n + 1):
        s.frame_set(f)
        local = chest.matrix_world.inverted()
        _, pts = geometry(face, local)
        assert np.isfinite(pts).all()
        lower = (pts[:, 2] < -205)[indices].any(axis=1)
        jaw = BVHTree.FromPolygons(pts, indices[lower].tolist())
        blade = triangles(s.objects["Loose blade"], local)
        layers = {**fixed, **{x: triangles(s.objects[x], local) for x in ("Lapel", "Lapel.001")}}
        for name, tree in layers.items():
            if jaw.overlap(tree):
                hits.append((f, "jaw", name))
            if bool(blade.overlap(tree)) != (name == "Four in hand"):
                hits.append((f, "blade", name))
        _, cloth = geometry(s.objects["Blazer"], local)
        assert np.isfinite(cloth).all()
        shoulders.append([float(cloth[cloth[:, 0] * sign > 308, 2].max()) for sign in (-1, 1)])
        _, data = geometry(face, face.matrix_world.inverted())

        def aperture(k, end):
            ring = data[end - k : end if end else None]
            ids = np.arange(1, k // 2)
            delta = ring[ids, 2] - ring[-ids, 2]
            assert delta.min() > -0.01, (f, k, delta.min())
            return round(float(delta.max()), 4)

        lips.append(aperture(168, 0))
        eyes.append(max(aperture(116, -16 * (168 + side * 116)) for side in (0, 1)))
    closures = []
    for onset, cue, phon in SCORE[cut]:
        i = round(onset * FPS) - off
        if phon == "P" and 0 <= i < n:
            best = min(range(max(0, i - 1), min(n, i + 2)), key=lips.__getitem__)
            closures.append((cue, best + 1, lips[best]))
    info = dict(
        cut=cut,
        count=n,
        curves=sum(counts.values()),
        shoulder_range_mm=(np.ptp(shoulders, axis=0) * 0.5).round(2).tolist(),
        contacts=hits,
        blinks=min(eyes),
        closures=closures,
    )
    print(json.dumps(info), flush=True)
    return info


if __name__ == "__main__":
    folder = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    stats = []
    for cut in TAKES:
        bpy.ops.wm.open_mainfile(filepath=str(folder / (cut + ".blend")), load_ui=False)
        stats.append(check(cut))
    assert not any(x["contacts"] for x in stats)
    assert all(x["blinks"] < 0.01 for x in stats)
    assert all(gap < 0.1 for x in stats for _, _, gap in x["closures"])
