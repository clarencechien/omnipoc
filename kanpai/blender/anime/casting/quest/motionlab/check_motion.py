"""Extract rigid sole samples and check deformed geometry inside Blender."""

from pathlib import Path
import argparse
import json
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from motion_guide import CAST, source
from inspect_steps import soles, measure
from joints import point
from studio import clear


def extract(work):
    shoes = {}
    for who in CAST["30a"]:
        scene = clear()
        t = source(work, "30a", who)
        scene.frame_end = t.F
        pieces = soles(scene, t)
        scene.frame_set(1)
        graph = bpy.context.evaluated_depsgraph_get()
        for side, meshes in pieces.items():
            v = np.concatenate(
                [
                    point(np.asarray(ob.evaluated_get(graph).matrix_world), tri.read(ob, graph))
                    for ob, tri in meshes
                ]
            )
            bone = "Foot" + side
            rotation = t.world[0, :3, :3] @ t.R[bone][0]
            local = (v - t.world_at(bone)[0]) @ rotation
            shoes[who + side] = local
        print("SOLES", who, len(local), local.min(0), local.max(0))
    np.savez_compressed(work / "soles.npz", **shoes)


def run(work, shot):
    from apply_take import load

    results = {}
    for who in CAST[shot]:
        t = load(source(work, shot, who), work)
        results[who] = measure(t)
        print("CHECK", shot, who, results[who], flush=True)
    (work / ("check-" + shot + ".json")).write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("mode", choices=["soles", *CAST])
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.mode == "soles":
        extract(args.work)
    else:
        run(args.work, args.mode)
