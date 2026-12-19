# 乾杯クエスト｜四鏡原生 720p

[四鏡連剪 · 20.92 秒](four.mp4) · [全曲 MV · 3 分 17.60 秒](mv.mp4) · [同步對照](compare.mp4) · [骨架檢視](bones.mp4)

[同格髮型對照](hair.jpg) · [近拍和全景](stills.jpg) · [Blender 工程](shots/) · [逐鏡檢查](checks.json) · [版本索引](../VERSIONS.md)

GitHub 的 MP4 和 Blender 檔案由 Git LFS 保存。若檔案頁無法預覽，可使用 **Download raw file** 取得原檔。

![四鏡的近拍與全景](stills.jpg)

四鏡共 523 格，25 fps，20.92 秒。直接在 Blender 4.3.2 以 Cycles CPU 算出 1280 × 720 的影像。近拍 131 格每像素 3 個樣本，全景 392 格每像素 2 個樣本。從線性 EXR 讀取色彩、反照率與法線，用 Open Image Denoise 逐格降噪，再以 AgX 輸出 PNG 和剪輯。低採樣會使頭髮偏柔，細節和陰影仍可能有顆粒或閃動。

| 專案 | 全曲位置（秒，左閉右開） | 原始姿勢 | 成片影格 | 表演重點 |
| --- | --- | ---: | ---: | --- |
| [11 居酒屋](shots/11.blend) | 56.88–61.52 | 127 | 116 | 視線轉向同桌，握杯的手腕和指節跟著乾杯動作微調 |
| [19 辦公室](shots/19.blend) | 98.76–103.40 | 118 | 116 | 從專注到抬眉、笑開，打字的手保留原有定位 |
| [28d 合照](shots/28d.blend) | 170.84–176.68 | 162 | 146 | 舉杯時袖山隨上臂轉動，笑容帶動兩頰 |
| [30b 雪夜](shots/30b.blend) | 188.28–194.08 | 150 | 145 | 走路擺臂與手指有時間差，圍巾隨肩線和下巴讓位 |

全曲保留原本的 32 段圖像分鏡、歌曲與雙語字幕，片長 197.60 秒。四鏡版從使用者提供的 MP3 擷取對應段落，在音訊接點做短淡入淡出。同步對照版左邊是前次 576 × 324 放大的成片，右邊是這次成片，並排時兩邊都縮到 800 × 450。

## 角色修改

- 主角隱藏舊髮殼，沿著臉部網格著色髮根，讓額角、鬢角和耳後逐漸變薄。每鏡主角有 12,736 根獨立曲線，每根 11 點，含 3,150 根髮際短髮及 2,392 根沿分線梳開的瀏海。配角保留造型底層，有細髮的角色移除多餘的粗亮條。
- 綁定時放鬆過密的髮根，動畫時用頭部位移差和風場帶動髮梢，逐格執行五輪髮絲線段碰撞校正。短髮的鄰近線段清單預先加寬，抽測時重新建立空間索引。這套近似解法仍會有微小交疊。
- 18 組角色骨架沿用 IK 和蒙皮，手肘、膝蓋的布料斷面沿關節圓弧過渡。衣袖在骨架變形後接到外套並細分。頸部由胸口連到頭骨底部，另有嘴角不對稱、臉頰與眉間形變。表情用形態鍵控制。
- 衣片保留前版的動態皺褶，依每個姿勢調整內裡與外層間距。圍巾使用下巴和外套曲面修正。檔案內已烘焙衣物形變與骨架，逐格髮絲求解、鏡頭選擇、重定時與降噪由 render.py 處理。

## 檢查方式

[骨架檢視](bones.mp4) 左側從攝影機投影角色骨架，右側獨立顯示主角全身，青綠為左側，金色為右側。[checks.json](checks.json) 記錄原始 557 格的骨長變化、關節銜接、肩縫、下巴與服裝接觸，以及各鏡的髮絲抽測。關節角度的三個值為最小值、最大值、最大單格變化量。

[probes.json](probes.json) 對照兩版主角相同的八個畫格。每個陣列依序為深度超過 0.1 毫米與 0.2 毫米的線段對數、所有重疊深度總和（毫米）。同樣八格合計，深度超過 0.1 毫米的線段對數從 522,028 降至 498。髮徑、根數和排列均有改變，不能單獨用來衡量求解器。四鏡 557 個姿勢檢查了 90 組接合細分前的內裡與外衣、主角下顎與指定服裝，雪夜另查圍巾環帶與細分後的外套及翻領，這些配對都沒有檢出相交。沒有遍歷人物彼此、手指與道具等所有可能交叉。

## 重現

在 Linux 解開來源包，或使用 Git LFS 抓取分支。從本目錄的上層 kanpai/blender/anime 執行。環境需有 Blender 4.3.2、g++（C++17）、FFmpeg 含 libx264 和 libass、Noto Sans CJK、Python 3.12、NumPy、Pillow 及 oidn 0.2.1。

```bash
# 使用成品場景重新渲染。使用新的工作目錄，MP3 由使用者另備。
bash native/make.sh /tmp/kanpai-720 "/path/to/乾杯クエスト (Kanpai Quest).mp3"

# 在完整的 LFS 專案也可以輸出全曲和同步對照
bash native/make.sh /tmp/kanpai-720 "/path/to/乾杯クエスト (Kanpai Quest).mp3" full
```

腳本會跳過已存在 PNG 和對應 JSON 的畫格。更換造型、場景或採樣時請換工作目錄。全曲與對照需另有上一版 cycles/four.mp4，以及 results/gpt-image/mv 和歌曲時間軸資料。單獨的來源包不含這些舊影片和音樂。

要從前版的 cycles/shots 重做模型，可在完整的專案先執行以下指令。第二行會讀取第一行建立的 grade/shots。

```bash
bash native/rebuild.sh /tmp/kanpai-rebuild
bash native/make.sh /tmp/kanpai-rebuild "/path/to/music.mp3" full
```

若只要測一格，可在另一個目錄執行以下指令。提高採樣時另建輸出目錄，正式版檢查會核對預設採樣。

```bash
mkdir -p /tmp/kanpai-detail
ln -s "$PWD/native/shots" /tmp/kanpai-detail/shots
g++ -std=c++17 -O3 -fPIC -shared native/contacts.cpp -o /tmp/kanpai-detail/contact.so
blender -b -t 4 --python-exit-code 1 -P native/render.py -- --work /tmp/kanpai-detail /tmp/kanpai-detail/frames 11 --frames 13 --samples 12
```
