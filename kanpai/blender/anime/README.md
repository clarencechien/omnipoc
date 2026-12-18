# 乾杯クエスト｜日系 3D 人物與場景

[四鏡短片 · 22.28 秒](kanpai-anime.mp4)　[全曲試剪 · 3 分 17.6 秒](kanpai-anime-context.mp4)　[四個 Blender 檔](shots/)　[與第一版對照](compare.jpg)

![四鏡劇照](board.jpg)

兩部影片都以 1280×720、25 fps 輸出。短片依 [Blender 分鏡表](../full/timeline.py) 剪出四段，共 557 格。全曲版依 [MV 節拍切點](../../results/gpt-image/mv/camera.txt) 微調速度，把四段放回 720p 動態分鏡 MV，保留原音軌和其餘 32 鏡。

| 原始檔 | 短片起點 | 全曲起點 | 本版改動 |
| --- | --- | --- | --- |
| [11](shots/11.blend) | 0:00.00 | 0:56.88 | 五人傾身碰杯，手腕保留杯口位置。居酒屋新增木紋、下酒菜、梅花暖簾與街景 |
| [19](shots/19.blend) | 0:05.08 | 1:38.76 | 辦公室打字、揮手。調整視線和鏡位，補上文件、書架與斜射窗光 |
| [28d](shots/28d.blend) | 0:09.80 | 2:50.84 | 六人錯開站位，手肘和手腕分開控制。杯子從臉旁舉起，笑容有時間差，快門閃光一次 |
| [30b](shots/30b.blend) | 0:16.28 | 3:08.28 | 雪夜跟拍。沿岸補上樹木、房屋、草叢和積雪，水面隨時間和視角變化 |

## 在 Blender 裡修改

用 Blender 4.3.2 直接開啟任一場景，空白鍵播放，數字鍵盤 0 切換相機。模型、道具、相機、骨架和形態鍵都在檔案裡，音樂在剪輯時加入。請先另存副本，重建指令會覆寫輸出目錄的同名檔。

- 選取 Rig.Lead 等骨架，按 Shift+Alt+Z 顯示疊加資訊，進入 Pose Mode 調整 18 根骨頭。手、肘、頭部和脊椎都可單獨調整。
- 眼睛有虹膜、高光、上下眼線和閉眼曲線。Mouth、Tongue、Teeth 使用 Laugh 形態鍵，修改笑容時請同步調整三層。髮束、眼鏡、袖口和布料皺褶是獨立幾何。
- 視窗和 F12 使用 Workbench 預覽造型。成片的陰影、描線、景深、燈光和動態水面由 [paint.py](paint.py) 讀取 Blender 相機、逐格骨架變換與嘴部形態鍵後，透過同目錄的 GLSL 著色器繪製。成片無須原分鏡圖片作為貼圖。
- 著色器以物件名稱區分髮束、皮膚、酒杯、水面等材質。內建色票使用十六進位材質名稱。自製材質可改用一般名稱並設定 Viewport Display 色彩。渲染器支援這四鏡的分件人偶及形態鍵。修改網格拓撲、加入其他變形器或多材質分區後，需另外擴充渲染器。

這是日系 3D 美術試作。角色保留分件關節，沒有口型對唱、完整布料模擬或逐根頭髮物理。其餘鏡頭仍需適配各自的道具、手勢和攝影機。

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
blender -b --python-exit-code 1 -P ../cast/verify.py -- shots
blender -b --python-exit-code 1 -P paint.py -- --out out

# 短片取用原曲的對應片段，省略 --audio 時取用動態分鏡 MV 的音軌
python3 ../cast/assemble.py out --output out/kanpai-anime.mp4 --audio "/path/to/乾杯クエスト (Kanpai Quest).mp3"
# 全曲試剪需已下載 720p 動態分鏡 MV
python3 ../cast/assemble.py out --in-context --output out/kanpai-anime-context.mp4
```

如要修改生成規則，人物請看 [portrait.py](portrait.py)，場景、衣服、站姿和鏡頭請看 [design.py](design.py)。生成器沿用 [前版人偶](../cast/) 與 [灰模](../full/) 的動作及分鏡資料。以下指令會重新建模和渲染，之後可重跑上方剪輯步驟。

```sh
blender -b --python-exit-code 1 -P build_anime.py -- --out out/models
blender -b --python-exit-code 1 -P ../cast/verify.py -- out/models
blender -b --python-exit-code 1 -P paint.py -- --shots out/models --out out
```
