# 乾杯クエスト｜36 鏡 GPT Image 試色

[36 張 GPT Image 原圖](frames/) · [觀看成片與下載雙語字幕](mv/) · [剪輯程式](mv/src/)

[灰模總覽](../../blender/full/board.jpg) · [逐鏡提示與取樣格](prompts.json) · [可編輯場景](../../blender/full/shots/)

![依 v2 剪輯順序排列的 36 張生成圖](board.jpg)

## 這版灰模能控制什麼

**建議先保留目前的模型精度。** 19 的座次、20 的背影順序和 30a 的走向都保留下來。最值得補的是手掌和道具的相對位置。11 的杯子在畫面中央重疊，28a 取碰杯前的姿勢，並明確要求一人一杯且杯子之間留空，五個握把就比較好辨認。兩次的取樣、提示和參考圖都有差異，無法單獨歸因給灰模。

每鏡取一格 640 × 360 的 Blender 渲染圖，分別用 GPT Image 生成 1672 × 941 的靜態分鏡。逐鏡描述補上人物、動作與道具。先做 28d 合照供後續人物造型參考，同場戲另參考店面、辦公室或前一張生成圖。03、04、15 再用 GPT Image 各修一次。這次只檢查代表格，跨幀動作、人物穩定度和對拍仍需另測。

## 逐鏡記錄

格號從各 Blender 檔案內的第 1 格起算。提示檔中的 references 是灰模以外的參考圖，數字代表鏡號，guide 是[既有場景比較圖](../3d_vs_v2.jpg)。合照 28d 的 description 記錄了拍攝安排。[原圖目錄](frames/) 保存成片使用的 36 張 PNG，03、04、15 使用修正版。

