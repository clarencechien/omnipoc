# 乾杯クエスト｜Cycles 四鏡與關節檢查

[最新原生 720p 版](../native/README.md) · [歷次實驗索引](../VERSIONS.md)

[四鏡連剪](four.mp4)　[骨架疊圖](bones.mp4)　[全曲 MV](mv.mp4)　[上一版與新版同步對照](compare.mp4)　[Blender 場景](shots/)

![四組近拍、全景，各自以 1280 × 720、12 次取樣重渲](stills.jpg)

四鏡共 557 格原始動畫，按音樂時碼取 523 格，每秒 25 格，片長 20.92 秒。動態版每格都由 Blender 4.3.2 的 Cycles 在 CPU 上計算。原生 576 × 324、每像素 4 次取樣，使用法線和反照率輔助 OIDN 降噪，再以 Lanczos 放大至 1280 × 720。上圖另以每像素 12 次取樣渲染。畫面細節和噪點有差異。

全曲版長 3 分 17.60 秒，保留原曲、日文和繁中字幕及其他 32 鏡的動態分鏡。左右對照用 [reel](../reel/four.mp4) 作左畫面，新版在右。

| 場景 | 人數 | 原曲區段 | 原始格數 | 成片格數 | 近拍格數區間 |
|---|---:|---|---:|---:|---|
| [11 居酒屋](shots/11.blend) | 6 | 00:56.88 – 01:01.52 | 127 | 116 | 1–29 |
| [19 辦公室](shots/19.blend) | 5 | 01:38.76 – 01:43.40 | 118 | 116 | 47–84 |
| [28d 合照](shots/28d.blend) | 6 | 02:50.84 – 02:56.68 | 162 | 146 | 73–100 |
| [30b 雪夜](shots/30b.blend) | 1 | 03:08.28 – 03:14.08 | 150 | 145 | 72–107 |

## 骨架與表演

每一位角色都有自己的 Armature。開啟場景按空白鍵即可看兩台攝影機切換。用 Shift + Alt + Z 切換視窗疊圖，從 Outliner 選 Rig.Lead 進 Pose Mode。Spine、Head、Clavicle、Sleeve、Cuff、Hand、Thigh、Shin、Foot 控制身體。手指保留掛在手骨下的分節控制。軀幹衣片跟隨脊柱，兩袖與兩條褲管各有一層內襯，這八個網格都有啟用中的骨架修飾器。隱藏的 Lining 物件可從 Outliner 顯示。

- [關節修正](rigging.py)固定肩到手腕及髖到腳踝的兩端，以兩段骨長求出可行的肘膝位置，依原動作的彎曲方向、桌高與時間平滑選取姿勢。修正合照裡空手反折、坐姿手臂和大腿伸縮，保留杯子、手腕和腳掌的目標。用手掌局部長軸和前臂量夾角，三隻反折的空手從約 147–171° 降至 30° 以內。
- [衣料綁定](bind.py)先求世界座標下的碰撞，再反算每個頂點的混合骨架矩陣，把布料形態鍵放回骨架變形前的空間。做大幅改動需重算碰撞。頭、臉、手和鞋等部件沿用骨頭父子關係，衣服下方用局部支撐面。沒有完整皮下肌肉與軟組織模型。
- [手與圍裙](fitting.py)重新求解三名打字者共 24 指、118 格的三節指骨角度，對齊原始按鍵高度軌跡。老闆在合照的圍裙由一片平面換成 23 × 22 個取樣點，根據腿部和外衣表面逐格調整垂墜，162 格的檢查沒有偵測到圍裙與這三片衣物相交。
- 主角的臉略微縮短，收下顎外側、抬下巴輪廓，保留口型和眼瞼的接合。四場戲有不同的視線先行、點頭、歪頭與左右眉峰時間差。[燈光和材質](stagecraft.py)分別配置窗光、暖色燈籠、雪夜街燈和天空。Cycles 最多兩次反彈，含一次漫反射間接光。

[骨架影片](bones.mp4)左邊經實際攝影機投影，包含被遮住的部位，右邊用正交投影顯示主角全身。綠色為角色左側，橘色為右側，角度從肘膝伸直的 0° 起計。[逐格檢查](checks.json)的 degrees 依序是最小、最大和相鄰原始格的最大變化。arm_elevation、hip、ankle_axis 為骨軸間的幾何角度。握杯的拳頭使用握柄控制，沒有套用空手的手掌方向指標。stance_step_mm 記錄腳踝高度在最低點 0.2 mm 以內的連續兩格之間最大水平位移，雪夜約 0.14 mm。全員袖窿接縫最大誤差低於 0.001 mm。主角下顎與抽查的領口、圍巾等網格逐格測試沒有發現交疊。

