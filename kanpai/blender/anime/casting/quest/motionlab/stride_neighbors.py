"""Evaluate the dressed walkers against one another at three times per exposure.

Includes bodies from the neck down, garments, shoes, scarf and tassels. Does
not include faces, hair, the environment, or contacts within one character.
"""

import argparse
from itertools import combinations
import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from apply_take import load, source_digest
from motion_guide import source
from stride_departure import COUNT, PLAYERS, SIGNATURE, fingerprint
from check_swing import dress
from studio import clear
from winter import scarf
from inspect_scarf import surfaces
from inspect_fives import Surface
import tailoring


def costume(scene, work, who):
    t = load(source(work, "30a", who), work)
    old = set(scene.objects)
    a = dress(scene, work, t)
    if who == "Lead":
        scarf(a, work)
    obs = sorted(
        (ob.name, ob)
        for ob in scene.objects
        if ob not in old and not ob.hide_render and ob.type == "MESH" and ob.data.polygons
    )
    pieces = surfaces(obs)
    if not all(a.surfaces[k].name in pieces for k in ("Arm.L", "Arm.R")):
        raise ValueError("Missing arms")
    shoe_name = "Almond pump." if who == "Bob" else "Shoe upper."
    if not all(any(k.startswith(shoe_name + side) for k in pieces) for side in "LR"):
        raise ValueError("Missing footwear")
    if who == "Lead" and not any(k.startswith("Trailing muffler") for k in pieces):
        raise ValueError("Missing scarf")
    print("WARDROBE", who, len(pieces), flush=True)
    return source_digest(t), pieces


def geo(pieces, graph):
    meshes = [Surface(ob, tri, graph) for ob, tri in pieces.values()]
    lo, hi = np.array([m.lo for m in meshes]), np.array([m.hi for m in meshes])
    if not (np.isfinite(lo).all() and np.isfinite(hi).all()):
        raise ValueError("Nonfinite bounds")
    return tuple(pieces), meshes, lo, hi


def check(a, b):
    names, x, lo, hi = a
    other, y, low, high = b
    # Inclusive boxes, then exact triangle overlap in world coordinates.
    possible = np.ones((len(x), len(y)), dtype=bool)
    for axis in (0, 1, 2):
        possible &= hi[:, None, axis] >= low[None, :, axis]
        possible &= lo[:, None, axis] <= high[None, :, axis]
    contacts = []
    for i, j in zip(*np.where(possible)):
        n = x[i].overlaps(y[j])
        if n:
            contacts.append([names[i], other[j], int(n)])
    return int(possible.sum()), contacts


def inspect(work, dest, stride):
    tailoring.install()
    scene = clear()
    poses, pieces = {}, {}
    for actor in PLAYERS:
        poses[actor], pieces[actor] = costume(scene, work, actor)
    if fingerprint(poses) != SIGNATURE:
        raise ValueError("Unexpected walkers")
    frames = list(range(1, COUNT + 1, stride))
    pairs = list(combinations(PLAYERS, 2))
    counts = {f"{x}/{y}": 0 for x, y in pairs}
    hits = []
    samples = 0
    for i in frames:
        for dt in (-0.175, 0.0, 0.175):
            scene.frame_set(i - (dt < 0), subframe=dt % 1)
            graph = bpy.context.evaluated_depsgraph_get()
            g = {n: geo(p, graph) for n, p in pieces.items()}
            for x, y in pairs:
                n, contacts = check(g[x], g[y])
                counts[f"{x}/{y}"] += n
                if contacts:
                    hits.append(dict(frame=i, offset=dt, actors=[x, y], surfaces=contacts))
                    print("TOUCH", i, dt, x, y, contacts[:2], flush=True)
            samples += 1
            del g
        if i == 1 or i % 6 == 0:
            print("SPACING", i, samples, len(hits), flush=True)
    report = dict(
        shot="30a",
        poses=poses,
        frame_numbers=frames,
        offsets=[-0.175, 0.0, 0.175],
        samples=samples,
        actor_pairs=len(pairs),
        meshes={n: sorted(p) for n, p in pieces.items()},
        scope="Visible body and costume meshes incl. shoes and scarf. Excludes head, hair, environment and intra-actor contacts.",
        checks=samples * sum(len(pieces[x]) * len(pieces[y]) for x, y in pairs),
        narrow_phase=counts,
        hits=hits,
    )
    dest.write_text(json.dumps(report, indent=2) + "\n")
    print("NEIGHBOURS", samples, report["checks"], sum(counts.values()), len(hits), flush=True)
    if hits:
        raise ValueError("Inspect contact rows in the report")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--stride", type=int, default=1, choices=range(1, 73))
    inspect(**vars(parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])))
