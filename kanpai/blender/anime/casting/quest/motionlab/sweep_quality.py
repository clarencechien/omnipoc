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

METRIC = "FFmpeg SSIM All, YUV420p"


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
        metric=METRIC,
        frames=count,
        mean=round(sum(r["count"] * r["mean"] for r in rows.values()) / count, 5),
        shots=rows,
    )


def crosscheck(quality, reference, master):
    """Make sure the uncaptioned right half uses the whole master take.

    Hash the complete edit before adding type, including pickups that
    replace only a few frames. One chapter can drive several crops.
    """
    keys = set(master["retakes"])
    native = reference["all_before_lyrics"]["prints"]
    rows = quality["shots"]
    if (
        not keys
        or set(master["replaced"]) != keys
        or set(rows) != keys
        or set(native) != keys
        or {r["shot"] for r in reference["cards"]} != keys
        or reference["sources"] != [master["source_sha256"], master["sha256"]]
        or quality["movie_sha256"] != master["sha256"]
        or quality["metric"] != METRIC
    ):
        raise ValueError("Use the same master, comparison and measurement run")
    frames = 0
    value = 0
    for k in sorted(keys):
        r = rows[k]
        n = LENGTH[k]
        sig = native[k]
        if (
            (r["start"], r["count"]) != (BOUNDS[k][0], n)
            or type(r["lowest_tick"]) is not int
            or not 1 <= r["lowest_tick"] <= n
            or not -1 <= r["minimum"] <= r["mean"] <= 1
            or not isinstance(sig, str)
            or len(sig) != 64
            or any(ch not in "0123456789abcdef" for ch in sig)
            or r["raw_sha256"] != sig
        ):
            raise ValueError((k, "Recheck prints, measured range and lowest-scoring frame"))
        frames += n
        value += r["mean"] * n
    if frames != quality["frames"] or round(value / frames, 5) != quality["mean"]:
        raise ValueError("Incomplete quality report or incorrect weighted mean")
    return min(keys, key=lambda k: (rows[k]["minimum"], BOUNDS[k][0]))


def proof(movie, master, encoding, comparison):
    """Editorial summary reproducible from released files without Blender."""
    from sweep_screen import edition
    from sweep_coverage import stamp

    _, _, timeline = edition(movie, comparison)
    quality = json.loads(encoding.read_bytes())
    reel = json.loads(comparison.with_suffix(".json").read_bytes())
    k = crosscheck(quality, reel, master)
    row = quality["shots"][k]
    tick = row["lowest_tick"]
    at = stamp(row["start"] + tick - 1)
    return [
        f"**確認對照右欄和全曲用同一批畫面**　[無聲對照]({comparison.name})的 {len(timeline['offsets'])-1} 段都按鏡號、格號和取景範圍核對過。先將重拍與補拍按順序接好，再比對燒字前的 SHA-256。共 {len(quality['shots'])} 鏡相符。",
        "",
        f"**壓縮後的細節**　將相同歌詞放回原生影格，再與交付的全曲比對。[逐鏡量測]({encoding.name})共 {quality['frames']:,} 格，平均 SSIM 為 {quality['mean']:.5f}。全片重拍段最低值 {row['minimum']:.5f} 出現在第 {k} 鏡第 {tick} 格（{at}）。這項數值用來找壓縮影響較大的位置。肩膀和步態仍需看前後幾格。",
        "",
    ]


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
