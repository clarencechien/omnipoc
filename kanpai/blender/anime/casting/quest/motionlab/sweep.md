# 從第一個抬手動作開始驗片

第 28d 鏡只有 146 格。用它檢查碰杯很方便，單靠這一鏡看不出打開暖簾、抓吊環、轉身擊掌和跳起來乾杯時的問題。全片有 36 章、4,940 格，25 fps。這次把檢查分在三個位置做。

1. **原始動作與求解後骨架**　先在肩胛、前臂、腕骨、每節手指及鞋底上量。碰杯時，杯子在世界座標的位置和指節相對把手的位置都要驗。第 21 鏡各自高舉杯子，手和把手可一起移動。第 11 和 28a 鏡真的要碰在同一點，兩隻手的位置都須保留。
2. **穿上衣服後的網格**　比較細分後的表面。腋下內摺可能有接觸，鏡頭仍看不到皮膚。反過來，桌沿穿過裁片三角形，所有頂點仍可能在桌外。需要分別驗遮擋、邊面相交與桌內頂點。
3. **剪回去的成片**　每對比較取相同的全曲格號。重拍過的章節跟新成片比，沿用的章節跟前版比，另外比對 AAC、章節時間和兩排歌詞。

## 怎麼改角色

[基礎角色](../../actor.py)原有完整的試衣人體和 51 根骨骼。正式顯示的上肢依服裝裁切，西裝只在袖口附近接上可見的手腕。當袖管彎折或看入袖口，試衣人體不會自動填補空洞。

- [肩帶與手](sweep_motion.py)在原骨架加上左右肩胛，以胸腔為參照，讓鎖骨提起、肩胛上旋，沿原手腕目標重解上臂和前臂。白板前的左右手分開發力。跳起時，空手依自己的慣性張開。
- [袖山與手肘](sweep_sleeve.py)從同一個人體網格保留肩下到指端的皮膚。重新分配肩背和袖根權重，以抬臂角度重建袖山，再讓外布與襯裡一起模擬。彎肘時用角度驅動的修正形狀壓縮肘窩。這是骨骼、修正形狀和布料的組合，沒有做有限元素肌肉模擬。
- [桌沿](sweep_table.py)先調座位和骨盆。伸手碰杯時以拿杯那側的肩為支點前傾，另一隻手重新解 IK。衣襬留在靠椅子的一側，袖子在桌面之上，腿上的布料讓到桌底。細分和加厚後再以場景尺寸檢查。這個保護範圍只涵蓋有量過的桌板和檯面。
- **店長的雙手**　小指在檯面上方時，較粗的右前臂仍可能陷進吧檯。先用上臂的旋轉調肘部高度，再依指節與指尖算前臂仰角。第 03 鏡招手的左手保留原動線。第 10 鏡的店長端蛋糕入鏡，只在前 61 格檢查桌邊。
- [鞋底與重心](sweep_gait.py)沿用 [固定支撐點](plant.py)、[雙髖負重](stride_load.py) 與 Gait Motion 的換腳時機。轉身允許繞鞋跟旋轉，跑步及跳躍保留騰空。計算接觸點時納入入口路緣、門檻和月台凸條。第 23、30a 鏡沿用已通過檢查的步態成片。
- [膝蓋與骨盆](sweep_balance.py)在支撐腳位置固定的條件下，一起調整骨盆高度和懸空腳的離地高度。腿部 IK 保留膝蓋能繼續彎曲的餘裕。第 20 鏡用胸椎做支點，反向解腰椎和骨盆，讓五人轉身時重心先靠向支撐腳，掌心仍能在擊掌格相遇。
- [襪口和褲腳](sweep_cuffs.py)先比較腳踝單骨權重與原有的 [小腿混合權重](stride_cuff.py)，最後讓外布和內襯分別避開襪口。腳上方的褲管和鞋底接地是兩個獨立的檢查。
- [攝影機與場景](sweep_stage.py)讓跳躍廣角跟著人群上升，前排杯子避開後排表情。中間第 98 至 142 格的主角近景保留原攝影機。

## 在本機重做

