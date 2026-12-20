# 乾杯クエスト｜主角頭部造型試驗

[下載 Blender 工程](Lead.blend) · [檢視原稿](../turn/refs/Lead.png) · [建模程式](portrait.py) · [全尺寸對照](study.jpg)

在 Blender 4.3.2 開啟工程後，切到相機視角並拖動時間軸。第 1 格是正面，第 76 格是背面。材質預覽或算圖能顯示頂點色。

![從左到右為主角原稿、全新頭模、灰模和額外斜角](study.jpg)

這是單獨的靜態造型試驗，尚未用在六人四鏡影片。[原稿](../turn/refs/Lead.png)只有三個視角，頭部高度約 205 像素。左欄按正面、右向側面、背面排列。中間兩欄是同一個新模型的彩色版與移除材質的灰模。右欄是原稿沒有畫出的角度，上兩格從不同方向拍攝，最後一格是第一格的灰模。

[建模程式](portrait.py)以正面橫向距離、側面深度、共用高度為座標，手工標記頭寬、前額、鼻尖、頦部及後腦。以截面曲線建出新頭骨與臉部，另做眼瞼邊緣、耳廓、鏡框、髮束和細髮。膚色、唇色、腮紅、虹膜以頂點色繪製。原稿只出現在[對照排版](board.py)的第一欄。斜角可以檢查鼻樑與鏡框的距離、臉頰轉折和髮根起伏。

目前只有頭像與衣領。眼白和虹膜共用一片固定的凸面，嘴縫是曲線，髮束是靜態造型。尚缺能追視的眼球、可閉合的眼瞼、帶口腔的唇周拓撲及表情綁定。下一步先讓一顆頭通過眨眼、抿嘴、露齒笑和大開口測試，再移植到全身骨架。

在 `kanpai/blender/anime` 目錄執行以下指令。第一行可獨立產生 Blender 工程，拖曳 1 到 150 格會讓相機繞頭部一圈。要重拍上圖，改用第二、三行。重新拍攝會呼叫外部 Python 的 OIDN 降噪。

```bash
blender -b -t 4 --python-exit-code 1 -P sculpt/portrait.py -- /tmp/kanpai-head 620 save

blender -b -t 4 --python-exit-code 1 -P sculpt/portrait.py -- /tmp/kanpai-head 620 save 0 39 90 180 -35 c0 c90 c180 c39
python3 sculpt/board.py /tmp/kanpai-head
```
