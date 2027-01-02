"""Check the board cheer in the lens and in the dressed world.

Blender -- WORK OUT.json. Choose --part previous, revised, paper or chest to split the work.
The paper check measures how the notes respond to the new turn and rechecks
them against all ten dressed arms.
"""

import argparse, json, sys
from pathlib import Path
from contextlib import nullcontext
import numpy as np

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]
from joints import length, point, angle
import sweep_rally as action
import sweep_notices as notices

TICKS = list(range(1, action.N + 1))
SIDES = (".L", ".R")
PARTS = ("previous", "revised", "paper", "chest")
DIRECTIONS = [
    0,
    3,
    6,
    10,
    14,
    18,
    22,
    26,
    30,
    35,
    40,
    45,
    50,
    55,
    60,
    67,
    75,
    83,
    90,
    -5,
    -10,
    -15,
    -20,
    -26,
    -31,
    -36,
    -43,
    -52,
    -60,
]
WEAR = ("Arm", "Barrel cuff", "edge", "Shirt sleeve lining", "Set sleeve", "lining", "Sleeve hem")
CONTACTS = [("Arm", k) for k in WEAR[1:]] + [(k, v) for k in WEAR[1:4] for v in WEAR[4:]]


def bound(eye, cloud):
    clip = cloud @ eye[:, :3].T + eye[:, 3]
    if not np.isfinite(clip).all() or np.any(clip[:, 3] <= 0.1):
        raise ValueError("Behind camera")
    xy = clip[:, :2] * [640.0, -360.0] / clip[:, 3:] + [640.0, 360.0]
    return xy[:, 0].copy(), xy[:, 1].copy(), clip[:, 3].min()


def halfspace(eye, cloud, arms):
    # Choose a separating line in the image. A positive signed gap bounds
    # all edges of a triangle, including edges between the sampled vertices.
    hx, hy, hd = bound(eye, cloud)
    ax, ay, ad = bound(eye, arms)
    best = -1e4
    for degrees in DIRECTIONS:
        a = np.radians(degrees)
        c, s = np.cos(a), np.sin(a)
        lo = (hx * c - hy * s).min()
        hi = (ax * c - ay * s).max()
        if lo - hi > best:
            best = lo - hi
            # In world space, the camera centre and the bisector form
            # a plane. Bound signed distance with the smallest clip w.
            plane = np.array([640 * c, 360 * s, 0.0, 640 * c - 360 * s - 0.5 * (lo + hi)]) @ eye
            mm = 500 * max(best, 0.0) * (hd + ad) / length(plane[:3])
            picked = [int(degrees), round(float(best), 3), round(float(mm), 3)]
    return picked


def optically_clear(eye, locks, controls, limbs):
    """The centre samples of the hair curves use the solver's native order."""
    return halfspace(
        eye, np.vstack([locks, controls]), np.vstack([v.vertices for v in limbs.values()])
    )


def camera_matrix(cam, graph):
    eye = cam.evaluated_get(graph)
    return np.asarray(eye.calc_matrix_camera(graph, x=1280, y=720) @ eye.matrix_world.inverted())


def build_cast(work, scene):
    from actor import Actor
    from performer import bake
    from sweep_probe import prepare
    from sweep_nearby import arm_surfaces, DeformedTriangles
    from wisp import Hair
    import sweep_audit as au

    cast = {t.who: t for t in au.takes(work, "20")}
    t = cast["Pony"]
    au.stage.prepare(t, work)
    # The face is the parent of the moving groom. The native strand solve
    # uses the same baked bones even when we omit the off-camera clothes.
    a = Actor(t.who, detail=0.523, shot="20").setup(("face", "groom"))
    bake(a, t, props=False)
    hair = Hair(a, work)
    locks = {}
    for name, ob, _, _ in a.head.grooms:
        if name in locks:
            raise ValueError("Duplicate groom label")
        for mod in ob.modifiers:
            if mod.type == "SUBSURF":
                mod.levels = mod.render_levels
        locks[name] = (ob, DeformedTriangles())
    t = cast["Lead"]
    hero = prepare(t, work, scene=scene)
    if hasattr(t, "rally"):
        action.confirm({"Lead": hero})
    arms = {side: arm_surfaces(hero, side) for side in SIDES}
    show = {o for members in arms.values() for o, _ in members.values()}
    for ob in hero.rig.children:
        if ob.type == "MESH" and ob not in show:
            ob.hide_set(True)
    if any(set(v) != set(WEAR) for v in arms.values()):
        raise ValueError("Check both arms")
    return t, hair, locks, arms


