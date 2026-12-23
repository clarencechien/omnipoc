"""Encode a short silent diagnostic reel from the local review data.

No serving, network connections, custom browser configuration or new inference.
The HTML file supplies JSON only. The draw code is read from this directory.
"""

import argparse
import base64
from itertools import groupby
import json
from pathlib import Path
from shutil import which
import subprocess
import tempfile

from playwright.sync_api import sync_playwright

from cut_motion import COLOUR, inspect
from rgb_review import write

HERE = Path(__file__).resolve().parent


def timeline():
    # Show three actual minima at presentation speed, then linger on one.
    for f in range(40):
        yield 0, f, "原速"
    for variant in (0, 1):
        for f in range(40):
            for j in range(2):
                yield variant, f, "½ 倍速"
            if f == 20:
                for j in range(25):
                    yield variant, f, "定格"
            if variant == 0 and f == 30:
                for j in range(20):
                    yield variant, f, "定格"
    for f in range(116):
        yield 2, f, "原速"
    for f in range(50):
        for j in range(2):
            yield 3, f, "½ 倍速"
    for j in range(30):
        yield 3, 49, "定格"
    for f in range(25, 50):
        for j in range(3):
            yield 4, f, "⅓ 倍速"
    for j in range(45):
        yield 4, 49, "定格"


def render(browser, page_src, dest, proof):
    page = browser.new_page(offline=True, viewport={"width": 1280, "height": 960})
    page.set_default_timeout(45000)
    page.set_content(page_src)
    page.evaluate("() => Promise.all(panels.flat().map(img=>img.decode()))")
    takes = page.evaluate("data.map((t,i)=>[t.view, Boolean(t.paired), panels[i].length])")
    expected = [
        ["clap", False, 40],
        ["clap", True, 40],
        ["follow", False, 116],
        ["fixed", False, 50],
        ["fixed", True, 50],
    ]
    if takes != expected and takes != expected[:2]:
        raise ValueError("Expected a complete calibration viewer or both clap takes")
    page.add_script_tag(content=(HERE / "rgb_movie.js").read_text())
    if proof:
        dest.mkdir(exist_ok=True, parents=True)
        for i, f in enumerate((30, 20, 39, 48, 48)):
            if i >= len(takes):
                break
            result = page.evaluate("drawTake", [i, f, "定格"])
            (dest / f"test-{i}.jpg").write_bytes(base64.b64decode(result))
        return
    count = 0
    command = [
        "ffmpeg",
        "-nostdin",
        "-loglevel",
        "error",
        "-framerate",
        "25",
        "-threads",
        "1",
        "-f",
        "image2pipe",
        "-vcodec",
        "mjpeg",
        "-i",
        "pipe:0",
        "-an",
        "-filter_threads",
        "1",
        "-vf",
        "scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p",
        "-r",
        "25",
        "-fps_mode",
        "cfr",
        "-c:v",
        "libx264",
        *COLOUR,
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "15",
        "-preset",
        "fast",
        "-threads",
        "2",
        "-movflags",
        "+faststart",
        "-n",
        str(dest),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for args, items in groupby(timeline()):
            if args[0] >= len(takes):
                break
            content = base64.b64decode(page.evaluate("drawTake", list(args)))
            for frame in items:
                encoder.stdin.write(content)
                count += 1
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("FFmpeg failed")
    inspect(dest, 1920, 1080, count, audio=False)
    print("Verified", count, "frames", count / 25, "s")


def build(review, dest, proof=False):
    data = review.read_text(encoding="utf-8").split("const data=", 1)[1].split(";\nconst $=", 1)[0]
    if "<" in data:
        raise ValueError("Unexpected markup in review data")
    # Serialize only data. Do not load or execute the input document.
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as driver:
        base = Path(tmp) / "viewer.html"
        write(json.loads(data), base)
        app = driver.chromium.launch(
            headless=True,
            executable_path=which("chromium"),
            args=["--disable-gpu", "--disable-dev-shm-usage"],
        )
        try:
            render(app, base.read_text(encoding="utf-8"), dest, proof)
        finally:
            app.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("review", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--proof", action="store_true", help="Write four layout samples to a directory")
    args = p.parse_args()
    build(args.review, args.output, args.proof)
