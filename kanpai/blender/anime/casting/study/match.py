"""Lay out the published art, orthographic proofs and decoded movie crops.

Only crop, translation and uniform scaling are used. No tracking or rotation.
"""

import argparse
from pathlib import Path
import json
import subprocess
import sys
from PIL import Image, ImageDraw

D = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(D))
from proofs import label, thumb, save_sheet, INK, WARM, GREY, TC
from deliver import digest

ROLES = ("Bob", "Pony")
# Frame number, and (centre x, eye line, side) in source pixels.
FACES = (
    ("Bob", 0, 125, (396, 294, 528), (396, 295, 520), (310, 344, 401)),
    ("Pony", 0, 125, (405, 276, 536), (399, 280, 530), (950, 275, 387)),
    ("Bob", 2, 79, (441, 276, 544), (443, 268, 544), (361, 309, 385)),
    ("Pony", 2, 55, (444, 268, 542), (436, 265, 542), (886, 249, 357)),
)
# Manually located margins in the unscaled first and 36th frame.
WIDE = {
    "Bob": ((1, 435, 637, 81, 661), (36, 438, 637, 57, 681)),
    "Pony": ((1, 637, 839, 69, 664), (36, 637, 836, 40, 694)),
}


# Compare the same instants for both performers. The labels use the original
# frame numbers, not the portrait reel's separate 116-frame clock.
REACTIONS = {
    42: ("剛轉頭", (416, 322, 322), (857, 266, 316)),
    55: ("馬尾先笑", (390, 321, 334), (883, 250, 346)),
    68: ("短髮剛張嘴", (361, 327, 348), (864, 254, 345)),
    79: ("短髮也笑了", (360, 309, 377), (863, 264, 352)),
}


def exchange(frames, data, dest):
    import math

    side, pad, gutter = 346, 36, 7
    start, y = 152, 167
    w = start + side * 4 + gutter * 3 + pad
    low = y + side * 2 + gutter
    page = Image.new("RGB", (w, low + 478), INK)
    d = ImageDraw.Draw(page)
    label(d, pad, 55, "乾杯クエスト    /    兩個人的視線", 42, True)
    label(d, w-pad, 55, "KANPAI QUEST    /    EYE LINES", 23, True, WARM, "rm")
    for n, (f, item) in enumerate(REACTIONS.items()):
        x = start + n * (side + gutter)
        label(d, x, y-39, f"F {f:03}     {item[0]}", 26, True, WARM)
        for i, (who, pose) in enumerate(zip(ROLES, item[1:])):
            top = y + i * (side + gutter)
            page.paste(thumb(crop(frames[f], pose), (side, side)), (x, top))
            if not n:
                label(d, pad, top + 34, TC[who], 30, True)
    label(d, pad, low+65, "第 36 格    /    俯視方向示意", 29, True)
    label(d, pad, low+122, "短髮和馬尾並排站，畫面下方是舞台正前方。", 23, False, GREY)
    label(d, pad, low+165, "虛線連接兩人，實線代表眼睛控制器的方向。", 23, False, GREY)
    label(d, pad, low+238, "看向同事時，眼睛仍偏向舞台前方。", 25, True, WARM)
    label(d, pad, low+291, "畫面中的眼神還會受眼球形狀、眼白和視角影響。", 23, False, GREY)
    label(d, pad, low+330, "圖中角度是水平投影，沒有計入兩人眼睛的高度差。", 23, False, GREY)
    pts = []
    for i, who in enumerate(ROLES):
        gaze = data[who][35]["gaze"]
        a = math.radians(gaze["yaw_from_stage_front_deg"])
        x = 821 + i * 560
        y0 = low + 128 + round(i*560/math.tan(math.radians(data["Bob"][35]["gaze"]["yaw_to_partner_deg"])))
        pts.append((x, y0))
        label(d, x, y0-43, TC[who], 28, True, GREY, "mm")
        d.line((x, y0, x, y0+203), fill="#807874", width=2)
        dx, dy = math.sin(a), math.cos(a)
        tx, ty = x + 287*dx, y0 + 287*dy
        d.line((x, y0, tx, ty), fill=WARM, width=6)
        d.polygon([(tx,ty), (tx-24*dx+10*dy,ty-24*dy-10*dx),
                   (tx-24*dx-10*dy,ty-24*dy+10*dx)], fill=WARM)
        mid = 90 - math.degrees(a)
        d.arc((x-94,y0-94,x+94,y0+94), min(90,mid), max(90,mid), fill=WARM, width=4)
        label(d, x+(-1 if not i else 1)*78, y0+156, f"{abs(math.degrees(a)):.1f}°",
              27, True, WARM, "mm")
    (x0, y0), (x1, y1) = pts
    for n in range(21):
        a = n / 21
        b = a + 0.027
        d.line((x0+a*(x1-x0), y0+a*(y1-y0), x0+b*(x1-x0), y0+b*(y1-y0)), fill=GREY, width=3)
    for x, y0 in pts:
        d.ellipse((x-11, y0-11, x+11, y0+11), fill="#fff8ee")
    label(d, 1101, low+425, "舞台正前方", 23, True, GREY, "mm")
    save_sheet(page, dest)


