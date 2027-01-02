"""Side-by-side 25 fps review. Every pair shares the same master tick.

No frame interpolation or correction happens here. The crops magnify genuine
renders for the review reel only. The music video keeps the full frame.
"""

import argparse
import json
from pathlib import Path
import shutil
import tempfile
from cut_motion import BOUNDS, LENGTH, FPS, COLOUR, digest, note, run, video_check, frame_hashes
from sweep_edit import BASE, SOURCE
from sweep_render import compression

# Shot, in and out inclusive, crop centre, unit (6:5), title, where to look.
CAST = [
    ("21", 27, 78, 628, 300, 65, "男主角", "起跳時右臂抬起，左手張開"),
    ("21", 25, 76, 408, 322, 64, "後輩", "看淺色外套從鎖骨延伸到手肘的弧線"),
    ("21", 33, 84, 880, 390, 78, "前輩", "留意左肩跟著酒杯抬高，右手慢一步放開"),
    ("21", 27, 78, 324, 526, 70, "短髮女生", "看粉色袖口、前臂和托杯的手"),
    ("21", 27, 78, 986, 516, 73, "馬尾女生", "看黃衫的袖根和手肘如何轉向桌心"),
    ("21", 44, 95, 168, 320, 56, "店長", "留意寬袖內的兩隻手臂"),
]
BEFORE = [
    ("02", 102, 146, 622, 374, 137, "掀暖簾", "看右肩帶起上臂，手肘在門口彎曲"),
    ("03", 1, 27, 398, 337, 83, "後排的酒杯", "看後輩右手從前排頭髮後面抬起，留意酒杯的位置"),
    ("03", 19, 71, 367, 397, 119, "入座前招手", "看短髮女生抬手，後輩在她身後回應"),
    ("03", 17, 60, 432, 595, 66, "放在裙旁的手", "看短髮女生左手放低，桌沿從手肘後方經過"),
    ("03", 20, 68, 876, 597, 69, "馬尾女生轉身", "看右手翻過來靠近褲面，再看左手抬起的時間"),
    ("03", 73, 102, 352, 405, 114, "把位子留給主角", "看後輩左手向中間那杯啤酒示意，然後收回"),
    ("04", 9, 49, 618, 370, 138, "辦公桌前", "看主角從書桌轉身時的肩背和領口"),
    ("05", 1, 20, 422, 259, 128, "拉下酒栓", "看手指扣住木柄，前臂怎麼跟著拉桿轉動"),
    ("06", 13, 60, 626, 350, 135, "抱著文件走", "重心左右交替，手臂跟著文件一起晃動"),
    ("07", 31, 75, 662, 362, 134, "交出任務卡", "看手臂往前伸時的袖山和肘彎"),
    ("08", 1, 49, 405, 422, 90, "擦吧檯", "先看手指壓住毛巾，再看第 36 格滑過折角的杯底"),
    ("09", 14, 60, 566, 335, 125, "舉起團扇", "看袖根和腋下的輪廓"),
    (
        "10",
        1,
        34,
        227,
        190,
        83,
        "後輩準備拍手",
        "蛋糕端進來，後輩左手先轉向桌面，再抬腕把掌心轉向另一隻手",
    ),
    (
        "10",
        1,
        41,
        1082,
        190,
        85,
        "前輩準備拍手",
        "前輩慢一拍，從右邊袖口看到張開的拇指和慢慢彎起的小指",
    ),
    ("10", 62, 111, 1018, 423, 102, "靠近桌邊", "看前輩的外套下襬和桌面的交界"),
    (
        "10",
        125,
        163,
        357,
        375,
        89,
        "揮手和拍手",
        "看主角放下的右手跟後輩鼓掌的左手，兩人之間要留空間",
    ),
    ("10", 164, 208, 1033, 391, 91, "拍手", "留意前輩從手肘到袖口的輪廓，合掌時手臂要留在外套前方"),
    ("11", 6, 32, 555, 485, 100, "主角右肩特寫", "沿著肩線看到手臂，注意最後十格從下方入鏡的袖口"),
    ("11", 33, 73, 644, 364, 139, "伸手碰杯", "看兩側靠桌的角度和手腕"),
    (
        "11",
        74,
        116,
        292,
        470,
        97,
        "馬尾女生收杯",
        "看黃色袖子從抬起手肘到收回杯子，另一隻手撐在桌面",
    ),
    ("11", 74, 116, 994, 470, 96, "短髮女生收杯", "看畫面右側手肘外緣，注意粉色布面上的深色三角形"),
    ("12", 76, 117, 645, 367, 140, "伸手指向上方", "看右肩和手肘依序抬高"),
    ("13", 58, 105, 492, 402, 95, "喝一口", "看白襯衫和手腕間的三角形空隙"),
    ("15", 25, 45, 280, 377, 78, "遞出報告", "看醫師左手拿著報告，淺藍襯衫和白袍的袖口分開移動"),
    ("15", 57, 104, 641, 361, 141, "聽到結果", "看主角兩手抬到臉旁，轉身時袖口跟著手腕走"),
    ("16", 14, 59, 745, 321, 128, "抓吊環", "看肩膀往上旋轉，袖根跟著伸長"),
    ("17", 41, 75, 610, 388, 103, "捲起袖口", "拇指先碰到左袖，外套、裡布和袖扣一起往手肘移動"),
    ("17", 76, 117, 760, 360, 142, "轉身走向同事", "轉身的重量從支撐腿轉到跨出的腳"),
    ("18", 10, 48, 605, 360, 142, "從窗邊走過", "看後輩走過鏡頭時的重心起伏"),
    ("19", 29, 73, 448, 360, 144, "會議室招手", "看粉色和黃色衣袖的肘彎，還有兩人轉掌時的拇指"),
    ("20", 32, 70, 533, 392, 114, "離開白板", "看後輩和主角放開手，便條紙從前臂後方落下"),
    ("20", 40, 75, 944, 356, 84, "轉身讓手", "馬尾女生轉身，前輩先收左肘，再轉前臂讓黃袖通過"),
    ("20", 69, 87, 685, 382, 73, "轉身收手", "看主角收回左手，指尖和馬尾之間留出空隙"),
    ("20", 84, 112, 642, 337, 88, "握拳歡呼", "右拳帶頭上舉，左手跟著在胸前握緊，拇指最後才合起來"),
    ("20", 83, 120, 319, 400, 83, "左側擊掌", "短髮女生和後輩對掌時，留意袖根和肘部"),
    ("20", 83, 120, 954, 403, 86, "右側擊掌", "馬尾女生和前輩兩手在最高點相遇"),
]
AFTER = [
    (
        "21",
        98,
        142,
        798,
        380,
        135,
        "跳杯時空著的手",
        "看主角胸前的左手，手腕彎曲時袖口裡還能看見多少空隙",
    ),
    ("22", 8, 58, 509, 371, 138, "趕車", "看落地、屈膝、蹬地與騰空"),
    ("24", 42, 95, 762, 330, 116, "鏡前整理", "看左手離開頭髮時，棉衫袖口如何跟著手腕轉動"),
    ("25", 20, 63, 783, 243, 96, "倒酒", "沿著手指看到袖口，留意手掌翻轉時的手腕"),
    ("25", 92, 116, 945, 170, 92, "轉回酒壺", "看手掌下方白襯衫和手腕間的暗縫怎麼變化"),
    (
        "26",
        1,
        35,
        248,
        440,
        94,
        "後輩等壽星許願",
        "看畫面左側的右手。中指和無名指放低，小指避開筷架",
    ),
    (
        "26",
        1,
        35,
        1037,
        447,
        96,
        "前輩等壽星許願",
        "畫面右側的前輩先放下左手，留意袖口、錶帶和指尖下方的影子",
    ),
    ("26", 35, 79, 664, 370, 123, "許願", "主角在蛋糕前合掌，手肘彎曲時觀察袖根"),
    ("26", 186, 231, 1074, 369, 89, "吹熄蠟燭", "前輩拍手前，手肘要先離開桌沿"),
    ("27", 49, 102, 374, 380, 109, "馬尾女生拍手", "看右臂抬起時，肩線和肘部朝向有沒有跟著變"),
    ("27", 49, 102, 946, 374, 102, "短髮女生拍手", "看粉色袖根和兩側手肘，兩手拍合後各自回彈"),
    ("27", 111, 164, 644, 395, 107, "跟著拍子回應", "看主角拍合時的右肩、手肘和兩個袖口"),
    ("28a", 8, 43, 258, 443, 86, "後輩碰杯", "看左肩的縫線、淺色西裝上緣和領口"),
    ("28a", 8, 43, 1026, 446, 88, "前輩碰杯", "看舉杯時的右袖和領帶，注意肩膀接到頸部的位置"),
    ("28a", 49, 94, 644, 352, 139, "舉杯", "保留酒杯的接觸點，身體從腰部前傾"),
    ("28b", 54, 100, 636, 428, 116, "指向手錶", "看右手食指如何避開左掌，再沿弧線放下"),
    ("28c", 50, 93, 657, 424, 115, "回頭望向窗外", "看目光越過前輩，胸口跟上時肩頭和衣領如何連接"),
    ("29a", 89, 138, 384, 353, 124, "結帳", "留意店長抬手遞出帳單時露出的前臂"),
    ("29a", 97, 147, 899, 355, 117, "站著拍手", "看後輩與兩位女生站立時的肩線、手臂和肘部"),
    ("30b", 10, 62, 632, 365, 138, "雪夜散步", "看鞋底支撐和重心的交換"),
]


