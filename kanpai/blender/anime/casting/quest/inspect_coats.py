"""Check the trousers against both layers of each seated coat front.

Use Blender to evaluate the animated meshes, including the garment solver,
subdivision and thickness. This test does not render pictures or use Modal.
"""

import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

import bpy

D = Path(__file__).resolve().parent
sys.path[:0] = list(map(str, (D, D.parent, D.parent / "study")))
from actor import Actor
from drape import costume
from inspect_hands import Triangles
from performer import bake
from rehearse import COVERED, cast
from studio import clear


def inspect(work, take):
    scene = clear()
    scene.frame_end = take.F
    take.audit()
    # Face and hair do not feed the fabric solver. Keep both fabric layers.
    actor = Actor(take.who, detail=0, shot=take.shot).setup(("skin", "clothes"))
    bake(actor, take, props=False)
    costume(scene, actor, work)
    meshes = {"trousers": actor.surfaces["Trousers"]}
    for tag in (".L", ".R"):
        front = actor.surfaces["Coat forepart" + tag]
        meshes["outer" + tag] = front
        meshes["lining" + tag] = bpy.data.objects["Lining | " + front.name]
    for ob in meshes.values():
        for mod in ob.modifiers:
            if mod.type == "SUBSURF":
                mod.levels = mod.render_levels

    geometry = defaultdict(Triangles)
    events = []
    pairs = 0
    for frame in range(1, take.F + 1):
        scene.frame_set(frame)
        graph = bpy.context.evaluated_depsgraph_get()

        def tree(key):
            poly = geometry[key]
            return poly.tree(poly.read(meshes[key], graph))

        legs = tree("trousers")
        for key in meshes:
            if key == "trousers":
                continue
            pairs += 1
            hits = tree(key).overlap(legs)
            if hits:
                events.append(dict(frame=frame, panel=key, triangle_pairs=len(hits)))
    return dict(frames=take.F, surface_pairs=pairs, intersections=events)


def run(work, report, shots):
    data = {}
    for shot in shots:
        results = {}
        for take in cast(work, shot):
            if take.seated and take.who in ("Lead", "Junior", "Senior"):
                item = inspect(work, take)
                results[take.who] = item
                print(
                    "COAT",
                    shot,
                    take.who,
                    item["surface_pairs"],
                    len(item["intersections"]),
                    flush=True,
                )
        if not results:
            raise ValueError(f"No seated suits in {shot}")
        data[shot] = results
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(json.dumps(data, indent=2) + "\n")
    if any(r["intersections"] for group in data.values() for r in group.values()):
        raise ValueError("Inspect the flagged frames in " + str(report))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("report", type=Path)
    p.add_argument("shots", nargs="+", choices=sorted(COVERED))
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    run(args.work, args.report, args.shots)
