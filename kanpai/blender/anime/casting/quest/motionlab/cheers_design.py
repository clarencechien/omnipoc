"""Pair the original six-panel casting sheet with genuine 28d portrait footage.

Both columns are fixed 512-pixel crops. A head turn, blink or asymmetric
smile stays in the photographed performance, with no tracking or morphing.
"""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from cheers_compare import FONT
from cheers_edit import ACCENT, LENGTH, ORDER, PREFIX, frames, half_speed, receipt
from cut_motion import COLOUR, digest, inspect, note, run

M = Path(__file__).resolve().parent
DESIGN = M.parents[2] / "atelier" / "references" / "heads.png"
DESIGN_SHA = "e560f75ca48ac40e5ccf4a614eeb6833c9abcc39783e083fb7e4709b058d9090"
TILES = {
    "Lead": ("主角", 0, 0),
    "Junior": ("後輩", 1, 0),
    "Senior": ("前輩", 2, 0),
    "Bob": ("短髮", 0, 1),
    "Pony": ("馬尾", 1, 1),
    "Host": ("店長", 2, 1),
}
SIZE = 512
COUNT = len(ORDER) * LENGTH
GROUND = "0x20191c"
CREAM = "0xfff1dc"
HONEY = "0xffbf7c"


def crop(marks):
    # A single frame of reference per actor. Keep the retreat of the chin
    # visible along with the start and end poses, including the blink.
    pts = np.asarray([[m[k] for k in ("eye", "crown", "mouth")] for m in marks])
    if pts.shape != (LENGTH, 3, 2) or not np.isfinite(pts).all():
        raise ValueError("Invalid camera marks")
    pts *= [1280, 720]
    mid = np.mean(0.54 * pts[:, 0, 0] + 0.46 * pts[:, 1, 0])
    top = np.min(pts[:, 1, 1])
    x = int(2 * round(np.clip(mid - SIZE / 2, 0, 1280 - SIZE) / 2))
    y = int(2 * round(np.clip(top - 81, 0, 720 - SIZE) / 2))
    if np.min(pts - [x, y]) <= 0 or np.max(pts - [x, y]) >= SIZE:
        raise ValueError("Face leaves the comparison")
    return [x, y, SIZE, SIZE]


def layout(rows, font=FONT):
    if not font.is_file() or any(k in str(font) for k in ":',[];"):
        raise ValueError("Expected a local Noto CJK font path")

    def label(text, x, y, size, colour):
        return (
            f"drawtext=fontfile='{font}':text='{text}':fontsize={size}:"
            f"fontcolor={colour}:x={x}:y={y}"
        )

    n = len(ORDER)
    steps = [f"[0:v]split={n}" + "".join(f"[r{i}]" for i in range(n))]
    for i, name in enumerate(ORDER):
        title, col, row = TILES[name]
        x, y, w, h = rows[name]["crop"]
        if min(x, y) < 0 or x % 2 or y % 2 or (w, h) != (SIZE, SIZE) or x + w > 1280 or y + h > 720:
            raise ValueError(("Invalid window", name))
        window = frames(name)
        steps.append(
            f"[r{i}]crop={SIZE}:{SIZE}:{SIZE*col}:{SIZE*row},"
            f"scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,"
            f"loop=loop={LENGTH-1}:size=1:start=0,setpts=N/(25*TB),"
            f"pad=576:512:0:0:{GROUND}[art{i}]"
        )
        steps.append(
            f"[{i+1}:v]trim=end_frame={LENGTH},setpts=N/(25*TB),crop={SIZE}:{SIZE}:{x}:{y},"
            f"scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[live{i}]"
        )
        layers = [
            f"[art{i}][live{i}]hstack=inputs=2:shortest=1,pad=1280:720:96:104:{GROUND}",
            label(f"{i+1:02d}   /   06", 96, 48, 23, HONEY),
            label(title, 242, 41, 32, CREAM),
            label("乾杯クエスト    /    居酒屋", "1184-text_w", 46, 25, CREAM),
            label("角色設定稿", 96, 646, 25, CREAM),
            label("3D 近景   ·   半速", 672, 646, 25, CREAM),
            label(f"第 {window[0]}–{window[-1]} 格", "1184-text_w", 648, 22, HONEY),
        ]
        steps.append(",".join(layers) + f"[p{i}]")
    panels = "".join(f"[p{i}]" for i in range(n))
    steps.append(panels + f"concat=n={n}:a=0:v=1,setpts=N/(25*TB)[out]")
    return ";".join(steps)


