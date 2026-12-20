"""Verify the four character performances and reuse the exact audio and edit."""

from pathlib import Path
import json, sys, subprocess
from PIL import Image, ImageDraw

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parent))
from silhouette.assemble import inspect, cut, fit, text, INK, MINT, WHITE, GREY

PREV = D.parent / "mocap/four.mp4"


def decoded(file):
    info = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-xerror",
            "-threads",
            "2",
            "-i",
            str(file),
            "-map",
            "0:v:0",
            "-f",
            "framemd5",
            "-",
        ],
        text=True,
    )
    return [x.split(",")[-1].strip() for x in info.splitlines() if x and not x.startswith("#")]


def film(work):
    src = work / "film"
    checks = inspect(work, studio=False)
    checks.update(fps=25, frames=523, hand_samples=0, actor_shots=0, panels=0, stitches=0)
    parts = []
    for shot, data in checks["shots"].items():
        tracks = cut.read(src / (shot + "-capture.json"))
        data["retarget"] = tracks
        assert tracks.keys() == data["measurements"].keys()
        patterns = cut.read(src / (shot + "-patterns.json"))
        for who, row in tracks.items():
            stats = data["measurements"][who]
            assert set(patterns[who]) == set(stats["fabric"])
            checks["actor_shots"] += 1
            for key, block in stats["fabric"].items():
                count = sum(map(len, patterns[who][key].values()))
                assert count == block["panels"]
                assert block["gap_mm"] >= 2.599 and block["rms_mm"] > 0
                checks["panels"] += count
                checks["stitches"] += block["stitched_pairs"]
            for side in [".L", ".R"]:
                hand = stats[side]
                assert hand["capture"].startswith("Ultraleap")
                assert len(hand["local_excursion_deg"]) == 5
                assert row[side]["length_error_mm"] < 0.01
                checks["hand_samples"] += data["source"]
                hits = data["intersection_frames"][who][side]
                assert not any(hits.values()), (shot, who, side, hits)
        frames = decoded(src / (shot + ".mp4"))
        assert len(frames) == data["output"]
        parts += frames
    assert checks["hand_samples"] == 4948 and checks["actor_shots"] == 18
    cut.edit(src, D, PREV, "逐指動捕・雙層裁片", 19, cast_frame=50)
    cut.verify(D / "four.mp4", 1280, 720, PREV)
    cut.verify(D / "compare.mp4", 1280, 408, PREV)
    assert parts == decoded(D / "four.mp4")
    checks.update(audio_matches_mocap=True, decoded_frames_match=True)
    (D / "checks.json").write_text(json.dumps(checks, indent=2) + "\n")


def gallery(work, sub="film"):
    old, studio = work / "before", work / sub

    def image(root, pose, name="Lead", shot="28d"):
        return root / f"{shot}-{name}-{pose}.png"

    body = Image.new("RGB", (1952, 933), INK)
    text(body, 28, 47, "乾杯  /  主角動作與服裝", 38)
    text(body, 1924, 48, "第 28d 鏡    ·    同一棚拍設定與格號", 26, GREY, "rm")
    for i, (pose, title) in enumerate([("whole-1", "起手   F001"), ("whole-54", "抬杯   F054")]):
        for j, folder in enumerate([old, studio]):
            x = 24 + i * 958 + j * 474
            text(
                body, x + 233, 111, title + "   /   " + ["前版", "新版"][j], 27, [WHITE, MINT][j], "mm"
            )
            fit(body, x, 147, 466, image(folder, pose))
    text(body, 28, 899, "同一段身體動捕。留意肩膀到領口的斜度、袖山，以及垂手時的指節。", 24, GREY)
    body.save(D / "body.jpg", quality=95, subsampling=0)
    close = Image.new("RGB", (1860, 1188), INK)
    text(close, 26, 48, "乾杯  /  上衣與握杯", 38)
    text(close, 1830, 48, "上排為前版   ·   下排為新版", 25, MINT, "rm")
    for i, (pose, title, width) in enumerate(
        [
            ("tailor-1", "肩線、襯衫與翻領   F001", 580),
            ("R-64", "虎口與袖口   F064", 580),
            ("turn-54", "抬杯與空手   F054", 580),
        ]
    ):
        x = 26 + 606 * i
        text(close, x + 290, 109, title, 24, WHITE, "mm")
        for j, folder in enumerate([old, studio]):
            with Image.open(image(folder, pose)) as pic:
                frame = pic.convert("RGB")
                if i == 0:
                    frame = frame.crop((77, 173, 603, 635))
                elif i == 1:
                    frame = frame.crop((0, 32, 530, 498))
                else:
                    frame = frame.crop((10, 0, 630, 545))
                close.paste(frame.resize((width, 510), Image.Resampling.LANCZOS), (x, 145 + 517 * j))
    close.save(D / "detail.jpg", quality=95, subsampling=0)
    if sub != "film":
        return
    cast = Image.new("RGB", (2044, 732), INK)
    text(cast, 23, 45, "乾杯  /  六人服裝與站姿", 35)
    text(cast, 2021, 45, "第 28d 鏡     ·     F054     /     各角色單獨棚拍", 24, MINT, "rm")
    for i, (name, label) in enumerate(
        zip(
            ["Lead", "Junior", "Senior", "Bob", "Pony", "Host"],
            ["主角", "後輩", "前輩", "短髮同事", "馬尾同事", "店主"],
        )
    ):
        x = 20 + 335 * i
        fit(cast, x, 91, 328, image(studio, "whole-54", name))
        text(cast, x + 164, 659, label, 27, WHITE, "mm")
        text(cast, x + 164, 700, name.upper(), 18, GREY, "mm")
    cast.save(D / "wardrobe.jpg", quality=95, subsampling=0)
    with Image.open(image(studio, "keys-59", shot="19")) as pic:
        pic.convert("RGB").save(D / "keyboard.jpg", quality=96, subsampling=0)


