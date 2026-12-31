"""Render both lyric lines into the video pixels, retaining chapter and AAC streams."""

import argparse
from pathlib import Path
import subprocess
import tempfile
import json

import numpy as np

from edit import FF, WORDS, FPS, TOTAL, check_picture, probe, sound, subtitle_rows
from portable import chapter_list
from spool import digest

HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1280
PlayResY: 720
WrapStyle: 2
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: JP,Noto Sans CJK JP,51,&H00F9FCFF,&H00F9FCFF,&H0A1C1411,&H78000000,-1,0,0,0,100,100,1,0,1,2.5,1.6,5,30,30,0,1
Style: TC,Noto Sans CJK TC,45,&H009DE1FF,&H009DE1FF,&H0A1C1411,&H78000000,-1,0,0,0,100,100,1,0,1,2.4,1.5,5,30,30,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def timecode(text):
    hours, minutes, tail = text.split(":")
    seconds, ms = tail.split(",")
    if int(ms) % 10:
        raise ValueError("The current score uses exact centiseconds")
    return int(hours) * 360000 + int(minutes) * 6000 + int(seconds) * 100 + int(ms) // 10


def ass_time(cs):
    return f"{cs//360000}:{cs//6000%60:02}:{cs//100%60:02}.{cs%100:02}"


