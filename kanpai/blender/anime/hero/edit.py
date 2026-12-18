"""Assemble this take; optionally retime the first shot of ../faces.mp4 for A/B review."""

from pathlib import Path
import argparse
import subprocess

from timing import AUDIO_FILTER, DURATION, COUNT, LEAD, FPS


def encode(inputs, maps, duration, output):
    output.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            *inputs,
            *maps,
            "-t",
            str(duration),
            "-c:v",
            "libx264",
            "-crf",
            "14",
            "-preset",
            "medium",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            "48000",
            "-movflags",
            "+faststart",
            str(output),
        ],
        check=True,
    )


def assemble(directory, audio, output, trimmed=False):
    for f in range(1, COUNT + 1):
        path = directory / f"{f:04d}.png"
        if not path.is_file():
            raise FileNotFoundError(path)

    encode(
        [
            "-framerate",
            str(FPS),
            "-start_number",
            "1",
            "-i",
            str(directory / "%04d.png"),
            "-i",
            str(audio),
        ],
        ["-map", "0:v", "-map", "1:a", "-af", "anull" if trimmed else AUDIO_FILTER],
        DURATION,
        output,
    )


def label(text, fallback):
    font_path = Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc")
    if font_path.is_file():
        font = f"fontfile={font_path}"
    else:
        text = fallback
        font = "font='DejaVu Sans'"
    return (
        "pad=iw:ih+52:0:0:0x151822,"
        f"drawtext={font}:text='{text}':fontsize=23:fontcolor=white:x=(w-text_w)/2:y=h-38"
    )


def fitting(before, portrait, output):
    # Both 72-frame takes use the same performance. Leave the collar and
    # jacket visible by placing captions outside the original picture area.
    graph = (
        f"[0:v]scale=640:720,setsar=1,{label('調整前','Before')}[l];"
        f"[1:v]scale=640:720,setsar=1,{label('新髮型與西裝','Hair and tailoring')}[r];"
        "[l][r]hstack=inputs=2:shortest=1[v]"
    )
    encode(
        ["-i", str(before), "-i", str(portrait)],
        ["-filter_complex", graph, "-map", "[v]", "-map", "1:a"],
        DURATION,
        output,
    )


def review(older, portrait, output):
    # faces.py used 127 source frames for 116 frames of music, and retained
    # 32 source frames for this shot. Nearest-frame sampling avoids optical flow.
    count = round(32 * 116 / 127)
    indices = [round(n * 127 / 116) for n in range(count)]
    selected = "+".join(f"eq(n,{i})" for i in indices)
    duration = count / FPS

    graph = (
        f"[0:v]trim=end_frame=32,select='{selected}',crop=640:720:284:0,setpts=N/({FPS}*TB),{label('原四鏡版', 'Original')}[left];"
        f"[1:v]trim=start_frame={LEAD}:end_frame={LEAD+count},scale=640:720,setsar=1,setpts=PTS-STARTPTS,{label('新頭模', 'New portrait')}[right];"
        f"[left][right]hstack=inputs=2:shortest=1,setpts=2*(PTS-STARTPTS),tpad=stop_mode=clone:stop_duration=0.1,fps={FPS},trim=end_frame={2*count}[v];"
        f"[1:a]atrim=start={LEAD/FPS}:duration={duration},asetpts=PTS-STARTPTS,atempo=.5,apad,atrim=duration={2*duration},afade=t=in:d=0.025,afade=t=out:st={2*duration-.05:.3f}:d=0.05[a]"
    )
    encode(
        ["-i", str(older), "-i", str(portrait)],
        ["-filter_complex", graph, "-map", "[v]", "-map", "[a]"],
        duration * 2,
        output,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("frames", type=Path)
    sources = p.add_mutually_exclusive_group(required=True)
    sources.add_argument("--audio", type=Path, help="Full song matching the original MV")
    sources.add_argument("--clip", type=Path, help="WAV extracted from the Blender take")
    p.add_argument("--output", required=True, type=Path)
    p.add_argument(
        "--compare",
        type=Path,
        help="Optional previous faces.mp4. Creates review.mp4 beside the new movie.",
    )
    p.add_argument(
        "--before",
        type=Path,
        help="Optional earlier take on the same timeline. Creates fitting.mp4.",
    )
    args = p.parse_args()
    outputs = [args.output]
    if args.compare:
        outputs.append(args.output.with_name("review.mp4"))
    if args.before:
        outputs.append(args.output.with_name("fitting.mp4"))
    inputs = {p.resolve() for p in [args.compare, args.before, args.audio, args.clip] if p}
    if len(set(outputs)) != len(outputs) or any(v.resolve() in inputs for v in outputs):
        p.error("The new video, inputs and comparison outputs must have different paths.")
    assemble(args.frames, args.audio or args.clip, args.output, trimmed=args.clip is not None)
    if args.compare:
        review(args.compare, args.output, args.output.with_name("review.mp4"))
    if args.before:
        fitting(args.before, args.output, args.output.with_name("fitting.mp4"))
