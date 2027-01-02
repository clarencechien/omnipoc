"""Build a self-contained review desk from the two *finished* bilingual cuts.

The stills are native-size WebP previews. They contain no music. An optional
file input opens the user's local MP4 only after checking its exact SHA-256.
An optional clean comparison enables action loops for individual actors.
Run sweep_coverage --strict before publishing the review.
"""

from pathlib import Path
import argparse
import base64
import json
import subprocess
import tempfile

from score import BOUNDS, IDS, NAMES, TOTAL, LENGTH, FPS
from sweep_compare import BEFORE, AFTER, CAST, crop, reframe
from sweep_coverage import PRIOR, ESTABLISHING
from sweep_edit import BASE, SOURCE, digest

HOME = Path(__file__).resolve().parent
TEMPLATE = HOME / "sweep_screen.html.in"
# Select moments with readable wrist angles. The six people share the
# same still in the jump. Keeping it once also avoids pose drift.
MOMENTS = {
    "02": [126],
    "03": [19, 41, 51, 38, 87],
    "05": [5],
    "07": [51],
    "08": [1],
    "09": [48],
    "10": [8, 19, 82, 152, 183],
    "11": [30, 59, 105, 96],
    "12": [89],
    "13": [86],
    "15": [30, 64],
    "16": [41],
    "17": [56, 97],
    "19": [46],
    "20": [44, 63, 78, 95, 99, 105],
    "21": [56] * 6 + [124],
    "26": [24, 24, 67, 207],
    "24": [93],
    "25": [62, 107],
    "28a": [17, 17, 87],
    "28b": [69],
    "30b": [32],
}
KEEP = {
    "01": ("黃昏橫丁", "街景開場。注意暖簾的高度，下一鏡會從門外切到背後。"),
    "14": ("雪落橫丁", "這一段外景與前版相同，從室內換到街上的雪。"),
    "23": ("河堤步態", "留意提包向後擺的時候，哪一隻腳還留在地面。"),
    "28d": ("座位碰杯", "看手臂抬起時的肩線，與第 11 和 28a 鏡的碰杯比較。"),
    "29b": ("雪夜店門", "門外的雪與暖光，銜接結帳和走出店門。"),
    "30a": ("離店步態", "看兩人並肩走時的腳跟著地、後腳離地和肩距。"),
    "30c": ("最後的橫丁", "空街收尾，沿用上一版的雪夜畫面。"),
}
WALK = {"02", "06", "17", "18", "20", "21", "22", "23", "30a", "30b"}


def chapters():
    import sweep_peaks, sweep_marks

    rig = sweep_peaks.load()
    feet = sweep_marks.read()
    changes = {s: [] for s in IDS}
    for k, lo, hi, x, y, size, title, hint in BEFORE + CAST + AFTER:
        if k in KEEP or not 1 <= lo <= hi <= LENGTH[k]:
            raise ValueError(("Unexpected cut", k))
        tick = MOMENTS[k][len(changes[k])] if k in MOMENTS else (lo + hi) // 2
        if not lo <= tick <= hi:
            raise ValueError((k, title, tick))
        changes[k].append(
            dict(title=title, hint=hint, tick=tick, x=x, y=y, size=size, lo=lo, hi=hi)
        )
    if set(KEEP) != set(PRIOR) | ESTABLISHING or any(
        len(changes[k]) != len(v) for k, v in MOMENTS.items()
    ):
        raise ValueError("Update chapter choices for this version")
    out = []
    for k, name in zip(IDS, NAMES, strict=True):
        first, end = BOUNDS[k]
        if k in KEEP:
            title, hint = KEEP[k]
            changes[k].append(
                dict(
                    title=title,
                    hint=hint,
                    tick=(LENGTH[k] + 1) // 2,
                    x=640,
                    y=360,
                    size=144,
                    lo=1,
                    hi=LENGTH[k],
                )
            )
        if not changes[k]:
            raise ValueError((k, "Missing review"))
        out.append(
            dict(
                k=k,
                name=name,
                start=first,
                n=end - first,
                new=k not in KEEP,
                walk=k in WALK,
                points=changes[k],
                marks=sweep_marks.positions(k, changes[k], feet) if k not in KEEP else [],
                arms=sweep_peaks.arms(k, rig[k], end - first) if k not in KEEP else [],
            )
        )
    return out


