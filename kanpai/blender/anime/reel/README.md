# 乾杯クエスト｜四鏡全身演出

[最新原生 720p 版](../native/README.md) · [歷次實驗索引](../VERSIONS.md)

[看四鏡 20.92 秒](four.mp4)　[看全曲 3 分 17.6 秒](mv.mp4)　[上一版與本版同步對照](compare.mp4)　[分層動畫](layers.mp4)　[Blender 工程](shots/)

![近景和中遠景的主角、同事及居酒屋老闆](angles.jpg)

同一個 3D 場景裡有兩台攝影機，近拍與中遠景使用同一套人物、服裝、燈光和道具。四鏡共 557 格原始動畫，依原曲取樣為 523 格，當中 131 格使用 Detail 鏡頭。成片為 1280 × 720、25 fps。全曲版保留其餘 32 鏡的動態分鏡，插回這四鏡並重繪整首日文和繁中歌詞。左右對照的左邊是 [上一版試剪](../ensemble/in-context.mp4)，右邊是這次的全身版本。

| 工程 | 演員 | 原曲時間 | 原始格數 | 入片格數 | 近拍在本段的位置，從第 1 格算起 |
|---|---:|---|---:|---:|---|
| [11 居酒屋](shots/11.blend) | 6 | 00:56.88 – 01:01.52 | 127 | 116 | 1–29 |
| [19 辦公室](shots/19.blend) | 5 | 01:38.76 – 01:43.40 | 118 | 116 | 47–84 |
| [28d 舉杯合照](shots/28d.blend) | 6 | 02:50.84 – 02:56.68 | 162 | 146 | 73–100 |
| [30b 雪夜](shots/30b.blend) | 1 | 03:08.28 – 03:14.08 | 150 | 145 | 72–107 |

## 造型

![棚拍試模，上排是上一版，下排是修改後的頭模](profile.jpg)

依[專案原始角色設計圖](../lead-design.png)的正面、斜側面和側面校正比例。主角維持七三分、眼鏡與笑起來的顴部。下半臉的垂直壓縮從 20% 降到 8.2%，下顎在嘴角下方開始內收，鼻子、牙齒、唇緣和下巴共用垂直座標轉換。棚拍對照用 Cycles。片中使用專案的 EGL 渲染器，載入 Blender 逐格變形的幾何，實時計算陰影、間接光、眼睛、膚色和沿髮流的高光。兩種光照和髮絲細度不同。

[主角](cast3d.py)把 [hero](../hero/) 的連續臉部網格、口腔、耳朵、眼球、眉毛和鏡架接上 Lead.Head。以原曲時間重算口型，表情用 24 組基底和逐格權重儲存。[其他五人](company.py)沿用各自的動作與表情控制，分別調整下顎、顴部、眉眼、虹膜與頭髮。攝影機、舉杯動作與步伐從[原始全身場景](../shots/)延伸。

## 模擬範圍與檢查