沿用 [Motion Lab 的工作目錄與 Blender 函式](README.md#重做這組試驗)，進入本目錄。準備 Git LFS 實體檔、Casting 的 motion、cloth、hair、兩個求解器、Python 的 NumPy、SciPy、OIDN 和 Noto Sans CJK。先依 [接步測試](README.md#第-23-鏡的接步測試) 產生指定版 Gait Motion 的 `example/walk.csv`。第 27 鏡另外使用 [布料貼圖](README.md#只看袖子和拍手)。下面所有命令使用本機 CPU。

```bash
export KANPAI_PYTHON="$(command -v python3)"
export OPENBLAS_NUM_THREADS=1
export KANPAI_SWEEP="$work"
out="$work/sweep"
mkdir -p "$out"
blender_run check_motion.py "$work" soles
python3 -m unittest -v test_sweep
blender_run sweep_audit.py "$work" "$out/rig.json"
blender_run sweep_steps.py "$work" "$out/shoes.json" --strict
blender_run sweep_fives.py "$work" "$out/fives.json"
blender_run sweep_fives.py "$work" "$out/jump-fingers.json" --mode jump
blender_run sweep_probe.py "$work" "$out/rays" 21 --all --camera-only
blender_run sweep_probe.py "$work" "$out/edges" 03 09 10 11 12 13 21 28a --table --interval 8
blender_run sweep_cuffs.py "$work" "$out/ankles.json" 02 06 17 18 22 30b
```

用 `21:Bob:Pony` 篩選兩位演員，`--ticks 42 46 56` 檢查指定動作格。使用 `--all` 檢查全部動作格。骨架報告和衣服檢查用動作格，鞋底回讀及影片用輸出格，都從 1 開始。第 11、19、30b 鏡沿用 Casting 的時間換算，動作格和輸出格數不同。第 30b 鏡最後一步要用 150 個動作格實際播出 145 格才能驗證。

`sweep_steps.py` 以連續兩格的鞋底離地都小於 2 毫米作為支撐區間，量前一格承重頂點的水平位移。重心交接時鞋跟和鞋尖都可能碰地，因此還要看膝蓋、骨盆起伏與正片。左右鞋底的投影距離是間距下界，負值代表需要進一步查驗。加上 `--strict` 時，滑移超過 1 毫米、穿地超過 0.05 毫米或左右腳與鄰人的鞋底投影疑似相交，都會留下格號並報錯。雪地轉成輸出格時，快門有時開在落地前不到四分之一個動作格。要在擺腿末段先把腳跟移到承重點，再放下腳尖。

### 如何讀拍攝紀錄

每格拍攝前，程式從 Blender 取出當下攝影機和已經變形的衣服。剪接後的 JSON 會分鏡彙整下列欄位。看各人的 `checked` 才能知道實際取樣的格數。空白表示沒有做這個量測。

| 欄位 | 看什麼 | 需要回頭核對的情況 |
| --- | --- | --- |
| `sleeves` | 皮膚和袖子交界有沒有朝鏡頭露出 | `review` 給出格號、左右側、射線數和像素範圍。頭、道具或其他演員有可能擋在前面，需要放大看 |
| `tables` | 角色網格與桌板的幾何關係 | `touch` 包含桌內頂點數和交叉面對數。先核對衣襬、扣子、車線與襯裡，手或手持道具另外判讀 |
| `hems` | 襪口與褲腳外層、內襯 | `review` 列出影格、左右腳、布層和交叉面對數 |

骨架的位置正確時，布料仍可能被桌面擠進手肘。這時先檢查角色坐姿和前臂的停靠位置，再改皮膚與布料間的距離。把整件袖子都往上拉，會在桌板外側製造另一個破口。

## 只重做一鏡

```bash
blender_run sweep_render.py "$work" "$out/prints" 21 --samples 8 --size 24
python3 sweep_edit.py "$out/prints" "$out/review" 21 --reel jump
python3 sweep_compare.py "$out/review/kanpai-sweep-jump.mp4" "$out/review" --jump-only
```

[算圖程式](sweep_render.py)每批寫完就核對張數、雜湊、尺寸、解碼和時間。重跑相同設定時會核對並跳過已完成批次。改了骨架、裁片或燈光就用新的輸出目錄。`--first-fitting` 只用於重現第 21 鏡早期的袖子處理順序，方便比較。

[剪輯程式](sweep_edit.py)能用 `--only` 補拍的完整影格替換同一批中的指定格。補拍時在算圖命令加上 `--only 42 46`，程式會另寫到 `prints/pickups`。接片時先驗證替換前後的 YUV 雜湊，再燒錄日文和正體中文。要輸出整首，列出已完整算完的所有鏡號並將 `--reel jump` 改為 `--movie`。未列入的章節直接從 [上一版全曲](kanpai-lift-mv.mp4) 複製。輸出影片名稱為 `kanpai-sweep-mv.mp4`。比較影片是無聲的同步放大檢查，正片保留原曲。
