"""Rebuild both Kanpai Quest edits from the original PNGs and camera cues."""
import argparse
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

from overlay import write_overlays

SRC = Path(__file__).resolve().parent
MV = SRC.parent
FRAMES = MV.parent / "frames"
TIMELINE = MV.parents[2] / "data" / "timeline_v2.json"
NAMES = ["kanpai-quest-mv-1080p.mp4", "kanpai-quest-mv-720p.mp4"]
FFMPEG = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin"]
FILTER = (
    "[0:v]scale=out_color_matrix=bt709:flags=bicubic,format=yuv420p,split[a][b];"
    "[a]ass=lyrics.ass,fade=in:0:16,fade=out:4899:40[v];"
    "[b]ass=clean.ass,fade=in:0:16,fade=out:4899:40,scale=1280:720:flags=lanczos[c]"
)


def probe(path):
    result = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-of", "json", path
    ])
    return {s["codec_type"]: s for s in json.loads(result)["streams"]}


def prepare(folder, portable):
    compiler = os.environ.get("CXX", "c++")
    flags = ["-DPORTABLE"] if portable else ["-march=native"]
    subprocess.run([compiler, "-std=c++17", "-O3", *flags, SRC / "film.cpp",
                    "-o", folder / "film"], check=True)
    camera = MV / "camera.txt"
    shutil.copyfile(camera, folder / camera.name)
    shots = set()
    for line in camera.read_text().splitlines():
        fields = line.split()
        if len(fields) != 8 or not fields[0].isalnum():
            raise ValueError(f"Invalid camera cue: {line}")
        shots.add(fields[0])
    for shot in sorted(shots):
        png = FRAMES / f"{shot}.png"
        with png.open("rb") as stream:
            header = stream.read(24)
        if header[:8] != b"\x89PNG\r\n\x1a\n" or struct.unpack(">II", header[16:24]) != (1672, 941):
            raise ValueError(f"Expected a 1672x941 PNG: {png}")
        subprocess.run([*FFMPEG, "-i", png, "-frames:v", "1", "-pix_fmt", "gbrp",
                        "-f", "rawvideo", folder / f"{shot}.gbr"], check=True)
    write_overlays(folder, TIMELINE)


def encode(folder, audio):
    # With no MP3 supplied, copy each published AAC stream without transcoding.
    inputs = [audio] if audio else [MV / name for name in NAMES]
    args = [*FFMPEG, "-f", "rawvideo", "-pix_fmt", "gbrp", "-video_size", "1920x1080",
            "-framerate", "25", "-i", "-"]
    for source in inputs:
        args.extend(["-i", source])
    args.extend(["-filter_complex_threads", "2", "-filter_complex", FILTER])
    for i, video in enumerate(("[v]", "[c]")):
        track = 1 if audio else i + 1
        args.extend(["-map", video, "-map", f"{track}:a:0", "-map_metadata", "-1",
                     "-metadata", "title=乾杯クエスト (Kanpai Quest)",
                     "-c:v", "libx264", "-profile:v", "high", "-preset", "veryfast",
                     "-threads:v", ["4", "2"][i], "-crf", ["17", "19"][i], "-g", "75",
                     "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"])
        if audio:
            args.extend(["-c:a", "aac", "-b:a", ["256k", "192k"][i]])
        else:
            args.extend(["-c:a", "copy"])
        args.extend(["-movflags", "+faststart", NAMES[i]])

    with subprocess.Popen([folder / "film"], cwd=folder, stdout=subprocess.PIPE) as renderer:
        try:
            subprocess.run(args, cwd=folder, stdin=renderer.stdout, check=True)
        finally:
            renderer.stdout.close()
        if renderer.wait():
            raise RuntimeError("Camera render failed")


def finish_clean_version(folder):
    # Match the original 720p delivery pass, which retained video and audio only.
    clean = folder / NAMES[1]
    final = folder / "clean.mp4"
    subprocess.run([*FFMPEG, "-i", clean, "-map", "0:v", "-map", "0:a",
                    "-c", "copy", "-movflags", "+faststart", final], check=True)
    final.replace(clean)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audio", type=Path, help="Original 197.6-second song (optional)")
    parser.add_argument("--out", type=Path, default=MV / "build")
    parser.add_argument("--portable", action="store_true", help="Disable CPU-specific instructions")
    opts = parser.parse_args()
    output = opts.out.resolve()
    if output == MV:
        parser.error("Choose a separate output directory to preserve the published videos.")
    audio = opts.audio.resolve() if opts.audio else None
    for source in ([audio] if audio else [MV / name for name in NAMES]):
        if not source.is_file() or source.stat().st_size < 1024:
            parser.error(f"Missing audio source: {source}. Fetch Git LFS files or supply --audio.")
        stream = probe(source).get("audio")
        if not stream or abs(float(stream["duration"]) - 197.6) > .1:
            parser.error(f"Expected a 197.6-second audio stream in {source}")
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as temp:
        folder = Path(temp)
        prepare(folder, opts.portable)
        encode(folder, audio)
        finish_clean_version(folder)
        for name in NAMES:
            streams = probe(folder / name)
            if int(streams["video"]["nb_frames"]) != 4940 or "audio" not in streams:
                raise RuntimeError(f"Incomplete render: {name}")
        for name in [*NAMES, "kanpai-lyrics.srt"]:
            (folder / name).replace(output / name)
            print(output / name)


if __name__ == "__main__":
    main()
