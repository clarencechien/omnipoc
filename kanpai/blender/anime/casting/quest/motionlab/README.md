# 乾杯クエスト ｜ 動作和西裝試拍

[製作指南與商用注意事項](../../../../../../guide.md#哪些工具值得用) · [全曲和雙語歌詞](../README.md) · [六段 BVH 動作](kanpai-walk-bvh.zip) · [三欄骨架檢視器](kanpai-walk-rig.html)

**先看原片出問題的那一格。** 肩膀的形狀、拍手的接觸、走路的節奏和布料的反光，各有不同的控制方式。下列檢視器可在 GitHub 點「Download raw file」下載後離線開啟。所有測試都使用《乾杯》自己的角色。原版全曲和下列實驗分開保存。

[臉部控制與影像回推，12.16 秒](kanpai-face-readback.mp4) · [臉部測試方法](#用-gnm-量眼瞼和嘴唇)

## 跳起來乾杯的六人對照

[**第 21 鏡 · 九秒雙語片段**](kanpai-sweep-raise.mp4) · [**第 56 格逐人對照**](kanpai-sweep-six.jpg) · [空手、前臂與落地](kanpai-sweep-raise.jpg) · [肩胛、桌沿與鞋底的做法和檢查](sweep.md)

第 21 鏡在全曲 01:48.36 至 01:57.36。注意後輩淺色外套的袖根、前輩的手肘、兩位女生抬杯時的前臂，以及店長的手和吧檯。第 56 格六人圖左邊是前一版，右邊是重拍版。空手和前臂圖前四排左邊取自第一輪試拍，可以看出同一次起跳中兩位男生怎麼把空手分別張開和半握。廣角會跟著人群升高，主角近景沿用原機位。

## 居酒屋抬肩與袖根重拍

[**居酒屋舉杯新版 · 5.84 秒**](kanpai-lift-28d-lyrics.mp4) · [六人逐一比較 · 18.24 秒](kanpai-lift-focus.mp4) · [**下載雙語全曲 · 3 分 17.60 秒 · 64.6 MB**](kanpai-lift-mv.mp4)

**看男主角舉杯的右肩。** 這次讓鎖骨和肩胛先帶動袖山，再用手腕的位置求出手肘。三套西裝、蓬袖、針織衫和店長的工作服都調整了袖根與腋下。逐人慢放左邊是原版，右邊是新版，可以直接比較手臂抬高時的肩線。

[無字幕片段](kanpai-lift-28d.mp4) · [上下對照 · 11.68 秒](kanpai-lift-pair.mp4) · [六人肩線圖](kanpai-lift-studio.jpg) · [做法與量測](README.md#讓肩胛帶動袖根) · [全曲核對](kanpai-lift-mv.json)

只重拍 **02:50.84 至 02:56.68** 的第 28d 鏡。四核心 CPU 跑 Cycles 原生 1280 × 720、25 fps、146 格。全曲保留兩段走路、原音軌、36 章和日文與正體中文燒字。[固定鞋子看屈膝](kanpai-load-study.mp4)是獨立側拍，沒有剪進全曲。

[![三組雙人近景和六人同框](kanpai-lift-28d.jpg)](kanpai-lift-28d-lyrics.mp4)

**算圖時間**　逐格準備與渲染共約 12 小時 40 分，平均每格 312.2 秒，Blender 記憶體峰值 13.04 GiB。這包括逐格模擬和 Cycles 渲染，不含試拍、建場、獨立碰撞檢查與剪接。每格 44 個取樣，快門角度 126°。

[拍攝紀錄](kanpai-lift-28d.json) · [雙語字幕核對](kanpai-lift-28d-lyrics.json) · [逐人慢放核對](kanpai-lift-focus.json) · [上下雙列核對](kanpai-lift-pair.json) · [整段剪回全曲](kanpai-lift-mv.json)

## 河堤和雪夜的雙語正片

[**下載雙語全曲 · 3 分 17.60 秒 · 64.5 MB**](kanpai-stride-mv.mp4) · [兩個鏡位慢放對照 · 16.32 秒](kanpai-stride-compare.mp4) · [河堤提包 · 4.64 秒](kanpai-stride-river-lyrics.mp4) · [雪夜離店 · 2.88 秒](kanpai-stride-departure.mp4)

[![河堤提包第 31 格和雪夜離店第 36 格](kanpai-stride.jpg)](kanpai-stride-mv.mp4)

以[六人碰杯版](kanpai-cheers-mv-exchange.mp4)為底，替換以下兩個完整章節，保留原 AAC、36 章和 57 組雙語歌詞。全曲為 1280 × 720、25 fps。以下全曲格號從 0 開始，欄內列出第一格和最後一格。

| 章節 | 全曲位置 | 全曲格號 | 取樣／格 | 原生影格 | 動作檢查 |
| --- | --- | --- | ---: | ---: | --- |
| 23 河堤 | 02:02.04 至 02:06.68 | 3051–3166 | 64 | [116](stride-23.json) | [地面側拍](kanpai-stride-side.mp4) |
| 30a 離店 | 03:05.40 至 03:08.28 | 4635–4706 | 48 | [72](stride-30a.json) | [鞋子俯拍](kanpai-stride-overhead.mp4) |

[雙視角對照影片](kanpai-stride-compare.mp4)以三分之一速度無聲播放。左邊原版，右邊新版。前 7.68 秒對照河堤前 64 格，接著對照全部 72 格離店。下排使用另一部相機渲染出相同時間的步伐，供比對接觸點。

兩鏡都用四核心 CPU 和 Cycles 原生 720p。河堤成片使用的 116 格合計約 4 小時 19 分，不含被新襪口取代的早期試拍。離店 72 格的逐格時間合計約 5 小時 4 分，含建場、載入和結束共約 5 小時 7 分。每格耗時中位數分別為 133.5 和 252.9 秒。

[全曲核對紀錄](kanpai-stride-mv.json)保留兩段來源雜湊。把兩個新版片段和全曲相同位置逐格比對，再把區間外的 4,752 格與上一版逐格比對，包括第 28d 鏡全部 146 格。可依序[在 CPU 拍攝](#用-cpu-拍走路鏡頭)、[重剪與檢查](#把兩鏡放回雙語全曲)，或在已下載 Git LFS 檔案的這個目錄直接執行 `python3 check_stride_cut.py`。

## 檢查走路的襪口

[河堤新版雙語片段 · 4.64 秒](kanpai-stride-river-lyrics.mp4) · [無字幕版](kanpai-stride-river.mp4) · [116 格拍攝紀錄](stride-23.json) · [試演和正片的分別](../../../../../../guide.md#從試演回到河堤正片)

先看[第 23 鏡側拍](kanpai-stride-side.mp4)，左側原版，右側新版。第 50 格適合看提包那側和遠側的褲管。對照[鞋底高度](kanpai-stride-side.json)和[逐格襪口紀錄](stride-ankles-23.json)。看腳掌轉動時，襪口上緣有沒有跟著小腿。目標是保住既有鞋底位置，讓腳踝自然轉動。另見[三步檢查法](../../../../../../guide.md#走路時襪口為什麼會露出褲管)。

接續下方[動作環境](#重做這組試驗)、[分層走路](#走路三版)和[接步試驗](#第-23-鏡的接步測試)。在這個資料夾執行，沿用 `work`、`examples`、`blender_run`。請保留混合版、IK 控制版、服裝貼圖和前一版的拍片資料。這次把輸出放在新子目錄，服裝與原始動作以符號連結共用。

```bash
walk="$work/stride"
river="$walk/river"
door="$walk/door"
mkdir -p "$walk"
python3 stride_take.py "$work" "$examples" "$river"
blender_run check_motion.py "$river" 23
blender_run check_swing.py "$river" 23 Lead
blender_run check_props.py "$river" case
blender_run stride_grip.py "$river" "$river/handle.json"
blender_run stride_clearance.py "$river" 23
blender_run stride_cuff_check.py "$river" 23 Lead "$river/ankles.json"
```

[步態程式](stride_take.py)會驗證主角的原始動作，避免把第 23 鏡的分層試演帶回混合版正片。先看 `ankles.json` 的 `intersects` 找分鏡內的格號。每一列 `hits` 依序是格號、相對時刻、角色左腳或右腳、相交三角形對數。每格以中心、前後各 0.175 格檢查，與 126° 快門相符。這是離散取樣，兩個取樣時間之間仍可能發生碰撞。

[襪口權重](stride_cuff.py)讓踝關節上端跟隨小腿，下端在鞋內逐漸收窄。原先鞋底與提包的關係分別看 [鞋底量測](stride_clearance.py)和[手掌相對提把](stride-handle-23.json)。要換身型或換鞋，先量新角色腳踝與鞋口，重新檢查。9% 是這雙鞋的結果。

### 五人走在一起時怎麼檢查

離店鏡頭用[分層動作](stride_group.py)。`$work/control` 供應下半身，`$work` 供應提包、招手和肩膀。重建時要比對 [walk-contacts.json](walk-contacts.json) 內五人的動作，尤其是主角第 62 至 65 格的左手與大衣。若快取還是修肩之前的版本，先回到[組合上半身和腳步](#組合上半身和腳步)重做。

離店時主角已穿下一鏡的冬裝，在 `cloth/30b-Lead.json` 核對這件衣服。表演仍是 30a 的 72 格，其他四人的衣物也都用 30a。

先準備上一節的 `work`、`walk`、`examples`、`door`。用兩位站得最近的角色檢查原版，再驗新版。[橙色鞋和藍綠色鞋的相交紀錄](stride-shoes-before.json)列出十格，分別在第 35 至 37、48 至 49、59 至 61、71 至 72 格。原版應重現問題，所以第一個 `stride_shoes.py` 指令帶有 `--expect-hits`。

```bash
python3 stride_group.py "$work" "$examples" "$door"
blender_run stride_shoes.py "$door/release" "$door/before.json" --expect-hits
blender_run stride_shoes.py "$door" "$door/shoes.json"
blender_run stride_clearance.py "$door" 30a
blender_run check_motion.py "$door" 30a
blender_run check_props.py "$door" scarf
for actor in Lead Senior Bob Junior Pony; do
  blender_run check_swing.py "$door" 30a "$actor"
done
```

再看[襪子與褲管](stride_cuff_check.py)。短髮女生穿包鞋，另外四人分開驗。每人都在同一套動作中保留原版襪子，另外建一套候選網格。只有原版相交、候選版本通過的角色才換綁定。原版有穿模且候選仍有交疊時，先停下來看報告。拍攝前再看[穿好衣服的五人](stride_dress.py)。五人共有十種配對，檢查肩頸以下的身體、外衣、圍巾和鞋。這一關不含頭髮、臉、場景和同一角色身上的接觸。

```bash
mkdir -p "$door/ankles"
for actor in Lead Pony Junior Senior; do
  blender_run stride_cuff_check.py "$door" 30a "$actor" "$door/ankles/$actor.json"
done
blender_run stride_dress.py "$door"
```

要重現調整襪口之前的五人間距，可以另外執行 `blender_run stride_neighbors.py "$door" "$door/neighbors.json"`。這一步沿用更新後的站位和步態。看 `narrow_phase` 可以知道多少組網格的外框相遇，需要進一步比對三角形。`checks` 包含外框就能排除的組合。

### 重查離店的承重時機

準備好上面的 `$door` 和 `$work/soles.npz` 後執行。只讀取 30a 最終的五份動作與鞋底網格，不必啟動 Blender。

```bash
python3 stride_rhythm.py "$door" "$work/soles.npz" > "$door/rhythm.json"
cmp "$door/rhythm.json" stride-rhythm.json
```

[程式](stride_rhythm.py)先按[攝影紀錄](stride-30a.json)比對每人的姿勢雜湊、接觸和落腳格。鞋底取前後各 17% 的點，前端最低高度減後端最低高度，得到表內的 `toe_minus_heel_mm`。膝角 0° 代表伸直。從落腳到四格後找最大屈膝增量和骨盆最大下降量，未滿四格或支撐中斷就留空。`local_low_offset` 是落腳前三格到後四格中骨盆最低點相對落腳的格數。負數代表人先沉下去，鞋子才碰地。[逐步紀錄](stride-rhythm.json)與[判讀方式](../../../../../../guide.md#鞋底踩穩了走起來為什麼還像機器人)可分開核對。

### 固定鞋子看屈膝時機

[主角側拍 · 11.52 秒](kanpai-load-study.mp4) · [第 36 和 39 格](kanpai-load-study.jpg) · [動作與逐格校驗](kanpai-load-study.json)

兩邊都用第 30a 鏡的 72 格骨架和冬季外套，放到同一條有十公分刻線的地面上。先原速，接著三分之一速度。左邊是現行正片，右邊只試主角的骨盆與腿。手臂保留原本的旋轉，手的位置隨軀幹走。影片沒有聲音。兩邊重新算布料，沒有重畫或扭曲原片。

[試驗程式](stride_load.py)先從兩腳相繼接地的時間推算步態相位，再一起求左右髖關節高度。兩邊平均控制骨盆下沉，高差控制側傾。把前進速度的微調和骨盆轉向帶入後，固定腳踝位置與鞋子旋轉，用雙節 IK 解膝蓋，保留原本的腿部扭轉。這個例子只適用於這位主角和這段直線路徑。

| 五次落腳的量測 | 正片 | 承重試驗 |
| --- | ---: | ---: |
| 骨盆最低點相對落腳的格數 | −1 或 0 | +2 |
| 落腳後四格內再降的距離 | 0 mm | 3.36–3.82 mm |
| 同一段的額外屈膝角 | 0–0.30° | 8.98–11.10° |
| 小腿角速度變化量的第 95 百分位 | 2.57°/格² | 3.52°/格² |

試版承重更清楚，部分小腿轉折也更急。兩側的接地日程和鞋子姿勢相同，這次沒有處理五人之間的步頻差。保留為示範，沒有剪入 MV。

沿用上面的 `$door` 和 `$work`，把試驗寫到新目錄。[側面相機](stride_load_side.py)只對整條路徑做等距旋轉與平移。標示的膝角從大腿與小腿骨算出，0° 表示伸直。骨盆高是骨架根節點離地的高度。[剪接](stride_load_edit.py)需要 FFmpeg 的 libass 和 Noto Sans CJK TC。

```bash
study="$work/load-study"
python3 stride_load.py "$door" "$work/soles.npz" "$study"
blender -b --factory-startup -t 2 --python-exit-code 1 -P stride_load_side.py \
  -- "$door" "$study" "$study/plates" --samples 5
python3 stride_load_edit.py "$study/plates" "$study/load.json" "$study/kanpai-load-study.mp4"
python3 stride_load_edit.py "$study/plates" "$study/load.json" "$study/kanpai-load-study.jpg" --still
KANPAI_TAKE="$work" KANPAI_STRIDE_30A="$door" python3 -m unittest test_stride_load
```

### 用 CPU 拍走路鏡頭

建議先用[側面](stride_side.py)檢查後腳抬跟和褲管，用[俯視](stride_overhead.py)檢查兩人擦身時的鞋面。兩個檢查鏡位都用正交投影。俯視只保留兩人的鞋與腳踝，兩側都用同一款診斷用襪口，橙色代表馬尾女生，藍綠色代表主角。地面每格十公分。這些顏色只用於判讀接觸。

```bash
blender_run stride_side.py "$work" "$river" "$walk/side.mp4" --samples 12
blender_run stride_overhead.py "$door/release" "$door" "$walk/overhead.mp4" --samples 12
```

已有[側拍](kanpai-stride-side.mp4)、[俯拍](kanpai-stride-overhead.mp4)和同名的 [側拍紀錄](kanpai-stride-side.json)、[俯拍紀錄](kanpai-stride-overhead.json)時，可以在動作目錄用下列指令核對兩個視角，省去檢查鏡位的算圖。這一步只讀取檔案，會比對影片內容、長度、每格鞋底高度、角色動作和襪口版本。

```bash
python3 - <<'PY'
from pathlib import Path
from stride_review import validate_angles
a, b = validate_angles(Path("kanpai-stride-side.mp4"), Path("kanpai-stride-overhead.mp4"))
print(a["pose"]["after"]["double"], b["frames"])
PY
```

回到正片的透視鏡位，採用原生 1280 × 720、25 fps、126° 快門和 Cycles CPU。第 23 鏡的腳踝在第 84 格起已完全離開畫面。從零重建時可以只算最後 33 格的原始近景，再補前 83 格有新襪口的全畫面。兩個資料夾放在同一個檔案系統，讓[重拍程式](stride_fit.py)核對雜湊後以硬連結共用近景。

```bash
blender_run stride_stage.py "$river" "$walk/original" --samples 64 --frames $(seq 84 116)
blender_run stride_fit.py "$river" "$walk/original" "$walk/fitted" "$river/ankles.json" --tail-only
blender_run stride_departure.py "$door" "$walk/departure" --samples 48
```

已在算原版 116 格時，可以讓原版算完，再用相同的第二行指令並去掉 `--tail-only`，這樣會先核對全部原始影格。若中途停機，確認同一個目錄沒有其他寫入者，再用原參數重跑。換了動作、鏡位、腳本或取樣數時另開目錄，保留前一版作比較。

### 把兩鏡放回雙語全曲

先用 Git LFS 取回[含新版碰杯的全曲](kanpai-cheers-mv-exchange.mp4)，並保留[同名紀錄](kanpai-cheers-mv-exchange.json)，安裝 [Casting 環境](../../BUILD.md#環境)列出的 Python 套件與字型。河堤有兩句歌詞，日文和正體中文移向畫面右側，避開鞋子。離店在尾奏。短版用原曲節錄並淡入淡出，全曲沿用原來的 AAC 音軌。

```bash
out="$walk/edit"
python3 stride_edit.py river "$walk/fitted" "$out" "$river/exposure-23.json"
python3 stride_edit.py departure "$walk/departure" "$out"
python3 stride_edit.py film "$out"
python3 stride_review.py "$out" "$walk/side.mp4" "$walk/overhead.mp4"
python3 check_stride_cut.py "$out"
```

沿用上方兩個檢查鏡位時，把 `stride_review.py` 的最後兩個參數改成 `kanpai-stride-side.mp4 kanpai-stride-overhead.mp4`。

[剪接程式](stride_edit.py)只換兩段完整章節。[成片檢查](check_stride_cut.py)逐格驗證原片、兩支插入片和新版全曲，另查音軌、章節、字幕和衣物接觸紀錄。[慢動作對照](stride_review.py)上排是兩版全曲的相同時間，下排是第二個角度。河堤只放步行的前 64 格，離店放 72 格。每格停三格，方便暫停比對。

## 六人的眼神和笑容

[**看六人的新版眼神和笑容 · 5.84 秒**](kanpai-cheers-exchange-lyrics.mp4) · [全曲雙語 MV · 56.5 MB](kanpai-cheers-mv-exchange.mp4) · [無字幕片段](kanpai-cheers-exchange.mp4) · [本輪前後對照 · 11.68 秒](kanpai-cheers-retake.mp4) · [設定稿與兩版表演對照 · 12.16 秒](kanpai-cheers-gaze.mp4)

後輩先看向主角，再看杯緣。短髮女生笑到閉眼，睜開時回望前輩。最後換馬尾女生和店長舉杯。全曲保留原聲和日文、正體中文歌詞，只有 02:50.84 至 02:56.68 的居酒屋第 28d 鏡換成這次的 3D 動畫。

[![後輩與主角、短髮女生與前輩、馬尾女生與店長，最後回到六人全景](kanpai-cheers-exchange.jpg)](kanpai-cheers-exchange-lyrics.mp4)

[設定稿與兩次表演的半速對照](kanpai-cheers-gaze.mp4) · [新版雙語片段](kanpai-cheers-exchange-lyrics.mp4) · [三組近景和全景](kanpai-cheers-exchange.jpg) · [眼睛、嘴唇和全身檢查紀錄](cheers-exchange-clearance.json)

三段雙人近景合計 116 個睜眼的角色姿勢。用相同節奏指定視線目標，從同伴的臉移向杯緣，再回到同伴。每位角色先分別統計兩眼的角度偏差，再讓六位角色等權平均，從 13.10° 降到 1.47°。

| 角色 | 近景睜眼格數 | 初版平均偏差 | 新版平均偏差 |
| --- | ---: | ---: | ---: |
| 後輩 | 24 | 17.55° | 1.18° |
| 主角 | 23 | 12.85° | 1.82° |
| 短髮女生 | 13 | 14.59° | 1.69° |
| 前輩 | 7 | 13.58° | 1.30° |
| 馬尾女生 | 26 | 9.52° | 1.49° |
| 店長 | 23 | 10.52° | 1.32° |

- 另從每人完整的 146 格取樣，包含切到其他人的時間。在碰杯前後 86 個睜眼看同伴的姿勢，平均偏差從 40.61° 降到 1.36°。六人各取靠杯的八格對準杯緣，從 4.37° 降到 0.99°。這裡從移動後的虹膜讀值，與圍桌初版只讀控制器的方法不同。
- 兩次表演各檢查 3,504 次眼球表面與眼皮的關係。初版有 876 次眼白、9 次虹膜碰到外眼瞼網格。新版兩項都是零。每格每眼各算一次眼白與一次虹膜，交疊不一定在鏡頭中可見。新版另有 876 次牙齒與外唇檢查，未見相交。
- 全段比對[握杯檢視器](kanpai-cheers-review.zip)的手部資料，共 6,249,968 個頂點位置。換回杯把座標後最大差異為 0.00450 毫米。另取快門前、中、後共 438 個時刻，沒有測到兩人互相穿過或手臂穿入桌面。

**袖口的黑圈怎麼修**

第 41 格，後輩伸手時，襯衫袖口和前臂之間有一圈黑影。從[原版與新版的實測紀錄](cheers-shirts.json)找出離手腕最遠的區域。每邊沿袖口分成 17 區，[重新裁剪](cheers_tailoring.py)時保留開口斜度，讓靠手肘的一端少收些。把滾邊和內側反折一起改，前輩的錶殼比皮革錶帶更厚，試穿時先撞到錶帶，放大一圈後又碰到錶殼。最後只在錶面下方和兩側多留布，手腕內側依照原本的袖口調整。再套回同一套骨架和動作，重算衣料，分別檢查袖口外層、滾邊和反折內襯與皮膚、19 個手錶零件是否相交。

三人的六個袖口各取 16 格，每格量 4 圈，每圈 68 個點。只看握杯側最靠近手掌的一圈，布面到手臂網格的最近距離中位數分別為後輩右手 10.0 → 7.3、主角右手 11.7 → 7.6、前輩左手 19.5 → 12.7 毫米。這是外層布面到皮膚的距離，包含布的厚度。

本次在四核心配額下用 Cycles CPU 原生渲染 1280 × 720，逐格 44 個取樣。146 格的模擬與算圖合計 9 小時 57 分，耗時中位數每格 245 秒。建場、檢查、剪輯和其他試拍另計。

### 拆開舉杯時的肩線

[男主角舉杯前後](kanpai-shoulder-28d.jpg) · [六人各自抬得最高的一格](kanpai-shoulder-six.jpg) · [完整量測](cheers-shoulder.json) · [重做程式](shoulder_section.py)

**先分開兩種形狀。** 第 28d 鏡第 57 格在全曲 02:53.08。男主角上臂和胸口正下方的夾角為 102.05°。固定右袖頂部同一條布紋（從 0 起算的第 51 欄），只看從袖根到袖長五分之一的範圍，量相鄰線段間最大的轉角。只套骨架、雙層模擬後、修形後依序為 30.9°、60.7°、5.0°。這個角度反映局部折痕。整個肩線是否凹下一塊，要從側面看更長一段的輪廓。

| 角色 | 持杯側 | 第幾格 | 碰撞人台 | 衣服蒙皮後 | 模擬後 | 修形後 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 男主角 | 右 | 57 | 13.59 | 39.57 | 29.61 | 28.08 |
| 後輩 | 右 | 56 | 10.73 | 41.99 | 27.72 | 24.51 |
| 前輩 | 左 | 98 | 3.53 | 14.45 | 5.68 | 16.76 |
| 店長 | 左 | 101 | 1.06 | 30.50 | 24.57 | 24.46 |
| 短髮女生 | 右 | 86 | 7.80 | 13.94 | 5.67 | 5.43 |
| 馬尾女生 | 左 | 56 | 10.31 | 20.16 | 13.22 | 10.31 |

每列固定一個抬手姿勢。用跟隨肩關節的正交相機，取肩關節到手肘在畫面中水平距離的一半，沿這段距離取 257 個位置。分別連起每一個階段輪廓上緣的兩個端點，量輪廓落到這條線下方的最大深度。表內單位是投影毫米。比較同一列在各階段的變化，數字受角度、體型和服裝剪裁影響，不能當成皮膚到衣服的間隙。量人台時排除另一隻手，避免手指擋住肩線。表內用 29°，紀錄另附 22° 和 36°，便於檢查視角的影響。

在 [CPU 重拍](#用-cpu-重拍眼神和笑容)的握杯快取備好後，於 motionlab 目錄使用新的輸出資料夾。可直接重算肩線，無須重拍正片。

```bash
blender -b --factory-startup -t 1 --python-exit-code 1 -P shoulder_section.py \
  -- "$work" "$work/cheers/cache" "$work/raised-arm-check"
python3 -m unittest test_shoulder_section
cmp cheers-shoulder.json "$work/raised-arm-check/cheers-shoulder.json"
```

同一套 Blender 4.3.2 與製作環境可用最後一行逐位元組比較報告。換版本時請分開檢查版本欄和量測值。程式核對[原片紀錄](cheers-exchange-clearance.json)裡的動作、手指受力和製作腳本，重算每人完整 146 格的雙層布料，核對接觸統計。接著抽出第 1 格與各自的抬臂峰值格。模擬欄已包含[袖山預調](izakaya_cloth.py)，最後一欄另有裡布整理和[密網格修形](izakaya_layers.py)。此處只比較局部的外層網格，不含渲染時的細分、布厚、滾邊和最終材質。[測試](test_shoulder_section.py)另外用已知深度的凹口、開襟邊界和鏡像姿勢驗證算法。

### 讓肩胛帶動袖根

[原版四層拆解](#拆開舉杯時的肩線)裡，男主角抬起右手時，肩頂像被切了一刀。這輪保留杯子和手腕的動作，從鎖骨、袖根一路修到腋下。

1. **在胸口座標裡量抬臂。** [肩帶控制](lift_motion.py)先扣掉俯身和轉身的影響。持杯側新增一根掛在鎖骨下的 `Scapula.L` 或 `Scapula.R`，由 51 根變 52 根。每個人各有抬高、前送、上旋和抬手前的預備時間。以胸骨為支點旋轉鎖骨，依新肩點與舊腕點重算手肘。手放下時肩胛稍晚回位。這是動畫控制骨，沒有模擬皮下肌肉。
2. **把轉角分散到衣料上。** [袖根權重](lift_sleeve.py)讓後肩和袖山共用肩胛控制。第一圈留在縫線上，向外經過肩胛和上臂兩段過渡，遠端保留原本的前臂與袖口權重。上方過渡占袖長 25.5%，店長為 30%，腋下再多 2.5 個百分點。依肩寬和版型調袖山、腋下收量及斜皺，針織衫和店長的工作服另修袖窿。
3. **重跑布料，回原機位找破綻。** 每格跑 4 個子步，每子步 6 次迭代。初次試拍在前輩第 71 格看見白斑。沿當時的相機射線檢查，白襯衫穿到了酒紅外套前。收進肩側的襯衫裁片後，再檢查手放低、手舉起和回落三段。

[![前輩第 71 格同一個肩頭，左邊有襯衫穿出，右邊由酒紅色外套遮住](kanpai-lift-shirt-check.png)](kanpai-lift-shirt-check.png)

前輩第 71 格。左邊是 960 × 540 試拍的局部放大，右邊是 1280 × 720 正式版的原尺寸裁切。白斑來自內層襯衫，收進肩側裁片後再沿同一條相機射線檢查。

### 六人的肩線量測

[同一格的六人對照](kanpai-lift-studio.jpg)固定材質顏色、正交投影和視角。淺綠是袖子，藍色是衣身。這是用模擬後的裁片網格重建的診斷畫面，省略渲染細分和裝飾。想看原本衣料、光線和表情，請看[六人逐一慢放](kanpai-lift-focus.mp4)。

| 角色 | 原版抬臂最高的格號 | 這一格的肩線凹口 | 這一格的腋下鼓起量 | 整段抬手期間最大的肩線凹口 |
| --- | ---: | ---: | ---: | ---: |
| 男主角 | 57 | 28.08 → 9.94 | 12.29 → 5.98 | 28.21 → 10.07 |
| 後輩 | 56 | 24.51 → 9.25 | 12.16 → 4.80 | 24.51 → 9.25 |
| 短髮女生 | 86 | 5.43 → 0.54 | 5.00 → 1.57 | 5.73 → 1.23 |
| 前輩 | 98 | 16.76 → 4.86 | 13.75 → 0.15 | 17.00 → 5.15 |
| 馬尾女生 | 56 | 10.31 → 3.16 | 15.20 → 3.82 | 10.48 → 3.19 |
| 店長 | 101 | 24.46 → 6.64 | 22.26 → 3.38 | 25.54 → 7.15 |

單位是投影毫米，左數字是原版，右數字是新版。[原版紀錄](exchange-profile.json)和[新版紀錄](lift-profile.json)都以持杯側上臂相對胸口的角度選格。表格前兩項沿用原版峰值格與 29° 視角。上側量肩線偏離兩端連線的深度，下側先轉到上臂方向，再量下緣鼓起後回縮的高度。最後一項各取該版抬臂至少 60° 的所有影格，避免峰值移到別格卻沒被量到。[程式](lift_profile.py)另在新舊峰值格檢查 22° 和 36°。輪廓深度只能比較外形，判斷穿模要另外檢查網格。

- [三套西裝](lift-yoke.json)逐格檢查持杯側襯衫前片對外套前片、裡布和袖子。每格取快門開、中央、關閉三個時點。3 人 × 146 格 × 3 時點 × 3 組表面，共 3,942 次檢查未測到相交。前輩第 71 格的原試拍位置也另外做了射線檢查。
- [手掌校驗](lift-hands.json)把獨立拍攝的手掌頂點與場景模型逐一對位，再故意移動一點 0.1 mm，確認檢查程式能抓到錯位。[整桌檢查](lift-clearance.json)保留眼神、指節、杯把、袖口、衣料及相鄰角色的取樣結果。檢查範圍限於列出的表面和時點。

### 用 CPU 重拍抬肩和袖根

先沿用[製作環境](#重做這組試驗)和[上一輪的準備步驟](#在-cpu-重拍同一段)，取得第 28d 鏡動作和 `$work/cheers/cache`。取回 Git LFS 的場景、兩段走路都已入鏡的全曲及上版居酒屋無字幕片段。從 motionlab 執行。新版手掌校驗、擷取和整桌建模都用同一版本 Blender 與相同執行緒數，避免細分網格的頂點編號不同。

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
out="$work/lift"
cache="$out/cache"
proof="$out/check/cheers-table-clearance.json"
mkdir -p "$cache" "$out/check" "$out/edit"
blender_run lift_stage.py prepare "$work" "$cache"
blender_run lift_stage.py capture "$work" "$cache" "$out/layers"
blender_run lift_check.py hands "$work" "$cache" "$out/check" --layers "$out/layers"
blender -b --factory-startup -t 2 --python-exit-code 1 -P lift_yoke.py \
  -- "$work" "$cache" "$out/yoke"
blender_run lift_check.py "$work" "$cache" "$out/check" --width 1280 \
  --samples 44 --shutter 126 --passes 10 --jobs 3 --layers "$out/layers"
blender_run lift_stage.py "$work" "$cache" "$out/final" --width 1280 \
  --samples 44 --shutter 126 --passes 10 --jobs 3
python3 lift_edit.py "$out/final" "$proof" "$out/edit" --yoke "$out/yoke/lift-yoke.json"
python3 lift_focus.py kanpai-cheers-exchange.mp4 "$out/edit/kanpai-lift-28d.mp4" \
  "$out/edit/kanpai-lift-focus.mp4"
```

[拍攝程式](lift_stage.py)將肩胛控制限在這六人這一鏡。[手指與場景檢查](lift_check.py)和[西裝檢查](lift_yoke.py)分開執行。[剪輯](lift_edit.py)會比對原始動作、程式版本、手指解算與布料結果。逐人慢放用 [FFmpeg 和 libass](lift_focus.py)把兩版各裁出相同的 640 × 600 原始像素，沒有放大或補格。以 25/3 fps 播放 152 格，左右共核對 304 個裁切畫面。上方及下方的字卡使用 Noto Sans CJK TC。

只重做六人的肩線量測時，沿用新舊握杯快取和檢查檔，跳過整段算圖。數字先從網格量出，最後才用 [Cycles 拍對照圖](lift_studio.py)。

```bash
blender -b --factory-startup -t 1 --python-exit-code 1 -P lift_profile.py \
  -- "$work" "$work/cheers/cache" cheers-exchange-clearance.json "$out/old" --studio
blender -b --factory-startup -t 1 --python-exit-code 1 -P lift_profile.py \
  -- "$work" "$cache" "$proof" "$out/new" --studio
blender_run lift_studio.py "$out/old" "$out/new" "$out/edit/kanpai-lift-studio.jpg"
KANPAI_TAKE="$work" python3 -m unittest test_lift
```

### 用 CPU 重拍眼神和笑容

在 motionlab 目錄執行。先完成[環境設定與握杯解算](#在-cpu-重拍同一段)的 `prepare` 和 `inspect`，確認 Git LFS 已取回基礎場景、設定稿與全曲。使用新的輸出路徑，讓初版保留原有的相機和表演。

```bash
cache="$work/cheers/cache"
out="$work/exchange-retake"
mkdir -p "$out/check" "$out/edit"
blender_run cheers_capture.py "$work" "$cache" "$out/layers"
blender_run cheers_hand_probe.py "$work" "$cache" "$out/layers" "$out/check/cheers-hand-probe.json"
blender_run cheers_tailoring.py "$work" "$cache" "$out/check"
blender -b --factory-startup -t 4 --python-exit-code 1 -P cheers_sections.py \
  -- "$work" "$cache" "$out/check" --width 1280 --shutter 126 --passes 10 --jobs 3 --layers "$out/layers"
blender -b --factory-startup -t 4 --python-exit-code 1 -P cheers_exchange.py \
  -- "$work" "$cache" "$out/final" --width 1280 --samples 44 --shutter 126 --passes 10 --jobs 3
python3 cheers_exchange_edit.py "$out/final" "$out/check/cheers-table-clearance.json" "$out/edit"
KANPAI_TAKE="$work" python3 -m unittest test_cheers_exchange test_cheers_tailoring test_cheers_hand_ids test_cheers_sections
```

[同場檢查](cheers_sections.py)每 12 格存一次，最後一組有兩格。工作機重啟時，先確認沒有舊的 Blender 行程，再用同一個輸出目錄重跑上面的檢查指令。已通過的衣袖與同場片段會先核對輸入、檔案內容與時間點，再重驗手臂的頂點對應。開始算圖後也可以沿用同一個輸出目錄和參數，已核對過設定和雜湊的完整影格會保留。

[手部辨識測試](cheers_hand_probe.py)會另存[單人對照紀錄](cheers-hand-probe.json)。若要沿用舊資料，`layers` 的每個 `.bin`、同名 `.json` 和 `cache` 的 `-pads.npz` 必須成套。核對失敗時，另開新目錄依序跑 `prepare`、`inspect` 和 `cheers_capture.py`，保留原有輸出。

[襯衫裁片的前後對照](cheers-shirts.json)會寫在 `$out/check/cheers-shirts.json`。全段檢查程式沿用圍桌版的檔名。保存這次的檢查紀錄時，將 `$out/check/cheers-table-clearance.json` 複製成 [`cheers-exchange-clearance.json`](cheers-exchange-clearance.json)，便能和初版區分。要先單看臉和眼睛，可執行 `blender_run cheers_exchange_check.py eyes "$work" "$out/eyes.json"`。這個簡短檢查不包含衣料與桌面。

重做[角色設定對照](kanpai-cheers-gaze.mp4)和[整輪前後對照](kanpai-cheers-retake.mp4)，可直接讀這裡的無字幕影片與製作紀錄。第二支影片上排是上輪握杯版，下排是這次重拍。

```bash
python3 cheers_gaze.py . "$out/replay"
python3 cheers_staging.py kanpai-grip-720p.mp4 kanpai-cheers-exchange.mp4 "$out/replay/kanpai-cheers-retake.mp4"
```

若自己重拍，先做完[圍桌初版](#用-cpu-重拍圍桌版)，再讀兩次攝影機記錄，重新決定每位角色的固定裁切位置。

```bash
initial="$work/table-retake"
cp "$initial/edit/kanpai-cheers-table.mp4" "$initial/edit/kanpai-cheers-table.json" "$out/edit/"
python3 cheers_gaze.py "$out/edit" "$out/edit" --plates "$initial/final" "$out/final"
```

## 六人圍桌碰杯

[**六人圍桌碰杯 · 5.84 秒**](kanpai-cheers-table-lyrics.mp4) · [圍桌版全曲 · 56.5 MB](kanpai-cheers-mv-table.mp4) · [無字幕](kanpai-cheers-table.mp4) · [原站位與圍桌版半速對照](kanpai-cheers-staging.mp4) · [三組近景與全景](kanpai-cheers-table.jpg)

後輩先舉杯，接著是短髮女生和前輩，最後換馬尾女生和店長。這版先看三組人的站位和持杯動作。近看時，部分視線會偏離同伴，笑眼上方偶爾也會露出一小點眼白。全曲保留原聲和日文、正體中文歌詞，只有 02:50.84 至 02:56.68 的居酒屋畫面換成圍桌版。

[![三組舉杯和回到同一桌的全景](kanpai-cheers-table.jpg)](kanpai-cheers-table-lyrics.mp4)

上一輪把手指校正好，拉回全景仍像在合照。六個人都向攝影機伸手，觀眾很難看出他們要跟誰碰杯。先把人物放進同一個空間，讓視線、杯口與肩膀有彼此可以回應的對象。三個雙人鏡頭都保留六套人偶、投影、玻璃折射和反光，近處經過的手或肩膀也要算進構圖。

1. **先定演員的站位。** 在 [`cheers_blocking.py`](cheers_blocking.py) 編輯 `MARKS`。公尺為單位，第三欄是繞地面法線的角度。先把兩個杯子在各格的軸心、杯口和杯底投到平面上。試著改兩人的相對角度和距離，讓杯子在選定的鏡頭內靠近。再把兩人當一組移到桌邊。也要看另一隻手會不會掃到旁人。
2. **留下原來的受力。** [`cheers_table.py`](cheers_table.py) 完成整段握杯、衣料和頭髮演算後，在人偶的根節點外加一層固定的平移和水平旋轉。杯把、手指、袖口與鞋底一起移動。每格都改站位會引入腳滑和額外加速度，這時須重新解算重心、衣料、頭髮和杯中液體。
3. **用杯口決定視線。** [眼神控制](cheers_eyeline.py)依照頭部的方向，先算對方杯口在眼睛的哪一側，再讓視線移回對方臉上。視線先走，頭部隔約 2 到 4 格再跟過去。頸部只分擔部分角度，頭轉好後要用新的頭部座標重算瞳孔方向。髮絲也要跟著重算。雙眼睜開後要檢查眼皮是否蓋住瞳孔，也要留意過度轉動造成的眼白。
4. **先試拍再調攝影機。** 最接近時看雙方的眼睛、嘴角和杯緣能不能分清楚。也看最初和最後一格，確保頭髮與字幕都有空間。剪接點兩側的快門取樣各自屬於自己的鏡位。移動眼位或改變俯角通常比硬扭手腕有效。
5. **分開驗收兩種接觸。** 杯把和手掌仍用前一節的皮膚檢查。兩位演員之間則用 [`cheers_clearance.py`](cheers_clearance.py) 量測各物件的世界座標範圍。先找能分開兩個凸包的平面，仍有疑義的網格再比對三角形。每格在快門開啟、正中、關閉各驗一次。杯壁的距離另用 [GJK 演算法](cheers_shell.py) 求上下界。
6. **跟前後鏡頭一起看。** 桌面採用前一場的餐具和下酒菜，蛋糕已撤下。和同場版比較時，注意人物左右位置與鏡頭長度也有變。全曲只換 28d 的 146 格，兩行歌詞、章節與原始聲軌沿用原版。

[上下對照的半速片](kanpai-cheers-staging.mp4)把原站位放在上方，圍桌版放在下方。每一行都保留 1280×720 的畫面，同一時間點的兩格上下對齊。先只看兩人何時把臉轉向對方，再看握把的手在哪個角度會遮住表情。

### 怎麼分辨鏡頭和衣服的問題

店長的前臂原本順著鏡頭伸出來，袖口正對鏡頭，握把的手遮到了嘴角。先把相機移到側上方，保留手和杯把的相對位置。嘴角已經露出來，捲袖裡面那圈黑影仍在，接著才調裁片。

[捲袖調整程式](cheers_cuff.py)在原版選 16 格，把店長左右袖口各分成 12 區，量內摺、袖邊和手臂之間的最小距離。每區留出活動空間，用週期三次 B 樣條平滑收量。肩線不動，袖片、捲邊、裡布一起換紙樣。重算兩層衣料後，把六人的手臂、衣袖、杯把和裡布連同這次轉頭的動作一起再驗一次。可以從[調整前後的尺寸](cheers-sleeves.json)看出哪一側餘量最多。

第 97 格拿杯那隻手的袖口，內摺邊 72 個取樣點到皮膚的距離中位數由 27.9 毫米降為 18.1 毫米，最寬處由 46.0 降為 23.9 毫米。這組數值只描述該排頂點。整段相交檢查見紀錄裡的 `costumes`，依角色和快門時間點列出。

這次試拍發現前輩放下右手時，小指碰到桌沿。把[整張桌子與餐盤](cheers_supper.py)往鏡頭前移 14.6 公分，讓原來的收手動作有足夠空間。另一個調整是把每對角色各往彼此靠近約 2.5 毫米，縮小玻璃杯身的空隙。

| 演員 | 杯身最接近的格數 | 杯身凸包間距 |
| --- | ---: | ---: |
| 後輩和主角 | 56 | 約 1.42 毫米 |
| 短髮女生和前輩 | 64 | 約 1.41 毫米 |
| 馬尾女生和店長 | 97 | 約 1.41 毫米 |

- 六人每人取靠杯前後八格，計算眼球控制方向和杯口目標之間的平均角度。最初為 24.0°，只轉動眼睛時為 9.7°，讓頭頸跟著轉動後為 4.8°。這項估計只看控制器。實際的瞳孔方向還會受眼球形狀影響。
- 六位角色都用這版頭頸動作重新檢查手指、酒杯和衣服。每人分別測試快門開啟、正中和關閉時的 146 格，共 2,628 個姿勢。
- 每格核對手部檢視器的資料，把新站位的手臂表面轉回杯把座標。共比對 6,249,968 個頂點位置，最大差異為 0.00450 毫米。這也包含檢視器壓縮座標時的捨入誤差。
- 六人與桌面、餐具一起檢查了 438 個時間點。已檢查的跨角色、角色與桌面網格沒有發現相交。

這版把杯壁留在很接近的位置，沒加入碰撞反彈或額外音效。距離是玻璃杯身凸包的幾何間距。檢查範圍限於取樣時間點，逐根頭髮的自碰撞仍由每人本身的髮絲解算器處理。演員之間的髮絲、餐館所有裝飾和任意兩個取樣點之間的碰撞都沒有完整證明。

在這台四核心配額的 CPU 上，Cycles 用 44 個取樣重拍 146 格。每格模擬和渲染耗時中位數 308 秒，累計 12 小時 37 分鐘。這段時間未計入建場、碰撞檢查和剪輯。

### 用 CPU 重拍圍桌版

先跑完[六人同場版的環境設定和手掌解算](#在-cpu-重拍同一段)，包含 `prepare` 和 `inspect`。在 `kanpai/blender/anime/casting/quest/motionlab` 下操作，把輸出指向新的絕對路徑。先試拍三組手勢與首尾全景。更改站位、鏡頭或燈光後請重新檢查，輸出到新目錄。

```bash
cache="$work/cheers/cache"
out="$work/table-retake"
mkdir -p "$out"
blender_run cheers_capture.py "$work" "$cache" "$out/layers"
blender_run cheers_cuff.py "$work" "$cache" "$out"
blender -b --factory-startup -t 4 --python-exit-code 1 -P cheers_clearance.py \
  -- "$work" "$cache" "$out" --shutter 126 --passes 10 --layers "$out/layers"
blender -b --factory-startup -t 4 --python-exit-code 1 -P cheers_table.py \
  -- "$work" "$cache" "$out/pilot" --width 704 --samples 8 --frames 1 56 64 97 120
blender -b --factory-startup -t 4 --python-exit-code 1 -P cheers_table.py \
  -- "$work" "$cache" "$out/final" --width 1280 --samples 44 --shutter 126 --passes 10
python3 cheers_table_edit.py "$out/final" "$out/cheers-table-clearance.json" "$out/edit"
python3 cheers_staging.py "$work/cheers/export/kanpai-cheers-720p.mp4" \
  "$out/edit/kanpai-cheers-table.mp4" "$out/edit/kanpai-cheers-staging.mp4"
KANPAI_TAKE="$work" python3 -m unittest test_cheers_table
```

同一個輸出目錄可接續未完成的格數，已完成的格子會先比對內容和製作參數。剪輯程式會核對站位、來源、重拍格數、相機與檢查資料，再逐格核對成片和歌詞。

## 六人舉杯的眼神和手勢

[**居酒屋近景剪輯 · 5.84 秒**](kanpai-cheers-closecut-lyrics.mp4) · [全曲 · 55.5 MB](kanpai-cheers-mv-closecut.mp4) · [近景無字幕](kanpai-cheers-closecut.mp4) · [六人表演 · 10.8 秒](kanpai-cheers-portraits.mp4) · [逐人半速看](kanpai-cheers-portraits-half.mp4) · [設定稿與 3D 表演](kanpai-cheers-design.mp4) · [六人臉部對照](kanpai-cheers-cast.jpg)

[同場版](kanpai-cheers-720p.mp4) · [同場版雙語歌詞](kanpai-cheers-lyrics.mp4) · [同場全曲](kanpai-cheers-mv.mp4) · [同場高碼率全曲 · 179.8 MB](kanpai-cheers-mv-hq.mp4) · [前後對照](kanpai-cheers-compare.mp4) · [同格雙角度](kanpai-cheers-angles.jpg) · [握杯加力特寫](kanpai-cheers-pressure.jpg) · [轉動手掌看指節](kanpai-cheers-review.zip)

[![居酒屋六人的同場畫面](kanpai-cheers.jpg)](kanpai-cheers-closecut-lyrics.mp4)

### 怎麼看這一輪

**同場版**以全景開場，依序切到短髮和後輩、馬尾和店長、主角和前輩，最後回到全景。六人每一格都在場景中影響照明與反射，雙人鏡頭只讓這一組出現在鏡頭與透射畫面內。前後對照的左邊是 [上一輪](kanpai-grip-720p.mp4)，右邊是這次。對照取兩版一樣的 616 × 616 區域，每個雙人段看兩遍，分別跟一個人的動作。134 格半速播放共 10.72 秒，無聲。

**全曲**長 3 分 17.60 秒，保留日文、正體中文、原有 AAC 音軌和 36 個章節。僅替換 02:50.84 到 02:56.68 之間的第 28d 鏡，從第 4,271 格到第 4,416 格，這裡全曲從 0 起算。原版其餘 4,794 格保留。近景試片與居酒屋鏡內的格號則從 1 起算。

**近景剪輯版**沿用同場版的起落和歌聲，以第 16 至 106 格的六個單人鏡頭接起三次對望。前五次切入落在原曲重音附近。最後一次讓前輩眨完眼才切過去，第 107 格回到六人同場。每個人單獨在同一間居酒屋拍攝，使用該格的臉部、手握、衣料和髮絲。沒有把全景裁切放大。單人攝影少了其他角色的反光和遮擋，和六人一起拍的光影略有不同。

| 角色 | 單人攝影範圍 | 剪進歌曲的範圍 | 反側定格 |
| --- | ---: | ---: | ---: |
| 後輩 | 14–58 | 16–30 | 50 |
| 馬尾 | 30–74 | 31–44 | 50 |
| 短髮 | 34–78 | 45–59 | 59 |
| 店長 | 44–88 | 60–73 | 65 |
| 主角 | 50–94 | 74–92 | 53 |
| 前輩 | 62–106 | 93–106 | 62 |

**表演試片**則串起六段各 45 格的近景。不同角色拍到的時間有重疊，10.8 秒試片配的是連續的原曲節錄，請用 5.84 秒的近景剪輯版檢查歌聲同步。半速試片保留全部 270 格，12.5 fps 播放，無聲、無補格。

**[六人臉部對照](kanpai-cheers-cast.jpg)** 中間和右邊相隔八格。另有[設定稿與半速表演](kanpai-cheers-design.mp4)，把[原始臉部設定](../../../atelier/references/heads.png)的六個方格各用一次，和對應人物的 45 格近景並列。左右均為 512 × 512 原尺寸。右邊整段採用同一個固定範圍，保留轉頭、點頭和眨眼。可觀察嘴角、鼻尖和髮量與設定的差距。兩邊光線和表情不同，這是造型與表演的目視比較。

**[握杯加力特寫](kanpai-cheers-pressure.jpg)** 左右各用原生 1280 × 720 拍攝。左邊是第 1 格，右邊是五個指腹正向力合計最高的一格。這個量只用來比較同一個人前後的加力幅度，不含掌墊和切向力，也不能當成酒杯重量。攝影機綁在杯把上，所以握腕位置在左右兩張幾乎不動。看小指、食指根部和前臂輪廓會比較容易分辨。可在[鏡頭與負載紀錄](kanpai-cheers-pressure.json)核對格號與投影差。

**離線檢查**請先下載 [ZIP](kanpai-cheers-review.zip)，解壓縮後用瀏覽器開啟 `kanpai-cheers.html`。選角色，拖曳轉動手臂，選一根手指看彎曲，切換「形變」看肌肉和指腹修正。使用「正片」比對同一時間的新舊畫面。選「近景」或「反側」對照手勢。反側只有每人一張，會跳到上表所列的格號。查看[鏡位紀錄](kanpai-cheers-angles.json)可核對兩邊的攝影位置與格號。下方的「杯把特寫」點一下即可切換起始與加力兩張，按「轉動這一格的手」可回到同一格的 3D 模型。

### 這次改了多少

手腕採用前臂到掌骨的方向差，肩膀採用鎖骨相對胸腔中立姿勢的抬升量。下表比較兩次動作的峰值。指尖一欄先把兩版轉進各自的杯把座標，再找五指末端和上一版相差最遠的距離。這樣能排除手臂整體抬高和鏡位的影響。

| 角色 | 最大折腕角，舊 → 新 | 肩膀抬高，舊 → 新 | 杯把座標的最大指尖差 |
| --- | ---: | ---: | ---: |
| 短髮 | 7.26 → 5.34° | 12.83 → 11.43 mm | 1.44 mm |
| 後輩 | 7.87 → 5.94° | 17.91 → 16.01 mm | 1.54 mm |
| 馬尾 | 7.41 → 5.44° | 14.73 → 14.21 mm | 1.67 mm |
| 店長 | 7.46 → 5.38° | 19.94 → 19.14 mm | 2.22 mm |
| 主角 | 7.45 → 5.63° | 21.56 → 19.86 mm | 1.43 mm |
| 前輩 | 8.21 → 6.06° | 20.95 → 18.75 mm | 1.51 mm |

[逐格資料](cheers-tracks.json)包含五指與眼神、嘴角、下顎、左右臉頰等控制曲線。[檢查紀錄](cheers-geometry.json)的 `retake` 保存腕部角度和肩線比較，`shutter_samples` 保存快門前後的皮膚與衣料檢查。五個指腹與兩個掌墊的壓力由負載模型估計。手腕、肌腱、掌墊與指節用同一套皮膚修形。關節角度、皮膚變形及畫面上看得到的差異要分開評估。詳細步驟見[製作指南](../../../../../../guide.md#從一個笑容看出舉杯的重量)。

### 這次 CPU 的實測耗時

| 鏡位 | 每格取樣數 | 格數 | 每格耗時中位數 | 逐格耗時合計 |
| --- | ---: | ---: | ---: | ---: |
| 六人同場 | 48 | 146 | 237 秒 | 9 小時 48 分 |
| 個人近景 | 28 | 270 | 118 秒 | 9 小時 17 分 |
| 反側定格 | 28 | 6 | 112 秒 | 12 分 |
| 握杯特寫 | 40 | 12 | 207 秒 | 43 分 |

使用 Blender 4.3.2、Cycles 和四個虛擬 CPU，原生 1280 × 720。時間是通過驗收的每格模擬和渲染耗時合計，未含搭景、試拍、停機、失敗重試或剪輯。

### 在 CPU 重拍同一段

沿用[環境準備](#重做這組試驗)的 `blender_run` 和 `$work/motion/28d-*.npz`。在目前的 motionlab 目錄執行。先用 Git LFS 取回場景、角色與這裡的 `kanpai-grip-mv.mp4`、`kanpai-grip-mv-hq.mp4`、`kanpai-grip-720p.mp4`、`kanpai-grip-review.zip`。第一、二個檔案提供原曲時間軸、聲音與全曲其他鏡頭，後兩個提供上一輪的比較基準。

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
out="$work/cheers"
cache="$out/cache"
mkdir -p "$cache" "$out/export"
blender_run cheers_stage.py prepare "$work" "$cache"
blender_run cheers_stage.py inspect "$work" "$cache" --verbose
python3 cheers_audit.py "$work" "$cache" "$out/geometry.json" "$out/tracks.json"
KANPAI_TAKE="$work" KANPAI_CHEERS_CACHE="$cache" python3 -m unittest test_cheers

# 尚未拍攝也能檢查握姿
blender_run cheers_capture.py "$work" "$cache" "$out/arms"
python3 cheers_inspector.py "$work" "$cache" "$out/arms" "$out/trial"

# 六人同場，全景和三組雙人鏡頭
blender_run cheers_fibre.py stage "$work" "$cache" "$out/stage" \
  --samples 48 --width 1280 --passes 10 --shutter 126 --jobs 3
python3 cheers_audit.py "$work" "$cache" "$out/geometry.json" "$out/tracks.json" \
  --photography "$out/stage"
python3 cheers_edit.py "$out/stage" "$out/export"
python3 cheers_compare.py "$out/export"
```

拍攝用的 [cheers_fibre.py](cheers_fibre.py) 會載入 [cheers_stage.py](cheers_stage.py)。如果連續三次重建鄰近髮絲的接觸後仍然卡住，第四次會略微放寬髮根的移動權重。原本的直徑、位移限制及最後的碰撞檢查仍然生效。

拍攝前可以先用 `--frames 12 52 67 90 114 146` 拍六張同場樣片。要省時間看單人表演，可先試 `portraits` 並加 `--cast Bob Pony --offsets -4 4`。修改骨架、衣料或皮膚演算法後，請另開一個輸出目錄重建相依的快取。若只是中途暫停，保持程式與設定相同、重跑原指令即可續拍。

```bash
# 個人近景與反側定格都從相同的 3D 動作重新拍攝
blender_run cheers_fibre.py portraits "$work" "$cache" "$out/portraits" \
  --samples 28 --width 1280 --passes 10 --shutter 126
blender_run cheers_fibre.py portraits "$work" "$cache" "$out/reverse" \
  --samples 28 --width 1280 --passes 10 --shutter 126 --reverse --offsets -4
python3 cheers_edit.py "$out/stage" "$out/export" --portraits "$out/portraits" --closecut-movie
python3 cheers_design.py "$out/portraits" "$out/export"
python3 cheers_angles.py "$out/stage" "$out/portraits" "$out/reverse" "$out/export"
blender_run cheers_fibre.py macro "$work" "$cache" "$out/macro" --samples 40 --width 1280
python3 cheers_pressure.py "$out/stage" "$out/macro" "$out/tracks.json" "$out/export"
python3 cheers_inspector.py "$work" "$cache" "$out/arms" "$out/export" \
  --stage "$out/stage" --portraits "$out/portraits" --reverse "$out/reverse" --macro "$out/macro"
```

同場影片每秒 25 格，快門角 126°。負載、皮膚和袖片檢查都使用自己的快取。從 [cheers_stage.py](cheers_stage.py) 呼叫這輪選用的角色、鏡頭和表演控制，直接執行 [grip_stage.py](grip_stage.py) 仍可回到前一版。

## 六人握杯的受力與肌肉變形

[**六人握杯原速 · 5.84 秒**](kanpai-grip-720p.mp4) · [日文與正體中文字幕](kanpai-grip-lyrics.mp4) · [握杯版全曲 · 56.3 MB](kanpai-grip-mv.mp4) · [高碼率全曲 · 179.8 MB](kanpai-grip-mv-hq.mp4)

[**六人手部前後對照**](kanpai-grip-compare.mp4) · [半速看肌肉與指腹](kanpai-grip-study.mp4) · [原速側拍](kanpai-grip-hands.mp4) · [半速慢放](kanpai-grip-hands-half.mp4) · [手背與虎口](kanpai-grip-palms.jpg) · [旋轉手掌與同格檢視](kanpai-grip-review.zip)

**先看同一個人的同一格。** 前後對照影片左邊是前一輪的手腕校正，右邊是這次的受力版本。每人 45 格，六段共 10.8 秒。兩邊的攝影機分別跟著各版本的手移動。橫條共用 0 到 60 N 的刻度，顯示五個指腹的估計法向力。掌墊數值收在離線檢視檔。兩支半速影片都保留這次側拍的 270 格，放慢到 21.6 秒，不插補畫面，省略音軌。

**要看隱藏在杯把後面的部位**，下載 ZIP 解壓後，用新版瀏覽器開啟 `kanpai-grip.html`。選角色，關閉杯把，點一個指腹或掌墊，再拖曳旋轉。點「形變」看皮膚的起伏。切到「正片」「側拍」或「俯拍」可選「同格對照」拖動分界線。正片可跳到該角色的雙人鏡頭。俯拍只取每人一次舉杯的定格。檢視檔內的照片為 832 × 468 預覽，影片保留 1280 × 720。

[![六人同場，點圖看完整的居酒屋鏡頭](kanpai-grip.jpg)](kanpai-grip-720p.mp4)

這一版沿用第 28d 鏡的五個攝影段落。六人各自演完整段 146 格，攝影機在全景、三組雙人鏡頭、全景之間切換。畫面時間 5.84 秒，原生 1280 × 720、每秒 25 格。全曲從第 4271 格起，替換到第 4417 格之前，格號從 0 開始算。其餘 4,794 格沿用上版。

[六人的逐格控制](grip-tracks.json) 同時記錄前後版本。對照基準是 [上一版持杯動作](kanpai-izakaya-720p.mp4)。每格先算肩、肘、腕和杯子，再解出讓杯子維持這條軌跡的力。拇指和四指有不同的收緊時間。掌墊配合扭矩提供支撐，抬杯和煞停時的指腹接觸面積也隨之變化。

| 人物 | 持杯手 | 最大手腕偏折，舊 → 新 | 肩膀最高抬升，舊 → 新 | 掌部、前臂最大皮膚位移 |
| --- | --- | ---: | ---: | ---: |
| 短髮 | 右 | 7.94° → 7.26° | 16.29 → 12.83 mm | 1.58、2.03 mm |
| 後輩 | 右 | 9.51° → 7.87° | 22.64 → 17.91 mm | 1.75、0.67 mm |
| 馬尾 | 左 | 8.61° → 7.41° | 18.48 → 14.74 mm | 1.68、2.04 mm |
| 店長 | 左 | 8.10° → 7.46° | 23.59 → 19.94 mm | 2.23、2.47 mm |
| 主角 | 右 | 8.42° → 7.45° | 25.94 → 21.56 mm | 1.79、0.68 mm |
| 前輩 | 左 | 9.52° → 8.21° | 25.50 → 20.95 mm | 2.09、1.13 mm |

手腕偏折以肘到腕、腕到四個掌指關節中心的兩條軸量測。抬肩相對胸腔計算。最後一欄是指腹接觸校正前，肌肉控制帶動外露皮膚的最大位移。角色袖長不同，外露網格長度也不同。衣服底下的肌肉變形另用前臂碰撞體傳給兩層衣料。這些數據可以定位突跳，動作好不好看仍要看原速的表演。

### 哪一格能看出手指在出力

看短髮的右手。在半速拆解第 0.64 秒（居酒屋第 39 格），食指的估計法向力是 51.2 N，接觸面積約 61.8 mm²。到第 2.16 秒（第 58 格），兩者退到 39.5 N、52.6 mm²。杯子還拿在手上，手指已經鬆了一點。

- 左圖是側拍。下方灰線是上版，綠線是本次的手腕偏折與肩膀升降，圓點對應當格。
- 右上固定在杯把座標，從手背看肌肉和肌腱帶動的皮膚。暖色向外，冷色向內。色階在 ±1.5 mm 飽和，幾何位移維持原比例。手掌和前臂各自列出當格的最大位移。
- 右下從掌側看。黃色把藏在皮膚後面的接觸面投影到畫面上，包括五個指腹和兩塊掌墊。兩處重疊時會連成一片。黃色區域的大小會隨觀看角度改變，要讀實際模型估算的面積，請看前後對照或離線檢視檔。

在檢視檔中選「形變」，停在同一格切換「只看骨架」「加上肌肉」「完整握杯」。三者共用同一組關節角度和杯子位置。前兩項暫時移除杯把接觸校正，皮膚可能穿入杯把。最後一項才包含指腹壓縮、切向滑移與虎口校正。右欄握力固定顯示完成校正的估值。[匯出紀錄](kanpai-grip-review.json)可核對六人共 876 個姿勢的網格和烘焙來源。

### 在 CPU 重算握杯

這次用 Blender 4.3.2 的 Cycles 和 4 個虛擬 CPU。下表統計每格的模擬與渲染時間，未計入場景準備、重拍測試與剪輯。六人同場的 146 格構成正片，另外兩組用來檢查握杯動作。

| 鏡位 | 取樣數 | 格數 | 每格耗時中位數 | 各格耗時合計 |
| --- | ---: | ---: | ---: | ---: |
| 六人同場 | 48 | 146 | 216 秒 | 8 小時 58 分 |
| 個人側拍 | 28 | 270 | 117 秒 | 8 小時 47 分 |
| 虎口俯拍 | 28 | 6 | 97 秒 | 10 分 |

從[環境準備](#重做這組試驗)建立 `$work/motion/28d-*.npz`、確認已用 Git LFS 取回場景、角色和 `kanpai-izakaya-mv.mp4`、`kanpai-izakaya-mv-hq.mp4`。下面接續使用同一個 shell 的 `blender_run`。在空目錄開始，留出空間給無損格圖、EXR 和編碼暫存。剪輯腳本會讀舊版影片的原有聲軌。

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
out="$work/grip"
cache="$out/cache"
mkdir -p "$cache" "$out/export"
blender_run grip_stage.py prepare "$work" "$cache"
blender_run grip_stage.py inspect "$work" "$cache" --verbose
python3 grip_audit.py "$work" "$cache" "$out/geometry.json" "$out/tracks.json"
KANPAI_TAKE="$work" KANPAI_GRIP_CACHE="$cache" python3 -m unittest test_grip

# 先看手臂，可以在攝影前完成
blender_run grip_capture.py "$work" "$cache" "$out/arms"
python3 grip_inspector.py "$work" "$cache" "$out/arms" "$out/skin.html"

# 六人同場。需要試拍時可先加 --frames 12 52 67 90 114 146
blender_run grip_stage.py stage "$work" "$cache" "$out/stage" \
  --samples 48 --passes 10 --width 1280 --shutter 126 --jobs 3
python3 grip_audit.py "$work" "$cache" "$out/geometry.json" "$out/tracks.json" \
  --photography "$out/stage"
python3 grip_edit.py "$out/stage" "$out/export"

# 同一份動畫的六段手部側拍
blender_run grip_stage.py hands "$work" "$cache" "$out/hands" \
  --samples 28 --passes 10 --width 1280 --shutter 126
python3 grip_edit.py "$out/stage" "$out/export" --hands "$out/hands"
python3 grip_compare.py "$out/tracks.json" "$out/export/kanpai-grip-hands.mp4" \
  "$out/export/kanpai-grip-compare.mp4"
# 六張俯拍定格，加上舊版畫面做同格比較
blender_run grip_stage.py hands "$work" "$cache" "$out/top" \
  --overhead --offsets 0 --samples 28 --passes 10 --width 1280 --shutter 126
python3 grip_inspector.py "$work" "$cache" "$out/arms" "$out/export/kanpai-grip-review.zip" \
  --stage "$out/stage" --hands "$out/hands" --top "$out/top" \
  --previous kanpai-izakaya-review.zip --sheet "$out/export/kanpai-grip-palms.jpg" \
  --report "$out/export/kanpai-grip-review.json"
python3 grip_study.py "$out/export/kanpai-grip-review.zip" "$out/export/kanpai-grip-hands.mp4" \
  "$out/export/kanpai-grip-study.mp4"
```

**只重剪半速拆解**時可直接在這個目錄執行 `python3 grip_study.py kanpai-grip-review.zip kanpai-grip-hands.mp4 study.mp4`。先用 Git LFS 取回這兩個檔案，保留同名 JSON、逐格資料和舊版側拍的 JSON。這一步使用 FFmpeg、Pillow、NumPy、Noto Sans CJK、DejaVu Sans Mono 和 Node.js（本次為 24.22.1）。[拆解影片](grip_study.py)和[離線檢視檔](grip_inspector.py)共用[同一套 CPU 繪圖程式](grip_raster.cjs)。[接觸投影](grip_panels.cjs)逐格檢查七個受力支點是否落在皮膚與把手相貼的區域附近。播放成片和檢視檔都不需要安裝 Node.js。

前後對照沿用上一輪的 [六人側拍](kanpai-izakaya-hands.mp4) 和 [離線檢視檔](kanpai-izakaya-review.zip)，以 Git LFS 取回。兩版的鏡頭會各自跟手，適合比較輪廓與動作時間。分界線兩側的像素距離不能當成三維關節角度。

[握杯流程](grip_stage.py)可從中斷處繼續。已完成的 PNG 必須和同名 JSON 內的影像雜湊、鏡位、取樣與程式完全相符。換腳本、杯把或手指綁定，請另建輸出目錄並重算。若用單人測試，可在 `prepare`、`inspect`、`hands` 加 `--cast Pony`，整段的檢查和同場攝影需要六人的資料。

[逐格檢查](grip_exposure.py)在每格的前 0.175 格、中心和後 0.175 格評估杯把、指甲、拇指、袖口和衣層。[數值報告](grip-geometry.json)另列胸腔相對運動、手臂截面、眼睛、杯間距與實際渲染設定。取樣能抓到這些時間點的碰撞，時間點之間仍可能有短暫相交。肌肉採理想化收縮模型，握力屬動畫估值，均未做人體量測。

## 居酒屋的六人握杯

[**居酒屋原速，無字**](kanpai-izakaya-720p.mp4) · [日文與正體中文字幕](kanpai-izakaya-lyrics.mp4) · [六人持杯手特寫](kanpai-izakaya-hands.mp4) · [原速動作前後對照](kanpai-izakaya-compare.mp4) · [更新後的雙語全曲](kanpai-izakaya-mv.mp4) · [高位元率全曲](kanpai-izakaya-mv-hq.mp4) · [無聲半速特寫](kanpai-izakaya-hands-half.mp4)

[![居酒屋全景，點圖看 5.84 秒的舉杯](kanpai-izakaya.jpg)](kanpai-izakaya-720p.mp4)

[舉杯時的手腕，前後對照](kanpai-izakaya-wrist.jpg) · [從手背看到虎口](kanpai-izakaya-palms.jpg) · [關節檢視器](kanpai-izakaya-rig.html) · [關節檢視器截圖](kanpai-izakaya-rig.jpg) · [拇指校正前後](kanpai-izakaya-thumb.jpg) · [逐格驗證資料](izakaya-geometry.json) · [製作指南](../../../../../../guide.md#居酒屋握杯時的手腕)

這次把第 28d 鏡的演出放回居酒屋。原速片在 5.84 秒內依序切到三組人，再回到全景。六個角色用相同的 146 格時間軸驅動，手掌、衣服與髮束在切換機位時繼續動。雙人鏡只讓該組人物直接入鏡，其他角色仍參與反射和陰影。每格都以 Cycles 在 CPU 上算出 1280 × 720 的影像，25 fps，快門角 126°。

| 居酒屋格號 | 片內起點 | 攝影機看得到的人 |
| --- | ---: | --- |
| 1–39 | 0.00 秒 | 六人準備舉杯 |
| 40–60 | 1.56 秒 | 短髮、後輩 |
| 61–80 | 2.40 秒 | 馬尾、店長 |
| 81–106 | 3.20 秒 | 主角、前輩 |
| 107–146 | 4.24 秒 | 六人收勢 |

**看手腕可先播特寫。** 這支另拍的 10.80 秒影片將短髮、後輩、馬尾、店長、主角和前輩依序排開，每人取第一次舉高前 32 格至後 12 格。每個人的 45 格均以原速播放，配樂連續。這些鏡頭分別把一位演員放在同一間店裡，方便看指根、袖口和腕錶。

**同一格，兩版動作。** [前後並排影片](kanpai-izakaya-compare.mp4)的左欄是舊版，右欄是這次的演出。可以從 3.6 秒看馬尾舉杯，或從 9 秒看前輩的腕錶與袖口。兩個鏡頭分別跟著手腕，用相同的焦距、快門和時間點。每欄從 270 張原生 720p 算圖縮至 608 × 342。曲線量的是三維關節角度。音軌與手部特寫相同。

**離線逐格檢視器。** 下載[圖像版 ZIP](kanpai-izakaya-review.zip)，解壓縮後用瀏覽器開啟裡面的 HTML。檔案內含 692 張縮小的算圖，無聲播放。只看骨架也可以下載[精簡版 HTML](kanpai-izakaya-rig.html)。

- 選「前後對照」，按「播放」看一次完整抬杯，或按「循環舉杯」反覆看同一個人。
- 選「居酒屋與側拍」對回原鏡。切到「手背與虎口」可停在第一次舉高的瞬間，看指腹是否繞著杯把收緊。
- 選「轉動骨架」，按「原本最彎處」後在「持杯側」和「俯視」之間切換，分開看手背彎折和拇指對握。

**全曲只換一段。** 以[三鏡更新版](kanpai-performance-mv.mp4)為底，替換從 02:50.84 到 02:56.68 之間的 146 格。其餘 4,794 格逐格解碼對照，原音軌、36 個章節、57 組雙語歌詞的時間沿用原版。[剪輯紀錄](kanpai-izakaya-mv.json)列出來源、插入片段和輸出檔的雜湊。兩支 5.84 秒短片使用同一段短淡入、淡出的音樂。全曲保留完整 AAC 音軌。

### 重建居酒屋

先按[環境準備](#重做這組試驗)建立 `$work/motion/28d-*.npz`。要有 Git LFS 的居酒屋場景、人物基礎資產及 `kanpai-performance-mv.mp4`。用 Blender 4.3.2、C++ 編譯器、Noto Sans CJK、FFmpeg、系統 Python、NumPy、SciPy、Pillow 與 OIDN。在這個目錄使用絕對路徑的 `$work`。新算圖請給獨立資料夾。

```bash
out="$work/izakaya"
cache="$out/cache"
mkdir -p "$cache" "$out/export"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export KANPAI_PYTHON="$(command -v python3)"
render_izakaya_cpu() {
  local script="$1"
  shift
  blender -b --factory-startup -t 4 --python-exit-code 1 -P "$script" -- "$@"
}
render_izakaya_cpu izakaya_palm.py "$work" "$cache"
render_izakaya_cpu izakaya_probe.py "$work" "$cache" --face
render_izakaya_cpu izakaya_probe.py "$work" "$cache" --cloth
render_izakaya_cpu izakaya_section.py "$work" "$cache"
python3 izakaya_audit.py "$work" "$cache" "$out/check.json"
python3 wrist_inspector.py "$work" "$out/export/kanpai-izakaya-rig.html"

# 可選。先試兩個人和兩個時間點
render_izakaya_cpu toast_detail.py "$work" "$cache" "$out/look" Bob Senior \
  --samples 10 --width 832 --offsets -28 0

# 整段、兩種短片、全曲，再檢查實際算圖
render_izakaya_cpu izakaya_stage.py "$work" "$cache" "$out/stage" \
  --samples 48 --shutter 126 --passes 10 --review-first
render_izakaya_cpu izakaya_refine.py stage "$work" "$cache" "$out/stage"
python3 izakaya_edit.py "$out/stage" "$out/export"
python3 izakaya_audit.py "$work" "$cache" "$out/export/izakaya-geometry.json" \
  --photography "$out/stage"

# 六人各自的側拍，以及同一格的前版與俯拍
render_izakaya_cpu izakaya_refine.py hands "$work" "$cache" "$out/hands" --samples 28
render_izakaya_cpu toast_detail.py "$work" "$cache" "$out/older" --before --samples 22 --offsets 0
render_izakaya_cpu toast_detail.py "$work" "$cache" "$out/top" --overhead --samples 22
python3 toast_replay.py "$out/hands" "$out/stage" "$out/export/kanpai-izakaya-hands.mp4"
python3 toast_proof.py "$out/older" "$out/hands" "$out/stage" "$out/export/kanpai-izakaya-wrist.jpg"
python3 toast_proof.py "$out/hands" "$out/top" "$out/stage" "$out/export/kanpai-izakaya-palms.jpg" --overhead
render_izakaya_cpu toast_detail.py "$work" "$cache" "$out/previous" --before --samples 28
python3 toast_compare.py "$out/stage" "$out/previous" "$out/hands" \
  "$out/export/kanpai-izakaya-hands.mp4" "$out/export/kanpai-izakaya-compare.mp4"
# 圖像版離線檢視器需要 Pillow 支援 WebP
python3 wrist_inspector.py "$work" "$out/export/kanpai-izakaya-both.html" \
  --photos "$out/stage" "$out/hands" "$out/previous" "$out/top" --moving-before
python3 -m zipfile -c "$out/export/kanpai-izakaya-review.zip" "$out/export/kanpai-izakaya-both.html"
KANPAI_TAKE="$work" python3 -m unittest test_izakaya
```

如果只有上一版的六張定格，略過完整的 `previous` 算圖和 `toast_compare.py`。執行 `wrist_inspector.py` 時移除 `--moving-before`，把 `--photos` 的第三個路徑改成 `$out/older`。這樣可以用舊版定格對照舉高時的新版，仍可同步播放新版的居酒屋與側拍。

[攝影程式](izakaya_stage.py)會為每格寫下 PNG 和 JSON。可先加 `--frames 12 52 67 90 114` 算一格全景、三格雙人和一格收勢，再移除這個參數續算。程式會核對檔案、動作、手掌快取、場景和算圖參數。改手臂或手指時先重做接觸快取，改材質或機位也要換算圖目錄，避免混用。導出前，[合成程式](izakaya_edit.py)會檢查 146 格的原生解析度、重複格、字幕像素及全曲接點。[特寫程式](toast_replay.py)另檢查 270 格，逐人確認演出和場景的來源相符。

[髮絲補拍](izakaya_refine.py)會從已建立的居酒屋算圖記錄找出缺格和仍有交疊的格號。每個髮型先跑十輪，若還有交疊，就從這格的髮絲位置重新找鄰近的線段，局部解開接觸，保留髮根與髮身原本的移動上限。補拍沿用既有的相機與場景，並把搜尋次數、接觸數量和髮絲位移寫入 `refinements`。側拍在每格曝光前做相同檢查。

### 換手型或換把手時

[拇指校正程式](izakaya_thumb_fit.py)只在換手模、手勢或杯把時才需要。下列命令掃過六人的 438 個姿勢，留下 73 個採樣點給每個角色。部分姿勢會故意彎過頭，讓程式找出交叉的邊界。擬合時排除交叉點。[本次校正資料](izakaya-thumb.json)可與自己的結果對照。

```bash
render_izakaya_cpu izakaya_thumb_fit.py "$work" "$out/sweep"
python3 izakaya_thumb_fit.py "$work" "$out/sweep" --report "$out/fit.json"
```

`anchors` 的前兩個係數是兩根末節骨上的比例位置，後兩個係數把錨點的距離換算成皮膚間隙。把合適的數值放到 [THUMB_SUPPORT](izakaya_motion.py)，重算 `izakaya_palm.py` 再跑檢查。若新姿勢的指根交叉，先固定拇指掌骨，把彎曲分配到後面兩節。只有間距正確還不夠，指甲、杯柄、袖口和手錶都要再看一次。每輪只對應同一套程式和快取。

## 六人舉杯與臉型校正

[**六人舉杯，9.12 秒**](kanpai-toast.mp4) · [設定、棚拍與持杯側動作，半速](kanpai-toast-design.mp4) · [同格修正前後](kanpai-toast-compare.jpg) · [可旋轉的骨架檢視器](kanpai-toast-rig.html)

[![六人各自的舉杯高點，點圖開啟同格對照](kanpai-toast-front.jpg)](kanpai-toast-compare.jpg)

[設定稿、上一版與本次棚拍](kanpai-character-compare.jpg) · [六人臉型大圖](kanpai-character-cast.jpg) · [兩位女生的微笑、開口與大笑](kanpai-character-expressions.jpg) · [製作方法和角色差異](../../../../../../guide.md#六人舉杯與臉型校正)

[居酒屋同格四角度](kanpai-toast-location.jpg) · [六人全景](kanpai-toast-ensemble.jpg) · [短髮和後輩](kanpai-toast-bob-junior.jpg) · [馬尾和店長](kanpai-toast-pony-host.jpg) · [主角和前輩](kanpai-toast-lead-senior.jpg)

第 28d 鏡每人有 146 格。這支舊版棚拍保留當時的全曲剪輯，單獨拍六個人的舉杯。原速版是 480 × 480、25 fps、每像素 6 次取樣。六人各 38 格共 228 格，全部使用 Cycles CPU 和 CPU 降噪。原曲 10.80 到 19.92 秒是無歌詞間奏。半速版無聲，1280 × 720 畫面左、中兩欄為定格，右欄保留 480 × 480 動畫尺寸，每格顯示兩次。[剪輯紀錄](kanpai-toast.json)保存各人的格號和檔案摘要。

**檢查順序**　先看同格對照左、中兩欄的肩線、手肘和杯柄，再看右欄確認表情和手指。三欄共用新版臉模，左欄沿用原始手臂及杯子動作。短髮原動作會越過補光燈，左中欄以相同的後移燈位另拍一對。其餘五人的中欄直接取自影片。下載骨架 HTML 後離線打開，選角色、拖曳視圖、逐格看完整 146 格。每手保留 15 段手指的原有局部旋轉。此輪只有一人一杯，未驗證多人碰杯或布料動力學。

| 試片順序 | 取自 28d 的格號 | 對照圖格號 | 持杯手 |
| --- | ---: | ---: | --- |
| 短髮 | 33–70 | 63 | 右 |
| 後輩 | 23–60 | 54 | 右 |
| 前輩 | 37–74 | 66 | 左 |
| 馬尾 | 25–62 | 54 | 左 |
| 主角 | 26–63 | 57 | 右 |
| 店長 | 40–77 | 69 | 左 |

[手臂與杯子](toast-audit.json) · [逐格數據](toast-audit.csv) · [袖山和袖口](toast-sleeves.json) · [相鄰的手臂、衣袖和酒杯](toast-spacing.json) · [眼睛、眼鏡和嘴唇](toast-geometry.json)

### 用 CPU 重建舉杯試片

依[環境準備](#重做這組試驗)取得 Blender 4.3.2、系統 Python、NumPy、Pillow、OIDN、FFmpeg、Noto Sans CJK 和 Git LFS 素材，跑完 `bash casting/make.sh "$work" prepare`。以下從這個目錄執行，`$work` 為絕對路徑，內含 `motion/28d-*.npz`。使用專案已有的表情曲線，無須下載新模型或連接雲端算圖服務。先用新的輸出目錄避免覆蓋其他試拍。

```bash
out="$work/character-toast"
mkdir -p "$out"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export KANPAI_PYTHON="$(command -v python3)"
render_toast_cpu() {
  local script="$1"
  shift
  blender -b --factory-startup -t 4 --python-exit-code 1 -P "$script" -- "$@"
}
render_toast_cpu toast_audit.py "$work" "$out/toast-audit.json" --surfaces --csv "$out/toast-audit.csv"
render_toast_cpu toast_spacing.py "$work" "$out/toast-spacing.json"
render_toast_cpu sleeve_audit.py "$work" --output "$out/toast-sleeves.json"
render_toast_cpu inspect_character.py "$work" "$out/toast-geometry.json"
python3 toast_view.py "$work" "$out/kanpai-toast-rig.html"

# 選用。先只拍短髮女生預備、中途和舉杯三格
render_toast_cpu toast_studio.py "$work" "$out/test" Bob --offsets -30 -15 0

render_toast_cpu character_studio.py "$out/plates" --expressions --width 720 --samples 16
python3 ../../proofs.py "$out/plates" "$out/kanpai-character-cast.jpg" --cast
python3 toast_cast.py "$out/kanpai-character-cast.jpg" "$out/kanpai-character-compare.jpg"
python3 ../../proofs.py "$out/plates" "$out/kanpai-character-expressions.jpg"
render_toast_cpu toast_studio.py "$work" "$out/reel" --front --offsets 0
render_toast_cpu toast_studio.py "$work" "$out/reel" --pairs
render_toast_cpu toast_studio.py "$work" "$out/reel"
python3 toast_cut.py "$out" "$out"

# 保留所有演員在原場景裡的位置。需要 Git LFS 的 atelier/shots/28d.blend
render_toast_cpu toast_location.py "$work" "$out"
ffmpeg -nostdin -v error -threads 1 \
  -i "$out/kanpai-toast-ensemble.jpg" -i "$out/kanpai-toast-bob-junior.jpg" \
  -i "$out/kanpai-toast-pony-host.jpg" -i "$out/kanpai-toast-lead-senior.jpg" \
  -filter_complex_threads 1 -filter_complex \
  '[0:v]scale=960:540:flags=lanczos,setsar=1[a];[a][1:v][2:v][3:v]xstack=inputs=4:layout=0_0|968_0|0_548|968_548:fill=0x211f22[out]' \
  -map '[out]' -frames:v 1 -q:v 1 -y "$out/kanpai-toast-location.jpg"
KANPAI_TAKE="$work" python3 -m unittest test_toast
```

[居酒屋試拍](toast_location.py)固定在第 63 格，使用第 28d 鏡的佈景、燈光和四個機位。全景為 1280 × 720，每像素取樣 12 次。三組雙人鏡為 960 × 540，每像素取樣 8 次。只重拍其中一組時，在命令最後加上 `--views lead-senior` 等機位名稱。更換動作格加 `--frame 54`。各鏡頭都使用同一動作格，方便檢查手臂朝向和杯子的遮擋。只拍定格，未替換全曲。

[表情控制](toast_acting.py)與[舉杯 IK](toast_performance.py)可以單獨匯入。選用 [CharacterHead](character.py)，在骨架烘焙前呼叫 [fit(actor, take)](sleeve_fit.py)。衣袖校正使用獨立的點快取，同一件衣服不要再套用另一份 drape 快取。套回場景前，應重新檢查舞台座標、相鄰演員和杯子距離。

## 側面髮量與笑眼

[**六人近景，720p・9.12 秒**](kanpai-refined-closeups.mp4) · [設定稿、棚拍、居酒屋演出三欄對照](kanpai-refined-design.mp4) · [上一版與本次同格慢放](kanpai-refined-compare.mp4)

[![上排是設定稿，下排是本次六人棚拍。點圖播放三欄對照片。](kanpai-refined-cast.jpg)](kanpai-refined-design.mp4)

[女生三種表情](kanpai-refined-expressions.jpg) · [前後版固定微笑五角度](kanpai-refined-turns.jpg) · [上次近景](kanpai-likeness-closeups.mp4) · [為什麼要調髮束走向和內層](../../../../../../guide.md#側面髮量與笑眼)

**從哪一版看起。** [正片](kanpai-refined-closeups.mp4)沿用原曲 10.80 至 19.92 秒的間奏，這段沒有歌詞。原生 1280 × 720、25 fps，Cycles 每像素 20 次取樣，六人共 228 格。這是一段獨立試片，沒有更換全曲。兩個對照版都無聲、半速、18.24 秒，畫面下方的數字是各自的動作格號。

- [三欄片](kanpai-refined-design.mp4)把[設定稿](../../../atelier/references/heads.png)、本次 Cycles 棚拍和居酒屋影片並排。左中兩欄是定格，右欄是重新算出的動畫。棚拍和正片使用同一套新頭模，燈光、表情、角度和鏡頭不同。
- [兩欄片](kanpai-refined-compare.mp4)左邊是上一版，右邊是本次修形。固定機位、燈光、身體和頭部動作，兩側同尺寸裁切。女生另調了眼神、嘴角和臉頰的時序。
- 離線頁可以選人、選表情、逐格檢查或播放單鏡。「看前版動態」停在同一個動作格切換影片，「看前版棚拍」則只切換定姿。女生另有「五角度對照」，固定微笑，從左 60° 到右 60° 檢查臉頰與髮尾。

| 正片起點 | 角色 | 本次調整 | 建議停格 |
|---|---|---|---|
| 0.00 秒 | 短髮 | 收耳側髮束、後頸內層和外輪廓，加 28 束捲尾，調整嘴角及眼瞼 | 13、31、38、47 |
| 1.92 秒 | 馬尾 | 固定髮圈附近的根部，錯開長束末端，讓臉頰在嘴角之後抬起 | 53、63、75 |
| 4.08 秒 | 後輩 | 提高鼻尖和嘴部，縮短下巴，調上唇遮住牙齒的程度 | 32 |
| 5.28 秒 | 前輩 | 讓寬臉頰平順過渡到稍長的下巴，配合圓框調眼形 | 28、38 |
| 6.48 秒 | 店長 | 增加鼻翼和兩頰的體積，收下巴前緣 | 37、43 |
| 7.68 秒 | 主角 | 收窄下顎並拉長下半臉，保留鏡架位置 | 31、41 |

[角色模型](refinement.py)在產生表情形狀鍵前改基礎網格，並在髮束綁定前同步改中心線、截面和細髮。[表演](reaction.py)保留上一輪的 GNM 求值曲線。女生的眼神先跟來客接觸，再短暫移向抬起的手，兩側臉頰比原曲線晚約一至兩格。使用原有角色和設計圖，這輪沒有額外訓練或採集真人資料。

### 近景驗證

[髮束檢查](inspect_likeness.py)只配對第二輪直徑至少 8 mm 的同一截面，以截面中心到最遠點距離的兩倍作為直徑。排除新增捲尾所在的碎髮組。下表呈現粗髮束的局部變化，整體剪影需另看五角度棚拍。

| 角色與部位 | 截面數 | 前版平均直徑 | 本次平均直徑 |
|---|---:|---:|---:|
| 短髮臉頰旁 | 572 | 15.18 mm | 11.92 mm |
| 短髮耳側 | 787 | 12.50 mm | 9.25 mm |
| 馬尾臉側 | 673 | 12.21 mm | 8.92 mm |
| 馬尾長束 | 2,731 | 21.41 mm | 17.16 mm |

兩人的[動態檢查](refined-groom.json)覆蓋 102 格，活動髮束外殼和眼周至下巴的中央臉部及臉頰未檢出交叉。這項檢查以細分前的網格為準，沒有涵蓋髮根、頭皮和每一根細髮。[眼瞼、嘴唇和眼鏡紀錄](refined-geometry.json)來自六鏡實際姿勢，共 456 次眼部檢查。兩類檢查都不能判定角色和設定稿的相似度。

[正片紀錄](kanpai-refined-closeups.json)保留分段雜湊、取樣、髮絲碰撞抽查與音軌資訊。[兩欄](kanpai-refined-compare.json)和[三欄](kanpai-refined-design.json)都在編碼後解碼回讀，逐格與各自來源的亮度比對。

本輪六個 Modal L4 任務均已關閉，每批 4 CPU、11 GiB。依時限預留約 2.37 美元，按各批實際經過秒數加 16 秒估計約 1.49 美元。查詢時六批尚未入帳，最後金額以 Modal 帳單為準。棚拍、剪接與驗證在本機完成。

### 重建這次六鏡

先用 Git LFS 取回本次和上一版正片，在本目錄執行。離線頁含兩個影片和五張圖，瀏覽器開啟後不需連網。

```bash
python3 portrait_review.py . "$HOME/kanpai-refined-review.html" --refined
python3 -m unittest test_reaction test_likeness
```

要重新算圖，依[動作及角色準備](#重看與重建近景)建立 `$work`，準備 Blender、動作和綁定資料。以下用空白的 `studio-r3` 和 `parts-r3`，與前兩輪分開。

```bash
studio="$work/studio-r3"
blender -b --factory-startup -t 4 --python-exit-code 1 -P portrait_proofs.py -- "$studio" 24
blender -b --factory-startup -t 4 --python-exit-code 1 -P portrait_proofs.py -- "$studio" 24 --cast
blender -b --factory-startup -t 4 --python-exit-code 1 -P portrait_proofs.py -- "$studio" 10 --turns
python3 ../../proofs.py "$studio" "$work/kanpai-refined-expressions.jpg"
python3 ../../proofs.py "$studio" "$work/kanpai-refined-cast.jpg" --cast
python3 turn_sheet.py "$studio" "$work/kanpai-refined-turns.jpg" --refined
blender -b --factory-startup -t 4 --python-exit-code 1 -P inspect_likeness.py -- "$work" "$work/refined-groom.json"
blender -b --factory-startup -t 4 --python-exit-code 1 -P inspect_reaction.py -- "$work" "$work/refined-geometry.json"

# 預設僅檢查組包與預算。加入 --render 才會產生付費工作。
for actor in Bob Pony Junior Senior Host Lead; do
  python3 reaction_gpu.py "$work" "$work/parts-r3" "$actor"
done
# 六人十二段和收據均到齊後
film="$work/kanpai-refined-closeups.mp4"
python3 reaction_cut.py "$work/parts-r3" "$film"
python3 likeness_compare.py "$film" "$work/kanpai-refined-compare.mp4" --refined
python3 design_cut.py "$film" "$work/kanpai-refined-cast.jpg" "$work/kanpai-refined-design.mp4"
python3 portrait_review.py "$work" "$work/kanpai-refined-review.html" --refined
```

## 六人臉型修正

本節記錄第二輪。要重算這一輪的頭模、棚拍和測量，請使用 [695dce2](https://github.com/clarencechien/omnipoc/tree/695dce2aae3dc06a148a9abb59c3623aeafaf2f9/kanpai/blender/anime/casting/quest/motionlab) 的程式。現行分支的 `--portrait`、棚拍和測量都已套用上節的新版。

[**播放居酒屋近景，9.12 秒**](kanpai-likeness-closeups.mp4) · [左舊右新，半速 18.24 秒](kanpai-likeness-compare.mp4) · [六人設定與棚拍](kanpai-likeness-cast.jpg) · [兩位女生的三種表情](kanpai-likeness-expressions.jpg) · [固定微笑的五個角度](kanpai-likeness-turns.jpg)

[![上排是設定圖，下排是修形後的六人，點圖播放近景](kanpai-likeness-cast.jpg)](kanpai-likeness-closeups.mp4)

**先看片頭四秒。** 短髮從側面回頭，馬尾在 1.92 秒接鏡。兩人的[新頭模](likeness.py)把耳下的下顎線提起，收了下巴前緣，調整笑眼、唇形和臉頰。短髮的髮尾向頸後收，額前補了幾束細髮。馬尾讓大髮束互相錯開，保留耳前細捲。後輩在 4.08 秒、前輩在 5.28 秒、店長在 6.48 秒、主角在 7.68 秒接鏡。四人各自重調臉寬、下顎曲率、嘴角及下巴，保留原先的造型和年齡差。主角的變化較小，女生的髮尾和笑容仍比設定圖整齊。

**如何看出修形的效果。** [前一輪](#六人表情近景)已完成六人的表情曲線，當時只調了兩位女生的基礎臉型。本輪沿用六鏡的演出、機位、燈光和原曲 10.80 至 19.92 秒的間奏。這段沒有歌詞，未改動全曲。正片是 1280 × 720、25 fps、Cycles 20 samples，228 格全部重新算圖。[慢放程式](likeness_compare.py)在前後版本各取相同位置的 640 × 600 畫素，保留原尺寸，每格顯示兩次。下緣顯示各自的動作格號。慢放無聲。

| 檢查 | 方法與範圍 |
|---|---|
| [髮束厚度](likeness-groom.json) | [量測程式](inspect_likeness.py)以截面各點到中心的最大距離乘二估計直徑。只配對前版直徑至少 8 mm 的同一截面，排除新增的碎髮組。短髮臉周 92 個截面的平均值從 13.14 降至 10.58 mm，馬尾臉周 68 個從 11.66 降至 8.92 mm，後方高馬尾 3,223 個從 23.47 降至 19.21 mm。 |
| 動態接觸 | 兩位女生共 102 格，取眼周到下巴之間的中央臉部和雙頰，用細分前的三角網格檢查活動髮束外殼，未檢出相交。這項檢查不涵蓋頭皮、髮根和單根細髮。[分段記錄](kanpai-likeness-closeups.json)另列六人的髮絲碰撞抽查。 |
| [表情與眼鏡](likeness-geometry.json) | [逐格檢查](inspect_reaction.py)覆蓋 456 次眼部，其中 46 次全閉，最大閉眼接縫小於 0.001 mm。唇線、眼瞼和眼鏡檢查未觸發警告。 |
| [剪輯核對](kanpai-likeness-compare.json) | 對照來源區間、聲軌與畫格雜湊，檢查慢放的 456 格左右兩欄各自與來源畫面的亮度差。 |

六批 L4 工作均已關閉，每批 4 CPU、11 GiB。按時限預留約 2.37 美元，按每批實際經過秒數加 16 秒估計約 1.44 美元。查詢時六批尚未出現在帳單，金額以 Modal 最終入帳為準。本機完成棚拍、網格檢查與剪輯。

### 重建修形試片

本目錄下先用 Git LFS 取回兩版近景。離線審片頁可選角色、切換前後版棚拍、慢放或用方向鍵逐格看。短髮與馬尾另有「五角度對照」，左右各 30°、60° 加正面，第一、二欄為舊版及新版模型。選表情可回到設定稿。

```bash
python3 portrait_review.py . "$HOME/kanpai-likeness-review.html" --likeness
python3 -m unittest test_reaction test_likeness
```

要重算，沿用[近景的準備步驟](#重看與重建近景)與 `xr-curves.json`，保留角色動作、髮束和揮手資料，另建空白輸出目錄。下列棚拍和網格檢查使用本機。五角度棚拍固定表情與燈光，每格 480 × 480，整座模型旋轉。影片中的轉頭則由骨架演出。

```bash
studio="$work/studio-r2"
blender -b --factory-startup -t 4 --python-exit-code 1 -P portrait_proofs.py -- "$studio" 24
blender -b --factory-startup -t 4 --python-exit-code 1 -P portrait_proofs.py -- "$studio" 24 --cast
blender -b --factory-startup -t 4 --python-exit-code 1 -P portrait_proofs.py -- "$studio" 10 --turns
python3 ../../proofs.py "$studio" "$work/kanpai-likeness-expressions.jpg"
python3 ../../proofs.py "$studio" "$work/kanpai-likeness-cast.jpg" --cast
python3 turn_sheet.py "$studio" "$work/kanpai-likeness-turns.jpg"
blender -b --factory-startup -t 4 --python-exit-code 1 -P inspect_likeness.py -- "$work" "$work/likeness-groom.json"
blender -b --factory-startup -t 4 --python-exit-code 1 -P inspect_reaction.py -- "$work" "$work/likeness-geometry.json"

# 本機組包與預算檢查。啟用付費傳送要另外指定 --render。
for name in Bob Pony Junior Senior Host Lead; do
  python3 reaction_gpu.py "$work" "$work/parts-r2" "$name"
done
# 取得完整的十二段 GPU 影片與收據後，在本機接片
python3 reaction_cut.py "$work/parts-r2" "$work/kanpai-likeness-closeups.mp4"
python3 likeness_compare.py "$work/kanpai-likeness-closeups.mp4" "$work/kanpai-likeness-compare.mp4"
python3 portrait_review.py "$work" "$work/kanpai-likeness-review.html" --likeness
```

## 六人表情近景

此節說明前一輪試片。要重算當時的畫面，使用 [b08a506](https://github.com/clarencechien/omnipoc/tree/b08a50649cab49c699cfa45b75996642a1445f1a/kanpai/blender/anime/casting/quest/motionlab) 的程式與素材。原片與檢查報告均保留。

[**播放居酒屋近景，9.12 秒**](kanpai-xr-closeups.mp4) · [女生上次試拍與新版，半速 6.88 秒](kanpai-xr-compare.mp4) · [兩位女生的三種表情](kanpai-xr-expressions.jpg) · [六人設定稿與棚拍](kanpai-xr-cast.jpg)

[![短髮和馬尾在棚裡的三種表情，點圖播放正片](kanpai-xr-expressions.jpg)](kanpai-xr-closeups.mp4)

六位角色在同一間居酒屋各演一個反應。原生 1280 × 720、25 fps，Cycles 每像素 20 次取樣。228 格全部重新渲染，配樂用原曲 10.80 至 19.92 秒的間奏，這段沒有歌詞。這是第 03 鏡的選角試片，時長超過原鏡，未替換全曲。半速版無聲，只取[上次試拍](../lab/welcome.mp4)和新版都有的動作格，短髮 11 至 48、馬尾 49 至 96。左側舊片固定放大 1.25 倍，讓兩邊臉的大小接近。左右有相同的手勢時間基準，頭部朝向、鏡頭及燈光有調整。

| 片中起點 | 演員 | 動作來源格 | 看哪裡 |
|---|---|---:|---|
| 0.00 秒 | 短髮 Bob | 11–58 | 看向門口，短眨後抬手，嘴角先起、下顎再打開 |
| 1.92 秒 | 馬尾 Pony | 43–96 | 頭跟著視線移動，微笑加深，臉頰跟著托起眼瞼 |
| 4.08 秒 | 後輩 Junior | 19–48 | 揮手前先眨眼，笑完仍留一點嘴角高度 |
| 5.28 秒 | 前輩 Senior | 18–47 | 隔著鏡框轉頭，收斂笑容的開口幅度 |
| 6.48 秒 | 店長 Host | 25–54 | 微微低頭後笑起來，補光避開嘴角的硬影 |
| 7.68 秒 | 主角 Lead | 16–51 | 低頭、眨眼，再抬眼回應 |

**臉和表演各改了什麼。** [近景頭模](portrait.py)為短髮和馬尾調整眼距、眼裂、虹膜與高光、鼻尖、嘴唇及下顎輪廓。六人都新增左右獨立的閉眼、瞇眼、臉頰、眉頭與眉尾形狀鍵，眼瞼分四段處理閉合與瞇眼的組合。其餘四人保留原本臉型。棚拍是新版頭模搭配舊有定姿，可和[舊版棚拍](../../expression.jpg)看同一個姿勢。短髮的髮尾和馬尾的瀏海仍比設定稿厚，大笑轉頭時鼻尖、臉寬與下巴也還有差距。

[表情設計](xr_acting.py)的六套節奏輸入 GNM OpenXR Head。每人 102 格，共用 21 個 OpenXR 輸入。每格量 68 個標記，產出 15 條[控制曲線](xr-curves.json)，再由[演出程式](reaction.py)把注視目標轉入頭骨座標，調整嘴唇接觸與搖頭時機。只有臉部位移參與校準，GNM 的臉型和模型權重都沒有放入影片或算圖包。這是手排節奏搭配模型求值，與[從影片讀回動作](#用-gnm-量眼瞼和嘴唇)分開。這輪沒用真人臉捕。

**檢查與限制。** [網格紀錄](xr-geometry.json)按拍攝格數逐格檢查，兩眼共 456 次，其中 46 次全閉，眼瞼最大縫隙 0.000030 mm。眼瞼、嘴唇與眼鏡未觸發[檢查程式](inspect_reaction.py)的警告。這是指定邊界和碰撞對的檢測，不能判定像不像設定稿。後期再核對[正片](kanpai-xr-closeups.json)每格解碼後的雜湊、音軌長度及[慢放版](kanpai-xr-compare.json)的來源區間。店長第一輪照明在下巴留下硬影，分開吧台燈和演員補光後，另拍 30 格。成片只使用補光後的版本。看[同一格的燈光差異](kanpai-xr-host-light-proof.jpg)，左邊是初拍，右邊是重拍。

### 重看與重建近景

在本目錄執行。要同時看設定稿、舊版或新版棚拍和片中演出，先透過 Git LFS 取回正片。使用 Python 3.11 以上、NumPy 與 Pillow，[產生器](portrait_review.py)會把素材直接寫入單一離線 HTML。用瀏覽器開啟，選角色、表情或播放這一鏡，左右鍵可逐格看。

```bash
python3 portrait_review.py . "$HOME/kanpai-xr-review.html"
python3 -m unittest test_reaction
```

若要重算，照 [Quest 準備角色動作](../README.md#角色動作與檢查)在獨立工作目錄建立 `$work/motion/11-角色名.npz`，按[上一輪試拍步驟](../lab/README.md#重建)準備女生的身形、髮根和手勢檔。這次在那組指令中指定 `study="$work/lab"`。保留 `Bob` 與 `Pony` 目錄裡的 `field.npz`、`links.npz` 和 `hands/Wave.npz`。準備 [Blender 環境](../../BUILD.md#環境)。使用現有曲線可以跳過下載 GNM。

```bash
# 選用。依「用 GNM 量眼瞼和嘴唇」準備 gnm、glr 與相依套件，這一步只讀兩份資料。
PYTHONPATH="$gnm:$work/gnm-deps" python3 xr_acting.py \
  "$glr/model/gnm_openxr_head.npz" "$glr/head_sparse_68.txt" "$work/curves.json"
cmp "$work/curves.json" xr-curves.json

# 指定角色和格號試拍。不加 --portrait 時維持原版 03 的行為。
blender -b --factory-startup -t 4 --python-exit-code 1 -P ../shoot.py -- \
  "$work" 03 --portrait Bob --frames 34 38 --samples 20
blender -b --factory-startup -t 4 --python-exit-code 1 -P inspect_reaction.py -- \
  "$work" "$work/geometry.json"

# 三表情與六人定姿
blender -b --factory-startup -t 4 --python-exit-code 1 -P portrait_proofs.py -- "$work/studio" 24
blender -b --factory-startup -t 4 --python-exit-code 1 -P portrait_proofs.py -- "$work/studio" 24 --cast
python3 ../../proofs.py "$work/studio" "$work/expressions.jpg"
python3 ../../proofs.py "$work/studio" "$work/cast.jpg" --cast
```

[遠端算圖](reaction_gpu.py)需要 Modal Python 套件。預設只在本機組包和計算上限，指定 `--render` 才會送出付費工作。六人一人一批，各分兩段傳回。只打包當事人的動作及算圖素材，音樂在本機剪接。以同一輸出目錄的紀錄鎖定累計預留額度，依這次的 L4、4 CPU、11 GiB 配置及時限，六批加店長重拍合計預留 2.5983 美元。七批都已關閉。依各批執行秒數加 16 秒估算，合計約 1.65 美元，含一次重拍。費率和實際帳單以服務商為準。

```bash
# 本機試組包
python3 reaction_gpu.py "$work" "$work/parts-xr" Bob
# 有完整的六人 GPU 分段與收據後，接成正片和比較片。
# 此次另有 Host-retake。從目前版重算一次的話，店長已使用新版燈光，可省略 --retake Host。
python3 reaction_cut.py "$work/parts-xr" "$work/kanpai-xr-closeups.mp4" --retake Host
python3 reaction_cut.py "$work/kanpai-xr-closeups.mp4" "$work/kanpai-xr-compare.mp4" --compare
```

## 三鏡更新版

[**下載雙語全曲，3 分 17.60 秒 · 49.2 MB**](kanpai-performance-mv.mp4) · [三鏡合剪，19.12 秒](kanpai-performance-cut.mp4) · [上下同步對照](kanpai-performance-sync.mp4)

[![河岸提包、壽星拍手、雪夜離店](kanpai-performance.jpg)](kanpai-performance-cut.mp4)

| 鏡頭 | 全曲起點 | 短片起點 | 格數 | 試拍採用的修改 |
|---|---:|---:|---:|---|
| 23 河岸 | 2:02.04 | 0:00.00 | 116 | 混合步態、提包握點、停步與髮頂留白。第 71 格看空手擺臂 |
| 27 生日 | 2:25.28 | 0:04.64 | 290 | 重排主角 11 次拍合，右手主拍、左手承接。第 125 格看第一次接觸 |
| 30a 離店 | 3:05.40 | 0:16.24 | 72 | 五人以足部 IK 配合上半身插補，保留揮手。第 63 格主角左手讓開西裝前片 |

表格的時間單位是分、秒與百分之一秒。這三鏡用 Cycles 在 CPU 上以 1280 × 720、25 fps 輸出，三鏡各為 18、19、20 次取樣。三鏡都套用了袖山處理與 SimReady 材質。臉部特徵點、GEM-X 和 GNM 骨長試驗供量測使用，沒有用推算值覆蓋正片中的臉或雙手。

**怎麼比對。** 上下對照版共用同一段原曲，兩排各保留 1280 × 720，刻意不放歌詞以免遮到手和提包。試拍同時改動好幾項，想單看材質可看[四組同姿勢對照](kanpai-fabric.png)。三鏡合剪保留四段雙語歌詞，三段音樂各自取自原曲並在切點短暫淡入淡出。第 30a 鏡從最後一句歌詞結束處進入尾奏。

**全曲怎麼驗。** 換鏡後、燒字前逐格核對解碼雜湊，其他 33 鏡的 4,462 格和原母片相同。整首原曲保留原 AAC 音軌與 36 個章節。重新壓製雙語版後，對 57 段歌詞逐句驗開頭、中間、末尾，另查 106 個相鄰空檔，共 277 格。壓製完成的影像會因燒字和重新編碼而變化。

[三鏡剪輯紀錄](kanpai-performance-cut.json) · [同步對照紀錄](kanpai-performance-sync.json) · [換鏡母片紀錄](kanpai-performance-source.json) · [雙語全曲驗證](kanpai-performance-mv.json)

從 GitHub 下載時用 **Download raw file**。想逐格拖曳分界線時，取回同步對照 MP4 和同名 JSON，在此目錄執行下列指令。沿用專案的 Python 環境，這一步不需啟動 Blender 或載入動捕模型。也可從[套回分鏡](#套回分鏡)重新算圖。

```bash
python3 match_cuts.py kanpai-performance-sync.mp4 comparison.html --html
```

## 第 27 鏡的右肩

[![同姿勢下的原版、袖山修正、牛津布材質](kanpai-shoulder.jpg)](kanpai-shoulder.jpg)

[五層滑動對照](kanpai-shoulder.html) · [布料量測](fit-check.json) · [貼圖來源及雜湊](fabric.json)

- 第一組讓碰撞人台對照蒙皮後的西裝。上臂在布料解算前就有一處突起。
- 第二組切換雙層布料。腋下的摺痕變了，肩頭仍然偏圓。
- 第三組只修袖山。以當格的肩肘連線為軸，用上臂稍下方同一條布紋線估計餘量。上臂抬起時平順收進過量的布，保留袖窿縫線、手肘和袖口。模擬後讓外層和內裡同步減緩局部急折，避免擠掉兩層的間距。
- 第四組在同一件衣服上換貼圖。使用 NVIDIA SimReady 的 Oxford、Cotton White，保留人物原有的底色，翻領、滾邊和領帶也保留原材質。馬尾的針織衫另用 Wool Fuzzy。

[裁片紋理](textiles.py)依紙樣定位每一個面的四角，接縫兩側分開取樣，避免手臂抬起時衣料滑過織紋。底色採 sRGB，切線法線、反光權重和粗糙度採 Non-Color。這是為 Cycles Principled BSDF 調過的轉換，沒有照搬整套 USD 著色器。紙樣、碰撞處理和兩層物理模擬仍由本片的[服裝系統](../../drape.py)負責。

在第 27 鏡取 18 個原版姿勢，先關閉最後的細分和加厚。沿袖片第 5 到第 20 列取到肩肘軸的最大垂直距離，再跨姿勢平均。左袖外側由 55.10 變為 50.53 mm，右袖由 54.36 變為 49.35 mm。兩側第 0 列接縫都沒移位。五位演員共 24 個有貼圖的面板，198,986 個四邊形都通過無塌陷和無翻折的局部 UV 檢查。UV 結果無法判定整件衣服的碰撞情形。

[重排音樂拍點後的逐格試衣](fit-applause.json)涵蓋主角第 27 鏡全部 290 格。兩次重算使用相同的骨架及蒙皮，兩側袖窿縫線最大移動量均為 0 mm。用袖山外側相同一條布紋線量半徑。

| 290 格 | 原裁片模擬平均 | 修袖山後平均 | 單格最大值的變化 |
|---|---:|---:|---:|
| 主角右袖 | 53.36 mm | 49.92 mm | 56.43 → 51.31 mm |
| 主角左袖 | 54.11 mm | 50.40 mm | 58.21 → 52.16 mm |

## 拍手的節奏和接觸

[原速與三分之一速對照，9.16 秒](kanpai-clap.mp4) · [影格順序與游標驗證](kanpai-clap.json)

左欄取自原版母片，右欄取自試拍，兩欄都裁到中央 800 × 720。第 109 至 217 格先播一次，再把第 121 至 160 格的每一格重播三次。全程無聲。金色線代表角色右腕，綠色線代表左腕。第 125 格右欄的 75 mm 和 12 mm 分別量兩隻手腕從第 121 格到第 125 格的直線位移，與手掌間隙是不同的量。共 229 格，驗證圖中兩根游標的位置，最大偏差 1 像素。

[表演程式](applause.py) · [逐次拍合與手指網格檢查](clap-check.json) · [蛋糕和餐桌檢查](service-check.json)

第 27 鏡的主角用右手主拍，左手稍微讓位。完整拍合前 4 格，右腕到拍點的平均直線位移為 64.15 mm，左腕為 32.60 mm。各人有自己的速度、掌面斜度、收指時間和回彈，吹蠟燭與許願的停頓仍保留。可在 [applause.py](applause.py) 的 `CASTING` 調整每位演員。

主角在這一鏡用 `BIRTHDAY_BEATS` 跟著歌曲拍，快拍時減小開度。從第 125 格到 234 格共 11 次完整拍合。其他人保留獨立節奏。[起音分析](beat_check.py)把原曲第 140 至 167 秒分成四個頻帶，每 5 毫秒量一次能量上升，找出突出的起音。在 0.40 至 0.80 秒間搜尋自相關峰值，得到 0.58 秒的主要週期。跟較早的自由拍手試演比較，這 11 次拍合距最近音樂起音的平均時間差從 80 降到 10 毫秒。[測量紀錄](beat-check.json)也列出兩版在第 115 至 247 格的手腕單格位移。同一段音樂用來排動作和驗收，沒有另加拍掌音效。

第 09、10、26、27、29a 鏡共有 14 段角色動作，計入暫停拍手的段落後共 3,223 個角色影格。[檢查器](check_claps.py)逐格比較左右手外露網格和各自的自交，並在 181 次雙手完全抬起的拍合格檢查距離。距離以表面頂點到另一側三角面的最近距離估計，是實際最小距離的上界。這項檢查不涵蓋連續兩格之間或袖子遮住的皮膚。餐具與鄰座手臂另查 10、26、27 三鏡。

## 走路三版

[全身並排與半速重播](kanpai-walk-body.mp4) · [影片長度與雜湊](kanpai-walk-body.json) · [拍攝程式](witness.py) · [三欄骨架檢視器](kanpai-walk-rig.html)

[逐人量測](assessment.json) · [河岸候選](take-23.json) · [離店候選](take-30a.json) · [提包](case.json) · [圍巾](scarf.json) · [BVH 說明](bvh-notes.md) · [Blender 匯入驗證](bvh-check.json)

1. **原版**沿用原來的分鏡、CMU 步態和人物骨長。
2. **校正版**重新安排最後一步、濾波、解雙腿 IK，保留提包抓點和視線。不使用神經網路預測。
3. **混合版**先將同一段骨架轉到 SOMA 的 30 Hz 座標。每個區段用前後各四個姿勢，交給 MotionBricks 的預訓練模型生成中段。每人比較八種分段，依接地和原動作挑選。腳的預測幅度設為 20%，最後再執行和第二欄相同的接觸控制。

看第 23 鏡最後十二格。收步改善主要來自第二欄。比較後兩欄，六段動作的上臂最大單格轉角都減小，小腿則都增加。若鏡頭只拍腳，優先用第二欄。第三欄的上肢差異較值得看。第 30a 鏡有五人，主角參演兩鏡，合計五名不同角色。

## 重做這組試驗

沿用 [Casting 環境](../../BUILD.md#環境)，使用 Linux、Blender 4.3.2、Python 3.12、FFmpeg 7.1.5、Git LFS 及 Noto Sans CJK。用新工作目錄避免覆蓋原版快取。從 `kanpai/blender/anime` 開始，先啟用 Casting 的 Python 環境。以下都在本機跑。

```bash
work="$HOME/kanpai-motionlab"
mkdir -p "$work"
export KANPAI_PYTHON="$(command -v python3)"
bash casting/make.sh "$work" prepare
cd casting/quest/motionlab
blender_run() {
  local script="$1"
  shift
  blender -b --factory-startup -t 4 --python-exit-code 1 -P "$script" -- "$@"
}
```

### 只看袖子和拍手

這一步不用下載動捕權重。[材質包](https://github.com/NVIDIA-Omniverse/PhysicalAI-SimReady-Materials/releases/tag/v0.2.0)含 13 款布料。程式核對整包 SHA-256 及 USDA 連線後，僅取三款需要的十張貼圖。

```bash
curl -fL https://github.com/NVIDIA-Omniverse/PhysicalAI-SimReady-Materials/releases/download/v0.2.0/Fabric.zip -o "$work/Fabric.zip"
python3 textiles.py "$work/Fabric.zip" "$work/textiles"
blender_run fitting.py "$work" "$work/shoulder" original
blender_run fitting.py "$work" "$work/shoulder" tailored
blender_run check_fit.py "$work" "$work/fit-check.json"
blender_run check_fit.py "$work" "$work/fit-applause.json" --applause
python3 shoulder.py "$work/shoulder" "$work/kanpai-shoulder" --metrics "$work/fit-check.json"
blender_run check_claps.py "$work" "$work/clap-check.json"
blender_run check_props.py "$work" table
blender_run clap_camera.py "$work" --compare
python3 beat_check.py "$work" "$work/beat-check.json"
```

### 量骨長和手腕截面

[互動檢視器](kanpai-wrist.html) · [靜態對照](kanpai-wrist.jpg) · [GNM Body 與六人骨長](gnm-arms.json) · [六人蒙皮測量](kanpai-twist.json)

取第 27 鏡 11 個拍合格，用 [solve_arm](../players.py) 寫入的前臂兩段相對轉角除以 `0.88 − 0.29`，還原實際分配的軸向扭轉量。左手最大值為第 220 格的 70.34°，右手是第 132 格的 −43.55°。以下把扭轉獨立出來，在中性姿勢套用這兩個角度，避免把屈肘或鏡頭透視算進結果。

- [GNM 測試](gnm_arms.py)以官方 NumPy 模型及 `without_helper_joints()` 對照。同一份 A 姿勢從手肘往腕心的 10% 至 100%，每 5% 切一片。左前臂 19 個切面中，面積保留率的最低值從 67.56% 變成 95.07%。在腕心從 67.56% 變成 97.75%，中段從 100% 變成 95.12%。這顯示轉動分散到前臂。另附正負 90° 壓力測試。
- [Blender 測試](check_twist.py)讓六位演員的手掌朝向和腕心位置在各組實驗保持相同。比較線性和保體積兩種蒙皮，各自再比較只轉手腕與分段扭轉。在可見的皮膚網格上取 90%、95%、100% 三個切面。左腕中心六人平均從線性單點的 65.69% 變成現行設定的 99.05%。右腕是 85.11% 和 99.46%。這次沒有重綁六人骨架。
- 兩組都讓切面垂直於前臂軸，取三角網格和切面的交線。只接受單一閉合輪廓。以轉動前截面積為分母，檢視器另由輸出的二維輪廓重算面積。不同網格的數字只宜比較各自修改前後。截面面積不等於整段前臂的體積。
- 把 GNM 的身高設為各自的設定身高，量雙肩關節距離與上下臂長。只把主角兩段手臂換成模板長度，固定原有肩關節位置及每一段的空間方向，關閉接觸校正。11 次拍合共 22 個腕心位置平均偏移 44.59 mm。左右腕間距平均改變 11.03 mm。

使用 Python 3.12。官方 [程式](https://github.com/google/GNM/tree/69a73d4e70c0daacdb2af9e71cc8e52260868781)和 [v4.0 權重](https://huggingface.co/google/gnm-v4/tree/8d61589a34a9d2edbaf29a36bf280421f3aab632)另取，輸入模型約 79 MB。下列步驟不需要 MotionBricks 或 GEM-X。

```bash
blender_run gnm_arms.py "$work"
blender_run check_twist.py "$work" "$work/kanpai-twist.json"
gnm="$work/gnm-study"
GIT_LFS_SKIP_SMUDGE=1 git clone --filter=blob:none --no-checkout https://github.com/google/GNM.git "$gnm"
git -C "$gnm" sparse-checkout set gnm/shape
git -C "$gnm" checkout 69a73d4e70c0daacdb2af9e71cc8e52260868781
curl -fL https://huggingface.co/google/gnm-v4/resolve/8d61589a34a9d2edbaf29a36bf280421f3aab632/v4_0/gnm_body.npz -o "$work/body.npz"
python3 -m pip install -t "$work/gnm-deps" etils==1.15.0 absl-py==2.5.1 immutabledict==4.3.1 jaxtyping==0.3.11 fsspec zipp
PYTHONPATH="$gnm:$work/gnm-deps" python3 gnm_arms.py "$work" "$work/body.npz" "$work/gnm-arms.json"
python3 wrist_review.py "$work" "$work/kanpai-wrist.html"
```

### 用 GNM 量眼瞼和嘴唇

[逐格對照影片](kanpai-face-readback.mp4) · [影片時間與檢查](kanpai-face-readback.json) · [211 格曲線](face-series.csv) · [五組臉框測試](face-check.json) · [如何判讀](../../../../../../guide.md#動畫裡的眨眼能讀回來嗎)

**前 8.44 秒都是原速。** 先看短髮同事和馬尾同事，再看戴眼鏡的主角。最後各選一小段，以三分之一速度重播。影片無聲，兩側的臉來自同一張影格。右邊兩張圖的金線是這部動畫自己的閉眼與下顎設定，綠線從影像回推。

1. [擷取與量測](face_probe.py)先用 [03 原版](../lab/original.mp4)的 102 格搭配[原有曲線](../lab/motion.json)作校正。再另讀 [03 試拍](../lab/welcome.mp4)和第 27 鏡主角 109 格。先手動標出每段臉框的位置和大小，兩位女生的原版和試拍共用同一套框。GLR 只接收每格裁成 448 × 448 的 RGB。第 27 鏡用已算完的 720p PNG，核對時先套上日文口型再讀動畫控制量。
2. [對應眼瞼和嘴唇](face_signal.py)先驗證 GNM Head 和 OpenXR Head 的中性網格一致，再用中性、閉眼、張嘴與微笑四種三維姿勢比對 729 個特徵點與官方 68 個稀疏點。對各稀疏點，在最近的 12 個候選中做非負加權，權重合計為 1。只用中性姿勢配對時，靠在一起的上唇與下唇容易配反。另用未參與配對的單眼閉合和偏側笑口檢查眼口 32 點，平均偏差 0.28 和 0.24 mm。這是三維網格內插誤差，影像追蹤還有別的誤差。
3. 左右眼各用兩組上下眼瞼，除以各自眼寬再平均。嘴以三組內唇點除以嘴角間距。量垂直於兩端連線的分量，轉頭和遮擋仍會影響結果。影片左下顯示的比值來自特徵點。中間的未校正值是用 GNM 中性正面頭的眼寬比 0.268 當作全開，間距零當作全閉，線性換算後限制在 0 到 1。這是本片設定的比較基準。
4. 兩位女生的原版合用一組校正。取閉眼設定不超過 0.25 的 80 格和至少 0.70 的 4 格，取眼瞼間距比的中位數，各為 0.315 和 0.227。把兩頭映到 0 和 1，限制範圍後逐人取三格中位數。下顎另以原版的口部開度比做線性擬合。原版資料不計入 211 格成績。另將驗證用的臉框左移、右移、放大、縮小各測一次，校正參數保持不變。
5. [分析片](face_movie.py)確認 RGB 雜湊和推論時一樣，再疊上每格的實際取樣點。讀回 304 格，分別核對兩張圖的游標，最大偏差各 1 像素。[測試](test_face_signal.py)可直接用 CSV 驗算各格，無需下載模型。這組實驗沒有用 GMR、身分擬合或真人影片。

準備上節的 GNM 原始碼與 Python 相依套件，另用 Git LFS 取回兩支第 03 鏡的影片。待[第 27 鏡](#套回分鏡)的第 109 至 217 格渲染完畢即可執行。模型和資料放在本機工作目錄，可從官方來源重新下載。[GLR 模型卡](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/prediction/models/cards/glr_head_v4_0.md)列有授權與輸入限制。

```bash
glr="$work/glr"
mkdir -p "$glr/model"
cp "$gnm/gnm/shape/data/landmarks/head_sparse_68.txt" "$glr/"
head_revision=8d61589a34a9d2edbaf29a36bf280421f3aab632
glr_revision=e7139c988ea7c1c6f0fc481fc0a5d7198f0f217a
for file in gnm_head.npz gnm_openxr_head.npz; do
  curl -fL "https://huggingface.co/google/gnm-v4/resolve/$head_revision/v4_0/$file" -o "$glr/model/$file"
done
for file in metadata.json model.tflite; do
  curl -fL "https://huggingface.co/google/glr-v4/resolve/$glr_revision/v4_0/tflite/glr_head_small/$file" -o "$glr/model/$file"
done
python3 -m pip install ai-edge-litert==2.5.0 Pillow==13.0.0
blender_run face_probe.py "$work" record
PYTHONPATH="$gnm:$work/gnm-deps" python3 face_probe.py "$work" measure --stress
python3 face_movie.py "$work" "$work/kanpai-face-readback.mp4"
python3 -m unittest -v test_face_signal
```

### 重建步態

只抓程式指定的 SOMA ONNX 和兩份骨架資料。`soma_bridge.py` 會核對三個檔案的雜湊。這次測試的官方 Git LFS 物件與下載的 [FP16 鏡像](https://huggingface.co/monoradio/motionbricks-soma-fp16-onnx) SHA-256 完全相同。下列命令預設使用原始發布位置。模型載入後不需要 Bones 範例或自行訓練。

```bash
python3 -m pip install onnxruntime==1.23.2
revision=54fc563aeaaf819a753d72cc9fdc6713989cdd43
model=motionbricks/assets/onnx/soma/mmm_v6_soma_fp16.onnx
GIT_LFS_SKIP_SMUDGE=1 git clone --no-checkout https://github.com/NVlabs/motionbricks.git "$work/motionbricks"
git -C "$work/motionbricks" lfs fetch --include="$model" origin "$revision"
git -C "$work/motionbricks" show "$revision:$model" | git -C "$work/motionbricks" lfs smudge "$model" > "$work/step.onnx"
curl -fL https://huggingface.co/nvidia/MotionBricks/resolve/3cb362d9b95aa40462abcb4d8cfae9ffb6d97410/soma/soma-v6-nova-4n8g-ea43dd8-fp32-v1/mmm-v6-soma-pose-nova-4n8g-ea43dd8-fp32-v1/version_0/skeleton/joints.npy -o "$work/joints.npy"
curl -fL https://huggingface.co/nvidia/SOMA-X/resolve/75acbe89a5082d2d36f1150bde8fb7d7b8d77f42/SOMA_neutral.npz -o "$work/neutral.npz"
blender_run check_motion.py "$work" soles
python3 direct.py "$work"
blender_run check_motion.py "$work" 23
blender_run check_motion.py "$work" 30a
python3 assess.py "$work"
blender_run check_props.py "$work" case
blender_run check_props.py "$work" scarf
python3 rig_view.py "$work" "$work/kanpai-walk-rig.html"
KANPAI_TAKE="$work" python3 -m unittest -v test_motionlab
```

### 組合上半身和腳步

[分層版六段 BVH](kanpai-walk-layers.zip) · [逐人關節量測](motion-layers.json) · [720p 投影差異](on-screen.json)

1. [組合動作](motion_layers.py)讀入兩套已驗證的動作。用校正版的骨盆與雙腿、混合版的上半身，依骨架從父節點往下重建。每個關節仍用該角色的尺寸。提包跟著握把移動，手與握把的相對變換不變。
2. 只對放鬆的手腕做六次對稱濾波。相鄰格的權重各為 0.23，當格為 0.54。保留抬手揮別和提包的掌心方向，沿用 34° 手腕彎曲限制。手指跟手掌一起旋轉，指節原來的局部動作不變。
3. [回到正片的鏡位](on_screen.py)檢查差別。每一格都呼叫原分鏡的相機函式，再用 Blender 的投影交叉驗算。只有兩版都在畫框內的關節才計入。沒有排除擋在身後的手。第 23 鏡採用已留髮頂空間的構圖。
4. [服裝檢查](check_swing.py)讀回細分後的網格，檢查雙手、外露前臂、軀幹衣物、袖口和下身。先看相交的格數與位置，再調整有問題的擺臂。第 30a 鏡只改主角左臂，第 55 到 63 格漸漸讓開前片，保持到第 64 格，回到第 72 格時已完全解除。再次模擬後要複查整段。

| 動作 | 加入 MotionBricks 後雙腕的平均投影差 | 只平滑空手後指尖的平均投影差 |
|---|---:|---:|
| 河岸主角 | 16.09 px | 0.58 px |
| 離店年輕同事 | 4.80 px | 0.35 px |
| 離店馬尾同事 | 8.34 px | 0.37 px |
| 離店主角 | 9.16 px | 0.52 px |
| 離店前輩 | 13.44 px | 0.67 px |
| 離店短髮同事 | 4.75 px | 0.36 px |

前一欄比較校正版與混合版。後一欄固定腳步和讓開前片的修正，比較手腕濾波前後。單位都是 1280 × 720 畫面中的像素。指尖取最後一節指骨的末端。

[![第 30a 鏡第 63 格的左手特寫](kanpai-coat-hand.png)](kanpai-coat-hand.png)

**怎麼看相交紀錄。** [第 30a 鏡的主角](walk-contacts.json)在第 62、63、64、65 格，左手和西裝左前片各有 256、404、272、280 對三角面相交。把上臂向外轉最多 2.15°，重算兩層布後四格都為零。用手部頂點對衣服三角面取樣，四格中最小的距離估計為 4.50 mm，這是上界。上圖是[另架相機的特寫](coat_view.py)，正片鏡位的腕心最大移動量只有 2.58 像素。

正片試拍用第 23 鏡混合版與第 30a 鏡分層版。總計 16,116 次檢查，包含外框就能排除的組合。左右手各對列出的衣片、雙手互相、每隻手各自的非相鄰三角面都要查。分層版的第 23 鏡另測 4,524 次。[提包](case.json)排除握把與握住它的右手所在的皮革組件。[圍巾](scarf.json)只檢查主角外露的圍巾末端與流蘇對前輩的表面。

完成前面的步態校正和布料準備後，在新的子目錄重做分層版。原始的混合版與校正版會保留。

```bash
python3 motion_layers.py "$work"
layers="$work/layers"
cp -R "$work/motion" "$work/textiles" "$layers/"
blender_run on_screen.py "$work"
blender_run check_motion.py "$layers" 23
blender_run check_motion.py "$layers" 30a
blender_run check_props.py "$layers" case
blender_run check_props.py "$layers" scarf
blender_run check_swing.py "$work" 30a Lead --before
blender_run check_swing.py "$work" 23 Lead
blender_run check_swing.py "$layers" 23 Lead
for actor in Junior Pony Lead Senior Bob; do
  blender_run check_swing.py "$layers" 30a "$actor"
done
blender_run coat_view.py "$work" "$work/kanpai-coat-hand.png" --offset 0.32 --samples 22
```

### 匯出可編輯的動作

RGB MoCap 在這一步提供 BVH 角度連續化和通道寫入。下載指定版本的程式和授權後執行。由 [Blender](import_check.py) 讀回六段，確認關節位置的最大差距低於 0.01 mm，才會建立 ZIP。

```bash
rgb="$work/rgb-source"
GIT_LFS_SKIP_SMUDGE=1 git clone --no-checkout https://github.com/toyxyz/toyxyz_RGBMocap.git "$rgb"
git -C "$rgb" checkout 02d07f104cec54d2896d242fb2f6acb262263ecd -- LICENSE mocap/source_bvh.py mocap/bone_overlay.py mocap/bvh_bind.py
python3 export_bvh.py "$work" "$rgb" "$work/bvh"
blender_run import_check.py "$work" "$work/bvh"
python3 package_bvh.py "$work" "$rgb" "$work/kanpai-walk-bvh.zip"
```

匯出分層版時，把上述三個 Python 指令中用到的工作目錄及輸出目錄改為分層版路徑，保留同一份 RGB MoCap 程式。

```bash
python3 export_bvh.py "$layers" "$rgb" "$layers/bvh"
blender_run import_check.py "$layers" "$layers/bvh"
python3 package_bvh.py "$layers" "$rgb" "$layers/kanpai-walk-layers.zip"
```

只檢查關節起點可能漏掉轉腕和指尖的錯誤。兩組動作都要在 Blender 重新匯入，逐格比較每根骨骼的旋轉、關節位置和十個指尖骨端點。每包的 `blender-check.json` 都有實際誤差和 BVH 雜湊。這項測試確認交換檔案時的精度，服裝需套到角色後另測。

### 第 23 鏡的接步測試

[三欄骨架影片](kanpai-gait-23.mp4) · [離線檢視器](kanpai-gait-23.html) · [製作紀錄](kanpai-gait-23.json) · [量測](gait-23.json) · [判讀方式](../../../../../../guide.md#gait-motion-對走路有幫助嗎)

分層版第 23 鏡的前 60 格用來測走路換腳。影片先播原速，再以半速看腳步，每次換腳多停 10 格。放大時隱藏手臂和提包。這支片用 CPU 畫出從三維骨架讀回的關節，沒有重拍正片。檢視器可切換中欄的步頻及鎖腳條件。

1. 完成上面的分層步態，保留 `$work/soles.npz`、`$work/layers/bakes/23-Lead.npz` 與第 23 鏡的原始動作。
2. 另在乾淨目錄取得 [Gait Motion](https://github.com/na-bey/gait-motion/tree/2f1475b6e930bafd5151a8ceb9dda7fef9072965) 的指定版本。專案也有一個 `gait.py`，兩個目錄分開執行。[比較程式](gait_trial.py)只讀取 BVH 和 CSV。使用新的輸出路徑，範例會拒絕覆寫。
3. BVH 的各關節依 Z、Y、X 順序輸出，來源用公分、Y 向上、+Z 向前。先沿關節鏈還原旋轉，再換成角色座標。依照主角的腿長和鞋底重設腳踝位置，將足尖關節的影響保留在離地高度。三種雙腿移植都保留上身轉角，必要時降低骨盆以保留膝蓋彎曲的餘量。
4. 右欄只在範例的雙支撐區間與主角換腳時機重合時多留一格。鞋跟以 2.65 度的小幅度提前抬起，前腳掌繼續鎖在原地。量測控制在第 1 至 60 格，另檢查過渡之後第 65 格至結尾的旋轉不變。沒有把樣本直接接到原來的收步。

```bash
git clone https://github.com/na-bey/gait-motion.git "$work/gait-motion"
(
  cd "$work/gait-motion"
  git checkout --detach 2f1475b6e930bafd5151a8ceb9dda7fef9072965
  python3 -B -m unittest -v
  python3 -B generate.py --out example
)
examples="$work/gait-motion/example"
dest="$work/gait-study"
python3 gait_trial.py "$work" "$examples" "$dest"
KANPAI_TAKE="$work" KANPAI_GAIT_EXAMPLES="$examples" python3 -m unittest test_gait_trial
```

要錄製影片，在有 Python Playwright、系統 Chromium、FFmpeg 和 Noto CJK 的環境中執行 [錄製程式](gait_trial_video.py)。它以離線模式載入[檢視器版面](gait_trial.template)產生的頁面，停用 GPU，再用 libx264 輸出 720p。已附 [Gait Motion 的 MIT 聲明](LICENSE-gait-motion.txt)。

```bash
python3 gait_trial_video.py "$dest"
```

### 用畫面回推骨架

[五段對照影片](kanpai-gem-x.mp4) · [逐格切換鏡位和校正結果](kanpai-gem-x.html) · [模型版本、推論時間與誤差](kanpai-gem-x.json)

**先確認要還原哪一種動作。** 第 27 鏡的舊拍手測試用第 121 至 160 格，原始腕距低點是第 130、141、152 格。GEM-X 的 2D 偵測和 3D 身體模型都找到了這三格。改拍版的 11 個拍點另依音樂編排。兩者不可混在同一組誤差裡。

[拍手評分](clap_score.py)先換成同一角色骨長，再統計每格的雙腕間距和個別手腕偏移。近景沒有拍到骨盆，個別手腕以兩肩中點對齊。[手臂 IK](wrist_ik.py)將鎖骨相對胸腔轉角減半，結合已知肩寬、相機內參、2D 手腕位置和模型深度重解兩節手臂。在這 40 格，腕距平均絕對誤差從 81.50 降到 11.59 mm，個別手腕平均偏移從 50.79 降到 27.18 mm。第一次和第三次的 3D 腕距低點各晚一格，所以保留 2D 偵測的拍點。這組參數在同一段上調整。沒有將推回來的動作套進 MV。

近距離遮擋會影響手指。以角色指骨末端投影作參考，雙腕間距超過 200 mm 時，兩側拇指末端平均誤差是 12.36 px，低於 100 mm 時增至 32.86 px。這裡測的是全身偵測器的手部點。沒有執行獨立手部模型，也沒有拍真人。

**這是動作還原測試。** 用《乾杯》自己拍的畫面回推，再與拍攝時的角色骨架比較。GEM-X 取得 RGB、手動裁切範圍、時間、鏡頭內參和相機旋轉，推論時沒有深度、人物遮罩或關節座標。已知攝影機運動會減少一種誤差來源，真人影片還得另外校準相機。這組結果只說明本片三種拍法的表現。

- **河岸走路**用同一段表演重拍兩遍。跟拍共 116 格，用固定的框。定機取前 50 格，用五個手動框內插。
- **拍手近景**直接從原版 720p 母片解出第 27 鏡第 121 至 160 格。以三個手動框指定中間的人物，沿用[拍攝時的焦距與相機轉動](clap_camera.py)。[近景評分](clap_score.py)記錄肩、肘、腕六個關節。骨盆在畫面外，所以分別列出相對骨盆和對齊兩肩中點的誤差。每次雙腕最靠近時，另找前後四格內預測距離最小的時間。這能比較節拍，無法證明掌面有碰到。

[讀取條件與預測](rgb_motion.py)使用 NVIDIA GEM-X 的原生 77 關節流程。2D 點來自 ViTPose，影像特徵來自 Body Pose，完整 30 Hz 序列再交給 Motion。以原本 25 Hz 時鐘取回各格。重複的 RGB 畫面、裁切範圍與內參只需計算一次特徵。[全身評分](rgb_check.py)比較肩、肘、腕、髖、膝和踝的左右共 12 個關節。3D 部分先套回角色骨長再以骨盆為原點，沒有逐格旋轉或縮放去迎合答案。固定機位另查首尾位移。

先用原來的 Casting 環境拍攝。下面三欄保持同一套舊衣服和光源，方便分辨動作。固定鏡頭只供還原測試。拍手片段要先用 Git LFS 取回[原版母片](../kanpai-quest-3d.mp4)，避免第二次壓縮或歌詞遮擋。

```bash
blender_run witness.py "$work" "$work/old" --original --samples 12
blender_run witness.py "$work" "$work/control" --control --samples 12
blender_run witness.py "$work" "$work/new" --samples 12
blender_run witness.py "$work" "$work/fixed" --original --fixed --samples 9
python3 cut_motion.py "$work" body "$work/walk.mp4"
python3 cut_motion.py "$work" pair "$work/walk-pair.mp4"
mkdir -p "$work/clap-source"
ffmpeg -v error -nostdin -threads 1 -filter_threads 1 -ss 150.08 \
  -i ../kanpai-quest-3d.mp4 -map 0:v:0 -frames:v 40 -start_number 1 \
  -threads 1 "$work/clap-source/%04d.png"
blender_run clap_camera.py "$work" --compare
```

GEM-X 使用獨立環境，避免和 Casting 需要的 Pillow 版本衝突。只取 body video 流程的四個檔案，合計約 7.11 GB。腳本依檔案大小和 SHA-256 檢查權重，並檢查快取的影片內容、鏡頭參數及模型版本。若更換輸入，輸出到新的空目錄。

```bash
gem="$work/GEM-X"
GIT_LFS_SKIP_SMUDGE=1 git clone --no-checkout https://github.com/NVlabs/GEM-X.git "$gem"
git -C "$gem" checkout 4aef1452e5df171deff4f293c08e643eb450981e
python3 -m venv "$work/gem-venv"
py="$work/gem-venv/bin/python3"
"$py" -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.10.0
"$py" -m pip install -e "$gem"
mkdir -p "$work/weights"
base=https://huggingface.co/nvidia/GEM-X/resolve/b111f2dcf3ebcf57965fd53499cb645dfa5ba25c
for file in vitpose.pth body_s240000.ckpt motion_native77_e774_s292175.ckpt motion_stats_raw.npz
do
  curl -fL "$base/$file" -o "$work/weights/$file" || exit 1
done
for part in keypoints pose motion
do
  batch=2
  if [ "$part" = keypoints ]; then batch=4; fi
  TORCH_FORCE_WEIGHTS_ONLY_LOAD=1 "$py" rgb_motion.py "$work/old" "$work/weights" "$work/rgb" --part "$part" --batch "$batch" --threads 2 --count 116 || exit 1
  TORCH_FORCE_WEIGHTS_ONLY_LOAD=1 "$py" rgb_motion.py "$work/clap-source" "$work/weights" "$work/rgb-clap" --part "$part" --batch "$batch" --threads 2 --count 40 --clap || exit 1
  TORCH_FORCE_WEIGHTS_ONLY_LOAD=1 "$py" rgb_motion.py "$work/fixed" "$work/weights" "$work/rgb-fixed" --part "$part" --batch "$batch" --threads 2 --count 50 --fixed || exit 1
done
python3 rgb_check.py "$work" "$work/rgb"
python3 clap_score.py "$work" "$work/rgb-clap"
python3 rgb_check.py "$work" "$work/rgb-fixed" --fixed
```

只測拍手時，可以跳過四次 `witness.py`、兩次 `cut_motion.py` 和上面兩個步行資料夾的推論。仍需準備原版母片、Casting 的基本動作、第 23 鏡主角的中性骨架，以及上面步態小節的 `joints.npy` 和 `neutral.npz`。每一階段都只執行 `--clap` 那一行，再執行 `clap_score.py`。使用下列指令單獨輸出兩個拍手頁籤與同名 JSON。

```bash
python3 rgb_review.py "$work" "$work/kanpai-gem-x-ik.html" --clap-only
```

定機最後四格的左右小腿標記互換。再跑一次，只改 2D 標記，沿用原來的影像特徵。[連續性檢查](leg_labels.py)將膝蓋、腳踝和腳趾視為一組，假設第一格的左右正確，用膝踝在畫面上的相對位移估計之後是否需要交換。它沒有改變任何像素座標，也沒有讀取原始 3D 關節。跟拍的標記不需交換。

```bash
python3 leg_labels.py "$work"
TORCH_FORCE_WEIGHTS_ONLY_LOAD=1 "$py" rgb_motion.py "$work/fixed" "$work/weights" \
  "$work/rgb-fixed-paired" --part motion --threads 2 --count 50 --fixed
python3 rgb_check.py "$work" "$work/rgb-fixed-paired" --fixed
python3 rgb_review.py "$work" "$work/kanpai-gem-x.html"
```

[檢視器產生程式](rgb_review.py)在封裝前會核對三階段的模型版本、鏡位、原始畫面雜湊及平均誤差，同時寫出同名 JSON 報告。網頁內的 WebP 影像供瀏覽用。拍手近景只顯示原圖中間 640 像素，推論仍使用 1280 × 720 畫面。

需要分享影片時，可選用 [Playwright 和 FFmpeg](rgb_movie.py) 在離線瀏覽器裡[畫出同一組量測](rgb_movie.js)。有系統版 Chromium 就會優先使用。此步驟只讀取上一步的檢視器資料，無須再次下載推論模型。

```bash
python3 -m pip install playwright
command -v chromium >/dev/null || python3 -m playwright install chromium
python3 rgb_movie.py "$work/kanpai-gem-x.html" "$work/kanpai-gem-x.mp4"
```

#### 同一段動作換鏡位

只比對兩個鏡位都有的前 50 格。套回主角骨長、對齊骨盆後，計算各關節的平均 3D 位置誤差。跟拍和定機的構圖、焦距、像素尺寸及輸入長度也有不同，表中差異無法單獨歸因於相機移動。

| 第 23 鏡，第 1 至 50 格 | 12 個關節 | 兩腕 | 兩踝 |
|---|---:|---:|---:|
| 跟拍 | 64.45 mm | 110.78 mm | 72.52 mm |
| 定機 | 55.33 mm | 88.58 mm | 68.19 mm |
| 定機，交換第 47 至 50 格的左右小腿標記 | 54.26 mm | 88.64 mm | 64.07 mm |

最後四格左踝的平均 2D 誤差從 112.84 降到 6.51 像素，3D 誤差從 81.39 降到 48.45 mm。單看第 47 格，畫面上更準，3D 誤差卻從 32.79 增到 54.45 mm。建議先用標記跳動挑出可疑影格，再看側面、腳底和兩腳的前後關係。

### 哪一腳是支撐腳

GEM-X 的 [六個關節分數](https://github.com/NVlabs/GEM-X/blob/4aef1452e5df171deff4f293c08e643eb450981e/gem/motion/postprocess/contact.py#L26)針對左右腳踝、趾根和手腕的靜止狀態。官方[訓練標籤](https://github.com/NVlabs/GEM-X/blob/4aef1452e5df171deff4f293c08e643eb450981e/gem/motion/training/video_losses.py#L257-L271)依關節速度產生，[說明中的參考門檻](https://github.com/NVlabs/GEM-X/blob/4aef1452e5df171deff4f293c08e643eb450981e/gem/motion/training/root_supervision.py#L75-L79)為 0.15 m/s。影片中的人物可以抬腳不動，或踏地時抬起腳跟。因此分開檢查腳踝速度及鞋底高度。

1. 先由上面的 `check_motion.py` 建立 `soles.npz`。有這份檔案時，[評分程式](rgb_check.py)會另算[支撐和水平路線](rgb_feet.py)。每個 25 fps 影格取第一個對應的 30 Hz 樣本，末格沒有下一格，跳過。跟拍共有 115 個區間，左右腳分開算，共 230 筆。
2. 單看腳踝，預測靜止的 140 筆都符合原骨架的慢速條件，另漏掉 10 筆。若腳踝或趾根有一個靜止分數大於零，就給這隻腳一個支撐提示。拿這些提示對照[原專案](plant.py)的鞋底離地 3 mm 條件，命中 151 筆、誤報 2 筆、漏掉 4 筆。改用 1 mm 時，提示中符合門檻的比例從 98.7% 降至 50.3%。第 1 格還會認錯左右腳。交付前仍須用鞋底網格校正。
3. 試算走了多遠時，先把預測姿勢套用角色骨長，依已知的鏡頭朝向換回場景軸。假設支撐點固定在地面，腳相對骨盆在水平方向後退多少，骨盆就前進多少。只使用正分數，以 softmax 分配權重，無提示時內插鄰近速度。一路累加，不用原版位移或終點修正。跟拍末格的水平位置仍差 46.6 公分。這是本片自行測試的估法，沒有使用完整的相機追蹤或官方全域軌跡流程。

### 套回分鏡

[拍攝入口](apply_take.py)只有加上 `--treatment` 才套用新版拍手、袖山和貼圖。拍河岸或離店時讀取已經檢查過的動作。只拍第 27 鏡可以跳過 MotionBricks 和 GEM-X。先用 `--frames 185 --out "$work/proof"` 做一格，確定演員、光線和構圖後再拍整鏡。正式檔案在 `$work/frames`，和原版輸出分開。

```bash
blender_run apply_take.py "$work" 23  --samples 18 --treatment
blender_run apply_take.py "$work" 27  --samples 19 --treatment
blender_run apply_take.py "$layers" 30a --samples 20 --treatment --out "$work/frames/30a"
python3 cut_motion.py "$work" lyrics "$work/excerpt.mp4"
python3 cut_motion.py "$work" feature "$work/feature.mp4"
python3 ../burn_lyrics.py "$work/feature.mp4" "$work/feature-lyrics.mp4" --small
```

#### 同一拍對照兩版

看提包、接掌或手臂擺動時，先關掉歌詞，讓兩版從相同的音樂位置開始。用[對照片程式](match_cuts.py)把原版放在上方、試拍放在下方。上下各保留原來的 1280 × 720 像素，片名與計數列另占空間。全曲時間碼依序為分、秒、格，從零起算。分鏡內的格數從 1 起算，和 PNG 檔名一致。

```bash
python3 match_cuts.py "$work" "$work/comparison.mp4"
python3 match_cuts.py "$work/comparison.mp4" "$work/comparison.html" --html
```

也可以在第一行加 `--shots 23` 只看河岸。第二行需要 MP4 和同名 JSON。[播放器](match_cuts.template)會把同一支影片的上下兩排裁回原尺寸。下載產出的 HTML 後直接開啟，拖曳分界線、用方向鍵逐格查看，或按 A、B 交替看完整畫面。聽節奏時選原速。

- 第 23 鏡先看提包和身體的相對位置。後半段試拍也調整了髮頂留白，不能把整個畫面的位移都算成關節修正。
- 第 27 鏡看主角第 125 格的第一次拍合，再從前四格看到回彈。標記依試拍的 11 個動作拍點，沒有在原曲上另加拍手聲。
- 第 30a 鏡第 63 格先看左手和前片，細節另見[側面近攝](kanpai-coat-hand.png)。在原鏡位較容易看出步幅和揮手時機。

剪輯時先比對原版每格的解碼雜湊與試拍每張 PNG 的紀錄。輸出後驗證音訊相同，再逐格量兩排畫面各自相對來源的亮度 PSNR，檢查是否裁錯或對錯時間。這個數值只檢查剪輯與轉碼。若要判斷織紋的影響，用下一節同姿勢且只換材質的對照。

#### 在正片裡比較材質

[四組對照 PNG](kanpai-fabric.png) · [完整畫面量測](kanpai-fabric.json)

左邊保留原本的材質，右邊改用 SimReady。兩邊都已修過袖山。河岸遠景差異小，推近後西裝的肩頭亮面比較平順。生日聚會的黃色針織衫在右邊顯得柔和一些，左邊保留較清楚的織紋。

| 鏡頭與格號 | 觀察位置 | 亮度差至少 3 階 | 亮度差至少 8 階 |
|---|---|---:|---:|
| 23 第 30 格 | 提包側的西裝袖 | 1.70% | 0.04% |
| 23 第 96 格 | 領口、肩線與亮面 | 7.98% | 1.51% |
| 27 第 63 格 | 前襟、針織袖口 | 3.49% | 1.36% |
| 27 第 185 格 | 西裝與襯衫 | 7.93% | 2.38% |

分母都是整張圖的 921,600 個像素。8 位元 sRGB 用 0.2126、0.7152、0.0722 加權三個色彩通道，取兩版差值的絕對值。

先用上面的試拍流程取得第 23 鏡第 30、96 格和第 27 鏡第 63、185 格。可加 `--frames 30 96` 或 `--frames 63 185` 只渲染所需的影格。保持同一套步態、拍手、裁片、鏡頭修正和燈光，再用原材質渲染一次。兩組都使用 CPU。對照用的輸出放在 `frames` 以外，避免混入剪輯。

```bash
blender_run apply_take.py "$work" 23 --samples 18 --treatment --stock-materials \
  --frames 30 96 --out "$work/stock/23"
blender_run apply_take.py "$work" 27 --samples 19 --treatment --stock-materials \
  --frames 63 185 --out "$work/stock/27"
python3 fabric_panel.py "$work" "$work/kanpai-fabric.png"
```

[製圖程式](fabric_panel.py)會比對兩邊的影格資料與雜湊，再從原始 PNG 取出 512 × 384 的區域。最後讀回整張圖，確認每一個 RGB 像素都與原來的裁切區相同。量測用的是完整的 1280 × 720 畫面，包含反光、間接照明和降噪影響。

#### 檢查拍手

第 27 鏡第 109 至 217 格完成後，先讀取角色手腕位置，比較當格與四格前的直線位移。再量拍合格距最近音樂起音的時間。最後用相同的畫面範圍並排原片和試拍，第 121 至 160 格以三分之一速度再播一次。輸出後逐格檢查曲線的游標。這裡直接使用角色骨架，無須動捕模型權重。

```bash
blender_run clap_camera.py "$work" --compare
python3 beat_check.py "$work" "$work/beat-check.json"
python3 clap_movie.py "$work" "$work/clap.mp4"
```

剪輯前先用 Git LFS 取回 [原版母片](../kanpai-quest-3d.mp4)。[重新剪輯](cut_motion.py)會驗逐格雜湊、尺寸、取樣、幀率、章節和音訊。`excerpt` 保留乾淨畫面，`lyrics` 將對應段落的兩行歌詞燒在短片裡，切點的原曲有短淡入淡出。`feature` 更換全曲中的指定鏡頭，保留其餘畫面的解碼結果、原 AAC、可切換字幕和章節。最後才用[燒字工具](../burn_lyrics.py)輸出硬字幕版。若想只剪一鏡，可在剪輯指令末端加 `--shots 27`。

## 授權範圍

- [GNM Body](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/README_BODY.md) 和程式採 [Apache 2.0](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/LICENSE)。測試讀取現成模型，沒有把 GNM 的程式、權重或人體網格打包進電影。六人的手腕圖來自原角色。
- [MotionBricks 的程式與模型條款](https://github.com/NVlabs/motionbricks/blob/54fc563aeaaf819a753d72cc9fdc6713989cdd43/docs/soma_model.md#license-and-terms-of-use)和 [Bones 範例動作的限制](https://github.com/NVlabs/motionbricks/blob/54fc563aeaaf819a753d72cc9fdc6713989cdd43/assets/motions/README.md)分開。這裡用原來的 CMU 步態、自己的導演動作、SOMA 骨架參數和預訓練模型。未取用評估限定的 BVH 或 CSV。BVH 壓縮包內保留來源紀錄。
- [RGB MoCap](https://github.com/toyxyz/toyxyz_RGBMocap/blob/02d07f104cec54d2896d242fb2f6acb262263ecd/LICENSE) 的 BVH 模組是 MIT。未啟動 Windows UI。單人影像推論直接跑 [GEM-X](https://github.com/NVlabs/GEM-X/tree/4aef1452e5df171deff4f293c08e643eb450981e)，另核對[第三方程式](https://github.com/NVlabs/GEM-X/blob/4aef1452e5df171deff4f293c08e643eb450981e/ATTRIBUTIONS.md)、[模型版本](https://huggingface.co/nvidia/GEM-X/tree/b111f2dcf3ebcf57965fd53499cb645dfa5ba25c)與 [模型卡列明的 NVIDIA Open Model License Agreement](https://huggingface.co/nvidia/GEM-X/blob/b111f2dcf3ebcf57965fd53499cb645dfa5ba25c/README.md)。這裡沒有分發模型權重或伴隨的示例影片。
- [SimReady Materials v0.2.0](https://github.com/NVIDIA-Omniverse/PhysicalAI-SimReady-Materials/blob/v0.2.0/LICENSE.md) 的材質與紋理採 MIT-0。原圖可從官方取得，儲存庫保留來源及對應方式。
- 對外發行 MV 需另確認歌曲、詞曲、錄音、歌聲和角色的權利。日後使用真人影片或向客戶交付程式、模型、動作檔時，依交付範圍重查出演同意、授權與聲明。