def stills():
    movie = D / "study/five.mp4"
    if digest(movie) != json.loads(movie.with_suffix(".json").read_bytes())["movie"]["file_sha256"]:
        raise ValueError("Need the five-second release. Check your Git LFS download.")
    frames = sorted({n for _, _, n, *_ in FACES} | {1, 36} | set(REACTIONS))
    pick = "+".join(f"eq(n\\,{f-1})" for f in frames)
    data = subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-xerror", "-threads", "2",
        "-i", str(movie), "-an", "-filter_threads", "2",
        "-vf", f"select={pick},format=rgb24", "-fps_mode", "passthrough",
        "-f", "rawvideo", "-"
    ])
    size = 1280 * 720 * 3
    assert len(data) == size * len(frames)
    return {
        n: Image.frombytes("RGB", (1280, 720), data[i * size:(i + 1) * size])
        for i, n in enumerate(frames)
    }


def crop(im, pose):
    cx, eyes, w = pose
    x = cx - w // 2
    y = round(eyes - w * 0.443)
    assert x >= 0 and y >= 0 and x + w <= im.width and y + w <= im.height
    return im.crop((x, y, x + w, y + w))


def faces(frames, dest):
    ref = Image.open(D / "expression.jpg")
    width = 424
    x = 206
    gap = 8
    edge = x + 3 * width + 2 * gap + 30
    page = Image.new("RGB", (edge, 162 + 4 * width + 3 * gap + 32 + 90), INK)
    d = ImageDraw.Draw(page)
    label(d, 30, 51, "乾杯クエスト    /    從設定到特寫", 40, True)
    label(d, edge - 30, 53, "KANPAI QUEST     /     CLOSE-UPS", 21, True, WARM, "rm")
    for col, title in enumerate(("角色設定", "3D    /    棚拍", "3D    /    五秒成片")):
        label(d, x + col * (width + gap), 125, title, 28, True, WARM if col == 2 else GREY)
    for i, (who, pose, f, art, model, shot) in enumerate(FACES):
        top = 162 + (width + gap) * i + (32 if i > 1 else 0)
        left = 214 + 723 * pose
        a = 187 + 1508 * ROLES.index(who)
        label(d, 30, top + 33, TC[who], 32, True)
        label(d, 30, top + 82, ("微笑", "大笑")[pose == 2], 25, True, GREY)
        label(d, 30, top + width - 35, f"F {f:03}", 25, True, WARM)
        for j, loc in enumerate((art, model, shot)):
            y = a + 723 * j
            src = ref.crop((left, y, left + 716, y + 716)) if j < 2 else frames[f]
            page.paste(thumb(crop(src, loc), (width, width)), (x + (width + gap) * j, top))
    label(d, 30, page.height - 49,
          "各欄按眼睛高度對齊，保留原本的臉部比例。視角和光線不同。格號指右欄，從 1 起算。",
          23, False, GREY)
    save_sheet(page, dest)


