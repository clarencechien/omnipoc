"""Native CPU performance reel, art comparison cut and locked-angle evidence sheet."""

import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from PIL import Image

from toast_acting import ACCENT, frames
from toast_view import NAMES
from board import words, line
from edit import FF, FPS, MUSIC, check_picture, frame_hashes, probe
from spool import digest

D = Path(__file__).resolve().parent
ART = D.parents[2] / "atelier" / "references" / "heads.png"
ORDER = ("Bob", "Junior", "Senior", "Pony", "Lead", "Host")
ART_ORDER = ("Lead", "Junior", "Senior", "Bob", "Pony", "Host")
WARM = "0xf1bd87"
MINT = "0x91dfc8"
MUTED = "0xc2b7b0"
INK = "0x211f22"
COUNT = sum(len(frames(n)) for n in ORDER)
ENCODER = [
    "-c:v",
    "libx264",
    "-threads",
    "2",
    "-pix_fmt",
    "yuv420p",
    "-crf",
    "15",
    "-preset",
    "medium",
    "-bf",
    "3",
    "-g",
    "76",
    "-movflags",
    "+faststart",
]


def image_file(path, size):
    with Image.open(path) as im:
        if im.size != (size, size) or im.format != "JPEG":
            raise ValueError(f"Bad exposure {path}")
        im.load()
    return path


def collect(work, names=ORDER):
    shots = []
    for n in names:
        for f in frames(n):
            shots.append(image_file(work / "reel" / f"{n}-after-{f:03}.jpg", 480))
    if len(set(map(digest, shots))) != len(shots):
        raise ValueError("Repeated source exposure")
    return shots


def clip(folder, shots):
    """Copy no generated frames into the music video. Only use the instrumental."""
    link = folder / "image"
    link.mkdir()
    for j, s in enumerate(shots):
        (link / f"{j:03}.jpg").symlink_to(s.resolve())
    dest = folder / "kanpai-toast.mp4"
    subprocess.run(
        FF
        + [
            "-framerate",
            str(FPS),
            "-i",
            str(link / "%03d.jpg"),
            "-ss",
            "10.8",
            "-t",
            str(COUNT / FPS),
            "-i",
            str(MUSIC),
            "-map",
            "0:v",
            "-map",
            "1:a:0",
            "-filter_threads",
            "1",
            "-vf",
            "scale=in_range=full:out_range=tv,format=yuv420p,setsar=1",
            "-af",
            f"afade=t=in:d=0.08,afade=t=out:st={COUNT/FPS-.16:.2f}:d=0.16",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            *ENCODER,
            str(dest),
        ],
        check=True,
    )
    return dest


