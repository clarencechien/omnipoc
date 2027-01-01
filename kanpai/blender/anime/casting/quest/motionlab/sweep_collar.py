"""Check the collar and the inside of the raised shoulder at the taking lens.

The map omits glasses, tables and other guests on purpose. A covered patch
cannot be hidden by the foreground furniture and pass this costume test.
The pixels describe a perspective projection of geometry, not final colour.
"""

import ctypes as C
from contextlib import contextmanager
import numpy as np

SHOTS = ("11", "28a")
MEN = ("Junior", "Senior")
REFERENCE = "clink_material"
THROAT, SHIRT, COVER = 1, 2, 3
# Last 1.5 of the 60 intervals of the synthetic throat. The open V on
# Junior can reach much farther down the skin than a buttoned collar.
END = {"Junior": 0.975, "Senior": 0.80}


# The neighbouring diner remains at the edge of the frame while the
# lead checks his watch, drinks, and turns. The macro is the watch alone.
SIDE = ("12", "13", "28b", "28c")


def subjects(shot):
    if shot == "15":
        return ("Senior",)
    return MEN if shot in SHOTS else ("Junior",) if shot in SIDE else ()


def forward(shot, tick):
    if shot == "15":
        # The inserts isolate the report and the patient's face.
        return not 25 <= tick <= 73
    if shot in SIDE:
        return not (shot == "28b" and 28 <= tick <= 53)
    return shot in SHOTS and not (shot == "11" and tick >= 74)


def label(name, who):
    key = name.removeprefix("Lining | ")
    if key.startswith("Throat and collarbones"):
        return THROAT
    if who == "Junior" and key.startswith("Shirt front.L"):
        return SHIRT
    if key.startswith(
        (
            "Shirt front",
            "Placket",
            "Button stand",
            "Pearl button",
            "Turn down collar",
            "Collar stand",
            "Double fold",
            "Collar roll",
            "Blade",
            "Half Windsor",
            "Rolled lapel",
            "Coat forepart",
            "Set sleeve",
            "Sleeve insertion",
            "Sleeve hem",
            "Shirt edge",
            "Barrel cuff",
            "Kissing button",
            "Fold",
            "Arm.",
            "Finger",
            "Palm",
            "Pocket",
            "Welt",
            "Keyhole",
            "Chain stitch",
            "Button",
            "Pick stitch",
        )
    ):
        return COVER
    return 0


def reference(a, ob, tag):
    # Record on the undraped grid. Subdivision and deformation carry the
    # field to exactly the same triangles as the skin and the clothing.
    q = ob.data
    points = np.empty((len(q.vertices), 3), "f")
    q.vertices.foreach_get("co", points.ravel())
    if tag == THROAT:
        rows, cols, _ = a.collar_surface.shape
        original = a.xyz(a.collar_surface).reshape(-1, 3)
        if rows != 61 or not np.allclose(original, points, atol=1.0e-6):
            raise ValueError("Throat topology changed")
        field = np.repeat(np.linspace(0.0, 1.0, rows), cols)
    else:
        # Behind the shoulder seam. Exclude the intentionally exposed shirt
        # at the centre of the V and the open tail below the jacket.
        x, _, z = (points - a.take.rest["Chest"][0]).T
        if a.take.shot == "15" and a.who == "Senior":
            field = np.minimum.reduce([np.abs(x) - 0.108, z - 0.016, 0.276 - z])
        else:
            field = np.minimum(x - 0.107, z - 0.060)
    if REFERENCE in q.attributes:
        raise ValueError("Inspect a fresh actor")
    ref = q.attributes.new(REFERENCE, "FLOAT", "POINT")
    ref.data.foreach_set("value", np.ascontiguousarray(field, dtype="f"))
    q.update()


def mark(a):
    doctor = (a.take.shot, a.who) == ("15", "Senior")
    parts = []
    for ob in a.rig.children:
        if ob.type != "MESH" or ob.hide_render:
            continue
        tag = label(ob.name, a.who)
        if doctor and ob.name.removeprefix("Lining | ").startswith("Shirt front."):
            tag = SHIRT
        if tag in (THROAT, SHIRT):
            reference(a, ob, tag)
        if tag:
            parts.append((tag, ob))
    if doctor:
        # The top of the shirt passes behind his chin. Include only his
        # own facial surface in addition to the clothing. Tables, paper
        # and the other performer must never hide a bad shoulder.
        (jaw,) = [
            ob
            for ob in a.anchor.children
            if ob.name.startswith("Face | orbital") and not ob.hide_render
        ]
        parts.append((COVER, jaw))
    tags = [tag for tag, ob in parts]
    expected = 4 if doctor else (2 if a.who == "Junior" else 0)
    if tags.count(THROAT) != 1 or tags.count(SHIRT) != expected:
        raise ValueError((a.who, "Missing skin or shirt panel"))
    return parts


