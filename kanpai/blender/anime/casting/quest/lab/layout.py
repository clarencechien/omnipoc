"""Contact sheet of the actual fit masks and reprojected hair guides.

The guide view is schematic. Each path is reconstructed on the sampled
6 x 10 cage here. roots.attach uses the full-resolution cross sections.
"""

import argparse
import json
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import numpy as np

DARK = "#0e141c"
BG = "#19232f"
GOLD = "#ffce81"
LIGHT = "#f9f4eb"
GREY = "#b5c2ce"
GREEN = "#81dfc5"
BLUE = "#78b5ff"
RUST = "#f58d6e"
NAMES = dict(
    Bob="短髮同事", Pony="馬尾同事", Lead="主角", Junior="後輩", Senior="前輩", Host="店長"
)


@lru_cache(None)
def font(size):
    return ImageFont.truetype("NotoSansCJK-Bold.ttc", size, index=3)


def silhouettes(path):
    with Image.open(path) as read:
        pixels = np.asarray(read.convert("RGB"))
    h, w = pixels.shape[:2]
    if h % 3 or w % 2:
        raise ValueError("Unexpected montage")
    first, second = np.split(np.split(pixels, 3)[1], 2, axis=1)

    def labels(x):
        return x[..., 0].astype(int) // 255 + 2 * (x[..., 2].astype(int) // 255)

    arrays = [labels(q) for q in (first, second)]
    if not np.array_equal(arrays[0] >= 2, arrays[1] >= 2):
        raise ValueError("Two different reference profiles")
    palette = np.asarray(
        [list(bytes.fromhex(c[1:])) for c in [BG, RUST, BLUE, LIGHT]], dtype=np.uint8
    )
    ids = np.flatnonzero((arrays[0] + arrays[1]).any(axis=0))
    for array in arrays:
        region = array[:, max(0, ids[0] - 2) : ids[-1] + 3]
        img = Image.fromarray(palette[region])
        scale = min(202 / img.width, 246 / img.height)
        yield img.resize(
            (round(img.width * scale), round(img.height * scale)), Image.Resampling.LANCZOS
        )


def guides(folder):
    """Plot only accepted guides in a common three-quarter projection."""
    with np.load(folder / "body.npz", allow_pickle=False) as data:
        locks = data["hair"].reshape(-1, 10, 6, 3).astype(float)
        head = data["head"]
    with np.load(folder / "links.npz", allow_pickle=False) as data:
        w = locks[data["lock_id"]]
        a = data["angle"] * 6 / (2 * np.pi)
    i = np.floor(a).astype(int)
    ids = np.arange(len(w))[:, None], np.arange(10)
    first, second = [w[(*ids, (i + t) % 6)] for t in range(2)]
    xyz = first + (a - i)[..., None] * (second - first)
    mat = np.array([[0.8, 0.6, 0.0], [0.0, 0.0, -1.0], [-0.6, 0.8, 0.0]])
    rays = xyz @ mat.T
    skin = head @ mat.T
    whole = np.vstack((rays.reshape(-1, 3), skin))
    centre = (whole.min(0) + whole.max(0)) * 0.5
    scale = 690.0 / np.ptp(whole, axis=0)[:2].max()
    points = (rays - centre) * scale + np.array([368, 368, 0])
    head = (skin - centre) * scale + np.array([368, 368, 0])
    plate = Image.new("RGB", (736, 736), BG)
    draw = ImageDraw.Draw(plate)
    # Front/back passes with a sampled face profile in between.
    mean = points[..., 2].mean(axis=1)
    order = np.argsort(-mean)
    for behind, color in [(True, "#637183"), (False, GREEN)]:
        if not behind:
            from scipy.spatial import ConvexHull

            draw.polygon(
                [tuple(x) for x in head[ConvexHull(head[:, :2]).vertices, :2]], fill="#2b3c4a"
            )
        for j in order:
            if (mean[j] > 0) == behind:
                draw.line([tuple(p) for p in points[j, :, :2]], fill=color, width=2)
    return plate.resize((246, 246), Image.Resampling.LANCZOS)


def render(root, data, dest):
    page = Image.new("RGB", (1624, 1542), DARK)
    draw = ImageDraw.Draw(page)

    def label(x, y, text, color=LIGHT, size=23, anchor="lm"):
        draw.text((x, y), text, font=font(size), fill=color, anchor=anchor)

    label(40, 60, "乾杯クエスト", size=50)
    label(396, 68, "六人角色測試    /    側面輪廓與髮絲", GOLD, 30)
    label(1584, 65, "charbaby    ×    Mesh2Hair", GREEN, 27, "rm")
    label(40, 134, "上半身側面  IoU", size=27)
    for x, color, text in [(306, LIGHT, "重疊"), (470, BLUE, "僅設定圖"), (685, RUST, "僅模型")]:
        draw.rectangle([x, 124, x + 19, 143], fill=color)
        label(x + 34, 134, text, GREY)
    label(1584, 134, "右圖顯示新增髮絲的走向與通過篩選的數量", GREY, 23, "rm")
    for i, (key, name) in enumerate(NAMES.items()):
        x, y = 40 + 782 * (i % 2), 184 + 428 * (i // 2)
        d = data["actors"][key]
        before, after = d["charbaby"]["upper_body_iou"]["profile"]
        groom = d["mesh2hair"]
        draw.rectangle((x, y, x + 761, y + 406), fill=BG)
        label(x + 26, y + 45, name, size=30)
        label(x + 157, y + 47, key, GREY, 19)
        label(x + 458, y + 46, f"{before:.1%}  →  {after:.1%}", GOLD, 24, "rm")
        label(x + 731, y + 46, f"{groom['bound']:,}  /  {groom['traced']:,} 條", GREEN, 26, "rm")
        for offset, caption, picture in zip(
            (129, 356, 609),
            ("原始", "調整後", "髮束投影"),
            (*silhouettes(root / key / "overlap.png"), guides(root / key)),
            strict=True,
        ):
            page.paste(picture, (x + offset - picture.width // 2, y + 207 - picture.height // 2))
            label(x + offset, y + 362, caption, GREY, 24, "mm")
        draw.line((x + 469, y + 96, x + 469, y + 369), fill="#354656", width=2)
    label(
        40,
        1492,
        "上半身以靜止姿勢量測。馬尾左上方的藍色包含設定稿的頭髮。右圖為綁定示意，實際光影請看動態試片。",
        GREY,
        23,
    )
    page.save(dest, quality=95, subsampling=0)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("work", type=Path)
    p.add_argument("data", type=Path)
    p.add_argument("dest", type=Path)
    args = p.parse_args()
    render(args.work, json.loads(args.data.read_bytes()), args.dest)
