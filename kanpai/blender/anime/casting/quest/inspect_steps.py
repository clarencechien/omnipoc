"""Sample evaluated shoe soles, heels and stance motion against the set.

Run in Blender after preparing the Casting motions. The platform and alley
tests use the raised surfaces as height limits, not individual bevels.
"""

import argparse
import json
import sys
from pathlib import Path

import bpy
import numpy as np

D = Path(__file__).resolve().parent
sys.path[:0] = list(map(str, (D, D.parent, D.parent / "study")))
from actor import Actor
from inspect_hands import Triangles
from joints import point
from lasts import pair
from performer import bake
from rehearse import cast
from studio import clear


def elevation(shot, vertices):
    x, y = vertices[:, 0], vertices[:, 1]
    if shot == "22":
        # line.platform, from the stone towards the train. Use the tops
        # of the tactile bumps even in the gaps between studs.
        z = np.full(len(x), -0.0025)
        z[abs(y + 0.247) <= 0.176] = 0.0106
        z[abs(y - 0.077) <= 0.0105] = 0.0057
        z[abs(y - 0.181) <= 0.0365] = 0.004
        return z
    if shot == "23":
        return -0.002
    if shot == "30a":
        # alley.build_street. Highest paver, grate bars and stone edging.
        z = np.full(len(x), 0.0035)
        z[abs(abs(x) - 2.017) <= 0.0775] = 0.019
        z[abs(abs(x) - 2.23) <= 0.115] = 0.1055
        return z
    raise ValueError(shot)


def soles(scene, take):
    take.audit()
    actor = Actor(take.who, shot=take.shot)
    bake(actor, take, props=False)
    before = set(scene.objects)
    pair(actor)
    groups = {".L": [], ".R": []}
    for ob in scene.objects:
        if ob in before or ob.type != "MESH":
            continue
        if not ob.name.startswith(("Outsole", "Stacked heel", "Louis heel", "Arch")):
            continue
        bone = ob.vertex_groups[0].name
        if not bone.startswith("Foot."):
            raise ValueError((ob.name, bone))
        for mod in ob.modifiers:
            if mod.type == "SUBSURF":
                mod.levels = mod.render_levels
        groups[bone[-2:]].append((ob, Triangles()))
    if any(len(v) != 2 for v in groups.values()):
        raise ValueError("Missing heel or sole")
    return groups


def measure(take):
    scene = clear()
    scene.frame_end = take.F
    groups = soles(scene, take)
    gap = np.empty((take.F, 2))
    slip = []
    previous = {}
    for i in range(take.F):
        scene.frame_set(i + 1)
        g = bpy.context.evaluated_depsgraph_get()
        for j, objects in enumerate(groups.values()):
            v = np.concatenate(
                [
                    point(np.asarray(ob.evaluated_get(g).matrix_world), tri.read(ob, g))
                    for ob, tri in objects
                ]
            )
            dz = v[:, 2] - elevation(take.shot, v)
            gap[i, j] = 1000 * dz.min()
            # Follow exactly the same vertex one frame later. The lowest
            # vertex itself changes as the shoe rolls from heel to toe.
            if i and max(gap[i, j], gap[i - 1, j]) < 3.0:
                k, xy = previous[j]
                slip.append(1000 * np.linalg.norm(v[k, :2] - xy))
            k = int(dz.argmin())
            previous[j] = k, v[k, :2].copy()
    z = gap.min(1)
    if not slip or not np.isfinite(gap).all():
        raise ValueError("No usable foot contacts")
    return dict(
        frames=take.F,
        minimum_clearance_mm=round(float(z.min()), 3),
        peak_lower_shoe_gap_mm=round(float(z.max()), 3),
        frames_with_both_shoes_above_3mm=int((z >= 3.0).sum()),
        adjacent_planted_samples=len(slip),
        planted_motion_p95_mm=round(float(np.percentile(slip, 95)), 3),
        peak_planted_motion_mm=round(float(max(slip)), 3),
    )


def run(work, dest):
    data = {}
    for shot, count in (("22", 1), ("23", 1), ("30a", 5)):
        section = data[shot] = {}
        for t in cast(work, shot):
            section[t.who] = measure(t)
            print("CHECK", shot, t.who, section[t.who], flush=True)
        if len(section) != count:
            raise ValueError(("Incomplete cast", shot))
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    for shot, section in data.items():
        for name, d in section.items():
            # The short dash on the platform has an airborne phase.
            max_gap = 25.0 if shot == "22" else 3.0
            if (
                d["minimum_clearance_mm"] < 0
                or d["peak_lower_shoe_gap_mm"] > max_gap
                or d["peak_planted_motion_mm"] > 3.0
            ):
                raise ValueError(("Review foot contact", shot, name))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    run(args.work, args.out)
