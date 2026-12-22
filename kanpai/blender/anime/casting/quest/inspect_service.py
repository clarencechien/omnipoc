"""Check arms against dinnerware and the cake in shots 10, 26 and 27."""

import argparse
import json
from itertools import combinations
from pathlib import Path
import sys
from types import SimpleNamespace

import bpy
import numpy as np

D = Path(__file__).resolve().parent
sys.path[:0] = list(map(str, (D, D.parent, D.parent / "study")))
from actor import Actor
from celebrate import CAKE_POSITION, delivery
from rehearse import cast
from score import LENGTH
from confection import Cake
from dining import pour
from drape import costume
from inspect_fives import Surface
from inspect_scarf import surfaces
from party import BIRTHDAY_MUGS, LAST_SERVICE_FRAME, birthday_mats, service_lens
from performer import bake
from snacks import service
from studio import clear


def still_life(scene):
    """Table meshes in world space. Cake meshes are relative to their pedestal."""
    service(scene, SimpleNamespace(old=set(), birthday_service=True))
    birthday_mats()
    static = [
        o for o in scene.objects if o.name.startswith(("Evening service", "Birthday setting"))
    ]
    for x, y, angle in BIRTHDAY_MUGS:
        glass = pour((x, y, 0.817), angle)
        static.extend(
            o for o in glass.children if o.name.startswith(("Tankard", "Rim", "Handle seat"))
        )
    cake = Cake(scene, "10", None)
    groups = []
    for objects in (static, cake.root.children):
        group = surfaces((v.name, v) for v in objects if v.type == "MESH")
        graph = bpy.context.evaluated_depsgraph_get()
        groups.append({key: Surface(*v, graph) for key, v in group.items()})
    return groups


def by_digit(ob, graph):
    names = {g.index: g.name for g in ob.vertex_groups}
    indices = [[] for _ in range(5)]
    for i, v in enumerate(ob.evaluated_get(graph).data.vertices):
        best = max(v.groups, key=lambda item: item.weight, default=None)
        if best is not None and names[best.group].startswith("Finger."):
            number = int(names[best.group].split(".")[1])
            indices[number - 1].append(i)
    if not all(indices):
        raise ValueError("Missing digits")
    return indices


def compare(area, table, cake, center, name, i, events):
    """Measure world-space contacts first. Leave the area relative to the cake."""
    pairs = 0
    for group in (table, cake):
        if group is cake:
            # Use the same evaluated topology in the plate's translating frame.
            area.vertices -= center
            area.lo -= center
            area.hi -= center
            area._tree = None
        for key, other in group.items():
            pairs += 1
            count = area.overlaps(other)
            if count:
                events.append(dict(frame=i, body=name, object=key, triangle_pairs=count))
    return pairs


def guests(work, table, cake, platter):
    results = {}
    adjacent = {}
    for shot in ("10", "26", "27"):
        scene = clear()
        scene.frame_end = LENGTH[shot]
        actors = {}
        section = results[shot] = {}
        pairs = adjacent[shot] = dict(checks=0, intersections=[])
        for take in cast(work, shot):
            take.audit()
            who = take.who
            actor = Actor(who, detail=0, shot=shot).setup(["skin"])
            bake(actor, take, props=False)
            arms = surfaces((n, v) for n, v in actor.surfaces.items() if n.startswith("Arm."))
            if len(arms) != 2 or take.F != LENGTH[shot] or who in actors:
                raise ValueError("Incomplete guest animation")
            actors[who] = arms
            if who != "Host":
                section[who] = dict(
                    frames=take.F, checks=0, lowest_sample_over_boards_mm=None, intersections=[]
                )
        if len(section) != (5 if shot == "27" else 3) or ("Host" in actors) != (shot == "10"):
            raise ValueError("Missing cast at the table")
        for i in range(1, LENGTH[shot] + 1):
            scene.frame_set(i)
            graph = bpy.context.evaluated_depsgraph_get()
            center = platter[i - 1] if shot == "10" else CAKE_POSITION
            hands = {
                who: {k: Surface(*part, graph) for k, part in items.items()}
                for who, items in actors.items()
                if who != "Host" or i <= LAST_SERVICE_FRAME
            }
            for a, b in combinations(hands, 2):
                for x, one in hands[a].items():
                    for y, two in hands[b].items():
                        overlap = one.overlaps(two)
                        pairs["checks"] += 1
                        if overlap:
                            pairs["intersections"].append(
                                dict(
                                    frame=i,
                                    one=a + "/" + x,
                                    two=b + "/" + y,
                                    triangle_pairs=overlap,
                                )
                            )
            for who, row in section.items():
                for name, area in hands[who].items():
                    if who == "Lead" and shot == "10":
                        folds = area.self_hits()
                        if folds:
                            row["intersections"].append(
                                dict(frame=i, arm=name, self_intersections=folds)
                            )
                    v = area.vertices
                    above = v[np.abs(v[:, 1]) < 0.55]
                    if len(above):
                        lowest = round((float(above[:, 2].min()) - 0.721) * 1000.0, 3)
                        old = row["lowest_sample_over_boards_mm"]
                        row["lowest_sample_over_boards_mm"] = (
                            lowest if old is None else min(old, lowest)
                        )
                    row["checks"] += compare(
                        area, table, cake, center, name, i, row["intersections"]
                    )
        for who, row in section.items():
            print(
                "GUEST",
                shot,
                who,
                row["checks"],
                len(row["intersections"]),
                row["lowest_sample_over_boards_mm"],
                flush=True,
            )
        print("ARMS", shot, pairs["checks"], len(pairs["intersections"]), flush=True)
    return results, adjacent


