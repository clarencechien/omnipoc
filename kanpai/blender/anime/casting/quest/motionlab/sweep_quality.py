"""Compare the delivered picture to the actual native takes, on the film clock.

Usage: python3 sweep_quality.py PRINTS MOVIE OUTPUT [--shots 02 03 ...]
Rebuild each uncompressed reference from the selected camera files and the
same two libass lines. SSIM indicates compression loss or a wrong edit.
It cannot tell whether the original animation looks natural.
"""

import argparse, json, math, statistics, tempfile
from pathlib import Path

from cut_motion import BOUNDS, LENGTH, FPS, digest, run, subtitle_rows, lyrics_for_edit
from sweep_edit import review_offset, caption_layout
from sweep_compare import clean_chapter
from burn_lyrics import WORDS, require_fonts, typeset


def summary(lines, n):
    values = []
    for i, line in enumerate(lines, 1):
        keys = dict(entry.split(":", 1) for entry in line.split() if ":" in entry)
        v = float(keys["All"])
        if int(keys["n"]) != i or not math.isfinite(v) or not -1 <= v <= 1:
            raise ValueError(("Check SSIM record", i))
        values.append(v)
    if not n or len(values) != n:
        raise ValueError(("Wrong number of picture pairs", len(values), n))
    return dict(
        count=n,
        mean=round(statistics.fmean(values), 6),
        minimum=min(values),
        lowest_tick=values.index(min(values)) + 1,
    )


def inspect(prints, movie, info, k, words):
    start = BOUNDS[k][0] if "replaced" in info else review_offset(k, info)
    n = LENGTH[k]
    with tempfile.TemporaryDirectory(prefix="shot-quality-") as d:
        wd = Path(d)
        native = clean_chapter(prints, k, wd, info["retakes"][k])
        lyrics = lyrics_for_edit([k], words)
        require_fonts(lyrics)
        script, windows = typeset(lyrics, center_x=caption_layout(k)[0])
        (wd / "lyrics.ass").write_text(script, encoding="utf8")
        titles = "ass=lyrics.ass," if windows else ""
        # No rescaling. Align integer frame origins explicitly, and disallow
        # padding with the last good frame if the other input is short.
        graph = (
            f"[0:v]setpts=PTS-STARTPTS,{titles}format=yuv420p[a];"
            "[1:v]setpts=PTS-STARTPTS,format=yuv420p[b];"
            "[a][b]ssim=stats_file=frames.log:shortest=1:repeatlast=0[v]"
        )
        run(
            [
                "-threads",
                "2",
                "-i",
                str(native),
                "-threads",
                "2",
                "-ss",
                f"{start/FPS:.2f}",
                "-t",
                f"{n/FPS:.2f}",
                "-i",
                str(movie),
                "-filter_complex_threads",
                "1",
                "-filter_complex",
                graph,
                "-map",
                "[v]",
                "-an",
                "-f",
                "null",
                "-",
            ],
            cwd=wd,
        )
        row = summary((wd / "frames.log").read_text().splitlines(), n)
        row.update(start=start, raw_sha256=digest(native))
        return row


def compare(prints, movie, shots=None):
    movie = movie.resolve()
    info = json.loads(movie.with_suffix(".json").read_bytes())
    if info["sha256"] != digest(movie):
        raise ValueError("The movie differs from its edit record")
    keys = shots if shots is not None else list(info["retakes"])
    if not keys or len(keys) != len(set(keys)) or not set(keys) <= set(info["retakes"]):
        raise ValueError("Pick actual retakes without duplicates")
    words = subtitle_rows(WORDS)
    rows = {}
    for k in keys:
        r = rows[k] = inspect(prints, movie, info, k, words)
        print("PICTURE", k, r["count"], r["mean"], r["minimum"], r["lowest_tick"], flush=True)
    count = sum(r["count"] for r in rows.values())
    return dict(
        movie_sha256=info["sha256"],
        metric="FFmpeg SSIM All, YUV420p",
        frames=count,
        mean=round(sum(r["count"] * r["mean"] for r in rows.values()) / count, 5),
        shots=rows,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("prints", type=Path)
    p.add_argument("movie", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--shots", nargs="+")
    args = p.parse_args()
    report = compare(args.prints, args.movie, args.shots)
    with args.out.open("x") as f:
        json.dump(report, f, indent=2, allow_nan=False)
        f.write("\n")
