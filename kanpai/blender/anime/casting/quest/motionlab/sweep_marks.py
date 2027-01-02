"""Step from the old fitting notes to the exact 25 fps movie time.

Keep the joint clock out of the landing markers. The measurements here
come from the evaluated shoes at the actual edit times.
"""

from pathlib import Path
import json
import math

from sweep_peaks import NAMES, SIDES
from score import LENGTH

WALKS = {"02", "06", "17", "18", "22", "30b"}
REGIONS = {"heel": "鞋跟", "middle": "中段", "forefoot": "前掌"}
PHASES = {"landing": "落地", "release": "最後承重"}
# Include exits and cuts after the action that first called attention to the joint.
EXTRA = {
    "03": [
        (1, "後輩袖子後方的杯子"),
        (19, "右手經過杯把"),
        (38, "馬尾女生放下右手"),
        (51, "短髮女生裙旁的左手"),
    ],
    "07": [(55, "放開紙邊前"), (56, "任務卡換手")],
    "09": [(35, "前輩用右手回應團扇"), (82, "前輩左手靠桌")],
    "10": [
        (8, "蛋糕左側的手指"),
        (19, "前輩轉動右腕"),
        (45, "後輩第一次合掌"),
        (53, "前輩第一次合掌"),
        (54, "草莓旁露出的右手小指"),
    ],
    "12": [(54, "後輩轉左手，留意袖根"), (90, "前輩回應抬手")],
    "13": [(66, "後輩左臂和主角右袖"), (111, "前輩的右肩")],
    "15": [(30, "醫師捏住報告")],
    "17": [(30, "看向同事"), (41, "證件在畫面下方"), (42, "收證件後眨眼")],
    "19": [(97, "回到桌前的肘彎"), (116, "最後一格的袖口")],
    "20": [
        (8, "前輩的手指靠近白板"),
        (38, "便條紙從手臂後方落下"),
        (44, "後輩放開便條紙"),
        (78, "主角轉身，收手避開馬尾"),
    ],
    "21": [(26, "準備舉杯"), (72, "前輩的空手"), (77, "落地後的肩線")],
    "26": [
        (21, "前輩左手落桌"),
        (27, "後輩右手避開筷架"),
        (83, "中指、無名指靠桌，食指輕抬"),
        (132, "後輩準備抬手"),
        (141, "前輩準備抬手"),
        (170, "後輩的手離開桌面"),
        (177, "前輩的手離開桌面"),
    ],
    "27": [(95, "後輩左袖內側"), (216, "再次拍手時的左臂")],
    "28b": [
        (1, "前輩右臂和主角左袖"),
        (12, "後輩左袖和主角右袖"),
        (56, "兩手錯開"),
        (62, "後輩翻左掌"),
        (81, "收手時的間距"),
        (86, "主角收腕，前輩抬右手"),
    ],
    "28c": [(75, "窗邊兩人的肩線")],
}


def read():
    return json.loads(Path(__file__).with_name("kanpai-sweep-feet.json").read_bytes())["updated"]


def steps(shot, article):
    if shot not in WALKS:
        return []
    who = "Junior" if shot == "18" else "Lead"
    if set(article["actors"]) != {who}:
        raise ValueError(("Wrong walker", shot))
    actor = article["actors"][who]
    if actor["frames"] != LENGTH[shot] or set(actor["sides"]) != set(SIDES):
        raise ValueError("Match the edit length and both shoes")
    events = []
    for tag, label in SIDES.items():
        transitions = actor["sides"][tag]["roll"]["transitions"]
        if not transitions:
            raise ValueError("Missing a leg")
        last = 0
        phase = None
        for row in transitions:
            n = row["frame"]
            if type(n) != int or not last < n < LENGTH[shot] or n == 1 or phase == row["phase"]:
                raise ValueError(("Contact sequence", shot, tag, n))
            last = n
            phase = row["phase"]
            heel, front, low = [row[k] for k in ("heel_mm", "forefoot_mm", "minimum_mm")]
            if (
                not all(math.isfinite(v) for v in [heel, front, low])
                or not 0 <= low < 2.001
                or low > min(heel, front)
            ):
                raise ValueError(("Shoe margin", shot, tag, n))
            title = f"{NAMES[who]}{label}腳{PHASES[phase]}"
            note = (
                f"鞋跟 {heel:.2f} 毫米，前掌 {front:.2f} 毫米。最低處在{REGIONS[row['support']]}。"
            )
            events.append(dict(tick=n, name=title, sole=note))
    return events


def positions(k, points, feet):
    from sweep_proof import FRAMES

    items = [(r[0], r[4]) for r in FRAMES.get(k, ())]
    if not items:
        items = [(row["tick"], row["title"]) for row in points]
    items.extend(EXTRA.get(k, []))
    unique = {}
    for n, title in items:
        if not (type(n) == int and 1 <= n <= LENGTH[k] and title):
            raise ValueError(("Pose outside picture", k, n, title))
        unique.setdefault(n, []).append(title)
    selected = [dict(tick=n, name="、".join(titles)) for n, titles in unique.items()]
    if k in WALKS:
        selected.extend(steps(k, feet[k]))
    return sorted(selected, key=lambda item: item["tick"])
