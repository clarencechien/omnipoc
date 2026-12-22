"""Splice the middle of 03 into a copy of a checked Quest edit.

Reads the master, welcome MP4 and their sidecars. With --locked, copy
the approved chapter instead of re-encoding it. No new Blender job.
"""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from edit import FF, check_picture, frame_hashes, sound, subtitle_rows
from portable import chapter_list
from score import IDS, LENGTH, FPS
from spool import digest
from continuity import inspect

FIRST = 20
LAST = 72
TAG = "03"


def copy_range(base, start, count, dest):
    # Exclude the source chapter track when making intermediate picture-only files.
    subprocess.run(
        FF
        + [
            "-ss",
            f"{start/FPS:.3f}",
            "-i",
            str(base),
            "-map",
            "0:v:0",
            "-frames:v",
            str(count),
            "-map_chapters",
            "-1",
            "-map_metadata",
            "-1",
            "-c:v",
            "copy",
            "-video_track_timescale",
            "12800",
            str(dest),
        ],
        check=True,
    )
    check_picture(dest, count)


def check_insert(base, take, middle, offset):
    def luminance(path, first):
        pixels = subprocess.check_output(
            FF
            + [
                "-ss",
                f"{first/FPS:.4f}",
                "-i",
                str(path),
                "-map",
                "0:v:0",
                "-filter_threads",
                "1",
                "-vf",
                "scale=192:108:flags=area,format=gray",
                "-frames:v",
                str(LENGTH[TAG]),
                "-f",
                "rawvideo",
                "-",
            ]
        )
        return np.frombuffer(pixels, np.uint8).reshape(LENGTH[TAG], 192 * 108).astype(np.int16)

    expected = luminance(base, offset)
    expected[FIRST - 1 : LAST] = luminance(take, 0)[FIRST - 1 : LAST]
    difference = np.abs(expected - luminance(middle, 0)).mean(axis=1)
    if difference.max() > 3.0:
        raise ValueError(f"Check camera source at frame {1+int(difference.argmax())}")
    return round(float(difference.max()), 6)


def load(movie):
    meta = json.loads(movie.with_suffix(".json").read_bytes())
    if meta["sha256"] != digest(movie):
        raise ValueError("Source changed: " + movie.name)
    seq = meta["shots"]
    if seq != sorted(set(seq), key=IDS.index) or TAG not in seq:
        raise ValueError("Expected shot 03 once in an ordered edit")
    n = sum(LENGTH[k] for k in seq)
    if n != meta["frames"] or not meta["sources"] or (meta["master"] and seq != IDS):
        raise ValueError("Edit length")
    keys = check_picture(movie, n)
    offset = sum(LENGTH[k] for k in seq[: seq.index(TAG)])
    if offset not in keys or (offset + LENGTH[TAG] != n and offset + LENGTH[TAG] not in keys):
        raise ValueError("Requires keyframes at the chapter boundaries")
    return meta, offset


def sequence(base, take, path, offset):
    """Transcode only the 102-frame chapter, exactly once, at the original timing."""
    length = LENGTH[TAG]
    graph = (
        f"[0:v]trim=end_frame={FIRST-1},setpts=PTS-STARTPTS[a];"
        f"[1:v]trim=start_frame={FIRST-1}:end_frame={LAST},setpts=PTS-STARTPTS[b];"
        f"[0:v]trim=start_frame={LAST}:end_frame={length},setpts=PTS-STARTPTS[c];"
        f"[a][b][c]concat=n=3:v=1:a=0,setsar=1,settb=1/{FPS},setpts=N[v]"
    )
    args = FF + [
        "-ss",
        f"{offset / FPS:.3f}",
        "-i",
        str(base),
        "-threads",
        "2",
        "-i",
        str(take),
        "-filter_complex_threads",
        "1",
        "-filter_complex",
        graph,
        "-map",
        "[v]",
        "-map_chapters",
        "-1",
        "-an",
        "-r",
        str(FPS),
        "-fps_mode",
        "cfr",
        "-frames:v",
        str(length),
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "14",
        "-threads",
        "3",
        "-pix_fmt",
        "yuv420p",
        "-level:v",
        "3.1",
        "-color_range",
        "tv",
        "-colorspace",
        "bt709",
        "-color_trc",
        "bt709",
        "-color_primaries",
        "bt709",
        "-maxrate",
        "6300k",
        "-bufsize",
        "3800k",
        "-video_track_timescale",
        "12800",
        "-force_key_frames",
        ",".join(f"{i/FPS:.3f}" for i in (0, FIRST - 1, 48, LAST)),
        str(path),
    ]
    subprocess.run(args, check=True)
    check_picture(path, length)


