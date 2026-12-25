"""Side-by-side wrist and pad study, using the last two reviewed edits.

Use decoded video so an artist can rebuild this without the older Blender
cache. Each pair uses the same source frame and the same actor. Each camera
follows the wrist of its own performance. Apply one fixed crop to both.
"""

import argparse
import json
from contextlib import contextmanager
from pathlib import Path
import subprocess
import tempfile

import numpy as np
from PIL import Image, ImageDraw

from cut_motion import FPS, FF, COLOUR, note, inspect, digest, sound, frame_hashes
from toast_replay import ORDER, OFFSETS, COUNT, M, ACCENT
from toast_compare import font, NAMES

PREVIOUS = M / "kanpai-izakaya-hands.mp4"
COAL = "#14232b"
RULE = "#344751"
TEXT = "#fff7e9"
BEFORE = "#f9ba91"
AFTER = "#8ce1cb"
DIM = "#b8cace"
FINGERS = ("拇指", "食指", "中指", "無名指", "小指")


def verify_clip(path):
    receipt = json.loads(path.with_suffix(".json").read_text())
    inspect(path, 1280, 720, COUNT)
    if (
        receipt["sha256"] != digest(path)
        or receipt["soundtrack"] != sound(path)
        or receipt["samples"] != 28
        or receipt["shutter"] != 126
        or receipt["device"] != "CPU"
        or receipt["fps"] != FPS
        or receipt["frames"] != COUNT
    ):
        raise ValueError(("Unexpected side exposure", path))
    for j, name in enumerate(ORDER):
        cut = receipt["sequence"][name]
        if [cut[k] for k in ("source_first", "source_last", "cut_first", "cut_last")] != [
            ACCENT[name] + OFFSETS[0],
            ACCENT[name] + OFFSETS[-1],
            j * 45 + 1,
            (j + 1) * 45,
        ]:
            raise ValueError(("Wrong side sequence", name))
    return receipt


def verify_motion(data, left, right):
    if data["fps"] != FPS or data["frames"] != 146 or set(data["actors"]) != set(ORDER):
        raise ValueError("Source timebase or cast changed")
    for name in ORDER:
        actor = data["actors"][name]
        if actor["accent"] != ACCENT[name]:
            raise ValueError((name, "accent"))
        for key, clip in (("previous", left), ("current", right)):
            series = clip["sequence"][name]
            angles = np.array([actor[key][actor["accent"] + k - 1][0] for k in OFFSETS])
            for metric, v in [("peak_angle_deg", angles.max()), ("accent_angle_deg", angles[32])]:
                if abs(series[metric] - v) > 0.00011:
                    raise ValueError((name, key, metric, v))
        for k in ("normal_N", "area_mm2"):
            values = np.array(actor[k])
            if values.shape != (146, 7) or not np.isfinite(values).all() or values.min() <= 0:
                raise ValueError((name, k))
            if k == "normal_N" and values[:, 2:].max() > 60:
                raise ValueError((name, "change the shared force scale"))


def board(name, actor, offset, images):
    card = Image.new("RGB", (1280, 720), COAL)
    pen = ImageDraw.Draw(card)

    def write(x, y, s, size, colour=TEXT, kind="bold", anchor="lm"):
        pen.text((x, y), s, font=font(size, kind), fill=colour, anchor=anchor)

    slot = ORDER.index(name)
    frame = ACCENT[name] + offset
    j = frame - 1
    write(25, 35, "乾杯クエスト", 25, "#ebbf80")
    pen.line((213, 19, 213, 52), RULE, 2)
    write(237, 34, f"握杯時的出力　{slot+1} / 6　{NAMES[name]}", 26)
    hand = "右手" if actor["side"] == ".R" else "左手"
    write(1251, 34, f"{hand}　居酒屋第 {frame:03} 格", 20, DIM, "regular", "rm")
    for n, image in enumerate(images):
        x = 16 + 630 * n
        # Preserve the real silhouette. Both pictures use the same
        # actor-dependent window without tracking or image deformation.
        left = 190 if actor["side"] == ".L" else 240
        crop = image.crop((left, 99, left + 850, 649))
        card.paste(crop.resize((618, 400), Image.Resampling.LANCZOS), (x, 72))
        mode = "current" if n else "previous"
        hue = AFTER if n else BEFORE
        angle, _, height = actor[mode][j][:3]
        write(x + 8, 501, "這次" if n else "上版", 24, hue)
        write(x + 131, 500, f"手腕偏折 {angle:4.2f}°", 22)
        write(x + 365, 500, f"肩膀上抬 {height:4.1f} mm", 22)
    pen.line((23, 532, 1256, 532), RULE, 2)
    write(25, 579, "新版指腹", 24, AFTER)
    write(25, 622, "推算握力", 19, DIM, "regular")
    write(25, 665, "接觸面積", 19, DIM, "regular")
    for k, label in enumerate(FINGERS):
        x = 185 + 218 * k
        force = actor["normal_N"][j][2 + k]
        patch = actor["area_mm2"][j][2 + k]
        write(x, 577, label, 22)
        write(x + 184, 577, f"{force:.1f} N", 21, AFTER, "digits", "rm")
        pen.rounded_rectangle((x, 614, x + 184, 624), 5, RULE)
        pen.rounded_rectangle((x, 614, x + round(force * 184 / 60), 624), 5, AFTER)
        write(x + 184, 662, f"{patch:.1f} mm²", 20, DIM, "regular", "rm")
    for n in range(6):
        l = 17 + n * 209
        width = 202
        pen.rectangle((l, 705, l + width, 709), RULE)
        if n <= slot:
            progress = 1 if n < slot else (offset - OFFSETS[0] + 1) / len(OFFSETS)
            pen.rectangle((l, 705, l + int(progress * width), 709), AFTER)
    return card


