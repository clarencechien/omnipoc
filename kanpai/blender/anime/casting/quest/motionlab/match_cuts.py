"""Keep the original and trial on a single video clock, including when stepping."""

import argparse
import base64
import json
import math
from pathlib import Path
import tempfile

from cut_motion import (
    BASE,
    BOUNDS,
    COLOUR,
    FPS,
    LENGTH,
    SPP,
    clips,
    copy_range,
    digest,
    excerpt,
    frame_hashes,
    inspect,
    note,
    run,
    sound,
)
from applause import BIRTHDAY_BEATS
from burn_lyrics import HEADER, ass_time, require_fonts

W, H, BAND = 1280, 720, 64
ROW = H + BAND
LABELS = {
    "23": ("河岸", "提包與收步", [(30, "肩線"), (71, "擺臂"), (96, "停步構圖")]),
    "27": ("生日", "袖山與拍手", [(63, "兩人拍手"), (125, "主角拍合"), (185, "回彈")]),
    "30a": ("離店", "腳步與擺臂", [(13, "步幅"), (40, "揮別"), (63, "手與衣襬")]),
}


def timeline(shots):
    shots = list(shots)
    if not shots or shots != [k for k in SPP if k in shots]:
        raise ValueError("Select unique shots in film order")
    result = []
    first = 0
    for shot in shots:
        name, change, points = LABELS[shot]
        result.append(
            dict(
                shot=shot,
                name=name,
                change=change,
                points=points,
                first=first,
                frames=LENGTH[shot],
                source=BOUNDS[shot][0],
                claps=[i for i in BIRTHDAY_BEATS if 125 <= i <= 234] if shot == "27" else [],
            )
        )
        first += LENGTH[shot]
    return result


def clock(frame):
    seconds, ff = divmod(frame, FPS)
    mm, ss = divmod(seconds, 60)
    return f"{mm:02}:{ss:02}:{ff:02}"


