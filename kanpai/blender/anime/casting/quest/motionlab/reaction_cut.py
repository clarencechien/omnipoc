"""Conform the six new Cycles cameras. Compare the two common welcome ranges."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

D = Path(__file__).resolve().parent
sys.path[:0] = [str(D), str(D.parent)]
from xr_acting import CUTS
from reaction_gpu import spans
from score import FPS
from edit import FF, MUSIC, check_picture, sound, frame_hashes, probe
from spool import digest, key, check
from board import words, line, BASE

FIRST = 270
GIRLS = ("Bob", "Pony")


def parts(folder, names, retakes=()):
    paths = []
    labels = {}
    order = []
    for name in names:
        lo, hi = CUTS[name]
        take = name + "-retake" if name in retakes else name
        info = dict(
            take=take,
            first=len(order) + 1,
            source=[lo, hi],
            parts=[],
            spp=None,
            hair_pairs=0,
            max_after_um=0,
            above_50um=0,
        )
        for start, end in spans(name):
            p = folder / take / "parts" / (key("03", start, end) + ".mp4")
            meta = json.loads(p.with_suffix(".json").read_bytes())
            check(p, meta, "03", start, end, 20, "gpu")
            if info.setdefault("bundle", meta["bundle"]) != meta["bundle"]:
                raise ValueError("Two builds mixed in a single performance")
            if not info["spp"]:
                info["spp"] = meta["spp"]
            for row in meta["frames"]:
                if row["portrait"] != name or row["draft"]:
                    raise ValueError("Wrong take")
                hair = row["hair"][name]
                if hair["frame"] != row["index"]:
                    raise ValueError("Hair timing")
                info["above_50um"] += hair["over_50um"]
                info["max_after_um"] = max(info["max_after_um"], hair["peak_after_um"])
                info["hair_pairs"] += hair["audit_pairs"]
            info["parts"].append(meta["sha256"])
            paths.append(p.resolve())
            order.extend(frame_hashes(p))
        if not info["hair_pairs"] or info["above_50um"]:
            raise ValueError("Check hair before cutting " + name)
        info["last"] = len(order)
        if info["last"] - info["first"] != hi - lo:
            raise ValueError("Cut length")
        labels[name] = info
    return paths, order, labels


def audio_range(count):
    if count < 1 or FIRST + count > 498:
        raise ValueError("Instrumental range exceeded")
    start = FIRST / FPS
    end = start + count / FPS
    return (
        f"[1:a]atrim={start}:{end},asetpts=PTS-STARTPTS,"
        f"afade=t=in:d=0.035,afade=t=out:st={(count/FPS-.058):.3f}:d=0.058[m]"
    )


def render(folder, out, names, retakes=()):
    paths, order, labels = parts(folder, names, retakes)
    count = len(order)
    with tempfile.TemporaryDirectory(dir=out.parent) as td:
        wd = Path(td)
        # Safe, ASCII local links. No source string is parsed as concat syntax.
        for i, p in enumerate(paths):
            (wd / f"{i}.mp4").symlink_to(p)
        (wd / "sequence").write_text("".join(f"file '{i}.mp4'\n" for i in range(len(paths))))
        dest = wd / "reel.mp4"
        cmd = FF + [
            "-f",
            "concat",
            "-safe",
            "1",
            "-i",
            "sequence",
            "-i",
            str(MUSIC),
            "-filter_complex",
            audio_range(count),
            "-map",
            "0:v",
            "-map",
            "[m]",
            "-map_chapters",
            "-1",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "256k",
            "-ar",
            "48000",
            "-movflags",
            "+faststart",
            str(dest),
        ]
        subprocess.run(cmd, check=True, cwd=wd)
        keys = check_picture(dest, count)
        if frame_hashes(dest) != order or len(set(order)) != count:
            raise ValueError("Missing, frozen or reordered frames")
        streams = probe(dest)
        if (
            len(streams) != 2
            or streams[1]["channels"] != 2
            or abs(float(streams[1]["duration"]) - count / FPS) > 0.001
        ):
            raise ValueError("Audio timing")
        rows = dict(
            frames=count,
            fps=FPS,
            music_start_frame=FIRST,
            music_end_exclusive=FIRST + count,
            cuts=labels,
            sound=sound(dest),
            keyframes=sorted(keys),
            sha256=digest(dest),
            bytes=dest.stat().st_size,
        )
        dest.replace(out)
    return rows


def common():
    # The earlier two-shot pilot changed cameras at source frame 49.
    left, right = CUTS["Bob"], CUTS["Pony"]
    bob = left[1] - left[0] + 1
    return [(left[0] - 1, 0, 49 - left[0]), (48, bob + 49 - right[0], right[1] - 48)]


def compare(reel, out):
    old = D.parent / "lab" / "welcome.mp4"
    if digest(old) != json.loads(old.with_suffix(".json").read_bytes())["sha256"]:
        raise ValueError(old)
    meta = json.loads(reel.with_suffix(".json").read_bytes())
    if digest(reel) != meta["sha256"] or list(meta["cuts"])[:2] != list(GIRLS):
        raise ValueError("Expected the new welcome pair at the head of the edit")
    filt = []
    n = 0
    # The wide pilot includes the upper torso. A single uniform scale
    # brings eye size closer to the new close-up. No motion tracking.
    crops = [
        ["scale=1600:900:flags=lanczos,crop=640:572:730:66", "crop=640:572:524:26"],
        ["scale=1600:900:flags=lanczos,crop=640:572:180:60", "crop=640:572:68:26"],
    ]
    for j, (a, b, count) in enumerate(common()):
        n += count
        for k, src in enumerate([a, b]):
            filt.append(
                f"[{k}:v]trim=start_frame={src}:end_frame={src+count},setpts=PTS-STARTPTS,{crops[j][k]}[r{j}{k}]"
            )
        filt.append(f"[r{j}0][r{j}1]hstack=shortest=1[p{j}]")
    style = [
        "pad=1280:720:0:86:color=0x211d21",
        line(638, 86, 4, 572, "0x211d21"),
        words("上次試拍", 30, 22, 28, "0xf6d4ac"),
        words("畫面放大 1.25 倍", 192, 25, 23),
        words("新版", 672, 22, 28, "0x9ce1be"),
        words("眼神、臉頰與嘴角", 775, 25, 23),
        words("乾杯クエスト     /     同一動作格     ·     0.5 倍速", 30, 673, 21),
        f"drawtext=fontfile={BASE/'NotoSansCJK-Bold.ttc'}:text='短髮':x=1050:y=674:fontsize=22:fontcolor=white:enable='lt(n,38)'",
        f"drawtext=fontfile={BASE/'NotoSansCJK-Bold.ttc'}:text='馬尾':x=1050:y=674:fontsize=22:fontcolor=white:enable='gte(n,38)'",
        f"drawtext=fontfile={BASE/'NotoSansCJK-Bold.ttc'}:text='%{{eif\\:n+11\\:d\\:3}}':x=1130:y=671:fontsize=27:fontcolor=0x9ce1be",
        "settb=1/25,setpts=2*N,tpad=stop_mode=clone:stop=1,fps=25:round=near",
    ]
    filt.append("[p0][p1]concat=n=2:v=1:a=0," + ",".join(style) + "[v]")
    subprocess.run(
        FF
        + [
            "-i",
            str(old),
            "-i",
            str(reel),
            "-filter_complex_threads",
            "2",
            "-filter_complex",
            ";".join(filt),
            "-map",
            "[v]",
            "-frames:v",
            str(2 * n),
            "-an",
            "-c:v",
            "libx264",
            "-threads",
            "3",
            "-crf",
            "14",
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
            str(out),
        ],
        check=True,
    )
    check_picture(out, n * 2)
    return dict(
        old=digest(old),
        new=meta["sha256"],
        clock=common(),
        crop_filters=crops,
        fps=FPS,
        frames=n * 2,
        sha256=digest(out),
        bytes=out.stat().st_size,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("src", type=Path)
    p.add_argument("out", type=Path)
    opt = p.add_mutually_exclusive_group()
    opt.add_argument("--pair", action="store_true")
    opt.add_argument("--compare", action="store_true")
    p.add_argument("--retake", action="append", choices=CUTS, default=[])
    args = p.parse_args()
    if args.retake and (args.compare or (args.pair and set(args.retake) - set(GIRLS))):
        p.error("Retake must refer to a camera included in this cut")
    target = args.out.resolve()
    if target.suffix != ".mp4" or target.exists() or target.with_suffix(".json").exists():
        p.error("Choose a new MP4 path")
    obj = (
        compare(args.src, target)
        if args.compare
        else render(args.src, target, GIRLS if args.pair else CUTS, args.retake)
    )
    target.with_suffix(".json").write_text(json.dumps(obj, indent=2, allow_nan=False) + "\n")
    print(target, obj["frames"], obj["bytes"])
