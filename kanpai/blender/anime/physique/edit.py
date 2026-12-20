"""Compose the A/B, verify shot timecodes and draw rigs in measured camera coordinates."""

import json, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parent))
from pattern import cut

PREV = D.parent / "company/four.mp4"
NAVY = "#132239"
ACCENT = "#85E2D6"
TEXT = "#F5F7FC"
CAPTION = "#BBCEDF"
RAY = "#71EFDD"
PHALANX = "#FFCA59"
THUMB = "#FF8878"


def label(canvas, xy, value, pt=32, color=TEXT, anchor="lm"):
    font = ImageFont.truetype(cut.FONT, pt, index=3)
    ImageDraw.Draw(canvas).text(xy, value, font=font, fill=color, anchor=anchor)


def skeleton(pic, segments):
    assert pic.size == (530, 530) and len(segments) == 19
    layer = Image.new("RGBA", (1590, 1590))
    d = ImageDraw.Draw(layer)
    for id, (u, v) in segments.items():
        p, q = [tuple(round(x * 3) for x in pt) for pt in (u, v)]
        ink = THUMB if id.startswith("Thumb.") else RAY if id.startswith("Ray.") else PHALANX
        for w, c in [(23, NAVY), (12, ink)]:
            d.line([p, q], fill=c, width=w)
        for x, y in [p, q]:
            d.ellipse((x - 18, y - 18, x + 18, y + 18), fill=ink, outline=NAVY, width=6)
    return Image.alpha_composite(
        pic.convert("RGBA"), layer.resize(pic.size, Image.Resampling.LANCZOS)
    ).convert("RGB")


def tile(sheet, x, y, source, w):
    with Image.open(source) as photo:
        h = round(photo.height * w / photo.width)
        sheet.paste(photo.convert("RGB").resize((w, h), Image.Resampling.LANCZOS), (x, y))


def gallery(work):
    before = work / "baseline"
    hands = Image.new("RGB", (1662, 1280), NAVY)
    label(hands, (30, 54), "乾杯  /  手指與握杯", 40)
    for x, c, t in [
        (980, RAY, "掌骨 × 4"),
        (1178, PHALANX, "四指 × 3 節"),
        (1410, THUMB, "拇指 × 3 節"),
    ]:
        label(hands, (x, 55), t, 27, c)
    for i, t in enumerate(["前版", "新版", "新版骨架投影"]):
        label(hands, (295 + i * 536, 125), t, 29, ACCENT if i == 1 else TEXT, "mm")
    for j, pose in enumerate(["r-64", "L-64"]):
        path = Path("28d-Lead-" + pose + ".png")
        y = 161 + j * 537
        tile(hands, 30, y, before / path, 530)
        tile(hands, 566, y, work / path, 530)
        with Image.open(work / path) as im:
            hands.paste(skeleton(im, cut.read((work / path).with_suffix(".json"))), (1102, y))
    label(
        hands,
        (30, 1252),
        "28d   /   F064   　上排為右手握杯，下排為左手抬起。骨架投影會顯示被手指和杯把遮住的關節。",
        22,
        CAPTION,
    )
    hands.save(D / "hands.jpg", quality=96, subsampling=0)
    body = Image.new("RGB", (1612, 1394), NAVY)
    label(body, (29, 48), "乾杯  /  肩頸與服裝", 38)
    label(
        body, (1582, 47), "同一視角與棚燈     ·     上排為前版     /     下排為新版", 25, ACCENT, "rm"
    )
    for i, (key, caption) in enumerate(
        [
            ("front-1", "起手   /   F001"),
            ("front-55", "舉杯   /   F055"),
            ("side-64", "斜側   /   F064"),
        ]
    ):
        x = 29 + 520 * i
        label(body, (x + 257, 115), caption, 26, TEXT, "mm")
        for j, folder in enumerate([before, work]):
            tile(body, x, 151 + 605 * j, folder / ("28d-Lead-" + key + ".png"), 514)
    body.save(D / "body.jpg", quality=96, subsampling=0)
    keys = Image.new("RGB", (1514, 555), NAVY)
    label(keys, (28, 52), "乾杯  /  辦公室打字", 37)
    label(keys, (1486, 51), "雙手落點    ·    F028    /    F051", 26, ACCENT, "rm")
    for i, f in enumerate([28, 51]):
        tile(keys, 27 + 734 * i, 100, work / f"19-Lead-keys-{f}.png", 726)
    keys.save(D / "keys.jpg", quality=96, subsampling=0)


def measure(work):
    report = {}
    people = set()
    for shot, (_, _, size) in cut.TAKES.items():
        a, b = cut.BOUNDS[shot]
        frames = cut.read(work / (shot + ".json"))
        fits = cut.read(work / (shot + "-rig.json"))
        people.update(fits)
        assert len(frames) == b - a
        start, count = cut.timing(shot)
        for j in range(b - a):
            frame = frames[str(j + 1)]
            assert frame["source"] == 1 + round(j * size / (b - a))
            assert frame["camera"] == ("Detail" if start <= j < start + count else "Master")
            assert frame["controls"].keys() == fits.keys()
        for who, params in fits.items():
            for side in [".R", ".L"]:
                hand = params[side]
                assert hand["closed"] and hand["bones"] == 19 and hand["skin_vertices"] == 1680
                assert hand["max_error_mm"] < 0.01
                if hand["mode"] == "grip":
                    assert 0.4 <= hand["after_mm"] < 1.0 and len(hand["pad_min_mm"]) == 5
                if shot == "19" and who in ("Lead", "Senior", "Junior"):
                    assert hand["key_plane_min_mm"] >= 0 and params["hand_separation_mm"] > 0
                for limb in ["arm", "leg"]:
                    item = params[limb + side]
                    assert item["min_outer_gap_mm"] > 0, (who, limb, side, item)
        report[shot] = {"source_frames": size, "output_frames": b - a, "actors": fits}
    assert people == {"Lead", "Senior", "Junior", "Pony", "Host", "Bob"}
    asset = cut.read(work / "studio.json")
    assert len(asset) == 7 and not any(sum(row.values()) for row in asset.values())
    return {"shots": report, "studio_right_hand_overlap": asset}


def deliver(work):
    report = measure(work)
    cut.edit(work, D, PREV, "新版手部與服裝", compare_crf=22, cast_frame=50)
    for file, h in [("four.mp4", 720), ("compare.mp4", 408)]:
        cut.verify(D / file, 1280, h, PREV)
    report.update({"fps": 25, "frames": 523, "audio_matches_company": True})
    (D / "checks.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    where = Path(sys.argv[1]).resolve()
    if "--gallery" in sys.argv:
        gallery(where)
    else:
        deliver(where)