def fibre_points(hair, graph):
    n = 0
    pts = []
    for ob, count in hair.curves:
        mat = np.asarray(ob.evaluated_get(graph).matrix_world)
        pts.append(point(mat, hair.tmp[n : n + count]))
        n += count
    if n != len(hair.tmp):
        raise ValueError("Check curve order")
    return np.vstack(pts)


def posture(t):
    from sweep_audit import tipkeys

    keys = ["Arm.L", "Forearm.L", *tipkeys(".L")]
    return np.stack([point(t.world, t.at(k, end)) for k in keys for end in (0, 1)], axis=1)


def inspect_motion(work):
    import sweep_audit as au

    def actor():
        t = next(t for t in au.takes(work, "20") if t.who == "Lead")
        au.stage.prepare(t, work)
        return t

    p = actor()
    with action.posing():
        q = actor()
    if hasattr(p, "rally") or q.rally != action.profile():
        raise ValueError("Mismatched fitting")
    root = length(p.world[:, :3, 3] - q.world[:, :3, 3])
    right = round(
        1000
        * float(
            length(
                au.strike_tracks(p, ".R")["Wrist.R"] - au.strike_tracks(q, ".R")["Wrist.R"]
            ).max()
        ),
        6,
    )
    left = length(posture(p) - posture(q)).max(axis=1)
    before_and_after = np.r_[0 : action.START, action.FINISH - 1 : action.N]
    still = left[before_and_after]
    hand = au.strike_path(
        au.strike_tracks(p, ".L"),
        au.strike_tracks(q, ".L"),
        ".L",
        ticks=(before_and_after + 1).tolist(),
    )
    hand = max(
        hand,
        au.strike_path(
            au.strike_tracks(p, ".R"),
            au.strike_tracks(q, ".R"),
            ".R",
            ticks=(before_and_after + 1).tolist(),
        ),
    )
    turns = length(np.diff(posture(q), axis=0)).max(axis=1)
    el = q.at("Forearm.L")
    w = q.at("Wrist.L")
    return dict(
        root_mm=round(1000 * float(root.max()), 6),
        right_mm=right,
        outside_hand_mm=hand,
        outside_mm=round(1000 * float(still.max()), 6),
        moved_mm=round(1000 * float(left.max()), 3),
        peak_step_mm=round(float(turns[action.START - 1 : action.FINISH - 1].max()) * 1000, 3),
        max_wrist_deg=round(float(np.degrees(angle(w - el, q.at("Wrist.L", 1) - w)).max()), 3),
    )


def inspect(work, revised):
    import bpy, launch
    from studio import clear
    from location import camera, point_camera
    from inspect_fives import Surface

    scene = clear()
    scene.frame_end = action.N
    cam = camera(scene, "Check turn and salute")
    with action.posing() if revised else nullcontext():
        t, hair, groom, arms = build_cast(work, scene)
    if bool(getattr(t, "rally", None)) != revised:
        raise ValueError("Wrong leading performance")
    skin, overlaps, layers, between = [], [], [], []
    support = {s: [] for s in SIDES}
    # Grouping by screen coordinates only would miss a real collision.
    # Check evaluated triangles as well, including the sleeve lining.
    for i in TICKS:
        scene.frame_set(i)
        hair.pose(i)
        point_camera(cam, *notices.lens(launch.WALL_LENS, i))
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        eye = camera_matrix(cam, graph)
        locks = {k: Surface(*part, graph) for k, part in groom.items()}
        cloth = {
            s: {k: Surface(*part, graph) for k, part in arm.items()} for s, arm in arms.items()
        }
        shells = np.vstack([part.vertices for part in locks.values()])
        pts = fibre_points(hair, graph)
        for s, arm in cloth.items():
            support[s].append(optically_clear(eye, shells, pts, arm))
            if n := arm["Arm"].self_hits():
                skin.append([i, s, n])
            for a, b in CONTACTS:
                if n := arm[a].overlaps(arm[b]):
                    layers.append([i, s, a, b, n])
            for key, x in arm.items():
                for name, y in locks.items():
                    if n := x.overlaps(y):
                        overlaps.append([i, s, key, name, n])
        for ka, a in cloth[".L"].items():
            for kb, b in cloth[".R"].items():
                if n := a.overlaps(b):
                    between.append([i, ka, kb, n])
        if i % 15 == 0 or i in (1, 76, 77, 78, 79, 80, 81, 82, 124):
            print(
                "TURN",
                i,
                support[".L"][-1],
                len(overlaps),
                len(skin),
                len(layers),
                len(between),
                flush=True,
            )
    return dict(
        ticks=TICKS,
        hair_intersections=overlaps,
        arm_self=skin,
        shirt_and_coat=layers,
        two_arms=between,
        shells=sorted(groom),
        arms={s: sorted(xs) for s, xs in arms.items()},
        guides=int(hair.summary["locks"]),
        strands=int(hair.summary["strands"]),
        points=int(hair.summary["points"]),
        comparisons=action.N * len(groom) * sum(map(len, arms.values())),
        self_tests=action.N * 2,
        layer_tests=action.N * len(CONTACTS) * 2,
        between_tests=action.N * len(WEAR) ** 2,
        support=support,
    )