def render(folder, rows, out, font=FONT):
    with TemporaryDirectory(dir=out) as tmp:
        clip = Path(tmp) / "panels.mp4"
        inputs = ["-threads", "1", "-framerate", "25", "-i", str(DESIGN)]
        for name in ORDER:
            inputs += [
                "-threads",
                "1",
                "-framerate",
                "25",
                "-start_number",
                str(frames(name)[0]),
                "-i",
                str(folder / name / "%04d.png"),
            ]
        run(
            [
                *inputs,
                "-filter_complex_threads",
                "1",
                "-filter_complex",
                layout(rows, font),
                "-map",
                "[out]",
                "-an",
                "-r",
                "25",
                "-c:v",
                "libx264",
                "-threads",
                "2",
                "-g",
                str(LENGTH),
                "-preset",
                "medium",
                "-pix_fmt",
                "yuv420p",
                "-crf",
                "14",
                *COLOUR,
                str(clip),
            ]
        )
        inspect(clip, 1280, 720, COUNT, audio=False)
        path = out / (PREFIX + "design.mp4")
        half_speed(clip, path, COUNT)
    return path


def sheet(folder, out, footage, rows, font=FONT):
    """Reference, near the lift, and eight frames later, same crop as the film."""
    inputs = ["-threads", "1", "-i", str(DESIGN)]
    n = len(ORDER)
    filters = [f"[0:v]split={n}" + "".join(f"[s{i}]" for i in range(n))]
    by_actor = {}
    for i, name in enumerate(ORDER):
        left, top, w, h = rows[name]["reference"]
        x, y, _, _ = rows[name]["crop"]
        tick = ACCENT[name]
        pair = [tick - 4, tick + 4]
        by_actor[name] = pair
        filters.append(f"[s{i}]crop={w}:{h}:{left}:{top},format=yuvj444p[r{i}]")
        for j, k in enumerate(pair):
            file, info = receipt(folder, name, k)
            if info["sha256"] != footage["sequence"][name]["hashes"][k - frames(name).start]:
                raise ValueError(("Still differs from performance", name, k))
            inputs += ["-threads", "1", "-i", str(file)]
            filters.append(f"[{1+i*2+j}:v]crop={w}:{h}:{x}:{y},format=yuvj444p[c{i}v{j}]")
        filters.append(
            f"[r{i}][c{i}v0][c{i}v1]xstack=inputs=3:layout=0_0|536_0|1072_0:"
            f"fill={GROUND},pad=1696:542:56:0:{GROUND}[row{i}]"
        )
    stack = "".join(f"[row{i}]" for i in range(n))
    titles = [
        f"drawtext=fontfile='{font}':text='{label}':x={56+536*i}:y=34:fontsize=32:"
        f"fontcolor={HONEY if i==0 else CREAM}"
        for i, label in enumerate(("角色設定稿", "3D 近景", "0.32 秒後"))
    ]
    height = 100 + 542 * n
    filters.append(
        stack
        + f"vstack=inputs={n},pad=1696:{height}:0:100:{GROUND},"
        + ",".join(titles)
        + "[sheet]"
    )
    path = out / (PREFIX + "cast.jpg")
    run(
        [
            *inputs,
            "-filter_complex_threads",
            "1",
            "-filter_complex",
            ";".join(filters),
            "-map",
            "[sheet]",
            "-frames:v",
            "1",
            "-q:v",
            "2",
            "-threads",
            "1",
            str(path),
        ]
    )
    note(
        path,
        dimensions=[1696, height],
        order=ORDER,
        frames=by_actor,
        design_sha256=DESIGN_SHA,
        portraits_sha256=footage["sha256"],
    )
    print(path, path.stat().st_size, digest(path))


def compare(folder, out, font=FONT):
    if digest(DESIGN) != DESIGN_SHA:
        raise ValueError("Expected the original 3-by-2 design sheet")
    film = out / (PREFIX + "portraits.mp4")
    book = json.loads(film.with_suffix(".json").read_bytes())
    if (
        digest(film) != book["sha256"]
        or book["frames"] != COUNT
        or book["camera_sha256"] != digest(M / "cheers_portrait.py")
    ):
        raise ValueError("Mismatched portrait reel")
    rows = {}
    for i, name in enumerate(ORDER):
        window = frames(name)
        pictures = [receipt(folder, name, j)[1] for j in window]
        previous = book["sequence"][name]
        if (
            [p["sha256"] for p in pictures] != previous["hashes"]
            or previous["cut_first"] != 1 + i * LENGTH
            or previous["source_first"] != window[0]
        ):
            raise ValueError(("Mismatched portraits", name))
        _, col, row = TILES[name]
        rows[name] = dict(
            source=[window[0], window[-1]],
            clip=[1 + i * LENGTH, (i + 1) * LENGTH],
            reference=[SIZE * col, SIZE * row, SIZE, SIZE],
            crop=crop([p["projection"] for p in pictures]),
        )
    path = render(folder, rows, out, font)
    note(
        path,
        shot="28d",
        frames=COUNT,
        fps=12.5,
        dimensions=[1280, 720],
        audio=False,
        order=ORDER,
        windows=rows,
        design_sha256=DESIGN_SHA,
        portraits_sha256=book["sha256"],
    )
    print(path, path.stat().st_size, digest(path))
    sheet(folder, out, book, rows, font)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("portraits", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--font", type=Path, default=FONT)
    args = p.parse_args()
    compare(args.portraits, args.out, args.font)
