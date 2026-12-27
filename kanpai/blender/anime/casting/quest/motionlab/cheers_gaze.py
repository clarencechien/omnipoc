"""Compare the head designs and both filmed performances at the same song times.

The comparison uses the two clean masters distributed alongside this script.
A single fixed 400-pixel window covers each performance. Recompute it from
the camera reports with --plates, or replay the published windows verbatim.
"""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from cheers_design import DESIGN, DESIGN_SHA, SIZE, TILES, FONT, CREAM, GROUND, HONEY
from cheers_edit import PREFIX, half_speed
from cheers_blocking import CUTS
from cheers_staging import source
from cut_motion import COLOUR, digest, inspect, note, run

HOME = Path(__file__).resolve().parent
TAKES = ("table", "exchange")
SHOTS = [(name, first, last) for _, first, last, pair in CUTS if len(pair) == 2 for name in pair]
COUNT = sum(last - first + 1 for _, first, last in SHOTS)
SIDE = 400
ORIGINS = (24, 440, 856)
TOP = 160


def crop(marks):
    """Fit the whole arc at once, without stabilising head turns or blinks."""
    pts = np.asarray([[mark[k] for k in ("crown", "eye", "mouth")] for mark in marks], float)
    if pts.ndim != 3 or pts.shape[1:] != (3, 2) or not np.isfinite(pts).all():
        raise ValueError("Invalid camera markers")
    pts *= np.array([1280, 720])
    centre = np.mean(0.45 * pts[:, 0] + 0.55 * pts[:, 1], axis=0)
    centre[1] = np.mean(pts[:, 1, 1]) + 12.0
    extent = np.array([1280, 720]) - SIDE
    corner = 2 * np.rint(np.clip(centre - SIDE / 2, 0, extent) / 2).astype(int)
    if np.min(pts - corner) <= 0 or np.max(pts - corner) >= SIDE:
        raise ValueError("Subject leaves the comparison")
    return [*corner.tolist(), SIDE, SIDE]


def windows(plates, media):
    rows = {}
    first_out = 1
    for name, first, last in SHOTS:
        _, x, y = TILES[name]
        end = first_out + last - first
        row = dict(
            clip=[first_out, end], source=[first, last], design=[x * SIZE, y * SIZE, SIZE, SIZE]
        )
        for key, root in zip(TAKES, plates, strict=True):
            markers = []
            for frame in range(first, last + 1):
                r = json.loads((root / f"{frame:04d}.json").read_bytes())
                if r["frame"] != frame or media[key]["native_frames"][frame - 1] != r["sha256"]:
                    raise ValueError(("Mismatched camera report", key, frame))
                markers.append(r["projection"][name])
            row[key] = crop(markers)
        rows[name] = row
        first_out = end + 1
    return rows


def layout(rows, font=FONT):
    if not font.is_file() or any(c in str(font) for c in ":',[];"):
        raise ValueError("Expected a local Noto CJK font path")

    def label(txt, x, y, sz, colour):
        return (
            f"drawtext=fontfile='{font}':text='{txt}':fontsize={sz}:"
            f"fontcolor={colour}:x={x}:y={y}"
        )

    graph = []
    count = len(SHOTS)
    for i in range(3):
        graph.append(f"[{i}:v]split={count}" + "".join(f"[s{i}v{j}]" for j in range(count)))
    start = 1
    for j, (name, first, last) in enumerate(SHOTS):
        n = last - first + 1
        actor, col, row = TILES[name]
        plan = rows[name]
        if (
            plan["clip"] != [start, start + n - 1]
            or plan["source"] != [first, last]
            or plan["design"] != [col * SIZE, row * SIZE, SIZE, SIZE]
        ):
            raise ValueError("Incorrect timing or reference for " + name)
        start += n
        graph.append(
            f"[s0v{j}]crop={SIZE}:{SIZE}:{col*SIZE}:{row*SIZE},"
            f"scale={SIDE}:{SIDE}:flags=lanczos:out_color_matrix=bt709:out_range=tv,"
            f"format=yuv420p,setsar=1,loop=loop={n-1}:size=1:start=0,settb=1/25,setpts=N[a{j}]"
        )
        for i, key in enumerate(TAKES, 1):
            x, y, w, h = plan[key]
            if (
                (w, h) != (SIDE, SIDE)
                or x % 2
                or y % 2
                or min(x, y) < 0
                or x + w > 1280
                or y + h > 720
            ):
                raise ValueError("Invalid comparison crop for " + name)
            graph.append(
                f"[s{i}v{j}]trim=start_frame={first-1}:end_frame={last},"
                f"crop={w}:{h}:{x}:{y},setsar=1,settb=1/25,setpts=N[k{i}v{j}]"
            )
        tick = r"第 %{eif\:n+" + str(first) + r"\:d\:3} 格"
        layers = [
            f"[a{j}][k1v{j}][k2v{j}]xstack=inputs=3:layout=0_0|416_0|832_0:"
            f"shortest=1:fill={GROUND},pad=1280:720:{ORIGINS[0]}:{TOP}:{GROUND}",
            label(f"0{j+1}    /    06", 24, 52, 24, HONEY),
            label(actor, 194, 42, 40, CREAM),
            label("乾杯クエスト   /   居酒屋", "1256-text_w", 47, 29, CREAM),
            label("角色設定稿", 24, 591, 30, CREAM),
            label("圍桌初版", 440, 591, 30, CREAM),
            label("眼神與笑容調整", 856, 591, 30, HONEY),
            label("28d    /    半速", 24, 662, 21, HONEY),
            label(tick, "1256-text_w", 656, 25, CREAM),
        ]
        graph.append(",".join(layers) + f"[p{j}]")
    graph.append(
        "".join(f"[p{j}]" for j in range(count))
        + f"concat=n={count}:a=0:v=1,setpts=N/(25*TB)[out]"
    )
    return ";".join(graph)


