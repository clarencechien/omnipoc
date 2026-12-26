"""Pair the real 28d side takes with the captured muscle and contact surfaces.

This half-speed study can be made directly from the released ZIP and MP4.
The browser and this cut use the same CPU renderer. No Blender caches required.
"""

import argparse
import base64
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import zipfile

from PIL import Image, ImageDraw

from grip_compare import (
    COUNT,
    COLOUR,
    FF,
    FINGERS,
    ORDER,
    OFFSETS,
    ACCENT,
    NAMES,
    M,
    decoder,
    digest,
    font,
    frame_hashes,
    note,
    verify_clip,
)

PANEL = (460, 230)
INK = "#fcf3dc"
PAPER = "#10202a"
DIM = "#b0c8ce"
TEAL = "#92e4d7"
GOLD = "#f9c979"
YELLOW = "#ffe135"
RULE = "#39515a"


def capture(review):
    """Read data only. No client code from the archive is executed."""
    with zipfile.ZipFile(review) as package:
        content = package.read("kanpai-grip.html")
    marker = b'<script type="application/json" id="capture">'
    if content.count(marker) != 1:
        raise ValueError("Invalid review data")
    return json.loads(content.split(marker, 1)[1].split(b"</script>", 1)[0])


@contextmanager
def panels(actor, frames):
    meta = actor["meta"]
    payload = actor["payload"]
    if hashlib.sha256(base64.b64decode(payload, validate=True)).hexdigest() != meta["sha256"]:
        raise ValueError("Altered surface stream")
    width, height = (v * 2 for v in PANEL)
    params = dict(
        meta=meta,
        payload=payload,
        frames=frames,
        centers=actor["post_mm"],
        width=width,
        height=height,
    )
    command = ["node", str(M / "grip_panels.cjs")]
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as worker:

        def plate():
            raw = worker.stdout.read(width * height * 4)
            if len(raw) != width * height * 4:
                raise ValueError("Incomplete mesh projection")
            return Image.frombytes("RGBA", (width, height), raw).resize(
                PANEL, Image.Resampling.LANCZOS
            )

        try:
            with worker.stdin:
                worker.stdin.write(json.dumps(params, separators=(",", ":")).encode())
            yield lambda: (plate(), plate())
            if worker.stdout.read(1) or worker.wait():
                raise ValueError("Mismatched number of projections")
        finally:
            worker.stdout.close()


def compose(name, actor, k, photo, plates):
    """At each beat show the loaded skin and the pressure footprint at 1:1 displacement."""
    when = ACCENT[name] + k
    now = when - 1
    index = k - OFFSETS[0]
    slot = ORDER.index(name)
    side = actor["side"]
    card = Image.new("RGB", (1280, 720), PAPER)
    draw = ImageDraw.Draw(card)

    def label(x, y, value, size=21, color=INK, anchor="lm", weight="bold"):
        draw.text((x, y), value, anchor=anchor, fill=color, font=font(size, weight))

    def key(x, y, color, value):
        draw.ellipse((x, y - 5, x + 10, y + 5), fill=color)
        label(x + 17, y, value, 18, DIM, "lm", "regular")

    label(24, 39, "乾杯クエスト", 25, GOLD)
    draw.line((206, 21, 206, 57), RULE, 2)
    hand = "左手" if side == ".L" else "右手"
    label(230, 38, f"{slot+1:02d} / 06　{NAMES[name]}・{hand}", 26)
    label(775, 40, f"半速　居酒屋第 {when:03d} 格", 20, DIM, "rm", "regular")
    card.paste(photo.resize((752, 423), Image.Resampling.LANCZOS), (24, 76))
    draw.line((796, 24, 796, 688), RULE, 2)
    label(24, 536, "手腕偏折", 23)
    label(143, 536, f'{actor["current"][now][0]:.2f}°', 24, TEAL, "lm", "digits")
    label(412, 536, "肩膀升降", 23)
    label(533, 536, f'{actor["current"][now][2]:.1f} mm', 23, TEAL, "lm", "digits")
    for x, key_id, low, high in ((26, 0, 0, 10), (414, 2, -3, 26)):
        chart = Image.new("RGB", (366 * 3, 106 * 3), PAPER)
        pen = ImageDraw.Draw(chart)
        w = 346
        first = actor["accent"] + OFFSETS.start - 1
        for track, c in (("previous", "#8aa3b0"), ("current", TEAL)):
            values = [r[key_id] for r in actor[track][first : first + len(OFFSETS)]]
            if min(values) < low or max(values) > high:
                raise ValueError((name, "out of chart range", values))
            points = [
                (
                    30 + round(3 * w * i / (len(values) - 1)),
                    round(288 - 258 * (v - low) / (high - low)),
                )
                for i, v in enumerate(values)
            ]
            px, py = points[index]
            if track == "previous":
                pen.line((30, 288, 30 + w * 3, 288), RULE, 3)
                pen.line((px, 27, px, 288), RULE, 5)
            pen.line(points, c, 8 if track == "current" else 5, joint="curve")
            pen.ellipse((px - 15, py - 15, px + 15, py + 15), fill=c, outline=PAPER, width=3)
        card.paste(chart.resize((366, 106), Image.Resampling.LANCZOS), (x - 10, 557))
    key(24, 677, "#8aa3b0", "上版")
    key(104, 677, TEAL, "這次")
    label(776, 677, "每段 45 格，圓點對應當前畫面", 18, DIM, "rm", "regular")

    label(819, 39, "肌肉帶動的皮膚", 23)
    key(1042, 40, "#f78b66", "隆起")
    key(1120, 40, "#60b4e2", "內凹")
    label(1260, 40, "±1.5 mm", 16, DIM, "rm", "digits")
    for image, y in zip(plates, (72, 424)):
        card.paste(image, (811, y), image)
    forearm, _, palm, _ = actor["skin_mm"][now]
    label(819, 324, "手掌", 21)
    label(885, 324, f"{palm:.2f} mm", 21, TEAL, "lm", "digits")
    label(1052, 324, "前臂", 21)
    label(1118, 324, f"{forearm:.2f} mm", 21, TEAL, "lm", "digits")
    draw.line((819, 357, 1258, 357), RULE, 2)
    label(819, 393, "杯把接觸面", 23)
    key(1042, 394, YELLOW, "透視指腹與掌墊")
    forces = actor["normal_N"][now][2:]
    base = 823 if side == ".R" else 1050
    for j, (digit, value) in enumerate(zip(FINGERS, forces)):
        y = 454 + j * 41
        label(base, y, digit, 19)
        label(base + 196, y, f"{value:.1f} N", 19, YELLOW, "rm", "digits")
        draw.line((base, y + 16, base + 196, y + 16), RULE, 3)
        draw.line((base, y + 16, base + round(196 * value / 60), y + 16), GOLD, 3)
    label(819, 677, "指腹法向力估值", 18, DIM, "lm", "regular")
    label(1257, 677, "0 – 60 N", 18, DIM, "rm", "digits")

    for part in range(len(ORDER)):
        x = 24 + 207 * part
        draw.rectangle((x, 703, x + 199, 706), fill=RULE)
        if part <= slot:
            filled = 1 if part < slot else (index + 1) / len(OFFSETS)
            draw.rectangle((x, 703, x + round(199 * filled), 706), fill=GOLD)
    return card


