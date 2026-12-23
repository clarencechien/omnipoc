"""Paired side photographs at the first lift accent, one row per cast member.

The camera tracks the anatomical landmarks of each version. Angles come
from the 3D joints, never from a projected 2D line.
"""

import argparse
import json
from pathlib import Path

from toast_replay import M, ORDER, ACCENT, receipt, matched
from toast_view import NAMES
from cut_motion import run, text


def compose(pairs, dest, overhead=False):
    width, height = 736, 414
    gutter = 20
    margin = 46
    top = 176
    step = height + 84
    base = 2 * (width + margin) + gutter
    depth = top + len(pairs) * step + 80
    args = []
    filters = []
    cells = []
    layout = []
    dark = "0x171417"
    white = "0xfff6ec"
    gold = "0xf7bc76"
    grey = "0xc7b8b1"
    mint = "0x93dac5"
    title = "從手背看到虎口" if overhead else "握杯時的手腕"
    note = (
        "同一格的兩個角度。沿著前臂看向杯把，從上方檢查拇指是否和其餘四指相對。"
        if overhead
        else "同一人的前後版本取自舉杯的同一格。鏡頭跟著手移動，角度量自三維骨架。"
    )
    labels = [
        text("乾杯クエスト    /    " + title, margin, 45, 52, white),
        text("28D    •    IZAKAYA     /     25 FPS", f"w-tw-{margin}", 60, 24, gold),
        text(note, margin, 121, 28, grey),
    ]
    for i, (name, row) in enumerate(pairs.items()):
        y = i * step
        for side, (file, data) in enumerate(row):
            args += ["-threads", "1", "-i", str(file)]
            j = len(cells)
            x = side * (width + gutter)
            filters.append(f"[{j}:v]scale={width}:{height}:flags=lanczos,format=yuv444p[c{j}]")
            cells.append(f"[c{j}]")
            layout.append(f"{x}_{y}")
            head = "本次" if side else "上一版"
            if not side:
                labels.append(text(f"{i+1:02d}    {NAMES[name]}", margin, y + top + 14, 33, white))
                labels.append(text(f"F{ACCENT[name]:03d}", margin + 169, y + top + 20, 24, grey))
            colour = mint if side else gold
            label = (
                ("虎口" if side else "手背") if overhead else f"{head}    {data['deviation']:.1f}°"
            )
            labels.append(text(label, f"{margin+x+width}-tw", top + y + 17, 31, colour))
    footer = "量測方式    手肘到腕心的方向，與腕心到食指至小指四個指根中心的方向所夾的角度。"
    if overhead:
        footer = "持杯手    短髮、後輩和主角用右手。馬尾、店長和前輩用左手。"
    labels.append(text(footer, margin, depth - 62, 25, grey))
    mosaic = "".join(cells) + f"xstack=inputs={len(cells)}:layout={'|'.join(layout)}:fill={dark}"
    filters.append(
        mosaic
        + f",pad={base}:{depth}:{margin}:{top+64}:{dark},"
        + ",".join(labels)
        + ",format=yuvj444p[proof]"
    )
    run(
        [
            *args,
            "-filter_complex_threads",
            "1",
            "-filter_complex",
            ";".join(filters),
            "-map",
            "[proof]",
            "-frames:v",
            "1",
            "-q:v",
            "2",
            "-threads",
            "1",
            "-update",
            "1",
            str(dest),
        ]
    )


def proof(older, latest, ensemble, dest, overhead=False):
    spec = json.loads((ensemble / "production.json").read_bytes())["settings"]
    poses = json.loads(
        (M / "kanpai-izakaya-rig.html")
        .read_text(encoding="utf-8")
        .split("const data=", 1)[1]
        .split(";\n", 1)[0]
    )
    pairs = {}
    for name in ORDER:
        f = ACCENT[name]
        pairs[name] = []
        for i, folder in enumerate((older, latest)):
            before = not overhead and i == 0
            camera = "overhead" if overhead and i == 1 else "side"
            file, meta = receipt(folder, name, f, before=before)
            matched(meta["settings"], spec, name, before=before, camera=camera)
            k = 0 if before else 1
            if abs(poses[name]["takes"][k]["m"][f - 1][-1] - meta["deviation"]) > 0.0007:
                raise ValueError(f"Photo and rig disagree for {name} frame {f}")
            pairs[name].append((file, meta))
    compose(pairs, dest, overhead)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("older", "latest", "ensemble", "dest"):
        p.add_argument(k, type=Path)
    p.add_argument(
        "--overhead",
        action="store_true",
        help="Compare side and overhead directories at the same accent",
    )
    a = p.parse_args()
    proof(a.older, a.latest, a.ensemble, a.dest, a.overhead)
