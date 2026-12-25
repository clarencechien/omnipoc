"""Deliver the izakaya recut and the isolated six-hand replay in their own namespace."""

import argparse
from fractions import Fraction
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from cut_motion import FPS, digest, frame_hashes, note, run
from izakaya_edit import conform, edit
from toast_replay import COUNT, replay

M = Path(__file__).resolve().parent
BASE = M / "kanpai-izakaya-mv.mp4"
MASTER = M / "kanpai-izakaya-mv-hq.mp4"


def half_speed(source, dest, count=COUNT):
    """Double packet timestamps and durations. No generated intermediate frames."""
    with TemporaryDirectory(dir=dest.parent) as raw:
        clip = Path(raw) / "half.mp4"
        run(
            [
                "-i",
                str(source),
                "-map",
                "0:v:0",
                "-an",
                "-c:v",
                "copy",
                "-bsf:v",
                "setts=pts=2*PTS:dts=2*DTS:duration=2*DURATION",
                "-map_chapters",
                "-1",
                "-video_track_timescale",
                "12800",
                "-movflags",
                "+faststart",
                str(clip),
            ]
        )
        meta = json.loads(
            subprocess.check_output(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-show_entries",
                    "stream=codec_type,time_base,avg_frame_rate,duration_ts,width,height:frame=pts",
                    "-of",
                    "json",
                    str(clip),
                ]
            )
        )
        (video,) = meta["streams"]
        tick = Fraction(video["time_base"])
        if (
            video["codec_type"] != "video"
            or [video["width"], video["height"]] != [1280, 720]
            or Fraction(video["avg_frame_rate"]) != Fraction(FPS, 2)
            or video["duration_ts"] * tick != Fraction(2 * count, FPS)
            or [x["pts"] * tick for x in meta["frames"]]
            != [Fraction(2 * i, FPS) for i in range(count)]
            or frame_hashes(source) != frame_hashes(clip)
        ):
            raise ValueError(("Retimed frames or timestamps differ", video))
        clip.replace(dest)
    note(
        dest,
        duration=count * 2 / FPS,
        fps=FPS / 2,
        frames=count,
        dimensions=[1280, 720],
        source_sha256=digest(source),
        audio=False,
        checks=["all decoded frames and presentation timestamps"],
    )


def ensemble(folder, out, base=BASE, master=MASTER):
    """Keep internal filenames out of the cast directory, even on failed checks."""
    out.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=out) as raw:
        work = Path(raw)
        edit(folder, work, base)
        parts = ["720p", "lyrics", "mv"]
        if master is not None:
            conform(master, work / "kanpai-izakaya-lyrics.mp4", work / "kanpai-izakaya-mv-hq.mp4")
            parts.append("mv-hq")
        for part in parts:
            for ext in (".mp4", ".json"):
                source = work / ("kanpai-izakaya-" + part + ext)
                source.replace(out / ("kanpai-grip-" + part + ext))


def details(folder, stage, out, base=BASE):
    out.mkdir(exist_ok=True, parents=True)
    source = out / "kanpai-grip-hands.mp4"
    replay(folder, stage, source, base)
    half_speed(source, out / "kanpai-grip-hands-half.mp4")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument(
        "--hands", type=Path, help="Edit the hand-only study using this stage as reference"
    )
    p.add_argument("--base", type=Path, default=BASE)
    p.add_argument("--hq", type=Path, default=MASTER)
    p.add_argument("--small-only", action="store_true")
    args = p.parse_args()
    dest = args.out.resolve()
    if args.hands is not None:
        details(args.hands.resolve(), args.stage.resolve(), dest, args.base.resolve())
    else:
        ensemble(
            args.stage.resolve(),
            dest,
            args.base.resolve(),
            None if args.small_only else args.hq.resolve(),
        )
