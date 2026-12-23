"""Assemble the same-camera Cycles crops and a self-contained comparison."""

import argparse
import base64
import json
from pathlib import Path
import subprocess

TAKES = {
    "form": "碰撞用人台",
    "skinned": "骨架蒙皮",
    "simulated": "原版雙層布料",
    "tailored": "修整袖山",
    "simready": "修整後加上 Oxford",
}
STILLS = ("simulated", "tailored", "simready")


def caption(value, x, y, size, colour="f5f2e9", bold=False):
    font = "/usr/share/fonts/opentype/noto/NotoSansCJK-" + ("Bold" if bold else "Regular") + ".ttc"
    return (
        f"drawtext=fontfile={font}:text='{value}':fontsize={size}:fontcolor=0x{colour}:x={x}:y={y}"
    )


def sheet(source, output):
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-filter_complex_threads", "1"]
    filters = []
    for i, name in enumerate(STILLS):
        cmd.extend(["-threads", "1", "-i", str(source / (name + ".png"))])
        filters.append(f"[{i}:v]crop=588:700:140:10,pad=604:700:0:0:0x111f2a[p{i}]")
    filters.append(
        "[p0][p1][p2]hstack=inputs=3,pad=1860:936:32:106:0x111f2a,"
        + caption("肩膀的凸起從哪裡來？", 36, 28, 46, bold=True)
        + ","
        + caption(
            "乾杯クエスト    /    第 27 鏡   ·   第 185 格    /    同姿勢、同鏡位、同燈光",
            886,
            46,
            26,
            "b7c8cf",
        )
    )
    subtitles = (
        "原本的袖山和布料模擬",
        "保留原來的袖窿和肩部骨架",
        "改用 NVIDIA SimReady 的紋理和光澤貼圖",
    )
    for i, name in enumerate(STILLS):
        left = 35 + 604 * i
        filters[-1] += (
            ","
            + caption("0" + str(i + 1), left, 837, 30, "edad64", True)
            + ","
            + caption(TAKES[name], left + 59, 831, 33, bold=True)
        )
        filters[-1] += "," + caption(subtitles[i], left, 884, 25, "b7c8cf")
    subprocess.run(
        [*cmd, "-filter_complex", ";".join(filters), "-frames:v", "1", "-q:v", "2", str(output)],
        check=True,
    )


def html(source, metrics, output):
    data = {}
    for key, title in TAKES.items():
        encoded = base64.b64encode((source / (key + ".png")).read_bytes()).decode("ascii")
        data[key] = dict(title=title, src="data:image/png;base64," + encoded)
    report = json.loads(metrics.read_text())
    data["values"] = report["sleeves"]["R"]["mean_peak_mm"]
    template = Path(__file__).with_name("shoulder.template").read_text()
    output.write_text(template.replace("__IMAGES__", json.dumps(data, ensure_ascii=False)))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("source", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--metrics", type=Path)
    args = p.parse_args()
    sheet(args.source, args.dest.with_suffix(".jpg"))
    if args.metrics:
        html(args.source, args.metrics, args.dest.with_suffix(".html"))
