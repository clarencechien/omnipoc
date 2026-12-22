"""Compare one change at a time on the actual 720p gesture renders."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

LAB = Path(__file__).resolve().parent
sys.path.insert(0, str(LAB.parent))
from board import DARK, BG, GOLD, GREY, GREEN, words, line
from edit import FF
from spool import digest

# Centres are pixel coordinates on the uncropped 1280 x 720 frame.
PEAKS = {"Bob": (36, "短髮同事"), "Pony": (61, "馬尾同事")}
LOOKS = {
    "humanoit": ("Humanoit", "眼神與眨眼", (854, 282), (410, 268)),
    "laugh": ("手調笑容", "臉頰、嘴角與下顎", (856, 368), (410, 347)),
    "handcraft": ("Handcraft", "揮手時的指尖", (380, 210), (718, 216)),
    "mesh2hair": ("Mesh2Hair", "髮束上的細髮", (886, 183), (366, 175)),
    "charbaby": ("charbaby", "肩線與上衣輪廓", (909, 596), (480, 592)),
    "takes": ("合併演出", "同時套用前五項", (857, 326), (410, 307)),
}
WIDTH, HEIGHT = 288, 224
DX, DY = WIDTH + 8, HEIGHT + 12
PAD, TOP = 254, 166


def frame_path(root, who, mode):
    folder = root / mode if mode in ("takes", "base") else root / "solo" / mode
    return folder / who / f"{PEAKS[who][0]:04d}.png"


def inputs(root, people):
    variants = set()
    samples = None
    for who in people:
        for mode in ("base", *LOOKS):
            path = frame_path(root, who, mode)
            row = json.loads(path.with_suffix(".json").read_bytes())
            samples = samples or row["spp"]
            expected = mode if mode not in ("base", "takes") else None
            if (
                row["base"] != (mode == "base")
                or row["only"] != expected
                or row["actor"] != who
                or row["shot"] != "03"
                or row["index"] != PEAKS[who][0]
                or row["draft"]
                or row["width"] != 1280
                or samples < 10
                or samples != row["spp"]
                or row["variant"] in variants
                or row["hair"][who]["over_50um"]
                or path.stat().st_size != row["bytes"]
                or digest(path) != row["sha256"]
            ):
                raise ValueError(f"Review {who} {mode}")
            variants.add(row["variant"])
            yield path


def graph(people):
    filters, tags, xy = [], [], []
    n = len(LOOKS)
    width = PAD + len(people) * (DX * 2 + 26) - 8
    height = TOP + DY * n + 48
    labels = [
        words("乾杯クエスト", 27, 20, 35),
        words("03    /    同一格只改一項", 304, 27, 25, GOLD),
        line(28, 81, width - 56, 2, BG),
        words("控制項", 30, 116, 22, GREY),
    ]
    for group, who in enumerate(people):
        start = group * (n + 1)
        offset = group * (DX * 2 + 26)
        pos = PAD + offset
        frame, name = PEAKS[who]
        labels.extend([
            words(f"{name}    /    第 {frame} 格", pos, 93, 22),
            words("原本", pos, 130, 18, GREY),
            words("調整後", pos + DX, 130, 18, GREEN),
        ])
        filters.append(
            f"[{start}:v]format=rgb24,split={n}" + "".join(f"[o{group}_{j}]" for j in range(n))
        )
        for j, (mode, (title, note, bob, pony)) in enumerate(LOOKS.items()):
            cx, cy = bob if who == "Bob" else pony
            x = min(max(0, cx - WIDTH // 2), 1280 - WIDTH)
            y = min(max(0, cy - HEIGHT // 2), 720 - HEIGHT)
            if not group:
                middle = TOP + j * DY + HEIGHT // 2
                labels.extend([
                    words(title, 28, middle - 38, 26, GREEN if mode == "takes" else GOLD),
                    words(note, 28, middle + 9, 19, GREY),
                ])
            for side, src in enumerate((f"o{group}_{j}", f"{start+j+1}:v")):
                key = f"[c{group}_{j}_{side}]"
                tags.append(key)
                filters.append(f"[{src}]format=rgb24,crop={WIDTH}:{HEIGHT}:{x}:{y}{key}")
                xy.append(f"{offset+DX*side}_{j*DY}")
    labels.append(words("相同機位、取樣與照明    /    原生 720p 局部裁切", 28, height - 39, 18, GREY))
    layout = "|".join(xy)
    filters.append(
        "".join(tags) + f"xstack=inputs={len(tags)}:layout={layout}:fill={DARK},"
        f"pad={width}:{height}:{PAD}:{TOP}:{DARK}," + ",".join(labels) + "[panel]"
    )
    return ";".join(filters)


def measure(panel, people):
    """Compare the published, unscaled RGB patches. No motion or aesthetic score."""
    import numpy as np
    from PIL import Image

    with Image.open(panel) as im:
        width = PAD + len(people) * (DX * 2 + 26) - 8
        height = TOP + DY * len(LOOKS) + 48
        if im.format != "PNG" or im.mode != "RGB" or im.size != (width, height):
            raise ValueError("Expected the original PNG, without scaling or colour conversion")
        pixels = np.asarray(im, dtype=np.int16)
    report = dict(panel_sha256=digest(panel), width=WIDTH, height=HEIGHT, levels=256, actors={})
    for group, who in enumerate(people):
        x = PAD + group * (DX * 2 + 26)
        regions = {}
        for j, mode in enumerate(LOOKS):
            y = TOP + DY * j
            patch = pixels[y : y + HEIGHT]
            delta = np.abs(patch[:, x : x + WIDTH] - patch[:, x + DX : x + DX + WIDTH])
            regions[mode] = dict(
                mean_absolute_rgb=round(float(delta.mean()), 5),
                peak_channel=int(delta.max()),
            )
        report["actors"][who] = dict(frame=PEAKS[who][0], regions=regions)
    return report


def sheet(root, dest, people):
    if dest.exists() or dest.suffix != ".png":
        raise ValueError("Choose a new PNG name")
    files = list(inputs(root, people))
    args = [arg for path in files for arg in ("-threads", "1", "-i", str(path))]
    dest.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        FF + args + [
            "-filter_complex_threads", "1", "-filter_complex", graph(people),
            "-map", "[panel]", "-threads", "1", "-frames:v", "1", "-pix_fmt", "rgb24", str(dest)
        ],
        check=True,
    )
    print(len(files), "verified renders", dest.name)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("study", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--who", choices=PEAKS, help="Show just one actor")
    opts = p.parse_args()
    people = [opts.who] if opts.who else list(PEAKS)
    sheet(opts.study, opts.dest, people)
    print(json.dumps(measure(opts.dest, people), indent=2))
