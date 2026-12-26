"""Match each performer to the same 1:1 crop of the previous ensemble film.

Each pair uses a single camera, trim and crop for both takes. Play the
two actors in each shot separately to make finger, wrist and face changes
easy to judge at half speed. This review is silent.
"""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from cut_motion import COLOUR, digest, inspect, note, run
from grip_edit import half_speed

M = Path(__file__).resolve().parent
BASE = M / "kanpai-grip-720p.mp4"
FONT = Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc")
SIZE = 616
# Inclusive source frames, no padding of either side when we crop.
SHOTS = (
    ("Bob", "短髮", 40, 60, 80, 94),
    ("Junior", "後輩", 40, 60, 558, 0),
    ("Pony", "馬尾", 61, 80, 92, 84),
    ("Host", "店長", 61, 80, 614, 0),
    ("Lead", "主角", 81, 106, 8, 12),
    ("Senior", "前輩", 81, 106, 662, 86),
)
COUNT = sum(last + 1 - first for _, _, first, last, *_ in SHOTS)


def plan(font):
    """Return an FFmpeg trim and split-screen graph and its cut list."""
    if not font.is_file():
        raise FileNotFoundError(font)
    if any(k in str(font) for k in ":',[];"):
        raise ValueError("Choose a font path without filter escapes")

    def caption(label, x, y, size, colour):
        return (
            f"drawtext=fontfile='{font}':text='{label}':fontsize={size}:"
            f"fontcolor={colour}:x={x}:y={y}"
        )

    steps = []
    windows = {}
    index = 1
    for v in (0, 1):
        targets = "".join(f"[v{v}a{i}]" for i in range(len(SHOTS)))
        steps.append(f"[{v}:v]split={len(SHOTS)}{targets}")
    for i, (name, label, lo, hi, x, y) in enumerate(SHOTS):
        if min(x, y) < 0 or x % 2 or y % 2 or x + SIZE > 1280 or y + SIZE > 720:
            raise ValueError(("Invalid 4:2:0 crop", name))
        pair = ""
        for v in (0, 1):
            steps.append(
                f"[v{v}a{i}]trim=start_frame={lo-1}:end_frame={hi},"
                f"setpts=PTS-STARTPTS,crop={SIZE}:{SIZE}:{x}:{y},"
                f"pad=640:720:{16-8*v}:52:color=0x191619[p{v}a{i}]"
            )
            pair += f"[p{v}a{i}]"
        desc = [
            "drawbox=x=16:y=15:w=4:h=22:color=0xA49DA1:t=fill",
            "drawbox=x=648:y=15:w=4:h=22:color=0xFEAF66:t=fill",
            caption("上一輪", 33, 14, 24, "0xF0E9E2"),
            caption("這一輪", 665, 14, 24, "0xFFBB77"),
            caption(f"0{i+1}   /   06      {label}", 18, 683, 21, "0xF7ECDD"),
            caption("0.5×", "(w-text_w)/2", 683, 21, "0xDCCFBE"),
            caption(f"F{lo:03d}   –   F{hi:03d}", "w-text_w-18", 683, 21, "0xDCCFBE"),
        ]
        steps.append(pair + "hstack=inputs=2," + ",".join(desc) + f"[a{i}]")
        windows[name] = dict(
            source=[lo, hi], clip=[index, index + hi - lo], crop=[x, y, SIZE, SIZE]
        )
        index += hi - lo + 1
    inputs = "".join(f"[a{i}]" for i in range(len(SHOTS)))
    steps.append(inputs + f"concat=n={len(SHOTS)}:a=0:v=1,setpts=N/(25*TB)[video]")
    return ";".join(steps), windows


def compare(previous, current, dest, font=FONT):
    refs = []
    for path in (previous, current):
        data = json.loads(path.with_suffix(".json").read_bytes())
        if data["sha256"] != digest(path) or data["shot"] != "28d" or data["lyrics"]:
            raise ValueError(f"Expected a clean 28d film and matching report at {path}")
        inspect(path, 1280, 720, 146)
        refs.append(data)
    for k in ("source_frames", "device", "samples", "shutter", "soundtrack"):
        if refs[0][k] != refs[1][k]:
            raise ValueError(f"Mismatched source {k}")
    graph, windows = plan(font)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest.parent) as raw:
        full = Path(raw) / "review.mp4"
        run(
            [
                "-threads",
                "1",
                "-i",
                str(previous),
                "-threads",
                "1",
                "-i",
                str(current),
                "-filter_complex_threads",
                "1",
                "-filter_complex",
                graph,
                "-map",
                "[video]",
                "-an",
                "-r",
                "25",
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-threads",
                "2",
                "-pix_fmt",
                "yuv420p",
                "-crf",
                "15",
                *COLOUR,
                str(full),
            ]
        )
        inspect(full, 1280, 720, COUNT, audio=False)
        half_speed(full, dest, COUNT)
    note(
        dest,
        shot="28d",
        duration=COUNT * 2 / 25,
        fps=12.5,
        dimensions=[1280, 720],
        frames=COUNT,
        audio=False,
        windows=windows,
        scale=1,
        left=refs[0]["sha256"],
        right=refs[1]["sha256"],
        checks=[
            "matching audio, shot, shutter and timeline",
            "half speed PTS and decoded pictures",
        ],
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path, help="Directory containing kanpai-cheers-720p.mp4")
    p.add_argument("--font", type=Path, default=FONT)
    p.add_argument("--previous", type=Path, default=BASE)
    opt = p.parse_args()
    compare(
        opt.previous,
        opt.out / "kanpai-cheers-720p.mp4",
        opt.out / "kanpai-cheers-compare.mp4",
        opt.font,
    )
