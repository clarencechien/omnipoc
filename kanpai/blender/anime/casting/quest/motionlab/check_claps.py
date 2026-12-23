"""Inspect the evaluated meshes at every strike and across each take."""

import argparse
import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from motion_guide import Q
import applause
from inspect_applause import PERFORMERS
from inspect_fives import Surface, near_contact
from inspect_hands import Triangles
from actor import Actor
from performer import bake
from rehearse import cast
from studio import clear
from joints import length, angle, unit


def clearance(left, right, axis):
    """Signed separation along the common palm normal for fitting a new rig."""
    closest = 0.25
    for a, b, direction in ((left, right, -axis), (right, left, axis)):
        tree = b.tree()
        for pt in a.vertices:
            hit, normal, face, distance = tree.ray_cast(pt - 0.25 * direction, direction, 0.5)
            if hit is not None:
                closest = min(closest, distance - 0.25)
    return round(closest * 1000, 3)


def inspect(t, quick):
    s = clear()
    s.frame_end = t.F
    t.audit()
    a = Actor(t.who, detail=0, shot=t.shot).setup(["skin"])
    bake(a, t, props=False)
    arm = []
    for tag in (".L", ".R"):
        ob = a.surfaces["Arm" + tag]
        for mod in ob.modifiers:
            if mod.type == "SUBSURF":
                mod.levels = mod.render_levels
        arm.append((ob, Triangles()))
    impacts = getattr(t, "impacts", [])
    near, events = {}, []
    fitted = None
    frames = impacts if quick else range(1, t.F + 1)
    for i in frames:
        s.frame_set(i)
        graph = bpy.context.evaluated_depsgraph_get()
        left, right = (Surface(ob, tri, graph) for ob, tri in arm)
        hits = left.overlaps(right)
        if hits:
            events.append(dict(frame=i, pairs=hits))
        if not quick:
            for name, hand in zip("LR", (left, right)):
                count = hand.self_hits()
                if count:
                    events.append(dict(frame=i, arm=name, self_hits=count))
        if i in impacts:
            if fitted is None:
                fitted = clearance(left, right, t.world[i - 1, :3, :3] @ t.clap_normal[i - 1])
            near[i] = None if hits else near_contact(left, right)
    moving = np.array([i - 1 for i in impacts if i >= 5], dtype=int)
    ratios = {}
    bends = {}
    for tag in (".L", ".R"):
        wrist = t.at("Wrist" + tag)
        bends[tag] = np.round(
            np.rad2deg(angle(wrist - t.at("Forearm" + tag), t.at("Wrist" + tag, 1) - wrist)).max(),
            2,
        ).item()
        if quick and len(moving):
            fore = unit(wrist - t.at("Forearm" + tag))
            hand = unit(t.at("Wrist" + tag, 1) - wrist)
            a = np.rad2deg(angle(fore, hand))
            j = int(np.argmax(a))
            print(
                "BEND",
                t.who,
                tag,
                j + 1,
                np.round([a[j], a[moving].mean(), a[moving].max()], 1),
                np.round(hand[j] - fore[j], 3),
                flush=True,
            )
        if len(moving):
            ratios[tag] = round(float(1000 * length(wrist[moving] - wrist[moving - 4]).mean()), 2)
    print(
        "HANDS",
        t.shot,
        t.who,
        bends,
        ratios,
        len(events),
        fitted,
        list(near.values())[:3],
        flush=True,
    )
    return dict(
        frames=len(frames),
        wrist_peak_deg=bends,
        four_frame_approach_mean_mm=ratios,
        contacts_mm=near,
        first_axial_clearance_mm=fitted,
        intersections=events,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--shots", nargs="+", choices=list(PERFORMERS), default=list(PERFORMERS))
    p.add_argument("--quick", action="store_true")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    applause.install()
    out = {}
    for shot in args.shots:
        section = out[shot] = {}
        for t in cast(args.work, shot):
            if not hasattr(t, "clap_gap"):
                continue
            section[t.who] = inspect(t, args.quick)
        if set(section) != set(PERFORMERS[shot]):
            raise ValueError("Missing clapping actor")
    args.dest.write_text(json.dumps(out, indent=2) + "\n")
    if any(a["intersections"] for section in out.values() for a in section.values()):
        raise ValueError("Unexpected contacts")