def clip_margin(area, camera):
    """Minimum margin for each triangle cut by the lens near plane.

    Each straddling triangle forms one line segment in the plane. At least
    one of the four view boundaries must leave both ends outside the image.
    Measure in world units for a pinhole camera with a 36 mm horizontal film gate.
    """
    eye, target, lens, near = camera
    forward = target - eye
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, [0.0, 0.0, 1.0])
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    q = area.vertices - eye
    d = q @ forward - near
    if d.min() >= 0 or d.max() < 0:
        return np.inf
    faces = np.asarray(area.tri.polys)
    inside = d[faces] >= 0
    section = faces[inside.any(axis=1) & ~inside.all(axis=1)]
    if not len(section):
        return np.inf
    a = section.ravel()
    b = section[:, [1, 2, 0]].ravel()
    mask = (d[a] >= 0) != (d[b] >= 0)
    a, b = a[mask], b[mask]
    points = q[a] + (q[b] - q[a]) * (d[a] / (d[a] - d[b]))[:, None]
    span = near * 18.0 / lens
    x = points @ right
    y = points @ up
    margin = np.stack([x, -x, y, -y], axis=1) - span * np.array([1.0, 1.0, 9.0 / 16.0, 9.0 / 16.0])
    return float(margin.reshape(-1, 2, 4).min(axis=1).max(axis=1).min())


def run(work, dest):
    scene = clear()
    take = delivery(work)
    take.audit()
    scene.frame_end = take.F
    actor = Actor(take.who, detail=0, shot=take.shot).setup(["skin", "clothes"])
    bake(actor, take, props=False)
    costume(scene, actor, work)
    arms = surfaces(
        (key, v)
        for key, v in actor.surfaces.items()
        if key.startswith(("Arm.", "Indigo sleeve", "Inside turn-up"))
    )
    table, cake = still_life(scene)
    if len(arms) != 6 or len(table) != 27 or len(cake) != 14:
        raise ValueError(("Incomplete serving geometry", len(arms), len(table), len(cake)))
    plate = next(v for k, v in cake.items() if "Arita | bone" in k)
    digit_indices = {}
    events = []
    gap = {}
    minimum = 100.0
    margin = np.inf
    pairs = 0
    grips = 0
    for i in range(1, LAST_SERVICE_FRAME + 1):
        scene.frame_set(i)
        graph = bpy.context.evaluated_depsgraph_get()
        center = take.platter[i - 1]
        held = take.u[i - 1] <= 0.207
        if held:
            grips += 1
        for name, (ob, tri) in arms.items():
            area = Surface(ob, tri, graph)
            margin = min(margin, clip_margin(area, service_lens(i, center)))
            # The lacquered cherry boards reach 721 mm in the original set.
            minimum = min(minimum, float(area.lo[2]) - 0.721)
            if name.startswith("Arm."):
                folds = area.self_hits()
                if folds:
                    events.append(dict(frame=i, arm=name, self_intersections=folds))
            pairs += compare(area, table, cake, center, name, i, events)
            if name.startswith("Arm.") and held:
                if name not in digit_indices:
                    digit_indices[name] = by_digit(ob, graph)
                    gap[name] = []
                gap[name].append(
                    [
                        min(plate.tree().find_nearest(q)[3] for q in area.vertices[idx])
                        for idx in digit_indices[name]
                    ]
                )
        if i % 10 == 0:
            print("EDIT", i, flush=True)
    bounds = {k: np.round(np.max(frames, axis=0) * 1000.0, 3).tolist() for k, frames in gap.items()}
    report = dict(
        shot="10",
        visible=LAST_SERVICE_FRAME,
        carried=grips,
        checks=pairs,
        near_plane_margin_mm=round(margin * 1000, 3),
        lowest_clearance_over_boards_mm=round(minimum * 1000, 3),
        maximum_digit_gap_upper_bounds_mm=bounds,
        intersections=events,
    )
    report["guests"], report["arm_pairs"] = guests(work, table, cake, take.platter)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print("SERVING", pairs, grips, "HITS", len(events), "GAPS", bounds, flush=True)
    if (
        events
        or margin < 0.006
        or minimum < 0
        or len(bounds) != 2
        or any(max(row) > 1.0 for row in bounds.values())
    ):
        raise ValueError("Inspect the supporting fingers, serving sleeves and tray")
    for shot, items in report["guests"].items():
        if report["arm_pairs"][shot]["intersections"]:
            raise ValueError(("Arms of adjacent diners", shot))
        for who, checks in items.items():
            if checks["intersections"] or (checks["lowest_sample_over_boards_mm"] or 0) < 0:
                raise ValueError(("Review birthday table", shot, who))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    run(args.work, args.out)
