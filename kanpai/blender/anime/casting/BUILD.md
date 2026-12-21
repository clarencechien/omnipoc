# 重建六人和四段動畫

只需要擺姿或修改臉部時，先看[六人擺姿說明](POSING.md)。那個流程不需要影片、外部 Python 環境或 C++ 編譯器。下方是完整動畫和驗證的做法。

## 環境

本次在 Linux 上使用 Blender 4.3.2、Python 3.12、FFmpeg 7.1.5（含 ffprobe 和 libx264）、g++ 14.2 與 Noto Sans CJK。渲染過程中會以 C++17 編譯 [cloth.cpp](cloth.cpp) 和 [strand.cpp](strand.cpp)，在工作目錄載入共享函式庫。請用自己新建並能執行程式的目錄。多人鏡頭的同時記憶體需求大，建議預留 24 GiB 以上，以及數 GiB 的快取空間。

下列命令從專案根目錄開始，適用於已經切到 `codex/kanpai-native720` 的工作副本。只取這版需要的 Git LFS 檔案。鏡頭的起始佈局及舊動作以原始場景為準，舊人物會在建立新場景時移除。音樂取自上一版同長度的剪輯。

```bash
git lfs install --local
git lfs pull --include="kanpai/blender/anime/atelier/shots/*.blend,kanpai/blender/anime/stitch/four.mp4,kanpai/blender/anime/casting/four.mp4"
cd kanpai/blender/anime
work="$HOME/kanpai-casting"
mkdir -p "$work"
python3 -m venv "$work/venv"
source "$work/venv/bin/activate"
python3 -m pip install -r casting/requirements.txt
export KANPAI_PYTHON="$work/venv/bin/python3"
bash casting/make.sh "$work" test
```

系統 Python 執行[輪廓評估](proofs.py)、[影音剪輯](deliver.py)和 [OIDN 降噪](recover.py)。Blender 內部使用它自己的 NumPy，辦公室鏡頭也需能匯入 Pillow。若 Blender 的 Python 與系統 Python 版本不同，請使用相符的 Python 將 Pillow 單獨裝至一個資料夾，再把 `KANPAI_LIB` 指向該資料夾。不要把系統 Python 的整套套件混進 Blender。

```bash
blender -b --factory-startup --python-expr "import sys,numpy; print(sys.version,numpy.__version__)"
export KANPAI_FONTS=/usr/share/fonts/opentype/noto
```

`KANPAI_FONTS` 下需有 `NotoSansCJK-Regular.ttc` 及 `NotoSansCJK-Bold.ttc`。執行檔路徑可用 `BLENDER`、`CXX`、`KANPAI_PYTHON` 指定。`THREADS` 預設為 4。中間的 OpenEXR、浮點通道和 PNG 序列會放在 `TMPDIR`。若指向記憶體檔案系統，這些檔案也會占用記憶體。

## 先檢查人物，再試一格

```bash
bash casting/make.sh "$work" rigs Bob Pony
bash casting/make.sh "$work" faces
bash casting/make.sh "$work" prepare
bash casting/make.sh "$work" still 28d 112
```

- `rigs` 生成自由擺姿工程，可選角色。另可執行 `python3 casting/rig_pack.py "$work/rigs.zip"` 打包製作六人所需的程式與資料。
- `faces` 重建六人的三視圖、試鏡頭像和兩位女生的表情對照。以各自的設定稿高度為準，將透明背景模型與參考圖外框比對。輸出在 `turns/`、`faces/` 和 `lineup/`。也可直接用 `python3 casting/proofs.py casting/lineup "$work/height.jpg" --height` 從六張三視圖重建[等比例身形對照](lineup/height.jpg)。
- `prepare` 從四份佈局工程讀出 18 組動作，儲存到 `motion/`。[blocking.py](blocking.py) 根據目前骨架及手部目標，再計算各人的姿勢。改過上游的動捕來源或舞台安排後請重新執行。
- `still` 的兩個數字是段落和該段內從 1 起算的格號。這一步用 1280 × 720 拍攝單格，適合先看光源、握杯與髮絲。完整交片的設定見下一節。

