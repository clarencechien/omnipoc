"""Make the four-shot reel or splice the four shots into the existing 720p or 1080p MV."""

import argparse
from pathlib import Path
import subprocess
import tempfile
import sys

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent / "full"))
from timeline import cuts

MV = HERE.parents[1] / "results" / "gpt-image" / "mv"
BASE = MV / "kanpai-quest-mv-720p.mp4"
FPS = 25


def reel(plan, match_mv=False):
    bounds = mv_bounds() if match_mv else None
    video = "".join(f"[clip{i}]" if match_mv else f"[{i}:v]" for i in range(len(plan)))
    audio = "".join(f"[s{i}]" for i in range(len(plan)))
    filters = [f"[{len(plan)}:a:0]asplit={len(plan)}{audio}"]
    for i, c in enumerate(plan):
        if match_mv:
            a, b = bounds[c["cut"]]
            filters.append(f"[{i}:v]{retime(c, b-a)},setpts=PTS-STARTPTS[clip{i}]")
            start, duration = a / FPS, (b - a) / FPS
            attack, release = 0.015, 0.025
        else:
            start, duration = (c["first"] - 1) / FPS, c["frames"] / FPS
            attack, release = 0.04, 0.08
        filters.append(
            f"[s{i}]atrim=start={start}:duration={duration},asetpts=PTS-STARTPTS,"
            f"afade=t=in:d={attack},afade=t=out:st={duration-release:.3f}:d={release}[a{i}]"
        )
    filters.append(f"{video}concat=n={len(plan)}:v=1:a=0,format=yuv420p[v]")
    clips = "".join(f"[a{i}]" for i in range(len(plan)))
    filters.append(f"{clips}concat=n={len(plan)}:v=0:a=1[a]")
    return filters, ["-map", "[a]", "-c:a", "aac", "-b:a", "192k"]


def mv_bounds():
    """Return the inclusive start and exclusive end on the edited music track."""
    cues = [line.split() for line in (MV / "camera.txt").read_text().splitlines() if line.strip()]
    starts = [int(float(row[1]) * FPS + 0.5) for row in cues] + [4940]
    return {row[0]: (starts[i], starts[i + 1]) for i, row in enumerate(cues)}


def retime(c, frames):
    return (
        f'settb=AVTB,setpts=(PTS-STARTPTS)*{frames}/{c["frames"]},fps={FPS},'
        f"tpad=stop_mode=clone:stop=2,trim=end_frame={frames}"
    )


def in_context(plan, height=720):
    bounds = mv_bounds()
    captions = ",ass=lyrics.ass" if height == 1080 else ""
    filters = []
    src = f"[{len(plan)}:v:0]"
    for i, c in enumerate(plan):
        a, b = bounds[c["cut"]]
        label = "[v]" if i == len(plan) - 1 else f"[mix{i}]"
        filters.append(
            f"[{i}:v]scale={height*16//9}:{height},setsar=1,"
            f"{retime(c, b-a)},setpts=PTS+{a}{captions}[clip{i}]"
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
    p.add_argument("--match-mv", action="store_true", help="Use edited MV timing for the reel")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--audio", type=Path, help="Full-length song for the short reel")
    mode.add_argument(
        "--in-context", action="store_true", help="Insert into the existing 720p or 1080p MV"
    )
    p.add_argument(
        "--context-height",
        type=int,
        choices=[720, 1080],
        help="Base MV height. Auto-select 1080p for full HD frames if available.",
    )
    args = p.parse_args()
    if args.match_mv and args.in_context:
        p.error("--match-mv applies only to the short reel")
    if args.context_height and not args.in_context:
        p.error("--context-height requires --in-context")
    plan = [c for c in cuts() if c["cut"] in ("11", "19", "28d", "30b")]
    source = args.audio or BASE
    if args.in_context:
        hd = MV / "kanpai-quest-mv-1080p.mp4"
        height = args.context_height
        if height is None:
            first = args.folder / "frames" / plan[0]["cut"] / "0001.png"
            with first.open("rb") as image:
                image.seek(20)  # PNG IHDR height
                first_height = int.from_bytes(image.read(4), "big")
            height = (
                1080 if first_height >= 1080 and hd.is_file() and hd.stat().st_size > 1024 else 720
            )
        source = hd if height == 1080 else BASE
        print(f"Using {source.name} for the {height}p edit", flush=True)
    if not source.is_file() or source.stat().st_size < 1024:
        p.error(f"Supply --audio for the reel, or fetch {source.name} with Git LFS.")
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
            str(folder.resolve() / "%04d.png"),
        ]
    filters, audio = in_context(plan, height) if args.in_context else reel(plan, args.match_mv)
    cmd += [
        "-i",
        str(source.resolve()),
        "-filter_complex",
        ";".join(filters),
        "-map",
        "[v]",
        *audio,
        # concat emits a microsecond time base. Give the final frame its
        # full 40 ms of display time even when the input was retimed.
        *(["-r", str(FPS)] if args.match_mv else []),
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
        str(target.resolve()),
    ]
    if args.in_context and height == 1080:
        # The base has burned-in subtitles. Restore both lines on the four
        # overlays at their absolute timestamps, without duplicating snow.
        sys.path.insert(0, str(MV / "src"))
        from overlay import write_overlays

        with tempfile.TemporaryDirectory() as tmp:
            write_overlays(Path(tmp), MV.parents[2] / "data" / "timeline_v2.json")
            ass = Path(tmp) / "lyrics.ass"
            ass.write_text(
                "".join(
                    line
                    for line in ass.read_text(encoding="utf-8").splitlines(True)
                    if not line.startswith("Dialogue: 0,")
                ),
                encoding="utf-8",
            )
            subprocess.run(cmd, cwd=tmp, check=True)
    else:
        subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
