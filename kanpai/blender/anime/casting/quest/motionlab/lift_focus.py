"""Six paired crops from the two 28d exports at one third speed. No resizing."""

import argparse
from fractions import Fraction
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from cheers_staging import source
from cut_motion import COLOUR, note, run

# Name, caption, inclusive first and last frame, crop origin in the 720p image.
CUTS = (
    ("Lead", "男主角", "看鎖骨到右側袖山的斜度", 31, 59, 504, 64),
    ("Junior", "後輩", "看右肩和上臂交界的弧度", 31, 59, 88, 64),
    ("Bob", "短髮女生", "看粉色蓬袖下緣的摺線", 60, 80, 186, 76),
    ("Senior", "前輩", "看酒紅外套和白襯衫的交界", 60, 80, 562, 64),
    ("Pony", "馬尾女生", "看左臂伸出時針織衫的腋下", 81, 106, 48, 76),
    ("Host", "店長", "看左袖上緣和肩頭的連接", 81, 106, 632, 64),
)
COUNT = sum(c[4] - c[3] + 1 for c in CUTS)
SIZE = (640, 600)
RATE = Fraction(25, 3)


def stamp(n):
    cs = n * 12
    return f"0:{cs//6000:02}:{cs//100%60:02}.{cs%100:02}"


def cards():
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1280
PlayResY: 720
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: Text,Noto Sans CJK TC,30,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,4,0,0,0,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    lines = [header]

    def label(i, j, x, y, size, c, word):
        code = rf"{{\pos({x},{y})\fs{size}\c&H{c}&}}"
        lines.append(f"Dialogue: 0,{stamp(i)},{stamp(j)},Text,,0,0,0,,{code}{word}\n")

    label(0, COUNT, 26, 30, 34, "95CFF5", "A    原版")
    label(0, COUNT, 666, 30, 34, "CEE477", "B    肩胛與袖根調整後")
    label(0, COUNT, 1080, 30, 26, "DBDAC9", "1/3 倍速")
    base = 0
    for ix, (_, name, desc, a, b, *_) in enumerate(CUTS, 1):
        end = base + b - a + 1
        label(base, end, 26, 689, 29, "DBDAC9", f"0{ix} / 06")
        label(base, end, 158, 689, 32, "EEF5FF", name)
        label(base, end, 364, 689, 29, "DBDAC9", desc)
        for f in range(a, b + 1):
            i = base + f - a
            label(i, i + 1, 1010, 689, 26, "DBDAC9", f"28d    第 {f} 格")
        base = end
    return "".join(lines)


def lanes(index, prefix):
    parts = [
        f"[{index}:v]split={len(CUTS)}" + "".join(f"[{prefix}raw{i}]" for i in range(len(CUTS)))
    ]
    for i, (_, _, _, a, b, x, y) in enumerate(CUTS):
        if x % 2 or y % 2 or not 0 <= x <= 640 or not 0 <= y <= 120:
            raise ValueError("Crop outside 4:2:0 grid")
        parts.append(
            f"[{prefix}raw{i}]trim=start_frame={a-1}:end_frame={b},"
            f"crop=640:600:{x}:{y},setpts=PTS-STARTPTS[{prefix}{i}]"
        )
    parts.append(
        "".join(f"[{prefix}{i}]" for i in range(len(CUTS)))
        + f"concat=n={len(CUTS)}:v=1:a=0,settb=1/25,setpts=N[{prefix}]"
    )
    return parts


def check_clock(path):
    result = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "stream=codec_type,time_base,duration_ts,avg_frame_rate,width,height,pix_fmt:frame=pts",
                "-of",
                "json",
                str(path),
            ]
        )
    )
    (v,) = result["streams"]
    tick = Fraction(v["time_base"])
    if (
        v["codec_type"] != "video"
        or (v["width"], v["height"]) != (1280, 720)
        or v["pix_fmt"] != "yuv420p"
        or Fraction(v["avg_frame_rate"]) != RATE
        or tick * v["duration_ts"] != COUNT / RATE
        or [f["pts"] * tick for f in result["frames"]] != [i / RATE for i in range(COUNT)]
    ):
        raise ValueError("Wrong speed or incomplete comparison")


def inspect_pixels(clip, ref, x, work):
    # Compare each output crop to the same pixels in the source cut. Ignore label bands.
    parts = lanes(1, "ref")
    log = f"check{x}.txt"
    parts += [
        f"[0:v]crop=640:600:{x}:60,settb=1/25,setpts=N[actual]",
        f"[actual][ref]psnr=stats_file={log}:shortest=1[psnr]",
    ]
    run(
        [
            "-threads",
            "1",
            "-i",
            str(clip),
            "-threads",
            "1",
            "-i",
            str(ref),
            "-filter_complex_threads",
            "1",
            "-filter_complex",
            ";".join(parts),
            "-map",
            "[psnr]",
            "-an",
            "-f",
            "null",
            "-",
        ],
        cwd=work,
    )
    results = [
        dict(k.split(":", 1) for k in l.split()) for l in (work / log).read_text().splitlines()
    ]
    if [int(k["n"]) for k in results] != list(range(1, COUNT + 1)):
        raise ValueError("Missing crops")
    floor = min(float(k["psnr_y"]) for k in results)
    if not 38.0 <= floor < 100.0:
        raise ValueError(("Wrong source or trim", x, floor))
    return floor


def pair(before, after, out):
    before, after, out = map(Path.resolve, (before, after, out))
    a, b = source(before), source(after)
    if (
        a["sha256"] == b["sha256"]
        or a["soundtrack"] != b["soundtrack"]
        or a["shutter"] != b["shutter"]
        or out.suffix != ".mp4"
        or out.exists()
        or out.with_suffix(".json").exists()
    ):
        raise ValueError("Expected two versions of the same shot and a fresh output")
    out.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=out.parent) as folder:
        work = Path(folder)
        (work / "cards.ass").write_text(cards())
        graph = (
            lanes(0, "a")
            + lanes(1, "b")
            + [
                "[a][b]hstack=inputs=2:shortest=1,pad=1280:720:0:60:color=0x10242E,"
                "settb=1/25,setpts=3*N,ass=cards.ass[pair]"
            ]
        )
        movie = work / "focus.mp4"
        run(
            [
                "-threads",
                "1",
                "-i",
                str(before),
                "-threads",
                "1",
                "-i",
                str(after),
                "-filter_complex_threads",
                "1",
                "-filter_complex",
                ";".join(graph),
                "-map",
                "[pair]",
                "-an",
                "-map_chapters",
                "-1",
                "-r",
                str(RATE),
                "-c:v",
                "libx264",
                "-preset",
                "fast",
                "-threads",
                "2",
                "-crf",
                "13",
                "-pix_fmt",
                "yuv420p",
                *COLOUR,
                "-movflags",
                "+faststart",
                str(movie),
            ],
            cwd=work,
        )
        check_clock(movie)
        scores = [inspect_pixels(movie, take, x, work) for take, x in ((before, 0), (after, 640))]
        note(
            movie,
            shot="28d",
            before=a["sha256"],
            after=b["sha256"],
            frames=COUNT,
            fps=str(RATE),
            duration=float(COUNT / RATE),
            audio=False,
            dimensions=[1280, 720],
            crop_size=SIZE,
            windows=[dict(who=n, first=f, last=l, x=x, y=y) for n, _, _, f, l, x, y in CUTS],
            min_luma_psnr_db=scores,
        )
        movie.replace(out)
        movie.with_suffix(".json").replace(out.with_suffix(".json"))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("before", "after", "out"):
        p.add_argument(k, type=Path)
    pair(**vars(p.parse_args()))
