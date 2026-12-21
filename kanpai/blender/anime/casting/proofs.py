"""Lay out the inspection renders with the art, preserving the two sources."""

import argparse, json, os
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

D = Path(__file__).resolve().parent
INK = "#211f21"
WARM = "#ebb482"
WHITE = "#fdf5ec"
GREY = "#c8beb9"
FONT = Path(os.getenv("KANPAI_FONTS", "/usr/share/fonts/opentype/noto"))
TC = {"Bob": "短髮", "Pony": "馬尾", "Lead": "主角", "Junior": "後輩", "Senior": "前輩", "Host": "店長"}


def font(n, bold=False):
    name = "NotoSansCJK-" + ("Bold" if bold else "Regular") + ".ttc"
    return ImageFont.truetype(str(FONT / name), n, index=3)


def label(d, x, y, txt, size, bold=False, tint=WHITE, anchor="lm"):
    d.text((x, y), txt, font=font(size, bold), fill=tint, anchor=anchor)


def thumb(f, size):
    if isinstance(f, Path):
        f = Image.open(f)
    return f.convert("RGB").resize(size, Image.Resampling.LANCZOS)


def cast_page(work, dest):
    board = Image.open(D.parent / "atelier" / "references" / "heads.png")
    w = 708
    g = 7
    pad = 41
    left = 221
    top = 207
    width = left + 3 * w + 2 * g + pad
    height = top + 4 * w + 2 * g + 95 + 85
    page = Image.new("RGB", (width, height), INK)
    d = ImageDraw.Draw(page)
    label(d, pad, 67, "乾杯クエスト    /    六人試鏡", 60, True)
    label(
        d, width - pad, 74, "KANPAI QUEST     /     CHARACTER TEST     +     01", 31, True, WARM, "rm"
    )
    for i, names in enumerate((("Lead", "Junior", "Senior"), ("Bob", "Pony", "Host"))):
        y = top + (2 * w + g + 95) * i
        for j, who in enumerate(names):
            x = left + j * (w + g)
            label(d, x, y - 44, f"0{3*i+j+1}      {TC[who]}      {who.upper()}", 33, True, WARM)
            ref = board.crop((j * 512 + 2, i * 512 + 2, (j + 1) * 512 - 2, (i + 1) * 512 - 2))
            page.paste(thumb(ref, (w, w)), (x, y))
            page.paste(thumb(work / f"{who}-cast.jpg", (w, w)), (x, y + w + g))
        for row in (0, 1):
            pos = y + (w + g) * row
            label(d, pad, pos + 52, "設定圖" if row == 0 else "3D", 39, True)
            label(d, pad, pos + 105, "ImageGen" if row == 0 else "Cycles", 27, True, GREY)
    label(
        d,
        pad,
        height - 45,
        "每組上排為角色設定，下排為三維角色在相同表情與相近視角下的獨立算圖。",
        28,
        False,
        GREY,
    )
    page.save(dest, quality=94, subsampling=0, optimize=True)


def expression_page(work, dest):
    board = Image.open(D / "ref" / "expressions.png")
    w = 716
    g = 7
    pad = 37
    left = 214
    top = 187
    width = left + 3 * w + 2 * g + pad
    height = top + 4 * w + 2 * g + 69 + 83
    page = Image.new("RGB", (width, height), INK)
    d = ImageDraw.Draw(page)
    label(d, pad, 64, "乾杯クエスト    /    表情設定與立體試鏡", 55, True)
    label(d, width - pad, 70, "KANPAI QUEST     /     CASTING     +     02", 31, True, WARM, "rm")
    for j, p in enumerate(["微笑", "開口", "大笑"]):
        x = left + j * (w + g)
        label(d, x, 145, f"0{j+1}     {p}", 32, True, WARM)
    for i, who in enumerate(("Bob", "Pony")):
        y = top + (2 * w + g + 69) * i
        for j, pose in enumerate(("soft-0", "open-0", "laugh--28" if i == 0 else "laugh--27")):
            x = left + j * (w + g)
            ref = board.crop((j * 512 + 3, i * 512 + 3, (j + 1) * 512 - 3, (i + 1) * 512 - 3))
            page.paste(thumb(ref, (w, w)), (x, y))
            page.paste(thumb(work / f"{who}-{pose}.jpg", (w, w)), (x, y + w + g))
        for row in (0, 1):
            pos = y + (w + g) * row
            label(d, pad, pos + 52, TC[who], 39, True)
            label(d, pad, pos + 104, who.upper(), 26, True, GREY)
            label(d, pad, pos + w - 83, "設定圖" if row == 0 else "3D", 36, True, WARM)
            label(d, pad, pos + w - 32, "ImageGen" if row == 0 else "Cycles", 26, False, GREY)
    label(
        d,
        pad,
        height - 47,
        "每位角色上排為設定，下排為同一套三維模型控制表情與轉頭後的獨立算圖。",
        28,
        False,
        GREY,
    )
    page.save(dest, quality=94, subsampling=0, optimize=True)


