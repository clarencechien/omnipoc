# 乾杯クエスト｜主角近拍

[最新原生 720p 版](../native/README.md) · [歷次實驗索引](../VERSIONS.md)

[新版四鏡近拍](../ensemble/)　[原速短片](../ensemble/four.mp4)　[左右對照](../ensemble/compare.mp4)　[造型與工程](../ensemble/shots/)

本頁保留上一版居酒屋單鏡與工程。這個分支的造型程式已更新。若要從零重建本頁的舊髮型與臉型，請使用[原提交](https://github.com/clarencechien/omnipoc/tree/d707c277ac1d38c02921f098f2b5e34bbfa91024/kanpai/blender/anime/hero)。

[原速演唱](portrait.mp4)　[髮型與西裝前後對照](fitting.mp4)　[臉部半速對照](review.mp4)　[可編輯的 Blender 工程](portrait.blend)　[高解析表情試照](expressions.jpg)　[居酒屋細節測試](detail.jpg)

![新髮型、西裝和三個角度的臉部表情](expressions.jpg)

這次單獨重做第 11 鏡的主角半身近拍。原曲從 56.40 秒播放到 59.28 秒，25 fps，共 72 格。主角用前 12 格看向朋友、眨眼、吸氣，從第 13 格唱「乾杯，Happy birthday to me」。四鏡剪輯和全曲版仍保留上一版。

### 髮型與服裝

[試穿對照](fitting.mp4) 左邊是[調整前的同一段演出](before.mp4)，右邊壓低髮頂，讓瀏海貼著額角向耳後收，並補上鬢角。新版的鏡位稍微拉開，保留領帶結與肩線。下圖上排是調整前，下排是新版。兩排使用相同的頭部角度。

![髮型和西裝修改前後的正面與側面](fitting.jpg)

[西裝](costume.py) 分開建立襯衫、領座、西裝翻領和肩部。領片上有壓線，領口留出一顆鈕釦，酒紅色領帶鬆開了一點。領帶結隨胸腔移動，下端繞結底的支點輕微擺動。材質分成深藍羊毛、米白棉布和酒紅色絲質領帶。

### 臉部與表演

![同一句歌的前後對照，左為上一版，右為新頭模](compare.jpg)

[半速對照](review.mp4) 左邊取自 [上一版近拍](../faces.mp4)，右邊是新頭模。兩個版本的機位、表演和光線都有調整。半速對照取共同的 1.16 秒，將舊版第 11 鏡按原剪輯的 127 格與原曲 116 格的比例取最近格，再把兩邊放慢到一半。全程使用同一段歌聲。

依 [角色設計稿](../lead-design.png) 的三個角度重畫頭骨斷面，再從正面調鼻翼、眼窩、顴骨與唇峰。圖中的皮膚、眼球、牙齒、眼鏡、眉毛和髮絲均在 Blender 建立。設計稿只用於比對輪廓和表情。

- [anatomy.py](anatomy.py) 把眼瞼與唇部各自的環線接回同一張臉。上眼瞼沿眼球收合，笑容帶動顴骨、下眼瞼和嘴角。張口時下巴往下、往後，上排牙齒固定在頭部。
- [performance.py](performance.py) 控制眼神、眉毛、呼吸、頭部與下巴的時間差。[voice.py](../voice.py) 的手工音節表負責驅動嘴形。第 19、32、39、63 格分別檢查「ぱ、ppy、birth、me」前的閉唇。第 9、10、41 格檢查眼瞼閉合。
- [hair.py](hair.py) 生成髮束與髮尾。[beauty.py](beauty.py) 調整髮流、髮際、眉峰、鬍渣與燈光。完成後共有 36,281 根頭髮曲線，外層髮尾稍晚於頭部轉動。棚拍、居酒屋細節測試與動畫都使用同一套髮型與西裝。
- 原速片為 640 × 720，Cycles 每格 7 個取樣，經法線與反照率輔助降噪，再套用 AgX。棚拍每格 896 × 1008、21 個取樣，另有第 14 格的 832 × 936、19 個取樣測試。

目前只處理近拍能看到的半身。細看仍有幾處限制，包含髮頂在逆光下的高光連片、部分鏡位下偏硬的肩線、口腔內只有上排前牙和簡化的舌頭。表情採用形態鍵和逐格修形，髮尾採用延遲轉動。尚未加入皮下肌肉、單根髮絲碰撞或全身布料解算。

## 打開與修改

用 Blender 4.3.2 開啟 [portrait.blend](portrait.blend)，按空白鍵播放，F12 渲染目前畫面。工程已打包 2.88 秒的 WAV，預設停在第 15 格。實心檢視下透明鏡片可能遮住眼睛，切換為渲染檢視即可查看材質。工程預設 960 × 1080、64 個取樣，外部降噪只在下方的腳本流程中啟用。

選取 `Face` 可查看八個主要形態鍵。調整嘴部用 `jaw`、`upper`、`wide`、`purse`，調整神情用 `smile`、`blink`、`skew`、`brow`。每個 `Contact` 鍵只在對應格補上多個動作同時發生的形變。要改整段演出，請修改 `acting()` 後重建，讓口腔、睫毛、眉毛與修形一起更新。單獨修改臉部的鍵可能破壞接觸。重建前請將手修工程另存副本。

## 從工程重現短片

在本目錄執行。Linux 環境使用 Blender 4.3.2、FFmpeg 與 Python 3。選用的 OIDN 套件由外部 Python 執行。其他系統可去掉 `--oidn` 並提高取樣數。

```bash
python3 -m pip install --target /tmp/kanpai-oidn oidn==0.2.1 numpy
export PYTHONPATH=/tmp/kanpai-oidn
blender -b portrait.blend --python-exit-code 1 -P check.py -P fit_check.py
blender -b --python-exit-code 1 -P performance.py -- \
  --input portrait.blend --out out/frames --extract-audio out/toast.wav \
  --width 640 --samples 7 --oidn
python3 edit.py out/frames --clip out/toast.wav --output out/portrait.mp4 --compare ../faces.mp4 --before before.mp4
```

已有同名影格時會跳過，改動後可加入 `--force` 或換資料夾。只要測試一部分可加 `--frames 9 14 19 41 56 63`。不製作對照影片時可省略 `--compare ../faces.mp4 --before before.mp4`。[check.py](check.py) 會量測細分前的上下眼瞼及唇緣垂直距離，檢查牙齒的父物件、格率和封裝音訊。[fit_check.py](fit_check.py) 在胸腔座標中逐格比對細分後的頭部、領片、翻領與領帶，並確認領帶下段和結仍相接。這些檢查無法涵蓋所有穿模或表演問題。

## 從程式重建與重現試照

```bash
mkdir -p out
blender -b --python-exit-code 1 -P performance.py -- --refine --save out/rebuilt.blend \
  --audio ../../../results/gpt-image/mv/kanpai-quest-mv-1080p.mp4
blender -b --python-exit-code 1 -P performance.py -- --input portrait.blend \
  --frames 14 --out out/detail --width 832 --samples 19 --oidn
blender -b --python-exit-code 1 -P build.py -- --refine --oidn --width 896 --samples 21 \
  --angle 8 --tilt -6 --out out/quiet.png
blender -b --python-exit-code 1 -P build.py -- --refine --oidn --width 896 --samples 21 \
  --angle 33 --tilt -14 --laugh --out out/laugh.png
blender -b --python-exit-code 1 -P build.py -- --refine --oidn --width 896 --samples 21 \
  --angle 69 --tilt -5 --out out/profile.png
```

`--audio` 接受與 MV 時間對齊的整首歌曲。發佈的工程使用原始 MP3。上方命令改取倉庫中的全曲影片音軌，音訊經過另一次編碼。省略 `--audio` 可以重建無聲工程。工程已做過髮型和服裝調整，載入時無需重複套用 `--refine`。若要以較高取樣重繪全段，移除 `--frames 14` 即可。