def capture(movie, indices, work, quality):
    """One forward decode. Use decoded frame numbers, not rounded seeks."""
    work.mkdir()
    frames = sorted(set(indices))
    if not frames or frames[0] < 0 or frames[-1] >= TOTAL:
        raise ValueError("Frames outside the film")
    expression = "+".join(f"eq(n\\,{n})" for n in frames)
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-threads",
            "1",
            "-i",
            str(movie),
            "-map",
            "0:v:0",
            "-an",
            "-sn",
            "-filter_threads",
            "1",
            "-vf",
            "select=" + expression,
            "-fps_mode",
            "passthrough",
            "-c:v",
            "libwebp",
            "-threads",
            "1",
            "-quality",
            str(quality),
            "-compression_level",
            "4",
            str(work / "%04d.webp"),
        ],
        check=True,
    )
    paths = sorted(work.glob("*.webp"))
    if len(paths) != len(frames):
        raise ValueError("Check frame count in the video stream")
    result = {}
    for n, path in zip(frames, paths, strict=True):
        raw = path.read_bytes()
        if (
            raw[0:4] != b"RIFF"
            or raw[8:12] != b"WEBP"
            or int.from_bytes(raw[4:8], "little") + 8 != len(raw)
        ):
            raise ValueError(("Incomplete WebP", n))
        result[n] = "data:image/webp;base64," + base64.b64encode(raw).decode("ascii")
    return result


def readings(rows, edited):
    return {r["start"] + p["tick"] - 1 for r in rows if r["new"] == edited for p in r["points"]}


def comparison_index(path, movie_sha, rows):
    """Bind each action to a verified interval of the silent comparison reel."""
    info = json.loads(path.with_suffix(".json").read_bytes())
    if (
        info.get("sources") != [SOURCE, movie_sha]
        or info.get("sha256") != digest(path)
        or info.get("bytes") != path.stat().st_size
        or info.get("dimensions") != [1280, 720]
        or info.get("fps") != FPS
        or info.get("audio") is not False
        or not info.get("all_before_lyrics")
    ):
        raise ValueError("Use the verified clean comparison from this edit")
    # Walk the ordered cards, not just a shot-to-range dictionary. The six
    # jump angles are independent even when shot, pose and duration coincide.
    actions = [(r, p) for r in rows if r["new"] for p in r["points"]]
    offsets = [0]
    for (scene, pt), card in zip(actions, info["cards"], strict=True):
        expected = dict(
            shot=scene["k"],
            who=pt["title"],
            first=pt["lo"],
            last=pt["hi"],
            source=scene["start"] + pt["lo"] - 1,
            count=pt["hi"] - pt["lo"] + 1,
            crop=list(crop(pt["x"], pt["y"], pt["size"])),
            **reframe(scene["k"], pt["lo"], pt["hi"]),
        )
        if card != expected:
            raise ValueError(("Mismatched comparison angle", expected))
        offsets.append(offsets[-1] + card["count"])
    if offsets[-1] != info["frames"]:
        raise ValueError("Incomplete comparison reel")
    return dict(filename=path.name, bytes=info["bytes"], sha=info["sha256"], offsets=offsets)


