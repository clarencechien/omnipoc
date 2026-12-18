# 乾杯クエスト｜四鏡角色表演與光影試作

[四鏡短片 · 20.92 秒](kanpai-anime.mp4)　[同步對照 · 左為前版](compare.mp4)　[半速對嘴檢片](review.mp4)　[全曲試剪 · 3 分 17.6 秒](kanpai-anime-context.mp4)　[四個 Blender 場景](shots/)　[前後版劇照](compare.jpg)

![居酒屋、辦公室、合照、雪夜](board.jpg)

四鏡共 557 格 Blender 動畫。剪輯時依 [MV 切點](../../results/gpt-image/mv/camera.txt) 對齊原曲，短片與全曲版使用相同的 523 格，均為 1920×1080、25 fps。全曲版沿用原 MV 音軌與其餘 32 鏡的動態分鏡圖，四段插入畫面依全曲時間重繪日文與繁中歌詞。對照影片左側取自 `codex/kanpai-cinema` 的原始渲染格，兩側採用相同的音樂和剪輯節奏。

| 場景 | 短片起點 | 全曲起點 | 觀察重點，格號按 Blender 原時間軸 |
| --- | --- | --- | --- |
| [11 居酒屋](shots/11.blend) | 0:00.00 | 0:56.88 | 三人互看，唱到「乾杯」閉唇再張口。第 33 格切五人碰杯，第 100 格切回主角 |
| [19 辦公室](shots/19.blend) | 0:04.64 | 1:38.76 | 停下打字，轉眼回應同事。第 48 至 85 格近拍眉眼與「テーブル」「仲間」的口形 |
| [28d 合照](shots/28d.blend) | 0:09.28 | 2:50.84 | 六人唱「Happy birthday to me」。第 81 至 111 格切到三人近景，看笑容、酒杯和臉頰的變化 |
| [30b 雪夜](shots/30b.blend) | 0:15.12 | 3:08.28 | 第 56 至 111 格側面跟拍。兩段無詞和聲用圓唇，唱完收成微笑。看圍巾和髮尾的延遲 |

[半速檢片](review.mp4) 以原構圖搭配主角臉部追蹤放大，保留遮擋。下方顯示全曲時間、主導口形的音節與代號（含提前過渡）、臉部網格局部空間的中央唇縫與鏡內格號。P 表示雙唇音，對應 p、b、m。放大畫面取自相同的 1080p 影格，遠景臉部的解析度較低。

## 調整表演

在 Blender 4.3.2 開啟任一場景，空白鍵播放，數字鍵盤 0 切到相機。模型、道具、骨架、相機、形態鍵與對嘴標記已存入場景。音樂在剪輯時加入。重建會覆寫輸出目錄的同名檔，請把手動修改另存副本。

- 選取 `Rig.Lead` 等骨架，進入 Pose Mode 調整肘、手、脊椎和頭部。打字指節由 `Knuckle` 和 `Finger joint` 控制。身體節奏、眼神及笑容見 [performance.py](performance.py)，相機切換見 [design.py](design.py)。
- [portrait.py](portrait.py) 塑造下顎、顴骨、眼窩、鼻樑、耳廓和髮束。`Gaze` 控制視線，`Lid pivot` 控制眼皮開合。成片在曲面眼球上繪製虹膜、瞳孔與高光。
- 選取 `Face` 檢視 24 個表情形態鍵。[expression.py](expression.py) 在臉部網格開出嘴洞，接上唇緣和口腔。調整 `AU12 Zygomaticus.L` 可單側提起嘴角，`AU06` 抬頰，`AU18` 噘嘴，`AU24` 壓唇，`AU26` 張顎。口腔、牙齒與舌頭透過驅動器跟隨表情。這套控制以局部形變近似肌肉收縮，未解算皮下組織。
- [voice.py](voice.py) 依本曲混音人工標記 109 個音節、子音與休止時間點。時間以各鏡切入為零秒。主角唱全段，居酒屋朋友與合照同伴在副歌加入，每人略有時間與幅度差。10 種口形用相鄰音素提前過渡。更換錄音需重新對時。改動 `SCORE` 後重建即可更新 Blender 標記和表情曲線。

## 布料與髮束

