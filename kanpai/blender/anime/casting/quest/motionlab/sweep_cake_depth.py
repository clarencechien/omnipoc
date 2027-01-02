"""Diagnose when the cake hides a hand without touching it.

Use a verified shot 10 pickup, including its clean movie and sidecar.
Run in Blender with -- WORK PICKUPS OUT. Measurements are in scene coordinates
and only use solid geometry. The overhead view omits the other performers.
"""

from pathlib import Path
import argparse, json, sys, tempfile
import numpy as np

M = Path(__file__).resolve().parent
sys.path[:0] = [str(p) for p in (M, M.parent, M.parents[1], M.parents[1] / "study")]
import sweep_platter
from joints import point
from score import BOUNDS

SIDES = (".L", ".R")
TICK = 54
STEM = "kanpai-sweep-depth"


def probe(work):
    import bpy
    from mathutils import Vector
    import sweep_applause as a

    from sweep_stage import fitting

    with fitting("10"):
        platter = a.delivery(work).platter
        t = next(x for x in a.takes(work, "10") if x.who == "Lead")
        hero = a.prepare(t, work)
        sweep_platter.require_actor(hero, "Lead")
        scene = bpy.context.scene
        cam = a.camera(scene, "Service")
        arms = a.surfaces((k, v) for k, v in hero.surfaces.items() if k in ["Arm.L", "Arm.R"])
        _, cake = a.still_life(scene)
        objects = sorted(cake)
        back = max(o.hi[1] for o in cake.values())
        tips = {
            s: np.stack([point(t.world, t.at(f"Finger.{k}.3" + s, 1)) for k in range(1, 6)], axis=1)
            for s in SIDES
        }

        def trace(eye, tip):
            v = tip - eye
            stop = np.linalg.norm(v)
            records = []
            for index, name in enumerate(objects):
                hit, _, _, dist = (
                    cake[name].tree().ray_cast(Vector(eye), Vector(v / stop), float(stop))
                )
                if hit is not None:
                    records.append((dist, index))
            if not records:
                return None
            depth, part = min(records)
            return [part, round(float(1000 * (stop - depth)), 2)]

        results = []
        for i in range(1, sweep_platter.LAST + 1):
            scene.frame_set(i)
            a.frame_camera(cam, i, platter)
            sweep_platter.lens(cam, i)
            bpy.context.view_layer.update()
            graph = bpy.context.evaluated_depsgraph_get()
            center = platter[i - 1]
            eye = np.asarray(cam.evaluated_get(graph).matrix_world)[:3, 3] - center
            row = dict(tick=i)
            for tag in SIDES:
                skin = a.Surface(*arms["Arm" + tag], graph)
                gap = (skin.lo[1] - center[1] - back) * 1000
                row[tag] = dict(
                    separation_mm=round(float(gap), 3),
                    rays=[trace(eye, z - center) for z in tips[tag][i - 1]],
                )
            results.append(row)
        return dict(
            shot="10",
            actor="Lead",
            platter=sweep_platter.profile(),
            objects=objects,
            frames=results,
            units="Each clearance is the gap on world Y between the back of the entire dish and the front of the evaluated arm skin. It is a lower bound when positive. Rays run from the camera to the five distal bone endpoints, thumb first. Each hit is [zero-based object index, mm from first dish surface to endpoint along that ray]. Null only means this dish does not mask that point. Excludes fire, smoke and other diners.",
        )


def check(data):
    rows = data["frames"]
    names = data["objects"]
    if (
        data["shot"] != "10"
        or data["actor"] != "Lead"
        or data["platter"] != sweep_platter.profile()
        or [r["tick"] for r in rows] != list(range(1, sweep_platter.LAST + 1))
    ):
        raise ValueError("Use the complete first camera from the current birthday shot")
    if (
        len(names) != 14
        or sorted(set(names)) != names
        or not all(
            any(q in n for n in names)
            for q in ("Arita | bone", "Chantilly", "Tochiotome", "Two dozen candles")
        )
    ):
        raise ValueError("Check the plate, cream, berries and candles")
    summary = {}
    for tag in SIDES:
        points = 0
        for frame in rows:
            row = frame[tag]
            gap = row["separation_mm"]
            if not (np.isfinite(gap) and gap > 0 and len(row["rays"]) == 5):
                raise ValueError((tag, "Unproven separation or missing finger"))
            for hit in row["rays"]:
                if hit is None:
                    continue
                if (
                    not isinstance(hit, list)
                    or len(hit) != 2
                    or type(hit[0]) is not int
                    or not 0 <= hit[0] < len(names)
                    or not np.isfinite(hit[1])
                    or hit[1] + 0.006 < gap
                ):
                    raise ValueError((tag, "Invalid occluder or depth"))
                points += 1
        low, idx = min((r[tag]["separation_mm"], r["tick"]) for r in rows)
        summary[tag] = dict(mm=low, tick=idx, hits=points)
    narrow = rows[TICK - 1]
    if (
        summary[".R"]["tick"] != TICK
        or not 15 <= summary[".R"]["mm"] <= 16
        or summary[".L"]["mm"] < 55
        or [hit is not None for hit in narrow[".R"]["rays"]] != [True] * 4 + [False]
        or not all(narrow[".L"]["rays"])
    ):
        raise ValueError("Re-select the critical frame and review its label")
    return summary


