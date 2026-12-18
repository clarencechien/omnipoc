# 乾杯クエスト｜四鏡日系 3D 動畫

[1080p 四鏡短片 · 22.28 秒](kanpai-anime.mp4)　[同步對照 · 左為前版](compare.mp4)　[全曲試剪 · 3 分 17.6 秒](kanpai-anime-context.mp4)　[Blender 場景](shots/)　[前後版劇照](compare.jpg)

![新版四鏡劇照](board.jpg)

短片和全曲版均為 1920×1080、25 fps。短片按 [Blender 分鏡表](../full/timeline.py) 剪成 557 格。全曲版依 [MV 節拍切點](../../results/gpt-image/mv/camera.txt) 微調四段速度，保留 1080p 動態分鏡 MV 的音軌與其餘 32 鏡。四段插入鏡頭會依原曲時間重繪日文與繁中歌詞。對照影片為 1928×616，前版取自分支 `codex/kanpai-performance`。

| 原始檔 | 短片起點 | 全曲起點 | 表演重點 |
| --- | --- | --- | --- |
| [11](shots/11.blend) | 0:00.00 | 0:56.88 | 三人交換眼神，視線轉向杯子。第 33 格切到五人碰杯，注意各人嘴角、臉頰和髮尾的不同節奏 |
| [19](shots/19.blend) | 0:05.08 | 1:38.76 | 打字的人停下來回應同事。第 48 至 85 格切到主角臉部，先轉眼，再抬眉和點頭 |
| [28d](shots/28d.blend) | 0:09.80 | 2:50.84 | 六人舉杯拍合照，錯開笑和睜眼的時間。留意袖子的堆褶、衣襬跟隨身體晃動的幅度 |
| [30b](shots/30b.blend) | 0:16.28 | 3:08.28 | 第 56 至 111 格切到雪夜側面近景。主角望向河面、眨眼、露出笑容，接回全身跟拍 |

## 編輯角色

用 Blender 4.3.2 開啟任一場景，空白鍵播放，數字鍵盤 0 切換相機。模型、道具、相機、骨架和形態鍵均已存入檔案。音樂在剪輯時加入。重建會覆寫輸出目錄的同名檔，請將手動修改另存副本。

- 選取 `Rig.Lead` 等骨架，按 Shift+Alt+Z 顯示疊加資訊，進入 Pose Mode 調整 18 根骨頭。手、肘、頭部和脊椎可獨立調整。打字指節由 `Knuckle` 和 `Finger joint` 控制。
- [portrait.py](portrait.py) 以平滑曲線塑造顎線，加入眼窩、顴骨、鼻樑和唇部起伏。臉部的 Jaw drop、Cheeks、Brow lift、Squint 和 Dimple 配合嘴部的 Smile、Laugh、Corner 改變笑容。左右眉、眼周與酒窩分開控制。時間曲線見 [performance.py](performance.py)。
- `Gaze` 控制視線，`Lid pivot` 控制眼睛開合。視窗與 F12 以簡化網格預覽虹膜和高光。成片由 [stage.frag](stage.frag) 在彎曲眼表繪製虹膜、瞳孔與高光，依眼皮開合裁切。髮絲亮帶沿髮束切線延伸。
- [wardrobe.py](wardrobe.py) 建立有弧度的西裝翻領、領帶結、滾邊與袋口。連續袖管與褲管依關節權重綁定骨架，彎曲褶皺與模擬結果先在姿勢空間計算，再反算回綁定姿勢寫入形態鍵。
- 內建 Workbench 可檢視造型和動作。F12 無法重現成片的光影與眼睛效果。成片使用 [paint.py](paint.py) 逐格讀取相機、骨架、變形網格和法線，交由 GLSL 進行陰影取樣、皮膚與織物著色、接觸陰影、描線、景深和高光壓縮。自訂渲染器以物件名稱和色票識別材質，髮束採每圈十個頂點。改動拓撲、加入多材質分區或額外變形器時需同步更新渲染器。

## 衣料和髮束模擬

[dynamics.py](dynamics.py) 每格積分五次，從骨架運動估算局部加速度。模擬結果已烘焙進 Blender 形態鍵，可跳格播放。更改動作或風力後需重新生成場景才能更新模擬。

