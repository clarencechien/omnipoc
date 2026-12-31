"""Cut comparison stills directly from the approved master and native retakes.

The crops and Chinese labels reuse the review video layout. Still images only
are being enlarged. The 720p movie keeps the full frame from each camera.
"""

import argparse
import json
import shutil
import tempfile
from pathlib import Path

from sweep_compare import BASE, SOURCE, BOUNDS, card, clean_reference, digest, run
from sweep_edit import interleave, patch_frames

FRAMES = {
    "03": [
        (7, 778, 329, 75, "前輩轉身", "看紫色外套的左右袖窿，抬手時前襟留在桌沿後方"),
        (41, 278, 239, 94, "店長和後輩回應", "從兩隻抬高的手往回看，寬袖和西裝袖的彎曲位置不同"),
        (41, 305, 461, 72, "短髮女生先招手", "順著右手掌看到手肘，粉色袖口和肩頭跟著轉動"),
        (55, 965, 456, 74, "馬尾女生接著揮手", "留意左手從袖口伸出來的位置，袖根隨肩膀抬起"),
        (87, 173, 321, 77, "後輩的手腕近景", "看左腕和白色襯衫袖口的交界，外圈是西裝袖內側的陰影"),
    ],
    "11": [
        (28, 638, 527, 92, "主角舉杯", "順著領口往下看，兩邊肩線與上臂怎麼接起來"),
        (
            30,
            456,
            495,
            54,
            "主角右肩的轉折",
            "左圖為本輪初拍。看畫面左側從領口接到袖山時，肩線有沒有突然凸起",
        ),
        (
            31,
            471,
            643,
            58,
            "主角右手的袖口",
            "左圖是本輪初拍。看畫面下緣，從手腕到白襯衫、外套內襯的兩道間距",
        ),
        (59, 144, 159, 53, "吧檯後的店長", "看雙手、寬袖和吧檯上緣，留意前臂伸出袖口的位置"),
        (93, 321, 393, 91, "馬尾女生收手", "舉杯的手肘往回彎，另一手還撐在桌面。看兩邊肩頭的高度"),
        (
            96,
            1122,
            503,
            49,
            "短髮女生的左手肘",
            "左圖為本輪初拍。看粉色外袖上露出的深色三角形，注意袖口的細摺",
        ),
    ],
    "12": [
        (42, 175, 485, 41, "後輩的左肩", "看淺色西裝肩線下的白色三角形。左圖是這次看手錶的初拍"),
        (42, 726, 533, 74, "看手錶", "順著手臂看向錶帶，裡布和袖口要一起退到錶帶後面"),
        (89, 442, 418, 92, "主角指向上方", "從領口沿著肩線往外看，再看高舉的前臂和袖口"),
        (
            89,
            397,
            315,
            39,
            "舉高後的右袖口",
            "左圖是本輪初拍。看手腕兩側，白襯衫與外套之間的空隙縮小",
        ),
        (108, 473, 449, 59, "抬臂後的肩頭和肘彎", "比較袖山和手肘之間的輪廓與腋下布摺"),
    ],
    "13": [
        (57, 480, 478, 68, "主角舉杯", "看手握住把手時，白色襯衫和外套怎麼包住手腕"),
        (86, 436, 424, 45, "杯子送到嘴邊", "白袖口內側的空隙縮小。比較手背上方的暗色三角形"),
        (117, 445, 543, 64, "喝完放下杯子", "手腕角度改變時，白色袖口與深色外套要跟著手一起轉"),
    ],
    "19": [
        (42, 422, 425, 111, "短髮女生招手", "看粉色上衣從肩頭到肘彎，靠袖口的布摺怎麼跟著手腕轉"),
        (55, 679, 399, 103, "馬尾女生回應", "手掌舉高時，留意黃色針織袖的外輪廓和腋下"),
        (
            115,
            664,
            360,
            144,
            "切回五人全景",
            "沿著桌邊看五個人的前臂、袖口和鍵盤，特別留意靠鏡頭的右手",
        ),
    ],
    "24": [
        (49, 693, 296, 48, "棉衫抬手", "手碰到頭髮時，留意白色袖管和內圈之間的空隙"),
        (93, 932, 508, 47, "左手轉向鏡子", "同一角度比較手腕內側和棉衫下緣的距離"),
    ],
    "28a": [
        (
            17,
            213,
            452,
            68,
            "後輩的領口和左肩",
            "左圖是本輪初拍。看襯衫中間的膚色橫帶，和畫面右邊肩頭的白色缺口",
        ),
        (
            17,
            1040,
            522,
            68,
            "前輩的領帶",
            "左圖是本輪初拍。從領結往下看，前傾時皮膚會不會穿過襯衫和領帶",
        ),
        (24, 285, 409, 83, "後輩再次碰杯", "沿著淺色外套的左肩看到手腕，注意腋下和領口的距離"),
        (24, 998, 394, 88, "前輩伸手", "看紫色的右肩、肘彎和前襟，手從杯柄後面伸進來"),
        (87, 821, 375, 61, "前輩收回手肘", "手往回收時，再看一次紫色外套右邊的腋下和白襯衫"),
        (
            113,
            641,
            473,
            133,
            "回到坐姿",
            "看前排兩人的背面和後排三個人的袖口，注意手臂怎麼回到桌邊",
        ),
    ],
    "17": [
        (46, 615, 390, 101, "剛把識別證收好", "注意右手指尖和左手袖口之間還有一段距離"),
        (56, 592, 386, 90, "指腹抓住袖面", "左袖開始移動時，拇指要先靠到深色外布"),
        (61, 601, 388, 90, "往手肘方向拉", "順著拇指看外套的袖口、白色襯衫和手腕"),
        (65, 612, 396, 94, "袖口停在前臂", "看左手腕多露出多少，還有整排袖扣的位置"),
        (74, 530, 365, 100, "鬆手", "手離開以後，看左袖的外布和白色袖口有沒有分開"),
    ],
    "30b": [
        (12, 611, 594, 75, "右腳踩到雪面", "看前腳的鞋跟先接住重量，左腳仍在支撐"),
        (16, 580, 597, 74, "後腳推離地面", "看左鞋跟提起時，足跡有沒有跟著鞋子移動"),
        (
            49,
            609,
            574,
            81,
            "左腳著地",
            "左腳跟先接住重量，前掌還在上方。注意後腳的鞋跟和固定在雪地的腳印",
        ),
        (122, 604, 584, 82, "回到全景", "看前腳與腳印的位置，以及下一步鞋底離開雪面的角度"),
    ],
    "22": [
        (41, 494, 567, 68, "左腳最後一格承重", "左腳還在月台上，右腳往前擺。注意後腳的鞋跟和褲腳"),
        (43, 493, 567, 68, "雙腳離地", "兩腳一起離開地面時，保留向前的速度。看公事包和右膝的位置"),
        (45, 471, 567, 68, "換右腳承重", "右腳落到月台上，後腳繼續提起，鞋尖離開地面"),
        (48, 471, 567, 68, "身體越過右腳", "攝影機跟著人移動。看支撐腿屈膝、後腿向前擺動"),
    ],
    "10": [
        (40, 635, 198, 113, "把蛋糕接過來", "看兩邊袖管從上臂彎向袖口，手掌朝向蛋糕"),
        (
            41,
            1041,
            305,
            67,
            "前輩的外套下襬",
            "左圖為初拍。看酒杯把手後面的衣摺，右前襟沿大腿側面垂下來",
        ),
        (68, 249, 392, 63, "後輩拍手", "左圖為這輪的第一次試拍。靠近腋下有一片皮膚穿出淺色的上衣"),
        (82, 1070, 466, 86, "前輩靠近桌沿", "看深色外套在桌沿前後的輪廓，注意手肘抬起時的衣襬"),
        (115, 479, 292, 79, "主角舉手", "注意肩膀帶動上臂時，肘窩、白襯衫袖口和手腕是否連成一體"),
        (
            186,
            1047,
            396,
            87,
            "前輩合掌",
            "左圖為初拍。留意外套正面遮住的前臂，以及左腋下露出的白襯衫",
        ),
    ],
    "20": [
        (
            90,
            345,
            371,
            53,
            "後輩舉起右手",
            "左圖初拍時白袖口和白板很接近。右圖看冷色板面前的袖口和手腕",
        ),
        (
            98,
            304,
            396,
            58,
            "短髮女生的左肩",
            "左圖為初拍。看轉身落腳後，肩膀和手肘在畫面上相隔多遠",
        ),
        (99, 642, 351, 83, "中間的主角", "雙臂往上帶，留意肩頭、腋下和舉過頭頂的雙手"),
        (99, 334, 392, 84, "短髮女生與後輩", "左邊兩人在第 98 至 100 格拍合，看兩人的手和肩膀"),
        (105, 956, 399, 84, "馬尾女生與前輩", "右邊兩人晚一拍，第 105、106 格掌心最靠近"),
        (106, 990, 410, 55, "前輩的右手肘", "左圖為初拍。留意手腕和臉的間距，右邊看紫色西裝的袖根"),
    ],
    "16": [
        (41, 742, 290, 116, "抓穩吊環", "左手握在同一處，看鎖骨帶動肩頭和上臂"),
        (98, 741, 290, 116, "視線轉向窗外", "舉著的左臂繼續承重，看肩頭和手肘有沒有折成急角"),
    ],
    "02": [
        (111, 625, 469, 98, "開始抬臂", "留意肩頭接到袖根的位置，以及肘彎內側的深摺"),
        (126, 498, 409, 111, "手碰到暖簾", "沿著後領、右肩、上臂一路看到袖口"),
        (137, 605, 330, 103, "穿過門口", "手鬆開以後，看肘窩和腋下的形狀"),
    ],
}


