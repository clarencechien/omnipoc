# 乾杯クエスト｜六人頭模與演唱四鏡

[下一版沿用這六份頭模，更新手部、身體、肩頸與服裝](../physique/README.md)

[播放四鏡](four.mp4) · [與上一版同步對照](compare.mp4) · [原稿、新舊模型與轉面](faces.jpg) · [六份 Blender 工程](heads/) · [檢查結果](checks.json)

![居酒屋六人舉杯](cast.jpg)

四鏡依序是居酒屋、辦公室、六人舉杯和雪夜。沿用[上一版四鏡](../sculpt/four.mp4)的剪接與原曲音軌，總長 20.92 秒，25 fps，共 523 格。左右對照版左邊是上一版，右邊是本版。單獨播放四鏡可看原生 1280 × 720 畫面。

## 對照原稿

![原稿、上版、新版、演唱、側面與背面](faces.jpg)

每列先看[原稿](../turn/refs/)和上一版，再看新頭模的正面、笑著張口的斜側面、側面和背面。舊版取自[上一版的立體轉面](../sculpt/rotation.jpg)，兩版棚燈、構圖與表情不同。判斷放回原場景後的效果請看[同格對照影片](compare.mp4)。

六人共用一套臉部網格和表情控制。依三視圖分別調整臉頰、下顎、眉眼距離、眼瞼開口、鼻形與唇寬，再按髮流建立不同髮束。面部和口腔共用邊界頂點。下排牙齒與舌頭隨下顎移動，眼球可單獨轉動，眼瞼沿眼球曲面閉合。

| 角色工程 | 主要造型 |
| --- | --- |
| [Lead](heads/Lead.blend) | 上班族側分、方框眼鏡 |
| [Junior](heads/Junior.blend) | 栗色捲髮、高髮根、額前垂髮 |
| [Senior](heads/Senior.blend) | 銀灰側梳、金屬圓框眼鏡、較飽滿的臉頰 |
| [Bob](heads/Bob.blend) | 內彎短髮、薄瀏海、珍珠耳釘 |
| [Pony](heads/Pony.blend) | 紅棕高馬尾、鬢髮、花形金耳環 |
| [Host](heads/Host.blend) | 短髮、雙層白頭巾與側結 |

### 在 Blender 試表情

開啟一份工程，在大綱視窗選取 `Face controls`，到物件屬性下方的自訂屬性調整。可從 `jaw = 0.6`、`round = 0.85` 試圓唇，或從 `jaw = 0.75`、`smile = 0.65` 試開口笑。單人頭模檔含攝影機與棚燈，預設維持中性表情。按 F12 可看 Cycles 材質。

| 控制 | 範圍 | 動作 |
| --- | --- | --- |
| `jaw`、`wide`、`round` | 0 到 1 | 張口、橫向拉開、收圓 |
| `blink` | 0 到 1 | 眨眼 |
| `smile`、`brows` | −1 到 1 | 調整嘴角與臉頰、眉毛 |
| `look_x`、`look_up` | −1 到 1 | 水平、垂直視線 |

[表演程式](stage.py)將頭模接回[原場景](../atelier/shots/)的骨架，依[音節時間表](../voice.py)與各人參與合唱的時段寫入控制曲線。鏡頭和身體表演保留原有節奏。開合、橫展和收圓只近似發音，齒列是簡化的弧面。髮束和細髮跟隨頭骨，馬尾沒有獨立慣性。肩袖、手指與衣領沿用既有動作與剪裁處理。這版沒有逐根髮絲自碰撞、全身多層布料解算或皮下肌肉模擬。

## 重建

從含有 Git LFS 實體檔案的 `kanpai/blender/anime` 目錄執行。環境為 Blender 4.3.2、FFmpeg 與 ffprobe、Noto Sans CJK、Python 3、Pillow、NumPy 和 [oidn 0.2.1](../native/README.md)。外部 Python 要能匯入 `oidn`。以一個空白工作目錄開始。可用 `THREADS` 指定 Blender 執行緒數，預設為 4。

```bash
# 使用已提交的六份頭模重建可編輯場景，放在工作目錄
bash company/make.sh /tmp/kanpai-company export

# 從參數建模、驗證、渲染四鏡再剪接
bash company/make.sh /tmp/kanpai-company all
```

`heads` 只建立六人頭模、測試與對照圖。`film` 會使用工作目錄中的頭模和測試記錄重新渲染。`edit` 只從工作目錄的分鏡影片與記錄重剪。頭模檔寫到工作目錄各自的子目錄，圖板、剪接影片及驗證報告寫到本目錄。匯出的場景保留原始骨架的格數與切換攝影機的時間標記，剪輯程式會重新取樣並加入音樂。

若要只試一個角色或某幾格，可分開執行以下指令。工作目錄缺少的角色會從本目錄的 `heads/` 載入。

```bash
blender -b -t 4 --python-exit-code 1 -P sculpt/portrait.py -- /tmp/kanpai-company/Bob 444 --actor Bob 0 90 180 sa25 b0
blender -b -t 4 --python-exit-code 1 -P company/test_heads.py -- /tmp/kanpai-company Bob
blender -b -t 4 --python-exit-code 1 -P company/stage.py -- /tmp/kanpai-company 28d 46 95
```

[頭模測試](test_heads.py)會重開每一份工程，檢查臉部與口腔的網格封閉、面向一致性，以及控制值在 0、0.5、1 和回到 0 時的反應。[剪輯檢查](edit.py)逐格核對演員、控制範圍與攝影機，再解碼兩支成片、比對格數及音軌雜湊。成片採用 Cycles CPU 近景 3 樣本、遠景 2 樣本，配合 Open Image Denoise。細髮、亮部與快速動作仍可能出現雜訊或閃爍。