@contextmanager
def decoder(path):
    command = [
        *FF,
        "-threads",
        "1",
        "-i",
        str(path),
        "-map",
        "0:v:0",
        "-an",
        "-filter_threads",
        "1",
        "-vf",
        "scale=in_color_matrix=bt709:in_range=tv:out_range=full,format=rgb24",
        "-f",
        "rawvideo",
        "-threads",
        "1",
        "pipe:1",
    ]
    with subprocess.Popen(command, stdout=subprocess.PIPE) as process:

        def frame():
            raw = process.stdout.read(1280 * 720 * 3)
            if len(raw) != 1280 * 720 * 3:
                raise ValueError(("Missing frame", path))
            return Image.frombytes("RGB", (1280, 720), raw)

        try:
            yield frame
            if process.stdout.read(1) or process.wait():
                raise ValueError(("Unexpected end of stream", path))
        finally:
            process.stdout.close()


def compare(tracks, older, current, dest, proof=None):
    data = json.loads(tracks.read_text())
    left, right = verify_clip(older), verify_clip(current)
    verify_motion(data, left, right)
    keys = ",".join(f"{i*len(OFFSETS)/FPS:.3f}" for i in range(len(ORDER)))
    dest.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        target = Path(tmp) / "two.mp4"
        command = [
            *FF,
            "-f",
            "rawvideo",
            "-pixel_format",
            "rgb24",
            "-video_size",
            "1280x720",
            "-framerate",
            str(FPS),
            "-i",
            "pipe:0",
            "-i",
            str(current),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:a",
            "copy",
            "-map_metadata",
            "-1",
            "-map_chapters",
            "-1",
            "-vf",
            "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1",
            "-filter_threads",
            "1",
            "-c:v",
            "libx264",
            "-threads",
            "3",
            "-g",
            "48",
            "-crf",
            "14",
            "-preset",
            "slow",
            "-force_key_frames",
            keys,
            *COLOUR,
            "-maxrate",
            "12500k",
            "-bufsize",
            "11500k",
            "-video_track_timescale",
            "12800",
            "-movflags",
            "+faststart",
            str(target),
        ]
        with decoder(older) as a, decoder(current) as b, subprocess.Popen(
            command, stdin=subprocess.PIPE
        ) as proc:
            for name in ORDER:
                actor = data["actors"][name]
                for offset in OFFSETS:
                    card = board(name, actor, offset, (a(), b()))
                    if proof is not None and offset == 0:
                        proof.mkdir(exist_ok=True, parents=True)
                        card.save(proof / (name + ".jpg"), quality=95, subsampling=0)
                    proc.stdin.write(card.tobytes())
        if proc.returncode:
            raise subprocess.CalledProcessError(proc.returncode, command)
        inspect(target, 1280, 720, COUNT)
        if len(set(frame_hashes(target))) != COUNT or sound(target) != sound(current):
            raise ValueError("Incorrect frame count or sound")
        note(
            target,
            frames=COUNT,
            fps=FPS,
            dimensions=[1280, 720],
            order=ORDER,
            same_frames=True,
            source=[left["sha256"], right["sha256"]],
            tracks=digest(tracks),
            presentation="Two independent tracking cameras. One fixed crop per hand side. Force scale 0 to 60 N.",
            soundtrack=sound(target),
        )
        target.replace(dest)
        target.with_suffix(".json").replace(dest.with_suffix(".json"))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("tracks", "current", "dest"):
        p.add_argument(arg, type=Path)
    p.add_argument("--previous", type=Path, default=PREVIOUS)
    p.add_argument("--proof", type=Path)
    args = p.parse_args()
    compare(args.tracks, args.previous, args.current, args.dest, args.proof)
