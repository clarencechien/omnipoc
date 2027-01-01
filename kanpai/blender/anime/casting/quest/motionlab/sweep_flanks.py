"""Check the two nearest neighbours of the central guest during the jump.

Blender -- WORK OUTPUT [--pair Junior|Senior] [--ticks 1 65 ...].
All meshes are read through the active camera clock in world space. The
edge of the shirt and the cuff turnback are independent collision surfaces.
"""

from itertools import product
from pathlib import Path
import argparse, json, sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sweep_stage as stage
from score import LENGTH

NEAR = {"Junior": (".R", ".L"), "Senior": (".L", ".R")}
WEAR = ("Arm", "Set sleeve", "Sleeve hem", "Barrel cuff", "Shirt sleeve lining", "inside", "edge")


def layers(other):
    from sweep_tankard import PARTS

    # Only the hand beside Junior is carrying a glass.
    return list(WEAR) + (list(PARTS) if other == "Junior" else [])


def fit(work, scene, take, tag):
    from actor import Actor
    from drape import costume
    from glassware import Stein
    from performer import bake
    from inspect_hands import Triangles
    from sweep_foldcheck import part
    from sweep_tankard import parts, PARTS

    stage.prepare(take, work)
    with stage.sleeve.pattern():
        a = Actor(take.who, detail=1, shot=take.shot).setup(["skin", "clothes"])
        bake(a, take, props=False)
        costume(scene, a, work)
        stage.finish(a)
    mesh = {k: a.surfaces[k + tag] for k in WEAR[:-2]}
    mesh["inside"] = part(a, "Lining | Set sleeve" + tag)
    mesh["edge"] = a.cuff_edges[tag]
    if tag in take.props:
        if (take.who, tag) != ("Lead", ".R"):
            raise ValueError("Check the hand closest to Lead")
        parent = a.drinks[tag]
        Stein(a, take, tag, parent)
        pieces = parts(parent)
        # The two handle seats have separate meshes and a shared base name.
        for i, name in enumerate(PARTS):
            key = next(k for k in pieces if k.split(".")[0] == name)
            mesh[f"{name}#{i}"] = pieces.pop(key)
    for ob in mesh.values():
        for modifier in ob.modifiers:
            if modifier.type == "SUBSURF":
                modifier.levels = modifier.render_levels
    selected = set(mesh.values())
    for ob in a.rig.children:
        if ob.type == "MESH" and ob not in selected:
            ob.hide_set(True)
    return {k: (ob, Triangles()) for k, ob in mesh.items()}


def inspect(work, other, ticks):
    import bpy
    from inspect_fives import Surface, near_contact
    from studio import clear
    from sweep_audit import takes

    scene = clear()
    scene.frame_end = LENGTH["21"]
    team = {t.who: t for t in takes(work, "21")}
    sides = NEAR[other]
    groups = [
        fit(work, scene, team[name], s) for name, s in zip(("Lead", other), sides, strict=True)
    ]
    probes = 0
    hits = []
    near = []
    for i in ticks:
        scene.frame_set(i)
        g = bpy.context.evaluated_depsgraph_get()
        first, second = [{k: Surface(*obs, g) for k, obs in group.items()} for group in groups]
        for x, y in product(first, second):
            a, b = first[x], second[y]
            probes += 1
            if overlap := a.overlaps(b):
                hits.append([i, x, y, overlap])
                if len(hits) < 6:
                    print("FLANK CONTACT", other, hits[-1], flush=True)
            if x == "Set sleeve" and y == "Set sleeve":
                gap = near_contact(a, b)
                if gap is not None:
                    near.append([i, gap])
        if i % 25 == 0:
            print("NEIGHBOUR", other, i, probes, len(hits), flush=True)
    return dict(
        arms=list(sides),
        layers=[[k.split("#")[0] for k in group] for group in groups],
        frames=len(ticks),
        ticks=[min(ticks), max(ticks)],
        tests=probes,
        overlap=hits,
        outer_near_mm=near,
    )


def check(report):
    count = 0
    n = LENGTH["21"]
    if set(report) != set(NEAR):
        raise ValueError("Check both sides of Lead")
    for who, sides in NEAR.items():
        r = report[who]
        tests = n * len(layers(who)) * len(WEAR)
        if (
            r["arms"] != list(sides)
            or r["layers"] != [layers(who), list(WEAR)]
            or r["frames"] != n
            or r["ticks"] != [1, n]
            or r["tests"] != tests
            or r["overlap"]
        ):
            raise ValueError((who, "Check the neighbouring sleeves in the jump"))
        last = 0
        for frame, gap in r["outer_near_mm"]:
            if (
                type(frame) is not int
                or not last < frame <= n
                or type(gap) not in (int, float)
                or not 0 <= gap <= 20
            ):
                raise ValueError("Recheck distances between neighbouring jackets")
            last = frame
        count += tests
    return count


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--pair", choices=NEAR)
    p.add_argument("--ticks", nargs="+", type=int)
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    ticks = a.ticks or range(1, LENGTH["21"] + 1)
    data = {k: inspect(a.work, k, ticks) for k in ([a.pair] if a.pair else NEAR)}
    with a.output.open("x") as f:
        json.dump(data, f, indent=2, allow_nan=False)
        f.write("\n")
    if not a.pair and not a.ticks:
        print("CHECKED", check(data))
