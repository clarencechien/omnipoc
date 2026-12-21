"""Compare the two performances at exactly the same 116 edit times.

No face tracking, morphing, time warps, retouching, or post colour adjustment.
All windows are expressed in a common 640x360 coordinate system.
"""

import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile

D = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(D))
from deliver import AUDIO, inspect, probe
from timeline import FPS, DURATIONS

# First included, last included, crop x, y, size, and subject.
VIEWS = (
    (1, 32, 196, 10, 294, "主角"),
    (33, 73, 166, 12, 308, "碰杯"),
    (74, 94, 26, 34, 214, "馬尾"),
    (95, 116, 398, 24, 216, "短髮"),
)
N = DURATIONS["11"]


def framing():
    filters = []
    for i, multiplier in enumerate((3, 2)):
        outputs = "".join(f"[c{i}{j}]" for j in range(len(VIEWS)))
        filters.append(f"[{i}:v]trim=end_frame={N},split={len(VIEWS)}{outputs}")
        for j, (a, b, x, y, side, _) in enumerate(VIEWS):
            w = side * multiplier
            filters.append(
                f"[c{i}{j}]trim=start_frame={a-1}:end_frame={b},setpts=PTS-STARTPTS,"
                f"crop={w}:{w}:{x*multiplier}:{y*multiplier},"
                f"scale=640:640:flags=lanczos,setsar=1[v{i}{j}]"
            )
        blocks = "".join(f"[v{i}{j}]" for j in range(len(VIEWS)))
        filters.append(f"{blocks}concat=n={len(VIEWS)}:v=1:a=0[edit{i}]")
    filters.append(
        "[edit0][edit1]hstack=inputs=2:shortest=1,pad=1280:720:0:80:0x211F21,"
        "drawbox=x=639:y=80:w=2:h=640:color=0x211F21:t=fill,"
        "settb=1/12800,setpts=N*512"
    )
    return ";".join(filters)


def credits():
    effects = []

    def title(x, size, value, tint, bold=False, enable="1"):
        font = "bold" if bold else "regular"
        effects.append(
            f"drawtext=fontfile={font}.ttc:x={x}:y=(80-text_h)/2:fontsize={size}:"
            f"fontcolor=0x{tint}:text='{value}':enable='{enable}'"
        )

    title(32, 31, "初版臉型", "F3E9DE", True)
    title(172, 21, "1080p", "D6C9C2")
    title(672, 31, "新版臉型", "F2B679", True)
    title(812, 21, "720p", "D6C9C2")
    for a, b, x, y, side, label in VIEWS:
        title(530, 24, label, "E8CBAE", True, f"between(n,{a-1},{b-1})")
    title("w-tw-32", 24, r"F %{eif\:n+1\:d\:3}  /  116", "E8CBAE")
    return ",".join(effects)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--movie", type=Path, default=D / "four.mp4")
    p.add_argument("--previous", type=Path, default=D / "ref" / "first-cut.mp4")
    args = p.parse_args()
    dest = args.output.resolve()
    if dest.suffix != ".mp4" or dest.exists():
        p.error("Choose a new MP4 path")
    files = [args.previous.resolve(strict=True), args.movie.resolve(strict=True)]
    for source, width in zip(files, (1920, 1280)):
        v = probe(source)[0]
        if (
            v["width"] != width
            or v["height"] != width * 9 // 16
            or int(v["nb_frames"]) < N
            or v["avg_frame_rate"] != f"{FPS}/1"
            or float(v["start_time"])
        ):
            p.error(f"Expected a zero-based {width} pixel source with {FPS} fps: {source}")
    fonts = Path(os.environ.get("KANPAI_FONTS", "/usr/share/fonts/opentype/noto"))
    keys = ",".join(f"{(a-1)/FPS:.2f}" for a, *_ in VIEWS)
    with tempfile.TemporaryDirectory() as folder:
        for weight in ("Regular", "Bold"):
            name = fonts / f"NotoSansCJK-{weight}.ttc"
            (Path(folder) / (weight.lower() + ".ttc")).symlink_to(name.resolve(strict=True))
        opts = ["ffmpeg", "-hide_banner", "-nostdin", "-n", "-v", "error", "-xerror"]
        for src in [*files, AUDIO]:
            opts += ["-threads", "2", "-i", str(src)]
        subprocess.run(
            opts
            + [
                "-filter_complex_threads", "2",
                "-filter_complex", framing() + "," + credits() + "[pair]",
                "-map", "[pair]", "-map", "2:a:0",
                "-af", "atrim=end_sample=222720,afade=out:st=4.54:d=0.10",
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                "-c:v", "libx264", "-threads", "3", "-preset", "slow",
                "-crf", "16.5", "-maxrate", "4400k", "-bufsize", "2300k",
                "-video_track_timescale", "12800", "-pix_fmt", "yuv420p",
                "-r", str(FPS), "-sc_threshold", "0", "-force_key_frames", keys,
                "-colorspace", "bt709", "-color_trc", "bt709", "-color_primaries", "bt709",
                "-metadata", "title=乾杯クエスト | 兩版演出對照",
                "-movflags", "+faststart", str(dest)
            ], cwd=folder, check=True
        )
    inspect(dest, N, 1280)
    print("OK", dest.name, N, "frames", dest.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
