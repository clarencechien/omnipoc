"""Open each portable head in a fresh scene. Check topology and evaluated controls."""

import json
import sys
from pathlib import Path
import bpy
import bmesh

CAST = ("Lead", "Junior", "Senior", "Bob", "Pony", "Host")


def check(path, name):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    scene = bpy.context.scene
    assert scene.camera and scene.camera.location.length > 7
    heads = scene.collection.children["Portrait " + name].objects
    controls = heads["Face controls"]
    assert controls["portrait"] == name
    face = heads["Head / oral loops"]
    bm = bmesh.new()
    bm.from_mesh(face.data)
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
    rec = {
        "vertices": len(bm.verts),
        "faces": len(bm.faces),
        "mouth_and_face_closed": True,
        "locks": sum(o.name.startswith("Groom / sweep") for o in heads),
    }
    bm.free()
    keys = face.data.shape_keys.key_blocks
    assert rec["locks"] > 5
    for f, value in enumerate([0.0, 0.5, 1.0, 0.0]):
        for k in ("smile", "jaw", "round", "wide", "brows", "blink", "look_up", "look_x"):
            controls[k] = value
        controls.update_tag()
        scene.frame_set(f + 1)
        for label in ("jaw", "round", "wide", "Cheek raise and smile"):
            assert abs(keys[label].value - value) < 1e-4, (name, label)
        for side in ("L", "R"):
            for lid in ("Upper lid", "Lower lid", "Lash line"):
                steps = heads[lid + "." + side].data.shape_keys.key_blocks
                expected = round(6 * value)
                for i in range(1, 7):
                    assert abs(steps["Closed " + str(i)].value - float(i == expected)) < 1e-4
            assert abs(heads["Eye." + side].rotation_euler.x + 0.21 * value + 0.017) < 1e-4
        assert abs(heads["Lower arcade"].location.z + 0.144 * value) < 1e-4
        assert abs(heads["Brow arch"].location.z - 0.036 * value) < 1e-4
    rec["control_test"] = [0, 0.5, 1, 0]
    return rec


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :]
    work = Path(args[0]).resolve()
    report = {}
    for name in args[1:] or CAST:
        report[name] = check(work / name / (name + ".blend"), name)
        print(name, report[name], flush=True)
    if len(args) == 1:
        (work / "models.json").write_text(json.dumps(report))