def verify_panels(clip, rows, src, key, cwd):
    """Check every decoded live column against its time-matched source crop."""
    x = ORIGINS[1 + TAKES.index(key)]
    seq = [rows[n] for n, _, _ in SHOTS]
    n = len(seq)
    graph = [
        f"[0:v]crop={SIDE}:{SIDE}:{x}:{TOP},settb=1/25,setpts=N[shown]",
        f"[1:v]split={n}" + "".join(f"[s{i}]" for i in range(n)),
    ]
    for i, r in enumerate(seq):
        first, last = r["source"]
        a, b, w, h = r[key]
        graph.append(
            f"[s{i}]trim=start_frame={first-1}:end_frame={last},crop={w}:{h}:{a}:{b},"
            f"settb=1/25,setpts=N[q{i}]"
        )
    graph.append(
        "".join(f"[q{i}]" for i in range(n))
        + f"concat=n={n}:a=0:v=1,settb=1/25,setpts=N[expected]"
    )
    graph.append("[shown][expected]psnr=stats_file=luma.log:shortest=1[check]")
    run(
        [
            "-threads",
            "1",
            "-i",
            str(clip),
            "-threads",
            "1",
            "-i",
            str(src),
            "-filter_complex_threads",
            "1",
            "-filter_complex",
            ";".join(graph),
            "-map",
            "[check]",
            "-an",
            "-f",
            "null",
            "-",
        ],
        cwd=cwd,
    )
    values = [
        dict(k.split(":", 1) for k in row.split())
        for row in (cwd / "luma.log").read_text().splitlines()
    ]
    if [int(r["n"]) for r in values] != list(range(1, COUNT + 1)):
        raise ValueError("Incomplete check of " + key)
    floor = min(float(r["psnr_y"]) for r in values)
    if not 38 <= floor < 100:
        raise ValueError(("Incorrect framing or time in " + key, floor))
    return floor


def render(rows, src, dest, font):
    with TemporaryDirectory(dir=dest.parent) as tmp:
        work = Path(tmp)
        clip = work / "faces.mp4"
        args = ["-threads", "1", "-framerate", "25", "-i", str(DESIGN)]
        for key in TAKES:
            args += ["-threads", "1", "-i", str(src[key])]
        run(
            [
                *args,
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
                "29",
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
        slow = work / dest.name
        half_speed(clip, slow, COUNT)
        quality = {k: verify_panels(slow, rows, src[k], k, work) for k in TAKES}
        slow.replace(dest)
        return quality


def compare(masters, out, plates=None, font=FONT):
    if digest(DESIGN) != DESIGN_SHA:
        raise ValueError("Expected the original casting sheet")
    src = {k: masters / (PREFIX + k + ".mp4") for k in TAKES}
    media = {k: source(p) for k, p in src.items()}
    sources = {k: info["sha256"] for k, info in media.items()}
    if (
        len(set(sources.values())) != 2
        or "gaze" not in media["exchange"]
        or media["table"]["soundtrack"] != media["exchange"]["soundtrack"]
        or media["table"]["cuts"] != media["exchange"]["cuts"]
    ):
        raise ValueError("Expected the two different clean table performances")
    if plates:
        rows = windows(plates, media)
    else:
        plan = json.loads((HOME / (PREFIX + "gaze.json")).read_bytes())
        if sources != plan["masters"] or plan["design_sha256"] != DESIGN_SHA:
            raise ValueError("Recompute the crop windows with --plates for these takes")
        rows = plan["windows"]
    out.mkdir(parents=True, exist_ok=True)
    dest = out / (PREFIX + "gaze.mp4")
    quality = render(rows, src, dest, font)
    note(
        dest,
        shot="28d",
        dimensions=[1280, 720],
        frames=COUNT,
        fps=12.5,
        audio=False,
        order=[n for n, _, _ in SHOTS],
        masters=sources,
        design_sha256=DESIGN_SHA,
        windows=rows,
        min_luma_psnr_db=quality,
    )
    print(dest, dest.stat().st_size, quality)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("masters", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--plates", nargs=2, type=Path, metavar=("TABLE", "EXCHANGE"))
    parser.add_argument("--font", type=Path, default=FONT)
    opt = parser.parse_args()
    compare(opt.masters.resolve(), opt.out.resolve(), opt.plates, opt.font)