def layout(name, i):
    index = ART_ORDER.index(name)
    x, y = 2 + 512 * (index % 3), 2 + 512 * (index // 3)
    base = ",".join(
        [
            line(30, 89, 1220, 2, "0x4f4543"),
            words(f"{i+1:02}     {NAMES[name]}", 30, 24, 36, WARM),
            words("乾杯クエスト     /     六人舉杯     ·     0.5 倍速", 744, 32, 23),
            words("角色設定", 30, 179, 25, MUTED),
            words("相近角度試拍", 398, 179, 25, MUTED),
            words("持杯側動作", 770, 110, 26, MINT),
            words("原始設計", 30, 586, 20, MUTED),
            words("Cycles  棚拍", 398, 586, 20, MUTED),
            words(
                f"第 28d 鏡     /     動作格 {frames(name)[0]:03} – {frames(name)[-1]:03}",
                770,
                647,
                20,
                WARM,
            ),
            line(30, 685, 1220, 3, "0x4f4543"),
            line(30, 685, round(1220 * (i + 1) / 6), 3, WARM),
        ]
    )
    return (
        f"[0:v]crop=508:508:{x}:{y},scale=352:352:flags=lanczos,setsar=1[art];"
        "[1:v]scale=352:352:flags=lanczos,setsar=1[portrait];"
        "[2:v]setsar=1,pad=1280:720:770:150:color=" + INK + "[action];"
        "[action][art]overlay=30:218[p];[p][portrait]overlay=398:218,"
        + base
        + ",scale=in_range=full:out_range=tv,format=yuv420p,setsar=1[out]"
    )


def comparison(work, folder, shots, names=ORDER):
    # Feed each source frame exactly twice at 25 Hz. Explicit duplicate
    # references avoid synthesized motion and a missing last frame at EOF.
    parts = []
    cursor = 0
    for i, n in enumerate(names):
        take = folder / n
        take.mkdir()
        count = len(frames(n))
        for j in range(count * 2):
            (take / f"{j:03}.jpg").symlink_to(shots[cursor + j // 2].resolve())
        cursor += count
        photo = image_file(work / "plates" / (n + "-cast.jpg"), 720)
        dest = folder / (n + ".mp4")
        subprocess.run(
            FF
            + [
                "-i",
                str(ART),
                "-i",
                str(photo),
                "-framerate",
                str(FPS),
                "-i",
                str(take / "%03d.jpg"),
                "-filter_complex_threads",
                "1",
                "-filter_complex",
                layout(n, i),
                "-map",
                "[out]",
                "-an",
                "-fps_mode",
                "cfr",
                "-r",
                "25",
                "-color_range",
                "tv",
                *ENCODER,
                str(dest),
            ],
            check=True,
        )
        check_picture(dest, count * 2)
        parts.append("file '" + dest.name + "'")
    lst = folder / "parts.txt"
    lst.write_text("\n".join(parts) + "\n")
    out = folder / "kanpai-toast-design.mp4"
    subprocess.run(
        FF + ["-f", "concat", "-i", str(lst), "-c", "copy", "-movflags", "+faststart", str(out)],
        check=True,
    )
    check_picture(out, len(shots) * 2)
    return out


def proof(work, folder, order=ART_ORDER):
    """Lay out untouched front and profile images. Same head and light on both rigs."""
    dest = folder / "kanpai-toast-compare.jpg"
    inputs = []
    filters = []
    labels = [
        words("乾杯クエスト   /   六人舉杯", 44, 34, 45),
        words("28D     /     CYCLES   CPU", 1214, 49, 27, WARM),
        line(44, 110, 1472, 2, "0x554542"),
    ]
    cols = ["原動作　持杯側", "調整後　持杯側", "調整後　正面斜角"]
    for j, title in enumerate(cols):
        labels.append(words(title, 44 + j * 496, 138, 29, MINT if j else WARM))
    cues = dict(
        Lead="肩線與上臂",
        Junior="肘部伸展",
        Senior="肩膀前移",
        Bob="手肘保留彎度",
        Pony="手腕與針織袖",
        Host="手腕與杯柄方向",
    )
    layout_xy = []
    for i, n in enumerate(order):
        f = ACCENT[n]
        row_y = 250 + i * 556
        labels.extend(
            [
                words(f"{i+1:02}    {NAMES[n]}    /    {cues[n]}", 44, row_y - 50, 27),
                words(f"F   {f:03}", 1410, row_y - 46, 22, MUTED),
            ]
        )
        # Bob's high reach used to cross the bounce plane. Both columns
        # use the backed-up card, including the alternate after exposure.
        side = ("pair-" if n == "Bob" else "") + n + "-after"
        for j, prefix in enumerate((n + "-before", side, "front-" + n + "-after")):
            path = image_file(work / "reel" / f"{prefix}-{f:03}.jpg", 480)
            inputs += ["-threads", "1", "-i", str(path)]
            layout_xy.append(f"{44+496*j}_{row_y}")
    label_y = 250 + len(order) * 556 - 26
    labels.append(
        words(
            "三欄共用新版臉模。每列是同一個動作格，左中兩欄共用同一台相機。", 44, label_y, 24, MUTED
        )
    )
    # Explicit pixel origins keep the captions aligned with all six rows.
    filters.append(f"color=c={INK}:s=1560x{label_y+76}:d=0.04[base]")
    last = "base"
    for j, xy in enumerate(layout_xy):
        x, y = xy.split("_")
        filters.append(f"[{last}][{j}:v]overlay={x}:{y}[tile{j}]")
        last = f"tile{j}"
    filters.append("[" + last + "]" + ",".join(labels) + "[out]")
    subprocess.run(
        FF
        + inputs
        + [
            "-filter_complex_threads",
            "1",
            "-filter_complex",
            ";".join(filters),
            "-map",
            "[out]",
            "-frames:v",
            "1",
            "-q:v",
            "2",
            str(dest),
        ],
        check=True,
    )
    return dest


def frontal(work, folder):
    target = folder / "kanpai-toast-front.jpg"
    paths = sorted((work / "reel").glob("front-*.jpg"))
    if [p.name for p in paths] != [f"front-{n}-after-{ACCENT[n]:03}.jpg" for n in sorted(ORDER)]:
        raise ValueError("Expected one front-angle exposure for each actor")
    subprocess.run(
        FF
        + [
            "-pattern_type",
            "glob",
            "-i",
            str(work / "reel" / "front-*.jpg"),
            "-filter_threads",
            "1",
            "-vf",
            "tile=3x2:padding=4:margin=4:color=0x211f22",
            "-frames:v",
            "1",
            "-q:v",
            "1",
            str(target),
        ],
        check=True,
    )
    return target


def confirm(reel, guide):
    v, a = probe(reel)
    if not (
        v["width"] == v["height"] == 480
        and v["codec_name"] == "h264"
        and v["avg_frame_rate"] == "25/1"
        and v["pix_fmt"] == "yuv420p"
        and a["codec_name"] == "aac"
        and abs(float(a["duration"]) - COUNT / FPS) < 0.04
        and abs(float(v["duration"]) - COUNT / FPS) < 0.001
    ):
        raise ValueError("Native picture or soundtrack has changed")
    hashes = frame_hashes(reel)
    if len(hashes) != COUNT or len(set(hashes)) != COUNT:
        raise ValueError("Unexpected held or missing frame")
    check_picture(guide, COUNT * 2)
    if len(probe(guide)) != 1:
        raise ValueError("Unexpected audio")
    subprocess.run(FF + ["-i", str(reel), "-map", "0:a:0", "-f", "null", "-"], check=True)


def export(work, dest):
    dest.mkdir(exist_ok=True, parents=True)
    shots = collect(work)
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        folder = Path(tmp)
        action = clip(folder, shots)
        guide = comparison(work, folder, shots)
        board = proof(work, folder)
        front = frontal(work, folder)
        confirm(action, guide)
        info = dict(
            shot="28d",
            device="CPU",
            fps=FPS,
            samples=6,
            native_px=[480, 480],
            frames=COUNT,
            seconds=COUNT / FPS,
            music_seconds=[10.8, 19.92],
            art_sha256=digest(ART),
            music_source_sha256=digest(MUSIC),
            source_frames={n: [frames(n)[0], frames(n)[-1]] for n in ORDER},
            jpeg_sha256={p.name: digest(p) for p in shots},
            files={p.name: digest(p) for p in [action, guide, board, front]},
        )
        receipt = folder / "kanpai-toast.json"
        receipt.write_text(json.dumps(info, indent=2) + "\n")
        for p in (action, guide, board, front, receipt):
            p.replace(dest / p.name)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("dest", type=Path)
    args = p.parse_args()
    export(args.work, args.dest)
