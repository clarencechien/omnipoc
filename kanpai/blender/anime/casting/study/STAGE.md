# 暖簾下的笑聲｜可編輯的 Blender 工程

在 GitHub 的 [five.blend](five.blend) 檔案頁選 **Download raw file**。請使用 Blender 4.3.2 開啟下載的工程。場景中有短髮和馬尾兩位同事、衣服、居酒屋門面、照明和攝影機。工程內含表情與全身動作、袖口的接觸修正和髮束運動。原曲剪輯、逐格細絲自碰撞與影片降噪由出片程式處理。

如果用 Git 下載，可以在專案根目錄取回這個檔案。

```bash
git lfs pull --include="kanpai/blender/anime/casting/study/five.blend" --exclude=""
```

## 看表演

打開工程時預設使用攝影機視角。以方向鍵逐格查看，或在時間軸輸入格號。電腦來不及顯示高密度髮絲時，先看以下姿勢。

| 格號 | 看哪裡 |
| --- | --- |
| 1、12 | 全身重心與短髮同事的右手。手掌要避開裙子 |
| 26 | 眼神和轉身的先後，馬尾抬左手 |
| 40、41 | 從 49 mm 全身鏡切換為 71 mm 近景 |
| 52 | 馬尾同事笑開，前臂與捲袖距離最小的一段 |
| 79 | 短髮同事跟著笑，兩人肩頸節奏錯開 |
| 118、125 | 兩人的嘴角、眼神和手勢逐漸放鬆 |

在大綱視圖搜尋 `Expression Pony` 或 `Expression Bob`，進入物件的自訂屬性，調整視線、眼瞼和笑意。要改關節，搜尋 `Skeleton | Bob` 或 `Skeleton | Pony`，切換到姿勢模式並開啟覆疊顯示。每人有 51 根變形骨。這份工程保留 125 格表演的關鍵格，若需要直接拉手腕的控制器，請另用[自由擺姿版](../POSING.md)。

髮束快取與既有動作配合，若重寫動作，先重算接觸再出片。要看手腕目標、兩段式 IK 與手指彎曲的計算，請看 [five.py](five.py) 中的 `blocking`。要看動作怎麼轉為 Blender 曲線，請看 [stage_five.py](stage_five.py) 的 `retime`。

## 從原始碼重建

請先備妥 Blender、Python 和 C++17 編譯器，細節見[環境](../BUILD.md#環境)。從 `kanpai/blender/anime` 目錄開始，使用一個可寫入、可執行的工作目錄和新的輸出檔名。

```bash
work="$HOME/kanpai-five"
mkdir -p "$work"
blender -b --factory-startup --python-exit-code 1 -P casting/study/stage_five.py -- "$work/test.blend" --solve "$work" --guides "$work/guides" --check
python3 casting/study/pack_five.py "$work/kanpai-five.zip" --guides "$work/guides"
```

上一段指令會做出工程和[離線重建包](pack_five.py)。離線包已帶有兩人的髮束快取，收件人解壓縮後只需 Blender。從解壓後的 `kanpai-five` 目錄執行下列命令。

```bash
blender -b --factory-startup --python-exit-code 1 -P study/stage_five.py -- Kanpai.blend --check
```

`--check` 會先記錄原始攝影機、骨架、表情、衣袖、前臂與髮束的狀態，儲存並重開工程後比對 14 個姿勢。之後在全部 125 格重新投影兩人骨架兩端，比對 [five_pose.js](five_pose.js) 裡四捨五入到 0.1 像素的座標。若有意變更動作或攝影機，需要先用 [project_five.py](project_five.py) 的 `--project` 產生相應的資料。
