"""Make a small 720p copy from a verified export. Never overwrite the master."""

import argparse
import json
from pathlib import Path
import statistics
import subprocess
import tempfile

from edit import FF, FPS, check_picture, probe, sound, subtitle_rows
from spool import digest


def chapter_list(path):
    raw = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_chapters", "-of", "json", str(path)]
    )
    return [
        (c["tags"]["title"], round(float(c["start_time"]) * FPS), round(float(c["end_time"]) * FPS))
        for c in json.loads(raw)["chapters"]
    ]


def similarity(ref, small, work, count):
    # Raw per-frame values remain in the temporary directory. Keep enough
    # information to inspect the worst frame in the higher quality original.
    args = FF + [
        "-i",
        str(ref),
        "-threads",
        "2",
        "-i",
        str(small),
        "-filter_complex_threads",
        "1",
        "-filter_complex",
        "[0:v][1:v]ssim=stats_file=metric.txt",
        "-an",
        "-sn",
        "-f",
        "null",
        "-",
    ]
    subprocess.run(args, cwd=work, check=True)
    values = []
    for i, s in enumerate((work / "metric.txt").read_text().splitlines(), 1):
        row = dict(term.split(":", 1) for term in s.split() if ":" in term)
        if int(row["n"]) != i:
            raise ValueError(s)
        values.append(float(row["All"]))
    if len(values) != count:
        raise ValueError("Incomplete SSIM comparison")
    return dict(
        frames=len(values),
        mean=round(statistics.mean(values), 6),
        minimum=min(values),
        lowest_at=1 + values.index(min(values)),
    )


def make(source, dest, bitrate):
    source, dest = source.resolve(), dest.resolve()
    meta = json.loads(source.with_suffix(".json").read_bytes())
    if digest(source) != meta["sha256"]:
        raise ValueError("Original checksum does not match")
    if dest.suffix != ".mp4" or dest.exists() or dest.with_suffix(".json").exists():
        raise ValueError("Use an unused .mp4 destination")
    n = meta["frames"]
    check_picture(source, n)
    chapters = chapter_list(source)
    if len(chapters) != len(meta["shots"]):
        raise ValueError("Original chapters")
    starts = {c[1] for c in chapters}
    cuts = ",".join(f"{frame/FPS:.4f}" for frame in sorted(starts))
    words = bool(meta["cues"])
    dest.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        work = Path(tmp)
        out = work / "view.mp4"
        args = FF + [
            "-i",
            str(source),
            "-map",
            "0:v:0",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-threads",
            "3",
            "-preset",
            "slow",
            "-profile:v",
            "high",
            "-level:v",
            "3.1",
            "-b:v",
            str(bitrate) + "k",
            "-g",
            "100",
            "-force_key_frames",
            cuts,
            "-color_range",
            "tv",
            "-colorspace",
            "bt709",
            "-color_trc",
            "bt709",
            "-color_primaries",
            "bt709",
            "-passlogfile",
            "rate",
        ]
        subprocess.run(
            args + ["-pass", "1", "-an", "-sn", "-map_chapters", "-1", "-f", "null", "-"],
            cwd=work,
            check=True,
        )
        mux = [
            "-pass",
            "2",
            "-map",
            "0:a:0",
            "-c:a",
            "copy",
            "-map_metadata",
            "0",
            "-map_chapters",
            "0",
        ]
        if words:
            mux += ["-map", "0:s:0", "-c:s", "copy", "-disposition:s:0", "default"]
        subprocess.run(
            args + mux + ["-video_track_timescale", "12800", "-movflags", "+faststart", str(out)],
            cwd=work,
            check=True,
        )
        keys = check_picture(out, n)
        if not starts.issubset(keys) or chapter_list(out) != chapters:
            raise ValueError("Chapter or keyframe mismatch")
        audio = next(v for v in probe(out) if v["codec_type"] == "audio")
        if (
            float(audio["start_time"]) != 0.0
            or abs(float(audio["duration"]) - n / FPS) > 0.002
            or sound(source) != sound(out)
            or sound(out) != meta["soundtrack"]
        ):
            raise ValueError("Audio mismatch")
        if words and subtitle_rows(out) != subtitle_rows(source):
            raise ValueError("Subtitle mismatch")
        metric = similarity(source, out, work, n)
        info = dict(
            source_sha256=meta["sha256"],
            sha256=digest(out),
            bytes=out.stat().st_size,
            video_kbps_target=bitrate,
            ssim=metric,
            frames=n,
            fps=FPS,
            chapters=len(chapters),
            cues=meta["cues"],
            soundtrack=meta["soundtrack"],
        )
        if meta["master"] and bitrate == 1710 and info["bytes"] >= 50000000:
            raise ValueError("Default viewing copy exceeded 50 MB")
        out.replace(dest)
        dest.with_suffix(".json").write_text(json.dumps(info, indent=2) + "\n")
        return info


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("--kbps", type=int, default=1710)
    opt = parser.parse_args()
    print(json.dumps(make(opt.source, opt.dest, opt.kbps)))
