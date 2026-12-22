# 「這邊！」雙人招手試拍

把[第 03 鏡](../../../../../results/gpt-image/frames/03.png)改拍成兩個近景。短髮同事先認出進門的人，馬尾同事稍晚才跟著笑。第 49 格換鏡，兩人笑到閉眼的時間分別在第 36 和 61 格。兩段合計 102 格，沿用原曲裡同一個 4.08 秒區間。

[**4.08 秒左右同步對照**](side-by-side.mp4) · [**離線教學包**](lesson.zip) · [原本演出](original.mp4) · [調整後演出](welcome.mp4)

[第 03 鏡實際剪法](in-context.mp4) · [近景剪輯版全曲](kanpai-quest-3d-alt-small.mp4) · [八個姿勢與指距](timing.jpg) · [全曲主版](../README.md)

主版保留五人替主角留座位的遠景和桌上酒杯的特寫。近景剪輯版在 00:16.32 到 00:18.44 之間換成兩人先後招手。四套工具讀取原有角色、動作或設定圖。三視圖和動作庫用於比對與解算，畫面由 Blender Cycles 重新渲染。

兩版各 102 格，使用原生 1280 × 720、每像素最多 16 次取樣。按每格記錄的秒數加總，[原本的演出](original.json)約 1 小時 43 分，[調整後的演出](welcome.json)約 1 小時 42 分。兩次都只使用本機 CPU。部分影格和其他工作共用算力，這個時間差無法用來推估工具的加速幅度。兩段都只在第 49 格偵測到換鏡，沒有停格。

[![同一機位、同一盞燈的短髮同事第 36 格](smile36.jpg)](smile36.jpg)

左邊沿用原本的表演，右邊同時開啟四個模組，另調整笑到閉眼時的臉頰、眉毛、嘴角與下顎。最明顯的差異是手指張開的幅度與笑容的時機。這個機位裡衣服和新增髮絲的變化比較小。這是一組整體對照，無法單獨推算各模組的貢獻。

[![六人靜止上半身與設定稿的重疊區域與新增髮絲](fit.jpg)](fit.jpg)

## 離線練習

[下載 11.2 MB 教學包](lesson.zip)後解壓縮，開啟 `index.html`。網頁使用本機的影片和圖像資料，可在支援 H.264 的瀏覽器直接播放。從 GitHub 下載時請選 **Download raw file**。

1. 在「一次只改一項」切換人物和工具。在 **Humanoit** 看眼瞼，再切到 **手調笑容** 看下顎。這兩個動作可以獨立調整。
2. 選 **Mesh2Hair**，切換「色差 × 12」。亮處標示變動較大的像素。每個像素的紅、綠、藍三個通道分別取絕對差，平均後乘 12，超過 255 的部分以白色顯示。量測欄位始終顯示未放大的平均差。
3. 在「放回連續動作裡看」切到兩指距離，打開半速和循環。比較張手和閉眼的先後。第 49 格換人，曲線也從新演員的控制值開始。
4. 用「看第 03 鏡」確認剪回全景和酒杯的節奏。用「試用 64 組手勢」找替換動作。請把解壓縮後的檔案保留在同一個目錄。

[![雙人演出同步播放，搭配控制器曲線](lesson.jpg)](lesson.zip)

[打包程式](lesson.py)會檢查[原本](original.json)和[調整後](welcome.json)的片長、雜湊、取樣、換鏡時間及音軌，再核對[並排版](side-by-side.json)的來源。若要重建，先在專案根目錄執行以下命令，保留現有的 `lesson.zip`。需要 Python 3.11 以上、NumPy、Pillow、FFmpeg 與 ffprobe。

```bash
git lfs pull --include="kanpai/blender/anime/casting/quest/lab/*.mp4" --exclude=""
cd kanpai/blender/anime/casting/quest/lab
python3 lesson.py "$HOME/kanpai-lesson.zip"
python3 -m unittest -q test_adapters
```

## 四個專案如何接上同一個角色

[手指動作圖鑑](hands.html)有 64 組動作、左右手與六人的手型。下載 HTML 後直接開啟，用滑鼠或手指轉動骨架。金色標示拇指與食指，軌跡線顯示兩指在整段動作中的位置。圖鑑將腕骨固定以便比較指節，試拍再把指節動作接回手臂。

[![手勢切換、時間軸與關節量測](hands.png)](hands.html)

[打包程式](handbook.py)把手指方向量化成 16 位元有號數，再套用各角色的骨長。六人各兩手一共 57,768 個姿勢。對照原始浮點方向，量化造成的關節位移最大約 0.0021 毫米。每個動作事件都有[繁中名稱](events.json)，游標停在時間軸下方的事件按鈕可看英文原文。手勢庫事件從第 0 格起算，試拍影片從第 1 格起算。

