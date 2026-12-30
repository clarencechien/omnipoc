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
    "10": [
        (40, 635, 198, 113, "把蛋糕接過來", "看兩邊袖管從上臂彎向袖口，手掌朝向蛋糕"),
        (68, 249, 392, 63, "後輩拍手", "左圖為這輪的第一次試拍。靠近腋下有一片皮膚穿出淺色的上衣"),
        (82, 1070, 466, 86, "前輩靠近桌沿", "看深色外套在桌沿前後的輪廓，注意手肘抬起時的衣襬"),
        (
            186,
            1047,
            396,
            87,
            "前輩合掌",
            "左圖為初拍。留意外套正面遮住的前臂，以及左腋下露出的白襯衫",
        ),
    ],
    "20": [
        (
            90,
            345,
            371,
            53,
            "後輩舉起右手",
            "左圖為初拍，白袖口融進白板。右圖保持相同手勢，改用偏冷的板面",
        ),
        (99, 642, 351, 83, "中間的主角", "雙臂往上帶，留意肩頭、腋下和舉過頭頂的雙手"),
        (99, 334, 392, 84, "短髮女生與後輩", "左邊兩人在第 98 至 100 格拍合，看兩人的手和肩膀"),
        (105, 956, 399, 84, "馬尾女生與前輩", "右邊兩人晚一拍，第 105、106 格掌心最靠近"),
    ],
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
        first = clip
        clip = patch_frames(prints, shot, wd, first, rows, parts)
        entries = []
        for index, (frame, x, y, size, title, hint) in enumerate(FRAMES[shot]):
            row = (shot, frame, frame, x, y, size, f"{title}　·　第 {frame} 格", hint)
            fitting = (shot == "10" and frame in (68, 186)) or (shot == "20" and frame == 90)
            if fitting and not any(
                src.get("pickup") and src["lo"] <= frame <= src["hi"] for src in parts
            ):
                raise ValueError(
                    "Missing replacement material or pose for the requested comparison"
                )
            item = card(
                wd,
                first if fitting else BASE,
                clip,
                row,
                BOUNDS[shot][0],
                wd / f"{index}.png",
                still=True,
                fitting=fitting,
            )
            item["source_pair"] = (
                "first print and pickup" if fitting else "previous master and print"
            )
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
