# 乾杯クエスト｜真人動捕、手部接觸與服裝

[四鏡有聲版](four.mp4) · [同步看兩版](compare.mp4) · [六人棚拍](wardrobe.jpg) · [主角 Blender 工程](Lead.blend) · [全身](body.jpg) · [翻領與袖口](detail.jpg) · [打字近拍](keyboard.jpg) · [逐格資料](checks.json)

四鏡共 20.92 秒，Cycles 原生 1280 × 720，25 fps。沿用[前版](../silhouette/README.md)的剪接點、運鏡、角色造型基礎、唱詞和 AAC 音軌。[同步對照](compare.mp4)左邊是前版，右邊是這次的演出。兩邊的場景和光源相同。

![六人舉杯全景](cast.jpg)

## 真人表演如何進入四鏡

取自 CMU Graphics Lab 八段真人動作，包括一組雙人對話、一組傳遞飲料、兩段喝飲料、打字與步行。各角色保留原有戲劇調度，另選動捕片段、時間區間及慣用手。對白動作只取身體和手勢。六人的出場鏡頭不同，雪夜只有主角。

| 鏡頭 | 成片格號 | 動捕來源 | 配合現場的校正 |
| --- | --- | --- | --- |
| 11 居酒屋 | 1–116 | 13_09、14_37、22_13、23_13、18_08 | 五個人伸手時保留碰杯點，店主採用聽說時的重心移動 |
| 19 辦公室 | 117–232 | 79_85、18_08、19_08 | 三個打字角色分別取不同時間，另兩人參考雙人交談 |
| 28d 六人舉杯 | 233–378 | 13_09、14_37、22_13、23_13 | 依持杯手鏡射、調整抬手時間。空手分別收向外套或圍裙，或在身側平衡 |
| 30b 雪夜 | 379–523 | 02_01 | 依原本落腳相位循環取樣步態，保留雪地路徑及原腳掌錨點 |

[動捕轉移](retarget.py)在角色骨架空間解算。先從髖、脊椎和頸部關節取得傾斜與位移，從肩髖差取得轉向，分開控制頭部、鎖骨、手肘和手腕，並讓衣物從胸口到腰線逐漸減少旋轉。手臂以肩點和腕點為兩端，利用兩球交圓找到符合上臂和前臂長度的肘位。動捕手肘引導彎曲方向。每格寫回 Blender 動畫曲線，之後再解算手指與衣物。這裡用髖部支點近似重心，沒有計算全身質量分布或肌肉受力。

![六人服裝與姿勢](wardrobe.jpg)

## 身型和服裝

[六組版型](wardrobe.py)各自設定肩、胸、腰、髖、袖子和褲腳。在移動中的軀幹表面調整肩線和腰部轉折，再沿袖窿縫合上臂。曲肘的內側增加壓褶，外側保持張力。西裝調整翻領寬度、領尖、袖鈕、胸袋和褲管垂墜。針織衫、腰帶、店主圍裙使用各自的滾邊和紗線材質。布料使用分層約束、慣性和依姿勢變化的褶皺，局部仍有程序化的形變。

![同格全身比較](body.jpg)

![同格肩頸與握杯比較](detail.jpg)

## 手指和驗證範圍

CMU 資料無法提供本片每根手指的實測角度。[手掌與指節](../physique/palms.py)利用每手 19 根控制骨、腕速與動作相位生成開合，指腹依實際杯把截面重新定位。打字依鍵盤高度限制指尖並讓各指落下的時機錯開。鍵盤使用鍵面高度近似，沒有模擬每顆鍵帽的彈簧。

![打字近拍](keyboard.jpg)

[檢查報告](checks.json)按鏡頭收錄動捕編號、是否鏡射、髖位移範圍、轉身幅度、手臂長度誤差、手掌網格與接觸紀錄。四鏡共 4,948 次逐手檢查，取樣在 127、118、162、150 格的原始動畫時間軸。每次檢查細分後同手非相鄰表面、握杯手與自己的杯把和杯身。未涵蓋不同人的互碰、兩隻手互碰、全部布料層或格間瞬時接觸。接觸結果不代表姿勢的自然度。成片逐格比對解碼結果和原始鏡頭，另比對音軌雜湊。低取樣降噪仍可能讓髮絲或細小布紋閃動。

## 資料來源

The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.

[CMU Graphics Lab](http://mocap.cs.cmu.edu/) 採集，Bruce Hahne 轉為 MotionBuilder BVH，取自 [una-dinosauria/cmu-mocap](https://github.com/una-dinosauria/cmu-mocap/tree/09a07f54f3bbb58797325f009282d0b2048a2871)。參閱[原始使用說明](https://github.com/una-dinosauria/cmu-mocap/blob/09a07f54f3bbb58797325f009282d0b2048a2871/READMEFIRST.txt)與[來源及 SHA-256 清單](clips.json)。[轉換程式](source.py)排除開頭的校準姿勢，按 BVH 階層與旋轉順序求出每秒 120 格的關節中心，再對齊座標並按肩寬正規化。[關節資料](centres.npz)可直接離線重建。

## 重建

可直接用 Blender 4.3.2 開啟 [Lead.blend](Lead.blend)，按空白鍵播放第 28d 鏡的 162 格主角動畫。工程包含杯子、角色、棚燈與相機。骨架和布料已逐格寫入，沒有音軌。更改握杯位置後需要重算手指和服裝。

依照[前版環境](../silhouette/README.md)安裝 Blender 4.3.2、FFmpeg、NumPy、Pillow、Noto Sans CJK 及 Open Image Denoise，使用 Git LFS 取得既有模型與影片。在 kanpai/blender/anime 目錄執行。

```bash
# 快速試拍第 28d 鏡的兩個輸出格
blender -b -t 4 --python-exit-code 1 -P mocap/render.py -- /tmp/kanpai-test 28d 1 50

# 單獨重建主角和燈光，輸出 studio/Lead.blend
bash mocap/make.sh /tmp/kanpai-capture actor

# 可編輯的四個分鏡工程
bash mocap/make.sh /tmp/kanpai-capture export

# 全部重算、剪輯並檢查
bash mocap/make.sh /tmp/kanpai-capture all
```

[重建腳本](make.sh)另提供 fit 模式單獨比較主角、edit 模式從已有的原始分鏡及棚拍資料重剪。需要重新產生動捕資料時，可用 python3 mocap/source.py 下載清單中的八個 BVH，或在命令末尾提供存放這些檔案的資料夾。無需重下載即可渲染。
