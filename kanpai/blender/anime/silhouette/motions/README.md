# 乾杯クエスト｜現成人偶動作

[重心與收手調整，3.6 秒](performance.mp4) · [動作轉移與慢動作比較](compare.mp4) · [六段動作同時播放，8 秒](actions.mp4) · [可調整動作的 Blender 工程](Actions.blend) · [主角舉杯試拍，3 秒](toast.mp4) · [回到四鏡](../README.md)

## 開啟工程

用 Blender 4.3.2 開啟 [Actions.blend](Actions.blend)，按空白鍵即可播放。整條時間軸 24 秒，每 4 秒換一段。按數字鍵盤 0 離開相機，拖曳滑鼠中鍵可以繞看手腕。要顯示骨架請打開視窗右上角的「顯示疊加層」。要編輯動作，在 Nonlinear Animation 視窗選取片段，按 Tab 進入調整模式，再用 Pose Mode 和 Graph Editor 編輯。時間軸標記分隔六個片段。

| 起始格 | 片段和原始 GLB | 適合觀察 |
| ---: | --- | --- |
| 1 | [Drink](drink.glb) | 手先抬起，手肘隨後向外，放回時的路徑也不同 |
| 121 | [PickUp_Table](pickup-table.glb) | 伸手時的前傾和回收 |
| 241 | [Celebration](celebration.glb) | 蹬腿、重心與雙臂的先後 |
| 361 | [Sitting_Talking_Loop](sitting-talking.glb) | 坐著說話時的胸口轉向和雙手節奏 |
| 481 | [Idle_Talking_Loop](idle-talking.glb) | 聽者和說話者的手勢參考 |
| 601 | [Walk_Formal_Loop](walk-formal.glb) | 正式步態、肩髖反向轉動 |

這六段都是原地骨架動作，原始 GLB 沒有網格或道具。Blender 工程加上可見的分件人偶和時間軸，部分短動作會重播，餘下時間停在最後姿勢。預覽片用另一套簡化幾何同時呈現六組關節軌跡，前後四秒的視角不同。兩者都沒有附加杯子或桌椅。

## 從喝飲料改成舉杯

[重心與收手調整版](performance.mp4)以主角單人演出 3.6 秒。看起手時的預備動作、點頭和空手擺動，最後一秒留意手肘收回與腰部回正的先後。[節奏控制](toast_timing.py)拉長放杯的時間，同時讓肩膀、髖部與空手的動作錯開。

以右手控制骨從高度範圍的 90% 回落至 10% 計算，兩版約為 0.32 秒和 0.60 秒。骨架空間裡，腰部支點的橫向移動範圍從約 1 公分增加到 5.5 公分。數值來自 162 格骨架目標，沒有量測人體受力或真正的質心。

[同步比較](compare.mp4)左邊播放原動作，右邊是主角。同一段先放原速，再以半速重播上半身。

[三秒試拍](toast.mp4)以第 28d 鏡的主角、啤酒杯和服裝為基礎，獨立於[四鏡有聲版](../four.mp4)。[轉移程式](transfer.py)讀取 Drink 的骨盆、胸椎、雙肩、肘與腕部曲線，重新計算主角兩臂關節位置。用兩節手臂的固定長度與原始手肘方向求解，保持腳掌著地。杯子直立停在臉旁，另一隻手自然垂下。眼神、笑容和點頭另外製作。指節沿用本片的杯把接觸與手型控制。

曲線經過比例調整和重新解算。它保留抬手、短暫停留和收回的節奏，沒有模擬杯中液體，也沒有將原始手勢直接當成握杯姿勢。這是動作庫應用測試，來源沒有標示真人動捕。想在第 11 鏡用同一種作法，還要對準吧台高度、手肘支點、他人的杯沿和碰杯時間。

## 來源和授權

動作出自 Quaternius 的 [Universal Animation Library Pro](https://quaternius.itch.io/universal-animation-library)，使用 [Sprute 的逐段匯出檔](https://github.com/sprited-ai/sprute/tree/main/motions/quaternius)。六個 GLB 的授權為 [CC0 1.0](LICENSE.txt)。[檔案清單](clips.json)記錄原始名稱、循環標記與上游 SHA-256。此授權說明適用於動作檔。人偶、燈光和主角試拍另行製作。

## 重建和驗證

在 `kanpai/blender/anime` 目錄執行。Blender 工程使用內建 glTF 匯入器。六格預覽需要 NumPy、Pillow、ModernGL、EGL、Noto Sans CJK Bold 和 FFmpeg。主角試拍另需[主角工程所用的資產與環境](../README.md)。

```bash
mkdir -p /tmp/kanpai-actions
blender -b --python-exit-code 1 -P silhouette/motions/mannequin.py
python3 silhouette/motions/review.py /tmp/kanpai-actions
blender -b -t 4 --python-exit-code 1 -P silhouette/motions/transfer.py -- /tmp/kanpai-actions test
blender -b -t 4 --python-exit-code 1 -P silhouette/motions/transfer.py -- /tmp/kanpai-actions save
blender -b -t 4 --python-exit-code 1 -P silhouette/motions/transfer.py -- /tmp/kanpai-actions
python3 silhouette/motions/compare.py
blender -b -t 4 --python-exit-code 1 -P silhouette/motions/transfer.py -- /tmp/kanpai-actions/acting acting
```

[讀取器](sample.py)針對這六個 GLB 的資料格式實作，檢查檔案雜湊後，以秒為單位插值並沿節點樹累乘。[工程產生器](mannequin.py)每三格比對 65 個骨頭起點，容許誤差 0.2 毫米。檢查通過才保存本目錄的 Actions.blend。[六格預覽程式](review.py)會在指定的工作目錄產生 actions.mp4。

轉移程式的 `test` 模式匯出六格試拍，`save` 另存工作目錄中的 Toast.blend，不加模式則建立本目錄的 toast.mp4。後兩種模式先檢查 162 格的手指自交和手與杯子的交叉。這些檢查沒有覆蓋全身或衣料之間的碰撞。加上 `acting` 時使用調整版的節奏與重心，成片會存為 performance.mp4。加上 `acting save` 可取得 Performance.blend。
