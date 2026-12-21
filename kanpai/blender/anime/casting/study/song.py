"""Replace four sections of the animatic without re-encoding video or audio.

Both sources have IDRs at every required cut. Work in exact 25 Hz ticks,
keep the original AAC packets and include a switchable bilingual track.
Verify every decoded frame against its own source before publishing.
"""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
CAST = HERE.parent
sys.path.insert(0, str(CAST))
from timeline import BOUNDS, FPS, TOTAL
from deliver import digest, sound, probe
from verify import frame_hashes

MV = HERE.parents[3] / "results/gpt-image/mv"
SOURCE = MV / "kanpai-quest-mv-720p.mp4"
LYRICS = MV / "kanpai-lyrics.srt"
LENGTH = 4940
CHAPTERS = (
    "週五下班",
    "3D | 居酒屋碰杯",
    "末班車",
    "3D | 辦公室",
    "敬所有人",
    "3D | 六人舉杯",
    "明年見",
    "3D | 雪夜河岸",
    "尾聲",
)
FF = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-xerror", "-nostdin", "-n"]


def edit_list(source, movie):
    position = cursor = 0
    for shot, (start, end) in BOUNDS.items():
        if position >= start or start >= end:
            raise ValueError(f"Invalid range for {shot}")
        yield source, position, start - position, position
        yield movie, cursor, end - start, start
        cursor += end - start
        position = end
    if cursor != TOTAL or position >= LENGTH:
        raise ValueError("Edit does not cover the supplied movie")
    yield source, position, LENGTH - position, position


def check_picture(path, count):
    v = probe(path)[0]
    if (
        v["codec_name"] != "h264"
        or v["pix_fmt"] != "yuv420p"
        or v["width"] != 1280
        or v["height"] != 720
        or int(v["nb_frames"]) != count
        or float(v["start_time"]) != 0
        or v["avg_frame_rate"] != f"{FPS}/1"
        or abs(float(v["duration"]) - count / FPS) > 0.00001
    ):
        raise ValueError(f"Incorrect picture geometry, duration or encoding for {path}")
    result = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "packet=pts_time,dts_time,flags",
            "-of",
            "json",
            str(path),
        ]
    )
    packets = json.loads(result)["packets"]
    pts = [float(p["pts_time"]) * FPS for p in packets]
    dts = [float(p["dts_time"]) * FPS for p in packets]
    if (
        len(pts) != count
        or any(abs(t - i) > 0.001 for i, t in enumerate(sorted(pts)))
        or any(abs(t - i + 2) > 0.001 for i, t in enumerate(dts))
    ):
        raise ValueError(f"Missing or irregular timestamps in {path}")
    return {round(t) for t, p in zip(pts, packets) if "K" in p["flags"]}


def copy_range(src, frame, length, path):
    subprocess.run(
        FF
        + [
            "-ss",
            f"{frame / FPS:.3f}",
            "-i",
            str(src),
            "-map",
            "0:v:0",
            "-frames:v",
            str(length),
            "-map_metadata",
            "-1",
            "-an",
            "-c:v",
            "copy",
            "-video_track_timescale",
            "12800",
            str(path),
        ],
        check=True,
    )
    check_picture(path, length)


def assemble(root, edits, source, lyrics):
    files = []
    meta = [";FFMETADATA1", "title=乾杯クエスト | Kanpai Quest"]
    for i, (src, start, count, pos) in enumerate(edits):
        title = CHAPTERS[i]
        segment = root / f"segment{i}.mp4"
        copy_range(src, start, count, segment)
        meta += ["[CHAPTER]", f"TIMEBASE=1/{FPS}", f"START={pos}", f"END={pos+count}", f"title={title}"]
        files.append(f"file {segment.name}\nduration {count / FPS:.3f}\n")
    (root / "parts.txt").write_text("".join(files))
    (root / "chapters.txt").write_text("\n".join(meta) + "\n", encoding="utf-8")
    out = root / "print.mp4"
    subprocess.run(
        FF
        + [
            "-f",
            "concat",
            "-i",
            "parts.txt",
            "-i",
            str(source),
            "-i",
            str(lyrics),
            "-f",
            "ffmetadata",
            "-i",
            "chapters.txt",
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-map",
            "2:s:0",
            "-map_metadata",
            "3",
            "-map_chapters",
            "3",
            "-c:v",
            "copy",
            "-c:a",
            "copy",
            "-c:s",
            "mov_text",
            "-metadata:s:s:0",
            "language=jpn",
            "-metadata:s:s:0",
            "handler_name=日本語 · 繁體中文",
            "-disposition:s:0",
            "default",
            "-movflags",
            "+faststart",
            "-video_track_timescale",
            "12800",
            out.name,
        ],
        cwd=root,
        check=True,
    )
    return out


