"""Scan the conformed film for isolated flashes, repeated frames and cut candidates.

Work per shot, including every internal batch boundary. Flagged changes may be
designed cuts. Use the shot-local frame numbers for a full-size visual check.
"""

import argparse
import json
from pathlib import Path
import subprocess

import numpy as np

from score import LENGTH, IDS
from spool import FF, digest

X, Y = 192, 108


def scan(frames, joins):
    """Frames are full-range luma proxies. Local frame numbers start at 1."""
    data = frames.astype(np.int16)
    n = len(data)
    ranges = np.ptp(data, axis=(1, 2))
    delta = np.abs(data[1:] - data[:-1])
    change = delta.mean(axis=(1, 2))
    # Count only the reversal that cannot be explained by motion in one
    # direction. A single bad frame can be small relative to the whole frame.
    reversal = delta[1:] + delta[:-1] - np.abs(data[2:] - data[:-2])
    tile = reversal.reshape(n - 2, Y // 12, 12, X // 12, 12).mean(axis=(2, 4)) * 0.5
    local = tile.max(axis=(1, 2))
    swing = tile.mean(axis=(1, 2))
    events = []
    for i, d in enumerate(change):
        start = max(0, i - 8)
        window = change[start : i + 9]
        baseline = float(np.median(window))
        if d < 0.025:
            events.append([i + 2, "hold", round(float(d), 3)])
        elif d > max(9.0, baseline * 2.8):
            events.append([i + 2, "cut", round(float(d), 3)])
    for i, d in enumerate(swing):
        if (d > 7.0 and d > 3 * np.median(swing[max(0, i - 5) : i + 6])) or (
            local[i] > 60 and local[i] > 3 * np.median(local[max(0, i - 6) : i + 7])
        ):
            y, x = np.unravel_index(tile[i].argmax(), tile[i].shape)
            events.append(
                [
                    i + 2,
                    "pulse",
                    round(float(d), 3),
                    round(float(local[i]), 3),
                    [int(x * 80), int(y * 80)],
                ]
            )
    events.sort()
    return dict(
        frames=n,
        minimum_range=int(min(ranges)),
        median_delta=round(float(np.median(change)), 3),
        largest_change=[int(change.argmax()) + 2, round(float(change.max()), 3)],
        joins=[[k, round(float(change[k - 2]), 3)] for k in joins],
        events=events,
    )


def inspect(movie):
    info = json.loads(movie.with_suffix(".json").read_bytes())
    if digest(movie) != info["sha256"]:
        raise ValueError("Export hash mismatch")
    ids = info["shots"]
    if sorted(set(ids), key=IDS.index) != ids:
        raise ValueError("Shot order")
    if info["master"] and ids != IDS:
        raise ValueError("Incomplete master")
    sources = iter(info["sources"])
    out = {}
    with subprocess.Popen(
        FF
        + [
            "-i",
            str(movie),
            "-map",
            "0:v:0",
            "-filter_threads",
            "1",
            "-vf",
            f"scale={X}:{Y}:flags=area,format=gray",
            "-vsync",
            "0",
            "-f",
            "rawvideo",
            "-",
        ],
        stdout=subprocess.PIPE,
    ) as proc:
        try:
            pos = 0
            for key in ids:
                count = LENGTH[key]
                offset = 0
                joins = []
                while offset < count:
                    row = next(sources)
                    if row["shot"] != key or row["start"] != pos + offset or row["frames"] < 1:
                        raise ValueError(row)
                    if offset:
                        joins.append(offset + 1)
                    offset += row["frames"]
                if offset != count:
                    raise ValueError(key)
                raw = proc.stdout.read(X * Y * count)
                proxy = np.frombuffer(raw, np.uint8).reshape(count, Y, X)
                out[key] = scan(proxy, joins)
                pos += count
            if (
                next(sources, None) is not None
                or pos != info["frames"]
                or proc.stdout.read(1)
                or proc.wait()
            ):
                raise ValueError("Timeline did not end cleanly")
        finally:
            if proc.poll() is None:
                proc.terminate()
    return dict(
        sha256=info["sha256"],
        frames=pos,
        joins=sum(len(r["joins"]) for r in out.values()),
        shots=out,
    )


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("movie", type=Path)
    args.add_argument("--out", type=Path)
    options = args.parse_args()
    details = inspect(options.movie)
    if options.out:
        if options.out.resolve() in {
            options.movie.resolve(),
            options.movie.with_suffix(".json").resolve(),
        }:
            raise ValueError("Choose a separate path for the inspection results")
        options.out.write_text(json.dumps(details, indent=2) + "\n")
    print(details["frames"], "frames,", details["joins"], "joins")
    for key, row in details["shots"].items():
        print(key, row["minimum_range"], row["largest_change"], row["events"])
