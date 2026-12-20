"""Stream each native-resolution shot to FFmpeg, keeping just one scratch image."""

import argparse, sys, subprocess, tempfile, json
from pathlib import Path

D = Path(__file__).resolve().parent
sys.path.insert(0, str(D.parent / "native"))
import render


def movie(work, cut, *, crf=15):
    a, b = render.BOUNDS[cut]
    output = render.output
    dst = work / (cut + ".mp4")
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        args = argparse.Namespace(work=work, out=Path(tmp), frames=None, samples=None)
        scratch = Path(tmp) / "silent.mp4"
        cmd = [
            "ffmpeg",
            "-v",
            "error",
            "-xerror",
            "-y",
            "-framerate",
            "25",
            "-f",
            "image2pipe",
            "-vcodec",
            "png",
            "-i",
            "-",
            "-an",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-preset",
            "veryfast",
            "-threads",
            "2",
            "-crf",
            str(crf),
            "-movflags",
            "+faststart",
            str(scratch),
        ]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:

            def send(scene, dest, worker, cache):
                png = cache / "image.png"
                output(scene, png, worker, cache)
                encoder.stdin.write(png.read_bytes())

            render.output = send
            try:
                render.expose(args, cut)
            finally:
                render.output = output
        if encoder.returncode:
            raise RuntimeError(cut)
        report = [json.loads(p.read_text()) for p in sorted((Path(tmp) / cut).glob("*.json"))]
        assert len(report) == b - a
        (work / (cut + "-contacts.json")).write_text(json.dumps(report))
        scratch.replace(dst)


if __name__ == "__main__":
    root, *cuts = sys.argv[sys.argv.index("--") + 1 :]
    for cut in cuts:
        movie(Path(root).resolve(), cut)
