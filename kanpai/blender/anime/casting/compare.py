"""Lay out real decoded film frames on a common 25 fps clock."""

import argparse
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw
from proofs import WARM, INK, GREY, TC, label, thumb
from timeline import DURATIONS, CUTS, FPS, TOTAL
from deliver import AUDIO, probe, sound

# Each selection is local to an editor's sequence and starts at one.
# Keep corresponding performances, without forcing a common camera.
HERO = {"11": 53, "19": 63, "28d": 112, "30b": 76}
SELECT = {
    "11": [13, 53, 95],
    "19": [6, 41, 63, 84, 103],
    "28d": [34, 52, 72, 96, 112],
    "30b": [40, 76, 115],
}
TITLE = {"11": "下班後的第一杯", "19": "從辦公室出發", "28d": "一起乾杯", "30b": "雪夜回程"}


def absolute(shot, j):
    assert shot in DURATIONS and 1 <= j <= DURATIONS[shot]
    return sum(list(DURATIONS.values())[: list(DURATIONS).index(shot)]) + j


def timecode(j):
    sec, frame = divmod(j - 1, FPS)
    return f"{sec:02d} + {frame:02d}"


def decode(path, choices):
    video = probe(path)[0]
    assert int(video["nb_frames"]) == TOTAL and video["avg_frame_rate"] == f"{FPS}/1"
    w, h = video["width"], video["height"]
    ordered = sorted(set(choices))
    assert min(ordered) >= 1 and max(ordered) <= TOTAL
    expression = "+".join(f"eq(n\\,{j-1})" for j in ordered)
    buf = subprocess.check_output(
        [
            "ffmpeg",
            "-nostdin",
            "-xerror",
            "-v",
            "error",
            "-threads",
            "3",
            "-i",
            str(path),
            "-an",
            "-filter_threads",
            "2",
            "-vf",
            f"select={expression},format=rgb24",
            "-fps_mode",
            "passthrough",
            "-threads",
            "1",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    n = w * h * 3
    assert len(buf) == n * len(ordered)
    return {j: Image.frombytes("RGB", (w, h), buf[n * i : n * (i + 1)]) for i, j in enumerate(ordered)}


def paste(page, frame, x, y, w):
    h = w * 9 // 16
    assert frame.width * 9 == frame.height * 16 and h * 16 == w * 9
    page.paste(frame.resize((w, h), Image.Resampling.LANCZOS), (x, y))


def comparison(old, new, dest):
    pad = 38
    w = 1024
    h = w * 9 // 16
    left = pad
    gutter = 11
    line = 70
    top = 175
    width = 2 * (w + pad) + gutter
    height = top + 4 * (h + line) + 78
    page = Image.new("RGB", (width, height), INK)
    d = ImageDraw.Draw(page)
    label(d, pad, 58, "乾杯クエスト    /    四鏡同拍對照", 46, True)
    label(
        d,
        width - pad,
        61,
        "KANPAI QUEST      /      SHOT COMPARISON     +     03",
        26,
        True,
        WARM,
        "rm",
    )
    label(d, left, 144, "前版    /    STITCH", 32, True, GREY)
    label(d, left + w + gutter, 144, "本版    /    CASTING", 32, True, WARM)
    for i, (s, j) in enumerate(HERO.items()):
        y = top + i * (h + line)
        n = absolute(s, j)
        for k, frames in enumerate((old, new)):
            paste(page, frames[n], left + k * (w + gutter), y, w)
        label(d, pad, y + h + 31, f"{s.upper()}      {TITLE[s]}", 26, True)
        label(
            d,
            width - pad,
            y + h + 31,
            f"{timecode(n)}       /       F{n:03d}      •      {FPS} FPS",
            23,
            False,
            WARM,
            "rm",
        )
    label(
        d,
        pad,
        height - 36,
        "左右取自兩版有聲影片的同一格。歌曲與時長相同，構圖和鏡位各自保留。時間標示為秒數加格數。",
        24,
        False,
        GREY,
    )
    page.save(dest, quality=93, optimize=True, subsampling=0)


def contact(new, dest):
    pad = 32
    w = 688
    h = w * 9 // 16
    gutter = 9
    line = 57
    top = 124
    width = 2 * (w + pad) + gutter
    height = top + 8 * (h + line) + 62
    page = Image.new("RGB", (width, height), INK)
    d = ImageDraw.Draw(page)
    label(d, pad, 58, "乾杯クエスト    /    鏡位表", 43, True)
    label(d, width - pad, 62, "16 SETUPS      /      25 FPS      /      20.92 S", 25, True, WARM, "rm")
    i = 0
    for s, choices in SELECT.items():
        assert len(choices) == len(CUTS[s])
        for k, j in enumerate(choices):
            assert CUTS[s][k] <= j < ([*CUTS[s], DURATIONS[s] + 1][k + 1])
            x = pad + i % 2 * (w + gutter)
            y = top + i // 2 * (h + line)
            n = absolute(s, j)
            paste(page, new[n], x, y, w)
            label(d, x, y + h + 23, f"{s.upper()}   /   {k+1:02d}      {TITLE[s]}", 22, True)
            label(d, x + w - 2, y + h + 23, f"{timecode(n)}      F{n:03d}", 21, False, WARM, "rm")
            i += 1
    label(
        d,
        pad,
        height - 34,
        "原片取格。左下為段落與鏡位，右下為秒數加格數和成片中的格號。",
        21,
        False,
        GREY,
    )
    page.save(dest, quality=94, optimize=True, subsampling=0)


# Each row uses two performers in the very same exposure. The last
# three values are the square centre x, top and side in a 400x225 guide.
PAIRS = {
    51: (("Bob", 161, 75, 124), ("Junior", 308, 29, 124)),
    69: (("Pony", 98, 50, 136), ("Host", 249, 39, 136)),
    96: (("Lead", 109, 33, 125), ("Senior", 285, 60, 146)),
}


def on_film(frames, dest):
    """Direct comparison with the design. No grading or face alignment."""
    board = Image.open(Path(__file__).resolve().parents[1] / "atelier" / "references" / "heads.png")
    names = ("Lead", "Junior", "Senior", "Bob", "Pony", "Host")
    w, gutter, margin, split = 436, 6, 34, 34
    top, line = 194, 86
    width = 4 * w + 2 * gutter + 2 * margin + split
    height = top + 3 * (w + line) + 33
    page = Image.new("RGB", (width, height), INK)
    d = ImageDraw.Draw(page)
    label(d, margin, 54, "乾杯クエスト    /    設定稿與成片", 44, True)
    label(
        d, width - margin, 60, "KANPAI QUEST     /     IN THE FILM     +     04", 26, True, WARM, "rm"
    )
    for k in range(2):
        x = margin + k * (2 * w + gutter + split)
        label(d, x, 116, "頭像設定    /    ART", 24, True, GREY)
        label(d, x + w + gutter, 116, "成片取格    /    28D", 24, True, WARM)
    for row, (j, pair) in enumerate(PAIRS.items()):
        n = absolute("28d", j)
        raw = frames[n]
        scale = raw.width / 400.0
        y = top + row * (w + line)
        for k, (who, cx, start, side) in enumerate(pair):
            x = margin + k * (2 * w + gutter + split)
            i, col = divmod(names.index(who), 3)
            art = board.crop((col * 512 + 2, i * 512 + 2, (col + 1) * 512 - 2, (i + 1) * 512 - 2))
            left = round((cx - side * 0.5) * scale)
            offset = round(start * scale)
            px = round(side * scale)
            assert 0 <= left <= raw.width - px and 0 <= offset <= raw.height - px
            face = raw.crop((left, offset, left + px, offset + px))
            page.paste(thumb(art, (w, w)), (x, y))
            page.paste(thumb(face, (w, w)), (x + w + gutter, y))
            label(d, x, y - 30, f"{TC[who]}     {who.upper()}", 29, True)
            label(
                d,
                x + 2 * w + gutter,
                y - 30,
                f"{timecode(n)}      /      F{n:03d}",
                22,
                False,
                WARM,
                "rm",
            )
    label(
        d,
        margin,
        height - 53,
        "每排兩人取自同一格。左為頭像設定，右為成片畫面的正方形裁切，保留原本的表情、視角和光線。格號從 1 起算。",
        23,
        False,
        GREY,
    )
    page.save(dest, quality=94, optimize=True, subsampling=0)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("movie", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--old", type=Path, default=AUDIO)
    args = p.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    old = decode(args.old, [absolute(s, i) for s, i in HERO.items()])
    choices = [absolute(s, i) for s, items in SELECT.items() for i in items]
    new = decode(args.movie, choices + [absolute("28d", j) for j in PAIRS])
    assert sound(args.old) == sound(args.movie)
    comparison(old, new, args.output / "compare.jpg")
    contact(new, args.output / "cuts.jpg")
    on_film(new, args.output / "on-film.jpg")


if __name__ == "__main__":
    main()
