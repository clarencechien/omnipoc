"""Record a CPU-only review strip from the self-contained gait study."""

from pathlib import Path
import argparse
import json
import shutil
import subprocess
import hashlib

from playwright.sync_api import sync_playwright

STYLE = """
body{width:1280px;height:720px;overflow:hidden}
main{max-width:none;width:1216px;margin:0 auto;padding-top:20px}
header{height:84px}
h1{font-size:32px}
.brand{font-size:15px}
.right{font-size:18px;padding-top:14px}
.right strong{font-size:25px;color:#ffcf91;min-width:110px;text-align:right}
.row,.info,.controls,.moves{display:none}
.deck{margin:16px 0 0;border-radius:12px}
canvas{width:100%;height:400px;aspect-ratio:auto}
article h2{font-size:23px;margin:15px 20px 4px}
article small{font-size:16px;min-height:22px}
.sole{margin:2px 20px 11px;font-size:15px}
.readout{font-size:17px;padding:10px 20px}
.readout b{color:#adf5db}
"""


def capture(folder, check):
    html = (folder / "kanpai-gait-23.html").read_text()
    report = json.loads((folder / "gait-23.json").read_bytes())
    beats = report["metrics"]["handover"]["shared_frames"]
    if len(beats) != 6:
        raise ValueError("Expected six transfers")
    with sync_playwright() as pw:
        app = pw.chromium.launch(
            executable_path=shutil.which("chromium"),
            headless=True,
            args=["--disable-gpu", "--disable-dev-shm-usage", "--renderer-process-limit=2"],
        )
        page = app.new_page(
            viewport={"width": 1280, "height": 720}, offline=True, reduced_motion="reduce"
        )
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.set_content(html)
        page.add_style_tag(content=STYLE)
        page.evaluate("""()=>{
            document.querySelector('.right').replaceChildren();
            const lab=document.createElement('span'), n=document.createElement('strong');
            lab.id='lab';n.id='number';document.querySelector('.right').append(lab,n);
        }""")
        page.evaluate("document.fonts.ready")
        assert page.locator(".deck").evaluate("s=>s.getBoundingClientRect().bottom") < 710

        def frame(i, slow):
            page.evaluate(
                """([i,slow])=>{
                closeView=slow;yaw=slow?.14:.38;
                by('lab').textContent=slow?'半速回放　·　換腳定格':'原速　·　主角提包走路';
                by('number').textContent=String(i+1).padStart(2,'0')+' / 60';
                go(i)
            }""",
                [i, slow],
            )
            if errors:
                raise RuntimeError(errors)
            return page.screenshot(type="png")

        if check:
            for f, m in [(30, False), (39, True), (26, True)]:
                (folder / f"layout-{f}.png").write_bytes(frame(f, m))
        else:
            dest = folder / "kanpai-gait-23.mp4"
            cmd = [
                "ffmpeg",
                "-v",
                "error",
                "-n",
                "-f",
                "image2pipe",
                "-framerate",
                "25",
                "-threads",
                "1",
                "-vcodec",
                "png",
                "-i",
                "pipe:0",
                "-vf",
                "scale=1280:720:out_color_matrix=bt709:out_range=tv,format=yuv420p",
                "-c:v",
                "libx264",
                "-threads",
                "1",
                "-crf",
                "14",
                "-profile:v",
                "high",
                "-preset",
                "medium",
                "-g",
                "25",
                "-color_primaries",
                "bt709",
                "-colorspace",
                "bt709",
                "-color_trc",
                "bt709",
                "-movflags",
                "+faststart",
                "-an",
                str(dest),
            ]
            n = 0
            with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
                for slow in (False, True):
                    for i in range(60):
                        image = frame(i, slow)
                        count = (2 + 10 * ((i + 1) in beats)) if slow else 1
                        encoder.stdin.write(image * count)
                        n += count
                encoder.stdin.close()
                if encoder.wait() or n != 240:
                    raise ValueError("Short encode")
            out = json.loads(
                subprocess.check_output(
                    ["ffprobe", "-loglevel", "error", "-show_streams", "-of", "json", str(dest)]
                )
            )
            (stream,) = out["streams"]
            assert (
                stream["width"],
                stream["height"],
                stream["avg_frame_rate"],
                int(stream["nb_frames"]),
            ) == (1280, 720, "25/1", 240)
            (folder / "kanpai-gait-23.json").write_text(
                json.dumps(
                    dict(
                        frames=n,
                        fps=25,
                        seconds=n / 25,
                        shot="23",
                        shared_frames=beats,
                        source_frames=[1, 60],
                        repeat_count=2,
                        hold_extra=10,
                        viewer_sha256=hashlib.sha256(html.encode()).hexdigest(),
                        sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),
                    ),
                    indent=2,
                )
                + "\n"
            )
            print("Wrote", dest, n, flush=True)
        app.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    capture(args.folder, args.check)
