"""Compare the two native renders in lockstep with one soundtrack."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
from board import BASE, DARK, BG, GREEN, GOLD, GREY, line, words
from edit import FF, sound, check_picture
from spool import digest
from score import LENGTH, FPS


def layout():
    count = LENGTH["03"]
    heading = [
        f"pad=1280:720:0:120:{DARK}",
        words("乾杯クエスト", 28, 17, 31),
        words("03    /    這邊！", 268, 23, 23, GOLD),
        words("相同機位    ·    相同照明    ·    相同手腕動作", "w-tw-30", 25, 21, GREY),
        line(0, 71, 1280, 49, BG),
        words("A    原本的演出", 28, 82, 23),
        words("B    調整笑眼、手指、衣服與髮絲", 668, 82, 23, GREEN),
        line(638, 71, 4, 529, DARK),
        line(26, 621, 1228, 2, BG),
        words("第 36 格看短髮同事    /    第 61 格看馬尾同事", 28, 641, 23),
        words(
            "Humanoit     +     charbaby     +     Mesh2Hair     +     Handcraft",
            28,
            677,
            16,
            GREY,
        ),
        f"drawtext=fontfile={BASE/'NotoSansCJK-Bold.ttc'}:start_number=1:text='%{{n}}':x=w-tw-156:y=644:fontsize=31:fontcolor={GOLD}",
        words(f" /  {count} 格", "w-tw-31", 648, 25),
    ]
    crop = "crop=960:720:126:0,scale=640:480:flags=lanczos,setsar=1"
    return (
        f"[0:v]{crop}[a];[1:v]{crop}[b];[a][b]hstack=inputs=2:shortest=1,"
        + ",".join(heading)
        + "[out]"
    )


def pair(a, b, dest):
    if dest.suffix != ".mp4" or dest.exists() or dest.with_suffix(".json").exists():
        raise ValueError("Choose a new name")
    checks = []
    count = LENGTH["03"]
    for path, reference in [(a, True), (b, False)]:
        row = json.loads(path.with_suffix(".json").read_bytes())
        if (
            row["shots"] != ["03"]
            or row["first_pony_frame"] != 49
            or row["reference"] != reference
            or digest(path) != row["sha256"]
            or row["frames"] != count
            or row["samples"] < 10
        ):
            raise ValueError(path)
        check_picture(path, count)
        checks.append(row)
    if (
        checks[0]["soundtrack"] != checks[1]["soundtrack"]
        or checks[0]["samples"] != checks[1]["samples"]
    ):
        raise ValueError("Input tracks or samples differ")
    if set(checks[0]["variants"].values()) & set(checks[1]["variants"].values()):
        raise ValueError("Same setup on both sides")
    dest.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
        movie = Path(temp) / "pair.mp4"
        subprocess.run(
            FF
            + [
                "-i",
                str(a),
                "-threads",
                "2",
                "-i",
                str(b),
                "-filter_complex_threads",
                "2",
                "-filter_complex",
                layout(),
                "-map",
                "[out]",
                "-map",
                "1:a:0",
                "-map_chapters",
                "-1",
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "14.5",
                "-pix_fmt",
                "yuv420p",
                "-threads",
                "3",
                "-color_range",
                "tv",
                "-colorspace",
                "bt709",
                "-color_trc",
                "bt709",
                "-color_primaries",
                "bt709",
                "-c:a",
                "copy",
                "-video_track_timescale",
                "12800",
                "-metadata",
                "title=乾杯クエスト | 揮手試拍對照",
                "-movflags",
                "+faststart",
                str(movie),
            ],
            check=True,
        )
        check_picture(movie, count)
        if sound(movie) != checks[1]["soundtrack"]:
            raise ValueError("Sound changed")
        summary = dict(
            frames=count,
            fps=FPS,
            first_pony_frame=49,
            sha256=digest(movie),
            left=checks[0]["sha256"],
            right=checks[1]["sha256"],
            soundtrack=sound(movie),
        )
        movie.rename(dest)
        dest.with_suffix(".json").write_text(json.dumps(summary, indent=2) + "\n")
    return summary


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline", type=Path)
    p.add_argument("updated", type=Path)
    p.add_argument("dest", type=Path)
    opt = p.parse_args()
    print(pair(opt.baseline, opt.updated, opt.dest))
