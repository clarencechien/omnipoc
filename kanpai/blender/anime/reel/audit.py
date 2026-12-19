"""Decode the deliveries; check duration, layout, retiming, frame correspondence and audio."""

import json, subprocess, sys
from pathlib import Path
import numpy as np

D = Path(__file__).resolve().parent
sys.path[:0] = [str(D.parent / "ensemble")]
from beats import TAKES, BOUNDS


def inspect(path, n, size, sound=True):
    streams = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)]
        )
    )["streams"]
    v = next(s for s in streams if s["codec_type"] == "video")
    assert [v["width"], v["height"]] == size and v["r_frame_rate"] == "25/1"
    assert int(v["nb_frames"]) == n and abs(float(v["duration"]) - n / 25) < 0.001
    if sound:
        a = next(s for s in streams if s["codec_type"] == "audio")
        assert abs(float(a["duration"]) - n / 25) < 0.023
    print(path.name, n, size, flush=True)


def frames(path, filters=""):
    data = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-xerror",
            "-threads",
            "3",
            "-i",
            str(path),
            "-filter_threads",
            "2",
            "-vf",
            filters + "scale=96:54:flags=area",
            "-an",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-",
        ]
    )
    return np.frombuffer(data, dtype=np.uint8).reshape(-1, 54, 96, 3)


def check(a, b):
    assert a.shape == b.shape
    err = np.abs(a.astype(float) - b).mean(axis=(1, 2, 3))
    print(
        "mean / max RGB error",
        round(err.mean(), 2),
        round(err.max(), 2),
        "at",
        err.argmax(),
        flush=True,
    )
    assert err.max() < 5


def audio(path):
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-xerror",
        "-i",
        str(path),
        "-vn",
        "-ac",
        "1",
        "-ar",
        "8000",
        "-f",
        "s16le",
        "-",
    ]
    return np.frombuffer(subprocess.check_output(cmd), dtype="<i2").astype(float)


def check_audio(short, full):
    head = 0
    for cut in TAKES:
        a, b = BOUNDS[cut]
        n = b - a
        excerpt = short[head * 320 : (head + n) * 320]
        song = full[a * 320 : b * 320]
        correlation = np.corrcoef(excerpt[900:-900], song[900:-900])[0, 1]
        print(cut, "audio correlation", round(correlation, 4), flush=True)
        assert correlation > 0.90
        head += n


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else D
    short = target / "four.mp4"
    full = target / "mv.mp4"
    inspect(short, 523, [1280, 720])
    inspect(target / "compare.mp4", 523, [1600, 500])
    inspect(target / "layers.mp4", 150, [1280, 720], False)
    inspect(full, 4940, [1280, 720])
    a = frames(short)
    assert len(a) == 523
    check(a, frames(target / "compare.mp4", "crop=800:450:800:0,"))
    movie = frames(full)
    assert len(movie) == 4940
    # Bilingual captions are added only in the full song, omit the lower band.
    check(a[:, :42], np.concatenate([movie[start:stop, :42] for start, stop in BOUNDS.values()]))
    check_audio(audio(short), audio(full))