def edition(movie, comparison):
    rows = chapters()
    meta = json.loads(movie.with_suffix(".json").read_text())
    if (
        meta["sha256"] != digest(movie)
        or digest(BASE) != SOURCE
        or meta["source_sha256"] != SOURCE
        or set(meta["retakes"]) != {r["k"] for r in rows if r["new"]}
        or meta["replaced"] != {k: list(BOUNDS[k]) for k in meta["retakes"]}
        or meta["unmodified_frames"] != sum(LENGTH[k] for k in KEEP)
        or meta["fps"] != FPS
        or meta["languages"] != ["ja", "zh-Hant"]
    ):
        raise ValueError("Use the final 29-shot bilingual edit over the verified lift master")
    for k, take in meta["retakes"].items():
        if (take["start"], take["count"], take["shot"]) != (BOUNDS[k][0], LENGTH[k], k):
            raise ValueError(("Wrong chapter clock", k))
    angles = comparison_index(comparison, meta["sha256"], rows) if comparison else None
    return rows, meta["sha256"], angles


def same_edit(primary, master):
    """Allow a second encode only when the entire editorial plan matches.

    The two files have different SHA-256s. Titles, raw print hashes, frame
    ranges, matched excerpts, audio and camera settings must be the same.
    No partial or alternate action takes may share this timeline.
    """
    if primary["sha256"] == master["sha256"] or any(
        primary[key] != master[key]
        for key in (
            "frames",
            "fps",
            "chapters",
            "source_sha256",
            "mode",
            "soundtrack",
            "replaced",
            "unmodified_frames",
            "lyric_frames",
            "lyrics_sha256",
            "cues",
            "languages",
            "subtitle_streams",
        )
    ):
        raise ValueError("Use two encodes of the same edit")
    a, b = primary["retakes"], master["retakes"]
    if set(a) != set(b) or set(a) != set(primary["replaced"]) or not a:
        raise ValueError("Check both shot lists")
    for k, take in a.items():
        if not take["sources"] or any(
            take[key] != b[k][key]
            for key in (
                "sources",
                "shot",
                "start",
                "count",
                "fps",
                "geometry",
                "windows",
                "settings",
                "matched_excerpt",
            )
        ):
            raise ValueError((k, "Different print, fitting, lyric window or cut"))
        if take["matched_excerpt"] and take["sha256"] != b[k]["sha256"]:
            raise ValueError((k, "Keep the matched excerpt unchanged"))


def second_edition(movie, alternate):
    if alternate is None:
        return None
    _, sha, _ = edition(alternate, None)
    first, second = (json.loads(p.with_suffix(".json").read_bytes()) for p in (movie, alternate))
    same_edit(first, second)
    if alternate.stat().st_size != second["bytes"] or movie.stat().st_size != first["bytes"]:
        raise ValueError("Check the two encodes on disk")
    return dict(filename=alternate.name, bytes=second["bytes"], sha=sha)


def sheet_frames(rows, offsets, shots):
    """Translate each selected pose into a decoded frame of the comparison."""
    requested = set(shots)
    available = {r["k"] for r in rows if r["new"]}
    if not requested or len(requested) != len(shots) or not requested <= available:
        raise ValueError("Pick distinct chapters with a comparison")
    actions = [(r["k"], p) for r in rows if r["new"] for p in r["points"]]
    frames = []
    for (shot, p), start, stop in zip(actions, offsets[:-1], offsets[1:], strict=True):
        if stop - start != p["hi"] - p["lo"] + 1 or not p["lo"] <= p["tick"] <= p["hi"]:
            raise ValueError("Check comparison time ranges")
        if shot in requested:
            frames.append(start + p["tick"] - p["lo"])
    if len(frames) > 12:
        raise ValueError("Split a long sheet into groups of up to twelve poses")
    return frames


