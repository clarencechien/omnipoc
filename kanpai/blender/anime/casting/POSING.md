# 乾杯クエスト｜六人擺姿用 Blender 工程

可以單獨生成一位角色，也可以一次生成六個獨立的 `.blend`。每人有自己的臉部、髮型、服裝、鞋子與人體比例。這套工程供擺姿和看轉面，動捕、布料模擬和運鏡的動畫工程另由專案中的 `export.py` 生成。

## 建立角色

用 Blender 4.3.2 測試。解壓縮後，在 `rigs.py` 所在資料夾開終端機。若 `blender` 不在 PATH，請以 Blender 執行檔的完整路徑取代。這個步驟會以背景模式開新場景，不需要另外裝外掛、登入或下載人體資料。

只建兩位女生，存進新的 `my-cast` 資料夾，然後重新開啟檔案測試控制器。

```bash
blender -b --factory-startup --python-exit-code 1 -P rigs.py -- ./my-cast Bob Pony --check
```

一次建立全部六人。

```bash
blender -b --factory-startup --python-exit-code 1 -P rigs.py -- ./my-cast --check
```

| 檔名 | 角色 | 辨識特徵 |
| --- | --- | --- |
| Bob.blend | 短髮 | 圓弧短髮、珍珠、粉色澎袖上衣、八片裙 |
| Pony.blend | 馬尾 | 高馬尾、花形耳環、黃色羅紋針織衫、寬褲 |
| Lead.blend | 主角 | 深框眼鏡、深藍西裝、紅色斜紋領帶 |
| Junior.blend | 後輩 | 蓬鬆捲髮、駝色外套、開領襯衫 |
| Senior.blend | 前輩 | 銀髮、圓眼鏡、酒紅色西裝 |
| Host.blend | 店長 | 短髮、頭巾、交領上衣和圍裙 |

`--draft` 可產生比較輕的版本。`--bones` 只測骨架和位移，不存角色檔。要保留自己的修改，請存成不同的檔名，或在下一次建置時指定新目錄。

## 在 Blender 裡擺姿

1. 開啟一個生成的 `.blend`。左上角的工作模式選 **Pose Mode**。藍色是角色的左側，紅色是右側。**Armature Data → Bone Collections** 可以分開顯示目標、脊椎、手臂、雙腿和手指。
2. 先把 **Reach Wrist.L** 的圓形控制器往前、往上移一小段，手肘會跟著彎。在 **Pose Mode** 用 G 移動圓圈，R 旋轉掌心。**Reach Foot** 用法相同。移動菱形的 **Pole** 可以改變手肘或膝蓋的朝向。
3. 選取 **Skeleton**，到 **Object Properties → Custom Properties**。將 `Wrist_ik_L` 從 1 調到 0，可由左手 IK 切換為逐節 FK。其他三個控制項對應右手和左右腳。轉動 `Finger.1.1.L` 到 `Finger.5.3.L` 可調整左手五指，每指三節。右手以 `.R` 結尾。
4. 在同一區調整臉部。試著把 `jaw` 調到 0.85、`smile` 調到 0.9、`cheek` 調到 0.8，再把 `blink` 從 0 拉到 1。眉毛用 `brows`，嘴形圓扁用 `round` 和 `wide`，眼神用 `look_x` 和 `look_up`，左右差異用 `asym`。滑鼠停在數值上按 I 可插入關鍵格。
5. 按數字鍵盤的 1、3、Ctrl+1 看正、側、背面。按 0 看攝影機，F12 以 Cycles 算圖。髮絲和服裝的靜態造型會跟隨骨架。大幅改動姿勢後，請檢查領口、袖口和頭髮，原片的接觸解算只針對原片的演出。

`--check` 會把姿勢檔存檔重開，檢查 51 根變形骨、8 根控制骨、四條 IK 鏈的靜止與移動誤差、表情和 FK 切換。測試動作留在記憶體，存下的檔案仍是正立起始姿勢。

## 資料來源

角色為《乾杯クエスト》原創設計。擬合的身體四邊面、關節中心和權重來自 [MakeHuman Community](https://github.com/makehumancommunity/makehuman/tree/a8bc2d54ff0ac92e78ff71431b1023eda42bf482/makehuman/data) 的 `base.obj`、`default.mhskel`、`default_weights.mhw`。三份原始資料皆採 [CC0](https://creativecommons.org/publicdomain/zero/1.0/)，原作者為 Data Collection AB、Joel Palmius、Jonas Hauquier。各角色的比例、骨架重分組和權重已在 `fit.npz` 內，建立角色無需連網。

[完整動畫工程、演算法出處與四鏡影片](https://github.com/clarencechien/omnipoc/tree/codex/kanpai-native720/kanpai/blender/anime/casting)