| 部位 | 模擬方式 | 主要限制 |
| --- | --- | --- |
| 瀏海、鬢角、後髮和馬尾 | 每束以受阻尼的彈簧驅動髮尾，沿髮束漸增彎曲。根部固定，Flex X、Y、Z 可分軸調整 | 以髮束為單位，未計算每根髮絲之間的碰撞 |
| 袖子、褲管與衣襬 | 相鄰截面以彈簧連接，限制向內壓縮，控制袖口和領口的自由度 | 以衣服的剪裁輪廓近似人體接觸面 |
| 雙層圍巾 | 兩片 24×7 網格使用位置約束求解拉伸、剪切、彎曲。加入重力、陣風、外套背面及兩層間的間距限制 | 固定頸部第一排，未做全身、自身及所有配件間的碰撞求解 |

這是四鏡動畫試作。部分手指、髮束和關節仍為分件模型。臉部使用造型與形態鍵，尚無逐字對嘴。渲染使用即時著色器近似反射和柔光。

[自動檢查](check_acting.py) 重新開啟四個檔案，逐格檢查主角構圖、骨架連接、杯身角度與碰杯間距、著地滑動、袖口與手腕距離、桌面與袖子高度、打字指尖高度、髮根固定、髮尾彎曲及圍巾的邊長與固定點。檢查範圍不包含所有可能的穿模。

## 重現成片

測試環境為 Linux、Blender 4.3.2、Mesa EGL、OpenGL 3.3、FFmpeg 7.1 和 Python 3。可使用 Mesa llvmpipe 在 CPU 上渲染。觀看影片、開啟場景及播放已烘焙動作都不需要額外 Python 套件。

從儲存庫根目錄下載 LFS 影片。若以原始碼壓縮包操作，可略過 Git 步驟，直接使用自己的歌曲剪出短片。全曲版需另有 1080p 動態分鏡 MV、支援 libass 的 FFmpeg 和 Noto Sans CJK JP、TC 字型。

```sh
git lfs pull --include="kanpai/blender/anime/*.mp4,kanpai/results/gpt-image/mv/*1080p.mp4,kanpai/results/gpt-image/mv/*720p.mp4"
cd kanpai/blender/anime
blender -b --python-expr "import sys;print(sys.version)"
# 將 3.13 換成上面印出的 Blender Python 主次版本
python3 -m pip install --target .deps --python-version 3.13 --only-binary=:all: -r requirements.txt

# 先試算雪夜側面近景，然後檢查並輸出完整四鏡
blender -b --python-exit-code 1 -P paint.py -- --out out --only 30b --frames 64 96 --width 1920 --ss 1.25
blender -b --python-exit-code 1 -P check_acting.py -- shots
blender -b --python-exit-code 1 -P paint.py -- --out out --width 1920 --ss 1.25

# 短片只截取四段對應音樂，省略 --audio 時取用 720p 動態分鏡 MV 的音軌
python3 ../cast/assemble.py out --output out/kanpai-anime.mp4 --audio "/path/to/乾杯クエスト (Kanpai Quest).mp3"
python3 ../cast/assemble.py out --in-context --context-height 1080 --output out/kanpai-anime-context.mp4
```

若要單獨輸出 4K 劇照，可指定一鏡和其中幾格，使用另一個輸出目錄。四張代表劇照分別取自 11 第 25 格、19 第 64 格、28d 第 96 格、30b 第 96 格。

```sh
blender -b --python-exit-code 1 -P paint.py -- --out out/stills --only 11 --frames 25 --width 3840 --ss 1.25
```

要更改模型、表演、模擬或[鏡頭與場景](design.py)，可以沿用[人偶](../cast/)和[灰模](../full/)重新生成。以下指令輸出到獨立目錄，完成後請重跑上方的剪輯步驟。

```sh
blender -b --python-exit-code 1 -P build_anime.py -- --out out/models --width 1920
blender -b --python-exit-code 1 -P check_acting.py -- out/models
blender -b --python-exit-code 1 -P paint.py -- --shots out/models --out out --width 1920 --ss 1.25
```

將前版分支 `codex/kanpai-performance` 的四鏡短片另存成 previous.mp4，與新短片一起交給 [compare.sh](compare.sh)。對照影片需要支援 drawtext 的 FFmpeg 和 Noto Sans CJK 字型，可用 FONT 指定字型路徑。

```sh
sh compare.sh previous.mp4 out/kanpai-anime.mp4 out/compare.mp4
```