def typeset(rows, *, center_x=640):
    if type(center_x) is not int or not 60 <= center_x <= 1220:
        raise ValueError("Lyric anchor outside the 1280px safe area")
    lines, windows = [HEADER], []
    last = 0
    for stamp, japanese, chinese in rows:
        start, end = map(timecode, stamp.split(" --> "))
        if not last <= start < end <= TOTAL * 100 / FPS:
            raise ValueError(f"Check the time range {stamp}")
        last = end
        for name, y, lyric in (("JP", 621, japanese), ("TC", 666, chinese)):
            if not lyric.strip() or set(lyric).intersection("{}\\"):
                raise ValueError(f"Unsafe ASS text at {stamp}")
            lines.append(
                f"Dialogue: 0,{ass_time(start)},{ass_time(end)},{name},,0,0,0,,"
                f"{{\\pos({center_x},{y})}}{lyric}\n"
            )
        # Half-open bounds expressed as zero-based presentation frame numbers.
        windows.append(((start * FPS + 99) // 100, (end * FPS + 99) // 100))
    return "".join(lines), windows


def require_fonts(rows):
    for column, locale in enumerate(("JP", "TC"), 1):
        family = f"Noto Sans CJK {locale}"
        info = subprocess.check_output(
            ["fc-match", "-f", "%{family}|%{style}|%{charset}", family + ":style=Bold"],
            text=True,
        )
        name, style, points = info.split("|")
        if family not in name.split(",") or "Bold" not in style:
            raise ValueError(f"Install {family} Bold before encoding")
        ranges = []
        for token in points.split():
            pair = token.split("-")
            ranges.append((int(pair[0], 16), int(pair[-1], 16)))
        for char in set("".join(line[column] for line in rows)):
            if not any(a <= ord(char) <= b for a, b in ranges):
                raise ValueError(f"Missing glyph {char!r} in {family}")


def prepare(source, work):
    rows = subtitle_rows(WORDS)
    if len(rows) != 57 or subtitle_rows(source) != rows:
        raise ValueError("Expected the 57 matching Japanese and Traditional Chinese pairs")
    require_fonts(rows)
    check_picture(source, TOTAL)
    chapters = chapter_list(source)
    if len(chapters) != 36:
        raise ValueError("Expected the complete 36-shot picture")
    ass, windows = typeset(rows)
    (work / "lyrics.ass").write_text(ass, encoding="utf-8")
    return chapters, windows


def encode(source, work, chapters, small):
    cuts = ",".join(f"{frame/FPS:.4f}" for _, frame, _ in chapters)
    output = work / "burned.mp4"
    rate = ["-b:v", "1710k", "-preset", "fast"] if small else ["-crf", "15", "-preset", "medium"]
    subprocess.run(
        FF
        + [
            "-progress",
            "pipe:1",
            "-stats_period",
            "10",
            "-i",
            str(source),
            "-map",
            "0:v:0",
            "-map",
            "0:a:0",
            "-map_metadata",
            "0",
            "-map_chapters",
            "0",
            "-filter_threads",
            "1",
            "-vf",
            "ass=lyrics.ass",
            "-sn",
            "-c:v",
            "libx264",
            "-threads",
            "3",
            "-pix_fmt",
            "yuv420p",
            *rate,
            "-profile:v",
            "high",
            "-level:v",
            "3.1",
            "-g",
            "100",
            "-force_key_frames",
            cuts,
            "-colorspace",
            "bt709",
            "-color_range",
            "tv",
            "-color_trc",
            "bt709",
            "-color_primaries",
            "bt709",
            "-c:a",
            "copy",
            "-movflags",
            "+faststart",
            str(output),
        ],
        cwd=work,
        check=True,
    )
    return output


def read_samples(source, indices, work, reference):
    """Decode only video. Preserve original presentation times through libass."""
    # Keep the libavutil expression tree shallow even for hundreds of samples.
    selection = "+".join(
        "(" + "+".join(f"eq(n,{i})" for i in indices[j : j + 16]) + ")"
        for j in range(0, len(indices), 16)
    )
    if reference:
        graph = (
            f"[0:v]select='{selection}',split[base][text];"
            "[text]ass=lyrics.ass[typed];"
            "[base][typed]hstack=inputs=2,crop=2560:116:0:584,extractplanes=y[gray]"
        )
    else:
        graph = f"[0:v]select='{selection}',crop=1280:116:0:584,extractplanes=y[gray]"
    raw = subprocess.check_output(
        FF
        + [
            "-i",
            str(source),
            "-filter_complex_threads",
            "1",
            "-filter_complex",
            graph,
            "-map",
            "[gray]",
            "-fps_mode",
            "passthrough",
            "-threads",
            "1",
            "-f",
            "rawvideo",
            "-",
        ],
        cwd=work,
    )
    return np.frombuffer(raw, np.uint8).reshape(len(indices), 116, 2560 if reference else 1280)


def samples(windows, *, length=TOTAL):
    inside = {i for lo, hi in windows for i in (lo, (lo + hi) // 2, hi - 1)}
    pauses = {
        i
        for lo, hi in windows
        for i in (lo - 1, hi)
        if 0 <= i < length and not any(a <= i < b for a, b in windows)
    }
    return sorted(inside | pauses), pauses


def check_lines(expected, actual, windows, *, length=TOTAL):
    """Confirm both lines actually survived the encode at every cue transition."""
    indices, pauses = samples(windows, length=length)
    worst = [0.0, 0.0]
    worst_pause = 0.0
    for i, pair, screen in zip(indices, expected, actual, strict=True):
        base, target = np.split(pair.astype(np.int16), 2, axis=1)
        if i in pauses:
            worst_pause = max(worst_pause, float(np.abs(screen - base).mean()))
            if not np.array_equal(base, target) or worst_pause > 10:
                raise ValueError(f"Expected a pause at frame {i}")
            continue
        for j, region in enumerate([slice(0, 61), slice(61, 116)]):
            contrast = np.abs(target[region] - base[region])
            mask = contrast >= 55
            if mask.sum() < 350 or mask[:, :60].any() or mask[:, -60:].any():
                raise ValueError(f"Missing or clipped lyric {j} on frame {i}")
            error = np.abs(screen[region] - target[region])
            worst[j] = max(worst[j], float(error[mask].mean() / contrast[mask].mean()))
            if worst[j] > 0.25:
                raise ValueError(f"Missing or illegible lyric {j} on frame {i}")
    return dict(
        cue_frames=len(indices) - len(pauses),
        gap_frames=len(pauses),
        checked=["first", "middle", "last", "adjacent pauses"],
        worst_mean_absolute_luma_error_in_pauses=round(worst_pause, 3),
        worst_mean_luma_error_over_contrast=dict(zip(("JP", "TC"), np.round(worst, 5).tolist())),
    )


def publish(source, dest, work, small, chapters, windows, reference=None):
    output = work / "burned.mp4"
    keys = check_picture(output, TOTAL)
    if chapters != chapter_list(output) or not all(start in keys for _, start, _ in chapters):
        raise ValueError("Chapter or seek point changed")
    streams = probe(output)
    if any(s["codec_type"] == "subtitle" for s in streams):
        raise ValueError("There should be no second set of lyrics over the burned picture")
    soundtrack = sound(source)
    if sound(output) != soundtrack:
        raise ValueError("Changed song")
    indices, _ = samples(windows)
    if reference is None:
        reference = read_samples(source, indices, work, True)
    pixels = check_lines(reference, read_samples(output, indices, work, False), windows)
    report = dict(
        source_sha256=digest(source),
        lyrics_sha256=digest(WORDS),
        ass_sha256=digest(work / "lyrics.ass"),
        sha256=digest(output),
        bytes=output.stat().st_size,
        frames=TOTAL,
        fps=FPS,
        chapters=len(chapters),
        cues=len(windows),
        subtitle_streams=0,
        languages=["ja", "zh-Hant"],
        mode="burned-in",
        soundtrack=soundtrack,
        lyric_frames=sum(hi - lo for lo, hi in windows),
        pixel_checks=pixels,
        encoding="1710 kb/s target" if small else "CRF 15",
    )
    if dest.exists() or dest.with_suffix(".json").exists():
        raise FileExistsError(dest)
    dest.parent.mkdir(exist_ok=True, parents=True)
    output.replace(dest)
    dest.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
    print(dest, report, flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--small", action="store_true")
    args = parser.parse_args()
    source, dest = args.source.resolve(), args.dest.resolve()
    if dest.suffix != ".mp4" or dest.exists() or dest.with_suffix(".json").exists():
        raise ValueError("Use a new MP4 filename")
    dest.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        work = Path(tmp)
        chapters, windows = prepare(source, work)
        encode(source, work, chapters, args.small)
        publish(source, dest, work, args.small, chapters, windows)


if __name__ == "__main__":
    main()
