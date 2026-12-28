"""Blender. Narrow-phase shoe contact check of the two nearest walkers."""

import argparse
import json
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from motion_guide import source
from apply_take import load, source_digest
from studio import clear
from actor import Actor
from performer import bake
from inspect_scarf import surfaces
from inspect_fives import Surface
from lasts import pair


def shoe_meshes(scene, t):
    a = Actor(t.who, shot=t.shot)
    bake(a, t, props=False)
    old = set(scene.objects)
    pair(a)
    return surfaces((ob.name, ob) for ob in scene.objects if ob not in old)


def run(work, dest, expect_hits=False):
    scene = clear()
    scene.frame_end = 72
    feet = {}
    digests = {}
    for who in ("Lead", "Pony"):
        t = load(source(work, "30a", who), work)
        digests[who] = source_digest(t)
        feet[who] = shoe_meshes(scene, t)
        print("SHOES", who, len(feet[who]), flush=True)
        if len(feet[who]) < 6:
            raise ValueError("Incomplete shoes")
    hits = []
    tests = 0
    for i in range(1, 73):
        scene.frame_set(i)
        g = bpy.context.evaluated_depsgraph_get()
        a, b = [
            {k: Surface(ob, tri, g) for k, (ob, tri) in pieces.items()} for pieces in feet.values()
        ]
        contacts = []
        for name, left in a.items():
            for key, right in b.items():
                tests += 1
                n = left.overlaps(right)
                if n:
                    contacts.append([name, key, n])
        if contacts:
            hits.append(dict(frame=i, pairs=contacts))
    report = dict(
        shot="30a",
        frames=72,
        poses=digests,
        checks=tests,
        objects={name: sorted(pieces) for name, pieces in feet.items()},
        intersecting_frames=[h["frame"] for h in hits],
        hits=hits,
    )
    dest.write_text(json.dumps(report, indent=2) + "\n")
    print("SHOE TEST", tests, report["intersecting_frames"], flush=True)
    if bool(hits) != expect_hits:
        raise ValueError("Unexpected shoe contact test result")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--expect-hits", action="store_true")
    run(**vars(p.parse_args(sys.argv[sys.argv.index("--") + 1 :])))
