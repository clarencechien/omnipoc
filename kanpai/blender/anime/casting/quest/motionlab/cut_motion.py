"""Reassemble checked takes. No edits to the original music video."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
Q = HERE.parent
sys.path[:0] = [str(Q), str(Q / "lab")]
from edit import FF, check_picture, frame_hashes, sound, subtitle_rows
from portable import chapter_list
from recut import copy_range
from score import BOUNDS, LENGTH, FPS, TOTAL, IDS
from spool import digest, encode_png, video_check

SPP = {"23": 18, "27": 19, "30a": 20}
BASE = Q / "kanpai-quest-3d.mp4"
COLOUR = [
    "-colorspace",
    "bt709",
    "-color_trc",
    "bt709",
    "-color_primaries",
    "bt709",
    "-color_range",
    "tv",
]


def run(args, cwd=None):
    subprocess.run(FF + args, cwd=cwd, check=True)


def note(path, **fields):
    data = dict(fields, sha256=digest(path), bytes=path.stat().st_size)
    path.with_suffix(".json").write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


def clips(work, shots):
    result = {}
    for shot in shots:
        samples = SPP[shot]
        target = work / f"insert-{shot}.mp4"
        if target.exists():
            meta = json.loads(target.with_suffix(".json").read_text())
            if (
                len(meta["frames"]) != LENGTH[shot]
                or digest(target) != meta["sha256"]
                or any(
                    digest(work / "frames" / shot / f"{i:04d}.png") != f["sha256"]
                    for i, f in enumerate(meta["frames"], 1)
                )
            ):
                raise ValueError(f"Stale encode, move {target} aside")
        else:
            meta = encode_png(work, shot, 1, LENGTH[shot], samples, "cpu", target)
            target.with_suffix(".json").write_text(json.dumps(meta, indent=2) + "\n")
        video_check(target, LENGTH[shot])
        result[shot] = target
    return result


def music(shots, stream=1):
    """Keep the recording continuous across adjacent picture cuts."""
    runs = []
    for shot in shots:
        start, after = BOUNDS[shot]
        if runs and runs[-1][1] == start:
            runs[-1] = (runs[-1][0], after)
        else:
            runs.append((start, after))
    if not runs:
        raise ValueError("Nothing to excerpt")
    n = len(runs)
    taps = "".join(f"[t{i}]" for i in range(n))
    graph = [f"[{stream}:a]asplit={n}{taps}"]
    for i, (start, after) in enumerate(runs):
        fi = 0.025 if i == 0 else 0.075
        fo = 0.160 if i == n - 1 else 0.10
        fade = (after - start) / FPS - fo
        graph.append(
            f"[t{i}]atrim=start={start/FPS:.4f}:end={after/FPS:.4f},asetpts=PTS-STARTPTS,"
            f"afade=t=in:d={fi:.4f},afade=t=out:st={fade:.4f}:d={fo:.4f}[a{i}]"
        )
    graph.append("".join(f"[a{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1[song]")
    return ";".join(graph)


def lyrics_for_edit(shots, rows):
    """Intersect the Japanese/Chinese score with half-open shot ranges."""
    from burn_lyrics import timecode

    def timestamp(cs):
        return f"{cs//360000:02}:{cs//6000%60:02}:{cs//100%60:02},{(cs%100)*10:03}"

    result = []
    offset = 0
    for shot in shots:
        first, after = (i * 100 // FPS for i in BOUNDS[shot])
        for stamp, jp, tw in rows:
            start, end = map(timecode, stamp.split(" --> "))
            a, b = max(first, start), min(after, end)
            if a < b:
                bounds = timestamp(offset + a - first) + " --> " + timestamp(offset + b - first)
                result.append((bounds, jp, tw))
        offset += after - first
    return result


def inspect(path, width, height, frames, audio=True):
    """Check a standalone clip. Master chapters belong only in the full cut."""
    data = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-show_chapters", "-of", "json", str(path)]
        )
    )
    expected = ["audio", "video"] if audio else ["video"]
    if data.get("chapters") or sorted(s["codec_type"] for s in data["streams"]) != expected:
        raise ValueError(f"Unexpected chapters or tracks in {path}")
    streams = {s["codec_type"]: s for s in data["streams"]}
    v = streams["video"]
    if (v["width"], v["height"], int(v["nb_frames"]), v["pix_fmt"], v["avg_frame_rate"]) != (
        width,
        height,
        frames,
        "yuv420p",
        "25/1",
    ):
        raise ValueError(f"Unexpected picture for {path}")
    if audio and (
        streams["audio"]["codec_name"] != "aac"
        or abs(float(streams["audio"]["duration"]) - frames / FPS) > 0.024
    ):
        raise ValueError(f"Unexpected audio for {path}")
    run(["-i", str(path), "-map", "0:v", "-map", "0:a?", "-f", "null", "-"])


def feature(base, inserts, dest):
    """Preserve every decoded frame outside the requested replacement chapters."""
    meta = json.loads(base.with_suffix(".json").read_text())
    if digest(base) != meta["sha256"] or meta["shots"] != IDS:
        raise ValueError("Expected the unmodified 36-shot master")
    keys = check_picture(base, TOTAL)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        wd = Path(tmp)
        parts = []
        end = 0
        expected = frame_hashes(base)
        for shot, path in inserts.items():
            start, after = BOUNDS[shot]
            if start not in keys or after not in keys:
                raise ValueError("Cut must coincide with a keyframe")
            src = wd / f"before-{shot}.mp4"
            copy_range(base, end, start - end, src)
            parts.append((src, start - end))
            target = wd / f"take-{shot}.mp4"
            shutil.copyfile(path, target)
            parts.append((target, after - start))
            end = after
            expected[start:after] = frame_hashes(path)
        src = wd / "end.mp4"
        copy_range(base, end, TOTAL - end, src)
        parts.append((src, TOTAL - end))
        (wd / "list.txt").write_text(
            "".join(f"file {part.name}\nduration {frames/FPS:.4f}\n" for part, frames in parts)
        )
        target = wd / "feature.mp4"
        run(
            [
                "-f",
                "concat",
                "-i",
                "list.txt",
                "-i",
                str(base),
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-map",
                "1:s:0?",
                "-map_chapters",
                "1",
                "-map_metadata",
                "1",
                "-c",
                "copy",
                "-video_track_timescale",
                "12800",
                "-movflags",
                "+faststart",
                str(target),
            ],
            cwd=wd,
        )
        encoded = check_picture(target, TOTAL)
        chapters = chapter_list(target)
        if chapters != chapter_list(base) or not all(start in encoded for _, start, _ in chapters):
            raise ValueError("Chapter mismatch")
        if sound(target) != meta["soundtrack"] or subtitle_rows(target) != subtitle_rows(base):
            raise ValueError("Audio or lyrics mismatch")
        if expected != frame_hashes(target):
            raise ValueError("The decoded frames differ from the intended edit")
        target.replace(dest)
    note(
        dest,
        frames=TOTAL,
        source=meta["sha256"],
        soundtrack=meta["soundtrack"],
        shots=IDS,
        replaced={k: digest(v) for k, v in inserts.items()},
        unmodified_frames=TOTAL - sum(LENGTH[k] for k in inserts),
        checks=["decoded frames", "chapters", "lyrics", "audio"],
    )


def excerpt(base, inserts, dest):
    paths = [str(p) for p in inserts.values()]
    # Each take is already an independently decodable H.264 stream.
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        wd = Path(tmp)
        for i, src in enumerate(paths):
            shutil.copyfile(src, wd / f"take{i}.mp4")
        (wd / "list.txt").write_text(
            "".join(
                f"file take{i}.mp4\nduration {LENGTH[k]/FPS:.4f}\n" for i, k in enumerate(inserts)
            )
        )
        run(
            [
                "-f",
                "concat",
                "-i",
                "list.txt",
                "-i",
                str(base),
                "-filter_complex",
                music(inserts),
                "-map",
                "0:v:0",
                "-map",
                "[song]",
                "-map_chapters",
                "-1",
                "-map_metadata",
                "-1",
                "-c:v",
                "copy",
                "-video_track_timescale",
                "12800",
                "-c:a",
                "aac",
                "-b:a",
                "224k",
                "-movflags",
                "+faststart",
                str(dest),
            ],
            cwd=wd,
        )
    n = sum(LENGTH[k] for k in inserts)
    inspect(dest, 1280, 720, n)
    if frame_hashes(dest) != sum((frame_hashes(p) for p in inserts.values()), []):
        raise ValueError("Excerpt picture changed")
    note(dest, frames=n, takes=list(inserts), audio="matching excerpts with short fades")


def excerpt_burned(base, inserts, dest):
    from burn_lyrics import require_fonts, typeset

    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        wd = Path(tmp)
        clean = wd / "clean.mp4"
        excerpt(base, inserts, clean)
        rows = lyrics_for_edit(inserts, subtitle_rows(base))
        require_fonts(rows)
        ass, windows = typeset(rows)
        (wd / "lyrics.ass").write_text(ass, encoding="utf-8")
        run(
            [
                "-i",
                str(clean),
                "-map",
                "0:v:0",
                "-map",
                "0:a:0",
                "-filter_threads",
                "1",
                "-vf",
                "ass=lyrics.ass",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-threads",
                "3",
                "-crf",
                "15",
                "-preset",
                "medium",
                "-profile:v",
                "high",
                "-level:v",
                "3.1",
                *COLOUR,
                "-c:a",
                "copy",
                "-movflags",
                "+faststart",
                str(dest),
            ],
            cwd=wd,
        )
        frames = sum(LENGTH[k] for k in inserts)
        inspect(dest, 1280, 720, frames)
        if sound(clean) != sound(dest):
            raise ValueError("Burning the excerpt changed the audio")
        note(
            dest,
            frames=frames,
            takes=list(inserts),
            source_frames={k: BOUNDS[k] for k in inserts},
            lyrics="ja, zh-Hant",
            windows=windows,
            audio="matching excerpts with short fades",
        )


def text(string, x, y, size, color):
    return (
        f"drawtext=fontfile=/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc:"
        f"text='{string}':fontsize={size}:fontcolor={color}:x={x}:y={y}"
    )


def replay(start, stop, factor, *, slow_filter="", after=""):
    """Append a slow replay and keep a 25 Hz clock even after concat."""
    if not (0 <= start < stop and isinstance(factor, int) and factor > 1):
        raise ValueError("Invalid study interval")
    return (
        "split=2[fast][part];"
        f"[part]trim=start_frame={start}:end_frame={stop},setpts={factor}*(PTS-STARTPTS),fps=25"
        f"{slow_filter}[slow];"
        f"[fast][slow]concat=n=2:v=1:a=0,settb=1/25,setpts=N{after}[out]"
    )


def body(work, dest, pair=False):
    groups = [
        ("old", "01    原版", "0xc6d8e1"),
        ("control", "02    收步與接觸校正", "0xe7c48d"),
        ("new", "03    加入 MotionBricks", "0x83eadc"),
    ]
    if pair:
        groups = [groups[0], ("new", "02    收步、IK 與 MotionBricks", "0x83eadc")]
    width = 640 * len(groups)
    args = []
    graph = []
    for i, (key, label, color) in enumerate(groups):
        folder = work / key
        for index in range(1, 117):
            if not (folder / f"{index:04d}.png").is_file():
                raise ValueError(f"Missing {key} take, frame {index}")
        args.extend(
            [
                "-threads",
                "1",
                "-framerate",
                "25",
                "-start_number",
                "1",
                "-i",
                str(folder / "%04d.png"),
            ]
        )
        graph.append(
            f"[{i}:v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,"
            "pad=640:800:0:80:color=0x101e28," + text(label, 32, 25, 26, color) + f"[v{i}];"
        )
    graph.append("".join(f"[v{i}]" for i in range(len(groups))) + f"hstack={len(groups)},")
    for edge in range(640, width, 640):
        graph.append(f"drawbox={edge}:0:2:800:color=0x101e28:t=fill,")
    graph.append(replay(50, 116, 2, slow_filter="," + text("0.5×", width - 116, 30, 23, "white")))
    run(
        args
        + [
            "-filter_complex_threads",
            "2",
            "-filter_complex",
            "".join(graph),
            "-map",
            "[out]",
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
        ]
    )
    inspect(dest, width, 800, 248, audio=False)
    note(
        dest,
        frames=248,
        takes=[k for k, _, _ in groups],
        slow_motion="last 66 frames repeated at half speed",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("mode", choices=("body", "pair", "excerpt", "feature", "lyrics"))
    p.add_argument("output", type=Path)
    p.add_argument("--base", type=Path, default=BASE)
    p.add_argument("--shots", nargs="+", choices=list(SPP), default=list(SPP))
    a = p.parse_args()
    dest = a.output.resolve()
    if dest.exists() or dest.with_suffix(".json").exists():
        raise FileExistsError(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if a.mode in ("body", "pair"):
        body(a.work, dest, pair=a.mode == "pair")
    else:
        if a.shots != [k for k in SPP if k in a.shots]:
            raise ValueError("Shots must follow screen order, without repeats")
        result = clips(a.work, a.shots)
        {"excerpt": excerpt, "feature": feature, "lyrics": excerpt_burned}[a.mode](
            a.base.resolve(), result, dest
        )