def overhead(work, dest, tick=TICK, spp=18, size=(960, 696)):
    """Measure the same pose from above. No seats, server or neighbouring sleeves."""
    import bpy, sweep_applause as a
    from confection import Cake
    from stage import setup
    from studio import lamp, shoot
    from party import BIRTHDAY_MUGS, birthday_mats
    from dining import pour
    from sweep_table import PUB_TABLE

    from sweep_stage import fitting

    with fitting("10"):
        platter = a.delivery(work).platter
        t = next(x for x in a.takes(work, "10") if x.who == "Lead")
        s, cam = setup("10", (0.117, 0.142, 0.192), -1.08)
        cam.data.type = "ORTHO"
        cam.rotation_mode = "XYZ"
        cam.rotation_euler = (0, 0, 0)
        cam.location = (0, 0.274, 2.15)
        cam.data.ortho_scale = 0.975
        cam.data.dof.use_dof = False
        hero = a.prepare(t, work, scene=s)
        sweep_platter.require_actor(hero, "Lead")
        cake = Cake(s, "10", platter)
        birthday_mats(PUB_TABLE.top)
        for x, y, rot in BIRTHDAY_MUGS:
            pour((x, y, 0.817), rot)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, PUB_TABLE.top - 0.036))
        board = bpy.context.object
        board.name = "Work light | tabletop"
        board.dimensions = (3.42, 1.10, 0.072)
        mat = bpy.data.materials.new("Table | solid colour")
        mat.use_nodes = True
        mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (
            0.22,
            0.068,
            0.032,
            1,
        )
        board.data.materials.append(mat)
        lamp(s, "Window", (-0.4, -0.73, 2.22), (0, 0.17, 0.817), 127.0, 1.15, (1.0, 0.795, 0.664))
        lamp(s, "Ceiling", (0.95, 0.32, 2.6), (0, 0.15, 0.82), 94.0, 1.78, (0.731, 0.81, 1.0))
        s.frame_set(tick)
        cake(tick, float(t.u[tick - 1]))
        bpy.context.view_layer.update()
        s.cycles.device = "CPU"
        s.cycles.samples = spp
        s.cycles.max_bounces = 4
        shoot(s, dest, *size, True, 93)


def print_at(folder):
    from sweep_render import confirm

    paths = [
        p for p in folder.glob("10-???-???.mp4") if int(p.stem[3:6]) <= TICK <= int(p.stem[7:10])
    ]
    if len(paths) != 1:
        raise ValueError("Select only the revised birthday pickup")
    movie = paths[0]
    raw = json.loads(movie.with_suffix(".json").read_bytes())
    part = confirm(movie, "10", raw["lo"], raw["hi"], raw["spp"])
    if [sweep_platter.check_frame(r) for r in part["frames"]] != list(
        range(part["lo"], part["hi"] + 1)
    ):
        raise ValueError("Inspect the birthday frame order")
    return movie, part


def sheet(photo, movie, part, dest, summary):
    from sweep_compare import clock, labels, run

    wd = photo.parent
    mm = summary[".R"]["mm"]
    labels(
        wd / "titles.ass",
        "10",
        clock(BOUNDS["10"][0] + TICK - 1),
        "蛋糕後面的手　·　第 54 格",
        f"主角的右手在畫面左邊。沿桌面前後量，右手臂的皮膚和蛋糕盤至少隔了 {mm:.1f} 毫米。",
        "正片鏡位　·　看草莓旁邊的小指",
        later="正上方　·　只留主角和桌上物件",
        caption_y=610,
    )
    filt = (
        f"[0:v]trim=start_frame={TICK-part['lo']}:end_frame={TICK-part['lo']+1},setpts=PTS-STARTPTS,"
        "crop=992:720:144:0,scale=600:436:flags=lanczos,setsar=1[l];"
        "[1:v]scale=600:436:flags=lanczos,setsar=1[r];"
        "[l]pad=1280:720:32:119:color=0x19191F[x];[x][r]overlay=x=648:y=119:shortest=1,ass=titles.ass[v]"
    )
    run(
        [
            "-threads",
            "1",
            "-i",
            str(movie.resolve()),
            "-i",
            str(photo.resolve()),
            "-filter_complex_threads",
            "1",
            "-filter_complex",
            filt,
            "-map",
            "[v]",
            "-frames:v",
            "1",
            "-threads",
            "1",
            "-q:v",
            "3",
            "-pix_fmt",
            "yuvj444p",
            str(dest.resolve()),
        ],
        cwd=wd,
    )


def main(argv):
    from sweep_compare import digest

    ap = argparse.ArgumentParser(description=__doc__)
    for name in ("work", "pickups", "out"):
        ap.add_argument(name, type=Path)
    args = ap.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    report = args.out / (STEM + ".json")
    dest = report.with_suffix(".jpg")
    if dest.exists() or report.exists():
        raise FileExistsError("Use fresh paths")
    movie, part = print_at(args.pickups)
    record = probe(args.work)
    stats = check(record)
    with tempfile.TemporaryDirectory(prefix="witness-") as d:
        view = Path(d) / "top.jpg"
        overhead(args.work, view)
        sheet(view, movie, part, dest, stats)
    record.update(critical=TICK, print_sha256=part["sha256"], sheet_sha256=digest(dest))
    with report.open("x") as f:
        json.dump(record, f, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    print("DEPTH", check(json.loads(report.read_bytes())), flush=True)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else sys.argv[1:])
