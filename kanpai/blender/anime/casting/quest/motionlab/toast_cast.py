"""Compare the two published Cycles portrait sheets with the original art."""

import argparse
from pathlib import Path
import subprocess
import tempfile

from PIL import Image
from toast_cut import ART_ORDER, FF, INK, MINT, MUTED, NAMES, WARM, line, words

D = Path(__file__).resolve().parent


def compare(current, output):
    # Keep the artist's and both cameras' framing intact. Extract the full
    # 708 px square for each portrait from the two pages in proofs.cast_page.
    inputs = []
    for path in (D / "kanpai-refined-cast.jpg", current):
        with Image.open(path) as im:
            if im.size != (2400, 3233):
                raise ValueError(f"Not a Casting proof sheet: {path}")
        inputs += ["-threads", "1", "-i", str(path)]
    labels = [
        words("乾杯クエスト     /     六人臉型與設定稿", 40, 32, 43),
        words("KANPAI QUEST     /     CASTING", 1156, 44, 26, WARM),
        line(40, 103, 1600, 2, "0x665446"),
        words("角色設定", 180, 134, 32, WARM),
        words("上一版    /    近景", 670, 134, 32, MUTED),
        words("本次    /    舉杯", 1160, 134, 32, MINT),
        words(
            "兩版各自使用原棚拍鏡位及燈光。建模、表情、鏡頭和打光都會影響相似度。",
            40,
            3162,
            26,
            MUTED,
        ),
    ]
    graph = [
        "[0:v]split=6" + "".join(f"[old{i}]" for i in range(6)),
        "[1:v]split=12" + "".join(f"[art{i}][new{i}]" for i in range(6)),
        f"color=c={INK}:s=1680x3220:d=0.04[page0]",
    ]
    for i, name in enumerate(ART_ORDER):
        row, column = divmod(i, 3)
        x, y = 221 + column * 715, 207 + row * 1518
        top = 196 + i * 490
        labels.extend(
            [
                words(f"0{i+1}", 40, top + 22, 24, WARM),
                words(NAMES[name], 40, top + 72, 37),
                words(name.upper(), 40, top + 135, 24, MUTED),
            ]
        )
        for j, src in enumerate(("art", "old", "new")):
            idx = i * 3 + j
            off = y if j == 0 else y + 715
            graph.append(
                f"[{src}{i}]crop=708:708:{x}:{off}:exact=1,scale=480:480:flags=lanczos[part{idx}]"
            )
            graph.append(f"[page{idx}][part{idx}]overlay={180+490*j}:{top}[page{idx+1}]")
    graph.append("[page18]" + ",".join(labels) + "[out]")
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        file = Path(tmp) / output.name
        subprocess.run(
            FF
            + inputs
            + [
                "-filter_complex_threads",
                "1",
                "-filter_complex",
                ";".join(graph),
                "-map",
                "[out]",
                "-frames:v",
                "1",
                "-q:v",
                "2",
                str(file),
            ],
            check=True,
        )
        file.replace(output)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("current", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    compare(a.current, a.output)