[wardrobe.py](wardrobe.py)、[dynamics.py](dynamics.py) 和 [contact.py](contact.py) 在生成時求解，烘焙後可跳格播放。修改動作、碰撞體或風力後需重新生成場景。

- 每位角色有 17 個隨骨架移動的膠囊碰撞體，涵蓋頭頸、胸腹、手臂、手掌、腿和腳。上衣、袖管、褲管和雪夜圍巾在姿勢空間進行四次位置修正，單點修正上限 24 mm。袖口與接縫有固定區。雙層圍巾另計算拉伸、剪切、彎曲和層間距離。
- 每束頭髮沿導引線取 15 點，用空間格搜尋相鄰髮束，最多五次修正交疊。髮根固定，`Flex X/Y/Z` 控制髮尾，`Bend X/Y/Z` 控制中段。
- 下表比較求解器首次與最後一次檢測的累計穿入深度。數值反映取樣點的修正量，仍可能看見穿插。貼身領片、裝飾、跨角色衣料以及每根細髮的外層沒有完整的連續碰撞。肩袖接合、分件手指及髮束輪廓仍需修形。

| 場景 | 衣料對人體穿入深度降低 | 髮束間穿入深度降低 |
| --- | ---: | ---: |
| 11 | 78.7% | 61.1% |
| 19 | 78.6% | 62.1% |
| 28d | 79.6% | 60.9% |
| 30b | 80.1% | 42.5% |

## 全域光照與檢查

[輻射度取樣](radiance.py) 在每個靜態場景建立 BVH，於 14×11×8 個位置各追蹤 96 條初始光線，計算最多兩次漫反射。將天空、發光面與直射光的結果存為方向性光照探針。移動中的角色逐格按位置與法線取樣。角色之間的動態反射只做螢幕空間近似，沒有逐格全場景路徑追蹤。

Blender 內建 Workbench 與 F12 供造型、動作預覽。要重現成片請用 [paint.py](paint.py)，它讀取逐格變形與相機，再由 [stage.frag](stage.frag)、[lines.frag](lines.frag) 和 [finish.frag](finish.frag) 處理光影、皮膚、髮絲、織物、接觸陰影、描線和景深。自訂渲染器依物件名稱和色票識別材質，髮束每圈十個頂點。改動命名或拓撲時需同步更新渲染器。

[check_acting.py](check_acting.py) 重新開啟四個檔案，檢查逐格骨架、落腳、打字、碰杯、構圖、眼皮、衣袖、圍巾、髮根與唇縫。另將帶有格號的影格送進成片使用的 FFmpeg 變速濾鏡，在保留下來的格子檢查主角的 15 個雙唇音。每個目標前後一格內，嘴唇中央的最小間距須小於 3 mm。這項測試能檢出剪輯漏掉閉唇的問題，音節是否自然仍需搭配歌聲檢視。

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
python3 ../cast/assemble.py out --match-mv --output out/kanpai-anime.mp4 --audio "/path/to/乾杯クエスト (Kanpai Quest).mp3"
python3 ../cast/assemble.py out --in-context --context-height 1080 --output out/kanpai-anime-context.mp4
```

完成短片後可用 [review.py](review.py) 逐格投影主角的臉部位置產生半速檢片。需安裝 Noto Sans CJK Bold，字型路徑可用 `--font` 指定。若使用自行生成的場景請同時傳入 `--shots out/models`。

```sh
blender -b --python-exit-code 1 -P review.py -- out out/kanpai-anime.mp4 out/review.mp4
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

重製同步對照時，在前版分支 `codex/kanpai-cinema` 用當時的 `paint.py` 輸出原始影格到另一目錄。回到本版後，將兩組影格都用 `--match-mv` 剪成 20.92 秒。舊版現成短片有 22.28 秒，直接並排會失去同步。對照影片需要支援 drawtext 的 FFmpeg 和 Noto Sans CJK 字型，可用 FONT 指定字型路徑。

```sh
python3 ../cast/assemble.py /path/to/previous-render --match-mv --audio "/path/to/乾杯クエスト (Kanpai Quest).mp3" --output out/previous.mp4
sh compare.sh out/previous.mp4 out/kanpai-anime.mp4 out/compare.mp4
```
