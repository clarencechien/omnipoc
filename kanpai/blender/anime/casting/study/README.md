# 暖簾下的笑聲｜乾杯クエスト

[下載頁 · 五秒有聲 MP4](five.mp4) · [逐格播放器](five_player.html) · [Blender 工程](five.blend) · [修改動作與表情](STAGE.md) · [影片和幾何檢查](five.json) · [六人的設定稿與 3D 三視圖](../README.md) · [從零開始做動畫](../../../../../guide.md)

短髮的 Bob 先看向馬尾的 Pony。Pony 先笑出來，手抬向領口，Bob 才接著笑。前 40 格保留兩人的鞋子與頭頂，可以看她們的身高、肩線和重心。第 41 格切近景，看臉頰如何把下眼瞼托起來。片子取用原曲第 56.64 到 61.64 秒，兩個人演的是聽見同一件趣事的反應，沒有唱詞對嘴。

[![第 32、48、55 和 79 格，從互看到先後笑出來](contact.jpg)](five.mp4)

想看固定鏡位下的表情，也可以下載[雙人棚拍近景](../reactions.mp4)。那一段以兩個獨立鏡位分別算出 116 格，無聲，共 4.64 秒。五秒試片另有自己的攝影機和時間軸，請依照下方格號查看。

## 下載和檢查

若要修改動畫，可直接下載 [five.blend](five.blend)，用 Blender 4.3.2 開啟。這份工程在重開後比對兩人的骨架、臉部控制、攝影機和部分表面的 14 個姿勢，再逐格核對骨架投影。[工程說明](STAGE.md)也有離線打包方法。

GitHub 的 MP4 檔案頁可按 **Download raw file**。若從 Git 取得影片，在專案根目錄執行以下命令。只看原片時，下載 MP4 即可。

```bash
git lfs install --local
git lfs pull --include="kanpai/blender/anime/casting/study/five.mp4" --exclude=""
cd kanpai/blender/anime
work="$HOME/kanpai-five"
mkdir -p "$work"
python3 casting/study/check_five.py casting/study/five.mp4 --against casting/study/five.json
python3 casting/study/project_five.py "$work/kanpai-casting-five-review.html"
```

後面兩行用本機 Python、NumPy、FFmpeg 和 ffprobe。播放器也可直接從電腦開啟，讓 [姿態資料](five_pose.js)、[影片](five.mp4) 和 HTML 保持在同一個目錄。打包後的單一 HTML 可離線開啟。下載按鈕取回原畫面與配樂，骨架只在檢視時疊上。

| 時間與格號 | 檢查方式 |
| --- | --- |
| 0.00 秒，第 1 格 | 關掉骨架，看兩人的站姿。打開骨架看腳踝、髖部與肩膀 |
| 1.00 秒，第 26 格 | 打開手腕軌跡，確認前臂開始向前繞過身體 |
| 1.60 秒，第 41 格 | 換成近景，軌跡在換鏡位時重新起算 |
| 2.04 秒，第 52 格 | 放大馬尾左手，按左右鍵逐格看手腕旋轉和指尖 |
| 3.12 秒，第 79 格 | 關閉疊圖，以半速看短髮同事接著笑和馬尾轉頭 |
| 4.68 秒，第 118 格 | 看嘴角、肩膀和手的動作如何陸續停下來 |

## 從身形表到影片，差在哪裡

[把三種畫面放到近似的大小](close.jpg)後，短髮的嘴角和馬尾的下眼瞼在棚拍時就與設定稿有差別。兩人的眉毛、睫毛線和牙齒邊緣很整齊，嘴角拉高時出現相近的深色摺線。大笑時兩張臉都用了很完整的閉眼弧線，角色個性比較難從眼角、鼻翼和笑的方式分辨。看全身圖時，這些細節只占幾個像素。

![短髮與馬尾微笑和大笑時的設定、棚拍和成片](close.jpg)

### 為什麼好像沒有對上眼

