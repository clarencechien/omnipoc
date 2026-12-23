"""Compare the two 28d arm solves at identical 25 fps timestamps.

Run with python for kinematics. For the additional evaluated mesh checks,
run in Blender with -b -t 1 -P toast_audit.py -- WORK REPORT --surfaces.
No image render is needed.
"""

import argparse
import csv
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
Q = HERE.parent
sys.path[:0] = [str(p) for p in (HERE, Q, Q.parent, Q.parent / "study")]
from blocking import CAST
from handpose import STEIN_RADIUS, post_size
from joints import T, angle, length, mul, point
from toast_performance import performance


def sample(t, tag):
    shoulder, elbow, wrist, base = [t.at(k + tag) for k in ("Arm", "Forearm", "Wrist", "Clavicle")]
    neutral = base + mul(t.R["Chest"], t.bone("Clavicle" + tag))
    arm, forearm = elbow - shoulder, wrist - elbow
    palm = t.at("Wrist" + tag, 1) - wrist
    result = {
        "shoulder_rise_mm": (shoulder - neutral)[:, 2] * 1000,
        "shoulder_advance_mm": (neutral - shoulder)[:, 1] * 1000,
        "elbow_flex_deg": np.rad2deg(angle(arm, forearm)),
        "wrist_bend_deg": np.rad2deg(angle(forearm, palm)),
    }
    if tag in t.props:
        # A cylindrical post allows the old grip to revolve around it.
        # The mesh test measures fingertip clearance separately.
        prop = t.props[tag]
        anchor = mul(T(prop[:, :3, :3]), wrist - prop[:, :3, 3])
        _, height, span = post_size(t.who)
        offset = (STEIN_RADIUS + span) * (1 if tag == ".R" else -1)
        rim = point(prop, np.array([offset, 0.0, max(89.0, height + 21.2)]) * 0.001)
        result.update(
            wrist_in_handle_space_mm=length(anchor - anchor[0]) * 1000,
            rim_height_mm=rim[:, 2] * 1000,
            cup_tilt_deg=np.rad2deg(angle(prop[:, :3, 2], [0.0, 0.0, 1.0])),
            rim_acceleration_m_s2=np.r_[0.0, length(np.diff(rim, n=2, axis=0)) * 25**2, 0.0],
        )
    return result


def summary(rows):
    report = {"peak_" + key: round(float(np.max(values)), 3) for key, values in rows.items()}
    report["minimum_elbow_flex_deg"] = round(float(rows["elbow_flex_deg"].min()), 3)
    return report


def check_pair(old, new):
    # Body and original blocking are shared controls. Test each relative
    # finger rotation to include twist about the finger's long axis.
    np.testing.assert_array_equal(old.t, new.t)
    np.testing.assert_array_equal(old.world, new.world)
    measured = 0
    for key, parent in old.parents.items():
        if key.startswith("Finger."):
            np.testing.assert_allclose(
                T(old.R[parent]) @ old.R[key],
                T(new.R[parent]) @ new.R[key],
                atol=1.0e-9,
                rtol=0.0,
            )
            measured += 1
        elif not key.startswith(("Clavicle.", "Arm.", "Forearm.", "Twist.", "Wrist.")):
            np.testing.assert_array_equal(old.D[key], new.D[key])
    if measured != 30:
        raise ValueError(f"Missing finger segments in {old.who}")
    for t in (old, new):
        t.audit()
    (tag,) = new.props
    grip = sample(new, tag)
    if grip["wrist_in_handle_space_mm"].max() > 0.001:
        raise ValueError(f"Moving handle attachment on {new.who}")