def load(work):
    from drape import compiled

    return bind_kernel(compiled(work, "garment_view"))


def bind_kernel(lib):
    fn = lib.garment
    fn.argtypes = [C.c_int, C.c_int, C.c_void_p, C.c_int, C.c_void_p, C.c_int, C.c_void_p, C.c_int]
    fn.restype = C.c_int
    return fn


def prepare(work, stage, shot):
    from sweep_probe import cast_of

    if not subjects(shot):
        return None
    actors = cast_of(stage)
    return load(work), {who: mark(actors[who]) for who in subjects(shot)}


def draw(fn, out, points, triangles, tag):
    height, width, channels = out.shape
    if (
        channels != 3
        or points.shape[1] != 4
        or triangles.shape[1] != 3
        or points.dtype != np.float32
        or triangles.dtype != np.int32
        or out.dtype != np.float32
        or not all(arr.flags.c_contiguous for arr in (out, points, triangles))
        or not out.flags.writeable
        or not np.isfinite(points).all()
    ):
        raise ValueError("Malformed garment projection")
    rc = fn(
        width,
        height,
        out.ctypes.data,
        len(points),
        points.ctypes.data,
        len(triangles),
        triangles.ctypes.data,
        tag,
    )
    if rc:
        raise ValueError(("Invalid projected triangle", rc))


def project(fn, parts, graph, view, *, labels_only=False):
    out = np.zeros((720, 1280, 3), "f")
    for tag, ob in parts:
        if ob.hide_render:
            continue
        obj = ob.evaluated_get(graph)
        mesh = obj.data
        p = np.empty((len(mesh.vertices), 3), "f")
        if not len(p):
            continue
        mesh.attributes["position"].data.foreach_get("vector", p.ravel())
        m = view @ np.asarray(obj.matrix_world)
        clip = p @ m[:, :3].T + m[:, 3]
        if np.any(clip[:, 3] <= 0):
            raise ValueError((ob.name, "Camera inside costume"))
        uv = clip[:, :2] / clip[:, 3, None]
        if np.any(uv.min(0) > 1) or np.any(uv.max(0) < -1):
            continue
        points = np.zeros((len(p), 4), "f")
        points[:, :2] = uv * [640, -360] + [640, 360]
        points[:, 2] = 1 / clip[:, 3]
        if not labels_only and tag != COVER:
            attr = np.empty(len(p), "f")
            mesh.attributes[REFERENCE].data.foreach_get("value", attr)
            points[:, 3] = attr
        triangles = np.empty((len(mesh.loop_triangles), 3), np.int32)
        mesh.loop_triangles.foreach_get("vertices", triangles.ravel())
        draw(fn, out, points, triangles, tag)
    return out


def count(out, who):
    _, tag, ref = out.transpose(2, 0, 1)
    return {
        "lower_neck": int(((tag == THROAT) & (ref >= END[who])).sum()),
        "shirt_at_armhole": int(((tag == SHIRT) & (ref > 0)).sum()),
        "neck": int((tag == THROAT).sum()),
    }


def read(stations, scene, shot, tick):
    if not stations or not forward(shot, tick):
        return {}
    import bpy

    fn, actors = stations
    graph = bpy.context.evaluated_depsgraph_get()
    cam = scene.camera.evaluated_get(graph)
    view = np.asarray(cam.calc_matrix_camera(graph, x=1280, y=720) @ cam.matrix_world.inverted())
    readings = {}
    for who, parts in actors.items():
        readings[who] = note = count(project(fn, parts, graph, view), who)
        if note["lower_neck"] or note["shirt_at_armhole"]:
            print("COLLAR", shot, who, tick, note, flush=True)
    return readings


def summary(rows):
    shot = rows[0]["shot"]
    if not subjects(shot):
        return None
    result = {}
    for who in subjects(shot):
        checked = 0
        visible = 0
        review = []
        for row in rows:
            i = row["index"]
            if not forward(shot, i):
                continue
            note = row.get("collar", {}).get(who)
            if note is None:
                raise ValueError((shot, i, who, "Missing collar inspection"))
            checked += 1
            visible += int(note["neck"] > 0)
            if note["lower_neck"] or note["shirt_at_armhole"]:
                review.append([i, note["lower_neck"], note["shirt_at_armhole"]])
        if visible == 0:
            raise ValueError((shot, who, "No neck visible"))
        result[who] = dict(checked=checked, visible=visible, review=review)
    return result


