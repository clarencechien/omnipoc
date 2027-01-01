"""Blender mesh checks on the baked clothes, arm surfaces and table edges.

Examples after building the motion cache and measured soles:
  blender -b --factory-startup -t 2 -P sweep_probe.py -- WORK LOG 21:Lead 21:Senior
  blender -b --factory-startup -t 2 -P sweep_probe.py -- WORK LOG 11 28a --all --table
Do not infer visibility from intersection counts alone. A skin vertex at
a concave inside seam may be covered by a second surface of the sleeve.
"""

import argparse
from pathlib import Path
import sys, json, math
from collections import Counter
from unittest.mock import patch

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_audit import takes, stage
from studio import clear
from blocks import panels
from actor import Actor
from performer import bake, check
from drape import costume
from joints import zr, unit
from sweep_table import surface, classify, crossing_mesh, may_cross


def prepare(t, work, *, dress=True, scene=None):
    if scene is None:
        scene = clear()
    elif scene.frame_end != t.F:
        raise ValueError("Use the same edit clock for both performers")
    scene.frame_end = t.F
    stage.prepare(t, work)
    with stage.sleeve.pattern():
        a = Actor(t.who, detail=1, shot=t.shot)
        if t.shot == "24":
            from morning import cotton

            a.setup(parts=("skin",))
            cotton(a)
        else:
            a.setup(parts=("skin", "clothes"))
        bake(a, t, props=False)
        costume(scene, a, work)
        stage.finish(a)
    # The shot constructors dress the working wrist after the troupe has
    # applied its shoulder keys. Standalone fittings need the same step.
    if dress and t.who == "Lead" and t.shot in ("17", "12", "28b"):
        from stage import turn_cuff

        if t.shot == "17":
            turn_cuff(a, t.roll)
        else:
            turn_cuff(a, np.ones(t.F), distance=0.058)
    # Evaluate the beauty subdivision settings, including trims.
    for ob in a.rig.children:
        for mod in ob.modifiers:
            if mod.type == "SUBSURF" and mod.render_levels != mod.levels:
                mod.levels = mod.render_levels
    check(scene, a, [1, t.F])
    return a


def arm_grain(a):
    out = {}
    for p in panels(a):
        if not p.sleeve:
            continue
        tag = p.name[-2:]
        arm = a.surfaces["Arm" + tag]
        q = arm.data.attributes.new("cut_height", "FLOAT", "POINT")
        f = np.array([v.co for v in arm.data.vertices])
        c = a.block
        level = a.art(f)[:, 2]
        frac = np.interp(level, [c.shoulder[2], c.elbow[2], c.wrist[2]], [0.0, 1.0, 2.0])
        q.data.foreach_set("value", frac.astype("f"))
        out[tag] = (arm, p.ob)
    return out


def camera(i, t):
    import finale

    # Target changes to the lead's face on the close insert. The ray is
    # cast from the actual camera rail, even when the focus changes.
    _, lens, _, _, _, _ = stage.lift_rail(finale.jump_lens)(
        i, t.u[i - 1], t.world_at("Skull", 1)[i - 1]
    )
    return Vector(lens)


