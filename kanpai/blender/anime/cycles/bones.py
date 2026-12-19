"""Project the measured armature joints over the cut, with an independent full-body view."""

import sys, json, subprocess, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

D = Path(__file__).resolve().parent
sys.path[:0] = [str(D.parent / "ensemble")]
from beats import BOUNDS, timing

FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
F = [ImageFont.truetype(FONT, x, index=3) for x in (18, 22, 30)]
WHITE = "#f9fbfc"
AQUA = "#52f2d1"
GOLD = "#ffc065"
INK = "#101926"
MUTED = "#a3b4c7"
SCENES = {"11": "居酒屋", "19": "辦公室", "28d": "合照", "30b": "雪夜"}
LINKS = [(0, 1), (1, 2), (1, 3), (3, 4), (4, 5), (5, 6), (0, 7), (7, 8), (8, 9)]


def draw_armature(draw, p, c, width=3):
    for i, j in LINKS:
        draw.line((tuple(p[i]), tuple(p[j])), fill=INK, width=width + 2)
        draw.line((tuple(p[i]), tuple(p[j])), fill=c, width=width)
    for i in (0, 2, 4, 5, 6, 7, 8, 9):
        draw.circle(tuple(p[i]), width + 1, fill=WHITE, outline=INK, width=1)


def card(cut, frame, pose, cams, base):
    card = Image.new("RGB", (1280, 720), INK)
    shot = base.resize((960, 540), Image.Resampling.LANCZOS)
    d = ImageDraw.Draw(shot)
    start, n = timing(cut)
    cam = "Detail" if start <= frame - 1 < start + n else "Master"
    M = np.asarray(cams[cam]).T
    for name in sorted(pose, key=lambda s: s.startswith("Lead")):
        v = np.asarray(pose[name])
        pp = np.column_stack((v, np.ones(len(v)))) @ M
        if pp[:, 3].min() <= 0:
            continue
        xy = (pp[:, :2] / pp[:, 3, None] * [1, -1] + 1) * [480, 270]
        lead = name.startswith("Lead")
        draw_armature(
            d, xy, (AQUA if name.endswith(".L") else GOLD) if lead else "#8aafce", 3 if lead else 1
        )
    card.paste(shot, (0, 90))
    d = ImageDraw.Draw(card)
    d.text((30, 22), "乾杯クエスト   /   關節檢視", font=F[2], fill=WHITE)
    d.text(
        (455, 31),
        f"{cut}   {SCENES[cut]}     •     {frame:03}  /  {BOUNDS[cut][1]-BOUNDS[cut][0]}",
        font=F[1],
        fill=MUTED,
    )
    d.text((992, 30), "主角全身   /   正交投影", font=F[1], fill=WHITE)
    d.text((32, 657), "左側", fill=AQUA, font=F[1])
    d.text((120, 657), "右側", fill=GOLD, font=F[1])
    d.text((208, 657), "其他角色", fill="#8aafce", font=F[1])
    d.text((490, 657), "關節依實際攝影機投影，顯示被遮擋的部位", font=F[0], fill=MUTED)
    lead = np.array([pose["Lead.R"], pose["Lead.L"]])
    origin = lead[0, 0]
    yaw = {"11": 0.58, "28d": -0.44, "19": 0.25, "30b": 0.33}[cut]
    x = (lead - origin) @ [math.cos(yaw), math.sin(yaw), 0]
    y = lead[:, :, 2]
    scale = min(236, 258 / max(0.1, np.ptp(x)))
    xy = np.stack([1120 + (x - (x.max() + x.min()) * 0.5) * scale, 494 - y * scale], axis=2)
    for z in range(5):
        yy = int(494 - z * 0.45 * scale)
        d.line((986, yy, 1254, yy), fill="#243248", width=1)

    def flex(a, b, c):
        v = b - a
        w = c - b
        return round(
            math.degrees(math.acos(np.clip(v @ w / (np.linalg.norm(v) * np.linalg.norm(w)), -1, 1)))
        )

    d.text((995, 514), "屈曲角度", fill=WHITE, font=F[0])
    for x, label in [(1062, "左"), (1190, "右")]:
        d.text((x, 554), label, fill=AQUA if x == 1062 else GOLD, font=F[0])
    for yy, label in [(598, "肘"), (641, "膝")]:
        d.text((995, yy), label, fill=MUTED, font=F[1])
    for i, (p, c, x) in enumerate(zip(lead, (GOLD, AQUA), (1190, 1062))):
        draw_armature(d, xy[i], c, 5)
        for yy, start in [(598, 4), (641, 7)]:
            d.text((x, yy), str(flex(*p[start : start + 3])) + "°", fill=c, font=F[1])
    return card


def make(work, out):
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-xerror",
        "-y",
        "-f",
        "rawvideo",
        "-s",
        "1280x720",
        "-pix_fmt",
        "rgb24",
        "-r",
        "25",
        "-i",
        "-",
        "-i",
        str(out / "four.mp4"),
        "-map",
        "0:v",
        "-map",
        "1:a",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "16",
        "-threads",
        "3",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "copy",
        "-movflags",
        "+faststart",
        str(out / "bones.mp4"),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for cut, (a, b) in BOUNDS.items():
            seq = json.loads((work / (cut + "-poses.json")).read_text())
            for i in range(b - a):
                p, cams = seq[round(i * len(seq) / (b - a))]
                with Image.open(work / "frames" / cut / f"{i+1:04}.png") as image:
                    proc.stdin.write(card(cut, i + 1, p, cams, image).tobytes())
    if proc.returncode:
        raise RuntimeError("Could not encode skeleton review")


if __name__ == "__main__":
    make(*map(Path, sys.argv[1:]))