[同一時間看兩人的反應](exchange.jpg)。第 42 格輪到兩人互看。第 55 格馬尾已經笑了，短髮還抿著嘴。第 68 格短髮的眼睛仍睜得很大，上唇和嘴角卻已經打開。到第 79 格，兩人的反應才交換。臉頰與眼瞼都有表情控制，但眼白、視線方向和嘴角在過渡時容易讓人覺得在擺表情。

![四個瞬間和第 36 格的視線方向](exchange.jpg)

第 36 格兩人都睜著眼。短髮眼睛的控制方向由舞台正前方向右偏 37.8°，同事在 88.6°。馬尾由正前方向左偏 37.8°，對方在 91.4°。計入高度後，兩人的控制方向與連到同事雙眼中心的方向分別差 50.9°、54.0°。

這裡用角色頭部和兩眼控制器的旋轉，取兩眼方向的平均。橢圓形角膜和傾斜的眼窩會改變投影。數字只能用來檢查走位，無法直接量出觀眾看見的視線。兩人面向觀眾並排站，側轉的空間很小。要讓她們像真的在對話，可以調整一前一後的位置，先轉胸口和頭，最後才由眼球補足視線，避免把虹膜推到眼角。

### 為什麼手能抬起來，身形卻顯得僵

[身形和站姿比較](standing.jpg)依每個人的髮頂到鞋底等比縮放。設定與棚拍採正面，棚拍用正交鏡頭和原始站姿。成片的兩人朝內轉約 9°，用 49 mm 透視鏡頭，重心、手臂和腳的相對位置已經改變。肩寬、身高和頭部使用相同的[角色尺寸](../sizing.py)。

![第 1 格和第 36 格同高對照與三維動作量](standing.jpg)

從第 1 格到第 36 格，馬尾的左手腕升高 28.8 cm，左肩關節升高 1.3 cm。頭轉了 19.2°，胸廓轉了 6.0°。彎肘本來就能把手抬高，單憑這兩個高度無法判斷關節有錯。值得看的是手腕靠近衣領時，肩線、衣料和肋骨的反應是否連得起來。數值取自 Blender 世界座標。量肩膀用的是上臂骨起點，沒有把攝影機的推移算進去。

### 重做上述檢查

[逐格資料](staging.json)包含兩人各 125 格的位移、轉角、視線和表情控制量。[量測程式](staging.py)只建立骨架和臉部，重算後會把 14 個骨頭的起點投影到兩個鏡位，逐格比對[影片的關節紀錄](five_pose.js)，允許四捨五入造成 0.05 像素的差別。[對照圖程式](match.py)從已發布的影片和試鏡圖取格，不做美化、變形或臉部重繪。

```bash
blender -b --factory-startup -t 2 --python-exit-code 1 -P casting/study/staging.py -- "$work/staging.json"
python3 casting/study/match.py "$work/staging.json" "$work/boards"
```

## 這一段怎麼拍

- [five.py](five.py) 用角色的 51 根骨頭和同一套身形建立兩個人。先定足點、骨盆轉移和脊椎方向，再用兩段式 IK 解腿與手臂。把前臂旋轉分到兩根骨頭，手指按各自的曲線彎曲。[表演](duet.py)的 116 個姿勢重新取樣至 125 個時間點，每格都由 Cycles 重新曝光。
- 服裝用 [Casting 的裁片和蒙皮](../suitroom.py)。右手落下的時候，先調整腕部目標，讓手掌從裙襬或褲腿前方繞過。抬左手時，用[幾何節點](../contact.py)把捲袖往前臂表面外推。這支試片沒有執行四段正片的整套雙層布料求解，也沒有套用一段新錄的真人逐指動捕。
- 髮束運動和 [細絲接觸](../wisp.py)在 CPU 計算，場景光線、材質、反射和景深用 Cycles 計算。居酒屋外的木格、暖簾、燈籠與吧檯都是場景幾何。
- [inspect_five.py](inspect_five.py) 在實際的 125 個時刻檢查細分後的前臂和手、同側皮膚自相交、左右手臂互相穿越、指定衣片和袖口，也記錄鞋底到木板平面的距離。測試範圍見報告中的 `checks`，沒有涵蓋每個配件或相鄰兩格之間的連續運動。
- 兩人的 48 組配對共 6,000 次檢查都未發現三角形相交。兩人的手和前臂在世界座標 X 軸的最小間隔為 35.69 mm。鞋底各部位的最低點距木板平面約 0.24–0.57 mm。這些數值用來找穿插或腳底飄移，不代表動作的美感。
- [project_five.py](project_five.py) 從 Blender 計算完成的關節兩端取得世界座標，再透過同一台動畫攝影機投影到畫面。骨架透視顯示，即使有衣服擋住也能看見。腳踝數值是相鄰兩格的最大位移，與 IK 解算結果到目標的距離分開記錄。

