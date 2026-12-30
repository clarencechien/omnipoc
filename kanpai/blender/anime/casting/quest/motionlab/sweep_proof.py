"""Cut comparison stills directly from the approved master and native retakes.

The crops and Chinese labels reuse the review video layout. Still images only
are being enlarged. The 720p movie keeps the full frame from each camera.
"""

import argparse
import json
import shutil
import tempfile
from pathlib import Path

from sweep_compare import BASE, SOURCE, BOUNDS, card, digest, run
from sweep_edit import interleave, patch_frames

FRAMES = {
    "16": [
        (41, 742, 290, 116, "抓穩吊環", "左手握在同一處，看鎖骨帶動肩頭和上臂"),
        (98, 741, 290, 116, "視線轉向窗外", "舉著的左臂繼續承重，看肩頭和手肘有沒有折成急角"),
    ],
    "02": [
        (111, 625, 469, 98, "開始抬臂", "留意肩頭接到袖根的位置，以及肘彎內側的深摺"),
        (126, 498, 409, 111, "手碰到暖簾", "沿著後領、右肩、上臂一路看到袖口"),
        (137, 605, 330, 103, "穿過門口", "手鬆開以後，看肘窩和腋下的形狀"),
    ],
}


def make(prints, dest, shot):
    if digest(BASE) != SOURCE or dest.exists():
        raise ValueError("Check reference and write to a fresh file")
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp)
        clip, parts, rows = interleave(prints, shot, wd)
        clip = patch_frames(prints, shot, wd, clip, rows, parts)
        entries = []
        for index, (frame, x, y, size, title, hint) in enumerate(FRAMES[shot]):
            row = (shot, frame, frame, x, y, size, f"{title}　·　第 {frame} 格", hint)
            item = card(wd, BASE, clip, row, BOUNDS[shot][0], wd / f"{index}.png", still=True)
            entries.append(item)
        image = wd / dest.name
        run(
            [
                "-i",
                "%d.png",
                "-filter_threads",
                "1",
                "-vf",
                f"tile=1x{len(entries)}:padding=3:color=0x45434A",
                "-frames:v",
                "1",
                "-threads",
                "1",
                "-q:v",
                "1",
                "-pix_fmt",
                "yuvj444p",
                str(image),
            ],
            cwd=wd,
        )
        with image.open("rb") as src, dest.open("xb") as output:
            shutil.copyfileobj(src, output)
        return dict(shot=shot, sha256=digest(dest), earlier=SOURCE, clips=parts, stills=entries)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("prints", type=Path)
    ap.add_argument("destination", type=Path)
    ap.add_argument("shot", choices=FRAMES)
    opts = ap.parse_args()
    result = make(opts.prints.resolve(), opts.destination.resolve(), opts.shot)
    print(json.dumps(result, ensure_ascii=False))
