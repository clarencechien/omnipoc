"""Create a small offline Blender builder with baked standing hair guides."""

import argparse
from pathlib import Path
import hashlib
import zipfile

D = Path(__file__).resolve().parents[1]
MODULES = """
actor armscye blocks bones contact cuts deform drape eyewear face groom3 izakaya
joints lasts needle performer shapes sizing studio suitroom tailor trousers wisp
study/scene study/duet study/five study/stage_five
""".split()
NOTES = """乾杯クエスト｜暖簾下的笑聲

這份離線包用 Blender 4.3.2 產生一份可編輯的五秒動畫。無需外部 Python 環境、網路、編譯器、Modal 帳號或 GPU。原曲另外收在有聲影片。

解壓縮，進入 kanpai-five 資料夾。從終端機執行下列命令。若系統找不到 blender，改用 Blender 執行檔的完整路徑。請指定一個新的 .blend 輸出檔名。

blender -b --factory-startup --python-exit-code 1 -P study/stage_five.py -- Kanpai.blend --check

完成後，在 Blender 打開 Kanpai.blend。第 1 到 40 格是全身，第 41 到 125 格是近景。時間軸上有兩人的笑容和動作標記。空白鍵播放，方向鍵逐格看。模型精細，若播放卡頓，先看時間軸標記的姿勢。
在大綱視圖搜尋 Expression Bob 或 Expression Pony，物件的自訂屬性可以改視線、眼瞼與笑意。選 Skeleton | Bob 或 Skeleton | Pony，在姿勢模式開啟覆疊顯示後可以看到關節。
燈光、骨架、表情和髮束運動都留在工程內。攝影機、角色與場景和試片同源。播放採用內嵌髮束，影片使用的逐格細絲接觸、降噪和配樂由出片程式處理。大幅調整動作後應重新求解接觸。

這個離線包使用 MakeHuman 的 CC0 人體衍生資料，自訂比例、臉部和衣服。場景建置、素材來源與完整出片流程見
https://github.com/clarencechien/omnipoc/tree/codex/kanpai-native720/kanpai/blender/anime/casting/study
"""


def pack(dest, guides):
    sources = {k: D / k for k in ["data/fit.npz", "study/five_pose.js"] + [s + ".py" for s in MODULES]}
    for name in ("Bob.npz", "Pony.npz"):
        sources["study/guides/" + name] = guides / name
    if not all(x.is_file() and not x.is_symlink() for x in sources.values()):
        raise FileNotFoundError("Check source checkout and the supplied guides")
    if dest.suffix.lower() != ".zip":
        raise ValueError("Use a .zip target")
    materials = {k: path.read_bytes() for k, path in sources.items()}
    materials["README.txt"] = NOTES.encode("utf-8")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dest, "x") as output:
        for k, b in sorted(materials.items()):
            header = zipfile.ZipInfo("kanpai-five/" + k, (2026, 1, 1, 0, 0, 0))
            header.external_attr = 0o100644 << 16
            header.create_system = 3
            output.writestr(header, b, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(dest) as archive:
        assert len(archive.namelist()) == len(materials) and archive.testzip() is None
        for k, v in materials.items():
            assert archive.read("kanpai-five/" + k) == v
    print(dest, len(materials), dest.stat().st_size, hashlib.sha256(dest.read_bytes()).hexdigest())


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dest", type=Path)
    p.add_argument("--guides", type=Path, required=True, help="Stage guides from stage_five.py --solve")
    args = p.parse_args()
    pack(args.dest, args.guides)
