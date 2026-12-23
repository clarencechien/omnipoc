"""A clocked comparison of the GLR readback and the authored expressions."""

import argparse
import hashlib
from itertools import groupby
import json
from pathlib import Path
import subprocess
import tempfile

import numpy as np

from face_probe import SUBJECTS, box, face, frames
from face_signal import digest, ratios
from cut_motion import COLOUR, FPS, inspect, note
from burn_lyrics import HEADER, ass_time, require_fonts

WIDTH, HEIGHT = 1440, 810
LEFT, RIGHT = 1036, 1400
TITLES = {"Bob": "第 03 鏡　短髮同事", "Pony": "第 03 鏡　馬尾同事", "Lead": "第 27 鏡　主角"}
SLOW = {"Bob": (33, 43), "Pony": (56, 66), "Lead": (129, 137)}
WHITE, MUTED, GOLD, GREEN, GRID = "EFF7FF", "CFBBA4", "96D7FF", "CAEE70", "514634"
EYES = [list(range(36, 42)), list(range(42, 48))]
MOUTH = list(range(60, 68))


def schedule():
    out = []
    for repeat in (1, 3):
        for name, (_, start, stop) in SUBJECTS.items():
            a, b = (start, stop) if repeat == 1 else SLOW[name]
            out.extend((name, i, repeat) for i in range(a, b + 1) for _ in range(repeat))
    return out


def position(name, frame):
    _, first, last = SUBJECTS[name]
    return LEFT + round((RIGHT - LEFT) * (frame - first) / (last - first))


