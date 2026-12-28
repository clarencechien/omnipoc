"""Check measurements with Blender's glTF exporter using the project armatures.

A small witness triangle carries the skin so no character mesh needs to leave
the process. The temporary test files are never used as character assets.
"""

from pathlib import Path
import sys
import tempfile

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cast_measure import PEOPLE, reference, spans, glb_json, skeleton
from actor import Actor, bind
from studio import clear


def validate(name, dest):
    scene = clear()
    a = Actor(name)
    witness = bpy.data.meshes.new("Witness")
    witness.from_pydata([(0, 0, 0), (0.01, 0, 0), (0, 0.01, 0)], [], [(0, 1, 2)])
    ob = bpy.data.objects.new("Witness", witness)
    scene.collection.objects.link(ob)
    ob.parent = a.rig
    bind(ob, a.rig, "Pelvis")
    bpy.context.view_layer.update()
    result = bpy.ops.export_scene.gltf(
        filepath=str(dest),
        export_format="GLB",
        export_animations=False,
        export_skins=True,
        export_def_bones=False,
        export_yup=True,
        export_cameras=False,
        export_lights=False,
    )
    if result != {"FINISHED"}:
        raise ValueError(result)
    expected = spans(reference(name)[0])
    measured = spans(skeleton(glb_json(dest)))
    worst = max(abs(measured[k] - v) * 10 for k, v in expected.items())
    print("ROUNDTRIP", name, len(measured), f"{worst:.6f} mm", flush=True)
    if worst > 0.02:
        raise ValueError("Check the glTF units or rest pose")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        for who in PEOPLE:
            validate(who, Path(tmp) / (who + ".glb"))
