"""Render an alternate camera and a second facial sculpt on four acting beats."""

from pathlib import Path
import sys
import subprocess
import argparse

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from paint import Film, gl
from closeup import refine
from timeline import cuts
from voice import BOUNDS

TAKES = {"11": (1, 32), "19": (48, 85), "28d": (81, 111), "30b": (74, 111)}


def single(scene, start, end):
    """Use the original dolly and smoothly pan towards the actor."""
    source = scene.camera
    data = bpy.data.cameras.new("Single")
    cam = bpy.data.objects.new("Single", data)
    scene.collection.objects.link(cam)
    cam.rotation_mode = "QUATERNION"
    path = []
    for f in range(start, end + 1):
        scene.frame_set(f)
        focus = scene.objects["Lead.Head"].matrix_world @ Vector((0, -0.037, -0.029))
        path.append((source.matrix_world.translation.copy(), focus))
    for i, (origin, target) in enumerate(path):
        track = path[max(0, i - 5) : i + 6]
        aim = sum((v for _, v in track), Vector()) / len(track)
        aim = target.lerp(aim, 0.77)
        side = (aim - origin).cross(Vector((0, 0, 1))).normalized()
        aim += side * {"11": 0.028, "19": -0.073, "28d": -0.048, "30b": 0.085}[scene.name]
        cam.location = origin
        cam.rotation_quaternion = (aim - origin).to_track_quat("-Z", "Y")
        data.lens = (aim - origin).length * (35.7 + 1.9 * i / (end - start))
        for key in ("location", "rotation_quaternion"):
            cam.keyframe_insert(key, frame=start + i)
        data.keyframe_insert("lens", frame=start + i)
    scene.camera = cam


def soundtrack():
    """Map Blender frames back to the music and preserve the 25fps facial performance."""
    counts = {row["cut"]: row["frames"] for row in cuts()}
    graph = ["[4:a]asplit=4[s0][s1][s2][s3]"]
    for i, (key, (first, last)) in enumerate(TAKES.items()):
        a, b = BOUNDS[key]
        ratio = (b - a) / counts[key]
        begin = (a + (first - 1) * ratio) / 25
        duration = (last - first + 1) / 25
        graph.append(
            f"[s{i}]atrim=start={begin}:duration={duration*ratio},asetpts=PTS-STARTPTS,"
            f"atempo={ratio},apad,atrim=duration={duration},afade=t=in:d=0.015,"
            f"afade=t=out:st={duration-.040}:d=0.04[a{i}]"
        )
    graph.append("[a0][a1][a2][a3]concat=n=4:v=0:a=1[a]")
    return ";".join(graph)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--shots", type=Path, default=ROOT / "shots")
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--audio", type=Path, help="Full song matching the MV edit")
    parser.add_argument("--assemble-only", action="store_true")
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--only", nargs="+", choices=TAKES, default=list(TAKES))
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.assemble_only:
        args.only = []
    else:
        ctx = gl.create_standalone_context(backend="egl")
    command = ["ffmpeg", "-v", "error", "-y"]
    for key, (start, end) in TAKES.items():
        folder = args.out / key
        if key in args.only:
            bpy.ops.wm.open_mainfile(
                filepath=str((args.shots / (key + ".blend")).resolve()), load_ui=False
            )
            scene = bpy.context.scene
            refine(scene)
            single(scene, start, end)
            folder.mkdir(parents=True, exist_ok=True)
            film = Film(ctx, scene, 1280, 1.32)
            for f in ([start, (start + end) // 2, end] if args.preview else range(start, end + 1)):
                film.draw(f, folder)
            del film
        command += [
            "-framerate",
            "25",
            "-start_number",
            str(start),
            "-i",
            str(folder / "%04d.png"),
        ]
    if not args.preview:
        for key, (start, end) in TAKES.items():
            for f in range(start, end + 1):
                if not (args.out / key / f"{f:04}.png").is_file():
                    if args.assemble_only:
                        parser.error(f"Missing frame {key}/{f:04}")
                    return
        graph = "".join(f"[{i}:v] " for i in range(4)) + "concat=n=4:v=1:a=0,format=yuv420p"
        maps = ["-map", "[v]"]
        graph += "[v]"
        if args.audio:
            command += ["-i", str(args.audio)]
            graph += ";" + soundtrack()
            maps += ["-map", "[a]", "-c:a", "aac", "-b:a", "192k"]
        subprocess.run(
            command
            + [
                "-filter_complex",
                graph,
                *maps,
                "-c:v",
                "libx264",
                "-crf",
                "15",
                "-movflags",
                "+faststart",
                str(args.out / "faces.mp4"),
            ],
            check=True,
        )


if __name__ == "__main__":
    main()
