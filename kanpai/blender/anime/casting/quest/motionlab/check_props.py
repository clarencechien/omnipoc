"""Blender checks of the moving case, clothing and the departing scarf."""

import argparse
import json
import sys
from pathlib import Path

import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from apply_take import treatment

# Hooks must precede inspect_scarf's import of gait.homeward.
treatment(None, materials=False)
from actor import Actor
from commute import riverwalk
from drape import costume
from inspect_fives import Surface
from inspect_scarf import run, surfaces
from line import bag
from performer import bake
from studio import clear


def case(work):
    s = clear()
    t = riverwalk(work)
    s.frame_end = t.F
    a = Actor(t.who, detail=0.84, shot=t.shot).setup(["skin", "clothes"])
    bake(a, t, props=False)
    costume(s, a, work)
    prop = bag()
    cloth = surfaces((k, ob) for k, ob in a.surfaces.items() if not k.startswith("Nail "))
    if "Trousers" not in cloth or "Set sleeve.R" not in cloth:
        raise ValueError("Missing costume")
    pieces = surfaces((ob.name, ob) for ob in prop.children)
    if len(pieces) < 3:
        raise ValueError("Missing case parts")
    events, checks = [], 0
    print("CASE", list(pieces), list(cloth), flush=True)
    for i in range(t.F):
        prop.matrix_world = Matrix(t.case[i].tolist())
        s.frame_set(i + 1)
        graph = bpy.context.evaluated_depsgraph_get()
        parts = {k: Surface(ob, tri, graph) for k, (ob, tri) in pieces.items()}
        for k, (ob, tri) in cloth.items():
            fabric = Surface(ob, tri, graph)
            for name, piece in parts.items():
                if k == "Arm.R" and "Full grain" in name:
                    # The right fingers intentionally meet the grip.
                    continue
                checks += 1
                hits = piece.overlaps(fabric)
                if hits:
                    events.append(dict(frame=i + 1, piece=name, other=k, pairs=hits))
    report = dict(
        frames=t.F,
        pairs=checks,
        case=list(pieces),
        surfaces=list(cloth),
        excluded="Arm.R against Full grain leather, includes grip",
        intersections=events,
    )
    (work / "case.json").write_text(json.dumps(report, indent=2) + "\n")
    print("CASE TEST", checks, len(events), flush=True)
    if events:
        raise ValueError("Briefcase intersects costume")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("prop", choices=["case", "scarf", "table"])
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.prop == "case":
        case(args.work)
    elif args.prop == "scarf":
        run(args.work, args.work / "scarf.json")
    else:
        from inspect_service import run as service

        service(args.work, args.work / "service-applause.json")
