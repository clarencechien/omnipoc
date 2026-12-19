"""Make the proof sheet from eight separate native 720p Cycles renders."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import sys, zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "cycles"))
from bones import FONT, SCENES, INK, WHITE, AQUA


def sheet(work, target, archive):
    board = Image.new("RGB", (1656, 2074), INK)
    d = ImageDraw.Draw(board)
    font = ImageFont.truetype(FONT, 30, index=3)
    small = ImageFont.truetype(FONT, 23, index=3)
    d.text((24, 18), "乾杯クエスト     /     原生 720p", font=font, fill=WHITE)
    d.text(
        (1632, 27),
        "CYCLES      •      1280 × 720      /      原生畫格",
        font=small,
        fill=AQUA,
        anchor="ra",
    )
    with zipfile.ZipFile(archive, "w") as z:
        for i, (cut, near, far) in enumerate(
            [("11", 13, 54), ("19", 64, 35), ("28d", 83, 64), ("30b", 105, 129)]
        ):
            y = 80 + 496 * i
            for j, f in enumerate((near, far)):
                x = 24 + j * 808
                path = work / "frames" / cut / f"{f:04}.png"
                z.write(path, f'{cut}-{"detail" if not j else "master"}-{f:04}.png')
                d.text(
                    (x, y),
                    f'{cut}   {SCENES[cut]}     /     {"近拍" if not j else "全景"}     {f:03}',
                    font=small,
                    fill=WHITE,
                )
                with Image.open(path) as image:
                    assert image.size == (1280, 720)
                    board.paste(image.resize((800, 450), Image.Resampling.LANCZOS), (x, y + 36))
    board.save(target, quality=94, subsampling=0)


if __name__ == "__main__":
    sheet(*map(Path, sys.argv[1:]))
