"""Package a complete render, using only Python's standard library and FFmpeg."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
from zipfile import ZipFile
from timeline import cuts


def inputs(folder, plan):
    for c in plan:
        name = c["cut"]
        for i in range(1, c["frames"] + 1):
            path = folder / name / f"{i:04}.png"
            if not path.is_file():
                raise FileNotFoundError(path)
            yield path


def main():
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("--audio", type=Path)
    p.add_argument("--zip", action="store_true")
    args = p.parse_args()
    folder = args.folder
    plan = list(cuts())
    if json.loads((folder / "cuts.json").read_text()) != plan:
        p.error("Expected the full v2 cut list at 25 fps")
    frames = list(inputs(folder, plan))
    cmd = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-f",
        "image2pipe",
        "-framerate",
        "25",
        "-c:v",
        "png",
        "-i",
        "-",
    ]
    if args.audio:
        cmd += [
            "-i",
            str(args.audio),
            "-map",
            "0:v",
            "-map",
            "1:a:0",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-t",
            str(plan[-1]["end"]),
        ]
    cmd += [
        "-c:v",
        "libx264",
        "-crf",
        "17",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(folder / "kanpai-greybox.mp4"),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as enc:
        with enc.stdin as pipe:
            for path in frames:
                with path.open("rb") as source:
                    shutil.copyfileobj(source, pipe)
        if enc.wait():
            raise subprocess.CalledProcessError(enc.returncode, cmd)
    if args.zip:
        with ZipFile(folder / "kanpai-blender.zip", "w") as z:
            for name in ["cuts.json"] + [c["cut"] + ".blend" for c in plan]:
                z.write(folder / name, name)
    print(f"{len(plan)} cuts, {len(frames)} frames")


if __name__ == "__main__":
    main()
