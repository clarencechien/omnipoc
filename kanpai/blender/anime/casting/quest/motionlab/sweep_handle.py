"""Show how the camera foreshortens the right hand around the glass.

Blender -- WORK PRINTS OUTPUT. PRINTS is the directory with the final
shot 13 parts. The alternate view uses the same hand, rig, sleeve, handle
and contact pose as the production shot. Only hide the rest of the scene,
change the view and replace the clear handle finish so the fingers read.
"""

import sys, json, tempfile, argparse
from pathlib import Path
from types import SimpleNamespace
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (HERE, HERE.parent, HERE.parents[1], HERE.parents[1] / "study")]
import sweep_audit as audit
from score import LENGTH, BOUNDS
import sweep_tankard as cup
from sweep_stage import fitting

STEM = "kanpai-sweep-handle"
TICK = 86
DIGITS = ("thumb", "index", "middle", "ring", "little")


def bends(joints):
    segments = np.diff(joints, axis=-2)
    lengths = np.linalg.norm(segments, axis=-1)
    if not (
        joints.shape[-2] == 4
        and joints.shape[-1] in (2, 3)
        and np.isfinite(lengths).all()
        and (lengths > 1e-7).all()
    ):
        raise ValueError("Check four distinct, finite finger points")
    q = segments / lengths[..., None]
    return np.degrees(np.arccos(np.clip((q[..., 1:, :] * q[..., :-1, :]).sum(axis=-1), -1.0, 1.0)))


def observe(work):
    import bpy, party
    from sweep_rally_check import camera_matrix
    from sweep_stage import prepare
    from joints import point
    from stage import setup

    with fitting("13"):
        takes = {t.who: t for t in audit.takes(work, "13")}
        t = takes["Lead"]
        old = audit.grip(t)[".R"]
        for who in ["Lead", "Senior"]:
            prepare(takes[who], work)
    s, cam = setup("13")
    fixed = SimpleNamespace(pose=lambda *args: None)
    setup_view = SimpleNamespace(
        shot="13",
        players=fixed,
        art=fixed,
        cam=cam,
        drivers=(),
        effects=(),
        actors={"Senior": SimpleNamespace(take=takes["Senior"])},
    )
    party.Party.goto(setup_view, TICK, float(t.u[TICK - 1]))
    bpy.context.view_layer.update()
    view = camera_matrix(cam, bpy.context.evaluated_depsgraph_get())
    now = audit.grip(t)[".R"]
    record = {}
    for d, name in enumerate(DIGITS, 1):
        a, b, c = [f"Finger.{d}.{i}.R" for i in (1, 2, 3)]
        arm = np.stack([t.at(a, 0), t.at(a, 1), t.at(b, 1), t.at(c, 1)], axis=1)
        world = point(t.world[:, None], arm)
        screen = audit.projected_xy(view, world[TICK - 1])
        frame = point(np.linalg.inv(t.props[".R"])[:, None], arm) * 1000
        curve = bends(frame)
        record[name] = dict(
            post_mm=frame[TICK - 1].round(5).tolist(),
            frame_px=screen.round(5).tolist(),
            space_deg=curve[TICK - 1].round(3).tolist(),
            image_deg=bends(screen).round(3).tolist(),
            range_deg=np.stack([curve.min(axis=0), curve.max(axis=0)]).round(3).tolist(),
        )
    return dict(
        shot="13",
        actor=t.who,
        side=".R",
        tick=TICK,
        length=t.F,
        lens_mm=round(cam.data.lens, 5),
        grip_drift_mm=round(float(np.max(np.linalg.norm(now - old, axis=-1)) * 1000), 6),
        digits=record,
    )