def second_view(photo, movie, part, dest, tick, crop):
    """Place the matching print and alternate camera under the local ASS labels."""
    wd = photo.parent
    if not part["lo"] <= tick <= part["hi"] or not (wd / "titles.ass").exists():
        raise ValueError("Missing photograph, caption or selected frame")
    filt = (
        f"[0:v]trim=start_frame={tick-part['lo']}:end_frame={tick-part['lo']+1},setpts=PTS-STARTPTS,"
        f"crop={crop},scale=600:436:flags=lanczos,setsar=1[l];"
        "[1:v]scale=600:436:flags=lanczos,setsar=1[r];"
        "[l]pad=1280:720:32:119:color=0x19191F[x];[x][r]overlay=x=648:y=119:shortest=1,ass=titles.ass[v]"
    )
    run(
        [
            "-threads",
            "1",
            "-i",
            str(movie.resolve()),
            "-i",
            str(photo.resolve()),
            "-filter_complex_threads",
            "1",
            "-filter_complex",
            filt,
            "-map",
            "[v]",
            "-frames:v",
            "1",
            "-threads",
            "1",
            "-q:v",
            "3",
            "-pix_fmt",
            "yuvj444p",
            str(dest.resolve()),
        ],
        cwd=wd,
    )


def clock(frame):
    seconds, ix = divmod(frame, FPS)
    return f"{seconds//60:02d}:{seconds%60:02d}.{ix*4:02d}"


