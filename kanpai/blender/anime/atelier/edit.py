"""Assemble the four takes and project the saved skeletons onto the same frames."""

from pathlib import Path
import sys, subprocess, json
from PIL import Image, ImageDraw, ImageEnhance

D = Path(__file__).resolve().parent
sys.path[:0] = [str(D.parent / p) for p in ["cycles", "ensemble"]]
from beats import BOUNDS, TAKES
from bones import card, INK, WHITE, AQUA, GOLD, LINKS


def sheet(work):
    with Image.open(work / "lineup/28d/0064.png") as img:
        img.save(D / "cast.jpg", quality=96, subsampling=0)
        base = ImageEnhance.Brightness(img).enhance(0.62)
    draw = ImageDraw.Draw(base)
    for rig in json.loads((work / "lineup.json").read_text()).values():
        # The hip and shoulder sockets are offset children of Spine.
        # Trace the offset separately from the colored, deforming bones.
        for side in (".R", ".L"):
            for joint, index in (("Thigh", 0), ("Clavicle", 1)):
                ends = [tuple(rig["Spine"][index]), tuple(rig[joint + side][0])]
                draw.line(ends, fill=INK, width=4)
                draw.line(ends, fill="#afbed0", width=2)
        for name, points in rig.items():
            if name.startswith(("ClavicleTip", "Elbow", "Hand", "Knee", "Head")):
                continue
            color = AQUA if name.endswith(".L") else GOLD if name.endswith(".R") else WHITE
            start, end = map(tuple, points)
            digit = name.startswith("Digit")
            w = 1 if digit else 3
            draw.line([start, end], fill=INK, width=w + 2)
            draw.line([start, end], fill=color, width=w)
            if not digit:
                draw.circle(start, 4, fill=WHITE, outline=INK, width=1)
    base.save(D / "rigs.jpg", quality=96, subsampling=0)


def ff(*args):
    return ["ffmpeg", "-v", "error", "-xerror", "-y", *map(str, args)]


def edit(work):
    manifest = work / "takes.txt"
    manifest.write_text("".join(f"file '{cut}.mp4'\n" for cut in TAKES))
    # Reference song excerpts have already been faded and trimmed in the previous edit.
    movie = D / "four.mp4"
    subprocess.run(
        ff(
            "-f",
            "concat",
            "-safe",
            "1",
            "-i",
            manifest,
            "-i",
            D.parent / "native/four.mp4",
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-c",
            "copy",
            "-movflags",
            "+faststart",
            movie,
        ),
        check=True,
    )
    LINKS.append((6, 10))
    read = ff("-i", movie, "-f", "rawvideo", "-pix_fmt", "rgb24", "-")
    write = ff(
        "-f",
        "rawvideo",
        "-s",
        "1280x720",
        "-pix_fmt",
        "rgb24",
        "-r",
        25,
        "-i",
        "-",
        "-i",
        movie,
        "-map",
        "0:v",
        "-map",
        "1:a",
        "-c:v",
        "libx264",
        "-threads",
        3,
        "-preset",
        "veryfast",
        "-crf",
        16,
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "copy",
        "-movflags",
        "+faststart",
        D / "bones.mp4",
    )
    with subprocess.Popen(read, stdout=subprocess.PIPE) as decoder, subprocess.Popen(
        write, stdin=subprocess.PIPE
    ) as enc:
        for cut in TAKES:
            a, b = BOUNDS[cut]
            poses = json.loads((work / f"{cut}-poses.json").read_text())
            for i in range(b - a):
                p, c = poses[round(i * len(poses) / (b - a))]
                img = Image.frombytes("RGB", (1280, 720), decoder.stdout.read(1280 * 720 * 3))
                enc.stdin.write(card(cut, i + 1, p, c, img).tobytes())
        assert not decoder.stdout.read(1)
    assert not decoder.returncode and not enc.returncode


def compare():
    # Same frame numbers on both sides, with both pictures reduced equally.
    from bones import FONT

    graph = []
    for i, label in enumerate(("上一版", "新版人物與場景")):
        graph.append(
            f"[{i}:v]scale=800:450:flags=lanczos,setsar=1,pad=800:504:0:54:0x101926,"
            f"drawtext=fontfile={FONT}:text='{label}':fontsize=23:fontcolor=white:"
            f"x=(w-text_w)/2:y=13[v{i}]"
        )
    graph.append("[v0][v1]hstack=inputs=2:shortest=1[v]")
    subprocess.run(
        ff(
            "-i",
            D.parent / "native/four.mp4",
            "-i",
            D / "four.mp4",
            "-filter_complex_threads",
            2,
            "-filter_complex",
            ";".join(graph),
            "-map",
            "[v]",
            "-map",
            "1:a",
            "-c:v",
            "libx264",
            "-threads",
            3,
            "-preset",
            "veryfast",
            "-crf",
            16,
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "copy",
            "-movflags",
            "+faststart",
            D / "compare.mp4",
        ),
        check=True,
    )


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    sheet(work)
    if "--sheet" not in sys.argv:
        edit(work)
        compare()
