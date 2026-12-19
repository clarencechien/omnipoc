"""Write the title, weather, celebration effects, and bilingual lyrics."""
import json
import random
from pathlib import Path


def timestamp(seconds):
    t = round(seconds * 100)
    return f"0:{t // 6000:02d}:{t // 100 % 60:02d}.{t % 100:02d}"


def srt(seconds):
    return "0" + timestamp(seconds).replace(".", ",") + "0"


HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
YCbCr Matrix: TV.709
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: JA,Noto Sans CJK JP,74,&H00F0FAFF,&H000000FF,&H14150C0B,&H60150C0B,-1,0,0,0,100,100,1,0,1,3.6,2,2,24,24,96,1
Style: ZH,Noto Sans CJK TC,53,&H00A3E2FF,&H000000FF,&H10150C0B,&H50150C0B,-1,0,0,0,100,100,1,0,1,3,2,2,24,24,38,1
Style: Title,Noto Serif CJK JP,151,&H00DAF3FF,&H000000FF,&H50241B16,&H40261813,-1,0,0,0,100,100,3,0,1,2,4,5,0,0,0,1
Style: Roman,DejaVu Sans,37,&H009CC6FF,&H000000FF,&H50241B16,&H40261813,-1,0,0,0,100,100,12,0,1,1,2,5,0,0,0,1
Style: FX,DejaVu Sans,36,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def write_overlays(folder, timeline):
    rng = random.Random(441)
    events = []

    def event(a, b, style, tags, text, layer=1):
        events.append(f"Dialogue: {layer},{timestamp(a)},{timestamp(b)},{style},,0,0,0,,{{{tags}}}{text}")

    def save(name):
        (folder / name).write_text(HEADER + "\n".join(events) + "\n", encoding="utf-8")

    event(.20, 3.42, "Title", r"\fad(400,360)\move(488,406,488,387)\blur0.8", "乾杯クエスト")
    event(.40, 3.40, "Roman", r"\fad(410,330)\move(488,518,488,500)\blur0.6", "KANPAI QUEST")

    # Snow particles restart with each change of camera.
    snow = [(76.08, 80.16, 68), (183.64, 185.4, 48), (185.4, 188.28, 45),
            (188.28, 194.08, 100), (194.08, 197.6, 36)]
    for start, end, density in snow:
        for _ in range(density):
            z = rng.uniform(.15, 1) ** 1.5
            x, y = rng.randrange(-140, 1980), rng.randrange(-690, 1050)
            speed = 55 + z * 200
            dx = round(rng.uniform(-1, .22) * speed * (end - start) * .55)
            dy = round(speed * (end - start))
            r, alpha = round(1.5 + z * 6), int(rng.uniform(65, 170))
            tags = rf"\move({x},{y},{x+dx},{y+dy})\alpha&H{alpha:02X}&\blur{r*.72:.1f}\p1"
            shape = (f"m 0 {r} b 0 {-r//2} {2*r} {-r//2} {2*r} {r} "
                     f"b {2*r} {r*2+r//2} 0 {r*2+r//2} 0 {r}")
            event(start, end, "FX", tags, shape, 0)

    for i in range(70):
        x, y, duration = rng.randint(0, 1920), rng.randint(-540, 900), rng.uniform(3, 7)
        color = rng.choice(["55ADFD", "76E3FF", "6B67E7", "FFFFCB", "DABA8C"])
        tags = (rf"\move({x},{y},{x+rng.randint(-260,240)},1190)\c&H{color}&"
                rf"\alpha&H35&\frz{i*33}\t(\frz{i*33+440})\blur0.9\p1")
        event(108.36, 108.36 + duration, "FX", tags, "m 0 0 l 13 0 13 6 0 6", 0)

    flashes = [(56.88, 57.16, "AC"), (110.68, 110.87, "CB"),
               (145.28, 145.80, "D5"), (170.84, 171.26, "35")]
    for a, b, alpha in flashes:
        tags = rf"\pos(0,0)\1c&HDBF6FF&\alpha&H{alpha}&\fad(0,{round((b-a)*1000)})\p1"
        event(a, b, "FX", tags, "m 0 0 l 1920 0 1920 1080 0 1080", 0)
    save("clean.ass")

    subtitles = []
    for i, line in enumerate(json.loads(Path(timeline).read_text(encoding="utf-8"))):
        a, b, ja, zh = line["start"], line["end"], line["ja"], line["zh"]
        fade = r"\fad(90,105)\blur0.55"
        if line["section"] == "Shout":
            fade = r"\fad(35,65)\blur0.55\fscx114\fscy114\t(0,160,\fscx100\fscy100)"
        event(a, b, "JA", fade + r"\pos(960,980)", ja, 2)
        event(a, b, "ZH", fade + r"\pos(960,1040)", zh, 2)
        subtitles.append(f"{i+1}\n{srt(a)} --> {srt(b)}\n{ja}\n{zh}\n")
    save("lyrics.ass")
    (folder / "kanpai-lyrics.srt").write_text("\n".join(subtitles), encoding="utf-8")
