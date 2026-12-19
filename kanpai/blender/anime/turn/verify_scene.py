"""Reopen the fitted files and inspect the assembled garment throughout the take."""

import bpy, bmesh, sys, json
from pathlib import Path
import numpy as np


def check(path):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    scene = bpy.context.scene
    jackets = {}
    actors = {}
    for rig in scene.objects:
        if rig.type != "ARMATURE":
            continue
        who = rig.name[4:]
        jacket = scene.objects["Suit " + who]
        # Inspect the live mesh immediately after welding. Subdivision would
        # quadruple the edge count and obscure an open seam.
        for mod in jacket.modifiers:
            if mod.type != "NODES":
                mod.show_viewport = False
        jackets[who] = jacket
        coat = next(
            o for o in scene.objects[who + ".Spine"].children if o.name.startswith("Tailoring")
        )
        assert "Weft" in coat.data.uv_layers
        mat = coat.active_material
        tex = next(n.image for n in mat.node_tree.nodes if n.type == "TEX_IMAGE")
        assert tex.packed_file and tex.packed_file.size > 100000
        assert scene.objects["Crown " + who].type == "MESH"
        actors[who] = dict(
            bitmap_bytes=tex.packed_file.size,
            flipped_edges=0,
            bad_boundary_frames=[],
            extra_edges=0,
        )
    for f in range(1, scene.frame_end + 1):
        scene.frame_set(f)
        deps = bpy.context.evaluated_depsgraph_get()
        for who, o in jackets.items():
            row = actors[who]
            bm = bmesh.new()
            bm.from_object(o, deps)
            row["flipped_edges"] += sum(e.is_manifold and not e.is_contiguous for e in bm.edges)
            row["extra_edges"] += sum(not e.is_manifold and not e.is_boundary for e in bm.edges)
            if sum(e.is_boundary for e in bm.edges) != 36:
                row["bad_boundary_frames"].append(f)
            bm.free()
    print(scene.name, scene.frame_end, actors, flush=True)
    return dict(frames=scene.frame_end, actors=actors)


if __name__ == "__main__":
    root, *cuts = sys.argv[sys.argv.index("--") + 1 :]
    root = Path(root).resolve()
    for cut in cuts:
        data = check(root / "fitted" / (cut + ".blend"))
        (root / (cut + "-seams.json")).write_text(json.dumps(data, indent=2) + "\n")
        assert all(
            not v["flipped_edges"] and not v["extra_edges"] and not v["bad_boundary_frames"]
            for v in data["actors"].values()
        )