def cutaway(work):
    import bpy
    from glassware import Stein
    from sweep_probe import prepare
    from sweep_tankard import parts, objects
    from stage import setup
    from studio import lamp

    with fitting("13"):
        t = next(x for x in audit.takes(work, "13") if x.who == "Lead")
        s, cam = setup("13", (0.084, 0.117, 0.174), -0.53)
        hero = prepare(t, work, scene=s)
        anchor = hero.drinks[".R"]
        Stein(hero, t, ".R", anchor)
        bar = parts(anchor)["Tankard | handle"]
        mat = bpy.data.materials.new("Section | post")
        mat.use_nodes = True
        node = mat.node_tree.nodes["Principled BSDF"]
        node.inputs["Base Color"].default_value = (0.025, 0.34, 0.42, 1)
        node.inputs["Roughness"].default_value = 0.28
        node.inputs["Metallic"].default_value = 0.39
        bar.data.materials[0] = mat
        shown = {v for k, v in objects(hero, ".R").items() if k != ".L"}
        shown.update(
            ob
            for k, ob in hero.surfaces.items()
            if k.startswith("Nail Finger.") and k.endswith(".R")
        )
        for mesh in s.objects:
            if mesh.type in ("MESH", "CURVE") and mesh != bar and mesh not in shown:
                mesh.hide_render = True
        s.frame_set(TICK)
        bpy.context.view_layer.update()
        x = anchor.matrix_world.copy()
        if not np.allclose(np.asarray(x), (t.world @ t.props[".R"])[TICK - 1], atol=0.000003):
            raise ValueError("Retain the original wrist and cup")
        from mathutils import Vector

        for name, where, w, sz, tint in [
            ("Key", (0.38, -0.43, 0.62), 15, 0.47, (1.0, 0.82, 0.66)),
            ("Edge", (-0.41, 0.28, 0.18), 10, 0.32, (0.69, 0.83, 1.0)),
            ("Fill", (0.33, 0.24, -0.14), 4, 0.33, (1.0, 0.92, 0.87)),
        ]:
            lamp(s, name, x @ Vector(where), x.translation, w, sz, tint)
        cam.data.type = "ORTHO"
        cam.data.dof.use_dof = False
        cam.data.clip_start = 0.01
        cam.rotation_mode = "QUATERNION"
        s.cycles.device = "CPU"
        s.cycles.max_bounces = 4
        return s, cam, x


def place_camera(cam, x, eye, focus, size):
    from mathutils import Vector

    aim = Vector(eye).normalized()
    cam.location = x @ (Vector(focus) + aim)
    cam.rotation_quaternion = x.to_quaternion() @ (-aim).to_track_quat("-Z", "Y")
    cam.data.ortho_scale = size


def check(record):
    n = LENGTH["13"]
    if (
        record["shot"] != "13"
        or record["actor"] != "Lead"
        or record["side"] != ".R"
        or record["tick"] != TICK
        or record["length"] != n
        or not 62.46 < record["lens_mm"] < 62.48
        or not 0 <= record["grip_drift_mm"] < 0.01
        or set(record["digits"]) != set(DIGITS)
    ):
        raise ValueError("Check the take, lens, hand and joint paths")
    for name, d in record["digits"].items():
        bounds = np.asarray(d["range_deg"])
        if (
            bounds.shape != (2, 2)
            or not np.isfinite(bounds).all()
            or bounds.min() < 0
            or bounds.max() > 180
            or not np.all((bounds[0] <= d["space_deg"]) & (bounds[1] >= d["space_deg"]))
        ):
            raise ValueError((name, "Check the range of motion"))
        for plane, field, width in [("post_mm", "space_deg", 3), ("frame_px", "image_deg", 2)]:
            xyz = np.asarray(d[plane])
            if (
                xyz.shape != (4, width)
                or np.asarray(d[field]).shape != (2,)
                or not np.allclose(bends(xyz), d[field], rtol=0, atol=0.002)
            ):
                raise ValueError((name, plane, "Check the joint coordinates against both turns"))
    middle = record["digits"]["middle"]
    if not 57 < middle["space_deg"][0] < 58 or not 17 < middle["image_deg"][0] < 18:
        raise ValueError("Reframe and relabel the middle finger")
    count = cup.confirm_hold("Lead", ".R", record["glass"], n)
    if record["samples"] != cup.SAMPLE or sorted(record["parts"]) != sorted(cup.PARTS):
        raise ValueError("Check glass shape and number of finger samples")
    return count