def labels(
    path, k, stamp, title, hint, earlier="前一版", *, later="修正版", ticks=None, caption_y=639
):
    # Libass resolves the TC typeface within the CJK font collection.
    styles = [
        ("Title", 36, "FAFCFF", -1, 7),
        ("Right", 25, "B6CEE4", 0, 9),
        ("Before", 24, "CCDBE9", -1, 7),
        ("After", 24, "69CAFF", -1, 7),
        ("Info", 29, "ECF3FA", 0, 7),
    ]
    text = [
        "[Script Info]",
        "ScriptType: v4.00+",
        "PlayResX: 1280",
        "PlayResY: 720",
        "ScaledBorderAndShadow: yes",
        "YCbCr Matrix: TV.709",
        "",
        "[V4+ Styles]",
        "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,"
        "Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,"
        "Alignment,MarginL,MarginR,MarginV,Encoding",
    ]
    for key, size, tint, weight, align in styles:
        text.append(
            f"Style: {key},Noto Sans CJK TC,{size},&H00{tint},&H00FFFFFF,&H00000000,"
            f"&H00000000,{weight},0,0,0,100,100,0,0,1,0,0,{align},0,0,0,1"
        )
    text += [
        "",
        "[Events]",
        "Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text",
    ]
    for face, x, y, line in [
        ("Title", 32, 12, title),
        ("Right", 1248, 23, f"第 {k} 鏡     {stamp}"),
        ("Before", 32, 66, earlier),
        ("After", 648, 66, later),
        ("Info", 32, caption_y, hint),
    ]:
        if face == "Right" and ticks is not None:
            # Frame-aligned ASS events at 25 fps, with an exclusive end. The
            # comparison clock follows the original shot, not the review reel.
            for i, tick in enumerate(ticks):
                begin, end = "0:" + clock(i), "0:" + clock(i + 1)
                elapsed = clock(BOUNDS[k][0] + tick - 1)
                line = f"第 {k} 鏡　·　第 {tick:03d} 格　　 {elapsed}"
                text.append(f"Dialogue: 0,{begin},{end},{face},,0,0,0,,{{\\pos({x},{y})}}{line}")
            continue
        text.append(f"Dialogue: 0,0:00:00.00,0:01:00.00,{face},,0,0,0,,{{\\pos({x},{y})}}{line}")
    path.write_text("\n".join(text) + "\n", encoding="utf-8")


