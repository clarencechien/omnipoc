"""Create a progress or final contact sheet, separate from the film.

Every picture is read from its source in the timeline. Optional proof stills
are labelled and never contribute to the acceptance count.
"""

import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile

from edit import CAST, FF
from score import IDS, NAMES, BOUNDS, LENGTH, CASTING, TOTAL, FPS
from spool import accepted, digest

# First frame is numbered one within the shot.
PICKS = dict(
    zip(
        IDS,
        (
            184,
            96,
            46,
            92,
            62,
            35,
            53,
            93,
            45,
            117,
            59,
            97,
            76,
            87,
            64,
            93,
            16,
            76,
            112,
            98,
            51,
            42,
            95,
            105,
            61,
            143,
            96,
            18,
            43,
            83,
            118,
            106,
            20,
            36,
            101,
            29,
        ),
        strict=True,
    )
)
WIDTH, HEIGHT = 384, 216
DARK = "0x0e141c"
BG = "0x18212b"
TEXT = "0xfdf6eb"
GOLD = "0xf6bf71"
GREY = "0x99afc6"
GREEN = "0x84debf"
BASE = Path(os.getenv("KANPAI_FONTS", "/usr/share/fonts/opentype/noto"))


def words(content, x, y, size, color=TEXT):
    if any(ch in content for ch in "'%;:[]\\"):
        raise ValueError(content)
    return f"drawtext=fontfile={BASE/'NotoSansCJK-Bold.ttc'}:text='{content}':x={x}:y={y}:fontsize={size}:fontcolor={color}"


def line(x, y, w, h, color):
    return f"drawbox=x={x}:y={y}:w={w}:h={h}:color={color}:t=fill"


def plate(src, f, filters, dest):
    if src is None:
        inputs = ["-f", "lavfi", "-i", f"color=c={DARK}:s={WIDTH}x{HEIGHT}"]
    else:
        inputs = ["-ss", f"{(f-1)/FPS:.5f}", "-i", str(src)]
    subprocess.run(
        FF
        + inputs
        + [
            "-filter_threads",
            "1",
            "-vf",
            ",".join(filters),
            "-frames:v",
            "1",
            "-threads",
            "1",
            str(dest),
        ],
        check=True,
    )
    if not dest.exists():
        raise ValueError((src, f))


def select(work, shot, proofs, master):
    pick = PICKS[shot]
    n = LENGTH[shot]
    assert 1 <= pick <= n
    if master:
        return master, BOUNDS[shot][0] + pick, n
    if shot in CASTING:
        start = 0
        for k in CASTING:
            if shot == k:
                return CAST, start + pick, n
            start += LENGTH[k]
    done = accepted(work, shot)
    if done:
        # Nearest accepted frame in case a batch is still on the way.
        tick = min(done, key=lambda i: abs(pick - i))
        for p in sorted((work / "parts").glob(shot + "-*.json")):
            meta = json.loads(p.read_bytes())
            if meta["lo"] <= tick <= meta["hi"]:
                return p.with_suffix(".mp4"), tick - meta["lo"] + 1, len(done)
        raise ValueError(shot)
    if shot in proofs:
        path = work / "qa" / proofs[shot]
        meta = json.loads(path.with_suffix(".json").read_bytes())
        if meta["shot"] != shot or meta["sha256"] != digest(path):
            raise ValueError(path)
        return path, 1, 0
    return None, 1, 0


def tile(root, filters, output):
    output.parent.mkdir(exist_ok=True, parents=True)
    cmd = FF + [
        "-framerate",
        "1",
        "-i",
        str(root / "%02d.png"),
        "-vf",
        ",".join(filters),
        "-filter_threads",
        "1",
        "-frames:v",
        "1",
        "-threads",
        "1",
        "-q:v",
        "2",
        str(root / "board.jpg"),
    ]
    subprocess.run(cmd, check=True)
    output.write_bytes((root / "board.jpg").read_bytes())


def filmstrip(root, work, master, dest):
    for j, shot in enumerate(("01", "10", "27", "30b"), 1):
        src, f, n = select(work, shot, {}, master)
        if n < PICKS[shot]:
            raise ValueError("Missing frame for " + shot)
        plate(src, f, ["scale=512:288:flags=lanczos", "setsar=1"], root / f"{j:02d}.png")
    tile(root, [f"tile=4x1:padding=4:color={DARK}"], dest)


def overview(work, dest, proofs, master, strip=None):
    total = 0
    closed = 0
    tested = 0
    if master:
        meta = json.loads(master.with_suffix(".json").read_bytes())
        if not meta["master"] or meta["frames"] != TOTAL or digest(master) != meta["sha256"]:
            raise ValueError("Master is not the verified full conform")
    jpeg = {".jpg", ".jpeg"}
    if dest.suffix.lower() not in jpeg or (
        strip and (strip.suffix.lower() not in jpeg or strip.resolve() == dest.resolve())
    ):
        raise ValueError("Choose distinct JPEG destinations")
    if strip:
        with tempfile.TemporaryDirectory(dir=work) as tmp:
            filmstrip(Path(tmp), work, master, strip)
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        root = Path(tmp)
        for j, (k, title) in enumerate(zip(IDS, NAMES, strict=True)):
            src, f, n = select(work, k, proofs, master)
            total += n
            full = n == LENGTH[k]
            closed += int(full)
            tested += int(bool(src) and not n)
            status = "完成" if full else f"{n} / {LENGTH[k]}" if n else "試拍" if src else "待拍"
            tint = GREEN if full else GOLD if n else GREY
            filters = [
                f"scale={WIDTH}:{HEIGHT}:flags=lanczos",
                "setsar=1",
                f"pad=396:274:6:4:{DARK}",
                line(6, 220, 384, 45, BG),
                words(k, 19, 234, 18, GOLD),
                words(title, 67, 233, 19),
                words(status, "369-tw", 235, 16, tint),
            ]
            if n:
                filters.append(line(6, 265, max(2, 2 * round(192 * n / LENGTH[k])), 2, tint))
            if not src:
                filters.append(words("KANPAI    /    " + k, "(w-tw)/2", 112, 21, GREY))
            plate(src, f, filters, root / f"{j+1:02d}.png")
        output = dest.resolve()
        title = "乾杯クエスト"
        label = "全曲 3D 成片" if total == TOTAL else "3D 製作進度"
        overview = (
            f"驗收 {total:,} / {TOTAL:,} 格    ·    {closed} / 36 鏡    ·    {total/TOTAL:.1%}"
        )
        caption = (
            "1280 × 720    /    25 fps    /    197.60 秒"
            if not tested
            else f"另有 {tested} 鏡試拍，未計入驗收"
        )
        filters = [
            "tile=6x6",
            f"pad=2412:1812:18:136:{DARK}",
            words(title, 28, 32, 48),
            words(label, 382, 46, 29, GOLD),
            words(overview.replace("%", "％"), "w-tw-32", 31, 32),
            words(caption, "w-tw-32", 82, 22, GREY),
            line(28, 111, 823, 4, BG),
            line(28, 111, max(2, round(823 * total / TOTAL)), 4, GOLD),
        ]
        tile(root, filters, output)
        print(overview, caption)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--strip", type=Path, help="Four film frames for the project page")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--proofs", type=Path)
    mode.add_argument("--master", type=Path)
    args = p.parse_args()
    overview(
        args.work,
        args.dest,
        json.loads(args.proofs.read_bytes()) if args.proofs else {},
        args.master,
        args.strip,
    )