def sight(a, arms, graph, i, views=True, optical=None):
    t = a.take
    for tag, (arm, sleeve) in arms.items():
        if optical is not None and (arm.hide_render or sleeve.hide_render):
            continue
        ob = arm.evaluated_get(graph)
        q = ob.data
        at = q.attributes["cut_height"]
        skin = BVHTree.FromObject(arm, graph)
        cloth = BVHTree.FromObject(sleeve, graph)
        overlap = skin.overlap(cloth)
        if not overlap:
            continue
        indices = {v for j, h in overlap for v in q.polygons[j].vertices}
        limit = 1.76 if a.suit else 0.754 if a.host else 1.035
        indices = [ix for ix in indices if 0.045 < at.data[ix].value < limit]
        if not indices:
            continue
        fabrics = [
            o
            for o in a.rig.children
            if not o.hide_render
            and o.type == "MESH"
            and o.name.startswith(
                (
                    "Coat forepart",
                    "Gathered blouse",
                    "Cardigan",
                    "Jinbei",
                    "Lining | " + sleeve.name,
                    "Shirt front",
                )
            )
        ]
        cover = [cloth] + [BVHTree.FromObject(p, graph) for p in fabrics]
        sign = 1 if tag == ".L" else -1
        r = t.R["Chest"][i - 1] if views else None
        normals = (
            [
                Vector(r @ zr(math.radians(sign * j)) @ unit([0.0, -1.0, h]))
                for h, j in [
                    (0, 0),
                    (0.1, 32),
                    (0.07, 77),
                    (0.18, 130),
                    (0.0, 179),
                    (0.66, 77),
                    (-0.52, 77),
                    (0.0, -46),
                ]
            ]
            if views
            else []
        )
        if optical is not None:
            lens, project = optical
            view = project @ ob.matrix_world
            eye = ob.matrix_world.inverted() @ lens
        else:
            eye = ob.matrix_world.inverted() @ camera(i, t) if t.shot == "21" else None
        pixels = []
        hits = Counter()
        camera_hits = []
        for ix in indices:
            point = q.vertices[ix]
            co = point.co
            directions = normals + ([(eye - co).normalized()] if eye is not None else [])
            for j, v in enumerate(directions):
                if v.dot(point.normal) < 0.01:
                    continue
                if any(b.ray_cast(co, v, 0.52)[0] is not None for b in cover):
                    continue
                if skin.ray_cast(co + v * 0.00015, v, 0.49)[0] is not None:
                    continue
                height = int(at.data[ix].value * 10)
                if j == len(normals):
                    if optical is not None:
                        x, y, z, w = view @ co.to_4d()
                        if w <= 0 or max(abs(x), abs(y), abs(z)) > w:
                            continue
                        pixels.append((round(640 * (1 + x / w)), round(360 * (1 - y / w))))
                    camera_hits.append(np.array(ob.matrix_world @ co))
                else:
                    hits[height] += 1
        bounds = None
        if camera_hits:
            bounds = [np.round(fn(camera_hits, axis=0), 5).tolist() for fn in (np.min, np.max)]
        yield dict(
            tick=i,
            side=tag,
            folds=len(overlap),
            samples=len(indices),
            outside_by_station=dict(hits),
            view_rays=sum(hits.values()),
            camera_rays=len(camera_hits),
            world_bounds=bounds,
            pixel_bounds=(
                [fn(pixels, axis=0).tolist() for fn in (np.min, np.max)] if pixels else None
            ),
        )


def table_tree(b):
    # X / Y here mean across the desk and towards the sitter.
    corners = [
        (x, y, z) for z in (b.base, b.top) for y in (b.low, b.high) for x in (b.left, b.right)
    ]
    faces = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    return BVHTree.FromPolygons(corners, faces)


def face_candidates(mesh, points, lower, upper):
    """Try a conservative polygon test before requesting every loop triangle."""
    if not len(mesh.polygons):
        return False
    corners = mesh.attributes.get(".corner_vert")
    if (
        len(points) < 2048
        or corners is None
        or corners.domain != "CORNER"
        or corners.data_type != "INT"
    ):
        return True
    ids = np.empty(len(mesh.loops), np.int32)
    corners.data.foreach_get("value", ids)
    starts = np.empty(len(mesh.polygons), np.int32)
    mesh.polygons.foreach_get("loop_start", starts)
    return may_cross(points, lower, upper, ids, starts)


def clearance(a, graph, b, solid, *, cork=None):
    for ob in a.rig.children:
        if ob.type != "MESH" or ob.hide_render:
            continue
        ent = ob.evaluated_get(graph)
        q = ent.data
        if not len(q.vertices):
            continue
        name = ob.name
        m = np.asarray(ent.matrix_world)
        if b.axis == 0:
            m = m[[1, 0, 2, 3]]
        bb = np.array(ent.bound_box) @ m[:3, :3].T + m[:3, 3]
        lower = np.array([b.left, b.low, b.base])
        upper = np.array([b.right, b.high, b.top])
        if np.any(bb.min(0) > upper + 0.018) or np.any(bb.max(0) < lower - 0.018):
            continue
        p = np.empty((len(q.vertices), 3), "f")
        q.attributes["position"].data.foreach_get("vector", p.ravel())
        points = p @ m[:3, :3].T + m[:3, 3]
        gaps = np.maximum(points - upper, lower - points)
        d = np.maximum(np.maximum(gaps[:, 0], gaps[:, 1]), gaps[:, 2])
        distance = float(d.min())
        # A long triangle can cross the edge even when its vertices are
        # all outside the prism. Test crossings in addition to point depth.
        faces = 0
        overlaps = all(v.min() < hi and v.max() > lo for v, lo, hi in zip(points.T, lower, upper))
        if overlaps and face_candidates(q, points, lower, upper):
            tri = np.empty((len(q.loop_triangles), 3), np.int32)
            q.loop_triangles.foreach_get("vertices", tri.ravel())
            vertices, possible = crossing_mesh(points, tri, lower, upper)
            if len(possible):
                mesh = BVHTree.FromPolygons(vertices, possible, all_triangles=True)
                faces = len(mesh.overlap(solid))
        # All the coasters lie within the original 18 mm search band.
        if cork is not None:
            hits = cork.contacts(q, points)
            if hits:
                yield name + " | cork", classify(name, a.who, a.take.shot), round(
                    1000 * distance, 4
                ), 0, hits
        if distance > 0.02 and not faces:
            continue
        zone = classify(name, a.who, a.take.shot)
        yield name, zone, round(1000 * distance, 4), int((d < 0).sum()), faces