def overlay(data):
    order = schedule()
    script = [
        HEADER.replace("PlayResX: 1280", f"PlayResX: {WIDTH}").replace(
            "PlayResY: 720", f"PlayResY: {HEIGHT}"
        )
    ]
    words = []

    def emit(style, body, span, layer=1):
        a, b = span or (0, len(order))
        start = ass_time(max(0, a * 100 // FPS - 2))
        end = ass_time(b * 100 // FPS - 2)
        script.append(
            f"Dialogue: {layer},{start},{end},TC,,0,0,0,,{{\\bord0\\shad0{style}}}{body}\n"
        )

    def title(x, y, text, size, colour=WHITE, span=None, align=4):
        words.append(text)
        emit(rf"\an{align}\pos({x},{y})\fs{size}\1c&H{colour}&", text, span, 4)

    def poly(points, colour, span=None, layer=1):
        path = (
            "m "
            + " ".join(map(str, points[0]))
            + " l "
            + " ".join(f"{x} {y}" for x, y in points[1:])
        )
        emit(rf"\an7\pos(0,0)\p1\1c&H{colour}&", path, span, layer)

    def band(x, y, w, h, colour, span=None, layer=0):
        poly([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], colour, span, layer)

    def outline(pts, span):
        points = np.rint(pts).astype(int)
        for a, b in zip(points, np.roll(points, -1, axis=0)):
            dx, dy = b - a
            length = max(1.0, np.hypot(dx, dy))
            step = np.rint(np.array([-dy, dx]) * 1.4 / length).astype(int)
            poly([a + step, b + step, b - step, a - step], GREEN, span, 2)
        for x, y in points:
            band(x - 4, y - 4, 8, 8, "281E10", span, 2)
            band(x - 2, y - 2, 5, 5, WHITE, span, 3)

    title(32, 44, "乾杯クエスト　／　臉部動作測試", 44)
    title(32, 111, "動畫畫面", 36)
    title(508, 111, "眼瞼與內唇取樣", 36, GREEN)
    title(956, 111, "GLR Small", 29, MUTED, align=6)
    title(992, 111, "控制量", 29, MUTED)
    title(1222, 111, "動畫設定", 30, GOLD, align=6)
    title(1400, 111, "影像回推", 30, GREEN, align=6)
    band(32, 77, 1376, 2, GRID)
    band(32, 624, 1376, 2, GRID)
    for k, label in enumerate(["閉眼", "下顎"]):
        title(992, 172 + 230 * k, label, 39)
        for y, value in [(212, "1"), (342, "0")]:
            band(LEFT, y + 230 * k, RIGHT - LEFT + 1, 2, GRID)
            title(1019, y + 230 * k, value, 25, MUTED, align=6)
        band(LEFT, 277 + 230 * k, RIGHT - LEFT + 1, 1, GRID)
    title(32, 675, "眼瞼間距／眼寬", 35)
    title(514, 675, "未校正的閉眼值", 34)
    title(1053, 675, "校正後的閉眼值", 34)
    title(
        32,
        754,
        "用第 03 鏡原版校正，再測新版和第 27 鏡。閉眼值從 0 到 1，越大代表眼睛閉得越緊。",
        31,
        MUTED,
    )
    start = 0
    for (name, speed), items in groupby(order, key=lambda t: (t[0], t[2])):
        entries = list(items)
        end = start + len(entries)
        span = (start, end)
        first = SUBJECTS[name][1]
        title(751, 44, TITLES[name], 38, WHITE, span)
        title(1116, 44, "原速" if speed == 1 else "1/3 速", 32, GREEN, span)
        xy = data[name + "_points"]
        lid = ratios(xy)[:, :2].mean(1)
        raw = data[name + "_raw"]
        recovered = data[name + "_read"]
        for key, colour, col in [("ref", GOLD, 1222), ("read", GREEN, 1400)]:
            signals = data[name + "_" + key]
            for k, curve in enumerate(signals.T):
                line = [
                    (position(name, first + j), 342 + 230 * k - round(y * 130))
                    for j, y in enumerate(curve)
                ]
                # Keep the stroke visible even on a steep blink, where a
                # simple vertical offset collapses to a fraction of a pixel.
                radius = 3.1 if key == "ref" else 1.8
                path = np.array(line)
                for a, b in zip(path[:-1], path[1:]):
                    dx, dy = b - a
                    normal = radius * np.array([-dy, dx]) / np.hypot(dx, dy)
                    edge = [a + normal, b + normal, b - normal, a - normal]
                    poly(np.rint(edge).astype(int), colour, span)
                for x, y in path:
                    r = round(radius)
                    band(x - r, y - r, 2 * r, 2 * r, colour, span, 1)
                for i, (_, frame, _) in enumerate(entries, start):
                    title(
                        col, 172 + 230 * k, f"{curve[frame-first]:.2f}", 38, colour, (i, i + 1), 6
                    )
        for i, (_, frame, _) in enumerate(entries, start):
            t = (i, i + 1)
            index = frame - first
            title(1408, 44, f"第 {frame:03} 格", 36, WHITE, t, 6)
            x, y, size = box(frame)
            pixels = (xy[index] - [x, y] + 0.5) * 448 / size + [508, 148]
            for ids in [*EYES, MOUTH]:
                selected = pixels[ids]
                if np.any(selected.min(0) < [513, 153]) or np.any(selected.max(0) > [951, 591]):
                    raise ValueError(f"Features outside the crop at {frame}")
                outline(selected, t)
            for k in range(2):
                band(position(name, frame) - 1, 203 + 230 * k, 3, 155, WHITE, t, 3)
            title(409, 675, f"{lid[index]:.1%}", 40, WHITE, t, 6)
            title(951, 675, f"{raw[index]:.2f}", 40, MUTED, t, 6)
            title(1400, 675, f"{recovered[index,0]:.2f}", 40, GREEN, t, 6)
        start = end
    require_fonts([("", "", "".join(words))])
    return "".join(script)


def verify(dest):
    # Read the white tails of both chart playheads below each plotting area.
    order = schedule()
    err = []
    for y in (349, 579):
        raw = subprocess.check_output(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-threads",
                "2",
                "-i",
                str(dest),
                "-filter_threads",
                "1",
                "-vf",
                f"crop={WIDTH}:6:0:{y-1},format=gray",
                "-threads",
                "1",
                "-f",
                "rawvideo",
                "-",
            ]
        )
        level = (
            np.frombuffer(raw, dtype=np.uint8)
            .reshape(len(order), 6, WIDTH)[:, :, LEFT - 4 : RIGHT + 5]
            .mean(1)
        )
        if level.max(1).min() < 165:
            raise ValueError("Missing playhead")
        expected = np.array([position(n, f) for n, f, _ in order])
        err.append(int(np.max(np.abs(level.argmax(1) + LEFT - 4 - expected))))
    if max(err) > 2:
        raise ValueError("Chart timing drift")
    return err


def encode(work, dest):
    if dest.exists() or dest.with_suffix(".json").exists():
        raise FileExistsError(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    root = work / "glr"
    report = json.loads((root / "face-check.json").read_text())
    source = root / "measurements.npz"
    if digest(source) != report["measurements_sha256"]:
        raise ValueError("Stale overlays")
    order = schedule()
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        wd = Path(tmp)
        with np.load(source) as data:
            (wd / "trace.ass").write_text(overlay(data), encoding="utf-8")
        graph = (
            "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,split=2[a][b];"
            "[b]eq=brightness=-0.17:saturation=0.56[dim];"
            f"[a]pad={WIDTH}:{HEIGHT}:32:148:color=0x101e28[plate];"
            "[plate][dim]overlay=508:148:shortest=1,ass=trace.ass"
        )
        cmd = [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-xerror",
            "-f",
            "rawvideo",
            "-s",
            "448x448",
            "-pixel_format",
            "rgb24",
            "-framerate",
            str(FPS),
            "-i",
            "-",
            "-an",
            "-filter_threads",
            "2",
            "-vf",
            graph,
            "-c:v",
            "libx264",
            "-profile:v",
            "high",
            "-level:v",
            "4.1",
            "-threads",
            "3",
            "-preset",
            "medium",
            "-crf",
            "15",
            "-pix_fmt",
            "yuv420p",
            *COLOUR,
            "-movflags",
            "+faststart",
            "study.mp4",
        ]
        replays = {}
        with subprocess.Popen(cmd, cwd=wd, stdin=subprocess.PIPE) as proc:
            for name in ("welcome", "lead"):
                hashed = hashlib.sha256()
                for frame, image in frames(work, name):
                    hashed.update(image.tobytes())
                    raw = face(image, box(frame)).tobytes()
                    proc.stdin.write(raw)
                    if any(a <= frame <= b for a, b in SLOW.values()):
                        replays[frame] = raw
                if hashed.hexdigest() != report["source_rgb_sha256"][name]:
                    raise ValueError("Picture changed after GLR inference")
            for _, frame, speed in order:
                if speed > 1:
                    proc.stdin.write(replays[frame])
            proc.stdin.close()
            if proc.wait() != 0:
                raise RuntimeError("Could not encode the face comparison")
        path = wd / "study.mp4"
        inspect(path, WIDTH, HEIGHT, len(order), audio=False)
        error = verify(path)
        path.replace(dest)
    note(
        dest,
        frames=len(order),
        fps=FPS,
        full_speed=list(SUBJECTS.values()),
        third_speed=SLOW,
        peak_cursor_error_px=error,
        study=digest(root / "face-check.json"),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("work", type=Path)
    parser.add_argument("movie", type=Path)
    args = parser.parse_args()
    encode(args.work.resolve(), args.movie.resolve())