## 碰撞與已知限制

[髮絲](fibers.py)從原來的動態導引線建立每根 11 點的獨立曲線。主角 7,194 根，四名同事各 1,100 根，老闆 560 根。主角的 1,199 條導引線提供慣性和彎曲動作，細髮各自有固定髮根、不同半徑、位置與微幅擺動。[接觸解算](contact.cpp)在每人頭部建立包圍盒樹，對候選線段做三輪膠囊間距與長度修正。原本的底髮、眉毛及部分造型塊仍保留。這是由動態導引線驅動的逐根位置解算，細髮沒有跨格獨立速度。

布料沿用 [reel 的重力、彎曲、剪切與慣性解算](../reel/dynamics3d.py)，再處理同片、跨片和跨人物的頂點對三角面、邊對邊接觸，包含內襯、軀幹、袖管、褲管與領口等衣片。最後在綁定空間[調整內襯間距](lining.py)。隱藏內襯不影響成片曝光。

[八格複驗](residual.json)每鏡取一近一遠。before 和 after 依序記錄主角髮絲膠囊相交深度超過 0.1 mm、0.2 mm 的線段對數，以及所有大於零的交疊深度合計的毫米數。八格超過 0.1 mm 的線段對從 1,020,437 降至 522,028。外衣對各自內襯的相交面對數由[最後間距修正前](pre-clearance.json)的 17,641 降至 9,234。每一對是一次幾何測量，同一個褶皺可能造成多對相交。碰撞修正次數另見 checks.json，不代表穿模已消除。

髮根、腋下、肘膝內側等密集區仍有交疊。解算使用離散取樣，沒有連續碰撞保證，也未涵蓋所有髮絲對衣物、手指對道具的接觸。低取樣動態版的髮絲、眼鏡和遠景偶有閃動，肩頸與手部造型仍偏硬。

## 重現

在 kanpai/blender/anime 執行。需要 Git LFS、Blender 4.3.2、g++、Python 3、NumPy、Pillow、oidn 0.2.1、FFmpeg 與 Noto CJK 字型。若有多套 Python，請讓 Blender 的外部 python3 找到 oidn 及 NumPy。打開工程直接 F12 會看見導引髮束，最終細髮和外部降噪由 take.py 建立。獨立工程包可重渲四鏡，請自備歌曲。重建原始動作、全曲和對照版需完整倉庫。

```bash
mkdir -p cycles/out
g++ -O3 -std=c++17 -fPIC -shared cycles/contact.cpp -o cycles/out/contact.so
g++ -O2 -std=c++17 cycles/test_contact.cpp -o cycles/out/test_contact
cycles/out/test_contact
ln -sfn "$PWD/cycles/shots" cycles/out/shots
blender -b -t 4 --python-exit-code 1 -P cycles/take.py -- --work cycles/out cycles/out/frames 11 19 28d 30b --width 576 --samples 4
python3 cycles/cut.py cycles/out --out cycles/out --mp3 "/path/to/乾杯クエスト (Kanpai Quest).mp3"
blender -b -t 2 --python-exit-code 1 -P cycles/check.py -- cycles/out
python3 cycles/bones.py cycles/out cycles/out
blender -b -t 2 --python-exit-code 1 -P cycles/residual.py -- cycles/out
```

單格測試可在 take.py 命令只選一鏡，尾端加 `--frames 13 54`。程式保留已完成的 PNG，提高解析度或取樣時請換空的輸出目錄，例如 `cycles/out/prints`。全曲與同步對照可用以下命令製作。

```bash
python3 cycles/cut.py cycles/out --out cycles/out --reuse --compare --full
python3 cycles/audit.py cycles/out
```

從 reel/shots 重建時，使用獨立暫存目錄，勿連結到已完成的工程。playback.py 會寫入 cycles/shots，請先保存自行修改的版本。metrics.py 用 bind.py 產生的四份衣料統計、check.py 的關節量測與 take.py 的逐格記錄彙整檢查報告。

```bash
mkdir -p cycles/rebuild
cp cycles/out/contact.so cycles/rebuild/
blender -b -t 4 --python-exit-code 1 -P cycles/bind.py -- cycles/rebuild 11 19 28d 30b
blender -b -t 4 --python-exit-code 1 -P cycles/playback.py -- cycles/rebuild
```