def surfaces(t, tag):
    """Check the two skinned arms against the rigid cup in Blender, without rendering."""
    import bpy
    from inspect_hands import Actor, Triangles, bake, check, clear

    scene = clear()
    scene.frame_end = t.F
    actor = Actor(t.who, shot=t.shot).setup(["skin"])
    bake(actor, t, world=False)
    check(scene, actor, [1, t.F // 2, t.F], False)
    graph = bpy.context.evaluated_depsgraph_get()
    drink = actor.drinks[tag]
    trees = {}
    for part in drink.children:
        if part.name.startswith(("Tankard", "Rim", "Handle seat")):
            surface = Triangles()
            trees[part.name] = surface.tree(surface.read(part, graph))
    if not any("handle" in name for name in trees) or not any("Rim" in name for name in trees):
        raise ValueError("Missing handle or rim mesh")
    other = ".R" if tag == ".L" else ".L"
    arms = {tag: Triangles(), other: Triangles()}
    events, gaps = [], []
    # Lower bound for the non-holding hand. The distance between the
    # two bounding boxes can be smaller than the true skin-to-cup distance.
    points = np.concatenate(
        [Triangles().read(part, graph) for part in drink.children if part.name in trees]
    )
    low, high = points.min(axis=0), points.max(axis=0)
    separation = []
    for i in range(t.F):
        scene.frame_set(i + 1)
        graph = bpy.context.evaluated_depsgraph_get()
        pose = np.asarray(drink.matrix_local)
        for side, arm in arms.items():
            v = arm.read(actor.surfaces["Arm" + side], graph)
            xyz = (v - pose[:3, 3]) @ pose[:3, :3]
            if side == tag:
                gaps.append(1000 * length(xyz[:, :2]).min() - post_size(t.who)[0])
            else:
                span = np.maximum(low - xyz.max(axis=0), xyz.min(axis=0) - high)
                separation.append(1000 * float(length(np.maximum(span, 0))))
                if separation[-1] > 0:
                    continue
            hand = arm.tree(xyz)
            for name, tree in trees.items():
                hits = hand.overlap(tree)
                if hits:
                    events.append(dict(frame=i + 1, arm=side, part=name, pairs=len(hits)))
    return dict(
        frames=t.F,
        arms=list(arms),
        free_arm_box_clearance_mm=round(min(separation), 4),
        cup_parts=list(trees),
        radial_gap_mm=np.round([min(gaps), max(gaps)], 4).tolist(),
        intersections=events,
    )


def audit(work, check_surfaces=False, csv_path=None):
    actors, frames = {}, []
    for who in CAST:
        old = performance(work, who, improved=False)
        new = performance(work, who)
        check_pair(old, new)
        (tag,) = new.props
        actor = actors[who] = dict(side=tag, frames=new.F)
        for name, t in (("source", old), ("adjusted", new)):
            grip = sample(t, tag)
            free = sample(t, ".R" if tag == ".L" else ".L")
            out = actor[name] = dict(
                held=summary(grip),
                free=summary(free),
                join_error_mm=t.diagnostics["join_error_mm"],
            )
            if check_surfaces:
                out["surface"] = surfaces(t, tag)
            for i in range(t.F):
                frames.append(
                    dict(
                        actor=who,
                        frame=i + 1,
                        version=name,
                        **{k: round(float(v[i]), 5) for k, v in grip.items()},
                    )
                )
    if csv_path:
        with csv_path.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=frames[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(frames)
    return dict(
        shot="28d",
        fps=25,
        paired_frames=len(frames) // 2,
        surfaces=check_surfaces,
        measurements=[
            "Equivalent frame numbers, identical torso, head, legs and world transform.",
            "Shoulder is relative to the rest clavicle carried by the current chest.",
            "Elbow flexion is zero at extension. Wrist uses forearm to wrist-bone angle.",
            "Handle-space excursion measures wrist movement about the post from frame 1.",
            "All 30 parent-relative finger rotations checked at every frame per actor.",
            "Bounds and BVH tests cover both arms against the same actor’s rigid glass and handle.",
        ],
        actors=actors,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("work", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--surfaces", action="store_true")
    arguments = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:]
    args = parser.parse_args(arguments)
    result = audit(args.work, args.surfaces, args.csv)
    args.report.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
