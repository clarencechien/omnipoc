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


def trio(who, views, dest):
    # Uniform scale of one image pixel to one drawing unit for each view.
    xpad = 28
    ypad = 116
    sep = 18
    padding = {
        "Bob": (182, 156, 178),
        "Pony": (175, 168, 175),
        "Lead": (187, 168, 185),
        "Junior": (183, 167, 183),
        "Host": (264, 182, 254),
        "Senior": (253, 197, 253),
    }[who]
    h = views[0][0].height
    height = h + ypad + 67
    width = xpad * 2 + sum(padding) * 4 + sep * 2 + 3 * 5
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
            x += 2 * sz + (5 if k == 0 else sep)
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


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--turns", nargs="+")
    p.add_argument("--cast", action="store_true")
    args = p.parse_args()
    if args.turns:
        turnarounds(args.work, args.dest, args.turns)
    elif args.cast:
        cast_page(args.work, args.dest)
    else:
        expression_page(args.work, args.dest)
