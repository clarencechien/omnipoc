"""Make an offline 3-D viewer of the 128 retargeted hand tracks and six rigs."""

import argparse
import base64
import html
import json
from pathlib import Path

import numpy as np
from fingers import fit, CHART, FPS
from sources import verify

ROOT = Path(__file__).parent.resolve()
NAMES = dict(
    Bob="短髮同事", Pony="馬尾同事", Lead="主角", Junior="後輩", Senior="前輩", Host="店長"
)
CATEGORIES = dict(
    Presence="細微動作",
    Signals="打招呼",
    Dexterity="指節練習",
    Touch="觸控",
    Grips="握持",
    Manipulation="操作",
    Climbing="攀爬",
    Exchange="雙人合作",
)
LABELS = """
放鬆 伸展 卸力 打冷顫 受驚縮手 猶豫 搓指尖 握拳
指向 停下 招手過來 揮手 比二 比好 豎拇指 放慢
拇指對指 波浪 依次握攏 倒數 引號 逐節彎曲 張指再收 彈指
輕點 連點 按住 斜滑 雙指放大 雙指縮小 敲桌 拇指滑動
握欄杆 緊握把手 勾環 握繩 捧球 捏珠 拿卡片 提箱
轉旋鈕 轉硬幣 調整握筆 送繩 接球 拋球 扶煞車柄 轉把手
抓住岩點 懸吊承重 外指滑脫 重新抓穩 放開岩點 扣住窄邊 抓斜面 捏小岩點
遞環 接環 一起抬桿 協助抬桿 換手握繩 接手握繩 扶穩管身 轉開蓋子
""".split()


def hand_size(name, side):
    rays = np.zeros((1, 5, 3, 3))
    rays[..., 1] = -1
    points = fit(name, side, rays).p * 1000
    lengths = np.linalg.norm(np.diff(points, axis=1), axis=2)
    return dict(origin=points[:, 0].round(6).tolist(), mm=lengths.round(6).tolist())


def pack(cache, study):
    hand = verify(cache, only=["handcraft"])["handcraft"]
    folder = study / "hands"
    report = json.loads((folder / "catalog.json").read_bytes())
    catalog = json.loads((hand / "library/catalog.json").read_bytes())["takes"]
    captions = json.loads((ROOT / "events.json").read_bytes())
    if set(captions) != {e["label"] for row in catalog for e in row["events"]}:
        raise ValueError("Check event names")
    if (report["fps"], report["actions"], len(catalog)) != (FPS, 64, 64):
        raise ValueError("Rebuild the hand cache")
    if set(CHART) != set(NAMES) or list(report["clips"]) != [c["id"] for c in catalog]:
        raise ValueError("Unexpected actor or action")
    rigs = {
        key: dict(title=NAMES[key], l=hand_size(key, "l"), r=hand_size(key, "r")) for key in CHART
    }
    clips = []
    worst = 0.0
    for item, label in zip(catalog, LABELS, strict=True):
        name = item["id"]
        meta = report["clips"][name]
        row = dict(
            key=name,
            label=label,
            group=CATEGORIES[item["group"]],
            prop=item["prop"] is not None,
            n=meta["frames"],
            beats=[[t, captions[name], name] for t, name in meta["events"]],
        )
        with np.load(folder / (name + ".npz"), allow_pickle=False) as bank:
            for side in ("l", "r"):
                directions = bank[side].astype(float)
                if directions.shape != (row["n"], 5, 3, 3) or not np.isfinite(directions).all():
                    raise ValueError(f"Bad action: {name}")
                q = np.rint(directions * 32767.0).astype("<i2")
                row[side] = base64.b64encode(q.tobytes()).decode("ascii")
                decoded = q.astype(float)
                decoded /= np.linalg.norm(decoded, axis=3, keepdims=True)
                for rig in rigs.values():
                    delta = (directions - decoded) * np.asarray(rig[side]["mm"])[None, :, :, None]
                    worst = max(worst, float(np.linalg.norm(delta.cumsum(2), axis=3).max()))
        clips.append(row)
    if not worst < 0.01 or sum(c["n"] for c in clips) != 4814:
        raise ValueError("Motion error or missing sample")
    print(f"{len(clips)} actions, 6 actors, 2 hands, worst quantization shift {worst:.6f} mm")
    return (
        dict(rigs=rigs, clips=clips, fps=FPS),
        (hand / "LICENSE").read_text() + "\n" + (hand / "NOTICE").read_text(),
    )


def render(cache, study, dest):
    if dest.suffix != ".html":
        raise ValueError("Expected HTML output")
    data, notice = pack(cache, study)
    source = (ROOT / "handbook.template").read_text()
    payload = json.dumps(data, separators=(",", ":"), ensure_ascii=False).replace("<", r"\u003c")
    if source.count("@@BANK@@") != 1 or source.count("@@LICENSE@@") != 1:
        raise ValueError("Invalid template")
    dest.write_text(
        source.replace("@@BANK@@", payload).replace("@@LICENSE@@", html.escape(notice))
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cache", type=Path)
    p.add_argument("study", type=Path)
    p.add_argument("dest", type=Path)
    args = p.parse_args()
    render(args.cache, args.study, args.dest)