def crop(x, y, size):
    w, h = 6 * size, 5 * size
    if w > 1280 or h > 720:
        raise ValueError("Frame too small")
    l, t = (max(0, min(m - d, int(v - 0.5 * d))) for m, d, v in [(1280, w, x), (720, h, y)])
    return [w, h, l, t]


def reframe(shot, first, last):
    """One angle contains two different close-ups. Cut on the reverse."""
    if (shot, first, last) == ("19", 29, 73):
        return {"reverse": {"tick": 54, "crop": crop(796, 360, 144)}}
    return {}


def crop_filter(dims, first, second):
    width, height, left, top = dims
    if not second:
        return ":".join(map(str, dims))
    w, h, x, y = second["crop"]
    if (w, h, y) != (width, height, top) or second["tick"] <= first:
        raise ValueError("Match the comparison frame at the office cut")
    index = second["tick"] - first
    return f"{width}:{height}:'if(lt(n,{index}),{left},{x})':{top}"


def card(
    wd, reference, new, row, offset, dest, *, still=False, fitting=False, crf=17, preset="fast"
):
    k, start, last, x, y, size, title, hint = row
    if not 1 <= start <= last <= LENGTH[k]:
        raise ValueError(row)
    if still:
        start = last = (start + last) // 2
    n = last - start + 1
    source = BOUNDS[k][0] + start - 1
    earlier = source
    if fitting:
        if not still or offset != BOUNDS[k][0]:
            raise ValueError("The first fitting and pickup must be from the same chapter")
        earlier -= offset
    labels(
        wd / "card.ass",
        k,
        clock(source),
        title,
        hint,
        "本輪初拍" if fitting else "前一版",
        ticks=None if still else range(start, last + 1),
    )
    dims = crop(x, y, size)
    framing = reframe(k, start, last)
    c = crop_filter(dims, start, framing.get("reverse"))
    filters = []
    for j in (0, 1):
        filters.append(
            f"[{j}:v]trim=end_frame={n},setpts=PTS-STARTPTS,crop={c}:exact=1,"
            f"scale=600:500:flags=lanczos,setsar=1[v{j}]"
        )
    filters.extend(
        [
            "[v0]pad=616:500:0:0:color=0x181921[left]",
            "[left][v1]hstack=inputs=2:shortest=1,pad=1280:720:32:112:color=0x181921,"
            "drawbox=32:104:600:3:color=0x857E79:t=fill,"
            "drawbox=648:104:600:3:color=0xFFBE63:t=fill,ass=card.ass[out]",
        ]
    )
    cmd = [
        "-ss",
        f"{earlier/FPS:.3f}",
        "-i",
        str(reference),
        "-ss",
        f"{(source-offset)/FPS:.3f}",
        "-i",
        str(new),
        "-filter_complex_threads",
        "1",
        "-filter_complex",
        ";".join(filters),
        "-map",
        "[out]",
        # Do not copy the master’s chapter track into a silent review card.
        "-map_chapters",
        "-1",
        "-map_metadata",
        "-1",
        "-frames:v",
        str(n),
        "-an",
    ]
    if still:
        cmd += ["-q:v", "2", "-threads", "1"]
    else:
        cmd += [
            # FrameSync on hstack leaves the last sample without a duration.
            "-r",
            str(FPS),
            "-fps_mode",
            "cfr",
            "-c:v",
            "libx264",
            "-threads",
            "3",
            "-crf",
            str(compression(crf)),
            "-preset",
            preset,
            "-pix_fmt",
            "yuv420p",
            "-level:v",
            "3.1",
            "-g",
            "48",
            "-video_track_timescale",
            "12800",
            *COLOUR,
        ]
    run(cmd + [str(dest)], cwd=wd)
    if not still:
        video_check(dest, n)
    return dict(
        shot=k, who=title, first=start, last=last, source=source, count=n, crop=dims, **framing
    )


