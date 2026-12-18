"""Make the four-shot reel or splice the four shots into the existing 720p MV."""

import argparse
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "full"))
from timeline import cuts

MV = HERE.parents[1] / "results" / "gpt-image" / "mv"
BASE = MV / "kanpai-quest-mv-720p.mp4"
FPS = 25


def reel(plan):
    video = "".join(f"[{i}:v]" for i in range(len(plan)))
    audio = "".join(f"[s{i}]" for i in range(len(plan)))
    filters = [
        f"{video}concat=n={len(plan)}:v=1:a=0,format=yuv420p[v]",
        f"[{len(plan)}:a:0]asplit={len(plan)}{audio}",
    ]
    for i, c in enumerate(plan):
        start = (c["first"] - 1) / FPS
        duration = c["frames"] / FPS
        filters.append(
            f"[s{i}]atrim=start={start}:duration={duration},asetpts=PTS-STARTPTS,"
            f"afade=t=in:d=0.04,afade=t=out:st={duration-.08:.3f}:d=0.08[a{i}]"
        )
    clips = "".join(f"[a{i}]" for i in range(len(plan)))
    filters.append(f"{clips}concat=n={len(plan)}:v=0:a=1[a]")
    return filters, ["-map", "[a]", "-c:a", "aac", "-b:a", "192k"]


def in_context(plan):
    # The edited stills MV has its own beat-aligned cuts. Use its exact frame
    # boundaries here, while keeping the original Blender timing in the reel.
    cues = [line.split() for line in (MV / "camera.txt").read_text().splitlines() if line.strip()]
    starts = [int(float(row[1]) * FPS + 0.5) for row in cues] + [4940]
    bounds = {row[0]: (starts[i], starts[i + 1]) for i, row in enumerate(cues)}
    filters = []
    src = f"[{len(plan)}:v:0]"
    for i, c in enumerate(plan):
        a, b = bounds[c["cut"]]
        label = "[v]" if i == len(plan) - 1 else f"[mix{i}]"
        filters.append(
            f"[{i}:v]scale=1280:720,setsar=1,settb=AVTB,"
            f'setpts=(PTS-STARTPTS)*{b-a}/{c["frames"]},fps={FPS},'
            f"tpad=stop_mode=clone:stop=2,trim=end_frame={b-a},setpts=PTS+{a}[clip{i}]"
        )
        filters.append(
            f"{src}[clip{i}]overlay=enable='between(n,{a},{b-1})':eof_action=pass{label}"
        )
        src = label
    return filters, ["-map", f"{len(plan)}:a:0", "-c:a", "copy"]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path, help="Output folder used by render.py")
    p.add_argument("--output", type=Path)
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--audio", type=Path, help="Full-length song for the short reel")
    mode.add_argument("--in-context", action="store_true", help="Insert into the existing 720p MV")
    args = p.parse_args()
    plan = [c for c in cuts() if c["cut"] in ("11", "19", "28d", "30b")]
    source = args.audio or BASE
    if not source.is_file() or source.stat().st_size < 1024:
        p.error("Supply --audio for the reel, or fetch the 720p MV with Git LFS.")
    name = "kanpai-3d-context.mp4" if args.in_context else "kanpai-3d-pilot.mp4"
    target = args.output or args.folder / name
    if target.resolve() == source.resolve():
        p.error("Input and output must be different files")
    cmd = ["ffmpeg", "-y", "-v", "error", "-filter_complex_threads", "2"]
    for c in plan:
        folder = args.folder / "frames" / c["cut"]
        for f in range(1, c["frames"] + 1):
            path = folder / f"{f:04}.png"
            if not path.is_file():
                raise FileNotFoundError(path)
        cmd += [
            "-framerate",
            str(FPS),
            "-start_number",
            "1",
            "-t",
            str(c["frames"] / FPS),
            "-i",
            str(folder / "%04d.png"),
        ]
    filters, audio = (in_context if args.in_context else reel)(plan)
    cmd += [
        "-i",
        str(source),
        "-filter_complex",
        ";".join(filters),
        "-map",
        "[v]",
        *audio,
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-preset",
        "veryfast",
        "-crf",
        "16",
        "-movflags",
        "+faststart",
        str(target),
    ]
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
