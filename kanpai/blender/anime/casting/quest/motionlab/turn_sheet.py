"""Assemble the matched turntables made by portrait_proofs.py --turns."""

import argparse
from pathlib import Path
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from proofs import GREY, INK, TC, WARM, WHITE, label, save_sheet


def board(folder, dest, *, refined=False):
    versions = ("likeness", "refined") if refined else ("xr", "likeness")
    columns = (60, 30, 0, -30, -60)
    size, pad, first, gap = 480, 38, 210, 6
    width = first + len(columns) * (size + gap) - gap + pad
    height = 193 + 4 * (size + gap) + 36 + 85
    page = Image.new("RGB", (width, height), INK)
    d = ImageDraw.Draw(page)
    label(d, pad, 63, "乾杯クエスト　/　固定微笑，五個角度", 54, True)
    label(
        d,
        width - pad,
        65,
        (
            "KANPAI QUEST     /     TURNAROUND     +     04"
            if refined
            else "KANPAI QUEST     /     TURNAROUND     +     03"
        ),
        31,
        True,
        WARM,
        "rm",
    )
    for i, angle in enumerate(columns):
        x = first + i * (size + gap)
        title = ("向左" if angle > 0 else "向右") + f" {abs(angle)}°" if angle else "正面"
        label(d, x + size // 2, 147, title, 34, True, WARM, "mm")
        for j, actor in enumerate(("Bob", "Pony")):
            for k, (ver, name) in enumerate(zip(versions, ("上一版", "本次修形"))):
                y = 193 + (2 * j + k) * (size + gap) + 36 * j
                if not i:
                    label(d, pad, y + 57, TC[actor], 39, True)
                    label(d, pad, y + 109, actor.upper(), 26, True, GREY)
                    label(d, pad, y + size - 49, name, 34, True, WARM if k else WHITE)
                src = folder / ver / f"{actor}-soft-{angle}.jpg"
                with Image.open(src) as picture:
                    if picture.size != (size, size):
                        raise ValueError(src)
                    page.paste(picture, (x, y))
    label(
        d,
        pad,
        height - 43,
        "上下各一組。固定鏡頭與棚燈，整座模型繞垂直軸轉動。左右以畫面為準。",
        30,
        False,
        GREY,
    )
    save_sheet(page, dest)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--refined", action="store_true")
    args = p.parse_args()
    board(args.folder, args.dest, refined=args.refined)