## 離線對照

保留 `review.html` 與 `cast.jpg`、`expression.jpg`、`lineup/` 的相對位置，即可從本機瀏覽器開啟。下列命令把所有對照圖收進一份網頁，方便帶走。預設使用 WebP，加上 `--original` 可原樣嵌入 JPEG。如需使用剛算好的圖，指定 `--work "$work"`。

```bash
python3 casting/review_pack.py "$work/kanpai.html"
```

## 完整拍攝與檢查

```bash
bash casting/make.sh "$work" audit
bash casting/make.sh "$work" film
bash casting/make.sh "$work" verify
```

`audit` 會在原始動作和實際剪接兩個時間軸檢查變形後的表面，並檢查敲鍵和跨角色碰杯。完整掃描需要一段時間。輸出為 `skeleton.json`、`seating.json`、`expressions.json`、`camera.json`、`surface.json`、`keyclearance.json`、`cuffs/`、`editor/`、`cloth/` 等。要追查某人的個別格號，先從 `surface.json` 的 `surfaces` 看段落及配對，再開啟對應的 JSON 檔。

[骨架檢查](inspect_body.py)在 Blender 讀取全部 51 根骨頭的姿勢矩陣。依每個關節在父骨頭中的原始位置計算接合誤差，也檢查骨長、抬臂、肘腕、手指和膝蓋彎曲、頸部轉動與逐格角度變化。只在整個取樣區間都貼地時，才將腳踝與預期的落腳點相比。這裡採用的角度門檻只適用於本段編舞。[座位檢查](inspect_seats.py)另在兩組坐姿的靜態落腳位置，以鞋子、腳踏和附近低矮家具的細分網格檢查相交。只檢查鞋跟、鞋身和配件對其他角色及家具的接觸，座墊和大腿之間的柔軟形變仍需目視。

[臉部檢查](inspect_face.py)在每個剪輯時間點讀取驅動後的網格，投影到頭部的正面座標。眼皮和內唇各取橫向中央 76% 的 39 個位置，量上下邊緣間距。允許眼皮閉合時的重合量為 0.1 mm。另在眨眼量不高於 0.08 且臉頰抬升不高於 0.90 時，檢查兩眼瞳孔中心是否落在各自眼瞼之間。針對 p、b、m 另外記錄雙唇最大間隙、格號和下顎控制量。下顎在每秒 25 格的時間軸上每格最多走完整行程的 38.6%。這些數字有助找出表情鍵或視線跑掉的格子，仍須從攝影機視角看片。

[鏡位檢查](inspect_lens.py)將快門開至程式允許的最大值 320 度，讀回 Blender 在每一格快門開啟、中央、關閉三個時刻計算的相機變換、焦距、對焦距離和近裁切面。用剪輯時間獨立求出 1,569 組目標值，檢查每次換機位的前後是否發生錯誤插值。實際出片各段的快門角度由 `--shutter` 決定。

`film` 依照 [timeline.py](timeline.py) 計算每個鏡位的曝光，預設把每段拆成不超過 40 格的批次。每批先生成獨立影格，驗證後才壓成 H.264。每次換鏡位都指定一個關鍵格。完成的 MP4 和同名 JSON 紀錄會寫入 `parts/`。每一批記錄拍攝程式、起始 `.blend` 場景和該段每位角色 `.npz` 動作檔的 SHA-256。同一次執行中若 Blender 需要釋放記憶體，會從該批尚未完成的格子繼續。整個程序中斷後，用相同命令重跑，可以跳過已完成且通過雜湊校驗的批次。