| 來源 | 實際用到的部分 | 保留的原始資料 |
|---|---|---|
| [Humanoit](https://github.com/azakhary/humanoit) | [眼球移動和眨眼](groom.mjs)共用雙眼時鐘。眼皮閉合時減弱眼球移動，跟著笑聲抬起臉頰與嘴角。[演出](audition.py)把兩人的眨眼錯開 | 原有的臉部拓撲、鼻唇、視線目標和表情控制器 |
| [charbaby](https://github.com/directed-games/charbaby) | [body_fit](contours.py)以設定稿的正、側面投影求上半身形變。套用到[皮膚、衣物、內襯與紙樣](field.py)，再解布料 | 肩、肘、腕、髖固定，形變上限 9 毫米。沒有把照片上傳給外部服務 |
| [Mesh2Hair](https://github.com/vibegameengine/mesh-2-hair) | 由雕好的髮束擷取曲面、估流向、分區、追蹤髮絲。[重新綁定](roots.py)先核對長度和生長方向，再將曲線的方位與離面距離轉到可動的髮束 | 原有髮型輪廓、髮根與[髮絲求解器](../../wisp.py)。不把所有候選線直接鋪上頭皮 |
| [Handcraft](https://github.com/kevintngo/handcraft) | [解析 GLB](fingers.py)並球面插值到每秒 25 格，雙手各取 15 個指節。此次用 Wave 的右手給短髮、左手給馬尾 | 肩肘、手腕與指根位置、每人的骨長。只讓空手疊加動作，握杯的手繼續用接觸約束 |

## 量測範圍

[六人結果](results.json)記錄了每人的三個角度、眼神樣本、手指及髮絲的實際數值。上半身重疊率是靜止姿勢中模型與設定稿投影交集面積除以聯集面積（IoU）。設定圖遮住衣物的頭髮也可能落在遮罩內。這個指標無法評分五官、表情或動作。

- 先保留背面檢查。後輩與前輩的第一次測試讓背面略差，重新用三面解算，與原解各取一半。六個人的 18 個投影重疊率都沒有降低。這兩人的背面參與第二輪擬合，不能再當作獨立驗證資料。
- 六人共追出 21,374 條候選線，選用 3,601 條。右圖投影以取樣髮束示意，渲染則使用原始細分曲面。只在試拍兩人的動畫中驗證動態碰撞。
- 64 組手勢、每組左右兩手、六套手型合計 768 次骨長檢查。動作庫來源是 60 fps 的手部動畫，沒有將全部動作當作真人動捕。只有 Wave 另做逐格表面檢查。
- [揮手檢查](inspect_wave.py)在兩個角色各 102 格的骨架與細分網格上量測。每隻揮動的手有 15 節發生變化，手腕位置保持不動。檢查手臂自相交、左右臂交會，以及攝影機到兩個瞳孔的連線是否被手臂遮住。最後採用前 48 格短髮與後 54 格馬尾。

[成衣檢查](inspect_costume.py)在骨架、布料和細分都套用後，將左右手臂對照衣服各部位與四張內襯網格。短髮同事測 2,856 組，馬尾同事測 3,060 組。[兩人的量測結果](costume.json)都未檢出交會。這裡只量手臂對服裝，沒有涵蓋全部衣物彼此之間的接觸。

## 重建

先依 [Casting 環境](../../BUILD.md#環境)及 [Quest 動作準備](../README.md#角色動作與檢查)產生 `$work/motion`，在本目錄執行下列指令。使用可寫的獨立絕對路徑。沿用 Casting 的 Python，另備 Node.js 24.22 和 npm。OpenCV 供輪廓擬合使用，與 Blender 自帶的 NumPy 隔離。

```bash
cache="$work/upstream"
study="$work/portrait"
mkdir -p "$cache" "$study"
python3 sources.py "$cache" --fetch
python3 sources.py "$cache"
npm install --prefix "$cache" --ignore-scripts --no-audit --no-fund --no-save --package-lock=false three@0.180.0
python3 -m venv "$study/fit-venv"
"$study/fit-venv/bin/python" -m pip install numpy==2.2.6 scipy==1.17.0 Pillow==13.0.0 opencv-python-headless==4.12.0.88

actors=(Bob Pony Lead Junior Senior Host)
blender -b --factory-startup -t 4 --python-exit-code 1 -P sample.py -- "$study"
node groom.mjs "$cache" "$study" "${actors[@]}"
python3 roots.py "$study"/{Bob,Pony,Lead,Junior,Senior,Host}
"$study/fit-venv/bin/python" contours.py "$cache" "$study"
python3 fingers.py "$cache" "$study"
python3 handbook.py "$cache" "$study" "$study/hands.html"
blender -b --factory-startup -t 4 --python-exit-code 1 -P inspect_wave.py -- "$work" "$study" "$study/wave.json"
blender -b --factory-startup -t 4 --python-exit-code 1 -P inspect_costume.py -- "$work" "$study" "$study/costume.json"
python3 report.py "$cache" "$study" "$study/results.json"
python3 layout.py "$study" "$study/results.json" "$study/fit.jpg"
python3 -m unittest -v test_adapters
```

`sources.py --fetch` 只下載 [24 份指定檔案](upstream.json)，每份都核對 SHA-256。已下載的檔案若有變動會停止。快取在 Git 之外，原始 GLB、上游程式、瀏覽器編輯器與第三方人物網格都未納入這個目錄。圖鑑內含重新取樣並量化的指節方向、事件、目標手型尺寸及 Handcraft 的 MIT 和 NOTICE 全文。請閱讀[授權聲明](NOTICES.md)，各專案其他素材的授權可能不同。

## 拍攝與剪輯

將 `--span 1 48` 改為 `--frames 23 36 45` 並換一個輸出資料夾，可先拍三格。加 `--base` 可保持同一機位、取樣與照明，關閉四個新模組拍攝對照圖。兩份畫面都會執行原本的布料與髮絲模擬。草稿可用 `--draft` 跳過動態求解。

```bash
blender -b --factory-startup -t 4 --python-exit-code 1 -P audition.py -- \
  "$work" "$study" "$study/takes/Bob" --who Bob --span 1 48 --samples 16
blender -b --factory-startup -t 4 --python-exit-code 1 -P audition.py -- \
  "$work" "$study" "$study/takes/Pony" --who Pony --span 49 102 --samples 16
python3 cut.py "$study/takes" "$study/welcome.mp4"
```

[剪輯程式](cut.py)逐格核對角色、序號、解析度、取樣、檔案雜湊與髮絲報告。畫面必須通過全曲的分段檢查，無法把草稿、對照組或低解析度畫面混進成片。

算圖中斷後可以在同一份場景和動作資料上用 `--resume` 接著拍。只有序號、影像雜湊、角色、拍攝選項與試拍模組都符合才沿用已完成的格。若修改 Casting 底層角色或場景，請改用新資料夾。需要整段原始對照組時，兩個角色都使用 `--base` 並輸出到另一個資料夾，再用 `cut.py --reference` 剪輯。

## 每次只開一項

[![兩人各七次同機位渲染，分開看眼神、笑容、手指、髮絲和上衣](isolation.png)](isolation.png)

同一人左欄是原始演出，右欄每次只改標示的那一項，最後一列才同時啟用。短髮同事先看嘴角和下眼瞼，馬尾同事原本就笑得很開，可以看拇指、眼睛和上衣鈕扣的位置。

這兩個近景裡，優先調眼神和空手手勢。charbaby 適合在做衣服和身型時用。Mesh2Hair 的細髮在此機位、光線與輸出尺寸下很不顯眼。原來的髮束造型仍然主導輪廓，想改分線或蓬鬆度應先檢查髮根和主要髮束。

[控制器測試](inspect_controls.py)把每人的第 1 到 102 格分別套用五種調整，再核對每個控制器和關節。前四套工具各有一個選項，另把手調笑容獨立放在 `laugh`。每一組都從同一個原始動作開始。測試會拒絕動到軀幹或手腕的結果。

| 鏡頭 | 拇指與食指指骨末端距離 | 眨眼控制量 | 下顎開度控制量 |
|---|---|---|---|
| 短髮，第 36 格 | 65.5 → 84.0 毫米 | 0 → 1 | 0.36 → 0.67 |
| 馬尾，第 61 格 | 61.9 → 90.7 毫米 | 0.34 → 1 | 0.86 → 0.93 |

[實測資料](controls.json)裡的距離在骨架座標計算，未扣掉指腹厚度。眨眼和下顎以 0 到 1 的控制值表示，1 代表該項變形全開。單開 `humanoit` 會改變眼神、眨眼和少量臉頰，保留下顎開度。單開 `laugh` 會動下顎、臉頰、眉毛與嘴角，眨眼仍用原始時間。單開 `handcraft` 只動揮手的 15 節指骨。`charbaby` 和 `mesh2hair` 改動網格和曲線，直接看控制量看不到它們的效果。

[動作曲線](motion.json)在第 49 格換人。每位演員都有原始版本 `base` 和合併版本 `takes`。查詢第 `i` 格時，選出 `first <= i <= last` 的演員，讀取陣列中 `i - first` 的位置。這些數值來自動作控制器與指骨，還沒套用網格、材質與燈光。兩人的指距最大值分別在第 30、58 格，稍後才笑到閉眼。換鏡時曲線分開繪製。

先完成上面的 `takes` 和 `base` 拍攝，或只用 `--frames` 在這兩個資料夾各拍出短髮第 36 格、馬尾第 61 格。再單獨拍攝五種版本。可在 Bash 執行以下指令。

```bash
blender -b --factory-startup -t 4 --python-exit-code 1 -P inspect_controls.py -- \
  "$work" "$study" "$study/controls.json" --motion "$study/motion.json"
for who in Bob Pony
do
  frame=36
  if [ "$who" = Pony ]
  then
    frame=61
  fi
  for change in humanoit laugh handcraft mesh2hair charbaby
  do
    blender -b --factory-startup -t 4 --python-exit-code 1 -P audition.py -- \
      "$work" "$study" "$study/solo/$change/$who" --who "$who" \
      --frames "$frame" --only "$change" --samples 16
  done
done
python3 isolate.py "$study" "$study/isolation.png"
```

[對照圖程式](isolate.py)驗證兩人各七張原始 PNG，同一列對左右畫面取相同像素範圍。只看短髮同事時可在最後一行加 `--who Bob`。分項測試圖會被 `cut.py` 擋下，避免不小心混進雙人演出的影片。

[各區域的像素變化](isolation.json)可以直接從上方 PNG 重新計算。在每對 288 × 224 的原尺寸裁切上，計算對應像素三個 8 位元色彩通道的絕對差，再對整區取平均。兩個髮區的平均差分別是 0.38 和 0.45，手部是 9.18 和 14.59。這項數值受裁切、光線和降噪影響，只能描述這一格的畫面改變幅度，無法衡量動作品質或其他角度的效果。

## 把近景放回原來的鏡頭

[左右比較程式](duo.py)將兩個版本的相同區域裁成 4 比 3，並排輸出 720p。畫面右下角的格號從 1 起算。原始和新版影片必須包含同一段音訊與相同取樣設定。

[全曲替換程式](recut.py)會另存新檔。只需全曲母版、雙人試拍影片，以及兩個同檔名的 JSON。第 03 鏡前 19 格仍是五人入鏡，第 20–48 格切到短髮同事，第 49–72 格換馬尾同事，最後 30 格回到桌上的啤酒。只有這一鏡重新編碼，其他 35 鏡解碼後的像素須逐格相同。節目音軌、章節和雙語歌詞也會比對。

想取回同一份高畫質版，可從 Git LFS 下載[母版](../kanpai-quest-3d.mp4)、[試拍](welcome.mp4)和[剪好的第 03 鏡](in-context.mp4)，保留同名 JSON，在本目錄執行下列指令。輸出路徑要選新檔。這一步需要系統 Python、NumPy、FFmpeg 和 ffprobe，無須再次渲染或使用雲端帳號。

```bash
python3 recut.py ../kanpai-quest-3d.mp4 welcome.mp4 "$HOME/kanpai-welcome.mp4" --locked in-context.mp4
```

`--locked` 沿用已編碼的畫面，再把原曲音軌、章節與字幕封裝回去。程式以[第 03 鏡的紀錄](in-context.json)核對輸入與輸出影片的 SHA-256。完整的[剪輯紀錄](alternate.json)另列有逐段來源。本次使用 FFmpeg `7.1.5-0+deb13u1`，重建出的高畫質版共 147,575,081 位元組。另為下載製作的[小檔](kanpai-quest-3d-alt-small.mp4)經過全曲壓縮，另有[檔案資訊](kanpai-quest-3d-alt-small.json)。

若使用其他 FFmpeg 版本，或需要換成自己的試拍，省略 `--locked in-context.mp4` 即可重新編碼第 03 鏡。即使用同一套編碼器，多執行緒重編的檔案也可能有不同的雜湊。兩條流程都會檢查這一鏡的畫面來源，並核對保留的 4,838 格和全曲 57 段歌詞。

若要用自己拍的兩組素材，請接續上方 `study` 流程。

```bash
python3 cut.py "$study/base" "$study/original.mp4" --reference
python3 duo.py "$study/original.mp4" "$study/welcome.mp4" "$study/side-by-side.mp4"
python3 recut.py ../kanpai-quest-3d.mp4 "$study/welcome.mp4" "$study/alternate.mp4"
python3 chapter.py "$study/alternate.mp4" "$study/welcome.mp4" "$study/in-context.mp4"
```

[第 03 鏡匯出程式](chapter.py)直接複製剪輯版的畫面與試拍的 AAC 音軌。可以單獨看片，也可以把這一鏡留給下一次 `--locked` 使用。
