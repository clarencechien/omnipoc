# 乾杯クエスト｜四鏡主角近拍

[最新原生 720p 版](../native/README.md) · [歷次實驗索引](../VERSIONS.md)

本頁保留近拍版成果。[四鏡全身新版](../reel/) 已經更新共同的頭模程式。若要從頭重建本頁版本，請使用 [8fa173e](https://github.com/clarencechien/omnipoc/tree/8fa173e44986afa198fba15b65c06993926969b7/kanpai/blender/anime/ensemble)。

[四段原速演出](four.mp4)　[原四鏡版與新版對照](compare.mp4)　[接回原剪輯](in-context.mp4)　[角色造型前後](character.jpg)　[四個 Blender 工程](shots/)

![居酒屋、辦公室、合照與雪夜](scenes.jpg)

用同一位戴眼鏡的上班族拍四段表演。角色保留深藍西裝與酒紅領帶，改成露耳的七三分，縮短下半臉，增加臉頰的弧度與眼睛開合幅度。四段依原曲時間各取一個近拍，總長 5.24 秒。

| 工程 | 原曲起點 | 影格數 | 動作 |
|---|---|---:|---|
| [11 居酒屋](shots/11.blend) | 00:56.88 | 29 | 先轉眼再轉頭，肩膀跟著舉杯動作上提 |
| [19 辦公室](shots/19.blend) | 01:40.60 | 38 | 從螢幕抬頭，看向同事，雙肩放鬆 |
| [28d 合照](shots/28d.blend) | 02:53.72 | 28 | 右肩抬高、瞇眼，配合大家的笑容 |
| [30b 雪夜](shots/30b.blend) | 03:11.12 | 36 | 邊走邊轉頭，圓唇唱和聲，再收成微笑 |

原速版為 800 × 450，25 fps。左右對照的左側從 [上次的四鏡近拍](../faces.mp4) 依時間挑選對應影格，右側為本版。20.92 秒剪輯使用 [原四鏡短片](../kanpai-anime.mp4) 的音樂和其餘畫面，把本次的 131 格放大插回 1080p 時間軸。切回原本的中遠景時仍會看見舊主角。

## 造型和動作

![棚拍對照，上排是前一版主角，下排是本版](character.jpg)

- [臉型](../hero/anatomy.py) 調整臉頰、鼻尖和下巴，口腔、牙齒與鼻翼使用共同的垂直座標轉換。[眼球](../hero/details.py) 擴大虹膜與瞳孔，保留上眼瞼的投影與雙眼的內聚角。表情仍由形態鍵和接觸修形驅動。
- [頭髮](../hero/hair.py) 從偏分線向左右梳出不同長度的髮束。24,221 根曲線共用深棕色系，髮絲粗糙度有變化，髮尾運動略晚於轉頭。沒有計算逐根頭髮自碰撞。
- [肩膀與布料](drape.py) 將兩側鎖骨上提與前伸分開控制。肩部的變形傳給西裝、翻領和縫線。西裝、領帶下段、雪夜圍巾尾部使用位置式動力學，每格四個時間步，處理重力、慣性、拉伸、剪切、彎曲和貼身支撐。依附點與簡化的身體表面限制位移。衣領和圍巾繞頸的部分沿用造型控制，沒有做全身多層布料自碰撞。
- [場景](plates.py) 先隱藏舊主角頭身，保留其他人物、道具和舉杯的手臂，從原四個 3D 場景重繪逐格背景。[攝影](stage.py) 讓主角在 Cycles 裡接受各鏡的光線。背景和其他人以逐格圖集放在相機後景，已包入工程。要換大幅度機位，需重新輸出背景。

## 播放和重渲

用 Blender 4.3.2 開啟任一工程即可播放。歌聲、動畫、髮絲、布料快取和背景都在檔案內。按 F12 查看目前影格的材質和打光。一般實心檢視不會顯示正確的背景或透明鏡片。選擇 `Face` 檢視表情鍵，選擇 `Blazer`、`Loose blade` 或 `Scarf end` 檢視逐格的 `Drape` 鍵。

從獨立 ZIP 解壓後，請進入 `ensemble/` 目錄執行以下命令。ZIP 內附原版對照影片與重渲所需檔案。若沒有下載整個倉庫，請省略最後一行的 `--context ../kanpai-anime.mp4`。

Linux 環境使用 Blender 4.3.2、Python 3 與 FFmpeg。輸出的原速片採 7 個取樣並啟用 OIDN 降噪。其他平台可省掉 `--oidn`，自行提高取樣數。每個工程預設 F12 渲染尺寸為 1600 × 900、64 個取樣。

```bash
python3 -m pip install --target /tmp/kanpai-oidn oidn==0.2.1 numpy
export PYTHONPATH=/tmp/kanpai-oidn
blender -b --python-exit-code 1 -P verify.py -- shots
blender -b -t 4 --python-exit-code 1 -P shoot.py -- \
  --input shots --out out/frames --width 800 --samples 7 --oidn
python3 edit.py out/frames --out out --compare ../faces.mp4 --context ../kanpai-anime.mp4
```

預覽單格可以增加 `--only 19 --frames 18`。既有影格會保留，重做時增加 `--force`。只要原速片時可以省略 `--compare` 和 `--context`。[四格劇照](scenes.jpg) 另外以 1280 × 720、14 個取樣渲染，各取第 15、18、18、33 格。

[verify.py](verify.py) 重新開啟四個檔案，檢查所有影格中的唇緣與眼瞼閉合、領帶和領結的接合、臉部控制網格與衣領及圍巾繞頸部分的交疊，也會檢查封裝的背景和音訊。這些檢查只涵蓋指定部位。最終細分表面、髮絲、手臂和衣物之間仍需要逐鏡檢視。

## 從原四鏡重建

完整重建需要倉庫內的 [舊場景](../shots/)、[拍攝腳本](../faces.py)、[原曲時間表](../voice.py)、EGL、[舊場景渲染依賴](../requirements.txt) 和完整音軌。只重渲已封裝的工程時可以跳過這部分。

```bash
blender -b --python-exit-code 1 -P plates.py -- --out out/plates
blender -b --python-exit-code 1 -P shoot.py -- \
  --plates out/plates --save out/shots --audio ../../../results/gpt-image/mv/kanpai-quest-mv-1080p.mp4
```

發佈版使用原始 MP3。上面的命令改從倉庫中的完整 MV 擷取同一段聲音。修改動作可編輯 `stage.pose`、`stage.staging` 和 `drape.arms`，再重建所需鏡頭。改動背景相機或角色時請使用新的背景輸出資料夾，避免沿用舊影格。
