"""Publish unscaled sRGB crops with the final cameras, poses and sleeve work."""

from pathlib import Path
import argparse
import json
import subprocess

import numpy as np

from cut_motion import BOUNDS, SPP
from shoulder import caption
from spool import digest

W, H = 512, 384
ROW = H + 54
BG = "0x101e28"
GOLD = "efbe76"
PALE = "c4d3d9"
MINT = "81e4d0"
# Shot, index, upper-left corner in the 720p frame, viewing note and textile.
CASES = (
    ("23", 30, 218, 74, "河岸全景　看提包那側的西裝袖", "Oxford"),
    ("23", 96, 113, 150, "推近後　看肩頭亮面和翻領的交界", "Oxford"),
    ("27", 63, 32, 226, "生日聚會　看針織衫的前襟和衣袖", "Wool Fuzzy"),
    ("27", 185, 400, 227, "壽星拍手　看上臂和胸前的反光", "Oxford"),
)


def rgb(path, w, h):
    data = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-threads",
            "1",
            "-i",
            path,
            "-frames:v",
            "1",
            "-pix_fmt",
            "rgb24",
            "-threads",
            "1",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    return np.frombuffer(data, dtype=np.uint8).reshape(h, w, 3)


def pair(work, shot, frame):
    files = [work / key / shot / f"{frame:04d}.png" for key in ("stock", "frames")]
    facts = dict(
        shot=shot,
        index=frame,
        width=1280,
        spp=SPP[shot],
        draft=False,
        master=BOUNDS[shot][0] + frame,
        device="cpu",
    )
    for path in files:
        row = json.loads(path.with_suffix(".json").read_text())
        if any(row[k] != v for k, v in facts.items()) or digest(path) != row["sha256"]:
            raise ValueError(f"Wrong take or changed render: {path}")
        facts["hair"] = row["hair"]
    if digest(files[0]) == digest(files[1]):
        raise ValueError("Both inputs are the same render")
    return files


def footprint(stock, revised):
    """Coverage of encoded luma differences, not perceptual quality or a garment mask."""
    difference = revised.astype(np.int32) - stock
    scaled = np.abs(difference @ np.array([2126, 7152, 722], dtype=np.int32))
    return {f"at_least_{v}": int((scaled >= v * 10000).sum()) for v in (3, 8)}


def panel(work, out):
    """Compose with FFmpeg, then prove each crop survived the layout pixel for pixel."""
    if out.suffix.lower() != ".png":
        raise ValueError("Use a lossless PNG")
    width, height = 1080, 132 + ROW * len(CASES) + 64
    args = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-filter_complex_threads", "1"]
    graph = []
    report = []
    labels = [
        caption("換了布料，正片裡看得出來嗎？", 22, 18, 37, bold=True),
        caption("乾杯クエスト   /   Cycles   720p", 723, 31, 22, PALE),
        caption("原材質", 21, 91, 25, GOLD, True),
        caption("SimReady 材質", 548, 91, 25, MINT, True),
        caption(
            "同一格、同一鏡位，兩邊都已修袖山。以原始大小顯示，查看未縮放的畫面。",
            22,
            height - 46,
            22,
            PALE,
        ),
    ]
    checks = []
    for i, (shot, frame, x, y, note, name) in enumerate(CASES):
        top = 132 + ROW * i
        inputs = pair(work, shot, frame)
        report.append(
            dict(shot=shot, frame=frame, crop=[x, y, W, H], sha256=[digest(p) for p in inputs])
        )
        for j, path in enumerate(inputs):
            args.extend(["-threads", "1", "-i", str(path)])
            idx = 2 * i + j
            graph.append(f"[{idx}:v]format=rgb24,crop={W}:{H}:{x}:{y}[p{idx}]")
            checks.append((path, x, y, 20 + 528 * j, top))
        graph.append(f"[p{2*i}]pad=528:{H}:0:0:{BG}[a{i}]")
        graph.append(f"[a{i}][p{2*i+1}]hstack,pad=1040:{ROW}:0:0:{BG}[r{i}]")
        labels.extend(
            [
                caption(f"第 {shot} 鏡    /    {frame:03d}", 22, top + H + 12, 21, GOLD, True),
                caption(note, 221, top + H + 12, 21, PALE),
                caption(name, 901, top + H + 12, 21, MINT, True),
            ]
        )
    rows = "".join(f"[r{i}]" for i in range(len(CASES)))
    graph.append(f"{rows}vstack={len(CASES)},pad={width}:{height}:20:132:{BG}," + ",".join(labels))
    subprocess.run(
        args
        + [
            "-filter_complex",
            ";".join(graph),
            "-threads",
            "1",
            "-frames:v",
            "1",
            "-pix_fmt",
            "rgb24",
            out,
        ],
        check=True,
    )
    sheet = rgb(out, width, height)
    for i, (path, x, y, left, top) in enumerate(checks):
        source = rgb(path, 1280, 720)
        patch = source[y : y + H, x : x + W]
        if not np.array_equal(patch, sheet[top : top + H, left : left + W]):
            raise ValueError(f"The crop changed: {path}")
        if i % 2 == 0:
            first = source
        else:
            report[i // 2]["changed_pixels"] = footprint(first, source)
    data = dict(
        order=["stock", "simready"],
        pixels_per_frame=1280 * 720,
        measure="Count full-frame pixels with absolute luma code change >= threshold. "
        "Y' = 0.2126 R' + 0.7152 G' + 0.0722 B', 8-bit sRGB.",
        cases=report,
        panel_sha256=digest(out),
    )
    out.with_suffix(".json").write_text(json.dumps(data, indent=2) + "\n")
    print(f"{len(checks)} pixel-identical crops • {out}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    panel(a.work, a.out)