`verify` 會核對各批次的渲染程式、場景和動作檔雜湊，以及演員、時刻與前面 `audit` 的結果。用 ffprobe 和 FFmpeg 檢查時間戳、關鍵格、連續重複畫面和 AAC 封包，再逐格比較剪完的影片與每個片段解碼後的原尺寸 YUV。`ordered_frame_digest` 是依序串接 523 份影格 SHA-256 的二進位結果後再做一次 SHA-256，能查出漏格、重複和錯序。`movie.continuity` 另把每個鏡位亮度變化最大、相鄰畫面相差最多的格號列出來，方便逐點看片。刻意的換鏡不列入相鄰比較。輸出為 `quality.json`、兩版同拍對照 `compare.jpg`、鏡位表 `cuts.jpg` 與頭像設定和片中演員對照 `on-film.jpg`。只看電影而不做稽核時，可以先執行 `film`。若要一口氣重建試鏡、動畫和檢查資料，可使用 `all`。

多人鏡頭的幾何量大。`--ceiling` 以 GiB 指定每格完成後允許保留的記憶體用量，預設為 13.6。Linux 上設為 16 或以下的正值時，Blender 子程序會嘗試只在自身停用透明大頁，以降低重複重建加速結構時的記憶體佔用。這個開關不會修改系統設定。設為 0 會同時停用記憶體檢查和這項最佳化。快取和成片校驗在不同作業系統上仍適用，硬體、套件或渲染引擎版本不同時，逐像素結果也可能不同。

### 單獨重拍

以下示範另存低解析度測試的片段。測試時用 `--preview` 簡化網格，省略逐根細絲。完整驗證會拒絕這類片段。

```bash
bash casting/make.sh "$work" film --only 30b --parts "$work/test-parts" --preview --width 640 --spp 4 4 4 5
```

`--only` 在指定段落完成後停下。若四段都在同一個 `--parts` 目錄且參數一致，移除 `--only` 即可補完並合併。`--join-only` 只接受全部已完成的片段。改過程式、人物、動作、版型、編譯器、外部依賴或燈光時，請指定新的工作目錄或重新產生受影響的快取。`--redo` 會覆寫指定的批次。驗證自訂參數時請將同一個 `--parts` 目錄傳給 `verify`。

## 可編輯動畫場景

```bash
bash casting/make.sh "$work" export 11 19 28d 30b
```

這會生成四個獨立的 `.blend` 檔，儲存在 `scenes/`。每個檔案重開後比對鏡位起點、主角雙唇音、中間和結尾的骨架矩陣、表情、臉部網格及變形快取。開啟場景可直接滑動 25 fps 時間軸。動畫場景儲存骨架和已算好的動作、服裝以及導引髮束快取。改動大幅肢體動作後，須重新計算接觸和布料。逐根髮絲的最後一次校正、快門曝光和外部降噪由 [sequence.py](sequence.py) 出片時執行，直接按 F12 的畫面會有差異。

## 重新擬合與製版

已有的 [data](data/) 包含離線重建所需的結果。以下進階流程會更新專案中的人形、握杯、裁片和接觸資料，適合改角色比例或大幅重做服裝時使用。第一次取得原始 MakeHuman 資料需連網，來源與授權請見 [SOURCES.md](SOURCES.md)。

```bash
python3 casting/fit.py "$work/hm" --download
python3 casting/grip_fit.py
python3 casting/draft.py
bash casting/make.sh "$work" prepare
blender -b --factory-startup --python-exit-code 1 -P casting/table_fit.py -- "$work"
blender -b --factory-startup --python-exit-code 1 -P casting/key_fit.py -- "$work"
bash casting/make.sh "$work" audit
```

`fit.py` 驗證原始 Git 物件後重新分配骨架權重。`draft.py` 產生平面座標、[面積清單](data/patterns.json)和[裁片圖](data/patterns.svg)。這些版型是動畫模擬的平面靜止形，沒有加入服裝生產用的尺寸分級或車縫份。
