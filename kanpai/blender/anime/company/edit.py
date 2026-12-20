"""Lay out the reference and Cycles views, cut the edit and verify the delivered streams."""

import json
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parent))
from pattern import cut
from voice import BOUNDS
from bones import FONT

GUIDES = {
    "Lead": (241, 134, 267),
    "Junior": (252, 126, 252),
    "Senior": (282, 146, 292),
    "Bob": (309, 127, 254),
    "Pony": (299, 112, 224),
    "Host": (295, 133, 266),
}


def gallery(work, dest=D):
    size, gap, head = 410, 6, 72
    tile = size + gap
    paper = Image.new("RGB", (6 * tile + gap, head + 6 * tile), "#1A1B23")
    ink = ImageDraw.Draw(paper)
    font = ImageFont.truetype(FONT, 25, index=3)
    for i, title in enumerate(
        ["三視圖原稿", "上一版 3D", "新版 3D", "演唱 · 25°", "側面 · 90°", "背面 · 180°"]
    ):
        ink.text(
            (gap + tile * i + size // 2, head // 2),
            title,
            fill="#FFD798" if i == 2 else "#F3F2F0",
            anchor="mm",
            font=font,
        )
    prev = Image.open(D.parent / "sculpt/rotation.jpg")
    for j, (who, (cx, cy, w)) in enumerate(GUIDES.items()):
        x, y = cx - w // 2, cy - w // 2
        with Image.open(D.parent / "turn/refs" / (who + ".png")) as ref:
            crop = ref.crop((x, y, x + w, y + w))
        images = [crop, prev.crop((0, j * 480, 480, (j + 1) * 480))]
        for angle in ["0", "sa25", "90", "180"]:
            with Image.open(work / who / (angle + ".png")) as im:
                images.append(im.convert("RGB"))
        for i, im in enumerate(images):
            paper.paste(
                im.resize((size, size), Image.Resampling.LANCZOS), (gap + tile * i, head + tile * j)
            )
    paper.save(dest / "faces.jpg", quality=92, subsampling=0)


def audit(work):
    report = {"heads": cut.read(work / "models.json"), "shots": {}}
    assert set(report["heads"]) == set(GUIDES)
    for shot, (a, b) in BOUNDS.items():
        rows = cut.read(work / (shot + ".json"))
        assert list(map(int, rows)) == list(range(1, b - a + 1))
        names = set(GUIDES) - ({"Host"} if shot == "19" else set()) if shot != "30b" else {"Lead"}
        start, count = cut.timing(shot)
        controls = []
        for index, frame in enumerate(rows.values()):
            assert frame["camera"] == ("Detail" if start <= index < start + count else "Master")
            assert set(frame["controls"]) == names
            controls.append(frame["controls"])
        stats = {}
        for who in sorted(names):
            ranges = {}
            for channel in controls[0][who]:
                values = [pose[who][channel] for pose in controls]
                low = -1 if channel in ("look_up", "look_x", "brows", "smile") else 0
                assert all(low <= x <= 1 for x in values)
                ranges[channel] = [min(values), max(values)]
            assert ranges["blink"][1] > 0.6
            if who == "Lead":
                assert ranges["jaw"][1] > 0.2 and ranges["round"][1] > 0.12
            stats[who] = ranges
        report["shots"][shot] = {"frames": b - a, "detail_frames": count, "ranges": stats}
    return report


def film(work):
    report = audit(work)
    previous = D.parent / "sculpt/four.mp4"
    cut.edit(work, D, previous, "新版六人與口型", compare_crf=22, cast_frame=50)
    for file, h in [("four.mp4", 720), ("compare.mp4", 408)]:
        cut.verify(D / file, 1280, h, previous)
    report["edit"] = {
        "size": [1280, 720],
        "fps": 25,
        "frames": 523,
        "seconds": 20.92,
        "audio_matches_sculpt": True,
    }
    (D / "checks.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    if "--film" not in sys.argv:
        gallery(work, work if "--draft" in sys.argv else D)
    if "--draft" not in sys.argv and "--photos" not in sys.argv:
        film(work)