def bodies(frames, report, dest):
    margin, w, gap = 36, 248, 5
    group = w * 4 + gap * 3
    width = margin * 3 + group * 2
    high, y = 702, 214
    page = Image.new("RGB", (width, y + high + 344), INK)
    d = ImageDraw.Draw(page)
    label(d, margin, 52, "乾杯クエスト    /    身形與表演", 42, True)
    label(d, width-margin, 56, "KANPAI QUEST    /    STAGING      +      01", 23, True, WARM, "rm")
    boxes = json.loads((D / "lineup/measurements.json").read_bytes())
    for j, who in enumerate(ROLES):
        left = margin + (group + margin) * j
        label(d, left, 123, TC[who] + "    /    " + who.upper(), 30, True, WARM)
        ref = Image.open(D / f"lineup/{who}.jpg")
        span = (364, 350)[j]
        photos = []
        for i, key in enumerate(("ref", "model")):
            base = 28 + i * (span + 5)
            _, _, top, bottom = boxes[who]["front"][key]
            photos.append((ref, base, base + span, top + 116, bottom + 116))
        for f, x0, x1, top, bottom in WIDE[who]:
            photos.append((frames[f], x0, x1, top, bottom))
        for i, (pic, x0, x1, top, bottom) in enumerate(photos):
            x = left + i * (w + gap)
            label(d, x, y-31, ("正面設定", "正交棚拍", "成片   /   F 001", "成片   /   F 036")[i],
                  24, True, GREY if i < 2 else WARM)
            scale = high / (bottom - top)
            out_w = round((x1 - x0) * scale)
            tile = thumb(pic.crop((x0, top, x1, bottom)), (out_w, high))
            if out_w > w:
                start = (out_w - w) // 2
                tile = tile.crop((start, 0, start + w, high))
            page.paste(tile, (x + (w - tile.width) // 2, y))
        r = report[who][35]
        rise = r["rise_mm"]
        turn = r["turn_degrees"]
        label(d, left, y+high+56, "第 1 格到第 36 格      /      1.40 秒", 25, True, GREY)
        for n, (title, v, unit) in enumerate((
                ("左手腕升降", rise["Wrist.L"]/10, "cm"),
                ("左肩關節升降", rise["Arm.L"]/10, "cm"),
                ("胸廓轉角", turn["Chest"], "°"),
                ("頭部轉角", turn["Skull"], "°"))):
            x = left + n * (w+gap)
            label(d, x, y+high+120, title, 25, False, GREY)
            fmt = f"{v:+.1f} cm" if unit == "cm" else f"{v:.1f}°"
            label(d, x, y+high+177, fmt, 37, True, WARM if n < 2 else "#fdf5ec")
    label(d, margin, page.height - 93,
          "每欄將髮頂到鞋底等比放到同高，保留原視角與站姿。比較同一人的比例，不用這張圖比較兩人身高。",
          25, False, GREY)
    label(d, margin, page.height - 45,
          "升降取自 Blender 世界座標，向上為正。轉角量兩格的三維朝向差。手腕可以靠彎肘抬高，肩膀不必跟著等量上升。",
          25, False, GREY)
    save_sheet(page, dest)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("poses", type=Path)
    p.add_argument("folder", type=Path)
    args = p.parse_args()
    args.folder.mkdir(parents=True, exist_ok=True)
    frames = stills()
    faces(frames, args.folder / "close.jpg")
    report = json.loads(args.poses.read_bytes())
    bodies(frames, report, args.folder / "standing.jpg")
    exchange(frames, report, args.folder / "exchange.jpg")
