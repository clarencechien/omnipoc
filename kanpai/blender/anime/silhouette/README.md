# 乾杯クエスト｜身形與手勢

[四鏡有聲版](four.mp4) · [六人舉杯](cast.jpg) · [主角動畫工程](Lead.blend) · [站姿比較](body.jpg) · [手勢近拍](hands.jpg) · [逐格檢查](checks.json)

[主角舉杯 · 重心與收手調整](motions/performance.mp4) · [六段現成動作](motions/actions.mp4) · [動作人偶 Blender 工程](motions/Actions.blend) · [主角舉杯與原始動作慢放](motions/compare.mp4) · [GLB 與動作轉移說明](motions/README.md)

四鏡沿用[上一版](../physique/README.md)的鏡位、節奏和原曲音軌。居酒屋、辦公室、六人舉杯和雪夜合計 20.92 秒，共 523 格。Cycles 直接渲染 1280 × 720，再按 25 fps 剪接。

![六人一起舉杯](cast.jpg)

## 身形與站姿

![主角原稿和兩版斜側面](reference.jpg)

左圖取自[原始三視圖](../turn/refs/Lead.png)。中、右圖是第 28d 鏡的第 54 格，從前後兩版 Blender 工程用相同機位與棚燈重拍。原稿與模型的姿勢和角度不同，適合看比例、輪廓和衣長。比較動作請看下圖。

![起手與抬杯的兩組前後對照](body.jpg)

六人分別設定腰、胸、上臂、褲管和站距。站姿調整髖、膝、踝骨位置，讓鞋跟保留原來的高度。主角收窄外套下襬，加高襯衫領座，減少膝部突然縮細的落差。西裝角色和店主使用沿鞋楦切面建立的鞋面、沿條與鞋底。上臂到前臂沿手肘弧線轉向，袖口和襯衫使用同一個腕部截面。

保留前版的眼、鼻、嘴、髮型和演唱控制。頭部整體寬度略收，配合肩寬的調整。動作仍由骨架、布點解算與校正形態鍵驅動。衣料細褶和皮下組織細節仍是近似形變。

## 虎口與手指

![同一格在四個視角下的手部近拍](hands.jpg)

每手沿用 19 根掌指骨和 1,680 個控制頂點。掌根和手腕隨前臂朝向過渡，掌指關節排成橫弧，四指各有不同長度和放鬆角度。指節使用平滑的曲線切線帶動皮膚截面，避免手指轉彎時截面翻轉。握杯時以實際杯把形狀限制指腹位置。坐著向前碰杯時，拇指根據手腕角度再做一次展開校正。

下載 [Lead.blend](Lead.blend) 後，以 Blender 4.3.2 開啟，空白鍵播放第 28d 鏡 162 格的原始動作。停在第 64 格可與手部近拍對照。要看骨架，開啟「顯示疊加層」，選取 `Rig.Lead` 並切到 Pose Mode。試看 `Thumb.1.R`、`Index.2.R`、`Little.3.L`。此檔包含人物、杯子、棚燈和相機，沒有音軌。動畫已逐格寫入，大改姿勢後需要重算接觸。

## 檢查範圍

[表面檢查程式](../physique/clearance.py)在每個原始動作格讀取骨架變形及細分後的網格。先排除共用頂點的相鄰面，再檢查同一隻手的表面是否互相穿過。握杯手另外檢查自己的杯把、杯身及杯子附屬物。這項檢查不涵蓋兩人之間、手和衣服之間或所有衣片的碰撞，也不評分姿勢是否自然。

[報告](checks.json)的 `intersection_frames` 按角色和左右手列出發生相交的原始格號。`self` 指同一隻手的表面，`handle` 指杯把，`glass` 包含其餘杯子零件。空陣列表示該項沒有記錄到交叉。打字時另外量測左右手沿鍵盤橫向的最小間隔。最後再核對輸出鏡頭、演員和每格時間，完整解碼有聲版並比對音軌雜湊。

## 重建

先用 Git LFS 取得大型檔案。從 `kanpai/blender/anime` 目錄執行。需要 Blender 4.3.2、Python 3、Pillow、NumPy、[oidn 0.2.1](../native/README.md)、Noto Sans CJK、FFmpeg 和 ffprobe。外部 Python 必須可匯入 `oidn`。沿用 [Atelier 場景](../atelier/shots/)和[六人頭模](../company/heads/)。`THREADS` 可指定 Blender 的執行緒數，預設為 4。

```bash
# 先試算兩個輸出格
blender -b -t 4 --python-exit-code 1 -P physique/perform.py -- /tmp/kanpai-shape/film 28d fitted audit 1 50

# 主角工程、逐格檢查、兩版棚拍
bash silhouette/make.sh /tmp/kanpai-shape gallery

# 另存四個可編輯場景
bash silhouette/make.sh /tmp/kanpai-shape export

# 重新產生全部內容
bash silhouette/make.sh /tmp/kanpai-shape all
```

`library` 只做主角工程與驗證，`film` 建立主角工程及四鏡，`edit` 從同一工作目錄重剪。主角工程放在工作目錄的 `studio/Lead.blend`，分鏡和記錄放在 `film/`。對照圖、影片和報告輸出到本目錄。單格試算和正式成片的樣本數不同。成片近景 3 樣本、遠景 2 樣本，配合 Open Image Denoise，細節和高光仍可能閃動。