def designs(studio):
    plate = Image.new("RGB", (1930, 1148), INK)
    text(plate, 28, 46, "乾杯   /   兩位同事的造型", 37)
    text(plate, 1896, 46, "第 28d 鏡    ·    模型同一格舉杯    /    設計稿為立姿", 24, GREY, "rm")
    old = Image.open(D.parent / "mocap/wardrobe.jpg")
    for g, who in enumerate(["Bob", "Pony"]):
        offset = g * 957
        for j, label in enumerate(["設計稿", "前版", "新版"]):
            x = 22 + offset + j * 315
            text(plate, x + 154, 109, label, 23, MINT if j == 2 else WHITE, "mm")
            if not j:
                cx = 311 if g == 0 else 305
                im = Image.open(D.parent / "turn/refs" / (who + ".png")).convert("RGB")
                im = im.crop((cx - 206, 0, cx + 206, 1024))
            elif j == 1:
                left = 20 + 335 * (g + 3)
                im = old.crop((left + 62, 91, left + 266, 599))
            else:
                im = (
                    Image.open(studio / f"28d-{who}-whole-54.png")
                    .convert("RGB")
                    .crop((120, 0, 520, 992))
                )
            plate.paste(im.resize((308, 765), Image.Resampling.LANCZOS), (x, 141))
        im = Image.open(studio / f"28d-{who}-tailor-1.png").convert("RGB")
        # Show the character's eyes and neckline at a second point of the performance.
        plate.paste(
            im.crop((79, 90, 601, 431)).resize((344, 225), Image.Resampling.LANCZOS), (22 + offset, 913)
        )
        text(plate, 403 + offset, 969, "短髮同事   /   BOB" if g == 0 else "馬尾同事   /   PONY", 29)
        text(
            plate,
            403 + offset,
            1028,
            "珍珠項鍊、燈籠袖與及膝傘裙" if g == 0 else "金黃針織外套、高腰寬褲",
            25,
            MINT,
        )
        text(plate, 403 + offset, 1084, "左圖為新版起手    ·    F001", 21, GREY)
    plate.save(D / "design.jpg", quality=95, subsampling=0)


def panels(studio):
    blocks = cut.read(studio / "28d-patterns.json")
    (D / "patterns.json").write_text(json.dumps(blocks, separators=(",", ":")) + "\n")
    sheet = Image.new("RGB", (2410, 944), INK)
    text(sheet, 33, 52, "乾杯    /    第 28d 鏡的平面裁片", 37)
    text(sheet, 2374, 52, "外布   ·   內裡另行裁切    /    同一比例    /    單位  mm", 24, MINT, "rm")
    draw = ImageDraw.Draw(sheet)
    for i, who in enumerate(("Lead", "Junior", "Senior", "Host", "Pony", "Bob")):
        col, row = i % 3, i // 3
        x = 35 + col * 747
        y = 115 + row * 410
        text(sheet, x, y, who.upper(), 25, WHITE)
        group = blocks[who]
        layout = ["body", "arm.R", "skirt" if who == "Bob" else "leg.R"]
        u = x
        for part, tag in zip(layout, ["上身", "右袖", "傘裙" if who == "Bob" else "右褲管"]):
            text(sheet, u, y + 312, tag, 21, GREY)
            for piece in group[part]["outer"]:
                if part == "body":
                    piece = [(a, -b) for a, b in piece]
                lo, hi = map(min, zip(*piece))
                coords = [(u + (a - lo) * 0.237, y + 34 + (b - hi) * 0.237) for a, b in piece]
                draw.polygon(coords, fill="#254257", outline=MINT, width=2)
                u = max(a for a, b in coords) + 7
            u += 16
        draw.line((x, y + 360, x + 118.5, y + 360), fill=WHITE, width=3)
        text(sheet, x + 134, y + 360, "500 mm", 18, GREY)
    sheet.save(D / "patterns.png")


def hand_study(studio):
    board = Image.new("RGB", (1948, 661), INK)
    text(board, 25, 51, "乾杯    /    指腹與掌緣", 35)
    text(board, 1921, 51, "第 28d 鏡    ·    同一格的四個角度    /    F064", 23, MINT, "rm")
    for j, (view, label) in enumerate(
        zip(
            "RrLl",
            [
                "握杯手    /    虎口",
                "握杯手    /    指節",
                "空手    /    手背",
                "空手    /    掌心（單獨顯示）",
            ],
        )
    ):
        x = 22 + 478 * j
        text(board, x + 235, 124, label, 25, WHITE, "mm")
        src = studio / f"28d-Lead-{view}-64.png"
        if view == "l":
            with Image.open(src) as shot:
                board.paste(shot.convert("RGB").crop((30, 22, 500, 492)), (x, 160))
        else:
            fit(board, x, 160, 470, src)
    board.save(D / "hands.jpg", quality=96, subsampling=0)


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    film(work)
    gallery(work)
    designs(work / "film")
    panels(work / "film")
    hand_study(work / "film")