def sheet(movie, out, comparison, shots):
    """Keep the labels, crops and timecodes of the actual comparison MP4."""
    from cut_motion import run

    if not comparison or out.suffix != ".jpg" or out.exists():
        raise ValueError("Provide the comparison and a fresh .jpg")
    rows, _, angles = edition(movie, comparison)
    frames = sheet_frames(rows, angles["offsets"], shots)
    select = "+".join(f"eq(n\\,{n})" for n in frames)
    with tempfile.TemporaryDirectory(prefix="poses-") as d:
        directory = Path(d)
        run(
            [
                "-threads",
                "1",
                "-i",
                str(comparison.resolve()),
                "-map",
                "0:v:0",
                "-an",
                "-filter_threads",
                "1",
                "-vf",
                "select=" + select,
                "-fps_mode",
                "passthrough",
                "-threads",
                "1",
                "%03d.png",
            ],
            cwd=directory,
        )
        if len(list(directory.glob("*.png"))) != len(frames):
            raise ValueError("Missing comparison frames")
        run(
            [
                "-i",
                "%03d.png",
                "-filter_threads",
                "1",
                "-vf",
                f"tile=1x{len(frames)}:padding=3:color=0x45434A",
                "-frames:v",
                "1",
                "-threads",
                "1",
                "-pix_fmt",
                "yuvj444p",
                "-q:v",
                "3",
                "plate.jpg",
            ],
            cwd=directory,
        )
        with out.open("xb") as dst:
            dst.write((directory / "plate.jpg").read_bytes())
    return dict(indices=frames, sha256=digest(out), bytes=out.stat().st_size)


def publish(movie, out, quality=84, *, comparison=None, alternate=None):
    if out.suffix != ".html" or out.exists() or not 65 <= quality <= 100:
        raise ValueError("Use a fresh .html and a WebP quality from 65 to 100")
    rows, sha, angles = edition(movie, comparison)
    second = second_edition(movie, alternate)
    new = readings(rows, True)
    same = readings(rows, False)
    with tempfile.TemporaryDirectory(prefix="screen-") as d:
        current = capture(movie, new | same, Path(d) / "current", quality)
        earlier = capture(BASE, new | same, Path(d) / "prior", quality)
    if any(current[i] != earlier[i] for i in same):
        raise ValueError("Unchanged chapter preview is not identical")
    return write_screen(
        out,
        rows,
        current,
        {i: earlier[i] for i in new},
        movie,
        sha,
        angles=angles,
        alternate=second,
    )


def write_screen(out, rows, current, earlier, movie, sha, *, angles=None, alternate=None):
    new = readings(rows, True)
    if set(current) != new | readings(rows, False) or set(earlier) != new:
        raise ValueError("Incomplete film previews")
    data = dict(
        scenes=rows,
        images=current,
        before=earlier,
        filename=movie.name,
        sha=sha,
        bytes=movie.stat().st_size,
        fps=FPS,
        total=TOTAL,
        angles=angles,
        alternate=alternate,
    )
    template = TEMPLATE.read_text()
    if template.count("{{SCREEN}}") != 1:
        raise ValueError("Missing player template")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace(
        "<", "\\u003c"
    )
    page = template.replace("{{SCREEN}}", payload)
    with out.open("x", encoding="utf-8") as f:
        f.write(page)
    return {
        "sha256": digest(out),
        "stills": len(earlier) + len(current),
        "chapters": len(rows),
        "bytes": out.stat().st_size,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("movie", type=Path)
    cli.add_argument("out", type=Path)
    cli.add_argument("--quality", type=int, default=84)
    cli.add_argument("--comparison", type=Path, help="Silent comparison MP4 and adjacent JSON")
    cli.add_argument("--alternate", type=Path, help="Second MP4 encode of the same whole film")
    cli.add_argument("--sheet", nargs="+", metavar="SHOT", help="Extract labelled poses to a JPEG")
    args = cli.parse_args()
    if args.sheet and args.alternate:
        cli.error("The alternate encode is for the HTML player")
    result = (
        sheet(args.movie, args.out, args.comparison, args.sheet)
        if args.sheet
        else publish(
            args.movie, args.out, args.quality, comparison=args.comparison, alternate=args.alternate
        )
    )
    print(json.dumps(result))
