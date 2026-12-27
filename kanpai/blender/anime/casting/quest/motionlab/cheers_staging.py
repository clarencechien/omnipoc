"""Show the original lineup above the paired take, in sync at half speed.

Both rows retain their native 1280 by 720 pixels. The top row is a baseline
for the *staging*, different from the earlier shot-by-shot hand comparison.
"""

import argparse
from fractions import Fraction
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from cut_motion import COLOUR, digest, inspect, note, run, sound

COUNT = 146
FPS = 25
SIZE = (1280, 1440)


def source(clip):
    receipt = json.loads(clip.with_suffix(".json").read_bytes())
    if (
        receipt["sha256"] != digest(clip)
        or receipt["shot"] != "28d"
        or receipt["source_frames"] != [4271, 4417]
        or receipt["frames"] != COUNT
        or receipt["fps"] != FPS
        or receipt["lyrics"]
        or receipt["device"] != "CPU"
        or receipt["soundtrack"] != sound(clip)
    ):
        raise ValueError(f"Expected the clean 28d export at {clip}")
    inspect(clip, 1280, 720, COUNT)
    return receipt


def check_clock(dest):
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
                str(dest),
            ]
        )
    )
    (stream,) = result["streams"]
    tick = Fraction(stream["time_base"])
    if (
        stream["codec_type"] != "video"
        or stream["pix_fmt"] != "yuv420p"
        or (stream["width"], stream["height"]) != SIZE
        or Fraction(stream["avg_frame_rate"]) != Fraction(FPS, 2)
        or tick * stream["duration_ts"] != Fraction(2 * COUNT, FPS)
        or [f["pts"] * tick for f in result["frames"]]
        != [Fraction(2 * i, FPS) for i in range(COUNT)]
    ):
        raise ValueError("Expected 146 silent paired frames at half speed")


def measure(clip, reference, y, cwd):
    # Compare every encoded row with its actual source frame. Shifting an
    # entire view by one frame is easy to overlook amidst the different cuts.
    log = f"row-{y}.txt"
    run(
        [
            "-threads",
            "1",
            "-i",
            str(clip),
            "-threads",
            "1",
            "-i",
            str(reference),
            "-filter_complex_threads",
            "1",
            "-filter_complex",
            f"[0:v]crop=1280:720:0:{y},settb=1/25,setpts=N[a];"
            "[1:v]settb=1/25,setpts=N[b];"
            f"[a][b]psnr=stats_file={log}:shortest=1[pair]",
            "-map",
            "[pair]",
            "-an",
            "-f",
            "null",
            "-",
        ],
        cwd=cwd,
    )
    parsed = [
        dict(k.split(":", 1) for k in line.split())
        for line in (cwd / log).read_text().splitlines()
    ]
    if [int(r["n"]) for r in parsed] != list(range(1, COUNT + 1)):
        raise ValueError("Incomplete row comparison")
    floor = min(float(r["psnr_y"]) for r in parsed)
    if not 38 <= floor < 100:
        raise ValueError(("Wrong row or source frame", y, floor))
    return floor


def compare(top, bottom, dest):
    top, bottom, dest = map(Path.resolve, (top, bottom, dest))
    a, b = source(top), source(bottom)
    if (
        a["sha256"] == b["sha256"]
        or dest in (top, bottom)
        or a["soundtrack"] != b["soundtrack"]
        or a["shutter"] != b["shutter"]
    ):
        raise ValueError("Choose two different takes of the same beat and a new output")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest.parent) as temp:
        work = Path(temp)
        clip = work / "staging.mp4"
        run(
            [
                "-threads",
                "1",
                "-i",
                str(top),
                "-threads",
                "1",
                "-i",
                str(bottom),
                "-filter_complex_threads",
                "1",
                "-filter_complex",
                "[0:v][1:v]vstack=inputs=2:shortest=1,setpts=2*(PTS-STARTPTS)[pair]",
                "-map",
                "[pair]",
                "-an",
                "-map_chapters",
                "-1",
                "-r",
                "25/2",
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-threads",
                "2",
                "-crf",
                "15",
                "-pix_fmt",
                "yuv420p",
                *COLOUR,
                "-movflags",
                "+faststart",
                str(clip),
            ]
        )
        check_clock(clip)
        psnr = [measure(clip, p, y, work) for p, y in ((top, 0), (bottom, 720))]
        note(
            clip,
            shot="28d",
            frames=COUNT,
            fps=FPS / 2,
            dimensions=SIZE,
            duration=COUNT * 2 / FPS,
            source_frames=a["source_frames"],
            audio=False,
            top=a["sha256"],
            bottom=b["sha256"],
            min_luma_psnr_db=psnr,
        )
        clip.replace(dest)
        clip.with_suffix(".json").replace(dest.with_suffix(".json"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("top", "bottom", "dest"):
        parser.add_argument(key, type=Path)
    opt = parser.parse_args()
    compare(opt.top, opt.bottom, opt.dest)