def pads(work):
    """Upper bounds from evaluated distal vertices to the opposite skin.

    Thumb points use the other fingers. Each fingertip uses the palm.
    A gap at a discrete sample does not certify physical pressure.
    """
    import bpy
    from mathutils.bvhtree import BVHTree
    import sweep_audit as au
    from studio import clear
    from performer import bake
    from sweep_nearby import DeformedTriangles
    from inspect_fives import Surface
    from actor import Actor

    scene = clear()
    scene.frame_end = action.N
    t = next(t for t in au.takes(work, "20") if t.who == "Lead")
    au.stage.prepare(t, work)
    with au.stage.sleeve.pattern():
        hero = Actor(t.who, detail=1, shot=t.shot).setup(("skin",))
        bake(hero, t, props=False)
        au.stage.sleeve.flexion(hero)
        au.stage.sleeve.reach_fold(hero)
    out = {}
    for side in SIDES:
        ob = hero.surfaces["Arm" + side]
        for m in ob.modifiers:
            if m.type == "SUBSURF":
                m.levels = m.render_levels
        labels = {g.index: g.name for g in ob.vertex_groups}
        frames = out[side] = {}
        code = None
        for i in (95, 99, 103):
            scene.frame_set(i)
            graph = bpy.context.evaluated_depsgraph_get()
            surface = Surface(ob, DeformedTriangles(), graph)
            xyz = surface.vertices
            if code is None:
                groups = []
                for v in ob.evaluated_get(graph).data.vertices:
                    options = (
                        (g.weight, labels[g.group])
                        for g in v.groups
                        if labels[g.group].startswith(("Finger.", "Wrist.", "Twist.", "Forearm."))
                    )
                    key = max(options, default=(0.0, ""))[1]
                    tag = key.split(".")
                    groups.append(
                        10 * int(tag[1]) + int(tag[2])
                        if tag[0] == "Finger"
                        else (0 if tag[0] == "Wrist" else -1)
                    )
                code = np.asarray(groups)
            if len(code) != len(xyz):
                raise ValueError("Hand topology changed")

            def tree(mask):
                faces = surface.tri.polys
                keep = faces[mask[faces].all(axis=1)]
                return BVHTree.FromPolygons(xyz.tolist(), keep.tolist(), all_triangles=True)

            palm, four = tree(code == 0), tree(code >= 20)
            frames[str(i)] = [
                round(
                    1000
                    * min(
                        (four if d == 1 else palm).find_nearest(pt)[-1]
                        for pt in xyz[code == 10 * d + 3]
                    ),
                    3,
                )
                for d in range(1, 6)
            ]
    return out


def check_paper(work):
    import sweep_notice_check as board, sweep_audit as au

    previous, _, _ = board.scene(work, False)
    with action.posing():
        updated, gaps, hits = board.scene(work, False)
        shifts = []
        for left, right in zip(previous, updated, strict=True):
            maximum = 0.0
            for (a, v), (b, w) in zip(left.parts, right.parts, strict=True):
                if a != b or not np.array_equal(v.tri.polys, w.tri.polys):
                    raise ValueError("Mismatched panel or paper")
                maximum = max(maximum, float(length(v.vertices - w.vertices).max()))
            shifts.append(round(maximum * 1000, 6))
        del previous
        # Moving one hand can alter any of the leaves, even two frames
        # before that hand moves. Re-test them against the whole cast.
        full = {t.who: board.inspect(work, t, {"after": updated}) for t in au.takes(work, "20")}
        final = pads(work)
        hero = next(t for t in au.takes(work, "20") if t.who == "Lead")
        stance = au.check(hero, work)
    return dict(
        ticks=TICKS,
        props=len(updated[0].parts),
        drift_mm=shifts,
        note_back_to_board_mm=gaps,
        fall_contacts=hits,
        cast=full,
        lead=stance,
        finger_gaps_mm=dict(previous=pads(work), revised=final),
        movement=inspect_motion(work),
    )


