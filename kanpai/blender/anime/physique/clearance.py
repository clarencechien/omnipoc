"""Measure triangle intersections of evaluated palms and drinkware."""

import bpy
from mathutils.bvhtree import BVHTree


def collision_mesh(o, graph):
    current = o.evaluated_get(graph)
    data = current.data
    polys = [tuple(f.vertices) for f in data.polygons]
    p = [current.matrix_world @ v.co for v in data.vertices]
    return BVHTree.FromPolygons(p, polys), polys


def inspect_hand(s, graph, actor, side):
    skin = s.objects["Hand skin " + actor + side]
    hand, polys = collision_mesh(skin, graph)
    # Adjacent faces sharing a corner or an edge are expected contacts.
    crosses = [(i, j) for i, j in hand.overlap(hand) if i < j and set(polys[i]).isdisjoint(polys[j])]
    counts = {"self": len(crosses), "handle": 0, "glass": 0}
    drink = next(
        (o for o in s.objects[actor + ".Hand" + side].children if o.name.startswith("Mug")), None
    )
    if drink:
        for obj in drink.children_recursive:
            if obj.type != "MESH" or obj.hide_render:
                continue
            part = "handle" if obj.name.startswith("Handle") else "glass"
            counts[part] += len(hand.overlap(collision_mesh(obj, graph)[0]))
    if crosses and s.frame_current in (1, 64, 162):
        print("CROSS", actor, side, s.frame_current, crosses[:4], flush=True)
    return counts


def check(s, cast, frames):
    report = {actor: {side: {} for side in (".R", ".L")} for actor in cast}
    for f in frames:
        s.frame_set(f)
        graph = bpy.context.evaluated_depsgraph_get()
        for who, hands in report.items():
            for side, rows in hands.items():
                rows[f] = inspect_hand(s, graph, who, side)
    for who, hands in report.items():
        for side, samples in hands.items():
            print(
                "CONTACTS",
                who,
                side,
                {k: max(row[k] for row in samples.values()) for k in ("self", "handle", "glass")},
                flush=True,
            )
    return report