def locked_chapter(path, base_sha, welcome_sha, music):
    """Require the approved inputs and the four camera views."""
    clip = json.loads(path.with_suffix(".json").read_bytes())
    if (
        clip["original"] != base_sha
        or clip["welcome"] != welcome_sha
        or clip["sha256"] != digest(path)
        or clip["frames"] != LENGTH[TAG]
        or clip["fps"] != FPS
        or clip["bytes"] != path.stat().st_size
        or clip["shots"] != [TAG]
        or clip["soundtrack"] != music
        or sound(path) != music
    ):
        raise ValueError("The chapter does not match these two sources")
    if not {0, FIRST - 1, 48, LAST}.issubset(check_picture(path, LENGTH[TAG])):
        raise ValueError("Missing a camera cut in the approved chapter")
    return clip


def splice(base, take, dest, *, locked=None):
    meta, offset = load(base)
    extra, _ = load(take)
    if extra["shots"] != [TAG] or extra.get("first_pony_frame") != 49 or extra.get("reference"):
        raise ValueError("Expected the standalone welcome cut")
    if dest.suffix != ".mp4" or dest.exists() or dest.with_suffix(".json").exists():
        raise ValueError("Choose a new .mp4 filename")
    dest.parent.mkdir(exist_ok=True, parents=True)
    n = meta["frames"]
    end = offset + LENGTH[TAG]
    clip = None
    if locked is not None:
        clip = locked_chapter(locked, meta["sha256"], extra["sha256"], extra["soundtrack"])
    with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
        work = Path(temp)
        middle = work / "welcome-in-context.mp4"
        if clip is None:
            sequence(base, take, middle, offset)
        else:
            copy_range(locked, 0, LENGTH[TAG], middle)
        luma_error = check_insert(base, take, middle, offset)
        lines = []
        for start, count, name in [
            (0, offset, "before.mp4"),
            (offset, LENGTH[TAG], middle.name),
            (end, n - end, "after.mp4"),
        ]:
            if not count:
                continue
            if name != middle.name:
                copy_range(base, start, count, work / name)
            lines.append(f"file {name}\nduration {count/FPS:.4f}\n")
        (work / "list.txt").write_text("".join(lines))
        out = work / "feature.mp4"
        subprocess.run(
            FF
            + [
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
                str(out),
            ],
            check=True,
            cwd=work,
        )
        keys = check_picture(out, n)
        chapters = chapter_list(out)
        if chapters != chapter_list(base) or not all(start in keys for _, start, _ in chapters):
            raise ValueError("Chapter boundaries")
        if sound(out) != meta["soundtrack"] or (
            meta["cues"] and subtitle_rows(out) != subtitle_rows(base)
        ):
            raise ValueError("Audio or subtitles changed")
        original = frame_hashes(base)
        decoded = frame_hashes(out)
        if decoded != original[:offset] + frame_hashes(middle) + original[end:]:
            raise ValueError("Changed frames outside the new edit")
        replaced = dict(
            shot=TAG, source=middle.name, frames=LENGTH[TAG], start=offset, sha256=digest(middle)
        )
        sources = [x for x in meta["sources"] if x["shot"] != TAG]
        sources.append(replaced)
        info = dict(
            meta,
            sources=sorted(sources, key=lambda x: x["start"]),
            bytes=out.stat().st_size,
            sha256=digest(out),
            alternate=dict(
                original=meta["sha256"],
                welcome=extra["sha256"],
                insert_frames_inclusive=[FIRST, LAST],
                max_frame_mean_luma_error_192x108=luma_error,
                untouched_chapter_frames=n - LENGTH[TAG],
            ),
        )
        if clip is not None:
            if info["sha256"] != clip["alternate"]:
                raise ValueError(
                    "Container bytes differ from the approved export. "
                    f"Use FFmpeg {clip['ffmpeg']} for exact reproduction "
                    "or omit --locked to make a new encode."
                )
            info["alternate"]["locked"] = clip["sha256"]
        side = out.with_suffix(".json")
        side.write_text(json.dumps(info, indent=2, ensure_ascii=False) + "\n")
        report = inspect(out)
        events = report["shots"][TAG]["events"]
        if any(row[1] == "hold" for row in events):
            raise ValueError("Check repeated frames")
        print("CHECKED", n, "frames", len(chapters), "chapters", meta["cues"], "cues", events)
        shutil.move(out, dest)
        shutil.move(side, dest.with_suffix(".json"))
    return info


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("movie", type=Path)
    p.add_argument("welcome", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--locked", type=Path, help="Use the approved in-context clip and check the final SHA-256")
    args = p.parse_args()
    splice(args.movie.resolve(), args.welcome.resolve(), args.dest.resolve(),
           locked=args.locked.resolve() if args.locked else None)