FRONTS = (
    "Shirt front",
    "Placket",
    "Button stand",
    "Pearl button",
    "Turn down collar",
    "Collar stand",
    "Collar roll",
    "Blade",
    "Half Windsor",
    "Rolled lapel",
    "Coat forepart",
    "Pocket flap",
    "Trouser fronts",
)
WRISTS = ("Arm", "Barrel cuff", "edge", "Sleeve hem")


def chest(work):
    """Recheck the moving arm against the tie and fronts, not the armhole seam."""
    import bpy
    import sweep_probe as probe, sweep_audit as au, sweep_sections as gauge
    from sweep_nearby import arm_surfaces, DeformedTriangles
    from inspect_fives import Surface

    t = next(t for t in au.takes(work, "20") if t.who == "Lead")
    with action.posing():
        actor = probe.prepare(t, work)
        action.confirm({"Lead": actor})
    pairs = probe.arm_grain(actor)
    layers = gauge.linings(actor, pairs)
    other = {}
    for ob in actor.rig.children:
        if ob.type != "MESH" or ob.hide_render:
            continue
        if ob.name.removeprefix("Lining | ").startswith(FRONTS):
            other[ob.name] = (ob, DeformedTriangles())
    wrists = {
        s: {key: item for key, item in arm_surfaces(actor, s).items() if key in WRISTS}
        for s in SIDES
    }
    print("FRONTS", sorted(other), flush=True)
    if not other or any(set(parts) != set(WRISTS) for parts in wrists.values()):
        raise ValueError("Check both forearms, cuffs and clothing")
    rows = []
    contacts = []
    limits = {s: [] for s in SIDES}
    for i in TICKS:
        bpy.context.scene.frame_set(i)
        graph = bpy.context.evaluated_depsgraph_get()
        rows.append(gauge.frame(actor, pairs, layers, graph, i))
        panels = {k: Surface(*v, graph) for k, v in other.items()}
        for s, parts in wrists.items():
            for key, (ob, tri) in parts.items():
                part = Surface(ob, tri, graph)
                if key == "Arm":
                    attr = ob.evaluated_get(graph).data.attributes["cut_height"].data
                    value = np.empty(len(attr), "f")
                    attr.foreach_get("value", value)
                    selected = (value[tri.polys] >= 1.0).any(axis=1)
                    if not 0 < selected.sum() < len(selected):
                        raise ValueError("Missing forearm")
                    tri.polys = tri.polys[selected]
                    limits[s].append(len(tri.polys))
                    cloud = part.vertices[tri.polys]
                    part.lo = cloud.min(axis=(0, 1))
                    part.hi = cloud.max(axis=(0, 1))
                for label, panel in panels.items():
                    if n := part.overlaps(panel):
                        contacts.append([i, s, key, label, n])
        if i % 20 == 0 or i == action.N:
            print("CHEST", i, len(contacts), contacts[-1:], flush=True)
    return dict(
        ticks=TICKS,
        panels=sorted(other),
        wrists=list(WRISTS),
        forearm_faces=limits,
        tests=action.N * len(WRISTS) * 2 * len(other),
        contacts=contacts,
        sections=gauge.summary(rows),
    )


