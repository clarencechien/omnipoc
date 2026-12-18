# 乾杯クエスト｜日系 3D 角色表演

[四鏡短片 · 22.28 秒](kanpai-anime.mp4)　[全曲試剪 · 3 分 17.6 秒](kanpai-anime-context.mp4)　[四個 Blender 檔](shots/)　[前後版同步影片](compare.mp4)　[前後版劇照](compare.jpg)

![四鏡劇照](board.jpg)

短片與全曲版為 1280×720，左右同步對照版為 1928×616，均為 25 fps。短片依 [Blender 分鏡表](../full/timeline.py) 剪出四段，共 557 格。全曲版依 [MV 節拍切點](../../results/gpt-image/mv/camera.txt) 微調速度，把四段放回 720p 動態分鏡 MV，保留原音軌和其餘 32 鏡。

| 原始檔 | 短片起點 | 全曲起點 | 本版改動 |
| --- | --- | --- | --- |
| [11](shots/11.blend) | 0:00.00 | 0:56.88 | 從三人交換眼神的近景切到五人碰杯。每人起手、碰杯與回收速度不同，手腕補償上身傾斜 |
| [19](shots/19.blend) | 0:05.08 | 1:38.76 | 同事揮手，打字的人停手回應。第 48 至 85 格切入主角近景，先轉眼再抬頭點頭 |
| [28d](shots/28d.blend) | 0:09.80 | 2:50.84 | 六人先看身旁的人再看鏡頭。錯開抬杯、吸氣、笑和收勢，快門閃光一次 |
| [30b](shots/30b.blend) | 0:16.28 | 3:08.28 | 雪夜跟拍。肩、髖、手臂反向擺動，途中望向河面。褲管跟隨膝蓋彎曲，雙層圍巾分開飄動 |

## 修改動作與衣料

用 Blender 4.3.2 直接開啟任一場景，空白鍵播放，數字鍵盤 0 切換相機。模型、道具、相機、骨架和形態鍵都在檔案裡，音樂在剪輯時加入。請先另存副本，重建指令會覆寫輸出目錄的同名檔。

- 選取 Rig.Lead 等骨架，按 Shift+Alt+Z 顯示疊加資訊，進入 Pose Mode 調整 18 根骨頭。手、肘、頭部和脊椎都可單獨調整。
- 眼睛有虹膜、高光、上下眼線和閉眼曲線。視線由 Gaze 控制，Brow 和 Lid pivot 控制眉毛和眼皮。Mouth、Tongue、Teeth 的 Smile、Laugh 和 Corner 形態鍵分別調整嘴角寬度、開合與左右差異。臉部的 Jaw drop 和 Cheeks 會同步變形。
- 袖子和雪夜褲管用連續網格。每圈頂點依關節權重綁定骨架，布褶先在姿勢空間生成，再反算回綁定姿勢寫入絕對形態鍵。衣料會跟隨骨架。大幅更改動作後，請重建皺褶與圍巾動畫。
- 打字時，用鍵面高度與手腕方向計算各指節彎曲角度。物件 Knuckle 控制掌指關節，Finger joint 控制後兩節。
- 視窗和 F12 使用 Workbench 預覽造型。成片的陰影、描線、景深、燈光和動態水面由 [paint.py](paint.py) 讀取 Blender 相機、逐格骨架變換、變形後的網格與法線後，透過同目錄的 GLSL 著色器繪製。成片無須原分鏡圖片作為貼圖。
- 著色器以物件名稱區分髮束、皮膚、酒杯、水面等材質。內建色票使用十六進位材質名稱。自製材質可改用一般名稱並設定 Viewport Display 色彩。渲染器支援這四鏡的分件人偶及形態鍵。修改網格拓撲、加入其他變形器或多材質分區後，需另外擴充渲染器。

本版是四個片段的表演試作。部分手指、髮束和關節保留分件結構。衣服和頭髮採程序動畫，沒有全身布料碰撞模擬或逐字對嘴。

[自動檢查](check_acting.py) 會重新開檔，逐格檢查主角頭部構圖、骨架連接、杯身直立、五只杯子的水平間距、著地滑動、袖口與腕部距離、主桌範圍內的袖子頂點高度與打字指尖高度。這些檢查未涵蓋所有物件間的碰撞。

## 重新輸出

測試環境為 Linux、Blender 4.3.2（內建 Python 3.13）、Mesa EGL、OpenGL 3.3、FFmpeg 7.1 和 Python 3。Mesa 的 llvmpipe 可使用 CPU。獨立觀看影片或開啟場景不需安裝 Python 套件。

從儲存庫根目錄取得 LFS 影片，再切換到本資料夾。只製作短片且有完整歌曲時，可略過下載。

```sh
git lfs pull --include="kanpai/blender/anime/*.mp4,kanpai/results/gpt-image/mv/*720p.mp4"
cd kanpai/blender/anime
blender -b --python-expr "import sys;print(sys.version)"
# 將 3.13 換成上面印出的 Blender Python 主次版本
python3 -m pip install --target .deps --python-version 3.13 --only-binary=:all: -r requirements.txt

# 從 shots 載入現成場景並快速試算
blender -b --python-exit-code 1 -P paint.py -- --out out --only 28d --frames 1 96 --width 1920 --ss 2
# 檢查動作，輸出四鏡 720p 逐格 PNG
blender -b --python-exit-code 1 -P check_acting.py -- shots
blender -b --python-exit-code 1 -P paint.py -- --out out

# 短片取用原曲的對應片段，省略 --audio 時取用動態分鏡 MV 的音軌
python3 ../cast/assemble.py out --output out/kanpai-anime.mp4 --audio "/path/to/乾杯クエスト (Kanpai Quest).mp3"
# 全曲試剪需已下載 720p 動態分鏡 MV
python3 ../cast/assemble.py out --in-context --output out/kanpai-anime-context.mp4
```

如要修改生成規則，角色的節奏和關節軌跡請看 [performance.py](performance.py)，臉部請看 [portrait.py](portrait.py)，手指和衣服請看 [wardrobe.py](wardrobe.py)，鏡頭與場景請看 [design.py](design.py)。生成器沿用 [前版人偶](../cast/) 與 [灰模](../full/) 的動作及分鏡資料。以下指令會重新建模和渲染，之後可重跑上方剪輯步驟。

```sh
blender -b --python-exit-code 1 -P build_anime.py -- --out out/models
blender -b --python-exit-code 1 -P check_acting.py -- out/models
blender -b --python-exit-code 1 -P paint.py -- --shots out/models --out out
```


要重做對照影片，請將前版分支 `codex/kanpai-anime` 的四鏡短片另存為 previous.mp4，與新短片一起傳給 [compare.sh](compare.sh)。需要含 drawtext 的 FFmpeg 和 Noto Sans CJK 字型，可用 FONT 指定字型路徑。

```sh
sh compare.sh previous.mp4 out/kanpai-anime.mp4 out/compare.mp4
```
