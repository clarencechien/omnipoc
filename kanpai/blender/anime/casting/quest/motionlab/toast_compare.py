"""Same-frame comparison of 28d's six previous and revised side performances.

Use the individual camera exposures from toast_detail, and copy the sound of
the already approved side edit. The chart measures the rig in 3D. The
telephoto lens follows each hand, so the two shots differ in camera position.
"""

from pathlib import Path
import argparse
from functools import lru_cache
import json
import subprocess
import tempfile

from PIL import Image, ImageDraw, ImageFont

from toast_replay import ORDER, OFFSETS, COUNT, M, ACCENT, matched, receipt
from toast_view import NAMES
from cut_motion import COLOUR, FF, FPS, digest, frame_hashes, inspect, note, sound

DARK = "#18171b"
INK = "#fff4de"
BEFORE = "#fca980"
AFTER = "#7ee0c1"
FAINT = "#b7afac"
RULE = "#3f3838"


@lru_cache(maxsize=16)
def font(size, kind):
    if kind == "digits":
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", size)
    style = "Bold" if kind == "bold" else "Regular"
    return ImageFont.truetype(
        f"/usr/share/fonts/opentype/noto/NotoSansCJK-{style}.ttc", size, index=3
    )


def board(actor, samples, now, files):
    """1280 x 720. Compare two actual camera exposures with no skin warp."""
    card = Image.new("RGB", (1280, 720), DARK)
    draw = ImageDraw.Draw(card)

    def label(x, y, string, size, colour=INK, kind="bold", align="lm"):
        draw.text((x, y), string, anchor=align, font=font(size, kind), fill=colour)

    pos = ORDER.index(actor)
    i = ACCENT[actor] + OFFSETS[now]
    label(24, 37, "乾杯クエスト", 26, "#f1ce90")
    draw.line((208, 22, 208, 52), RULE, 2)
    label(230, 37, "舉杯時的手腕", 27)
    label(486, 38, f"{pos+1:02d} / 06", 18, FAINT, "digits")
    for j, n in enumerate(ORDER):
        x = 642 + 104 * j
        if actor == n:
            draw.rounded_rectangle((x, 16, x + 94, 60), radius=22, fill="#f6c582")
        label(
            x + 47,
            37,
            NAMES[n],
            22,
            DARK if actor == n else FAINT,
            "bold" if actor == n else "regular",
            "mm",
        )
    draw.line((24, 75, 1256, 75), RULE, 2)
    for j, (name, colour, filename) in enumerate(zip(("上一版", "本次"), (BEFORE, AFTER), files)):
        x = 24 + 624 * j
        angle = samples[j][now]
        draw.rounded_rectangle((x, 97, x + 6, 127), 3, fill=colour)
        label(x + 23, 111, name, 24, colour)
        label(x + 607, 112, f"{angle:.1f}°", 34, colour, "digits", "rm")
        with Image.open(filename) as raw:
            if raw.size != (1280, 720):
                raise ValueError("Expected a native 720p side take")
            card.paste(raw.convert("RGB").resize((608, 342), Image.Resampling.LANCZOS), (x, 144))
    # Static y limits across actors and versions. Only the cursor moves.
    label(24, 538, "前臂與手掌的夾角", 23)
    side = "右手" if actor in ("Bob", "Junior", "Lead") else "左手"
    label(24, 577, f"{side}持杯　原鏡第 {i} 格", 18, FAINT, "regular")

    def x(k):
        return 318 + 924 * k / (len(OFFSETS) - 1)

    def y(a):
        return 665 - 4.9 * a

    for height in (0, 10, 20, 30):
        label(301, y(height), f"{height}°", 17, FAINT, "digits", "rm")
        draw.line((x(0), y(height), x(len(OFFSETS) - 1), y(height)), RULE, 1)
    for j, (name, colour) in enumerate(zip(("上一版", "本次"), (BEFORE, AFTER))):
        base = 24 + j * 126
        draw.line((base, 635, base + 24, 635), colour, 4)
        label(base + 34, 634, name, 19, colour)
    label(x(0), 692, "抬杯", 17, FAINT, "regular")
    label(x(-OFFSETS.start), 692, "舉高", 17, FAINT, "regular", "mm")
    label(x(len(OFFSETS) - 1), 692, "停穩", 17, FAINT, "regular", "rm")
    x0 = x(-OFFSETS.start)
    for j in range(520, 666, 9):
        draw.line((x0, j, x0, j + 3), "#97867c", 1)
    # Render the plot at 2x so the moving circle and the two fine traces
    # stay readable as the hand slows down.
    layer = Image.new("RGBA", (1930, 348))
    strokes = ImageDraw.Draw(layer)
    mark = 2 * (x(now) - 300)
    strokes.line((mark, 10, mark, 332), "#fff0d9a6", width=3)
    for values, colour in zip(samples, (BEFORE, AFTER)):
        points = [(2 * (x(j) - 300), 2 * (y(v) - 505)) for j, v in enumerate(values)]
        strokes.line(points, colour, width=7, joint="curve")
        u, v = points[now]
        strokes.ellipse((u - 14, v - 14, u + 14, v + 14), fill=colour, outline=DARK, width=3)
    layer = layer.resize((965, 174), Image.Resampling.LANCZOS)
    card.paste(layer, (300, 505), layer)
    return card


