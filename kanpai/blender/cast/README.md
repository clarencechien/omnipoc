# 乾杯クエスト｜四鏡 3D 人偶試作

[四鏡短版 · 22.28 秒](kanpai-3d-pilot.mp4) ｜ [全曲試剪 · 3 分 17.6 秒](kanpai-3d-context.mp4) ｜ [Blender 場景](shots/)

六個人物共用一套骨架，從[全片灰模](../full/)取出四個鏡頭的站位、動作和鏡位，換上有表情的人偶並補齊場景。下圖左邊是原灰模，右邊是相同畫格的人偶版。

![五人碰杯、辦公室、合照、雪夜河堤的灰模和人偶對照](board.jpg)

| 場景 | 短版起點 | 全曲試剪起點 | 格數（短版） | 動作 |
| --- | ---: | ---: | ---: | --- |
| [11](shots/11.blend) | 0:00.00 | 0:56.88 | 127 | 五人伸手碰杯，老闆在吧台後方回應 |
| [19](shots/19.blend) | 0:05.08 | 1:38.76 | 118 | 五人在辦公室打字、揮手，提燈精靈拍翅 |
| [28d](shots/28d.blend) | 0:09.80 | 2:50.84 | 162 | 六人舉杯微笑，相機閃光 |
| [30b](shots/30b.blend) | 0:16.28 | 3:08.28 | 150 | 雪夜走過河堤，紅圍巾擺動，雪地留下腳印 |

兩版均為 1280×720、25 fps。短版依 Blender 時間表保留 557 格，音樂取自四段對應的原曲，切點有短淡入淡出。全曲試剪依[動態分鏡 MV 的切點](../../results/gpt-image/mv/camera.txt)調整四鏡速度，保留原 MV 的整條 AAC 音軌與其他分鏡。兩部影片使用 Git LFS。

## 在 Blender 改動作

用 Blender 4.3.2 開啟 shots 裡任一個檔案，空白鍵播放，數字鍵盤 0 切換鏡位。模型、動畫和攝影機都在檔案內，播放不需要外掛或執行腳本。音樂在剪輯時加入。

在 Outliner 選取 Rig.Lead 等骨架，按 Shift+Alt+Z 切換疊加顯示，再進入 Pose Mode。每人有 18 根骨頭。Spine、Head 及左右手、肘、膝、腳共 10 個控制點，另外 8 根骨頭用 Stretch To 約束連接四肢。杯子跟隨手部。動作逐格寫入關鍵影格，要調整一整段可在 Graph Editor 框選範圍一起移動。直接改檔請另存，重建會覆寫輸出目錄裡的同名檔案。

這版用分件式人偶，眨眼、笑臉和配件另有關鍵影格。沒有逐字對嘴、連續皮膚變形或布料模擬。預覽採 Workbench，直接按 F12 用 Blender 內建燈光。要重現影片的居酒屋、辦公室和夜景光色，請執行 render.py，燈光預設只在這次渲染期間載入。

## 重建與驗證

需要 Blender 4.3.2、Python 3 和含 libx264、AAC 的 FFmpeg。以下從儲存庫根目錄執行。如需從 Git 下載影片，可先執行下行。原始 MP3 不在儲存庫內。

```sh
git lfs pull --include="kanpai/blender/cast/*.mp4,kanpai/results/gpt-image/mv/*720p.mp4"

cd kanpai/blender/cast

# 重新開啟四個現成場景，逐格檢查骨架、主角構圖、杯子與著地位移
blender -b --python-exit-code 1 -P verify.py -- shots

# 從現成場景渲染全部畫格。加 --only 11 --samples 可快速看單鏡首、中、尾格
blender -b --python-exit-code 1 -P render.py -- --out out

# 短版預設讀取 720p 動態分鏡 MV 音軌，也可以直接指定原始 MP3
python3 assemble.py out
python3 assemble.py out --audio "/path/to/乾杯クエスト (Kanpai Quest).mp3"

# 四鏡換入 720p 動態分鏡 MV，保留全曲音訊
python3 assemble.py out --in-context
```

如要改角色比例、服裝、動作或場景，可編輯 [cast.py](cast.py)、[rig.py](rig.py)、[sets.py](sets.py)，再執行下列指令。產生器只支援表內四鏡。其他鏡頭的特殊道具和接觸動作仍需逐鏡適配。

```sh
blender -b --python-exit-code 1 -P generate.py -- --out out --test
blender -b --python-exit-code 1 -P verify.py -- out
blender -b --python-exit-code 1 -P render.py -- --shots out --out out
```