def checked_views(takes, shots):
    from score import LENGTH

    checked = 0
    for shot in shots:
        item = takes[shot].get("collars")
        expected = sum(forward(shot, i) for i in range(1, LENGTH[shot] + 1))
        if not item or set(item) != set(subjects(shot)):
            raise ValueError((shot, "Missing collar checks"))
        for who, note in item.items():
            if (
                note["checked"] != expected
                or not 0 < note["visible"] <= expected
                or note["review"] != []
            ):
                raise ValueError((shot, who, "Check neckline or armhole", note))
            checked += expected
    return checked


def require_coat(takes):
    from sweep_shirt import LAB_REVISION

    settings = takes["15"].get("settings")
    if not settings or any(cfg.get("doctor_yoke") != LAB_REVISION for cfg in settings):
        raise ValueError("Use both fitted shirt fronts under the white coat")
    n = checked_views(takes, ("15",))
    return (
        f"第 15 鏡拍到醫師上身的 {n} 格，逐格以原機位投影兩邊的襯衫和裡布，"
        "檢查白袍袖窿與領口。另在全鏡檢查[醫師的兩側袖口與襯衫](kanpai-sweep-cuffs-15.json)。"
    )


def require_sides(takes):
    """Do not let a clean central actor mask a stale performance on the left."""
    total = checked_views(takes, SIDE)
    return (
        f"第 12、13、28b、28c 鏡另在本鏡攝影機檢查後輩左肩與領口，共 {total:,} 格。"
        "包含人物在畫框外的時間。第 28b 鏡的第 28 至 53 格只拍手錶，不列入這項檢查。"
    )


def require(takes):
    """At conform, reject stale or unresolved frontal wardrobe plates."""
    checked = checked_views(takes, SHOTS)
    return (
        f"第 11 和 28a 鏡另從正面機位查了 {checked:,} 個角色影格。"
        "檢查前輩和後輩鎖骨下緣的皮膚，以及後輩左袖根內側的白襯衫。"
        "第 11 鏡第 74 格換到兩位女生的反打，之後不計入這項檢查。"
    )


@contextmanager
def before_cuffs():
    """Isolate the original shoulder and collar from later jacket corrections."""
    from unittest.mock import patch
    import sweep_sleeve, sweep_barrel

    with patch.object(sweep_sleeve, "cup_pressure", lambda a: None), patch.object(
        sweep_sleeve, "clink_lining", return_value=None
    ), patch.object(sweep_barrel, "active", return_value=False):
        yield


def try_allowances(work):
    """Measure the same seam at five widths without moving the camera or arm."""
    import bpy, location
    from lens import expose
    from score import LENGTH
    from sweep_probe import prepare as dress, takes
    from sweep_sections import source_time

    shot, who, tick = "11", "Junior", 31
    t = next(t for t in takes(work, shot) if t.who == who)
    # Reproduce the seam-width trial before adjusting the secondary shrug.
    # The final fit is inspected during photography, with the new motion.
    from unittest.mock import patch
    import sweep_motion

    with before_cuffs(), patch.object(
        sweep_motion, "cup_relief", lambda t, tag, h: np.zeros_like(h)
    ):
        a = dress(t, work)
    parts = mark(a)
    station = load(work), {who: parts}
    keys = [
        ob.data.shape_keys.key_blocks["Turned allowance"]
        for _, ob in parts
        if ob.name.removeprefix("Lining | ").startswith("Set sleeve.L")
    ]
    if len(keys) != 2:
        raise ValueError("Need the outer sleeve and its lining")
    scene = bpy.context.scene
    scene.name = shot
    scene.camera = cam = location.camera(scene, "Sleeve allowance")
    cam.data.dof.use_dof = False
    now = source_time(tick, t.F, LENGTH[shot])
    scene.frame_set(int(now), subframe=now - int(now))
    expose(scene, cam, {}, tick, now)
    rows = []
    for mm in (0, 2, 4, 6, 8):
        for key in keys:
            key.value = mm / 8
        bpy.context.view_layer.update()
        result = read(station, scene, shot, tick)[who]
        rows.append(dict(mm=mm, **result))
    if not rows[0]["shirt_at_armhole"] or rows[-1]["shirt_at_armhole"]:
        raise ValueError(("Could not reproduce and close the seam", rows))
    return dict(shot=shot, actor=who, tick=tick, secondary_relief=False, samples=rows)


