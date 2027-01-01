"""Compare the typing hands from fixed cameras on each side of the desk.

Capture twice in Blender with WORK FOLDER, once with --initial and once
without. Assemble the sheet using python3 sweep_desk_views.py --sheet
FOLDER OUTPUT.jpg. These inspection cameras are never used in the film.
"""

from pathlib import Path
from contextlib import nullcontext
from unittest.mock import patch
import argparse
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
# Local frame, side to check, camera target, azimuth, elevation, ortho scale
VIEWS = (
    (28, "L", (0.13, -0.481, 0.782), 96.0, 12.0, 0.232),
    (54, "R", (-0.17, -0.218, 0.786), -90.0, 13.0, 0.774),
    (62, "L", (0.17, -0.218, 0.786), 90.0, 13.0, 0.774),
    (90, "R", (-0.176, -0.145, 0.516), 14.0, 1.0, 0.456),
)
TITLES = {
    28: ("左手按鍵", "看手指和鍵帽的交界。鍵帽下壓，指尖停在底座上方"),
    54: ("右手越過桌緣", "先收手腕，再讓指尖繞過桌面。注意左圖手掌消失的位置"),
    62: ("左手跟著放下", "轉身時左手晚八格放下。查看袖口到指尖的輪廓是否連續"),
    90: ("從桌下看右手", "手掌放到椅側，手指沿著褲管外側放鬆，讓出坐墊的厚度"),
}


def capture(work, folder, before=False, only=None):
    import sweep_stage  # Add paths to the Casting and Quest modules.
    from sequence import compact_pages
    from score import LENGTH
    from sweep_render import build
    from sweep_probe import desks, frame_contacts

    compact_pages(14)
    with (
        patch("sweep_desk.release", lambda t: None) if before else nullcontext(),
        patch("sweep_pocket.active", lambda t: False) if before else nullcontext(),
    ):
        stage = build(work, "04")
    stations = desks(stage, None)
    s = stage.s
    lighting(s, folder)
    for tick, side, at, az, elev, width in VIEWS:
        if only and tick not in only:
            continue
        stage.goto(tick, (tick - 1) / (LENGTH["04"] - 1))
        direct(s, at, az, elev, width)
        near = frame_contacts(stations, tick)["Lead"].get("touch", [])
        hits = [k for k in near if k[0].startswith("Arm." + side)]
        if bool(hits) != (before and tick in (54, 62)) or (not before and near):
            raise ValueError(("Check the uncut scene", tick, near))
        name = expose(s, folder, before, tick)
        print("SIDE", name, "table", hits, "keys", getattr(stage, "depressed", None), flush=True)
    stage.close()


def lighting(s, folder):
    s.cycles.device = "CPU"
    s.cycles.samples = 7
    s.cycles.max_bounces = 4
    s.cycles.glossy_bounces = 2
    s.cycles.diffuse_bounces = 2
    s.cycles.use_adaptive_sampling = False
    if s.render.engine != "CYCLES":
        raise ValueError("Use CPU Cycles")
    folder.mkdir(parents=True, exist_ok=True)


def direct(s, at, az, elev, width):
    import bpy
    from studio import point

    s.camera.data.type = "ORTHO"
    s.camera.data.dof.use_dof = False
    # Protect the working volume (at least 1.3 m before target),
    # but stay inside the set when shooting from the side.
    s.camera.data.clip_start = 2.15
    point(s, *at, az=az, elev=elev, scale=width)
    # Studio.point writes Euler angles. Quest uses a quaternion camera.
    s.camera.rotation_quaternion = s.camera.rotation_euler.to_quaternion()
    bpy.context.view_layer.update()
    from mathutils import Vector

    where = s.camera.matrix_world.inverted() @ Vector(at)
    if abs(where.x) + abs(where.y) + abs(where.z + 3.45) > 1.0e-4:
        raise ValueError("The side view no longer looks at the wrist")


def expose(s, folder, before, tick):
    from studio import shoot
    from sweep_render import quiet, temporary_passes

    name = f"{'first' if before else 'clear'}-{tick}.jpg"
    target = folder / name
    if target.exists():
        raise FileExistsError(target)
    with tempfile.TemporaryDirectory() as d:
        temporary_passes(s, Path(d))
        with quiet():
            shoot(s, target, 960, 540, quality=96)
    return name


def sheet(folder, out, *, views=VIEWS, titles=TITLES, shot="04", original="原收手動作"):
    from sweep_compare import BOUNDS, labels, clock, run

    if out.exists() or out.suffix.lower() != ".jpg":
        raise ValueError("Supply a new JPEG")
    with tempfile.TemporaryDirectory() as d:
        wd = Path(d)
        inputs = []
        for tick, *_ in views:
            title, hint = titles[tick]
            stamp = clock(BOUNDS[shot][0] + tick - 1)
            labels(
                wd / "card.ass",
                shot,
                stamp,
                f"{title}　·　第 {tick} 格",
                hint,
                original,
                caption_y=464,
            )
            names = [str((folder / f"{p}-{tick}.jpg").resolve()) for p in ("first", "clear")]
            row = str(tick) + ".png"
            run(
                [
                    "-i",
                    names[0],
                    "-i",
                    names[1],
                    "-filter_complex_threads",
                    "1",
                    "-filter_complex",
                    "[0:v]scale=600:338:flags=lanczos,setsar=1,pad=616:338:0:0:color=0x181921[left];"
                    "[1:v]scale=600:338:flags=lanczos,setsar=1[right];"
                    "[left][right]hstack,pad=1280:720:32:112:color=0x181921,"
                    "drawbox=32:104:600:3:color=0x857E79:t=fill,drawbox=648:104:600:3:color=0xFFBE63:t=fill,"
                    "ass=card.ass,crop=1280:524:0:0,drawbox=0:522:1280:2:color=0x403f47:t=fill[out]",
                    "-map",
                    "[out]",
                    "-threads",
                    "1",
                    "-frames:v",
                    "1",
                    row,
                ],
                cwd=wd,
            )
            inputs += ["-i", row]
        run(
            [
                *inputs,
                "-filter_complex_threads",
                "1",
                "-filter_complex",
                f"vstack=inputs={len(views)}",
                "-q:v",
                "2",
                "-threads",
                "1",
                "-frames:v",
                "1",
                str(out.resolve()),
            ],
            cwd=wd,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--initial", action="store_true")
    parser.add_argument("--only", nargs="+", type=int, choices=tuple(TITLES))
    parser.add_argument("--sheet", action="store_true")
    opts = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else None)
    if opts.sheet:
        if opts.only or opts.initial:
            parser.error("Use --sheet by itself")
        sheet(opts.work, opts.folder)
    else:
        capture(opts.work, opts.folder, opts.initial, opts.only)
