"""Half-speed dailies, with projected face crop, original MV clock and live syllable."""

import argparse
import os
from pathlib import Path
import subprocess
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), os.environ.get("KANPAI_LIB", str(HERE / ".deps"))]
from PIL import Image, ImageDraw, ImageFont
from check_acting import edited_indices, owner, lip_gap
from voice import SCORE, BOUNDS, transition

LABELS = {"11": "居酒屋", "19": "辦公室", "28d": "合照", "30b": "雪夜"}
GOLD = "#ffd690"
WHITE = "#f5f2ea"
MUTED = "#9da8bf"


def monitor(scene, face, f, frame):
    scene.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    gap = 1000 * lip_gap(face, dg)

    # Project head-local landmarks. A static crop would miss the mouth on hard cuts.
    def project(p):
        u, v, _ = world_to_camera_view(scene, scene.camera, face.matrix_world @ Vector(p))
        return Vector((frame.width * u, frame.height * (1 - v)))

    x, y = project((0, -0.113, -0.041))
    size = (project((0, 0, 0.23)) - project((0, 0, -0.23))).length
    width = min(frame.height, max(64, round(size)))
    left = min(frame.width - width, max(0, round(x - width / 2)))
    top = min(frame.height - width, max(0, round(y - width / 2)))
    crop = frame.crop((left, top, left + width, top + width))
    return crop, max(0, gap)


def slate(image, cut, frame, gap, fonts, now):
    title, label, kana = fonts
    draw = ImageDraw.Draw(image)
    origin, end = BOUNDS[cut]
    clock = (origin + frame) / 25
    track = SCORE[cut]
    # Show the dominant viseme on the actual retained source frame, including
    # anticipation into the next sound. Keep the MV clock in edited time.
    j, _, _, _, _, blend = transition(cut, now)
    if blend >= 0.5 and j + 1 < len(track):
        j += 1
    draw.rectangle((1022, 0, 1025, 575), fill="#101622")
    draw.text((32, 604), f"{cut.upper()}    {LABELS[cut]}    /    0.5×", font=title, fill=WHITE)
    draw.text((32, 655), f"MV   {int(clock//60):02d}:{clock%60:05.2f}", font=label, fill=MUTED)
    for k in range(max(0, j - 3), min(len(track), j + 4)):
        t, word, vis = track[k]
        pos = 708 + (k - j) * 108
        if k == j:
            draw.rounded_rectangle((pos - 49, 592, pos + 49, 693), radius=13, fill="#343443")
        draw.text((pos, 626), word or "·", font=kana, anchor="mm", fill=GOLD if k == j else WHITE)
        draw.text(
            (pos, 670),
            vis if vis != "rest" else "休止",
            font=label,
            anchor="mm",
            fill=GOLD if k == j else MUTED,
        )
    draw.text((1100, 605), "主角  /  模型唇縫", font=label, fill=MUTED)
    draw.text((1100, 643), f"{gap:04.1f} mm", font=title, fill=GOLD)
    draw.text((1548, 645), f"{frame+1:03d}  /  {end-origin}", font=label, anchor="rm", fill=WHITE)
    draw.rectangle((0, 714, round(1600 * (frame + 1) / (end - origin)), 719), fill=GOLD)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("movie", type=Path, help="Rendered PNG root, containing frames/")
    p.add_argument("reel", type=Path, help="20.92 s reel with matching audio")
    p.add_argument("output", type=Path)
    p.add_argument("--shots", type=Path, default=HERE / "shots")
    p.add_argument("--font", default="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc")
    args = p.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if not args.reel.is_file() or args.output.resolve() == args.reel.resolve():
        p.error("Supply the short reel and a distinct output path")
    fonts = [
        ImageFont.truetype(args.font, n, layout_engine=ImageFont.Layout.BASIC)
        for n in (32, 24, 34)
    ]
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        "1600x720",
        "-framerate",
        "25/2",
        "-i",
        "-",
        "-i",
        str(args.reel),
        "-map",
        "0:v",
        "-map",
        "1:a",
        "-af",
        "atempo=0.5,apad",
        "-shortest",
        "-r",
        "25",
        "-c:v",
        "libx264",
        "-crf",
        "16",
        "-preset",
        "veryfast",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        str(args.output),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as enc:
        for cut, (a, b) in BOUNDS.items():
            bpy.ops.wm.open_mainfile(
                filepath=str((args.shots / f"{cut}.blend").resolve()), load_ui=False
            )
            scene = bpy.context.scene
            face = next(
                o
                for o in scene.objects
                if o.name.split(".")[0] == "Face" and owner(o) == "Rig.Lead"
            )
            for frame, idx in enumerate(edited_indices(scene.frame_end, b - a)):
                path = args.movie / "frames" / cut / f"{idx+1:04d}.png"
                image = Image.new("RGB", (1600, 720), "#101622")
                with Image.open(path) as src:
                    detail, gap = monitor(scene, face, idx + 1, src)
                    image.paste(src.resize((1024, 576), Image.Resampling.LANCZOS), (0, 0))
                    image.paste(detail.resize((576, 576), Image.Resampling.LANCZOS), (1024, 0))
                slate(image, cut, frame, gap, fonts, idx * (b - a) / scene.frame_end / 25)
                enc.stdin.write(image.tobytes())
            print("Reviewed", cut, flush=True)
    if enc.returncode:
        raise subprocess.CalledProcessError(enc.returncode, cmd)


if __name__ == "__main__":
    main()