def left_rise(scene, actor):
    """Profile along the junior diner's left yoke for the insert in 28a."""
    import bpy
    from sweep_outline import MESHES, contour

    graph = bpy.context.evaluated_depsgraph_get()
    cam = scene.camera.evaluated_get(graph)
    view = np.asarray(cam.calc_matrix_camera(graph, x=1280, y=720) @ cam.matrix_world.inverted())
    pattern = tuple(name.replace(".R", ".L") for name in MESHES)
    grid = np.arange(219, 313, 3)
    columns = [
        contour(ob, graph, view, grid)
        for ob in actor.rig.children
        if ob.type == "MESH" and not ob.hide_render and ob.name.startswith(pattern)
    ]
    profile = np.min(columns, axis=0)
    if not np.isfinite(profile).all() or profile.min() < 0 or profile.max() > 720:
        raise ValueError("Shoulder moved outside the insert")
    rise = float(np.max(profile[grid <= 240]) - np.min(profile[grid >= 252]))
    return dict(rise_px=round(rise, 2), x_px=grid.tolist(), y_px=profile.round(2).tolist())


def reprise(work, who, initial):
    """Rebuild the problem insert, including both layers and the actual lens."""
    from contextlib import ExitStack
    from types import SimpleNamespace
    from unittest.mock import patch

    import bpy, location, party, sweep_table, sweep_shirt
    from sweep_probe import prepare as dress, takes
    from sweep_probe import frame_contacts, table_tree

    t = next(t for t in takes(work, "28a") if t.who == who)
    with ExitStack() as stack:
        if initial:
            import sweep_motion

            stack.enter_context(
                patch.object(sweep_motion, "cup_relief", lambda t, tag, h: np.zeros_like(h))
            )
            stack.enter_context(before_cuffs())
            stack.enter_context(patch.object(sweep_table, "neckline_piece", return_value=None))
            stack.enter_context(patch.object(sweep_shirt, "left_yoke", lambda p, chest: p))
            stack.enter_context(patch.object(sweep_shirt, "under_yoke", lambda a: None))
            stack.enter_context(patch.object(sweep_shirt, "turn_edge", lambda ob, grid: None))
        actor = dress(t, work)
    station = load(work), {who: mark(actor)}
    scene = bpy.context.scene
    scene.camera = cam = location.camera(scene, "Test at the lip of the table")
    cam.data.dof.use_dof = False
    # The camera in 28a takes no target from the head mark, unlike 21.
    stand = SimpleNamespace(pose=lambda *args: None)
    shot = SimpleNamespace(players=stand, art=stand, cam=cam, shot="28a", hero=np.zeros((t.F, 3)))
    b, _ = sweep_table.surface(t)
    table = {who: (actor, b, table_tree(b))}
    rows = []
    for i in (1, 17, 84):
        scene.frame_set(i)
        party.Chorus.goto(shot, i, (i - 1) / (t.F - 1))
        bpy.context.view_layer.update()
        result = read(station, scene, t.shot, i)[who]
        if who == "Junior" and i == 17:
            result["left_shoulder"] = left_rise(scene, actor)
        edge = frame_contacts(table, i)[who]
        if edge.get("touch") or edge.get("lap"):
            raise ValueError((who, i, edge))
        if not initial and (result["lower_neck"] or result["shirt_at_armhole"]):
            raise ValueError((who, i, result))
        rows.append(dict(tick=i, table_min_mm=edge.get("mm"), **result))
    return rows


if __name__ == "__main__":
    import argparse, sys, json
    from pathlib import Path

    m = Path(__file__).resolve().parent
    sys.path[:0] = [str(p) for p in (m, m.parent, m.parents[1], m.parents[1] / "study")]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    report = dict(
        shot="28a",
        projection=[1280, 720],
        fps=25,
        note="Nearest triangle at each pixel centre. Isolated torso and suit, no glasses, table or other actors in the projection. Table contact tested separately.",
        skin_station=END,
        shirt_region_m=dict(actor="Junior", side="L", min_x=0.107, min_z=0.060),
    )
    for who in MEN:
        report[who] = {}
        for version, initial in (("initial", True), ("revised", False)):
            result = reprise(args.work, who, initial)
            print(
                "YOKE",
                who,
                version,
                {k: v for k, v in result[1].items() if k != "left_shoulder"},
                flush=True,
            )
            report[who][version] = result
        if not report[who]["initial"][1]["lower_neck"]:
            raise ValueError((who, "Could not reproduce initial skin exposure"))
    if not report["Junior"]["initial"][1]["shirt_at_armhole"]:
        raise ValueError("Could not reproduce white patch")
    report["left_seam"] = try_allowances(args.work)
    with args.out.open("x") as file:
        json.dump(report, file, indent=2, allow_nan=False)
        file.write("\n")
