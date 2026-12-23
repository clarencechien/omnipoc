# 乾杯クエスト　走路試演

本包提供兩鏡、五人、六段骨架動畫。每段有 51 根骨骼，包含手部與手指，保留鏡頭中的根節點移動。沒有角色網格、材質、臉部表情、布料、毛髮、模型權重或音樂。

- `23-Lead.bvh` 為河岸提包與收步，116 格。
- `30a-*.bvh` 為五人離店，每段 72 格。把五個檔案匯入同一場景即可保留隊形。
- `23-case.json` 是每格公事包的世界變換。採 Blender Z 向上、單位公尺、4×4 矩陣左乘齊次列向量。原點在握把中心。可搭配專案的 `quest/line.py` 中的 `bag()` 使用。
- `blender-check.json` 記錄 Blender 4.3.2 讀回六份 BVH 後的誤差。逐格核對 51 根骨骼的起點、旋轉和 10 個指尖骨端點。手腕扭轉另列，角度單位為度，位置單位為毫米。這是檔案轉換誤差，無法衡量真人相似度。

## 匯入

Blender 設為 25 fps，從第 1 格匯入。BVH 單位公尺，縮放 1，Forward 選 -Z，Up 選 Y，旋轉模式 Quaternion。不要自動移除根節點平移。其他骨架需重定向，尤其肩膀、手腕與各節手指。控制器改變後請重做腳底和道具接觸檢查。

## 來源與用途

這六段是《乾杯》原有 CMU 動作、人工分鏡設計、MotionBricks SOMA 插補、握把與腳部約束的混合結果。RGB MoCap 用於 BVH 輸出。GEM-X 的影像反推是另一項測試，沒有混入這六段。沒有使用 NVIDIA 限內部評估的 BVH / CSV 範例。

- The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217. BVH conversion by Bruce Hahne. [Usage rights](https://github.com/una-dinosauria/cmu-mocap/blob/09a07f54f3bbb58797325f009282d0b2048a2871/READMEFIRST.txt#L169-L183).
- 手指素材取自 Ultraleap Ltd. 的 [Example Hand Recording](https://github.com/ultraleap/UnityPlugin/tree/08ea531c78d70364ae13d3a02467bbcb6404d582)。本專案已抽取、重採樣、重定向並修改指節和握把接觸。請保留附帶的 Apache 2.0 聲明。
- [MotionBricks SOMA](https://github.com/NVlabs/motionbricks/blob/54fc563aeaaf819a753d72cc9fdc6713989cdd43/docs/soma_model.md) 權重依 NVIDIA Open Model Agreement 使用。中立關節軸取自 [NVIDIA SOMA-X](https://huggingface.co/nvidia/SOMA-X)，骨架與輸出已轉為《乾杯》角色的尺寸及座標。
- 通道輸出採用 [RGB MoCap](https://github.com/toyxyz/toyxyz_RGBMocap/blob/02d07f104cec54d2896d242fb2f6acb262263ecd/mocap/source_bvh.py) 的 MIT 程式，隨包保留說明與授權。
- 這些來源條款各有適用範圍。對外發行前應再確認專案權利人對角色、成片、配樂和素材包的授權。這個說明不另授予第三方轉售本專案資產的權利。
