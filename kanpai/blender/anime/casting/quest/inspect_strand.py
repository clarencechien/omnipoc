"""Inspect the pinching hand and the single featured strand in shot 24."""

import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

D = Path(__file__).resolve().parent
sys.path[:0] = list(map(str, (D, D.parent, D.parent / "study")))
from actor import Actor
from inspect_fives import Surface
from inspect_hands import Triangles
from morning import WhiteHair
from performer import bake
from studio import clear
from vanity import silver


def fingertip_faces(ob, graph, polys):
    groups = {
        ob.vertex_groups["Finger." + str(d) + ".3.L"].index: name
        for d, name in [(1, "thumb"), (2, "index")]
    }
    labels = []
    for vertex in ob.evaluated_get(graph).data.vertices:
        g = max(vertex.groups, key=lambda q: q.weight, default=None)
        labels.append(groups.get(g.group) if g else None)
    return {
        name: [face for face in polys if all(labels[v] == name for v in face)]
        for name in groups.values()
    }


def run(work, dest):
    scene = clear()
    t = silver(work)
    t.audit()
    scene.frame_end = t.F
    a = Actor(t.who, shot=t.shot, detail=0).setup(["skin"])
    bake(a, t, props=False)
    strand = WhiteHair(t)
    arm = a.surfaces["Arm.L"]
    for ob in (arm, strand.mesh):
        for m in ob.modifiers:
            if m.type == "SUBSURF":
                m.levels = m.render_levels
    A, B = Triangles(), Triangles()
    events = []
    gaps = {"thumb": [], "index": []}
    tips = None
    for i in range(t.F):
        scene.frame_set(i + 1)
        strand.goto(i)
        g = bpy.context.evaluated_depsgraph_get()
        hand = Surface(arm, A, g)
        hair = Surface(strand.mesh, B, g)
        self_hits = hand.self_hits()
        hits = hand.overlaps(hair)
        if self_hits or hits:
            events.append(dict(frame=i + 1, hand_self=self_hits, strand=hits))
        if t.u[i] < 0.336:
            continue
        if tips is None:
            tips = fingertip_faces(arm, g, A.polys)
        # Test the section inside the pinch against each distal pad
        # separately. A single nearest surface could miss a floating tip.
        sample = hair.vertices[np.linalg.norm(hair.vertices - t.tip[i], axis=1) < 0.008]
        vertices = hand.vertices.tolist()
        for digit, faces in tips.items():
            tree = BVHTree.FromPolygons(vertices, faces, all_triangles=True)
            gap = min(tree.find_nearest(p)[3] for p in sample)
            gaps[digit].append(1000.0 * gap)
    bounds = {digit: round(max(values), 3) for digit, values in gaps.items()}
    result = dict(
        shot=t.shot,
        frames=t.F,
        closed_frames=len(gaps["thumb"]),
        peak_pad_gap_upper_bound_mm=bounds,
        intersections=events,
    )
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print("STRAND", result["frames"], result["closed_frames"], bounds, len(events), flush=True)
    if events or max(bounds.values()) > 0.5:
        raise ValueError("Review the white hair in the pinching fingers")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    run(args.work, args.out)
