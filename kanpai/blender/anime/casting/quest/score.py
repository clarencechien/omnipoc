"""Lock every render and edit to the 25 Hz master, not the older greybox."""
from pathlib import Path
from math import floor
import json

HERE = Path(__file__).resolve().parent
MV = HERE.parents[3] / "results" / "gpt-image" / "mv"
FPS, TOTAL = 25, 4940
CASTING = {"11": (1422, 1538), "19": (2469, 2585), "28d": (4271, 4417), "30b": (4707, 4852)}
NAMES = """黃昏橫丁 推開暖簾 預留的座位 關機後的夜景 生啤入杯 文件堆裡的新人 任務卡 深夜的空杯
團扇點餐 生日驚喜 五人碰杯 再來一杯 喝一口 雪落橫丁 健檢報告 早班電車 摘下識別證 窗邊手沖
長桌會議 便利貼牆 跳起來乾杯 末班車 年輕時的河堤 第一根白髮 金繼酒杯 閉眼許願 燭熄後的掌聲
碰杯前一刻 看錶 望向窗外 六人合照 結帳 雪夜店門 走出居酒屋 一個人的歸途 最後的橫丁""".split()
IDS = [f"{i:02}" for i in range(1,28)] + '28a 28b 28c 28d 29a 29b 30a 30b 30c'.split()


def timeline():
    cuts = {}
    for line in (MV / 'camera.txt').read_text().splitlines():
        key, start, *_ = line.split()
        cuts.setdefault(key, floor(float(start)*FPS+.5))
    assert list(cuts)==IDS and len(IDS)==len(NAMES)==36
    table = dict(zip(cuts,zip(cuts.values(),list(cuts.values())[1:]+[TOTAL])))
    assert all(table[k]==v for k,v in CASTING.items())
    assert all(b>a for a,b in table.values()) and sum(b-a for a,b in table.values())==TOTAL
    return table

BOUNDS = timeline()
LENGTH = {k:b-a for k,(a,b) in BOUNDS.items()}
if __name__=="__main__":
    for k,title in zip(IDS,NAMES):
        print(k,title,*BOUNDS[k],LENGTH[k])
