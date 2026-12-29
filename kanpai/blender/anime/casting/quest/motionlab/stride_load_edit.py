"""A matched side study. Play every pose once in real time and again at 1/3 speed."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

FPS, COUNT = 25, 72
COLOURS = ("F5CF95", "77E4CE")
NAMES = ("A    正片步態", "B    接地後再屈膝")
DARK = "0x10242E"


def read(path):
    return json.loads(path.read_text())


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def stamp(i):
    cs = i * 4
    return f"0:{cs//6000:02}:{cs//100%60:02}.{cs%100:02}"


def caption(data, f, mode):
    steps = data["before"]["response"]["landings"]
    prior = [v for v in steps if v["frame"] <= f]
    event = prior[-1] if prior else steps[0]
    if mode == "still":
        event = next(v for v in steps if v["frame"] == 37)
    foot = event["foot"] if prior or mode == "still" else (".R" if event["foot"] == ".L" else ".L")
    side = "左" if foot == ".L" else "右"
    elapsed = f - event["frame"]
    if elapsed < 0 and mode != "still":
        action = side + "腳支撐"
    else:
        action = side + "腳著地" + ("前" if elapsed < 0 else "後") + f" {abs(elapsed)} 格"
        if elapsed == 0:
            action = side + "腳著地"
    for j, key in enumerate(("before", "after")):
        row = data[key]
        knee = row["knee_deg"][foot][f - 1]
        height = (row["height_mm"][f - 1] - 3.5) * 0.1
        yield (640 * j + 28, 32, 31, COLOURS[j], NAMES[j])
        yield (640 * j + 28, 689, 25, "F4F5EF", action)
        yield (640 * j + 222, 689, 26, COLOURS[j], f"{side}膝  {knee:.1f}°")
        yield (640 * j + 403, 689, 24, "F4F5EF", f"骨盆高  {height:.1f} cm")
    yield (450, 32, 24, "C9DADB", f"第 {f:02} 格")
    title = {"slow": "1/3 倍速", "normal": "正常速度", "still": "主角  30a"}
    yield (1108, 32, 24, "C9DADB", title[mode])


def labels(path, data, timeline):
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1280
PlayResY: 720
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709
[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: UI,Noto Sans CJK TC,26,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,0,0,4,0,0,0,1
[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    output = [header]
    for n, (f, mode) in enumerate(timeline):
        for x, y, size, rgb, txt in caption(data, f, mode):
            bgr = rgb[4:6] + rgb[2:4] + rgb[:2]
            tag = rf"{{\pos({x},{y})\fs{size}\c&H{bgr}&}}"
            output.append(f"Dialogue: 0,{stamp(n)},{stamp(n+1)},UI,,0,0,0,,{tag}{txt}\n")
    path.write_text("".join(output))


def edit(folder, report, out, still=False):
    setup = read(folder / "setup.json")
    doc = read(report)
    if any(setup["poses"][key]["pose"] != doc[key]["pose"] for key in ("before", "after")):
        raise ValueError("Different motion on plates and labels")
    if setup["dimensions"] != [1280, 720] or setup["device"] != "CPU":
        raise ValueError("Expected native CPU plates")
    if out.exists() or out.suffix != (".jpg" if still else ".mp4"):
        raise ValueError("Choose a new output")
    out.parent.mkdir(exist_ok=True, parents=True)
    sequence = [
        (f, m)
        for m, r in (("normal", 1), ("slow", 3))
        for f in range(1, COUNT + 1)
        for _ in range(r)
    ]
    if still:
        sequence = [(36, "still"), (39, "still")]
    with TemporaryDirectory() as work:
        root = Path(work)
        labels(root / "labels.ass", doc, sequence)
        vf = (
            "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1,"
            f"drawbox=x=639:y=0:w=2:h=720:c={DARK}@0.48:t=fill,"
            f"drawbox=x=0:y=0:w=1280:h=62:c={DARK}:t=fill,"
            f"drawbox=x=0:y=660:w=1280:h=60:c={DARK}:t=fill,"
            "drawbox=x=639:y=10:w=2:h=42:c=0x396370:t=fill,"
            "drawbox=x=639:y=669:w=2:h=42:c=0x396370:t=fill,ass=labels.ass"
        )
        cmd = [
            "ffmpeg",
            "-v",
            "error",
            "-xerror",
            "-n",
            "-nostdin",
            "-threads",
            "1",
            "-filter_threads",
            "1",
            "-f",
            "image2pipe",
            "-framerate",
            "25",
            "-vcodec",
            "png",
            "-i",
            "pipe:0",
            "-vf",
        ]
        if still:
            cmd.extend(
                [
                    vf + ",tile=1x2,scale=out_color_matrix=bt601:out_range=full,format=yuvj444p",
                    "-frames:v",
                    "1",
                    "-q:v",
                    "2",
                ]
            )
        else:
            cmd.extend(
                [
                    vf,
                    "-c:v",
                    "libx264",
                    "-crf",
                    "11",
                    "-preset",
                    "fast",
                    "-threads",
                    "2",
                    "-colorspace",
                    "bt709",
                    "-color_primaries",
                    "bt709",
                    "-color_trc",
                    "bt709",
                    "-color_range",
                    "tv",
                    "-movflags",
                    "+faststart",
                ]
            )
        cmd.append(str(out.resolve()))
        with subprocess.Popen(cmd, stdin=subprocess.PIPE, cwd=root) as p:
            for f, _ in sequence:
                p.stdin.write((folder / f"{f:04d}.png").read_bytes())
            p.stdin.close()
            if p.wait():
                raise ValueError("Side comparison failed")
    if not still:
        stats = json.loads(
            subprocess.check_output(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-count_frames",
                    "-show_streams",
                    "-of",
                    "json",
                    str(out),
                ]
            )
        )["streams"]
        if (
            len(stats) != 1
            or int(stats[0]["nb_read_frames"]) != len(sequence)
            or stats[0]["avg_frame_rate"] != "25/1"
        ):
            raise ValueError("Dropped comparison frames")
        meta = dict(
            setup=setup,
            motion=doc,
            sha256=digest(out),
            frames=len(sequence),
            normal_frames=72,
            third_speed_frames=216,
            plate_sha256=[digest(folder / f"{f:04d}.png") for f in range(1, COUNT + 1)],
        )
        out.with_suffix(".json").write_text(json.dumps(meta, allow_nan=False, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("folder", "report", "out"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--still", action="store_true")
    edit(**vars(parser.parse_args()))
