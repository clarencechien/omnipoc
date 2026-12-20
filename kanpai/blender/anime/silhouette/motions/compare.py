"""Synchronize the original Drink and the character performance, then replay at half speed."""

from pathlib import Path
import subprocess
import tempfile

from PIL import Image, ImageDraw
import moderngl as gl
import review
from sample import read

D = Path(__file__).resolve().parent
W, H = 1088, 810
FPS = 30
STEPS = 90


def original():
    ctx = gl.create_standalone_context(backend="egl")
    ctx.enable(gl.DEPTH_TEST)
    samples, vao = review.shader(ctx)
    target = ctx.simple_framebuffer((774, 664), components=4, samples=4)
    frame = ctx.simple_framebuffer((774, 664), components=4)
    _, poses = read("drink")
    origin = poses["pelvis"][0, :2, 3]
    for i in range(STEPS):
        state = review.figure({k: v[i, :3, 3] for k, v in poses.items()}, 0.62, origin, review.ORANGE)
        target.use()
        target.clear(0.91, 0.908, 0.879, 1)
        samples.write(state.tobytes())
        vao.render(instances=len(state))
        ctx.copy_framebuffer(frame, target)
        pic = Image.frombytes("RGB", (774, 664), frame.read(components=3, alignment=1))
        yield pic.transpose(Image.Transpose.FLIP_TOP_BOTTOM).crop((131, 0, 643, 664))


def compare(out):
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-i",
                str(D / "toast.mp4"),
                "-start_number",
                "0",
                str(tmp / "b%03d.png"),
            ],
            check=True,
        )
        for i, im in enumerate(original()):
            im.save(tmp / f"a{i:03d}.png", compress_level=1)
        encoder = subprocess.Popen(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-f",
                "rawvideo",
                "-s",
                f"{W}x{H}",
                "-r",
                "30",
                "-pix_fmt",
                "rgb24",
                "-i",
                "-",
                "-c:v",
                "libx264",
                "-threads",
                "2",
                "-pix_fmt",
                "yuv420p",
                "-crf",
                "18",
                "-movflags",
                "+faststart",
                str(out / "compare.mp4"),
            ],
            stdin=subprocess.PIPE,
        )
        for t in range(STEPS * 3):
            slow = t >= STEPS
            i = (t - STEPS) // 2 if slow else t
            page = Image.new("RGB", (W, H), review.DARK)
            draw = ImageDraw.Draw(page)
            pale = (230, 239, 245)
            mint = (138, 230, 212)
            review.caption(draw, 24, 39, "原始人偶動作   /   喝飲料", 26, pale)
            review.caption(draw, 552, 39, "主角轉移試拍   /   舉杯", 26, mint)
            review.caption(draw, 1060, 39, "0.5×" if slow else "1.0×", 25, pale, "rm")
            for role, x in [("a", 24), ("b", 552)]:
                with Image.open(tmp / f"{role}{i:03d}.png") as src:
                    panel = src.convert("RGB")
                if slow:
                    panel = panel.crop((64, 5, 448, 503)).resize((512, 664), Image.Resampling.LANCZOS)
                page.paste(panel, (x, 76))
                draw.line(
                    (x, 740, x + round(511 * (i + 1) / 90), 740),
                    mint if role == "b" else (237, 149, 102),
                    width=5,
                )
            review.caption(draw, 24, 774, "QUATERNIUS    /    DRINK", 17, pale)
            review.caption(draw, 552, 774, "保留節奏，依手臂長度和杯把位置重算動作", 18, mint)
            encoder.stdin.write(page.tobytes())
        encoder.stdin.close()
        assert encoder.wait() == 0


if __name__ == "__main__":
    compare(D)