def turn_analysis(work, who):
    from measure import segmentation, ART
    from sizing import CHART
    from scipy.ndimage import binary_erosion, distance_transform_edt

    art = Image.open(D.parent / "turn" / "refs" / (who + ".png")).convert("RGB")
    masks = segmentation(who)
    c = CHART[who]
    views = []
    results = {}
    for j, view in enumerate(["front", "side", "back"]):
        column = ART[who][j]
        render = Image.open(work / (who + "-" + view + ".png")).convert("RGBA")
        w, h = render.size
        if h != art.height:
            raise ValueError("Set viewer to 1.0 times the art resolution")
        left = column - w // 2
        ref = art.crop((left, 0, left + w, h))
        actual = np.asarray(render)[:, :, 3] >= 128
        sketch = masks[j][:, left : left + w]
        if sketch.shape != actual.shape:
            raise ValueError((ref.size, actual.shape, sketch.shape))
        rect = (0, c.chin + 6, int(c.wrist[2] + c.palm), h)

        def iou(s, t):
            return round(float(np.count_nonzero(s & t) / np.count_nonzero(s | t)), 4)

        totals = {"silhouette": iou(actual, sketch)}
        for tag, start, stop in zip(["head", "upper", "lower"], rect, rect[1:]):
            totals[tag] = iou(actual[start:stop], sketch[start:stop])
        p = actual ^ binary_erosion(actual)
        q = sketch ^ binary_erosion(sketch)
        near = np.r_[distance_transform_edt(~q)[p], distance_transform_edt(~p)[q]]
        totals["contour_px_med"] = round(float(np.median(near)), 2)
        totals["contour_px_p95"] = round(float(np.percentile(near, 95)), 2)
        for key, arr in [("ref", sketch), ("model", actual)]:
            yy, xx = np.where(arr)
            totals[key] = [int(xx.min() - w // 2), int(xx.max() - w // 2), int(yy.min()), int(yy.max())]
        results[view] = totals
        bg = tuple(int(item) for item in np.median(np.asarray(art)[:, :24], axis=(0, 1)))
        plate = Image.new("RGB", render.size, bg)
        plate.paste(render, (0, 0), render.getchannel("A"))
        views.append((ref, plate))
    return views, results


# Plate bounds are shared with the six-person height comparison.
SIDE_MARGINS = {
    "Bob": (182, 156, 178),
    "Pony": (175, 168, 175),
    "Lead": (187, 168, 185),
    "Junior": (183, 167, 183),
    "Host": (264, 182, 254),
    "Senior": (253, 197, 253),
}
PLATE_X = 28
PLATE_Y = 116
PLATE_GAP = 5


def trio(who, views, dest):
    # Uniform scale of one image pixel to one drawing unit for each view.
    xpad = PLATE_X
    ypad = PLATE_Y
    sep = 18
    padding = SIDE_MARGINS[who]
    h = views[0][0].height
    height = h + ypad + 67
    width = xpad * 2 + sum(padding) * 4 + sep * 2 + 3 * PLATE_GAP
    page = Image.new("RGB", (width, height), INK)
    d = ImageDraw.Draw(page)
    label(d, xpad, 40, "乾杯クエスト    /    " + TC[who] + "   " + who.upper(), 37, True)
    label(d, width - xpad, 42, "TURNAROUND     /     " + str(h) + " PX", 23, True, WARM, "rm")
    x = xpad
    for j, (src, pic) in enumerate(views):
        kind = ["正面", "側面", "背面"][j]
        for k, frame in enumerate([src, pic]):
            sz = padding[j]
            left = frame.width // 2 - sz
            label(
                d,
                x,
                89,
                kind + "     " + ("設定" if k == 0 else "3D   /   Cycles"),
                23,
                True,
                GREY if k == 0 else WARM,
            )
            page.paste(frame.crop((left, 0, left + 2 * sz, h)), (x, ypad))
            x += 2 * sz + (PLATE_GAP if k == 0 else sep)
    label(
        d,
        xpad,
        height - 36,
        "三組皆為左圖原設定、右圖同一具綁定模型的正交算圖。每組沿用設定集的高度與比例。",
        22,
        False,
        GREY,
    )
    page.save(dest, quality=94, optimize=True, subsampling=0)


def height_page(plates, dest):
    """Align all twelve front views to the same floor and metres per pixel.

    The inputs are the committed comparison plates so this review can be
    reproduced without running Cycles. Each pair uses a single uniform
    rescale determined by the design, including hair and shoes.
    """
    from sizing import CHART

    people = ("Bob", "Pony", "Lead", "Junior", "Senior", "Host")
    scale = 500  # px per metre
    gap = 7
    first = 119
    margin = 31
    widths = [round(2 * SIDE_MARGINS[p][0] * CHART[p].unit * scale) for p in people]
    width = first + sum(widths) + (len(widths) - 1) * gap + margin
    rise = round(1.88 * scale)
    depth = 32
    rows = (190, 190 + rise + depth + 81)
    height = rows[-1] + rise + depth + 100
    page = Image.new("RGB", (width, height), INK)
    d = ImageDraw.Draw(page)
    label(d, margin, 54, "乾杯クエスト    /    六人身形與頭身比", 47, True)
    label(
        d,
        width - margin,
        59,
        "KANPAI QUEST      /      CAST LINEUP      +      05",
        26,
        True,
        WARM,
        "rm",
    )

    for i, y in enumerate(rows):
        base = y + rise
        label(d, margin - 4, y - 38, ("設定稿", "3D")[i], 26, True, WARM)
        x = first
        for who, w in zip(people, widths):
            c = CHART[who]
            with Image.open(plates / (who + ".jpg")) as sheet:
                src_w = 2 * SIDE_MARGINS[who][0]
                start = PLATE_X + i * (src_w + PLATE_GAP)
                front = sheet.crop((start, PLATE_Y, start + src_w, sheet.height - 67))
            factor = scale * c.unit
            h = round(front.height * factor)
            top = base - round(c.floor * factor)
            assert top >= y and top + h <= base + depth
            bg = tuple(int(v) for v in np.median(np.asarray(front)[:, :8], axis=(0, 1)))
            d.rectangle((x, y, x + w - 1, base + depth - 1), fill=bg)
            page.paste(thumb(front, (w, h)), (x, top))
            heads = (c.floor - c.crown) / (c.chin - c.crown)
            title = (
                f"{TC[who]}    {who.upper()}"
                if i == 0
                else f"{100 * c.height:.1f} cm    /    {heads:.2f} 頭身"
            )
            label(d, x + w // 2, y - 38, title, 29 if i == 0 else 24, True, WARM if i else WHITE, "mm")
            x += w + gap
        for cm in range(0, 181, 10):
            mark = base - round(cm * scale / 100)
            major = cm % 30 == 0
            d.line(
                (first - (28 if major else 14), mark, first - 6, mark),
                fill=WARM if major else GREY,
                width=2,
            )
            if major:
                label(d, first - 38, mark, str(cm), 22, False, GREY, "rm")
    label(
        d,
        margin,
        height - 53,
        "上下排共用同一把公分尺。以各角色的設定身高對齊鞋底，包含鞋跟與髮型。頭身比使用頭頂到下巴的距離，數字為建模時的比例設定。",
        24,
        False,
        GREY,
    )
    page.save(dest, quality=93, optimize=True, subsampling=0)


def turnarounds(work, out, actors):
    out.mkdir(parents=True, exist_ok=True)
    stats = {}
    for who in actors:
        views, results = turn_analysis(work, who)
        stats[who] = results
        print(
            who,
            "    ".join(
                f'{k}   {r["silhouette"]:.3f}   head {r["head"]:.3f}   p95 {r["contour_px_p95"]}'
                for k, r in results.items()
            ),
        )
        trio(who, views, out / (who + ".jpg"))
    (out / "measurements.json").write_text(json.dumps(stats, indent=2) + "\n")
    if set(actors) == set(SIDE_MARGINS):
        height_page(out, out / "height.jpg")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--turns", nargs="+")
    p.add_argument("--cast", action="store_true")
    p.add_argument("--height", action="store_true")
    args = p.parse_args()
    if args.turns:
        turnarounds(args.work, args.dest, args.turns)
    elif args.height:
        height_page(args.work, args.dest)
    elif args.cast:
        cast_page(args.work, args.dest)
    else:
        expression_page(args.work, args.dest)
