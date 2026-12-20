"""Proof sheet for the independent Lead model, including the original design."""

from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

D = Path(__file__).resolve().parent
ANGLES = [
    ("原稿    /    GPT Image", [246, 625, 1071]),
    ("新頭模    /    Cycles", ["0", "90", "180"]),
    ("無材質    /    Cycles", ["c0", "c90", "c180"]),
    ("斜側面    /    另拍", ["39", "-35", "c39"]),
]


def sheet(work):
    size = 512
    pad = 12
    bar = 74
    card = Image.new("RGB", (4 * size + 5 * pad, 3 * size + bar + 3 * pad), "#171b22")
    ink = ImageDraw.Draw(card)
    font = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 25, index=3)
    with Image.open(D.parent / "turn/refs/Lead.png") as design:
        assert design.size == (1312, 1199)
        for col, (label, rows) in enumerate(ANGLES):
            x = pad + (size + pad) * col
            ink.text(
                (x + size // 2, bar // 2),
                label,
                font=font,
                anchor="mm",
                fill=("#ffcd91" if col == 1 else "#f1f3f8"),
            )
            for j, index in enumerate(rows):
                if isinstance(index, int):
                    tile = design.crop((index - 133, 0, index + 134, 267))
                else:
                    tile = Image.open(work / (index + ".png"))
                    assert tile.width == tile.height
                card.paste(
                    tile.resize((size, size), Image.Resampling.LANCZOS), (x, bar + j * (size + pad))
                )
                tile.close()
    card.save(D / "study.tmp.jpg", quality=94, subsampling=0)
    (D / "study.tmp.jpg").replace(D / "study.jpg")


if __name__ == "__main__":
    sheet(Path(sys.argv[1]))
