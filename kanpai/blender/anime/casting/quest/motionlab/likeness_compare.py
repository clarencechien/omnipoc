"""Frame-locked 1:1 crops for the previous XR cut and the new sculpt, played at half speed."""

import argparse
import json
from pathlib import Path
import subprocess
import tempfile
import numpy as np
from reaction_cut import (
    D,
    BASE,
    FF,
    CUTS,
    FPS,
    check_picture,
    line,
    words,
    digest,
    sound,
    frame_hashes,
)

# Fixed top-left positions in both 720p exposures. Keep the entire chin in frame.
VIEWS = {
    "Bob": ("短髮", 488, 42, "轉頭與髮尾"),
    "Pony": ("馬尾", 64, 42, "額前髮束與笑眼"),
    "Junior": ("後輩", 404, 48, "蘋果肌與嘴角"),
    "Senior": ("前輩", 238, 46, "臉頰與下顎"),
    "Host": ("店長", 346, 52, "下巴與笑容"),
    "Lead": ("主角", 330, 44, "下顎輪廓"),
}
COUNT = sum(b - a + 1 for a, b in CUTS.values())


def inspect(path):
    receipt = json.loads(path.with_suffix(".json").read_bytes())
    if digest(path) != receipt["sha256"] or sound(path) != receipt["sound"]:
        raise ValueError("Movie integrity")
    keys = check_picture(path, COUNT)
    pos = 0
    if list(receipt["cuts"]) != list(CUTS):
        raise ValueError("Shot order")
    for who, (lo, hi) in CUTS.items():
        data = receipt["cuts"][who]
        if [pos + 1, pos + hi - lo + 1, [lo, hi], 20] != [
            data[k] for k in ("first", "last", "source", "spp")
        ] or pos not in keys:
            raise ValueError("Unexpected edit: " + who)
        pos += hi - lo + 1
    return receipt


def filters(*, refined=False):
    basis = "相同機位與格號" if refined else "相同機位與動作"
    codes = []
    panels = []
    for side in (0, 1):
        names = "".join(f"[s{side}{i}]" for i in range(len(CUTS)))
        codes.append(f"[{side}:v]split={len(CUTS)}" + names)
    first = 0
    for i, (name, (lo, hi)) in enumerate(CUTS.items()):
        label, x, y, note = VIEWS[name]
        stop = first + hi - lo + 1
        for side in (0, 1):
            codes.append(
                f"[s{side}{i}]trim=start_frame={first}:end_frame={stop},setpts=PTS-STARTPTS,crop=640:600:{x}:{y}[v{side}{i}]"
            )
        style = [
            "hstack=shortest=1",
            "pad=1280:720:0:72:color=0x1c191e",
            line(638, 72, 4, 600, "0x1c191e"),
            words("上一版", 34, 17, 28, "0xe8c69d"),
            words("本次修形", 674, 17, 28, "0x99e5bd"),
            words(f"0{i+1}    {label}    /    {note}", 880, 22, 22),
            words(f"乾杯クエスト     /     {basis}     ·     0.5 倍速", 32, 680, 20),
            words("動作格", 1069, 680, 20),
            f"drawtext=fontfile={BASE/'NotoSansCJK-Bold.ttc'}:text='%{{eif\\:n+{lo}\\:d\\:3}}':x=1159:y=677:fontsize=24:fontcolor=0x99e5bd",
        ]
        tag = f"[out{i}]"
        codes.append(f"[v0{i}][v1{i}]" + ",".join(style) + tag)
        panels.append(tag)
        first = stop
    codes.append(
        "".join(panels)
        + f"concat=n={len(CUTS)}:v=1:a=0,settb=1/{FPS},setpts=2*N,tpad=stop_mode=clone:stop=1,fps={FPS}:round=near[screen]"
    )
    return ";".join(codes)


def grey(path, filter_):
    # Check both panels against their own decoder, not just the MP4 timing.
    cmd = FF + [
        "-i",
        str(path),
        "-filter_threads",
        "2",
        "-vf",
        filter_ + ",scale=160:150:flags=area,format=gray",
        "-an",
        "-f",
        "rawvideo",
        "-",
    ]
    raw = subprocess.check_output(cmd)
    return np.frombuffer(raw, np.uint8).reshape(-1, 150, 160).astype("f")[:, 1:-1, 2:-2]


def verify(source, comparison, side):
    panel = grey(comparison, f"crop=640:600:{640*side}:72")
    x = "0"
    y = "0"
    start = 0
    for name, (a, b) in CUTS.items():
        _, left, top, _ = VIEWS[name]
        x = f"if(gte(n,{start}),{left},{x})"
        y = f"if(gte(n,{start}),{top},{y})"
        start += b - a + 1
    base = grey(source, f"crop=640:600:'{x}':'{y}'")
    if len(base) != COUNT or len(panel) != COUNT * 2:
        raise ValueError("Frame count")
    error = np.abs(panel - np.repeat(base, 2, axis=0)).mean((1, 2))
    if error.max() > 2:
        raise ValueError(f"Image mismatch in half {side}, frame {error.argmax()+1}")
    return round(float(error.max()), 4)


def compare(new, dest, *, refined=False):
    old = D / ("kanpai-likeness-closeups.mp4" if refined else "kanpai-xr-closeups.mp4")
    a = inspect(old)
    b = inspect(new)
    if a["sound"] != b["sound"] or a["music_start_frame"] != b["music_start_frame"]:
        raise ValueError("Different music edits")
    if any(x == y for x, y in zip(frame_hashes(old), frame_hashes(new), strict=True)):
        raise ValueError("Reused exposure")
    with tempfile.TemporaryDirectory(dir=dest.parent) as td:
        mp4 = Path(td) / "compare.mp4"
        subprocess.run(
            FF
            + [
                "-i",
                str(old),
                "-i",
                str(new),
                "-filter_complex_threads",
                "2",
                "-filter_complex",
                filters(refined=refined),
                "-map",
                "[screen]",
                "-an",
                "-frames:v",
                str(COUNT * 2),
                "-c:v",
                "libx264",
                "-threads",
                "3",
                "-crf",
                "14",
                "-pix_fmt",
                "yuv420p",
                "-colorspace",
                "bt709",
                "-color_primaries",
                "bt709",
                "-color_trc",
                "bt709",
                "-movflags",
                "+faststart",
                str(mp4),
            ],
            check=True,
        )
        check_picture(mp4, COUNT * 2)
        worst = [verify(path, mp4, k) for k, path in enumerate((old, new))]
        report = dict(
            old=a["sha256"],
            new=b["sha256"],
            fps=FPS,
            frames=COUNT * 2,
            views=VIEWS,
            worst_mean_luma_error=worst,
            sha256=digest(mp4),
            bytes=mp4.stat().st_size,
        )
        mp4.replace(dest)
    dest.with_suffix(".json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print(dest, report["frames"], worst)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("new", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument(
        "--refined", action="store_true", help="Compare the latest edit with the likeness reel"
    )
    opt = p.parse_args()
    if opt.dest.suffix != ".mp4" or opt.dest.exists() or opt.dest.with_suffix(".json").exists():
        p.error("Choose a new MP4 path")
    compare(opt.new, opt.dest, refined=opt.refined)