def poses():
    raw = (M / "kanpai-izakaya-rig.html").read_text()
    return json.loads(raw.split("const data=", 1)[1].split(";\n", 1)[0])


def curves(rig, actor):
    frames = [ACCENT[actor] + k - 1 for k in OFFSETS]
    return tuple([row["m"][f][-1] for f in frames] for row in rig[actor]["takes"])


def inputs(stage, old, revised, audio):
    spec = json.loads((stage / "production.json").read_text())["settings"]
    rig = poses()
    edit = json.loads(audio.with_suffix(".json").read_text())
    if (
        edit["sha256"] != digest(audio)
        or edit["frames"] != COUNT
        or edit["soundtrack"] != sound(audio)
    ):
        raise ValueError("Side edit or soundtrack changed")
    result = {}
    used = set()
    samples = {}
    prior = {}
    for name in ORDER:
        prior[name] = []
        values = curves(rig, name)
        photos = []
        series = edit["sequence"][name]
        if (series["source_first"], series["source_last"]) != (
            ACCENT[name] + OFFSETS.start,
            ACCENT[name] + OFFSETS.stop - 1,
        ):
            raise ValueError("Different side edit")
        for j, k in enumerate(OFFSETS):
            i = ACCENT[name] + k
            paths = []
            for n, folder in enumerate((old, revised)):
                path, row = receipt(folder, name, i, before=n == 0)
                settings = row["settings"]
                matched(settings, spec, name, before=n == 0)
                if not n:
                    lens = (row["lens_mm"], row["filmback_mm"])
                    prior[name].append(row["sha256"])
                elif lens != (row["lens_mm"], row["filmback_mm"]):
                    raise ValueError(f"Unmatched lens {path}")
                elif row["sha256"] != series["side_frames"][j]:
                    raise ValueError(f"Side image differs from the published edit: {path}")
                if abs(row["deviation"] - values[n][j]) > 0.0007 or row["sha256"] in used:
                    raise ValueError(f"Unmatched or repeated pose {path}")
                used.add(row["sha256"])
                version = settings["version"]
                if samples.setdefault(version, settings["samples"]) != settings["samples"]:
                    raise ValueError("Mixed samples within a take")
                paths.append(path)
            photos.append(paths)
        result[name] = (values, photos)
    if samples["after"] != edit["samples"]:
        raise ValueError("Mismatched side take sampling")
    return result, samples, prior


def compare(stage, old, revised, audio, dest):
    sequences, samples, prior = inputs(stage, old, revised, audio)
    keys = ",".join(f"{i*len(OFFSETS)/FPS:.3f}" for i in range(len(ORDER)))
    dest.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        out = Path(tmp) / "pair.mp4"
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
            str(audio),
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
            "15",
            "-preset",
            "slow",
            "-force_key_frames",
            keys,
            *COLOUR,
            "-maxrate",
            "11500k",
            "-bufsize",
            "9000k",
            "-video_track_timescale",
            "12800",
            "-movflags",
            "+faststart",
            str(out),
        ]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as proc:
            for n, (values, photos) in sequences.items():
                for j, files in enumerate(photos):
                    proc.stdin.write(board(n, values, j, files).tobytes())
        if proc.returncode:
            raise subprocess.CalledProcessError(proc.returncode, command)
        inspect(out, 1280, 720, COUNT)
        if len(set(frame_hashes(out))) != COUNT or sound(out) != sound(audio):
            raise ValueError("Image count or sound mismatch")
        note(
            out,
            shot="28d",
            renderer="CYCLES",
            device="CPU",
            dimensions=[1280, 720],
            fps=FPS,
            frames=COUNT,
            actors=list(ORDER),
            before_frames=prior,
            samples=samples,
            metric="3D angle between forearm and wrist-to-mean-MCP. Each version tracks its own wrist with the same focal length.",
            source=digest(audio),
            soundtrack=sound(out),
            offsets=[OFFSETS.start, OFFSETS.stop - 1],
        )
        out.replace(dest)
        out.with_suffix(".json").replace(dest.with_suffix(".json"))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("stage", "old", "revised", "audio", "dest"):
        p.add_argument(key, type=Path)
    compare(**vars(p.parse_args()))