## 這次拍攝的實測

[紀錄](five.json)對應一張 NVIDIA L40S、CUDA、Blender 4.3.2。Cycles 使用自適應取樣，每像素上限 48 次。兩位演員的髮型分別有 9,985 與 11,214 根細絲，125 格共檢查 122,157,700 個候選配對。接觸求解後，指定配對未量到超過 1 微米的殘留相交。這項統計限於髮絲求解器檢查的配對。

| 作業 | 耗時 |
| --- | ---: |
| 建立場景與角色，預先計算髮束運動 | 65.94 秒 |
| 第一格，包含暖機 | 24.48 秒 |
| 第 2–40 格的全身鏡 | 每格平均 10.49 秒 |
| 第 41–125 格的近景 | 每格平均 10.75 秒 |
| Blender 全程，包含上述項目和啟動、結束 | 23 分 35 秒 |
| 加上容器內的影片編碼 | 23 分 38 秒 |
| 從送出修正版到收檔並停止 | 28 分 09 秒 |

每兩秒觀察一次顯示卡，707 次中有 92 次觀察到非零 GPU 使用率，最高 100%，最高記憶體用量 4,264 MiB。這是間隔取樣，不能推算整段影片有多少時間花在繪圖核心。每格時間還包含執行骨架、組裝場景、細絲接觸、資料搬移與輸出。

## 本機重建