def verify_pair(review, current):
    """Match both views to the same character, pose, and production caches."""
    from grip_compare import verify_motion

    clip = verify_clip(current)
    meta = json.loads(review.with_suffix(".json").read_text())
    if digest(review) != meta["sha256"] or meta["side_frames"] != COUNT:
        raise ValueError("Expected the six-actor review with side photographs")
    traces = json.loads((M / "grip-tracks.json").read_text())
    geometry = json.loads((M / "grip-geometry.json").read_text())
    previous = json.loads((M / "kanpai-izakaya-hands.json").read_text())
    verify_motion(traces, previous, clip)
    data = capture(review)
    for name in ORDER:
        player = data["cast"][name]
        if (
            player["meta"] != meta["actors"][name]
            or player["meta"]["pads_sha256"] != geometry["photography"]["settings"]["pads"][name]
            or player["side_first"] != clip["sequence"][name]["source_first"]
            or len(player["photos"]) != len(OFFSETS)
            or any(player[k] != v for k, v in traces["actors"][name].items())
        ):
            raise ValueError((name, "Different skin, animation or range"))
    return clip, meta, data["cast"]


def encode(target, count):
    return [
        *FF,
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        "1280x720",
        "-framerate",
        "25",
        "-i",
        "pipe:0",
        "-an",
        "-frames:v",
        str(count),
        "-filter_threads",
        "1",
        "-vf",
        "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-crf",
        "14",
        "-preset",
        "medium",
        "-g",
        str(len(OFFSETS)),
        "-sc_threshold",
        "0",
        *COLOUR,
        "-video_track_timescale",
        "12800",
        "-movflags",
        "+faststart",
        str(target),
    ]


def study(review, current, dest, proof=None):
    from grip_edit import half_speed

    clip, meta, cast = verify_pair(review, current)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as scratch:
        source = Path(scratch) / "realtime.mp4"
        target = Path(scratch) / "slow.mp4"
        command = encode(source, COUNT)
        with decoder(current) as read, subprocess.Popen(command, stdin=subprocess.PIPE) as writer:
            for name in ORDER:
                actor = cast[name]
                with panels(actor, [ACCENT[name] + k for k in OFFSETS]) as render:
                    for k in OFFSETS:
                        image = compose(name, actor, k, read(), render())
                        if proof and k == 0:
                            proof.mkdir(parents=True, exist_ok=True)
                            image.save(proof / (name + ".jpg"), quality=94, subsampling=0)
                        writer.stdin.write(image.tobytes())
                print("CUT", name, flush=True)
        if writer.returncode:
            raise subprocess.CalledProcessError(writer.returncode, command)
        if len(set(frame_hashes(source))) != COUNT:
            raise ValueError("Missing or duplicate frames")
        half_speed(source, target)
        note(
            target,
            frames=COUNT,
            order=ORDER,
            fps=12.5,
            duration=COUNT / 12.5,
            audio=False,
            dimensions=[1280, 720],
            source_sha256=clip["sha256"],
            review_sha256=meta["sha256"],
            tracks=digest(M / "grip-tracks.json"),
            device="CPU",
            panels=[
                "side camera",
                "muscle displacement before post correction",
                "projected final contact",
            ],
            support_samples=COUNT * 7,
            checks=[
                "same poses",
                "seven projected contacts per frame",
                "same decoded frames at double presentation times",
            ],
        )
        target.replace(dest)
        target.with_suffix(".json").replace(dest.with_suffix(".json"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("review", "current", "dest"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--proof", type=Path)
    options = parser.parse_args()
    study(options.review, options.current, options.dest, options.proof)
