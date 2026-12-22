# 乾杯クエスト　素材、演算法與授權

## 角色設計

六位角色沿用本專案的[頭像設定](../atelier/references/heads.png)、[群像](../atelier/references/cast.png)和[三視圖](../turn/refs/)。新增一張 [GPT Image 表情設定原圖](ref/expressions.png)，補齊兩位女生正視微笑、正視張嘴與轉頭大笑時的眼瞼、嘴角和輪廓。圖像用於設計和對照。片中的臉、髮、衣物均有三維幾何，沒有把參考圖貼在角色正面。

## 可重用的資料

### 招手試拍與手指動作圖鑑

[Quest 的招手試拍](quest/lab/)採用 Humanoit 的眼神、charbaby 的輪廓擬合、Mesh2Hair 的髮絲追蹤和 Handcraft 的手指動畫。這裡的四個模組以各自的 [Git 版本和檔案雜湊](quest/lab/upstream.json)為準。[使用範圍與授權原文](quest/lab/NOTICES.md)區分了 Humanoit 的程式與素材，亦說明 Mesh2Hair 外掛和編輯器的授權差異。[離線圖鑑](quest/lab/hands.html)含重新取樣的手勢資料，檔案中保留 Handcraft 的著作權、MIT 與 NOTICE。

### MakeHuman

