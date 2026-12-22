# 乾杯クエスト ｜ 全曲 3D 製作

以 [25 fps 有聲剪輯](../../../../results/gpt-image/mv/camera.txt) 的第一格為零，終點為下一鏡的第一格。全曲 197.60 秒，4,940 格。新場景以公尺建模，Blender Cycles 原生 1280 × 720 算圖。重用 [Casting](../README.md) 已驗證的 11、19、28d、30b 四段，共 523 格。其餘 32 鏡需另拍 4,417 格。原圖用於查構圖與氛圍。

## 排程與驗收

| 目標 | 主要工作 | 驗收依據 |
|---|---|---|
| 第一天 | 比對來源、鎖時間軸，試拍橫丁、道具和角色，啟動雙線算圖 | 雲端分段回傳、首中尾和接點畫面、單格時間 |
| 第二天 | 居酒屋、上班及通勤演出，重用既有角色與骨架 | 眼神、握杯、衣物、道具接觸與腳步 |
| 第三天 | 生日、雪景、散場、細節特寫，完成其餘段落 | 36 鏡剪輯表無空隙或重疊，逐段解碼 |
| 第四天 | 修正、補算、全曲混音檢查和發佈 | 4,940 張解碼畫面各有 3D 來源，保留原音軌和可切換歌詞 |

這是排程目標。只有分段檔完整、雜湊符合、每格解碼成功才算交回。前期樣片、未交回或中斷的工作不增加已完成格數。各日會視驗片結果移動工作。

## 工作目錄

沿用 [Casting 環境](../BUILD.md#環境)。請從本目錄執行。使用專屬工作目錄保留批次與帳目，勿把原曲、金鑰或雲端工作紀錄放入 Git。

```sh
python3 score.py
mkdir -p "$work/parts" "$work/frames" "$work/receipts"
python3 spool.py status "$work"
# 開場四個試拍點，與交片資料夾分開
blender -b --factory-startup -t 4 --python-exit-code 1 -P shoot.py -- "$work" 01 \
  --width 704 --samples 7 --frames 1 116 153 243 --out "$work/proofs/01"
# 原生 CPU 算圖及分段驗證
blender -b --factory-startup -t 4 --python-exit-code 1 -P shoot.py -- "$work" 01 --samples 15
python3 spool.py encode "$work" 01 --samples 15
python3 spool.py verify "$work" 01
```

[時間軸](score.py)會把同一鏡內的多個運鏡合成單一區間。每個新鏡頭從第 1 格編號，JSON 的 master 欄位是全曲第幾格，也從 1 開始。每批最多 48 格。長鏡頭可在背景先用 `encode --ready` 驗收已算完的批次。草稿與低解析度影像無法通過交片檢查。

## 選用 Modal

[打包程式](gpu.py)沿用 [隔離的 Blender 4.3.2 環境](../study/modal_five.py)。下列命令只在本機核對素材及費率。需另安裝 `modal==1.7.1`。

```sh
python3 gpu.py "$work" 29b --cores 3 --ram 8 --samples 23 --timeout 620
```

明確加入 `--render` 才會啟動計費 GPU。僅傳程式、相關素材及字型，容器不開放對外連線。用 `--starts` 可選特定批次的第一格。保留同一個工作目錄的 receipts，預算鎖會拒絕同時開第二個 GPU。執行時依 L4 或 L40S、CPU 數、記憶體及容器最長秒數保守預留，確定關閉後依實際經過時間重估。保留 US$0.80 給非算圖項目，這輪算圖預留上限 US$29.20。實際費用須另查 Modal 帳務。費率變動時先更新 [估費函式](../study/modal_sections.py)。
