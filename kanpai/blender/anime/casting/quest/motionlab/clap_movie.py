"""One camera, two actual performances. 25 Hz and 1/3 speed wrist study."""

import argparse
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np

from cut_motion import BASE, BOUNDS, COLOUR, FPS, SPP, digest, inspect, note, replay, run
from burn_lyrics import HEADER, ass_time
from spool import validate_rows

START = 109
END = 217
LOOP = 121
STOP = 160
FPS_LOW = 3
WIDTH = 1600
HEIGHT = 1000


def schedule():
    return list(range(START, END + 1)) + [i for i in range(LOOP, STOP + 1) for _ in range(FPS_LOW)]


def overlay(trace):
    """Bottom traces are distances in character space, not camera-plane distances."""
    if (trace["first"], trace["last"], trace["window_frames"]) != (START, END, 4):
        raise ValueError("Stale close-up measurements")
    frames = schedule()
    result = [
        HEADER.replace("PlayResX: 1280", f"PlayResX: {WIDTH}").replace(
            "PlayResY: 720", f"PlayResY: {HEIGHT}"
        )
    ]
    ink = ("9BD4FF", "CBE776")
    axis = "526643"
    paper = "EEF7FC"
    muted = "CFBBA4"

    def draw(code, text, start=0, end=len(frames), layer=1):
        # Put each change halfway between presentation timestamps. A
        # centisecond subtitle clock must never round into a neighbor.
        a, b = ass_time(max(0, start * 100 // FPS - 2)), ass_time(end * 100 // FPS - 2)
        style = r"{\bord0\shad0" + code + "}"
        result.append(f"Dialogue: {layer},{a},{b},TC,,0,0,0,,{style}{text}\n")

    def title(x, y, label, size, colour=paper, at=None, align=4):
        draw(
            rf"\an{align}\pos({x},{y})\fs{size}\1c&H{colour}&",
            label,
            *([] if at is None else [at, at + 1]),
        )

    def area(points, color, at=None):
        poly = (
            "m "
            + " ".join(map(str, points[0]))
            + " l "
            + " ".join(f"{x} {y}" for x, y in points[1:])
        )
        draw(rf"\an7\pos(0,0)\p1\1c&H{color}&", poly, *([] if at is None else [at, at + 1]))

    def line(x, y, w, h, color, at=None):
        area([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], color, at)

    for col, key in enumerate(("original", "revised")):
        left = 800 * col
        title(
            left + 26, 40, "原版　／　雙手同步" if not col else "修訂版　／　右手主拍", 43, ink[col]
        )
        title(left + 26, 842, "前 4 格的位移", 34, muted)
        x0 = left + 272

        def xcoord(f):
            return x0 + round((f - START) * 496 / (END - START))

        for y in (832, 900, 968):
            line(x0, y, 496, 2, axis)
        for k, side in enumerate((".R", ".L")):
            values = trace[key][side]
            if len(values) != 109 or min(values) < 0 or max(values) > 150:
                raise ValueError("Out of chart range")
            pts = [(xcoord(i + START), 968 - round(v * 136 / 150)) for i, v in enumerate(values)]
            area([(x, y - 2) for x, y in pts] + [(x, y + 2) for x, y in reversed(pts)], ink[k])
            title(left + 26, 898 + 53 * k, ("右腕", "左腕")[k], 37, ink[k])
            for i, f in enumerate(frames):
                title(left + 235, 898 + 53 * k, f"{values[f-START]:.0f} mm", 37, ink[k], i, 6)
        for i, f in enumerate(frames):
            line(xcoord(f) - 1, 824, 3, 155, paper, i)
            word = f"第 27 鏡　{f} 格" if not col else ("原速" if i <= END - START else "1/3 倍速")
            title(left + 770, 40, word, 34, muted, i, 6)
    line(798, 0, 4, HEIGHT, "281E10")
    return "".join(result)


def verify_cursors(dest):
    # The two white playheads extend below the axis. Check the actual
    # encoded strip at every frame, including both ends of the slow repeat.
    pixels = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-threads",
            "2",
            "-filter_threads",
            "1",
            "-i",
            str(dest),
            "-vf",
            "crop=1600:4:0:972,format=gray",
            "-threads",
            "1",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    bands = np.frombuffer(pixels, "u1").reshape(len(schedule()), 4, 2, 800).mean(1)
    expected = 272 + np.rint((np.asarray(schedule()) - START) * 496 / (END - START))
    error = np.abs(bands.argmax(2) - expected[:, None])
    if error.max() > 1 or bands.max(2).min() < 175:
        raise ValueError("The chart clock and presentation frames disagree")
    return int(error.max())


def compare(work, dest):
    if dest.exists() or dest.with_suffix(".json").exists():
        raise FileExistsError(dest)
    if digest(BASE) != json.loads(BASE.with_suffix(".json").read_text())["sha256"]:
        raise ValueError("Expected the 720p original master")
    folder = work / "frames" / "27"
    records = []
    for i in range(START, END + 1):
        f = folder / f"{i:04d}.png"
        row = json.loads(f.with_suffix(".json").read_text())
        if digest(f) != row["sha256"]:
            raise ValueError(f)
        records.append(row)
    validate_rows(records, "27", START, END, SPP["27"], "cpu")
    plot = overlay(json.loads((work / "wrist-travel.json").read_text()))
    dest.parent.mkdir(exist_ok=True, parents=True)
    count = END - START + 1
    begin = (BOUNDS["27"][0] + START - 1) / FPS
    # Match crop, clock and color conversion. No motion interpolation.
    crop = f"trim=end_frame={count},setpts=PTS-STARTPTS,crop=800:720:240:0"
    graph = (
        f"[0:v]{crop}[a];[1:v]{crop},scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[b];"
        "[a][b]hstack=2:shortest=1,pad=1600:1000:0:80:color=0x101e28,"
        + replay(LOOP - START, STOP + 1 - START, FPS_LOW, after=",ass=plot.ass")
    )
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp)
        (wd / "plot.ass").write_text(plot, encoding="utf-8")
        run(
            [
                "-threads",
                "2",
                "-ss",
                str(begin),
                "-t",
                str(count / FPS),
                "-i",
                str(BASE),
                "-threads",
                "1",
                "-framerate",
                "25",
                "-start_number",
                str(START),
                "-i",
                str(folder / "%04d.png"),
                "-filter_complex_threads",
                "2",
                "-filter_complex",
                graph,
                "-map",
                "[out]",
                "-map_chapters",
                "-1",
                "-map_metadata",
                "-1",
                "-an",
                "-r",
                "25",
                "-fps_mode",
                "cfr",
                "-c:v",
                "libx264",
                "-threads",
                "3",
                "-crf",
                "15",
                "-preset",
                "medium",
                "-pix_fmt",
                "yuv420p",
                *COLOUR,
                "-movflags",
                "+faststart",
                str(dest),
            ],
            cwd=wd,
        )
    inspect(dest, WIDTH, HEIGHT, len(schedule()), audio=False)
    note(
        dest,
        shot="27",
        frames=len(schedule()),
        full_speed=[START, END],
        third_speed=[LOOP, STOP],
        peak_cursor_error_px=verify_cursors(dest),
        measurements="3D wrist displacement in mm over the previous four frames",
        presentation_frames=schedule(),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    compare(args.work.resolve(), args.output.resolve())