def clean_jump(prints, wd, source):
    """Use both pre-lyric takes so fragments of subtitles do not cross the cuffs."""
    old = BASE.parent.parent / "kanpai-quest-3d.mp4"
    if digest(old) != "2131ed7fa24009896c54ebae19ee1738a862517af779b008b2e1a868828356dc":
        raise ValueError("Expected the original uncaptioned Quest master")
    return old, clean_chapter(prints, "21", wd, source)


def clean_chapter(prints, shot, wd, source):
    """Match the exact pre-lyric prints to the batch ledger of the released cut."""
    from sweep_edit import interleave, patch_frames

    latest, manifest, rows = interleave(prints, shot, wd)
    latest = patch_frames(prints, shot, wd, latest, rows, manifest)
    if manifest != source["sources"]:
        raise ValueError((shot, "Prints differ from captioned edition"))
    return latest


def clean_reference(path, shots):
    """Check the last uncaptioned cut and every subsequent picture replacement.

    The Performance master already includes the revised reverse angles in
    shot 27. The later exchanges only affect 23, 28d and 30a.
    """

    def read(name):
        return json.loads(BASE.with_name("kanpai-" + name + ".json").read_bytes())

    previous = read("performance-source")["sha256"]
    if previous != digest(path):
        raise ValueError("Expected the original uncaptioned Performance master")
    for label in (
        "performance-mv",
        "izakaya-mv",
        "grip-mv",
        "cheers-mv-exchange",
        "stride-mv",
        "lift-mv",
    ):
        item = read(label)
        if item["source_sha256"] != previous or item["frames"] != sum(LENGTH.values()):
            raise ValueError(("Broken edit history", label))
        if label != "performance-mv":
            conflict = set(item["replaced"]).intersection(shots)
            if conflict:
                raise ValueError(("Use a newer reference for", sorted(conflict)))
        previous = item["sha256"]
    if previous != SOURCE:
        raise ValueError("Reference does not lead to the approved master")
    return path