以下命令接續上面的目錄和 `work`。先照 [建置說明](../BUILD.md#環境)安裝本機依賴，並使用有寫入和執行權限的工作目錄。以下輸出路徑要是新的，避免蓋掉前一輪。

```bash
blender -b --factory-startup -t 4 --python-exit-code 1 -P casting/study/inspect_five.py -- "$work/surfaces.json"
blender -b --factory-startup -t 2 --python-exit-code 1 -P casting/study/project_five.py -- "$work/new_pose.js" --project
blender -b --factory-startup -t 4 --python-exit-code 1 -P casting/study/five.py -- --work "$work" --out "$work/stills" --frames 1 36 52 79 125 --width 640 --samples 8
```

若改過動作，打包時要用新算出的關節資料和相同版本的影片。重新渲染後即使參數相同，因平台、取樣和編碼器不同，檔案雜湊也可能不同。

### 同五格的 CPU 與 GPU 耗時

本機用 AMD EPYC 9V74，容器限制為四個邏輯 CPU 的運算量，Blender 開四個執行緒。兩邊都使用 Blender 4.3.2、同一場景及表演、原生 1280 × 720、每像素最多 48 次取樣和逐根細絲接觸。[五格實測資料](pace.json)可以逐格對照 [GPU 紀錄](five.json)。

| 影格 | 本機 CPU | Modal L40S | 本機耗時 ÷ Modal 耗時 |
| --- | ---: | ---: | ---: |
| 第 1 格，含首次曝光準備 | 138.40 秒 | 24.48 秒 | 5.65 |
| 第 2 格，全身 | 103.35 秒 | 9.82 秒 | 10.52 |
| 第 36 格，全身 | 107.97 秒 | 10.32 秒 | 10.47 |
| 第 52 格，馬尾大笑 | 122.60 秒 | 10.66 秒 | 11.50 |
| 第 79 格，短髮回應 | 107.30 秒 | 10.71 秒 | 10.02 |

建場分別花 67.98 和 65.94 秒。暖機後四格加總，本機用時為 Modal 的 10.63 倍。按鏡長加權並算入建場與第一格，本機完成 125 格**估計**要 3 小時 54 分 58 秒，Modal **實測**算圖 23 分 35 秒。包含雲端編碼和檔案回傳，等到影片落地用了 28 分 09 秒。以上只計成功交付的這次運算。早先一次算完後回傳中斷，修改了手和袖口之後重新拍攝。

這是兩種製片環境的比較。CPU 使用 Debian 版 Blender、外部 Open Image Denoise 和 JPEG，雲端使用官方 Blender、CUDA、內建降噪與 PNG，CPU 分配也不同。每格計時包含該姿勢的資料準備、渲染和寫檔。多人場景和 1080p 需要另外測量。

### 在自己的電腦上測同一段

[速度比較程式](pace.py)只讀本機的五張照片和時間紀錄。比較時不需要 Modal 帳號、金鑰或再次啟動 GPU。下列命令會在一個新的資料夾拍攝第 1、2、36、52、79 格。使用同一份模型，開啟髮絲接觸，維持 1280 × 720、取樣上限 48。

```bash
mkdir "$work/cpu"
blender -b --factory-startup -t 4 --python-exit-code 1 -P casting/study/five.py -- \
  --work "$work" --out "$work/cpu" --width 1280 --samples 48 \
  --frames 1 2 36 52 79 > "$work/cpu/log" 2>&1
python3 casting/study/pace.py "$work/cpu"
```

先逐格比較五次曝光各花幾秒，再分別對全身和近景取平均。整段的估算方法是把建場、第一格、39 格全身與 85 格近景加在一起。暖機後每種構圖只抽了兩格。換成六個人圍桌碰杯，或改用 1080p，都應重新測量。GPU 版另外包含的編碼與傳輸時間可以在上表核對。

## 選用 Modal

試拍使用 Modal Python SDK 1.7.1、官方 Blender 4.3.2、單張 L40S、上限 6 個實體 CPU 核心及 24 GiB 記憶體。執行前先確認[費率](https://modal.com/pricing)和預算。GPU 工作最多 2,100 秒（含影片回傳），逾時就丟棄該次未完成的結果。此限制適用於一次執行，重跑會另計費。首次建立映像檔也可能產生成本。

下列指令只打包 [指定的程式和模型資料](modal_five.py)並列印檔案大小與 SHA-256，不會啟動工作。

```bash
python3 -m pip install 'modal==1.7.1'
python3 casting/study/modal_five.py
```

要啟動一次**計費**試拍，在本機設定 Modal CLI 的憑證，或從環境的 Secrets 讀入 `MODAL_TOKEN_ID` 與 `MODAL_TOKEN_SECRET`。勿把憑證寫進程式或版本庫。這一版使用 Modal SDK 的 v1 Sandbox 串流，映像檔在建立時下載 Blender 並核對官方 SHA-256。工作容器關閉對外連線，只接收列入清單的程式和資料。影片使用一次性密碼加密回傳。每組最多 96 份，每份最多 1,440 位元組，檢查後補傳缺少或不完整的部分。完成後再核對整檔 SHA-256。原曲留在本機。

```bash
python3 casting/study/modal_five.py --render "$work/silent.mp4" --samples 48
```

完成後，在本機選擇原曲檔，執行以下命令。若沒有原始 MP3，省略 `--audio` 可讀取 [720p 分鏡版](../../../../results/gpt-image/mv/kanpai-quest-mv-720p.mp4) 的音軌，需先下載對應的 Git LFS 檔。音訊經過短漸入和漸出，影片直接複製，檢查時會逐格比對解碼畫面。工作目錄中的 `silent.jsonl` 含有工作識別碼，公開版只保留篩選後的統計。

```bash
python3 casting/study/finish_five.py "$work/silent.mp4" "$work/with-song.mp4" --audio "/path/to/乾杯クエスト (Kanpai Quest).mp3"
python3 casting/study/check_five.py "$work/with-song.mp4" --negative "$work/silent.mp4" --surfaces "$work/surfaces.json" --save "$work/report.json"
python3 casting/study/project_five.py "$work/review.html" --movie "$work/with-song.mp4" --track "$work/new_pose.js"
```
