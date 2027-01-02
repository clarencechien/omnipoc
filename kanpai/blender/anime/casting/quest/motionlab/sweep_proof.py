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
from score import LENGTH

FRAMES = {
    "15": [
        (1, 269, 417, 64, "醫師的右肩", "淺藍襯衫從白袍領口露出，順著肩線往下看袖窿"),
        (24, 467, 383, 95, "把報告往前送", "左手拿紙張，往上看白袍袖山會不會被襯衫頂開"),
        (55, 561, 392, 108, "食指還在指", "看主角右手從握指到張開的過渡，留意拇指到中指之間的空隙"),
        (64, 562, 401, 110, "聽懂了", "保留腕骨位置，讓前臂轉出掌心，再比較指尖和眼鏡的輪廓"),
        (74, 500, 471, 89, "再解釋一次", "醫師空著的右手接著說明，四指彎曲的時間稍微錯開"),
        (
            116,
            345,
            345,
            66,
            "笑著收尾",
            "看下巴和領口之間的藍點。機位移到側面後，再看聽診器怎麼落在肩上",
        ),
    ],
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
        (
            29,
            519,
            430,
            51,
            "短髮女生抬手",
            "沿著食指往手腕看，拇指從手掌側邊伸出來，袖口還留有空間",
        ),
        (42, 422, 425, 111, "短髮女生招手", "看粉色上衣從肩頭到肘彎，布摺如何跟著袖口轉"),
        (46, 530, 371, 73, "手掌轉向燈籠", "手掌轉到最側面，注意拇指、前臂的厚度和肘彎的摺痕"),
        (55, 679, 399, 103, "馬尾女生回應", "手掌舉高時，留意黃色針織袖的外輪廓和腋下"),
        (68, 941, 373, 70, "五指張開", "看掌邊的拇指，以及手腕到針織袖口的弧線"),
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
    "28b": [
        (
            54,
            655,
            508,
            92,
            "從錶面切回三人",
            "主角右手從左掌下方抬起。看手腕、袖口和食指的相對位置",
        ),
        (
            66,
            667,
            464,
            63,
            "兩手的輪廓",
            "左圖兩手相隔數公分，從鏡頭看卻疊在一起。右圖把手勢移到歌詞上方",
        ),
        (69, 659, 474, 92, "示意時間", "從食指根部順著指尖看，留意錶面位置和右肘的高度"),
        (84, 651, 579, 93, "手掌分開", "留意食指收回來的路線和袖口的方向"),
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
    "21": [
        (
            56,
            430,
            270,
            94,
            "後輩跳起來舉杯",
            "左圖為這輪第一次修肩後。順著淺色西裝的右臂看握杯的手，再看另一側袖口",
        ),
        (56, 880, 310, 107, "前輩跟上", "看前輩舉杯的左腕，錶帶露出來以後袖口停在哪裡"),
        (124, 215, 496, 73, "後輩空著的手", "先看後輩半握的四指，再看袖口靠近手心的暗邊和兩顆袖扣"),
        (
            124,
            850,
            540,
            84,
            "主角空著的手",
            "主角把掌心轉開，食指比小指早伸直。比較袖口和後輩的手勢",
        ),
        (
            172,
            244,
            492,
            65,
            "短髮女生第二次抬手",
            "舊版肘部擋住肩頭，新版機位較高。從粉色袖根看到手肘的弧線",
        ),
        (
            172,
            1006,
            510,
            65,
            "馬尾女生第二次抬手",
            "從肩膀看到手肘和袖口。這兩格來自前版和新版全景，機位也有調整",
        ),
    ],
    "26": [
        (
            24,
            198,
            485,
            83,
            "後輩等著壽星許願",
            "左圖為初拍。看靠畫面左邊的手腕轉向桌面，手指略微收攏",
        ),
        (24, 1070, 473, 87, "前輩放鬆手臂", "左圖為初拍。留意紫色西裝兩側的袖口，還有靠近杯子的手"),
        (67, 273, 485, 88, "等候中的雙手", "畫面左邊的手比較低，另一隻手稍微轉向蛋糕"),
        (203, 151, 429, 96, "後輩先拍手", "看前臂進入白袖口的位置，還有右肩抬起多少"),
        (207, 1134, 439, 96, "前輩晚四格跟上", "手肘離開桌邊以後，留意兩邊袖口怎麼接到手掌"),
    ],
    "27": [
        (22, 802, 349, 78, "前輩的肩膀和手肘", "看兩邊的袖根，還有襯衫、外套與手腕的位置"),
        (41, 279, 466, 61, "切到桌對面", "黃袖上的黑影是前景指尖，修正攝影機可見性後再看手肘"),
        (82, 285, 468, 107, "反打看馬尾女生", "看袖口和肘尖轉動的方向，手臂和腰間留多少空隙"),
        (82, 991, 462, 102, "反打看短髮女生", "順著肩頭往粉色蓬袖裡看，再比較兩邊的手肘"),
        (146, 653, 467, 91, "主角回應大家", "留意袖口黑邊的寬度，還有手掌拍合時的角度"),
    ],
    "29a": [
        (13, 652, 416, 113, "店長遞出帳單", "看店長的左肩怎麼帶動短袖，拇指仍要夾住帳單"),
        (76, 857, 353, 99, "主角讀帳單", "沿深色外套看往下垂的兩隻手，後輩先抬手"),
        (89, 984, 361, 62, "短髮女生第一拍", "看雙手在胸前合攏，肩膀和袖根留在原本的位置"),
        (99, 741, 362, 100, "主角指向自己", "比較手指方向和手肘與身體之間的空隙"),
        (114, 1036, 351, 127, "站著拍手", "比較後輩、短髮女生、馬尾女生的肩線和手肘"),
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


def lineup(shot, clean_base, rows):
    """Require six current closeups of the same pose used in the viewer."""
    from sweep_compare import CAST
    from sweep_gesture import REVISION

    if shot != "21" or clean_base is None:
        raise ValueError("Use --six with 21 and --clean-base")
    moment = 56
    if len(rows) != LENGTH[shot] or rows[moment - 1]["index"] != moment:
        raise ValueError("Incomplete 21 print")
    cfg = rows[moment - 1].get("config", {})
    if (
        cfg.get("free_hand") != REVISION
        or cfg.get("lantern_load") is not True
        or cfg.get("raised_pad") is not True
    ):
        raise ValueError("Need the revised airborne toast")
    plates = [
        (moment, x, y, size, title, hint)
        for k, lo, hi, x, y, size, title, hint in CAST
        if k == shot and lo <= moment <= hi
    ]
    if len(plates) != 6 or len({p[-2] for p in plates}) != 6:
        raise ValueError("Compare the same six performers in the airborne toast")
    return plates


def jpeg_scale(value, six=False):
    """Only the final inspection sheet is lossy. Never subsample the source crops."""
    if value is None:
        return 2 if six else 1
    if type(value) is not int or not 1 <= value <= 31:
        raise ValueError("JPEG qscale must be an integer between 1 and 31")
    return value


PAPER = {
    "07": [
        (
            51,
            588,
            444,
            83,
            "任務卡交給燈籠",
            "看中指末節。左圖指尖被紙截斷，右圖食指和中指在卡片前側",
        ),
        (56, 805, 165, 51, "夾穩才放手", "注意右上角的金屬接頭，兩個深色夾尖從紙邊兩側靠攏"),
        (63, 537, 437, 105, "鬆開手指", "看整張紙離開手掌的方向，再沿著無名指看回手腕"),
    ],
    "17": [
        (
            24,
            754,
            437,
            92,
            "同一隻手換拿識別證",
            "卡片更厚。看中指和無名指的輪廓，留意食指和證件上的金屬夾",
        ),
        (
            39,
            638,
            367,
            142,
            "準備捲袖",
            "左圖原來的識別證在畫面內縮扁，右圖保留卡片大小，鏡頭轉到表情",
        ),
        (56, 592, 386, 90, "手指接著抓左袖", "看伸過來的拇指和左腕接觸，抓住以後袖子才跟著動"),
    ],
}


def cards(prints, dest, clean_base, scale):
    """Check the physical handoff and its continuity into the sleeve roll."""
    from sweep_stationery import require_settings

    if not clean_base:
        raise ValueError("Compare both props to the clean performance")
    reference = clean_reference(clean_base, list(PAPER))
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp)
        entries = []
        clips = {}
        for shot, views in PAPER.items():
            folder = wd / shot
            folder.mkdir()
            source, parts, rows = interleave(prints, shot, folder)
            clip = patch_frames(prints, shot, folder, source, rows, parts)
            require_settings(shot, [r["config"] for r in rows])
            clips[shot] = parts
            for tick, x, y, size, title, hint in views:
                row = (shot, tick, tick, x, y, size, f"{title}　·　第 {tick} 格", hint)
                item = card(
                    folder,
                    reference,
                    clip,
                    row,
                    BOUNDS[shot][0],
                    wd / f"{len(entries)}.png",
                    still=True,
                )
                item["source_pair"] = "previous clean picture and print"
                entries.append(item)
        tiled(wd, dest, scale, False, len(entries))
        return dict(
            shot="cards",
            sha256=digest(dest),
            earlier=digest(reference),
            clips=clips,
            stills=entries,
            jpeg_q=scale,
        )


SUPPORTED = [
    (21, 1130, 548, 64, "前輩的左手落桌", "手腕放低時，留意錶帶和袖口之間的距離"),
    (27, 190, 563, 56, "後輩的右手避開筷架", "看小指和筷架之間的空隙，還有中指下方的影子"),
    (47, 167, 575, 55, "等候時輕抬食指", "食指可以動，中指和無名指仍留在桌面附近"),
    (83, 1168, 555, 59, "前輩等壽星許願", "右圖的手靠近蛋糕，指尖放下來後，看看袖子裡的前臂厚度"),
]


REPLIES = {
    "09": [
        (35, 852, 534, 74, "前輩先回應團扇", "看靠主角的右腕，留意手心轉向及小指的位置"),
        (82, 1080, 609, 64, "另一隻手撐在桌上", "留意錶帶、白袖和小指下的陰影"),
    ],
    "28b": [
        (62, 320, 545, 64, "後輩先翻左掌", "放大看袖口裡的手腕，留意指尖和杯把的距離"),
        (66, 103, 627, 54, "後輩的右手", "中指和無名指留在桌面，其他手指仍能動"),
        (86, 922, 524, 68, "前輩晚一拍回應", "後輩已經把手放低。前輩的右手現在才轉向主角"),
        (66, 1181, 623, 53, "前輩另一側的支點", "比較左手和桌沿的位置。杯子留在原處，手指已經落下"),
    ],
}


SPACES = {
    "10": [
        (8, 310, 203, 98, "接蛋糕", "後輩的左掌微轉，留意指尖、腕邊的白袖口和旁邊的酒杯"),
        (152, 359, 381, 79, "揮手落下", "主角的深色袖口要從後輩的淺色袖子旁邊經過"),
        (186, 1026, 395, 105, "前輩合掌", "看前輩左肩外側和桌邊，合掌的拍點不變"),
    ],
    "20": [
        (6, 935, 402, 76, "取下便條", "前輩手還在白板前，左肘先收進來"),
        (63, 950, 379, 72, "兩人轉身", "看馬尾女生右手和前輩左手交錯的位置"),
        (105, 960, 370, 94, "右側擊掌", "再看另一隻手，兩人要在原來的時間碰到手掌"),
    ],
}


def support_sheet(prints, dest, scale, *, reply=False, spacing=False):
    """Compare the same native frame before and after seating the hands."""
    import sweep_listener, sweep_waiting

    if spacing:
        import sweep_spacing

        cues = SPACES
        field = "spacing"
        versions = (None, "separated")
    elif reply:
        cues = REPLIES
        field = "listeners"
        versions = (None, sweep_listener.REVISION)
    else:
        cues = {"26": SUPPORTED}
        field = "waiting"
        versions = ("cake anticipation v2", sweep_waiting.REVISION)

    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp)
        clips = {}
        entries = []
        for shot, views in cues.items():
            sources = []
            clips[shot] = {}
            for path, revision in zip((prints, prints / "pickups"), versions):
                folder = wd / f"{shot}-{len(sources)}"
                folder.mkdir()
                movie, parts, rows = interleave(path, shot, folder)
                if spacing and revision:
                    if shot == "10":
                        import sweep_platter

                        sweep_platter.ticks(rows)
                    if shot == "20":
                        import sweep_notices

                        import sweep_rally

                        turn = [r["config"] for r in rows]
                        sweep_notices.require(shot, turn)
                        sweep_rally.require(turn)
                target = sweep_spacing.settings(shot) if spacing and revision else revision
                if not rows or any(r["config"].get(field) != target for r in rows):
                    raise ValueError(("Expected the two poses in order", shot, revision))
                clips[shot][revision or "first"] = parts
                sources.append(movie)
            for tick, x, y, size, title, hint in views:
                row = (shot, tick, tick, x, y, size, f"{title}　·　第 {tick} 格", hint)
                entry = card(
                    wd,
                    *sources,
                    row,
                    BOUNDS[shot][0],
                    wd / f"{len(entries)}.png",
                    still=True,
                    fitting=True,
                )
                entry["source_pair"] = (
                    "adjacent and separated" if spacing else "suspended and supported"
                )
                entries.append(entry)
        tiled(wd, dest, scale, False, len(entries))
        return dict(
            shot="space" if spacing else "reply" if reply else "26",
            sha256=digest(dest),
            clips=clips if reply or spacing else clips["26"],
            stills=entries,
            jpeg_q=scale,
        )


def tiled(wd, dest, scale, six, count):
    image = wd / dest.name
    run(
        [
            "-i",
            "%d.png",
            "-filter_threads",
            "1",
            "-vf",
            (
                "tile=2x3:padding=3:color=0x45434A"
                if six
                else f"tile=1x{count}:padding=3:color=0x45434A"
            ),
            "-frames:v",
            "1",
            "-threads",
            "1",
            "-q:v",
            str(scale),
            "-pix_fmt",
            "yuvj444p",
            str(image),
        ],
        cwd=wd,
    )
    with image.open("rb") as src, dest.open("xb") as output:
        shutil.copyfileobj(src, output)


def make(prints, dest, shot, *, clean_base=None, six=False, jpeg_q=None):
    scale = jpeg_scale(jpeg_q, six)
    if digest(BASE) != SOURCE or dest.exists():
        raise ValueError("Check reference and write to a fresh file")
    if shot in ("rest", "reply", "space"):
        if six or clean_base is not None:
            raise ValueError("Use uncropped takes before and after seating the hands")
        return support_sheet(prints, dest, scale, reply=shot == "reply", spacing=shot == "space")
    if shot == "cards":
        if six:
            raise ValueError("Use --six with 21")
        return cards(prints, dest, clean_base, scale)
    reference = BASE if clean_base is None else clean_reference(clean_base, [shot])
    if (
        shot in {"11", "12", "13", "15", "19", "22", "27", "28a", "28b", "29a"}
        and clean_base is None
    ):
        raise ValueError("Use --clean-base to keep the lyrics clear of the comparison")
    with tempfile.TemporaryDirectory() as tmp:
        wd = Path(tmp)
        clip, parts, rows = interleave(prints, shot, wd)
        first = clip
        clip = patch_frames(prints, shot, wd, first, rows, parts)
        entries = []
        views = lineup(shot, clean_base, rows) if six else FRAMES[shot]
        for index, (frame, x, y, size, title, hint) in enumerate(views):
            row = (shot, frame, frame, x, y, size, f"{title}　·　第 {frame} 格", hint)
            fitting = not six and (
                shot in ("17", "24", "26", "28b")
                or (shot == "21" and frame in (56, 124))
                or (shot == "11" and frame in (30, 31, 96))
                or (shot == "12" and title in ("後輩的左肩", "舉高後的右袖口"))
                or (shot == "28a" and frame == 17)
                or (shot == "10" and frame in (41, 68, 186))
                or (shot == "19" and frame in (29, 46, 68))
                or (shot == "20" and frame in (90, 98, 106))
                or (shot == "27" and frame == 41)
            )
            if (fitting or six) and not any(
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
        tiled(wd, dest, scale, six, len(entries))
        return dict(
            shot=shot,
            sha256=digest(dest),
            earlier=digest(reference),
            clips=parts,
            stills=entries,
            jpeg_q=scale,
        )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("prints", type=Path)
    ap.add_argument("destination", type=Path)
    ap.add_argument("shot", choices=[*FRAMES, "cards", "rest", "reply", "space"])
    ap.add_argument("--clean-base", type=Path, help="Verified Performance picture before lyrics")
    ap.add_argument(
        "--six", action="store_true", help="Shot 21, six crops at frame 56 with --clean-base"
    )
    ap.add_argument(
        "--jpeg-q", type=int, help="Final contact sheet MJPEG qscale (1 to 31, lower is finer)"
    )
    opts = ap.parse_args()
    result = make(
        opts.prints.resolve(),
        opts.destination.resolve(),
        opts.shot,
        clean_base=opts.clean_base,
        six=opts.six,
        jpeg_q=opts.jpeg_q,
    )
    print(json.dumps(result, ensure_ascii=False))