def subtitle_rows(path):
    # SubRip exported by FFmpeg uses a final empty line after each cue.
    raw = subprocess.check_output(
        FF + ["-i", str(path), "-map", "0:s:0", "-f", "srt", "-"], text=True
    ).strip()
    return [row.splitlines()[1:] for row in raw.split("\n\n")]


def validate(out, movie, source, lyrics, edits):
    keys = check_picture(out, LENGTH)
    if not {pos for src, start, count, pos in edits} <= keys:
        raise RuntimeError("Missing keyframe at chapter boundary")
    chapters = json.loads(
        subprocess.check_output(
            ["ffprobe", "-loglevel", "error", "-show_chapters", "-of", "json", str(out)]
        )
    )["chapters"]
    if len(chapters) != len(edits):
        raise RuntimeError("Missing chapter")
    for row, (src, start, count, pos), title in zip(chapters, edits, CHAPTERS):
        if (
            row["tags"]["title"] != title
            or abs(float(row["start_time"]) * FPS - pos) > 0.001
            or abs(float(row["end_time"]) * FPS - pos - count) > 0.001
        ):
            raise RuntimeError(f"Incorrect time or title for {title}")
    track = probe(out)[1]
    if (
        track["codec_name"] != "aac"
        or float(track["start_time"]) != 0
        or float(track["duration"]) != LENGTH / FPS
    ):
        raise RuntimeError("Audio timing changed")
    original_audio = sound(source)
    if sound(out) != original_audio:
        raise RuntimeError("Soundtrack was changed")
    subs = subtitle_rows(lyrics)
    if not subs or subtitle_rows(out) != subs:
        raise RuntimeError("Subtitle timing or text was changed")
    print("Verifying every decoded frame...", flush=True)
    frames = {source: frame_hashes(source), movie: frame_hashes(movie)}
    actual = frame_hashes(out)
    if len(actual) != LENGTH or len(frames[movie]) != TOTAL or len(frames[source]) != LENGTH:
        raise RuntimeError("Unexpected decoded length")
    for src, start, count, pos in edits:
        for off in range(count):
            if actual[pos + off] != frames[src][start + off]:
                raise RuntimeError(f"Frame {pos+off} did not match {src.name} frame {start+off}")
    return dict(
        sha256=digest(out),
        soundtrack=original_audio,
        durations=[x[2] for x in edits],
        animatic=LENGTH - TOTAL,
        cycles=TOTAL,
        frames=len(actual),
        seconds=LENGTH / FPS,
        chapters=len(chapters),
        cues=len(subs),
        bytes=out.stat().st_size,
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dest", type=Path)
    p.add_argument("--movie", type=Path, default=CAST / "four.mp4")
    p.add_argument("--source", type=Path, default=SOURCE)
    p.add_argument("--lyrics", type=Path, default=LYRICS)
    p.add_argument("--check-only", action="store_true")
    args = p.parse_args()
    dest = args.dest.resolve()
    if dest.suffix.lower() != ".mp4" or (not args.check_only and dest.exists()):
        p.error("Choose a new MP4 destination")
    movie, source, lyrics = [p.resolve(strict=True) for p in (args.movie, args.source, args.lyrics)]
    keys = {source: check_picture(source, LENGTH), movie: check_picture(movie, TOTAL)}
    edits = list(edit_list(source, movie))
    for src, start, count, pos in edits:
        if start not in keys[src]:
            raise RuntimeError(f"Need an IDR in {src.name} at {start}")
    with tempfile.TemporaryDirectory(prefix="song-") as work:
        out = dest if args.check_only else assemble(Path(work), edits, source, lyrics)
        report = validate(out, movie, source, lyrics, edits)
        if not args.check_only:
            dest.parent.mkdir(parents=True, exist_ok=True)
            with out.open("rb") as fp, dest.open("xb") as target:
                shutil.copyfileobj(fp, target)
            if digest(dest) != report["sha256"]:
                raise RuntimeError("Disk copy failed")
        print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
