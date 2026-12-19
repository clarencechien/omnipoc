"""Pair equal-time, same-size crops from the previous film and the new source PNGs."""

import subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parent / "cycles"))
from bones import FONT, WHITE, INK, AQUA, SCENES
from beats import BOUNDS


def compare(work, out):
    samples = {
        "11": (13, 333, 47),
        "19": (64, 424, 52),
        "28d": (83, 411, 27),
        "30b": (105, 212, 39),
    }
    with tempfile.TemporaryDirectory() as tmp:
        cursor = 0
        selected = []
        for cut, (a, b) in BOUNDS.items():
            selected.append(f"eq(n\\,{cursor+samples[cut][0]-1})")
            cursor += b - a
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-threads",
                "2",
                "-i",
                str(D.parent / "cycles" / "four.mp4"),
                "-vf",
                "select=" + "+".join(selected),
                "-fps_mode",
                "vfr",
                "-threads",
                "1",
                str(Path(tmp) / "%d.png"),
            ],
            check=True,
        )
        image = Image.new("RGB", (1248, 1890), INK)
        draw = ImageDraw.Draw(image)
        font = ImageFont.truetype(FONT, 26, index=3)
        label = ImageFont.truetype(FONT, 21, index=3)
        draw.text((22, 15), "上一版    /    576 × 324 放大", fill=WHITE, font=font)
        draw.text((633, 15), "新版    /    Cycles 原生 1280 × 720", fill=AQUA, font=font)
        for j, (cut, (frame, x, y)) in enumerate(samples.items()):
            top = 66 + j * 454
            draw.text(
                (23, top), f"{cut}    {SCENES[cut]}     /     {frame:03}", font=label, fill=WHITE
            )
            for i, f in enumerate(
                [Path(tmp) / f"{j+1}.png", work / "frames" / cut / f"{frame:04}.png"]
            ):
                with Image.open(f) as im:
                    assert im.size == (1280, 720)
                    image.paste(im.crop((x, y, x + 596, y + 410)), (22 + 609 * i, top + 36))
        image.save(out, quality=95, subsampling=0)


if __name__ == "__main__":
    compare(*map(Path, sys.argv[1:]))