def check_hair(row, revised):
    n = action.N
    if (
        (row["guides"], row["strands"], row["points"]) != (444, 4342, 177773)
        or len(row["shells"]) != 13
        or len(set(row["shells"])) != 13
        or "High pony" not in row["shells"]
        or row["arms"] != {s: sorted(WEAR) for s in SIDES}
        or row["comparisons"] != n * 2 * len(WEAR) * len(row["shells"])
        or row["self_tests"] != 2 * n
        or row["layer_tests"] != 2 * n * len(CONTACTS)
        or row["between_tests"] != n * len(WEAR) ** 2
        or set(row["support"]) != set(SIDES)
    ):
        raise ValueError("Missing geometry, hair samples or comparison")
    # Keep the two sleeves clear of each other and the individual
    # layers apart. The earlier left arm folds through itself at the peak.
    folds = row["arm_self"]
    expected = [] if revised else [[i, ".L"] for i in range(93, 103)]
    if (
        [r[:2] for r in folds] != expected
        or any(len(r) != 3 or type(r[2]) != int or r[2] < 1 for r in folds)
        or any(row[k] != [] for k in ("two_arms", "shirt_and_coat"))
    ):
        raise ValueError("Review the two arms, elbow folds, or shirt and jacket")
    hits = row["hair_intersections"]
    events = [] if revised else [[i, ".L", "Arm", "High pony"] for i in (77, 78, 79)]
    if [h[:4] for h in hits] != events or any(
        len(h) != 5 or type(h[4]) != int or h[4] < 1 for h in hits
    ):
        raise ValueError("Expected the original three hand contacts only")
    out = {}
    for s in SIDES:
        support = np.array(row["support"][s], float)
        if support.shape != (n, 3) or not np.isfinite(support).all():
            raise ValueError("Incomplete optical test")
        theta, px, mm = support.T
        if not np.isin(theta, DIRECTIONS).all() or (mm < 0).any() or np.any((px <= 0) != (mm == 0)):
            raise ValueError("Invalid distance from separating plane")
        # The unchanged right wrist passes close to the silhouette in
        # frame 74. Preserve that passage and give the new left arc more
        # clearance. These are image and world margins for this lens.
        gap, depth = (15, 50) if s == ".L" else (5, 15)
        if revised and (px.min() < gap or mm.min() < depth):
            raise ValueError((s, "Leave air between wrist and hair", px.min(), mm.min()))
        if not revised and s == ".L" and (px[76:79] >= 0).any():
            raise ValueError("Intersecting faces cannot be on opposite sides")
        out[s] = dict(pixel_tick=int(px.argmin()) + 1, pixels=float(px.min()), mm=float(mm.min()))
    return out


def check_motion(row):
    if (
        not np.isfinite(list(row.values())).all()
        or any(row[f] != 0 for f in ("root_mm", "right_mm", "outside_hand_mm"))
        or not 0 <= row["outside_mm"] <= 0.4
        or not 100 < row["moved_mm"] < 1000
        or not 0 < row["peak_step_mm"] < 101
        or not 0 < row["max_wrist_deg"] <= 30
    ):
        raise ValueError("Review take-off, return and wrist bend")


def check_pads(pads):
    if set(pads) != {"previous", "revised"}:
        raise ValueError("Compare both fittings")
    rows = {}
    for k, both in pads.items():
        if set(both) != set(SIDES):
            raise ValueError("Check both fists")
        for side, states in both.items():
            if set(states) != {"95", "99", "103"}:
                raise ValueError("Check the squeeze and release")
            data = np.asarray([states[str(i)] for i in (95, 99, 103)], float)
            if data.shape != (3, 5) or not np.isfinite(data).all() or data.min() <= 0:
                raise ValueError("Check every finger")
            rows[k, side] = data
    for side in SIDES:
        old, now = rows["previous", side], rows["revised", side]
        if now[1].max() > 7 or now[1].min() < 0.8 or now[1, 1:].mean() > old[1, 1:].mean() * 0.5:
            raise ValueError((side, "Check the curled fingertips"))


def check_paper_result(row):
    import sweep_notice_check as board

    n = action.N
    shifts = row["drift_mm"]
    gaps = row["note_back_to_board_mm"]
    if (
        row["props"] != board.PANEL + board.ELEMENTS
        or len(shifts) != n
        or not np.isfinite(shifts).all()
        or min(shifts) < 0
        or not 10 < max(shifts) < 18
        or [i for i, x in zip(TICKS, shifts) if x] != [69, 72, 73, 74, 75, 76]
        or len(gaps) != n
        or not np.isfinite(gaps).all()
        or min(gaps) <= 0
        or row["fall_contacts"] != [[0, 0]] * n
    ):
        raise ValueError("Check how the moving hands changed the falling notes")
    if set(row["cast"]) != set(notices.CAST):
        raise ValueError("Retest all five colleagues after moving the hero")
    total = 0
    for name, pair in row["cast"].items():
        if set(pair) != set(SIDES):
            raise ValueError((name, "Missing an arm"))
        for s, a in pair.items():
            values = a["foremost_mm"]
            if (
                a["objects"] != board.pieces(name, s)
                or len(values) != n
                or not np.isfinite(values).all()
                or max(values) >= notices.FACE * 1000
                or a["after"] != []
                or a["before"] != []
            ):
                raise ValueError((name, s, "Compare this wrist with the panel and notes"))
            total += n * row["props"] * a["objects"]
    check_motion(row["movement"])
    check_pads(row["finger_gaps_mm"])
    a = row["lead"]
    if a["ticks"] != n or a["max_joint_gap_mm"] != 0 or set(a["arms"]) != set(SIDES):
        raise ValueError("Check the final rig")
    return total


