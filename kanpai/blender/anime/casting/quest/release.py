"""Verify a download against the edit and print the per-shot production sheet.

Needs Python 3.11+, ffmpeg and ffprobe. No Blender, cloud credentials or
original frame cache. The sidecars and timeline can come from a checkout
with Git LFS smudging disabled.
"""

import argparse
import csv
from decimal import Decimal
import json
from pathlib import Path
import subprocess

from edit import FF, WORDS, check_picture, probe, sound, subtitle_rows
from portable import chapter_list
from score import IDS, NAMES, LENGTH, BOUNDS, CASTING, FPS, TOTAL
from spool import digest

STEM = "kanpai-quest-3d"


def read(path):
    return json.loads(path.read_bytes())


def file_check(path, meta):
    with path.open("rb") as f:
        if f.read(80).startswith(b"version https://git-lfs.github.com/spec/"):
            raise ValueError(
                f"{path.name} is a Git LFS pointer. Download the raw file or run git lfs pull."
            )
    if path.stat().st_size != meta["bytes"] or digest(path) != meta["sha256"]:
        raise ValueError(f"Size or SHA-256 mismatch in {path.name}")


def movie(path, meta, original, lyrics):
    """Check audio packets, seek points, video timestamps and full decoding."""
    file_check(path, meta)
    shots = original["shots"]
    n = original["frames"]
    if meta["frames"] != n or meta["soundtrack"] != original["soundtrack"]:
        raise ValueError("Duration or audio fingerprint differs from the master")
    keys = check_picture(path, n)
    chapters = chapter_list(path)
    pos = 0
    for k, chapter in zip(shots, chapters, strict=True):
        title = k + " " + NAMES[IDS.index(k)]
        if pos not in keys or chapter != (title, pos, pos + LENGTH[k]):
            raise ValueError(f"Incorrect chapter or keyframe at {k}")
        pos += LENGTH[k]
    if pos != n:
        raise ValueError("Incomplete chapters")
    (track,) = [s for s in probe(path) if s["codec_type"] == "audio"]
    if (
        track["codec_name"] != "aac"
        or float(track["start_time"]) != 0
        or abs(float(track["duration"]) - n / FPS) > 0.002
        or sound(path) != original["soundtrack"]
    ):
        raise ValueError("Music changed")
    if meta["cues"] != len(lyrics) or subtitle_rows(path) != lyrics:
        raise ValueError("Lyric count, timing or text changed")
    # Detect a malformed stream even when its header and timestamps look fine.
    subprocess.run(
        FF + ["-i", str(path), "-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-"], check=True
    )
    print(
        path.name,
        meta["bytes"],
        "bytes,",
        n,
        "frames,",
        len(shots),
        "chapters,",
        len(lyrics),
        "cues",
    )


def timecode(frame):
    seconds, ff = divmod(frame, FPS)
    minutes, ss = divmod(seconds, 60)
    hh, mm = divmod(minutes, 60)
    return f"{hh:02}:{mm:02}:{ss:02}:{ff:02}"


def rows(original, checks, costs):
    """Attribute every job, including superseded and interrupted jobs, once."""
    price = {k: Decimal("0") for k in IDS}
    submitted = set()
    for job in costs["batches"]:
        if not job["closed"] or job["posted_usd"] is None:
            raise ValueError("Unsettled render job")
        submitted.add(job["shot"])
        price[job["shot"]] += Decimal(job["posted_usd"])
    if sum(price.values()) != Decimal(costs["posted_usd"]):
        raise ValueError("Unreconciled spending")
    if not checks["decode_check"] or checks["summary"]["count"] != TOTAL:
        raise ValueError("Missing deep inspection")
    sources = iter(original["sources"])
    for k, title, shot in zip(IDS, NAMES, checks["shots"], strict=True):
        start, end = BOUNDS[k]
        if shot["shot"] != k or shot["accepted"] != end - start:
            raise ValueError(f"Incomplete review of {k}")
        device = shot["device"]
        parts = shot["parts"] if k not in CASTING else [{"id": k}]
        pos = start
        for part in parts:
            item = next(sources, None)
            if (
                not item
                or item["shot"] != k
                or item["source"] != part["id"] + ".mp4"
                or item["start"] != pos
                or item["frames"] < 1
                or (k not in CASTING and item["sha256"] != part["sha256"])
            ):
                raise ValueError(f"Source mismatch at {part['id']}")
            pos += item["frames"]
        if pos != end or (k in CASTING) != (device == "casting"):
            raise ValueError(f"Wrong length or source in {k}")
        # A CPU replacement can supersede a paid GPU batch. Its cost still
        # belongs to that shot even if the final pixels came from the CPU.
        if "gpu" in device and k not in submitted:
            raise ValueError(f"Check worker assignment for {k}")
        yield [
            k,
            title,
            timecode(start),
            timecode(end),
            start,
            end - start,
            f"{(end-start)/FPS:.2f}",
            device,
            "/".join(map(str, shot.get("samples", []))),
            "/".join(
                f"{dev} {v:.3f}" for dev, v in sorted(shot.get("seconds_per_frame", {}).items())
            ),
            format(price[k], "f") if k in submitted else "",
        ]
    if next(sources, None) is not None:
        raise ValueError("Surplus video parts")


def table(folder, original, target):
    data = list(rows(original, read(folder / "checks.json"), read(folder / "costs.json")))
    if target.suffix.lower() != ".csv":
        raise ValueError("Use a new CSV path")
    with target.open("x", encoding="utf-8-sig", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            [
                "鏡號",
                "鏡名",
                "入點",
                "出點（不含）",
                "起始格（從 0 起）",
                "格數",
                "片長（秒）",
                "來源",
                "每格取樣數",
                "成片平均每格秒數（按設備）",
                "本輪 Modal 美元（含補算）",
            ]
        )
        out.writerows(data)
    print(target.name, len(data), "shots")


def verify(folder, small_only, target):
    original = read(folder / (STEM + ".json"))
    small = read(folder / (STEM + "-small.json"))
    lyrics = subtitle_rows(WORDS)
    if (
        not original["master"]
        or original["shots"] != IDS
        or original["frames"] != TOTAL
        or original["cues"] != len(lyrics)
        or small["source_sha256"] != original["sha256"]
        or small["bytes"] >= 50_000_000
    ):
        raise ValueError("Wrong release metadata")
    if not small_only:
        movie(folder / (STEM + ".mp4"), original, original, lyrics)
    movie(folder / (STEM + "-small.mp4"), small, original, lyrics)
    if target:
        table(folder, original, target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=Path(__file__).resolve().parent)
    parser.add_argument("--small-only", action="store_true", help="Skip the large MP4")
    parser.add_argument(
        "--table", type=Path, help="Write a new CSV using checks.json and costs.json"
    )
    opt = parser.parse_args()
    verify(opt.folder.resolve(), opt.small_only, opt.table)