def sample(a, interval=9, *, table=False, arms=True, ticks=None, views=True):
    t = a.take
    pairs = arm_grain(a) if arms else {}
    support = surface(t)
    desk = support[0] if table and support else None
    if desk:
        solid = table_tree(desk)
    if ticks is None:
        ticks = sorted(
            set(range(1, t.F + 1, interval))
            | {1, t.F}
            | {int(c.angle.argmax()) + 1 for c in t.shoulders.values()}
        )
    if not desk and arms:
        # Skip evaluation of distant accessories during a sleeve-only scan.
        # Dependencies needed by enabled contact modifiers remain active.
        keep = {q for pair in pairs.values() for q in pair}
        fabric = (
            "Coat forepart",
            "Gathered blouse",
            "Cardigan",
            "Jinbei",
            "Shirt front",
            "Lining | ",
        )
        for ob in a.rig.children:
            if ob.type == "MESH" and ob not in keep and not ob.name.startswith(fabric):
                ob.hide_set(True)
    start = dict(shot=t.shot, actor=t.who, ticks=ticks, frames=t.F)
    result = []
    stops = {}
    for pos, i in enumerate(ticks):
        if pos and pos % 32 == 0:
            print("TICK", t.shot, t.who, i, flush=True)
        if i < 1 or i > t.F:
            raise ValueError(i)
        bpy.context.scene.frame_set(i)
        graph = bpy.context.evaluated_depsgraph_get()
        if arms:
            result.extend(sight(a, pairs, graph, i, views))
        if desk:
            for name, zone, mm, count, faces in clearance(a, graph, desk, solid):
                key = stops.setdefault(
                    name, dict(zone=zone, closest_mm=1.0e6, near_tick=0, overlaps=[])
                )
                if mm < key["closest_mm"]:
                    key.update(closest_mm=mm, near_tick=i)
                if count or faces:
                    key["overlaps"].append([i, count, faces])
    if arms:
        start["folds"] = result
        # The standalone probe only reconstructs the airborne camera.
        # Distinguish an absent view from a view with zero exposed samples.
        start["view_rays"] = sum(r["view_rays"] for r in result) if views else None
        start["camera_rays"] = sum(r["camera_rays"] for r in result) if t.shot == "21" else None
    if desk:
        start["table"] = stops
        found = {k: len(v["overlaps"]) for k, v in stops.items() if v["overlaps"]}
        start["through_table"] = found
    return start


def cast_of(stage):
    return getattr(getattr(stage, "players", stage), "actors", {})


def hem_objects(stage, shot):
    """Register the two material layers and the weighted ankle of each walker."""
    from sweep_stage import walkers, leg_layers
    from stride_cuff_check import Mesh

    stations = {}
    for who in walkers(shot):
        a = cast_of(stage)[who]
        pair = getattr(a, "ankle_bridges", ())
        if len(pair) != 2:
            raise ValueError(f"{shot} {who} is missing the shin binding")
        feet = {
            next(g.name[-2:] for g in sock.vertex_groups if g.name.startswith("Shin.")): Mesh(sock)
            for sock in pair
        }
        if set(feet) != {".L", ".R"}:
            raise ValueError("Expected two distinct sides")
        stations[who] = (feet, [Mesh(ob) for ob in leg_layers(a)])
    return stations


def hem_contacts(stations, tick):
    if not stations:
        return {}
    graph = bpy.context.evaluated_depsgraph_get()
    observations = {}
    for who, (feet, layers) in stations.items():
        for part in [*feet.values(), *layers]:
            part.sample(graph)
        top = max(f.xyz[:, 2].max() for f in feet.values()) + 0.00001
        touching = observations[who] = []
        trees = {tag: obj.tree() for tag, obj in feet.items()}
        for name, part in zip(("outer", "lining"), layers):
            tree = part.tree(top)
            for side, foot in trees.items():
                count = len(tree.overlap(foot))
                if count:
                    touching.append([side, name, count])
                    print("HEM", who, tick, side, name, count, flush=True)
    return observations


def costume_rays(stage, subdivision):
    """Build reference attributes once per sleeve for camera tests."""
    result = {}
    for who, a in cast_of(stage).items():
        pair = arm_grain(a)
        for objs in pair.values():
            for ob in objs:
                for m in ob.modifiers:
                    if m.type == "SUBSURF":
                        level = m.render_levels
                        if subdivision:
                            level = min(level, subdivision)
                        if m.levels != level:
                            m.levels = level
        if pair:
            result[who] = a, pair
    return result


