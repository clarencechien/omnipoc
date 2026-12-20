"""Aligned elevations, expression and clay plates for the Lead model."""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

D = Path(__file__).resolve().parent
ANGLES = ("0", "90", "180")
GRID = 267
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"


def board(filename, labels, rows):
    size, gap, bar = 560, 8, 68
    sheet = Image.new(
        "RGB",
        (
            3 * size + 4 * gap,
            len(rows) * (size + gap) + bar * (len(rows) if isinstance(labels[0], tuple) else 1),
        ),
        "#1B181B",
    )
    ink = ImageDraw.Draw(sheet)
    font = ImageFont.truetype(FONT, 27, index=3)
    captions = isinstance(labels[0], tuple)
    for col in range(3):
        x = gap + (size + gap) * col

        for j, row in enumerate(rows):
            y = bar + j * (size + gap + (bar if captions else 0))
            if captions or j == 0:
                label = labels[j][col] if captions else labels[col]
                ink.text(
                    (x + size // 2, y - bar // 2),
                    label,
                    font=font,
                    anchor="mm",
                    fill=("#ffce92" if col == 2 else "#fffaf2"),
                )
            tile = row[col]
            assert tile.width == tile.height
            sheet.paste(tile.resize((size, size), Image.Resampling.LANCZOS), (x, y))
    sheet.save(D / filename, quality=94, subsampling=0)


def silhouette(tile):
    # Compare against the board's own uniform background. Do not fit scale
    # or independently recentre either render to minimise its residual.
    px = np.asarray(tile.convert("RGB").resize((GRID, GRID), Image.Resampling.LANCZOS), float)
    bg = np.median(px[:10, :20], axis=(0, 1))
    mask = np.linalg.norm(px[30:225] - bg, axis=-1) > 55
    assert np.all(mask.any(axis=1))
    return np.column_stack([mask.argmax(1), GRID - 1 - mask[:, ::-1].argmax(1)])


def elevations(work):
    rows = []
    report = {"grid": GRID, "rows_inclusive": [30, 224], "rgb_threshold": 55, "views": {}}
    # study.jpg is the archived plate produced by the previous commit.
    with Image.open(D / "study.jpg") as prior, Image.open(D.parent / "turn/refs/Lead.png") as ref:
        assert ref.size == (1312, 1199) and prior.size == (2108, 1646)
        for i, (angle, cx) in enumerate(zip(ANGLES, (246, 625, 1071))):
            src = ref.crop((cx - 133, 0, cx + 134, 267))
            y = 74 + i * 524
            old = prior.crop((536, y, 1048, y + 512))
            new = Image.open(work / (angle + ".png")).convert("RGB")
            rows.append([src, old, new])
            target = silhouette(src)
            metrics = {}
            for tag, tile in [("previous", old), ("current", new)]:
                diff = np.abs(silhouette(tile) - target)
                metrics[tag] = {
                    "mean_px": round(float(diff.mean()), 3),
                    "p95_px": int(np.percentile(diff, 95)),
                    "max_px": int(diff.max()),
                }
            report["views"][angle] = metrics
    board("match.jpg", ("GPT Image　原稿", "上版頭模", "新版頭模"), rows)
    (D / "contours.json").write_text(json.dumps(report, indent=2) + "\n")
    print(report)


def poses(work):
    order = [("0", "h0", "b0"), ("-35", "39", "s15"), ("c0", "c39", "c90")]
    rows = [[Image.open(work / (n + ".png")).convert("RGB") for n in row] for row in order]
    board(
        "acting.jpg",
        [
            ("睜眼", "半閉眼", "閉眼"),
            ("左向斜側面", "右向斜側面", "微笑與視線"),
            ("灰模　正面", "灰模　斜側面", "灰模　側面"),
        ],
        rows,
    )


if __name__ == "__main__":
    work = Path(sys.argv[1])
    elevations(work)
    if "--match-only" not in sys.argv:
        poses(work)
