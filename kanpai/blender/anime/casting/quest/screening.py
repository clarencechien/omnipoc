"""Make a local storyboard reader for the film or a consecutive preview from 01.

The page holds the illustrated boards and captions. Keep the adjacent movie
separate so users can replace the viewing copy with a higher-bitrate master.
"""

import argparse
import base64
import json
from pathlib import Path
import re
import subprocess
import tempfile
from zipfile import ZipFile, ZIP_STORED, ZIP_DEFLATED

from compare import FRAMES
from edit import FF, check_picture, sound, subtitle_rows
from portable import chapter_list
from score import BOUNDS, FPS, HERE, IDS, MV, NAMES
from spool import digest


def milliseconds(stamp):
    h, m, s, ms = map(int, re.split("[:,]", stamp))
    return ((h * 60 + m) * 60 + s) * 1000 + ms


def track(movie):
    meta = json.loads(movie.with_suffix(".json").read_bytes())
    if not re.fullmatch(r"[a-zA-Z0-9_.-]+\.mp4", movie.name):
        raise ValueError("Use a simple ASCII MP4 file name")
    if meta["sha256"] != digest(movie) or meta["soundtrack"] != sound(movie):
        raise ValueError("Changed movie or soundtrack")
    keys = check_picture(movie, meta["frames"])
    chapters = chapter_list(movie)
    count = len(chapters)
    if (
        not 0 < count <= len(IDS)
        or meta.get("chapters", count) != count
        or meta.get("shots", IDS[:count]) != IDS[:count]
        or meta["frames"] != BOUNDS[IDS[count - 1]][1]
    ):
        raise ValueError("Expected a continuous edit from shot 01")
    shots = []
    for i, (name, first, end) in enumerate(chapters):
        k = IDS[i]
        if (
            first not in keys
            or name != k + " " + NAMES[i]
            or (first, end) != BOUNDS[k]
            or not 1 <= FRAMES[k] <= end - first
        ):
            raise ValueError("Changed timing in " + k)
        shots.append(dict(id=k, name=NAMES[i], start=first, end=end, pick=first + FRAMES[k] - 1))
    captions = []
    if meta["cues"]:
        for timing, *lines in subtitle_rows(movie):
            start, end = map(milliseconds, timing.split(" --> "))
            captions.append([start, end, *lines])
    if len(captions) != meta["cues"]:
        raise ValueError("Subtitle count differs")
    return dict(movie=movie.name, fps=FPS, frames=meta["frames"], shots=shots, lyrics=captions)


def board(k):
    path = MV.parent / "frames" / (k + ".png")
    with path.open("rb") as f:
        if f.read(8) != b"\x89PNG\r\n\x1a\n":
            raise ValueError(f"Load the full PNG with git lfs pull: {path}")
    out = subprocess.check_output(
        FF
        + [
            "-i", str(path), "-filter_threads", "1",
            "-vf", "scale=640:360:flags=lanczos", "-frames:v", "1",
            "-threads", "1", "-c:v", "libwebp", "-quality", "72", "-f", "webp", "-",
        ]
    )
    if out[8:12] != b"WEBP":
        raise ValueError("WebP encoder failed")
    return "data:image/webp;base64," + base64.b64encode(out).decode("ascii")


def page(data):
    template = (HERE / "screening.template").read_text(encoding="utf-8")
    # Embed only inert JSON. In particular, a caption must never close the tag.
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    if template.count("@@DATA@@") != 1:
        raise ValueError("Missing screening data slot")
    return template.replace("@@DATA@@", payload)


def build(movie, dest, archive=None):
    if dest.suffix != ".html" or dest.exists():
        raise ValueError("Choose a new .html target")
    if archive and (archive.suffix != ".zip" or archive.exists()):
        raise ValueError("Choose a new .zip target")
    data = track(movie)
    for shot in data["shots"]:
        shot["image"] = board(shot["id"])
    result = page(data).encode("utf-8")
    dest.parent.mkdir(exist_ok=True, parents=True)
    if archive:
        archive.parent.mkdir(exist_ok=True, parents=True)
        with tempfile.TemporaryDirectory(dir=archive.parent) as tmp:
            bundle = Path(tmp) / "local.zip"
            with ZipFile(bundle, "x") as z:
                z.writestr(dest.name, result, compress_type=ZIP_DEFLATED)
                z.write(movie, movie.name, compress_type=ZIP_STORED)
            with ZipFile(bundle) as z:
                if z.testzip() or z.namelist() != [dest.name, movie.name]:
                    raise IOError("Incomplete archive")
            bundle.replace(archive)
        print(archive.name, archive.stat().st_size, "bytes")
    with dest.open("xb") as f:
        f.write(result)
    print(dest.name, len(data["shots"]), "shots,", len(data["lyrics"]), "cues")


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("movie", type=Path)
    args.add_argument("dest", type=Path)
    args.add_argument("--archive", type=Path, help="Include page and movie in one local ZIP")
    opt = args.parse_args()
    build(opt.movie, opt.dest, opt.archive)