def check_chest(row):
    from sweep_sections import require_fit

    panels = row["panels"]
    if (
        len(panels) != len(set(panels))
        or not panels
        or not all(
            any(v.startswith(label) for v in panels)
            for label in ("Blade", "Shirt front", "Rolled lapel", "Coat forepart")
        )
        or row["wrists"] != list(WRISTS)
        or set(row["forearm_faces"]) != set(SIDES)
        or any(
            len(samples) != action.N or min(samples) < 100
            for samples in row["forearm_faces"].values()
        )
        or row["tests"] != action.N * 2 * len(WRISTS) * len(panels)
        or row["contacts"] != []
    ):
        raise ValueError("Check hands against the chest and cuffs")
    require_fit(row["sections"], action.N)
    return row["tests"]


def check_piece(k, row):
    if k not in PARTS or row["ticks"] != TICKS:
        raise ValueError("Cover all 124 frames in order")
    if k == "chest":
        return check_chest(row)
    if k == "paper":
        return check_paper_result(row)
    return check_hair(row, k == "revised")


def assemble(parts):
    if (
        len(parts) != len(PARTS)
        or {r["part"] for r in parts} != set(PARTS)
        or any(r["revision"] != action.profile() for r in parts)
    ):
        raise ValueError("Require this fitting and all four parts")
    data = {r["part"]: r["result"] for r in parts}
    return dict(
        shot="20",
        rally=action.profile(),
        board=notices.profile(),
        description="One-based shot frames. Hair hits are [frame, side, arm part, groom, intersecting triangle pairs]. Support is [screen angle in degrees, signed projected gap in pixels, lower bound on 3D gap in mm if separated]. Uses the groom meshes and strand centre samples, without the strand radii. Fingertip gaps are vertex-to-surface samples in mm, thumb to fingers then index through little finger to palm. Drift is the largest note or panel vertex change in each frame.",
        **{k: data[k] for k in PARTS},
    )


def check(data):
    if (
        data["shot"] != "20"
        or data["rally"] != action.profile()
        or data["board"] != notices.profile()
    ):
        raise ValueError("Rebuild the hand clearance in the current camera and performance")
    if data["previous"]["shells"] != data["revised"]["shells"]:
        raise ValueError("Compare the same groom")
    results = {k: check_piece(k, data[k]) for k in PARTS}
    if data["revised"]["support"][".R"][70:77] != data["previous"]["support"][".R"][70:77]:
        raise ValueError("The right hand should keep its clearance through the turn")
    return results


def require(take, data, rig):
    action.require(take["settings"])
    notices.require("20", take["settings"])
    stats = check(data)
    if data["paper"]["lead"] != rig["20"]["actors"]["Lead"]:
        raise ValueError("Update the joint index for the new forearm")
    left = stats["revised"][".L"]["pixels"]
    right = stats["revised"][".R"]["pixels"]
    return (
        f"[白板前的轉身與握拳](kanpai-sweep-rally.json)另驗主角雙臂和馬尾。"
        f"轉身時手和馬尾相交的格數從 3 降到 0。"
        f"左臂皮膚自身相交的格數從 10 降到 0。在 1280 × 720 的鏡位，左臂和髮束表面、髮絲中心取樣點至少能隔開 {left:.1f} 像素，右臂是 {right:.1f} 像素。"
        f"改動左手後，有 6 格落紙位置也跟著變了。重查五人雙臂與白板、紙張共 {stats['paper']:,} 組，沒有測到相交。"
    )


def analyse(work, part):
    if part == "paper":
        return check_paper(work)
    if part == "chest":
        return chest(work)
    return inspect(work, part == "revised")


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("work", type=Path)
    ap.add_argument("output", type=Path)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--part", choices=PARTS)
    mode.add_argument("--assemble", nargs=len(PARTS), type=Path)
    args = ap.parse_args(argv)

    def capture(k):
        return dict(part=k, revision=action.profile(), result=analyse(args.work, k))

    if args.part:
        result = capture(args.part)
    elif args.assemble:
        result = assemble([json.loads(p.read_bytes()) for p in args.assemble])
    else:
        result = assemble([capture(k) for k in PARTS])
    encoded = json.dumps(result, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    item = json.loads(encoded)
    print(check_piece(args.part, item["result"]) if args.part else check(item), flush=True)
    with args.output.open("x", encoding="utf-8") as f:
        f.write(encoded + "\n")


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:])
