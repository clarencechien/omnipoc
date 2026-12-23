# 乾杯クエスト ｜ 動作和西裝試拍

[製作指南與商用注意事項](../../../../../../guide.md#哪些工具值得用) · [全曲和雙語歌詞](../README.md) · [六段 BVH 動作](kanpai-walk-bvh.zip) · [三欄骨架檢視器](kanpai-walk-rig.html)

**先看原片出問題的那一格。** 肩膀的形狀、拍手的接觸、走路的節奏和布料的反光，各有不同的控制方式。下列檢視器可在 GitHub 點「Download raw file」下載後離線開啟。所有測試都使用《乾杯》自己的角色。原版全曲和下列實驗分開保存。

## 第 27 鏡的右肩

[![同姿勢下的原版、袖山修正、牛津布材質](kanpai-shoulder.jpg)](kanpai-shoulder.jpg)

[五層滑動對照](kanpai-shoulder.html) · [布料量測](fit-check.json) · [貼圖來源及雜湊](fabric.json)

- 第一組讓碰撞人台對照蒙皮後的西裝。上臂在布料解算前就有一處突起。
- 第二組切換雙層布料。腋下的摺痕變了，肩頭仍然偏圓。
- 第三組只修袖山。以當格的肩肘連線為軸，用上臂稍下方同一條布紋線估計餘量。上臂抬起時平順收進過量的布，保留袖窿縫線、手肘和袖口。模擬後讓外層和內裡同步減緩局部急折，避免擠掉兩層的間距。
- 第四組在同一件衣服上換貼圖。使用 NVIDIA SimReady 的 Oxford、Cotton White，保留人物原有的底色，翻領、滾邊和領帶也保留原材質。馬尾的針織衫另用 Wool Fuzzy。

[裁片紋理](textiles.py)依紙樣定位每一個面的四角，接縫兩側分開取樣，避免手臂抬起時衣料滑過織紋。底色採 sRGB，切線法線、反光權重和粗糙度採 Non-Color。這是為 Cycles Principled BSDF 調過的轉換，沒有照搬整套 USD 著色器。紙樣、碰撞處理和兩層物理模擬仍由本片的[服裝系統](../../drape.py)負責。

在第 27 鏡取 18 個原版姿勢，先關閉最後的細分和加厚。沿袖片第 5 到第 20 列取到肩肘軸的最大垂直距離，再跨姿勢平均。左袖外側由 55.10 變為 50.53 mm，右袖由 54.36 變為 49.35 mm。兩側第 0 列接縫都沒移位。五位演員共 24 個有貼圖的面板，198,986 個四邊形都通過無塌陷和無翻折的局部 UV 檢查。UV 結果無法判定整件衣服的碰撞情形。

## 拍手的節奏和接觸

[表演程式](applause.py) · [逐次拍合與手指網格檢查](clap-check.json) · [蛋糕和餐桌檢查](service-check.json)

第 27 鏡的主角用右手主拍，左手稍微讓位。完整拍合前 4 格，右腕到拍點的平均直線位移為 92.15 mm，左腕為 44.38 mm。各人有自己的速度、掌面斜度、收指時間和回彈，吹蠟燭與許願的停頓仍保留。可在 [applause.py](applause.py) 的 `CASTING` 調整每位演員。

第 09、10、26、27、29a 鏡共有 14 段角色動作，計入暫停拍手的段落後共 3,223 個角色影格。[檢查器](check_claps.py)逐格比較左右手外露網格和各自的自交，並在 181 次雙手完全抬起的拍合格檢查距離。距離以表面頂點到另一側三角面的最近距離估計，是實際最小距離的上界。這項檢查不涵蓋連續兩格之間或袖子遮住的皮膚。餐具與鄰座手臂另查 10、26、27 三鏡。

## 走路三版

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
python3 shoulder.py "$work/shoulder" "$work/kanpai-shoulder" --metrics "$work/fit-check.json"
blender_run check_claps.py "$work" "$work/clap-check.json"
blender_run check_props.py "$work" table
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
curl -fL https://huggingface.co/nvidia/SOMA-X/resolve/main/SOMA_neutral.npz -o "$work/neutral.npz"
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

### 用畫面回推骨架

**這是動作還原測試。** 先用原版 3D 動作拍兩種全身畫面，再讓 GEM-X 只看 RGB、手動裁切範圍、時間和鏡頭內參。預測完成後才交給另一個程式與原骨架比較。跟拍共 116 格，固定攝影機取前 50 格，兩者是同一段表演。固定機位用五個手動框內插，其餘時間不餵深度、分割或關節座標。這能量化本角色的還原誤差，不能用來估算所有真人影片的精度。

[讀取條件與預測](rgb_motion.py)使用 NVIDIA GEM-X 的原生 77 關節流程。2D 點來自 ViTPose，影像特徵來自 Body Pose，完整 30 Hz 序列再交給 Motion。以原本 25 Hz 時鐘取回各格。重複的 RGB 畫面只需計算一次特徵。[檢查器](rgb_check.py)比較肩、肘、腕、髖、膝和踝的左右共 12 個關節。3D 部分先套回角色骨長再以骨盆為原點，沒有逐格旋轉或縮放去迎合答案。固定機位另查首尾位移。

先用原來的 Casting 環境拍攝。下面三欄保持同一套舊衣服和光源，方便分辨動作。固定鏡頭只供還原測試。

```bash
blender_run witness.py "$work" "$work/old" --original --samples 12
blender_run witness.py "$work" "$work/control" --control --samples 12
blender_run witness.py "$work" "$work/new" --samples 12
blender_run witness.py "$work" "$work/fixed" --original --fixed --samples 9
python3 cut_motion.py "$work" body "$work/walk.mp4"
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
  TORCH_FORCE_WEIGHTS_ONLY_LOAD=1 "$py" rgb_motion.py "$work/old" "$work/weights" "$work/rgb" --part "$part" --count 116 || exit 1
  TORCH_FORCE_WEIGHTS_ONLY_LOAD=1 "$py" rgb_motion.py "$work/fixed" "$work/weights" "$work/rgb-fixed" --part "$part" --count 50 --fixed || exit 1
done
python3 rgb_check.py "$work" "$work/rgb"
python3 rgb_check.py "$work" "$work/rgb-fixed" --fixed
```

### 套回分鏡

[拍攝入口](apply_take.py)只有加上 `--treatment` 才套用新版拍手、袖山和貼圖。拍河岸或離店時讀取已經檢查過的動作。只拍第 27 鏡可以跳過 MotionBricks 和 GEM-X。先用 `--frames 185 --out "$work/proof"` 做一格，確定演員、光線和構圖後再拍整鏡。正式檔案在 `$work/frames`，和原版輸出分開。

```bash
blender_run apply_take.py "$work" 23  --samples 18 --treatment
blender_run apply_take.py "$work" 27  --samples 19 --treatment
blender_run apply_take.py "$work" 30a --samples 20 --treatment
python3 cut_motion.py "$work" lyrics "$work/excerpt.mp4"
python3 cut_motion.py "$work" feature "$work/feature.mp4"
python3 ../burn_lyrics.py "$work/feature.mp4" "$work/feature-lyrics.mp4" --small
```

剪輯前先用 Git LFS 取回 [原版母片](../kanpai-quest-3d.mp4)。[重新剪輯](cut_motion.py)會驗逐格雜湊、尺寸、取樣、幀率、章節和音訊。`excerpt` 保留乾淨畫面，`lyrics` 將對應段落的兩行歌詞燒在短片裡，切點的原曲有短淡入淡出。`feature` 更換全曲中的指定鏡頭，保留其餘畫面的解碼結果、原 AAC、可切換字幕和章節。最後才用[燒字工具](../burn_lyrics.py)輸出硬字幕版。若想只剪一鏡，可在剪輯指令末端加 `--shots 27`。

## 授權範圍

- [MotionBricks 的程式與模型條款](https://github.com/NVlabs/motionbricks/blob/54fc563aeaaf819a753d72cc9fdc6713989cdd43/docs/soma_model.md#license-and-terms-of-use)和 [Bones 範例動作的限制](https://github.com/NVlabs/motionbricks/blob/54fc563aeaaf819a753d72cc9fdc6713989cdd43/assets/motions/README.md)分開。這裡用原來的 CMU 步態、自己的導演動作、SOMA 骨架參數和預訓練模型。未取用評估限定的 BVH 或 CSV。BVH 壓縮包內保留來源紀錄。
- [RGB MoCap](https://github.com/toyxyz/toyxyz_RGBMocap/blob/02d07f104cec54d2896d242fb2f6acb262263ecd/LICENSE) 的 BVH 模組是 MIT。未啟動 Windows UI。單人影像推論直接跑 [GEM-X](https://github.com/NVlabs/GEM-X/tree/4aef1452e5df171deff4f293c08e643eb450981e)，另核對[第三方程式](https://github.com/NVlabs/GEM-X/blob/4aef1452e5df171deff4f293c08e643eb450981e/ATTRIBUTIONS.md)、[模型版本](https://huggingface.co/nvidia/GEM-X/tree/b111f2dcf3ebcf57965fd53499cb645dfa5ba25c)與 [NVIDIA Open Model License](https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/)。這裡沒有分發模型權重或伴隨的示例影片。
- [SimReady Materials v0.2.0](https://github.com/NVIDIA-Omniverse/PhysicalAI-SimReady-Materials/blob/v0.2.0/LICENSE.md) 的材質與紋理採 MIT-0。原圖可從官方取得，儲存庫保留來源及對應方式。
- 對外發行 MV 需另確認歌曲、詞曲、錄音、歌聲和角色的權利。日後使用真人影片或向客戶交付程式、模型、動作檔時，依交付範圍重查出演同意、授權與聲明。