| 鏡號 | 取樣格 | 畫面 | 觀察 |
|---|---:|---|---|
| [01](frames/01.png) · [灰模](../../blender/full/shots/01.blend) | 119 | 黃昏橫丁 | 右側店門與紅燈籠保留，街道延伸到畫面左側。 |
| [02](frames/02.png) · [灰模](../../blender/full/shots/02.blend) | 75 | 推開暖簾 | 右手掀簾的方向正確，人物和門框的比例略有調整。 |
| [03](frames/03.png) · [灰模](../../blender/full/shots/03.blend) | 34 | 預留的座位 | 修正版。補回小菜，空椅移到兩位男同事中間。 |
| [04](frames/04.png) · [灰模](../../blender/full/shots/04.blend) | 58 | 關機後的夜景 | 修正版。已去除肩頭多出的手指，右手仍從螢幕前移到身後。 |
| [05](frames/05.png) · [灰模](../../blender/full/shots/05.blend) | 79 | 生啤入杯 | 出酒口、酒柱和杯口對齊，杯把不明顯。 |
| [06](frames/06.png) · [灰模](../../blender/full/shots/06.blend) | 16 | 文件堆裡的新人 | 文件堆遮到鼻子，眼神仍然清楚。 |
| [07](frames/07.png) · [灰模](../../blender/full/shots/07.blend) | 59 | 任務卡 | 黃卡連接主角和提燈精靈，兩側的手都看得見。 |
| [08](frames/08.png) · [灰模](../../blender/full/shots/08.blend) | 109 | 深夜的空杯 | 時鐘與空杯清楚，時間流逝仍要靠前後幀表達。 |
| [09](frames/09.png) · [灰模](../../blender/full/shots/09.blend) | 79 | 團扇點菜 | 團扇和老闆在同一側，六人的位置容易辨認。 |
| [10](frames/10.png) · [灰模](../../blender/full/shots/10.blend) | 106 | 生日驚喜 | 擺手與燭火沒有重疊，這張也用於 26、27 的蛋糕參考。 |
| [11](frames/11.png) · [灰模](../../blender/full/shots/11.blend) | 62 | 五人碰杯 | 座位正確，杯子碰在一起時難以分清前排兩人的握把。 |
| [12](frames/12.png) · [灰模](../../blender/full/shots/12.blend) | 110 | 再來一杯 | 食指輪廓清楚，可與 28b 看錶的姿勢對照。 |
| [13](frames/13.png) · [灰模](../../blender/full/shots/13.blend) | 73 | 喝一口 | 杯緣貼嘴，手指沒有遮住眼鏡。 |
| [14](frames/14.png) · [灰模](../../blender/full/shots/14.blend) | 54 | 雪落橫丁 | 街道收在中央，兩側燈光和初雪都能辨認。 |
| [15](frames/15.png) · [灰模](../../blender/full/shots/15.blend) | 84 | 健檢報告 | 修正版。醫生改戴圓框眼鏡，避免與年輕同事撞臉。 |
| [16](frames/16.png) · [灰模](../../blender/full/shots/16.blend) | 36 | 早班電車 | 扶吊環和推眼鏡的左右手清楚分開。 |
| [17](frames/17.png) · [灰模](../../blender/full/shots/17.blend) | 15 | 摘下識別證 | 三人位置正確，主角手上的識別證可辨。 |
| [18](frames/18.png) · [灰模](../../blender/full/shots/18.blend) | 41 | 窗邊手沖 | 右側文件堆保留，前景虛焦讓視線回到壺嘴。 |
| [19](frames/19.png) · [灰模](../../blender/full/shots/19.blend) | 19 | 長桌會議 | 五人座次、左前空椅、筆電和提燈精靈都保留。 |
| [20](frames/20.png) · [灰模](../../blender/full/shots/20.blend) | 5 | 便利貼牆 | 五人背影依序排列，便利貼的行列與灰模不同。 |
| [21](frames/21.png) · [灰模](../../blender/full/shots/21.blend) | 110 | 跳起來乾杯 | 五杯分開可數，人物跳躍的幅度加大。 |
| [22](frames/22.png) · [灰模](../../blender/full/shots/22.blend) | 54 | 末班車 | 跑步方向、車門縫和公事包清楚，採用回憶色調。 |
| [23](frames/23.png) · [灰模](../../blender/full/shots/23.blend) | 74 | 年輕時的河堤 | 河堤和遠處燈火清楚，可與 30b 的雪夜對看。 |
| [24](frames/24.png) · [灰模](../../blender/full/shots/24.blend) | 78 | 第一根白髮 | 白髮被拉到臉側，手指和髮絲容易辨認。 |
| [25](frames/25.png) · [灰模](../../blender/full/shots/25.blend) | 56 | 金繼酒杯 | 杯口接住酒柱，杯身金繼的分岔走向接近灰模。 |
| [26](frames/26.png) · [灰模](../../blender/full/shots/26.blend) | 48 | 閉眼許願 | 閉眼合掌和燃燒的蠟燭清楚，延續第 10 鏡的座位。 |
| [27](frames/27.png) · [灰模](../../blender/full/shots/27.blend) | 33 | 熄燭後的掌聲 | 燭火已熄，白煙與前景鼓掌的人物補足這一拍。 |
| [28a](frames/28a.png) · [灰模](../../blender/full/shots/28a.blend) | 28 | 碰杯前一刻 | 五只杯子各有間距，握把比第 11 鏡清楚。 |
| [28b](frames/28b.png) · [灰模](../../blender/full/shots/28b.blend) | 41 | 看錶 | 看錶的視線成立，手腕比灰模更靠畫面右側。 |
| [28c](frames/28c.png) · [灰模](../../blender/full/shots/28c.blend) | 94 | 望向窗外 | 轉頭朝窗外，左側同事露出的範圍增加。 |
| [28d](frames/28d.png) · [灰模](../../blender/full/shots/28d.blend) | 107 | 六人合照 | 六人六杯順序清晰，畫面比灰模更緊。 |
| [29a](frames/29a.png) · [灰模](../../blender/full/shots/29a.blend) | 138 | 結帳 | 帳單長至地面，指向自己的手勢清楚。 |
| [29b](frames/29b.png) · [灰模](../../blender/full/shots/29b.blend) | 30 | 雪夜店門 | 右側暖簾保留，街道消失點比灰模偏左。 |
| [30a](frames/30a.png) · [灰模](../../blender/full/shots/30a.blend) | 51 | 走出居酒屋 | 五人方向與順序保留，前景人物的腳被裁到。 |
| [30b](frames/30b.png) · [灰模](../../blender/full/shots/30b.blend) | 75 | 一個人的歸途 | 紅圍巾與背影突出，河岸延伸方向正確。 |
| [30c](frames/30c.png) · [灰模](../../blender/full/shots/30c.blend) | 79 | 最後的橫丁 | 回到空街，保留中央透視，遠端樓房退到更深處。 |
