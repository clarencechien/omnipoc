# 乾杯クエスト｜逐指動捕與雙層裁片

[四鏡有聲版](four.mp4) · [同步對照](compare.mp4) · [設計稿與兩版女生](design.jpg) · [六人棚拍](wardrobe.jpg) · [主角全身](body.jpg) · [握杯與空手](hands.jpg) · [打字](keyboard.jpg) · [檢查資料](checks.json)

四鏡共 20.92 秒。Cycles 原生 1280 × 720，25 fps，共 523 格。沿用[前版](../mocap/README.md)的場景、鏡位、唱詞、剪接點和 AAC 音軌。同步對照的左側是前版，右側是這一版。

![六人舉杯](cast.jpg)

## 兩位女生的設計

[短髮同事原稿](../turn/refs/Bob.png)與[馬尾同事原稿](../turn/refs/Pony.png)是造型依據。這張圖把原稿、前版和新版模型放在一起。設計稿採正面立姿，兩張模型圖採同一格的舉杯動作和同一組棚燈。下方為新版起手近照。

![設計稿與模型](design.jpg)

[造型與表情程式](beauty.py)保留既有臉部控制，調整頭身比、頰部輪廓、眼眶、眼皮、眼神光、笑容和聽人說話時的側傾。短髮同事採用帶珍珠項鍊的粉色澎袖上衣和深色傘裙。馬尾同事採用金黃色針織外套和高腰寬褲。服裝全貌以第 28d 鏡站姿為準，辦公室和居酒屋的坐姿沿用原有下身調度。

![六人服裝](wardrobe.jpg)

## 手掌、指節與接觸

[手部網格和骨架](../physique/palms.py)在拇指根和小指側增加掌墊厚度，手背做出掌指關節起伏，手指補上各節的指腹和折痕。每手 19 根骨頭，包括四根掌骨與五指各三個關節。

![手心手背和持杯手](hands.jpg)

[逐指動捕](tracking.py)讀取 Ultraleap 雙手範例錄製檔。左右手各 15 條局部關節旋轉曲線，重採樣成每秒 15 格、共 43 個時間點，涵蓋 2.8 秒。六個角色共用這一段開合手勢，依慣用手與戲中動作改變相位、時長和強度。沒有為六名演員各錄一次打字或乾杯。軀幹、手臂與重心沿用[八段 CMU 動捕及雙骨 IK](../mocap/README.md)。

從動捕的四元數取得指節彎曲與側張，逐節累積在角色原有指骨上。自由手保留較大的張合幅度。打字時另解鍵面高度和各指落下時機。握杯時以杯把形狀為主，只混入少量動捕變化，再把指腹貼到握柄附近。[逐格報告](checks.json)的 local_excursion_deg 是套用權重與接觸限制前的動捕角度範圍。

![打字近拍](keyboard.jpg)

## 肩線和衣服

[六組胸腰與肩線](fabric.py)隨既有鎖骨和脊椎動作變形。降低女生的肩端，西裝調整前肩、胸腰收放和領尖，袖山接到軀幹的袖窿邊。主角兩版使用同一段身體動捕。

![主角全身比較](body.jpg)

![肩線與握杯近照](detail.jpg)

[平面裁片座標](patterns.json)以毫米記錄第 28d 鏡六人的內裡與外布輪廓。下圖只列各人的外布上身、單袖與右褲管或傘裙。裁片供動畫求解，沒有加上實體車縫所需的縫份。

![裁片排列](patterns.png)

依每組鏡頭的動態衣片量取圍度與縱向弧長，以中位數產生整鏡固定的平面版型。上身分四片，單袖與單褲管各兩片，傘裙四片。每片有獨立邊界，外布與內裡各自裁切。平面上的距離決定經緯向、斜向和跨兩排頂點的約束長度，再以相鄰裁片的成對邊界縫合。

[C++ 求解器](drape.cpp)以已穿上身的版型為初始位置。每格 4 次子步，每個子步做 4 輪約束投影。重力和慣性驅動兩層網格，跟隨骨架的衣型限制可移動範圍。內裡對身體的局部支撐面留出 1.8 mm，外布相對內裡沿對應點的法線保留 2.6 mm，接觸時分攤修正量並限制切向滑動。運算後寫回 Blender 形狀鍵。領片、鈕扣、腰帶和袖口仍附著在衣物表面。報告的 gap_mm 是求解後、袖口重採樣和渲染細分前的對應點間距。它無法保證袖子和軀幹、不同角色、非相鄰衣片或髮絲完全沒有互穿。

## 驗證及重建

[剪輯程式](edit.py)檢查 18 組角色出鏡資料，依四段動畫的原始時間軸逐手檢查 4,948 次。檢查範圍包括同手非相鄰表面、持杯手與自己的杯把和杯身。鍵盤以鍵面平面近似。輸出時逐格比對四段原始影片和成片的解碼結果，另比對前版與本版的音軌雜湊。低取樣降噪下，髮絲和細小布紋可能閃動。

以 Git LFS 取得分支中的影像與模型，安裝[前版環境](../mocap/README.md)及支援 C++17 的 g++。從 kanpai/blender/anime 執行下列命令。test 跑離線測試，fit 棚拍兩位女生，all 做全段，export 輸出四份可編輯場景，actor 單獨輸出主角。後兩項需要額外空間。

```bash
bash stitch/make.sh /tmp/kanpai-stitch test
bash stitch/make.sh /tmp/kanpai-stitch fit
bash stitch/make.sh /tmp/kanpai-stitch all
bash stitch/make.sh /tmp/kanpai-stitch export
bash stitch/make.sh /tmp/kanpai-stitch actor
```

## 動捕出處

The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217. [CMU 片段與來源](../mocap/clips.json)

Ultraleap Ltd. [UnityPlugin Hand Recorder 範例錄製檔](https://raw.githubusercontent.com/ultraleap/UnityPlugin/08ea531c78d70364ae13d3a02467bbcb6404d582/Packages/Tracking%20Preview/Examples~/Main%20Examples/Hand%20Recorder/Animation/Example%20Hand%20Recording.asset) · [HandRecorder.cs](https://github.com/ultraleap/UnityPlugin/blob/08ea531c78d70364ae13d3a02467bbcb6404d582/Packages/Tracking%20Preview/Hand%20Recorder/Runtime/HandRecorder.cs) · [Apache License 2.0](LICENSE-Ultraleap.txt)

[轉換工具](recording.py)驗證原檔 SHA-256，提取手指局部旋轉、統一四元數符號並重採樣為 [fingers.npy](fingers.npy)。這份衍生資料只包含手指關節曲線。可用 python3 stitch/recording.py 從固定版本重新匯入，亦可在命令後指定已下載的原檔。渲染不需要連線。