def publish(new, output, *, jump_only=False, prints=None, clean_base=None, crf=17, preset="fast"):
    meta = json.loads(new.with_suffix(".json").read_bytes())
    if digest(new) != meta["sha256"] or digest(BASE) != SOURCE:
        raise ValueError("Recheck sources")
    keys = set(meta["retakes"])
    if "21" not in keys:
        raise ValueError("Need the jump")
    if jump_only and (meta.get("takes") != ["21"] or len(keys) != 1):
        raise ValueError("Expected jump excerpt")
    offset = BOUNDS["21"][0] if jump_only else 0
    rows = CAST if jump_only else [r for r in BEFORE + CAST + AFTER if r[0] in keys]
    if clean_base:
        if not prints or jump_only:
            raise ValueError("A clean comparison needs the full movie and its native prints")
        clean_reference(clean_base, keys)
    output.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp)
        parts = []
        cards = []
        jump = clean_jump(prints, wd, meta["retakes"]["21"]) if prints and not clean_base else None
        verified = {}
        for i, row in enumerate(rows):
            if clean_base:
                shot = row[0]
                folder = wd / shot
                if shot not in verified:
                    folder.mkdir()
                    right = clean_chapter(prints, shot, folder, meta["retakes"][shot])
                    verified[shot] = (right, digest(right))
                left, right = clean_base, verified[shot][0]
                start = BOUNDS[shot][0]
            elif row[0] == "21" and jump:
                left, right = jump
                start = BOUNDS["21"][0]
            else:
                left, right = BASE, new
                start = offset
            path = wd / f"part-{i:02d}.mp4"
            cards.append(card(wd, left, right, row, start, path, crf=crf, preset=preset))
            parts.append(f'file {path.name}\nduration {cards[-1]["count"]/FPS:.4f}\n')
            if jump_only:
                card(wd, left, right, row, start, wd / f"cast-{CAST.index(row)}.jpg", still=True)
        (wd / "parts.txt").write_text("".join(parts))
        reel = wd / ("kanpai-sweep-cast.mp4" if jump_only else "kanpai-sweep-compare.mp4")
        run(
            [
                "-f",
                "concat",
                "-i",
                "parts.txt",
                "-c:v",
                "copy",
                "-map",
                "0:v",
                "-video_track_timescale",
                "12800",
                "-movflags",
                "+faststart",
                str(reel),
            ],
            cwd=wd,
        )
        n = sum(r["count"] for r in cards)
        video_check(reel, n)
        want = sum([frame_hashes(p) for p in sorted(wd.glob("part-*.mp4"))], [])
        if frame_hashes(reel) != want:
            raise ValueError("Unexpected frame at a join")
        note(
            reel,
            frames=n,
            dimensions=[1280, 720],
            fps=FPS,
            audio=False,
            crf=crf,
            preset=preset,
            cards=cards,
            sources=[SOURCE, meta["sha256"]],
            jump_before_lyrics=[digest(p) for p in jump] if jump else None,
            all_before_lyrics=(
                {"reference": digest(clean_base), "prints": {k: v[1] for k, v in verified.items()}}
                if clean_base
                else None
            ),
        )
        paths = [reel, reel.with_suffix(".json")]
        if jump_only:
            photo = wd / "kanpai-sweep-cast.jpg"
            run(
                [
                    "-i",
                    "cast-%d.jpg",
                    "-filter_threads",
                    "1",
                    "-vf",
                    "scale=1024:576:flags=area,tile=2x3:padding=3:color=0x45434A",
                    "-frames:v",
                    "1",
                    "-threads",
                    "1",
                    "-q:v",
                    "2",
                    str(photo),
                ],
                cwd=wd,
            )
            paths.append(photo)
        for path in paths:
            with path.open("rb") as src, (output / path.name).open("xb") as dest:
                shutil.copyfileobj(src, dest)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("video", type=Path)
    a.add_argument("out", type=Path)
    a.add_argument("--jump-only", action="store_true")
    a.add_argument(
        "--crf", type=compression, default=17, help="x264 quality of the side-by-side reel"
    )
    a.add_argument("--prints", type=Path, help="Native renders for the pre-lyric jump comparison")
    a.add_argument("--clean-base", type=Path, help="Use pre-lyric images for every chapter")
    a.add_argument(
        "--preset",
        choices=["fast", "medium", "slow", "slower"],
        default="fast",
        help="x264 preset for the comparison reel",
    )
    args = a.parse_args()
    publish(
        args.video.resolve(),
        args.out.resolve(),
        jump_only=args.jump_only,
        crf=args.crf,
        preset=args.preset,
        prints=args.prints,
        clean_base=args.clean_base.resolve() if args.clean_base else None,
    )