def captions(takes):
    """Both clocks refer to the same pair of frames. Counters are one-based."""
    result = [HEADER.replace("PlayResY: 720", f"PlayResY: {2*ROW}")]
    strings = []
    gold, mint, paper, muted = "9BD4FF", "CBE776", "F4F7FC", "D0C1B3"

    def title(x, y, label, colour, size, first, end, align=4):
        strings.append(label)
        # Each label changes two centiseconds before the next frame.
        start = ass_time(max(0, first * 100 // FPS - 2))
        stop = ass_time(end * 100 // FPS - 2)
        style = rf"{{\an{align}\pos({x},{y})\fs{size}\bord0\shad0\1c&H{colour}&}}"
        result.append(f"Dialogue: 0,{start},{stop},TC,,0,0,0,,{style}{label}\n")

    for take in takes:
        a, n = take["first"], take["frames"]
        title(32, 31, "原版", gold, 40, a, a + n)
        title(160, 31, f"第 {take['shot']} 鏡    {take['name']}", paper, 36, a, a + n)
        title(32, ROW + 31, "試拍", mint, 40, a, a + n)
        title(160, ROW + 31, take["change"], paper, 36, a, a + n)
        for j in range(n):
            tc = clock(take["source"] + j)
            title(1248, 31, f"全曲    {tc}", muted, 34, a + j, a + j + 1, 6)
            label = f"{j+1:03}   /   {n:03} 格"
            title(1248, ROW + 31, label, paper, 34, a + j, a + j + 1, 6)
            contacts = take["claps"]
            if contacts and contacts[0] - 16 <= j + 1 <= contacts[-1] + 16:
                done = sum(f <= j + 1 for f in contacts)
                colour = mint if done and j + 1 - contacts[done - 1] < 4 else muted
                title(
                    936,
                    ROW + 31,
                    f"主角拍合   {done:02} / {len(contacts)}",
                    colour,
                    32,
                    a + j,
                    a + j + 1,
                    6,
                )
    require_fonts([("", "", "".join(strings))])
    return "".join(result)


def verify_rows(wd, path, references, count):
    """Compare both 720-line active pictures, excluding the two title bands."""
    minima = []
    for i, src in enumerate(references):
        y = BAND + i * ROW
        filt = (
            f"[0:v]crop={W}:{H}:0:{y},setpts=PTS-STARTPTS[image];"
            "[image][1:v]psnr=stats_file=levels.log:shortest=1"
        )
        run(
            [
                "-i",
                str(path),
                "-threads",
                "2",
                "-i",
                str(src),
                "-filter_complex_threads",
                "1",
                "-filter_complex",
                filt,
                "-an",
                "-f",
                "null",
                "-",
            ],
            cwd=wd,
        )
        rows = [
            dict(item.split(":") for item in row.split())
            for row in (wd / "levels.log").read_text().splitlines()
        ]
        if [int(r["n"]) for r in rows] != list(range(1, count + 1)):
            raise ValueError("Incomplete row comparison")
        floor = min(float(r["psnr_y"]) for r in rows)
        if not math.isfinite(floor) or floor < 32.0:
            raise ValueError(f"Check row {i+1} against its intended source ({floor} dB)")
        minima.append(floor)
    return minima


def encode(wd, original, revised, takes):
    path = wd / "review.mp4"
    (wd / "bands.ass").write_text(captions(takes), encoding="utf-8")
    pad = f"pad={W}:{ROW}:0:{BAND}:color=0x101e28"
    graph = f"[0:v]{pad}[a];[1:v]{pad}[b];" "[a][b]vstack=inputs=2:shortest=1,ass=bands.ass[v]"
    run(
        [
            "-i",
            str(original),
            "-threads",
            "2",
            "-i",
            str(revised),
            "-filter_complex_threads",
            "2",
            "-filter_complex",
            graph,
            "-map",
            "[v]",
            "-map",
            "1:a:0",
            "-map_chapters",
            "-1",
            "-map_metadata",
            "-1",
            "-c:v",
            "libx264",
            "-threads",
            "3",
            "-preset",
            "medium",
            "-crf",
            "17.5",
            "-g",
            "25",
            "-profile:v",
            "high",
            "-level:v",
            "4.1",
            "-pix_fmt",
            "yuv420p",
            *COLOUR,
            "-c:a",
            "copy",
            "-movflags",
            "+faststart",
            str(path),
        ],
        cwd=wd,
    )
    count = sum(t["frames"] for t in takes)
    inspect(path, W, ROW * 2, count)
    if not sound(original) == sound(revised) == sound(path):
        raise ValueError("Mismatched audio")
    minima = verify_rows(wd, path, (original, revised), count)
    return path, minima


def compare(work, dest, shots):
    if dest.exists() or dest.with_suffix(".json").exists():
        raise FileExistsError(dest)
    if digest(BASE) != json.loads(BASE.with_suffix(".json").read_text())["sha256"]:
        raise ValueError("Expected the original master")
    takes = timeline(shots)
    inserts = clips(work, shots)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        wd = Path(tmp)
        source = frame_hashes(BASE)
        archive = {}
        for shot in shots:
            a, b = BOUNDS[shot]
            archive[shot] = wd / f"stock-{shot}.mp4"
            copy_range(BASE, a, b - a, archive[shot])
            if frame_hashes(archive[shot]) != source[a:b]:
                raise ValueError(f"Original frame mismatch in {shot}")
        original, revised = wd / "original.mp4", wd / "revised.mp4"
        excerpt(BASE, archive, original)
        excerpt(BASE, inserts, revised)
        path, minima = encode(wd, original, revised, takes)
        path.replace(dest)
    note(
        dest,
        frames=sum(t["frames"] for t in takes),
        fps=FPS,
        timeline=takes,
        master=digest(BASE),
        inserts={k: digest(v) for k, v in inserts.items()},
        y_offsets=[BAND, ROW + BAND],
        size=[W, H],
        min_luma_psnr_db=minima,
        audio=sound(dest),
    )


def offline(src, dest):
    if dest.exists():
        raise FileExistsError(dest)
    data = json.loads(src.with_suffix(".json").read_text())
    if (
        digest(src) != data["sha256"]
        or data["y_offsets"] != [BAND, ROW + BAND]
        or data["size"] != [W, H]
        or data["fps"] != FPS
    ):
        raise ValueError("Expected the matching two-row review movie")
    template = Path(__file__).with_name("match_cuts.template").read_text(encoding="utf-8")
    info = json.dumps(data, ensure_ascii=False).replace("<", r"\u003c")
    page = template.replace("__TAKES__", info).replace(
        "__MOVIE__", base64.b64encode(src.read_bytes()).decode()
    )
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(page, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "source", type=Path, help="work directory, or the comparison MP4 for --html"
    )
    parser.add_argument("output", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--shots", nargs="+", choices=list(SPP), default=list(SPP))
    mode.add_argument("--html", action="store_true")
    args = parser.parse_args()
    if args.html:
        offline(args.source, args.output)
    else:
        compare(args.source.resolve(), args.output.resolve(), args.shots)