def make(prints, dest, shot, *, clean_base=None):
    if digest(BASE) != SOURCE or dest.exists():
        raise ValueError("Check reference and write to a fresh file")
    reference = BASE if clean_base is None else clean_reference(clean_base, [shot])
    if shot in {"11", "12", "13", "19", "22", "28a"} and clean_base is None:
        raise ValueError("Use --clean-base to keep the lyrics clear of the comparison")
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp)
        clip, parts, rows = interleave(prints, shot, wd)
        first = clip
        clip = patch_frames(prints, shot, wd, first, rows, parts)
        entries = []
        for index, (frame, x, y, size, title, hint) in enumerate(FRAMES[shot]):
            row = (shot, frame, frame, x, y, size, f"{title}　·　第 {frame} 格", hint)
            fitting = (
                shot in ("17", "24")
                or (shot == "11" and frame in (30, 31, 96))
                or (shot == "12" and title in ("後輩的左肩", "舉高後的右袖口"))
                or (shot == "28a" and frame == 17)
                or (shot == "10" and frame in (41, 68, 186))
                or (shot == "20" and frame in (90, 98, 106))
            )
            if fitting and not any(
                src.get("pickup") and src["lo"] <= frame <= src["hi"] for src in parts
            ):
                raise ValueError(
                    "Missing replacement material or pose for the requested comparison"
                )
            item = card(
                wd,
                first if fitting else reference,
                clip,
                row,
                BOUNDS[shot][0],
                wd / f"{index}.png",
                still=True,
                fitting=fitting,
            )
            item["source_pair"] = (
                "first print and pickup"
                if fitting
                else (
                    "previous master and print"
                    if clean_base is None
                    else "previous clean picture and print"
                )
            )
            entries.append(item)
        image = wd / dest.name
        run(
            [
                "-i",
                "%d.png",
                "-filter_threads",
                "1",
                "-vf",
                f"tile=1x{len(entries)}:padding=3:color=0x45434A",
                "-frames:v",
                "1",
                "-threads",
                "1",
                "-q:v",
                "1",
                "-pix_fmt",
                "yuvj444p",
                str(image),
            ],
            cwd=wd,
        )
        with image.open("rb") as src, dest.open("xb") as output:
            shutil.copyfileobj(src, output)
        return dict(
            shot=shot, sha256=digest(dest), earlier=digest(reference), clips=parts, stills=entries
        )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("prints", type=Path)
    ap.add_argument("destination", type=Path)
    ap.add_argument("shot", choices=FRAMES)
    ap.add_argument("--clean-base", type=Path, help="Verified Performance picture before lyrics")
    opts = ap.parse_args()
    result = make(
        opts.prints.resolve(), opts.destination.resolve(), opts.shot, clean_base=opts.clean_base
    )
    print(json.dumps(result, ensure_ascii=False))
