"""Verify the four character performances and reuse the exact audio and edit."""

from pathlib import Path
import json, sys, subprocess
from PIL import Image

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parent))
from silhouette.assemble import inspect, cut, fit, text, INK, MINT, WHITE, GREY

PREV = D.parent / "silhouette/four.mp4"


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
    checks.update(fps=25, frames=523, hand_samples=0)
    parts = []
    for shot, data in checks["shots"].items():
        tracks = cut.read(src / (shot + "-capture.json"))
        data["retarget"] = tracks
        assert tracks.keys() == data["measurements"].keys()
        for who, row in tracks.items():
            for side in [".L", ".R"]:
                assert row[side]["length_error_mm"] < 0.01
                checks["hand_samples"] += data["source"]
                hits = data["intersection_frames"][who][side]
                assert not any(hits.values()), (shot, who, side, hits)
        frames = decoded(src / (shot + ".mp4"))
        assert len(frames) == data["output"]
        parts += frames
    assert checks["hand_samples"] == 4948
    cut.edit(src, D, PREV, "真人動捕・IK・新版服裝", 19, cast_frame=50)
    cut.verify(D / "four.mp4", 1280, 720, PREV)
    cut.verify(D / "compare.mp4", 1280, 408, PREV)
    assert parts == decoded(D / "four.mp4")
    checks.update(audio_matches_silhouette=True, decoded_frames_match=True)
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
    text(
        body, 28, 899, "留意空手的高度、肩膀轉向、外套下襬與褲腳。兩版的動作與版型都有調整。", 24, GREY
    )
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


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    if "--solo" not in sys.argv:
        film(work)
    gallery(work, "solo" if "--solo" in sys.argv else "film")
