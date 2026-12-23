"""Show the reference, the studio pose and the moving head together at half speed."""

import argparse
import json
from pathlib import Path
import subprocess
import tempfile
import numpy as np
from likeness_compare import COUNT, VIEWS, inspect
from portrait_review import MARKS
from reaction_cut import BASE, CUTS, FF, FPS, check_picture, digest, line, words

NOTES = {
    "Bob": "回頭時的耳側髮束與頸後捲尾",
    "Pony": "視線移動、嘴角先起，臉頰再跟上",
    "Junior": "笑開時的臉頰與下巴",
    "Senior": "鏡框下的笑眼與下顎弧線",
    "Host": "鼻翼、笑紋與下巴的厚度",
    "Lead": "低頭再抬眼時的臉長與輪廓",
}
PANEL = 412
X = (16, 434, 852)
Y = 142
WARM = "0xebb482"
CREAM = "0xfff6ed"
MINT = "0x99e5bd"


def coords(name):
    index = MARKS[name][1]
    return 221 + (index % 3) * 715, 207 + (index // 3) * 1518


def graph():
    nodes = [
        "[0:v]split=6" + "".join(f"[m{i}]" for i in range(6)),
        "[1:v]split=12" + "".join(f"[a{i}]" for i in range(12)),
    ]
    first = 0
    outputs = []
    for i, (name, (lo, hi)) in enumerate(CUTS.items()):
        actor, x, y, _ = VIEWS[name]
        count = hi - lo + 1
        ax, ay = coords(name)
        for row in range(2):
            # Split the same column of the approved sheet into the two
            # independent stills. No facial alignment or optical flow.
            k = 2 * i + row
            nodes.append(
                f"[a{k}]crop=708:708:{ax}:{ay+715*row}:exact=1,"
                f"scale={PANEL}:{PANEL}:flags=lanczos:out_color_matrix=bt709:out_range=tv,"
                f"format=yuv420p,setsar=1,loop=loop={count-1}:size=1:start=0,"
                f"settb=1/{FPS},setpts=N[still{k}]"
            )
        nodes.append(
            f"[m{i}]trim=start_frame={first}:end_frame={first+count},"
            f"crop=640:640:{x}:{y-20},scale={PANEL}:{PANEL}:flags=lanczos,setsar=1,"
            f"settb=1/{FPS},setpts=N[shot{i}]"
        )
        style = [
            f"xstack=inputs=3:layout=0_0|{X[1]-X[0]}_0|{X[2]-X[0]}_0:fill=0x211f21:shortest=1",
            f"pad=1280:720:{X[0]}:{Y}:color=0x211f21",
            words("乾杯クエスト   /   六人近景", 23, 19, 35, CREAM),
            words("KANPAI QUEST     /     CHARACTER STUDY", 805, 27, 20, WARM),
            line(16, 76, 1248, 2, "0x564847"),
            words("01    角色設定", 22, 94, 25, WARM),
            words("02    3D 棚拍", 440, 94, 25, WARM),
            words("03    居酒屋演出", 858, 94, 25, MINT),
            words("0" + str(i + 1) + "    " + actor, 22, 582, 31, CREAM),
            words(NOTES[name], 232, 586, 26, CREAM),
            words("棚拍和影片使用相同頭模，表情、視角和光線各有不同。", 23, 659, 20, "0xd4c7bc"),
            words("0.5 倍速    /    動作格", 934, 657, 20, MINT),
            f"drawtext=fontfile={BASE/'NotoSansCJK-Bold.ttc'}:text='%{{eif\\:n+{lo}\\:d\\:3}}':x=1178:y=654:fontsize=23:fontcolor={MINT}",
        ]
        tag = f"[s{i}]"
        nodes.append(f"[still{2*i}][still{2*i+1}][shot{i}]" + ",".join(style) + tag)
        outputs.append(tag)
        first += count
    nodes.append(
        "".join(outputs) + f"concat=n=6:v=1:a=0,settb=1/{FPS},setpts=2*N,"
        f"tpad=stop_mode=clone:stop=1,fps={FPS}:round=near[screen]"
    )
    return ";".join(nodes)


def luminance(src, filters):
    data = subprocess.check_output(
        FF
        + [
            "-i",
            str(src),
            "-filter_threads",
            "1",
            "-vf",
            filters + ",scale=104:104:flags=area,format=gray",
            "-an",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    return np.frombuffer(data, np.uint8).reshape(-1, 104, 104).astype("f")


def verify(movie, sheet, out):
    # Check that both stills belong to this cast member and the movie did
    # not lose a frame when each fixed pair held across its shot.
    views = [luminance(out, f"crop={PANEL}:{PANEL}:{x}:{Y}") for x in X]
    errors = [0.0, 0.0, 0.0]
    start = 0
    for name, (lo, hi) in CUTS.items():
        stop = start + hi - lo + 1
        ax, ay = coords(name)
        for i in range(2):
            expected = luminance(
                sheet,
                f"crop=708:708:{ax}:{ay+715*i}:exact=1,scale={PANEL}:{PANEL}:flags=lanczos:out_color_matrix=bt709:out_range=tv,format=yuv420p",
            )
            diff = np.abs(views[i][2 * start : 2 * stop] - expected)
            errors[i] = max(errors[i], float(diff.mean((1, 2)).max()))
        _, x, y, _ = VIEWS[name]
        expected = luminance(
            movie,
            f"trim=start_frame={start}:end_frame={stop},setpts=PTS-STARTPTS,crop=640:640:{x}:{y-20},scale={PANEL}:{PANEL}:flags=lanczos",
        )
        diff = np.abs(views[2][2 * start : 2 * stop] - np.repeat(expected, 2, axis=0))
        errors[2] = max(errors[2], float(diff.mean((1, 2)).max()))
        start = stop
    if max(errors) > 2:
        raise ValueError(f"Wrong design or shot: {errors}")
    return [round(v, 4) for v in errors]


def build(movie, sheet, out):
    source = inspect(movie)
    if out.suffix != ".mp4" or out.exists() or out.with_suffix(".json").exists():
        raise ValueError("Use a new MP4 path")
    with tempfile.TemporaryDirectory(dir=out.parent) as td:
        temp = Path(td) / "studies.mp4"
        subprocess.run(
            FF
            + [
                "-i",
                str(movie),
                "-i",
                str(sheet),
                "-filter_complex_threads",
                "2",
                "-filter_complex",
                graph(),
                "-map",
                "[screen]",
                "-an",
                "-frames:v",
                str(2 * COUNT),
                "-c:v",
                "libx264",
                "-threads",
                "3",
                "-crf",
                "15",
                "-pix_fmt",
                "yuv420p",
                "-colorspace",
                "bt709",
                "-color_primaries",
                "bt709",
                "-color_trc",
                "bt709",
                "-movflags",
                "+faststart",
                str(temp),
            ],
            check=True,
        )
        check_picture(temp, 2 * COUNT)
        errors = verify(movie, sheet, temp)
        receipt = dict(
            movie=source["sha256"],
            cast=digest(sheet),
            fps=FPS,
            frames=2 * COUNT,
            worst_mean_luma_error=errors,
            bytes=temp.stat().st_size,
            sha256=digest(temp),
        )
        temp.replace(out)
    out.with_suffix(".json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(out, errors)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("movie", "sheet", "out"):
        p.add_argument(name, type=Path)
    args = p.parse_args()
    build(args.movie, args.sheet, args.out)