- [髮束](cast3d.py)採用可動導引線。主角 1,199 條，四位同事各 275 條，老闆 140 條。每條導引線有 11 個取樣點。每格兩個時間步，固定根部，在世界座標計算慣性、風、彎曲與伸長。空間雜湊先找鄰近線段，再對不同導引線的線段求最近點，連同端點做膠囊碰撞修正。髮束的形變壓縮成 12 組形態鍵。畫面細髮由帶狀幾何和材質補足，沒有逐根解算上一版棚拍的 24,221 根髮絲。
- [全身衣料](dynamics3d.py)每人有軀幹、兩袖、兩條褲管，共五組外層和內襯。原骨架和原有布料動作提供逐格目標，再用每格三個時間步的約束解算，處理重力、拉伸、剪切、彎曲、層間距離與不同衣片的粒子接觸。袖窿與腕部以原接縫為固定邊界。內襯有獨立位置及速度，身體以內襯後方的局部支撐面近似。內襯隔格存檔，播放時線性插值。外衣和褲管逐格存檔，原骨架修飾器保留但停用，以免重複變形。
- [雪夜圍巾](winter.py)的兩條長尾在原先的風場動作上加入布料修正。繞頸部分另用下顎的逐格高度限制，為低頭預留空間。[辦公室](clearance.py)以實際碰撞找出低頭時需要的最小上移量，向前後格平滑延伸。領帶、翻領和袖口有各自的固定比例。縫線、流蘇、扣子和鞋子沿用原動畫。
- [解算器](solver.cpp)以離散時間步取樣，頭髮碰撞針對導引線，布料使用不同衣片的粒子與配對內襯約束。此版本沒有涵蓋所有三角形連續自碰撞、每根細髮與衣料之間的碰撞，或多位演員互相擠壓時的全身接觸。
- [幾何報告](checks/geometry.json)檢查四檔所有 557 格。主角下顎與檢查的衣領、翻領、領帶、圍巾沒有偵測到交疊，兩邊袖窿的最大接縫誤差小於 0.001 mm。檢查雙唇音時在目標前後一格內取最小唇縫。[模擬紀錄](checks/physics.json)包含各角色的取樣點數、碰撞修正次數、髮束壓縮誤差。修正次數包含同一接觸的反覆迭代。

## 播放與重渲

Git 下載需開啟 Git LFS，取得 reel/shots 裡的四個 Blender 檔與影片。獨立 ZIP 已含四個工程和渲染所需的程式。用 Blender 4.3.2 打開任一檔，播放原始動作。預設相機是 Master，另有 Detail。主角物件名為 Salaryman、New sculpt 和 Combed Lead。從 Outliner 顯示以 Lining 開頭的物件可檢視內層。Blender 的 F12 不會套用本片的自訂 GLSL 材質。音樂和切鏡由剪輯程式處理。

下列指令在 kanpai/blender/anime 執行。Linux 需可用的 EGL、Blender 4.3.2、Python 3、NumPy、FFmpeg 和 Noto CJK 字型。若已安裝相容的 moderngl、glcontext 和 Pillow，可把 KANPAI_LIB 指向現有目錄。重新渲染到不同資料夾時，複製工程或將 shots 連到該資料夾。

```bash
python3 -m pip install -r requirements.txt --target .deps
export KANPAI_LIB="$PWD/.deps"
export LP_NUM_THREADS=4
mkdir -p reel/out
ln -sfn "$PWD/reel/shots" reel/out/shots
blender -b -t 4 --python-exit-code 1 -P reel/verify.py -- reel/out
blender -b -t 4 --python-exit-code 1 -P reel/shoot.py -- reel/out 11 19 28d 30b
python3 reel/cut.py reel/out --out reel/out --mp3 "/path/to/乾杯クエスト (Kanpai Quest).mp3"
blender -b reel/shots/30b.blend --python-exit-code 1 -P reel/layers.py -- reel/out/layers.mp4
```

只預覽幾格可在 shoot.py 命令後加 `--frames 13 64 83 --out test`。加 `--master` 可強制使用遠景。程式保留已存在的 PNG，需覆寫時加 `--force`。

完整倉庫另附上次影片、720p 動態分鏡 MV、歌詞和舊全身工程。未指定 MP3 時，剪輯程式取用原 MV 的音軌。獨立 ZIP 使用者需要自備歌曲。下列選用指令需完整倉庫。

```bash
python3 reel/cut.py reel/out --out reel/out --reuse --compare --full
python3 reel/audit.py reel/out
# 若要更改模型或解算條件後重建，請使用另一個輸出目錄，需 g++ 和 C++17
bash reel/rebuild.sh reel/out/rebuilt
```

[rebuild.sh](rebuild.sh) 依序測試膠囊和衣料約束、重新解算衣服、接上整組角色、修正領口並驗證輸出的工程。新的場景位於 reel/out/rebuilt/final/shots。