def lens_contacts(stations, scene, tick):
    """Test against the live camera, including insert cuts and subframe tracks.

    Results are review candidates, not pixel classifications. Only the actor's
    skin and clothing are used for occlusion. A table, prop or another actor
    can still mask the indicated point. Keep both the tick and the pixel bounds.
    """
    if not stations:
        return {}
    graph = bpy.context.evaluated_depsgraph_get()
    cam = scene.camera.evaluated_get(graph)
    screen = cam.calc_matrix_camera(graph, x=1280, y=720) @ cam.matrix_world.inverted()
    lens = cam.matrix_world.translation
    observations = {}
    for name, (a, pair) in stations.items():
        if a.take.shot == "10" and name == "Host" and tick > 61:
            continue
        candidates = []
        for note in sight(a, pair, graph, tick, False, optical=(lens, screen)):
            if note["camera_rays"]:
                row = [note["side"], note["camera_rays"], note["pixel_bounds"]]
                candidates.append(row)
                print("LENS", a.take.shot, name, tick, *row, flush=True)
        observations[name] = candidates
    return observations


def desks(stage, subdivision=None):
    """Measure post-modifier clothing during photography at the output clock."""
    actors = cast_of(stage)
    stations = {}
    for a in actors.values():
        support = surface(a.take)
        if not support:
            continue
        b, _ = support
        for ob in a.rig.children:
            if ob.type != "MESH" or ob.hide_render:
                continue
            for mod in ob.modifiers:
                if mod.type == "SUBSURF":
                    level = mod.render_levels
                    if subdivision:
                        level = min(subdivision, level)
                    if mod.levels != level:
                        mod.levels = level
        stations[a.who] = a, b, table_tree(b)
    return stations


def frame_contacts(stations, tick, *, cork=None):
    if not stations:
        return {}
    graph = bpy.context.evaluated_depsgraph_get()
    result = {}
    for who, (a, bench, solid) in stations.items():
        # The tray insert only builds hands and sleeves, and exits on 61.
        if a.take.shot == "10" and who == "Host" and tick > 61:
            continue
        from sweep_table import PUB_TABLE

        pads = cork if bench == PUB_TABLE else None
        near = {"cork": True} if pads is not None else {}
        for name, zone, mm, n, faces in clearance(a, graph, bench, solid, cork=pads):
            if zone is not None and ("mm" not in near or mm < near["mm"]):
                near.update(mm=mm, nearest=name)
            if n or faces:
                near.setdefault("touch", []).append([name, zone, mm, n, faces])
                print("CONTACT", a.take.shot, who, tick, name, zone, mm, n, faces, flush=True)
        from sweep_lap import MEASURED, pieces, scan

        if a.who == "Senior" and a.take.shot in MEASURED:
            trousers, panels = pieces(a)
            near["lap"] = scan(trousers, panels, graph)
            if near["lap"]:
                print("LAP CONTACT", a.take.shot, who, tick, near["lap"], flush=True)
        result[who] = near
    return result


def inspect(args):
    import celebrate, applause, finale

    stage.sleeve.first_fitting = args.first_fitting
    args.out.mkdir(exist_ok=True, parents=True)
    for item in args.shots:
        k, *names = item.split(":")
        if args.camera_only and k != "21":
            raise ValueError("For this camera use sweep_render.py to include the live set")
        controller = applause.applaud if k == "27" else applause.STOCK
        with patch.object(celebrate, "applaud", controller), patch.object(
            finale, "applaud", controller
        ):
            players = list(takes(args.work, k))
        if names and set(names) - {t.who for t in players}:
            raise ValueError(names)
        for t in players:
            if names and t.who not in names:
                continue
            dest = args.out / f"{k}-{t.who}.json"
            if dest.exists():
                raise FileExistsError(dest)
            data = sample(
                prepare(t, args.work),
                1 if args.all else args.interval,
                table=args.table,
                arms=not args.table_only,
                views=not args.camera_only,
                ticks=args.ticks,
            )
            dest.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
            print(
                "PROBE",
                k,
                t.who,
                len(data["ticks"]),
                "views",
                data.get("view_rays"),
                "lens",
                data.get("camera_rays"),
                "wood",
                data.get("through_table"),
                flush=True,
            )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("shots", nargs="+")
    p.add_argument("--ticks", nargs="+", type=int)
    p.add_argument("--interval", type=int, default=9)
    p.add_argument("--all", action="store_true")
    p.add_argument("--table", action="store_true")
    p.add_argument("--first-fitting", action="store_true")
    p.add_argument("--camera-only", action="store_true")
    p.add_argument("--table-only", action="store_true")
    opts = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if opts.interval < 1:
        p.error("interval must be positive")
    if opts.table_only:
        opts.table = True
    inspect(opts)
