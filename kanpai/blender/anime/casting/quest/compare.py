"""Pair storyboard originals with frames of a verified Quest edit.

The frame offset for seeking belongs to the supplied edit. The time printed on
each pair always belongs to the full song, even for non-contiguous excerpts.
"""

import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from board import BG, DARK, GOLD, GREEN, GREY, PICKS, line, tile, words
from edit import FF
from score import BOUNDS, FPS, IDS, LENGTH, MV, NAMES
from spool import digest

# Prefer the corresponding gesture or location over a portrait for this sheet.
FRAMES = {
    **PICKS,
    "01": 121,
    "04": 41,
    "07": 32,
    "08": 116,
    "15": 93,
    "16": 41,
    "17": 88,
    "18": 50,
    "20": 5,
    "23": 35,
    "27": 144,
    "30b": 138,
}


def positions(meta):
    ids = meta["shots"]
    if not ids or ids != [k for k in IDS if k in ids] or (meta["master"] and ids != IDS):
        raise ValueError("Invalid shot order")
    offset = 0
    pairs = []
    for k in ids:
        tick = FRAMES[k] - 1
        if not 0 <= tick < LENGTH[k]:
            raise ValueError(f"Missing frame in {k}")
        pairs.append((k, (offset + tick) / FPS, (BOUNDS[k][0] + tick) / FPS))
        offset += LENGTH[k]
    if offset != meta["frames"]:
        raise ValueError("Duration mismatch")
    return pairs


def pair(movie, k, seconds, clock, dest):
    original = MV.parent / "frames" / (k + ".png")
    title = NAMES[IDS.index(k)]
    scale = "scale=480:270:flags=lanczos,setsar=1,format=rgb24"
    filters = [
        f"[0:v]{scale}[a];[1:v]{scale}[b];[a][b]hstack=inputs=2:shortest=1",
        f"pad=992:344:16:58:{DARK}",
        line(16, 12, 960, 46, BG),
        line(494, 58, 4, 270, DARK),
        words(k, 30, 20, 26, GOLD),
        words(title, 97, 21, 24),
        words("分鏡", "477-tw", 23, 19, GREY),
        words("3D", 514, 22, 20, GREEN),
        words(f"第 {FRAMES[k]} 格", 578, 23, 19, GREY),
        words(f"{int(clock//60):02} 分 {clock%60:05.2f} 秒", "957-tw", 20, 23),
    ]
    subprocess.run(
        FF
        + [
            "-i",
            str(original),
            "-ss",
            f"{seconds:.4f}",
            "-threads",
            "2",
            "-i",
            str(movie),
            "-filter_complex_threads",
            "1",
            "-filter_complex",
            ",".join(filters),
            "-frames:v",
            "1",
            "-threads",
            "1",
            str(dest),
        ],
        check=True,
    )
    if not dest.is_file():
        raise ValueError(f"Could not seek to {k}")


def compare(movie, dest):
    if dest.suffix.lower() not in (".jpg", ".jpeg"):
        raise ValueError("Choose a JPEG destination")
    meta = json.loads(movie.with_suffix(".json").read_bytes())
    if digest(movie) != meta["sha256"]:
        raise ValueError("Source does not match the edit")
    pairs = positions(meta)
    cols = 2 if len(pairs) == 4 else min(len(pairs), 3)
    rows = (len(pairs) + cols - 1) // cols
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for i, (k, sec, clock) in enumerate(pairs, 1):
            pair(movie, k, sec, clock, root / f"{i:02d}.png")
        filters = [
            f"tile={cols}x{rows}:color={DARK}",
            f"pad=iw+32:ih+156:16:136:{DARK}",
            words("乾杯クエスト", 32, 32, 48),
            words(f"分鏡與演出    /    {len(pairs)} 鏡", 380, 45, 29, GOLD),
            line(32, 112, "iw-64", 3, BG),
            line(32, 112, 172, 3, GOLD),
        ]
        if cols > 1:
            filters.extend(
                [
                    words("左   GPT Image 分鏡     /     右   Cycles 動畫", "w-tw-36", 31, 31),
                    words(
                        "時間從全曲開頭起算     ·     格號從各鏡第 1 格起算",
                        "w-tw-36",
                        77,
                        22,
                        GREY,
                    ),
                ]
            )
        tile(root, filters, dest)
    print(len(pairs), "pairs", dest.name)


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("movie", type=Path)
    args.add_argument("dest", type=Path)
    opt = args.parse_args()
    compare(opt.movie, opt.dest)
