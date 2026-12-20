"""Compare identical poses from two Blender files, verify per-frame meshes and edit the film."""

import json
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parent))
from pattern import cut

INK = "#122435"
WHITE = "#F2F5F7"
MINT = "#80ECD3"
GREY = "#BCCCDC"
PREV = D.parent / "physique/four.mp4"


def text(im, x, y, value, size, colour=WHITE, anchor="lm"):
    font = ImageFont.truetype(cut.FONT, size, index=3)
    ImageDraw.Draw(im).text((x, y), value, font=font, anchor=anchor, fill=colour)


def fit(im, x, y, width, src):
    with Image.open(src) as frame:
        height = round(frame.height * width / frame.width)
        im.paste(frame.convert("RGB").resize((width, height), Image.Resampling.LANCZOS), (x, y))


def photo(folder, name):
    return folder / ("28d-Lead-" + name + ".png")


def gallery(work):
    old = work / "original"
    body = Image.new("RGB", (1968, 960), INK)
    text(body, 30, 53, "乾杯  /  身形與站姿", 41)
    text(body, 1938, 55, "28d   ·   兩版皆使用相同鏡位與棚燈", 25, GREY, "rm")
    for i, (pose, title) in enumerate([("whole-1", "起手   F001"), ("whole-54", "舉杯   F054")]):
        for j, folder in enumerate([old, work]):
            x = 28 + i * 966 + j * 477
            text(body, x + 236, 127, title + "     " + ["前版", "新版"][j], 28, [WHITE, MINT][j], "mm")
            fit(body, x, 166, 470, photo(folder, pose))
    text(body, 30, 924, "對照肩線、上衣長度、膝蓋到褲腳的寬度，以及兩腳落地的位置。", 24, GREY)
    body.save(D / "body.jpg", quality=95, subsampling=0)
    hands = Image.new("RGB", (2000, 1276), INK)
    text(hands, 34, 56, "乾杯  /  握杯與抬手", 42)
    text(hands, 1964, 58, "28d   ·   F064     /     上排為前版     ·     下排為新版", 27, MINT, "rm")
    for i, (pose, title) in enumerate(
        [
            ("R-64", "右手  /  虎口"),
            ("r-64", "右手  /  指腹"),
            ("L-64", "左手  /  手背"),
            ("l-64", "左手  /  手掌"),
        ]
    ):
        x = 34 + i * 485
        text(hands, x + 238, 137, title, 28, WHITE, "mm")
        for j, folder in enumerate([old, work]):
            fit(hands, x, 179 + j * 490, 477, photo(folder, pose))
    text(
        hands,
        34,
        1213,
        "同一姿勢的四個角度。留意拇指的轉折、無名指和小指的彎曲，以及手腕進入袖口的位置。",
        25,
        GREY,
    )
    hands.save(D / "hands.jpg", quality=96, subsampling=0)
    pose = Image.new("RGB", (1977, 1110), INK)
    text(pose, 30, 49, "乾杯  /  主角造型對照", 38)
    text(pose, 1946, 52, "三視圖原稿與實際模型     ·     兩者姿勢不同", 25, GREY, "rm")
    for i, title in enumerate(("三視圖原稿", "前版  F054", "新版  F054")):
        x = 25 + i * 646
        text(pose, x + 317, 113, title, 24, MINT if i == 2 else WHITE, "mm")
        if i == 0:
            with Image.open(D.parent / "turn/refs/Lead.png") as ref:
                pic = ref.crop((0, 0, 481, ref.height)).resize((383, 944), Image.Resampling.LANCZOS)
                panel = Image.new("RGB", (635, 944), ref.getpixel((0, 0))[:3])
                panel.paste(pic, (126, 0))
                pose.paste(panel, (x, 149))
        else:
            with Image.open(photo([old, work][i - 1], "turn-54")) as shot:
                pose.paste(shot.convert("RGB").crop((2, 24, 637, 968)), (x, 149))
    pose.save(D / "reference.jpg", quality=95, subsampling=0)


def contacts(data, n):
    out = {}
    for actor, hands in data.items():
        assert set(hands) == {".L", ".R"}
        out[actor] = {}
        for side, values in hands.items():
            assert set(map(int, values)) == set(range(1, n + 1))
            out[actor][side] = {
                key: [int(f) for f, frame in values.items() if frame[key]]
                for key in ("self", "glass", "handle")
            }
    return out


def inspect(work, studio=True):
    report = {"shots": {}}
    if studio:
        report["studio"] = contacts(cut.read(work / "motion.json"), 162)
    for name, (_, _, length) in cut.TAKES.items():
        a, b = cut.BOUNDS[name]
        start, count = cut.timing(name)
        art = cut.read(work / "film" / (name + "-rig.json"))
        frames = cut.read(work / "film" / (name + ".json"))
        tests = contacts(cut.read(work / "film" / (name + "-contacts.json")), length)
        assert tests.keys() == art.keys() and len(frames) == b - a
        for i in range(b - a):
            record = frames[str(i + 1)]
            assert record["source"] == 1 + round(i * length / (b - a))
            assert record["camera"] == ("Detail" if start <= i < start + count else "Master")
            assert record["controls"].keys() == art.keys()
        for actor, params in art.items():
            for side in [".L", ".R"]:
                assert params[side]["closed"] and params[side]["max_error_mm"] < 0.01
                if "key_plane_min_mm" in params[side]:
                    assert params[side]["key_plane_min_mm"] >= 0 and params["hand_separation_mm"] > 0
        report["shots"][name] = {
            "source": length,
            "output": b - a,
            "intersection_frames": tests,
            "measurements": art,
        }
    return report


def film(work):
    checks = inspect(work)
    tmp = work / "film"
    concat = tmp / "cuts.txt"
    concat.write_text("".join(f"file '{shot}.mp4'\n" for shot in cut.TAKES))
    movie = D / "four.mp4"
    cut.ff(
        "-f",
        "concat",
        "-safe",
        1,
        "-i",
        concat,
        "-i",
        PREV,
        "-map",
        "0:v",
        "-map",
        "1:a",
        "-c",
        "copy",
        "-movflags",
        "+faststart",
        movie,
    )
    cut.verify(movie, 1280, 720, PREV)
    cut.cast_photo(tmp, D, 50)
    checks.update(frames=523, fps=25, audio_matches_physique=True)
    (D / "checks.json").write_text(json.dumps(checks, indent=2) + "\n")


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    if "--gallery" in sys.argv:
        gallery(work)
    else:
        film(work)
