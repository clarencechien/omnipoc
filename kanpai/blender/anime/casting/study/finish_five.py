"""Add the chorus locally to a completed five-second silent print."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from deliver import inspect, probe

SOURCE = HERE.parents[3] / "results/gpt-image/mv/kanpai-quest-mv-720p.mp4"
START = 56.64
FF = ["ffmpeg", "-nostdin", "-loglevel", "error", "-hide_banner"]


def frames(path):
    result = subprocess.check_output(
        FF
        + ["-xerror", "-i", str(path), "-map", "0:v:0", "-an", "-threads", "2", "-f", "framemd5", "-"],
        text=True,
    )
    return [r.split()[-1] for r in result.splitlines() if not r.startswith("#")]


def finish(video, audio, out):
    if out.exists() or out.suffix.lower() != ".mp4":
        raise ValueError("Choose a new MP4 path")
    inspect(video, 125, 1280)
    if len(probe(video)) != 1:
        raise ValueError("Input must be the silent five-second render")
    orig = frames(video)
    if len(set(orig)) != 125:
        raise ValueError("Duplicate or missing frames")
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        FF
        + [
            "-n",
            "-i",
            str(video),
            "-ss",
            str(START),
            "-i",
            str(audio),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-t",
            "5.000",
            "-map_metadata",
            "-1",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "224k",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-af",
            "atrim=duration=5,asetpts=PTS-STARTPTS,afade=t=in:d=0.075,afade=t=out:st=4.86:d=0.14",
            "-movflags",
            "+faststart",
            "-metadata",
            "title=乾杯クエスト | 暖簾の下で",
            str(out),
        ],
        check=True,
    )
    inspect(out, 125, 1280)
    a = probe(out)[1]
    if a["codec_name"] != "aac" or a["sample_rate"] != "48000" or a["channels"] != 2:
        raise RuntimeError("Unexpected audio")
    if frames(out) != orig:
        raise RuntimeError("The picture should be unmodified")
    print(
        json.dumps(
            dict(
                sha256=hashlib.sha256(out.read_bytes()).hexdigest(),
                frames=len(orig),
                duration=a["duration"],
                size=out.stat().st_size,
            )
        )
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("video", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--audio", type=Path, default=SOURCE, help="Original MP3 or the 720p animatic")
    args = p.parse_args()
    finish(args.video, args.audio, args.output)