[MakeHuman Community](https://github.com/makehumancommunity/makehuman/tree/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/makehuman/data) 的三份資料各自標記為 [CC0](https://creativecommons.org/publicdomain/zero/1.0/)。原始著作權人為 Data Collection AB、Joel Palmius、Jonas Hauquier。基礎人體與骨架標示 2020，權重標示 2021。

| 固定版本的資產 | Git blob | 此處用途 |
| --- | --- | --- |
| [base.obj](https://github.com/makehumancommunity/makehuman/blob/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/makehuman/data/3dobjs/base.obj) | `d26635e9326e3cca30778fd7b9c00062b03cce09` | 身體四邊面拓撲，含手腕、掌墊和指節 |
| [default.mhskel](https://github.com/makehumancommunity/makehuman/blob/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/makehuman/data/rigs/default.mhskel) | `b02cbecae00143856410d7561adf006d83bf9b3e` | 原始關節與指骨的解剖位置 |
| [default_weights.mhw](https://github.com/makehumancommunity/makehuman/blob/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/makehuman/data/rigs/default_weights.mhw) | `66185806afacf87749be8e5cf6dbf66496b2a6b0` | 重新分組、平滑與收斂後的蒙皮權重 |

[fit.py](fit.py) 先驗證上述 Git 物件，再依六份人體比例校正關節、肢段和手掌，結果存於 [fit.npz](data/fit.npz)。頭部由 [face.py](face.py) 的分區曲面構成。沒有打包 MakeHuman 應用程式。

### 身體和逐指動作

The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.

[CMU Graphics Lab](http://mocap.cs.cmu.edu/) 的八段真人動作，由 Bruce Hahne 轉為 MotionBuilder BVH，取自 [una-dinosauria/cmu-mocap](https://github.com/una-dinosauria/cmu-mocap/tree/09a07f54f3bbb58797325f009282d0b2048a2871)。參閱[資料庫使用說明](https://github.com/una-dinosauria/cmu-mocap/blob/09a07f54f3bbb58797325f009282d0b2048a2871/READMEFIRST.txt)、[片段清單及雜湊](../mocap/clips.json)及[轉換後的關節中心](../mocap/centres.npz)。[動作抽取](capture.py)保留前版的動捕配對與取樣時序，新骨架另解肩、肘、腕、髖、膝、腳掌和道具接觸。

手指沿用 Ultraleap Ltd. [UnityPlugin 的雙手錄製範例](https://raw.githubusercontent.com/ultraleap/UnityPlugin/08ea531c78d70364ae13d3a02467bbcb6404d582/Packages/Tracking%20Preview/Examples~/Main%20Examples/Hand%20Recorder/Animation/Example%20Hand%20Recording.asset)及其 [Apache 2.0 授權](../stitch/LICENSE-Ultraleap.txt)。[匯入程式](../stitch/recording.py)提取指節旋轉、校正四元數符號及重採樣，留下[雙手軌跡](../stitch/fingers.npy)。[handpose.py](handpose.py) 依角色手型、節拍和接觸目標調節。六人共用 2.8 秒素材，沒有另錄六組特定演出。

## 實際使用的函式庫

- [libigl](https://github.com/libigl/libigl) 的 [Python bindings 2.6.3](https://pypi.org/project/libigl/2.6.3/) 用於離線製版與人體擬合。[fit.py](fit.py) 以餘切拉普拉斯矩陣、Voronoi 質量矩陣和 ARAP 鬆弛關節周圍的網格。[draft.py](draft.py) 以二維 ARAP 展平衣片並量測三角形面積。成片讀取計算結果，可離線重建。
- [Blender 4.3](https://docs.blender.org/manual/en/4.3/) 負責骨架、蒙皮、變形鍵、Geometry Nodes、髮絲和 Cycles。外部程序透過 [oidn 0.2.1](https://pypi.org/project/oidn/0.2.1/) 呼叫 [Intel Open Image Denoise](https://github.com/RenderKit/oidn)，以 Cycles 同次取樣的線性色彩、反照率及法線降噪。FFmpeg 用於 H.264 編碼和原音軌封裝。

## 另外示範的 IK 工具

[從零開始的練習](../../../../guide.md#左手練習)在 Blender 4.3.2 內呼叫內建 Rigify。[Basic Human](https://github.com/blender/blender/blob/v4.3.2/scripts/addons_core/rigify/metarigs/Basic/basic_human.py) 和 [Rigify 四肢實作](https://github.com/blender/blender/blob/v4.3.2/scripts/addons_core/rigify/rigs/limbs/limb_rigs.py) 的授權標示為 GPL-2.0-or-later。[範例程式](study/ik_example.py)在本機產生測試骨架，記錄目標與腕骨的距離，以及上臂和前臂的長度變化。[圖中兩個視角](study/reach.svg)來自解算後的關節位置，臂長各自正規化。[真人抬手練習](../../../../guide.md#真人抬手練習)讓兩套 IK 讀取同一段 CMU 22_13。其[正面和側面對照](study/arm.html)內嵌七副骨架的肩、肘、腕相對位置。若變更模型比例，在 `kanpai/blender/anime` 執行 `blender -b --factory-startup --python-exit-code 1 -P casting/study/pole_data.py`，可從原始動捕重算並更新這份網頁的資料。專案沒有附帶整套 Rigify。六人擺姿使用 Blender 原生的 [IK 約束](rigs.py)，四鏡的角色使用 [雙骨求解](joints.py)。

## 讀過實作後採用的方法

- [PositionBasedDynamics 的 XPBD 距離約束](https://github.com/InteractiveComputerGraphics/PositionBasedDynamics/blob/10a70bc146a97873dc3c8fef372f5217e010542e/PositionBasedDynamics/XPBD.cpp#L13-L57)及 Macklin、Müller、Chentanez（2016）的 [XPBD 論文](https://doi.org/10.1145/2994258.2994272)。[cloth.cpp](cloth.cpp) 依柔度和子步時間累積拉格朗日乘數，另處理裁片邊界、裡布與外層之間的滑動、支撐面和接觸。
- [AMD TressFX 的髮束模擬](https://github.com/GPUOpen-Effects/TressFX/blob/ba0bdacdfb964e38522fda812bf23169bc5fa603/src/Shaders/TressFXSimulation.hlsl#L601-L824)與[跟隨髮絲更新](https://github.com/GPUOpen-Effects/TressFX/blob/ba0bdacdfb964e38522fda812bf23169bc5fa603/src/Shaders/TressFXSimulation.hlsl#L979-L1008)。[wisp.py](wisp.py) 和 [strand.cpp](strand.cpp) 採用隨頭部運動的座標、抑制急加速、恢復局部曲率與整束外形的做法，另在 CPU 上對實際送進 Cycles 的髮絲做分段接觸求解與複查。

後兩項供演算法對照。專案自行實作 C++ 求解器，沒有移植兩個專案的原始碼，也不需安裝其引擎或 GPU 著色器。

## 音樂與時間

配樂為使用者提供的《乾杯クエスト (Kanpai Quest)》。[剪輯程式](deliver.py)從[上一版四鏡](../stitch/four.mp4)複製已剪好的 AAC 封包，影音時間沿用 [voice.py](../voice.py)。[verify.py](verify.py)會解碼整段畫面、檢查剪接點與時間戳，並對照前後音訊雜湊。