def require(take, folder):
    """Bind the wrist and handle study to the exact photographed source, including later pickups."""
    import hashlib

    data = json.loads((folder / (STEM + ".json")).read_bytes())
    count = check(data)
    choices = [part for part in take["sources"] if part["lo"] <= TICK <= part["hi"]]
    if (
        not choices
        or choices[-1].get("sha256") != data["print_sha256"]
        or hashlib.sha256((folder / (STEM + ".jpg")).read_bytes()).hexdigest()
        != data["sheet_sha256"]
    ):
        raise ValueError("Recreate the grip photograph on the selected frame")
    m = data["digits"]["middle"]
    return (
        f"第 13 鏡[同一隻手的兩個視角](kanpai-sweep-handle.jpg)取第 {TICK} 格。"
        f"中指近側指間關節在空間中彎了 {m['space_deg'][0]:.1f}°，投影到畫面為 {m['image_deg'][0]:.1f}°。"
        f"[雙手、右袖與酒杯](kanpai-sweep-handle.json)共驗 {count:,} 對表面，沒有相交。"
        "這裡量的是姿勢與間隙，沒有測握力。"
    )


def photograph(source, folder, work, record):
    from studio import shoot
    from sweep_compare import clock, labels, second_view, digest
    from sweep_render import confirm
    import sweep_barrel

    check(record)
    part = json.loads(source.with_suffix(".json").read_bytes())
    info = confirm(source, "13", part["lo"], part["hi"], part["spp"])
    if not part["lo"] <= TICK <= part["hi"] or any(
        x["config"].get("clink_barrel") != sweep_barrel.version("13") for x in info["frames"]
    ):
        raise ValueError("Use the source with the fitted right cuff and frame 86")
    dest = folder / (STEM + ".jpg")
    report = dest.with_suffix(".json")
    if dest.exists() or report.exists():
        raise FileExistsError("Choose a fresh output directory")
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="turn-") as scratch:
        wd = Path(scratch)
        photo = wd / "handle.jpg"
        s, cam, x = cutaway(work)
        place_camera(cam, x, (0.72, -0.56, 0.53), (0.012, 0.025, -0.011), 0.289)
        s.cycles.samples = 24
        shoot(s, photo, 960, 696, True, 96)
        m = record["digits"]["middle"]
        labels(
            wd / "titles.ass",
            "13",
            clock(BOUNDS["13"][0] + TICK - 1),
            "握著杯把，手指為什麼看起來很直？",
            f"中指靠近掌心的指間關節彎了 {m['space_deg'][0]:.1f}°，從正片看只剩 {m['image_deg'][0]:.1f}°。再看右圖的指尖怎麼繞到杯把後面。",
            "第 86 格　·　正片鏡位放大",
            later="同一格　·　從杯身這一側看，杯把換成藍色",
            caption_y=608,
        )
        second_view(photo, source, info, dest, TICK, "392:284:320:248")
    record.update(print_sha256=info["sha256"], sheet_sha256=digest(dest))
    with report.open("x", encoding="utf8") as f:
        json.dump(record, f, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        f.write("\n")


def deliver(work, prints, out, glass):
    record = observe(work)
    record.update(
        glass=glass,
        parts=list(cup.PARTS),
        samples=cup.SAMPLE,
        units="At the mug, in millimetres. In the unscaled 1280 by 720 view, in pixels. Angles are changes in bone direction, including the hidden joints. Finger-to-glass minima are sampled upper bounds in millimetres.",
    )
    sources = [
        p for p in prints.glob("13-???-???.mp4") if int(p.stem[3:6]) <= TICK <= int(p.stem[7:10])
    ]
    if len(sources) != 1:
        raise ValueError("Select the final shot 13 print without duplicates")
    photograph(sources[0], out, work, record)
    print("GRIP", check(record), record["digits"]["middle"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("work", "prints", "output"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    with fitting("13"):
        result = cup.inspect(args.work, "Lead", range(1, LENGTH["13"] + 1), shot="13")
    deliver(args.work, args.prints, args.output, result)
