# 乾杯クエスト｜從一隻手到六位角色的 3D 動畫製作指南

**從第一個抬手動作看起**　[掀暖簾接五人招手試拍 · 9.92 秒](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-welcome.mp4) · [主角肩線](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-door.jpg) · [店內五處放大](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-welcome.jpg) · [辦公室擊掌初拍 · 4.96 秒](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-fives.mp4)

**中段跳起來乾杯**　[九秒雙語片段](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-raise.mp4) · [六人同格比較](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-six.jpg) · [雙手與落地](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-raise.jpg) · [肩膀、袖管、穿桌和步態的教訓](#這一輪學到的事) · [逐鏡檢查順序](#把修正帶回其他鏡頭)

**其他檢查位置**　[團扇旁的白邊](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-fan.jpg) · [生日蛋糕與拍手試拍](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-cake.mp4) · [月台跑步](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-sprint.mp4) · [放大看腳跟和腳尖](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-sprint.jpg) · [雪夜步行 · 5.80 秒](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-snowwalk.mp4) · [踩雪時的四處對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-snowwalk.jpg)

以下第 28d 鏡的全曲是這次比對的前一版。上方片段分開驗收，完整替換範圍以全曲逐格比對為準。

[**片尾居酒屋舉杯 · 5.84 秒**](kanpai/blender/anime/casting/quest/motionlab/kanpai-lift-28d-lyrics.mp4) · [六人逐一比較 · 18.24 秒](kanpai/blender/anime/casting/quest/motionlab/kanpai-lift-focus.mp4) · [**下載雙語全曲 · 3 分 17.60 秒 · 64.6 MB**](kanpai/blender/anime/casting/quest/motionlab/kanpai-lift-mv.mp4)

**看男主角舉杯的右肩。** 這次讓鎖骨和肩胛先帶動袖山，再用手腕的位置求出手肘。三套西裝、蓬袖、針織衫和店長的工作服都調整了袖根與腋下。逐人慢放左邊是原版，右邊是新版，可以直接比較手臂抬高時的肩線。

[無字幕片段](kanpai/blender/anime/casting/quest/motionlab/kanpai-lift-28d.mp4) · [上下對照 · 11.68 秒](kanpai/blender/anime/casting/quest/motionlab/kanpai-lift-pair.mp4) · [六人肩線圖](kanpai/blender/anime/casting/quest/motionlab/kanpai-lift-studio.jpg) · [做法與量測](kanpai/blender/anime/casting/quest/motionlab/README.md#讓肩胛帶動袖根) · [全曲核對](kanpai/blender/anime/casting/quest/motionlab/kanpai-lift-mv.json)

只重拍 **02:50.84 至 02:56.68** 的第 28d 鏡。四核心 CPU 跑 Cycles 原生 1280 × 720、25 fps、146 格。全曲保留兩段走路、原音軌、36 章和日文與正體中文燒字。[固定鞋子看屈膝](kanpai/blender/anime/casting/quest/motionlab/kanpai-load-study.mp4)是獨立側拍，沒有剪進全曲。

[![居酒屋的三組碰杯近景與六人同框](kanpai/blender/anime/casting/quest/motionlab/kanpai-lift-28d.jpg)](kanpai/blender/anime/casting/quest/motionlab/kanpai-lift-28d-lyrics.mp4)

**上一版全曲和兩段走路**

[**修肩前的雙語全曲 · 3 分 17.60 秒 · 64.5 MB**](kanpai/blender/anime/casting/quest/motionlab/kanpai-stride-mv.mp4) · [兩個鏡位慢放對照 · 16.32 秒](kanpai/blender/anime/casting/quest/motionlab/kanpai-stride-compare.mp4) · [河堤提包 · 4.64 秒](kanpai/blender/anime/casting/quest/motionlab/kanpai-stride-river-lyrics.mp4) · [雪夜離店 · 2.88 秒](kanpai/blender/anime/casting/quest/motionlab/kanpai-stride-departure.mp4)

**河堤與離店兩段走路。** 02:02.04 看主角提包過河堤，鏡頭等他走完六步才推近。03:05.40 看五個人走出居酒屋，留意馬尾女生和主角交錯的腳步。全曲保留原音軌、36 章、日文與正體中文燒字，以及 02:50.84 的六人碰杯。

[![河堤提包第 31 格和雪夜離店第 36 格](kanpai/blender/anime/casting/quest/motionlab/kanpai-stride.jpg)](kanpai/blender/anime/casting/quest/motionlab/kanpai-stride-mv.mp4)

[河堤的六次換腳](#從試演回到河堤正片) · [五人離店](#雪夜離店的五個人) · [查肩線](#舉杯時鼓起的是肩膀還是袖子) · [重做與驗證](kanpai/blender/anime/casting/quest/motionlab/README.md#河堤和雪夜的雙語正片)

| 想做什麼 | 從哪裡開始 |
| --- | --- |
| 避免一個鏡頭修好了，其他鏡頭還用舊動作 | [先查骨架和衣服](#先查哪一層出了錯) · [六人逐一驗收](#六個人分開驗收) · [逐鏡檢查](#把修正帶回其他鏡頭) |
| 交片前快速檢查 | [開場、桌邊、落腳和交付影片](#每次改完一個動作必查的四件事) · [逐一看六個人](#六個人分開驗收) · [步態與剪接](#從落腳看到最後一格) |
| 第一次替角色裝骨架 | [左手與 IK](#左手練習) · [從肩膀到手指](#真人抬手練習) · [換成自己的模型](#換成自己的模型) |
| 用三視圖做自己的角色 | [Humanoit 建模與匯出](#用-humanoit-做自己的角色) · [接觸與穿模](#用-conceptual-smooth-rigging-檢查接觸) |
| 讓走路換腳更自然 | [看落腳後的膝蓋](#鞋底踩穩了走起來為什麼還像機器人) · [Gait Motion 的五種測法](#gait-motion-對走路有幫助嗎) · [河堤](#從試演回到河堤正片) · [離店](#雪夜離店的五個人) |
| 查抬手時的肩膀 | [新版肩胛與袖根](#讓袖山跟著肩胛轉動) · [拆解居酒屋的四層變形](#舉杯時鼓起的是肩膀還是袖子) · [六人肩線對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-shoulder-six.jpg) |
| 修握杯和手腕 | [轉動手掌看指節](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-review.zip) · [手掌與前臂受力](#從舉杯的重量修手指和前臂) · [檢查頂點對應](#換場景後手真的離開杯把了嗎) |
| 學拍雙人戲 | [先定站位](#從排排站到同桌碰杯) · [再讓兩人對看](#讓六個人先看彼此再看杯緣) · [長時間算圖中斷後繼續](#長時間-cpu-算圖怎麼接著做) |
| 找可重用的工具 | [動捕與控制器](#接上真人動捕) · [工具適用範圍](#哪些工具值得用) · [商用授權](#商用時要分開核對的授權) |

<details>
<summary>展開先前版本的影片、動作試驗與重拍紀錄</summary>

**修肩前的居酒屋眼神和笑容**

[**看六人的新版眼神和笑容 · 5.84 秒**](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-exchange-lyrics.mp4) · [上一版全曲 · 56.5 MB](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-mv-exchange.mp4) · [無字幕片段](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-exchange.mp4) · [本輪前後對照 · 11.68 秒](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-retake.mp4) · [設定稿與兩版表演對照 · 12.16 秒](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-gaze.mp4)

[怎麼檢查眼球和眼皮](#讓六個人先看彼此再看杯緣) · [鏡頭、檢查與 CPU 重拍方法](kanpai/blender/anime/casting/quest/motionlab/README.md#六人的眼神和笑容)

這一版重拍的是居酒屋第 28d 鏡，從 02:50.84 到 02:56.68。全曲保留原音軌、36 章和日文、正體中文字幕。想比較兩版的角色表演，先看短髮女生笑完睜眼的那一刻，再看馬尾女生舉杯時眼神跟著杯緣移動的方向。

**圍桌初版與站位對照**

[**六人圍桌碰杯 · 5.84 秒**](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-table-lyrics.mp4) · [圍桌版全曲 · 56.5 MB](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-mv-table.mp4) · [無字幕](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-table.mp4) · [原站位與圍桌版半速對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-staging.mp4) · [三組近景與全景](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-table.jpg)

[怎麼從排排站改成圍桌碰杯](#從排排站到同桌碰杯) · [站位、眼神與碰撞檢查](kanpai/blender/anime/casting/quest/motionlab/README.md#六人圍桌碰杯)

**同一段的其他鏡位與角色對照**

[**居酒屋近景剪輯 · 5.84 秒**](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-closecut-lyrics.mp4) · [全曲 · 55.5 MB](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-mv-closecut.mp4) · [近景無字幕](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-closecut.mp4) · [六人表演 · 10.8 秒](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-portraits.mp4) · [逐人半速看](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-portraits-half.mp4) · [設定稿與 3D 表演](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-design.mp4) · [六人臉部對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-cast.jpg)

[同場版](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-720p.mp4) · [同場版雙語歌詞](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-lyrics.mp4) · [同場全曲](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-mv.mp4) · [同場高碼率全曲 · 179.8 MB](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-mv-hq.mp4) · [前後對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-compare.mp4) · [同格雙角度](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-angles.jpg) · [握杯加力特寫](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-pressure.jpg) · [轉動手掌看指節](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-review.zip)

[**從一個笑容看出舉杯的重量**](#從一個笑容看出舉杯的重量) · [看數據和 CPU 重拍方法](kanpai/blender/anime/casting/quest/motionlab/README.md#六人舉杯的眼神和手勢)

**前一輪的手掌受力試驗**

[**六人握杯原速 · 5.84 秒**](kanpai/blender/anime/casting/quest/motionlab/kanpai-grip-720p.mp4) · [日文與正體中文字幕](kanpai/blender/anime/casting/quest/motionlab/kanpai-grip-lyrics.mp4) · [握杯版全曲 · 56.3 MB](kanpai/blender/anime/casting/quest/motionlab/kanpai-grip-mv.mp4) · [高碼率全曲 · 179.8 MB](kanpai/blender/anime/casting/quest/motionlab/kanpai-grip-mv-hq.mp4)

[**六人手部前後對照**](kanpai/blender/anime/casting/quest/motionlab/kanpai-grip-compare.mp4) · [半速看肌肉與指腹](kanpai/blender/anime/casting/quest/motionlab/kanpai-grip-study.mp4) · [原速側拍](kanpai/blender/anime/casting/quest/motionlab/kanpai-grip-hands.mp4) · [半速慢放](kanpai/blender/anime/casting/quest/motionlab/kanpai-grip-hands-half.mp4) · [手背與虎口](kanpai/blender/anime/casting/quest/motionlab/kanpai-grip-palms.jpg) · [旋轉手掌與同格檢視](kanpai/blender/anime/casting/quest/motionlab/kanpai-grip-review.zip)

[**握杯的受力與肌肉變形**](#從舉杯的重量修手指和前臂) · [六人數值與 CPU 重建方式](kanpai/blender/anime/casting/quest/motionlab/README.md#六人握杯的受力與肌肉變形)

[**居酒屋握杯時的手腕**](#居酒屋握杯時的手腕) · [前一版居酒屋全曲](kanpai/blender/anime/casting/quest/motionlab/kanpai-izakaya-mv.mp4) · [5.84 秒舉杯](kanpai/blender/anime/casting/quest/motionlab/kanpai-izakaya-lyrics.mp4) · [六人手部特寫](kanpai/blender/anime/casting/quest/motionlab/kanpai-izakaya-hands.mp4) · [動作前後並排](kanpai/blender/anime/casting/quest/motionlab/kanpai-izakaya-compare.mp4) · [離線逐格檢視器 ZIP](kanpai/blender/anime/casting/quest/motionlab/kanpai-izakaya-review.zip) · [手腕前後對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-izakaya-wrist.jpg) · [CPU 重建](kanpai/blender/anime/casting/quest/motionlab/README.md#居酒屋的六人握杯)

[**六人舉杯與臉型校正**](#六人舉杯與臉型校正) · [9.12 秒動作試片](kanpai/blender/anime/casting/quest/motionlab/kanpai-toast.mp4) · [舉杯前後對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-toast-compare.jpg) · [居酒屋全景與三組雙人鏡](kanpai/blender/anime/casting/quest/motionlab/kanpai-toast-location.jpg) · [六人設定與棚拍](kanpai/blender/anime/casting/quest/motionlab/kanpai-character-cast.jpg) · [離線骨架](kanpai/blender/anime/casting/quest/motionlab/kanpai-toast-rig.html)

[**側面髮量與笑眼**](#側面髮量與笑眼) · [看 9.12 秒試片](kanpai/blender/anime/casting/quest/motionlab/kanpai-refined-closeups.mp4) · [對照設計與演出](kanpai/blender/anime/casting/quest/motionlab/kanpai-refined-design.mp4) · [上一輪的臉型修正](#六人臉型修正) · [表情控制](#六人表情近景)

[**三鏡更新版全曲，日文與正體中文燒字**](kanpai/blender/anime/casting/quest/motionlab/kanpai-performance-mv.mp4) · [試看片段，19.12 秒](kanpai/blender/anime/casting/quest/motionlab/kanpai-performance-cut.mp4) · [原版和試拍同步對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-performance-sync.mp4)

[![第 23 鏡河岸、第 27 鏡生日和第 30a 鏡離店](kanpai/blender/anime/casting/quest/motionlab/kanpai-performance.jpg)](kanpai/blender/anime/casting/quest/motionlab/kanpai-performance-cut.mp4)

**三鏡更新版重拍了 478 格。** 在全曲 2:02.04 看提包與收步，2:25.28 看壽星與同事拍手，3:05.40 看五人走進雪夜。想分辨動作、衣服和取景各改了什麼，先看[試拍與驗證紀錄](kanpai/blender/anime/casting/quest/motionlab/README.md#三鏡更新版)。臉部回推是另外的量測，片中保留演員原來的臉型。

</details>

**從 Stitch 到 Casting，最大的改變是讓每個人的體型、關節、手的接觸位置和衣服，都從同一份角色尺寸開始。** 前版已經有真人動捕、IK 和兩層衣服。把同一把杯子放在同一張桌上，短臂和長臂角色要各自決定肩膀往前多少、肘往哪裡彎、杯把離掌心多遠。等比例縮小人物很容易讓手碰不到杯子。

**Casting 的第二輪修改集中在笑起來的臉。** 圓潤感主要來自臉頰往前、往上托住下眼瞼，下顎仍往下巴收。讓視線先移動，頭再轉，兩側的嘴角也稍微錯開。看[同一個角度、同一組燈的三欄對照](kanpai/blender/anime/casting/smiles.jpg)，左邊是設定，中間是前版，右邊是改完的模型。

**Quest 把同一批演員帶進全曲。** [從四鏡接成全曲](#從四鏡接成全曲)說明換鏡後如何繼續使用角色和動作。想改善眼神、衣服側面、髮束或空手手勢，可直接看[四套開源工具怎麼接進角色](#四套開源工具怎麼接進角色)，裡面有試拍數據和[商用授權範圍](#商用與散布時要留什麼)。

想修肩膀、拍手或走路，先看[哪些工具值得用](#哪些工具值得用)。想調笑眼，先看[單開 Humanoit 的差別](#怎麼分辨是哪一項起作用)，再看[GNM 能不能從成品讀出眨眼](#動畫裡的眨眼能讀回來嗎)。[日文與正體中文燒字全曲](kanpai/blender/anime/casting/quest/kanpai-quest-3d-lyrics.mp4)保留原版動作，適合拿來對照實驗鏡頭。

第一次做，先從[左手練習](#左手練習)試兩套骨架。想知道為什麼手腕明明到位、手肘還是怪，先看[真人抬手練習](#真人抬手練習)的第 25 格。已有角色的人可以直接看[如何換模型](#換成自己的模型)和[如何接動捕](#接上真人動捕)。

## 這一輪學到的事

**依畫面找修法**　[肩頭凹陷、袖管像空的、衣服穿桌](#先查哪一層出了錯) · [上臂多了一個彎](#拍手時上臂多了一個彎) · [手被蛋糕擋住](#蛋糕兩旁的袖口與手指) · [白板前的擊掌和握拳](#擊掌轉身和手邊的道具) · [六人逐一看肩肘](#六個人分開驗收) · [走路像機器人](#從落腳看到最後一格)

**重做一鏡時**　[先查四件事](#每次改完一個動作必查的四件事) · [找出同類鏡頭](#把修正帶回其他鏡頭) · [從交付的影片驗收](#從交付影片確認修正有沒有剪進去)

**用最後一次碰杯驗收整支 MV，會漏掉手抬得最高、衣服最容易穿過去的幾秒。** [上一版全曲](kanpai/blender/anime/casting/quest/motionlab/kanpai-lift-mv.mp4)有 36 章、4,940 格，[上次的剪接紀錄](kanpai/blender/anime/casting/quest/motionlab/kanpai-lift-mv.json)只換了第 28d 鏡的 146 格。開場掀暖簾、中段舉杯跳起來、坐下後前傾都還是原來的畫面。即使六人都在第 28d 鏡出場，這也只驗證了一次碰杯。

[![六人同一時刻的新舊對照，左舊右新](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-six.jpg)](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-six.jpg)

**先看右上角的後輩，再看右邊中間的短髮女生。** 淺色西裝舊版的肩頭折成凹口，粉色蓬袖舊版的肘部朝鏡頭擠成一團。兩件衣服用不同的裁片。改手臂抬起的方向、讓肩胛帶動鎖骨和袖根，再讓外布跟內襯一起變形，兩處的輪廓才接得起來。第 21 鏡也調高了廣角機位，看片時要把透視變化一起算進去。可用第 98 至 142 格機位不變的男主角近景複查肩線。

**再回頭看誰先抬手。** [主角進店三格對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-door.jpg)從 00:14.12 開始。第 111 格是手臂剛抬起時的袖根凹洞，第 126 格是指尖接近暖簾時的腋下鼓包，第 137 格是通過門口時還在彎曲的手肘。只核對抬得最高的姿勢，會漏掉進出這個姿勢時的變形。

### 每次改完一個動作必查的四件事

**交片前按人名對帳。** 用[試衣表](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-fittings.json)列出哪一鏡有誰，再核對[全曲的檢查方式](kanpai/blender/anime/casting/quest/motionlab/sweep.md#逐人核對完再剪全曲)。漏掉一位配角、一隻鞋、一段試衣或一個實際鏡位，就先找出缺哪一筆。通過這些檢查之後再看正常速度的動作，留意手到位前的預備、碰杯和放回桌邊的重量。

先列出所有出現同類動作的鏡頭，再決定哪些需要重拍。**骨架驗過、衣服驗過、已經剪回全曲要分開記。** [骨架紀錄](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-rig.json)涵蓋 29 鏡、83 次角色演出。另有 4 鏡外景及 3 鏡已有獨立修正版。如何判定這次換了哪些畫面，見[剪接程式](kanpai/blender/anime/casting/quest/motionlab/sweep_edit.py)產生的全曲 JSON 裡的 `replaced` 和 `retakes`。

1. **開場就開始驗。** 第 02 鏡盯第 125、126、129、137 格。掀暖簾同時跨門檻，要一起查右肩、肘窩、襪口和落腳。再看第 03 鏡招手、第 09 鏡舉團扇、第 12 鏡指向上方和[第 16 鏡抓吊環](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-train.jpg)。第 16 鏡把抓握位置固定後，左臂相對胸廓的最高角度從 136.44° 降到 123.53°。肩線從脖子一路連到袖管，手仍然抓住吊環。不同角度會露出不同的接縫。
2. **桌邊重看道具進出。** 第 10 鏡店長前 61 格入鏡，托盤有 45 格受力。先檢查手指與盤緣，放手後再看前輩外套與桌板。第 11、28a 鏡先鎖碰杯位置，再讓腰背前傾。第 19、20、21 鏡逐人看舉手、擊掌、起跳和回落。
3. **照正片時間驗腳底。** 第 30b 鏡用 150 個動作格播出 145 格，整數姿勢過關後仍可能在兩格間打滑。這輪用實際鞋底網格比了 8 鏡、2,517 個角色影格。每格最大水平滑移，進店從 58.335 降到 0.836 毫米，轉身從 38.067 降到 0.050 毫米，雪夜收步從 10.712 降到 0.330 毫米。進店舊值包含鞋底陷入門檻時的位移。跑步保留 22 格騰空，跳杯後排三人分別有 26、21、15 格騰空，前排兩人只移重心。[八鏡數據與定義](kanpai/blender/anime/casting/quest/motionlab/sweep.md#實測過哪些動作) · [鞋底原始紀錄](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-feet.json)
4. **最後驗交付的 MP4。** 逐章核對起訖格號和來源。重拍段逐格比新版，沿用段逐格比前版。核對全曲 4,940 格、36 章、原 AAC、日文與正體中文歌詞。對照短片另驗左、右欄的來源格號和片尾時長，排除全曲章節軌，固定輸出 25 fps。[重做與量測命令](kanpai/blender/anime/casting/quest/motionlab/sweep.md#在本機重做) · [對照片程式](kanpai/blender/anime/casting/quest/motionlab/sweep_compare.py) · [用指定鏡號防止漏剪](kanpai/blender/anime/casting/quest/motionlab/sweep.md#防止剪回舊鏡頭)

### 修完主角，還要回頭查誰

[**店裡五人轉身招手 · 第 03 鏡重拍 · 4.08 秒**](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-greet.mp4)

**手舉起來前，先看手原本放在哪裡。** 第 03 鏡 00:15.56，前排的頭髮擋住了後輩右手。看正面會以為他順利舉手，從側面才看到杯子穿進白袖口。沿原來的揮手路徑檢查，從第 1 格到第 20 格都碰到杯子，放下時第 102 格又碰一次。保留揮手，挪動後排那只杯子並轉開杯把。另一隻手也要有動機，等鏡頭靠近那杯預留的酒，左手再攤開招呼新來的人。[五格側拍](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-greet.jpg) · [四位客人的逐格檢查](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-greeters.json) · [怎麼從旁邊看](kanpai/blender/anime/casting/quest/motionlab/sweep.md#從前排頭髮後面看舉手)

**讓兩個人用不同的方式轉身。** 短髮女生先把左手放到裙旁，再抬右手。馬尾女生先翻右掌，頭轉過來，手才跟著放低。把兩人各自的手腕綁在同一個大腿偏移量上，鏡頭一轉就會看到兩隻手懸在半空。要量的是指腹和正在變形的裙子、長褲之間的距離，並回看附近幾格有沒有突然彈起來。

**手腕放好了，再看每根手指。** 把手放回腿上時，五指一起攤平，看起來就像在按一塊板。第 03 鏡保留手腕的路徑，讓小指先收，無名指、中指、食指分別晚一點，拇指跟著手掌轉。先用側拍看指尖與裙褲之間的陰影，再從手心往上查。這次在兩位女生的袖子裡，都找到肘窩皮膚折進自己的地方。把平滑變形限制在肘彎，保留兩端的肩膀和手腕，最後連同裡布一起檢查。

**外觀沒露餡，也要驗裡布。** 第 03 鏡後輩伸左手招呼人時，外袖和上臂還有空間，裡布卻穿進皮膚。增加細分之後，截面先過關，整件裡布卻碰到外袖。改用上臂到外袖內面的實際距離限制裡布厚度，再逐格檢查皮膚、裡布、外袖三組表面。布料變形時也要重讀每格的三角形。第一格的網格一直套到底，會把後面幾格的摺線接錯。

**碰撞面要對到手摸得到的那層木板。** 桌板上緣是 720 mm，十條木板的表面原先在 721 mm。手指離碰撞面 0.7 mm，仍可能進入木頭 0.3 mm。先量拍攝場景，再用同一個高度擺放杯墊、杯子並試手指。最後重查桌下的袖口和褲子，桌面高度對了，桌底也要留在原處。

**一個人演完了，旁邊的人還在演。** 第 09 鏡先看團扇，再把視線移到右邊前輩的兩隻手。之前我追著主角的袖根和後輩的拍手看，漏了前輩兩手一直浮在桌面上。同一個待機動作還用在第 12、13、28b、28c 鏡。現在每次開鏡前，先在分鏡表為每隻手寫一句動詞，像「中指靠桌，食指在動」或「轉掌回應同事」。說不出在做什麼，就把那隻手列入試拍。

#### 相鄰的手臂和座位

**兩個人各自試衣過關，還可能撞在一起。** 第 28b 鏡第一輪試拍，前輩右臂在第 1 格碰到主角左袖。第 12 格換成後輩的左袖碰到主角右袖。兩隻手的腕角都已經改善，袖子依然相交。後來先拉開座位，保留桌上兩根手指的位置，再繞著肩到腕的軸線收肘。手臂要用同一個場景、同一個時間點的外布和裡布互比。只看各自的骨架或正面合照，都可能漏判。

**讓同一格的左右手各有一筆。** 第 10 鏡調整座位前，主角的右臂和後輩左臂相交 25 格，左臂和前輩右臂相交 103 格。當中有 12 格兩邊同時出問題，所以要重看的只有 116 格，但每一邊都要修。先在 00:48.16 看前輩，再到 00:48.48 看後輩。兩個人離鏡頭的距離不同，檢查時左右都以角色自己為準。

**擊掌前，先看沒擊掌的手。** 第 20 鏡 01:45.88，馬尾女生沿白板轉身。兩人的擊掌原本已經對準，但她的右袖會掃過前輩的左臂。實際查到的 26 格全發生在擊掌之前。先讓前輩繞肩到腕的連線收肘，手指離開白板後才帶著前臂一起轉。驗收時倒回第 1 格，再播放到第 105、106 格確認另一隻手仍碰得到。只剪高潮附近的兩秒，開頭 13 格的問題會整段漏掉。

**換座位，檢查位置也要跟著換。** 第 10 鏡 00:54.20，主角放下右手，後輩同時拍手。兩人各自的手腕角度正常，還是會擠到同一個地方。先保留端蛋糕的路徑和鼓掌節奏，讓兩邊的人坐開一點。切到三人全景時，把鏡頭拉開，再找到前輩左腋下的接縫重測。要同時看得到衣身、縫線和袖子，才能拿這一塊判斷襯衫有沒有露出來。如果取樣區移到空背景，即使整條縫都破了，檢查也會回報零個白點。[相鄰手臂的檢查方法](kanpai/blender/anime/casting/quest/motionlab/sweep.md#擊掌前誰要先讓手)

**手肘讓開了，也要看手指碰到什麼。** 第 20 鏡把前輩的左手移開後，馬尾女生能順利轉身。但把五個人的兩隻手連同袖子、內襯和手錶放回白板前，前輩的右手仍有 6 格穿過板面。五人合計有 57 格碰穿便條紙或上面的筆畫。這次把白板往後移 2 公分，讓每欄的紙從下往上依次鬆開，紙角翻起時避開手指和筆槽。驗收時要把**角色對角色、角色對道具、道具對道具**分開記錄。這三項過關，還得從正片鏡位看手肘是否疊在一起。[逐格紀錄](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-notices.json) · [重做白板檢查](kanpai/blender/anime/casting/quest/motionlab/sweep.md#手離開白板到兩人擊掌)

#### 蛋糕兩旁的袖口與手指

**袖口伸出一根尖角時，先換個角度看五指。** 00:48.16 蛋糕入鏡，兩旁的客人還沒開始拍手。手腕有接上，五指也都在，從盤子上方看卻疊成一條線。先鎖住靠近蛋糕那隻手的肘、腕和第一次拍掌，讓前臂分擔轉動，四指分開彎曲，拇指留在掌側。後輩左手的五個指尖在畫面上從 24 像素展開到 116 像素，前輩右手從 29 增至 135 像素。數字取前 18 格的中位數，最後還要看有景深的成片。

**切回全景，再試一次兩隻袖子。** 第 10 鏡端盤時看得到前輩的右手，切到三人全景才看清腕邊的黑縫。收窄兩袖之後，戴錶的左手離開桌沿時又把襯衫擠進外套。讓手肘沿弧線抬起，前臂和手一起走，第一次拍掌前回到原動作。主角揮手時也讓小指稍晚彎起，保留手腕原來的路徑。試衣要從端盤一路看到最後一次拍手，連同換鏡後露出的那側袖口一起看。[三人六袖的 218 格檢查](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-platter.json) · [重做手勢和袖口檢查](kanpai/blender/anime/casting/quest/motionlab/sweep.md#蛋糕兩旁的手為什麼像尖角)

**手指消失時，先換鏡位，再決定要不要改動作。** 生日蛋糕送上桌時，主角的右手好像伸進草莓裡。看[同一格的正面和俯視](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-depth.jpg)。在 **00:50.28**，正面只露出右手小指的指尖。從正上方量，沿桌子前後方向，整隻右臂的皮膚跟盤子至少還隔著 15.3 毫米。若為了露出五根手指把手往旁邊移，反而可能碰到啤酒杯。先確認前景擋住了什麼，再檢查同一隻手怎麼進出遮擋區。[重做遮擋測試](kanpai/blender/anime/casting/quest/motionlab/sweep.md#蛋糕後面少了四根手指嗎)

#### 擊掌轉身和手邊的道具

**兩組擊掌都對準了，還有一雙手要看。** 第 20 鏡的主角站在兩組人中間，自己沒有擊掌。試拍時他轉身的 0.12 秒裡，左手連續三格穿過同事的馬尾。在全曲 **01:46.48** 停住，再前後各移一格。看左手拐回胸前時，指尖和頭髮之間能不能看見白板。下一拍換右手領著歡呼。先看四指怎麼收，再看拇指有沒有穿過食指。

**沒有穿模也可能看起來怪。** 試拍第二次時，指頭都避開了，放大看卻像是主角對同事比讚。把畫面退回全景，遮住其他人，只盯著手的外輪廓。保留右腕的路徑，讓前臂也參與翻掌，露出四個指節。小指先收、拇指最後貼近食指，左手晚一點跟上。再看一次全速的 **01:47.32**，確認一眼能認出握拳。

**手改了，跟著手動的東西也要重查。** 便條紙會避開附近的手。主角收手後有 6 格的紙張跟著移位，最多約 16 毫米，最早一格甚至發生在抬臂修正開始之前。這是因為決定翻起角度時會向前、向後各看兩格。重拍要從第一格查五個人的兩手、紙與白板，再看完兩側的擊掌。[這次逐格量到的結果](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-rally.json) · [怎麼重做這項檢查](kanpai/blender/anime/casting/quest/motionlab/sweep.md#轉身時手指和馬尾之間的空隙)

**動作和視線有先後。** [第 28b 鏡主角示意時間的對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-signal.jpg)先看中央的兩隻手，再看兩側。後輩在第 62 格翻左掌，前輩到第 86 格才用右手回應，中間相隔 0.96 秒。比較[兩次試拍](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-guests.jpg)時，把視線停在同一個人的另一隻手，再播一次。剪接切到手錶特寫時，角色的手仍要留在桌邊。

**先把交叉點換回角色綁定時的座標。** 第 28b 鏡前輩右手回應同事時，靠桌的左臂有 9 格頂到自己的外套。看正面會以為是手肘在擠衣服。把第 87 格相交的皮膚頂點標回綁定姿勢，位置集中在上臂內側。試著讓前臂多壓扁 6.8 或 10 毫米，仍然有同樣的 35 個頂點牽涉其中。最後保留手臂厚度，只調整[左袖的布面間距](kanpai/blender/anime/casting/quest/motionlab/sweep_inset.py)。追錯部位時，再擰手腕也消不掉那個鼓包。

**替空手找支點。** [第 26 鏡兩次試拍](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-rest.jpg)裡，注意手指下的影子。前輩第 21 格放下左手，後輩第 27 格才放下右手。檢查時記住第一格手指上的兩個頂點，沿著桌面追到手抬起。每格重新找離桌面最近的點，可能會把手掌滑動誤判成支撐穩定。

#### 在動作最高點的前後找問題

**先看落腳的前後兩格。** 載入全曲，在第 30b 鏡展開「看動作與腳步」，選「第 12 格　主角右腳落地」。先看前兩格的擺腿，再看這一格的腳跟，最後看後兩格的膝蓋和骨盆。這時右鞋跟距雪面 0.35 毫米，前掌仍高 32.23 毫米。直接壓平鞋底會抹掉腳跟接住重量的過程。[腳步與動作定位](kanpai/blender/anime/casting/quest/motionlab/sweep_marks.py)用了六個分鏡的 101 次接觸變化，定位時採用成片格號。鞋子出框時，改看上半身有沒有跟著換重心。

**換了反打，放大的範圍也要換。** [第 19 鏡兩人的動作](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-waves.jpg)做左右對照時，先把粉色上衣的手肘放在畫面中央。第 54 格切到馬尾女生，沿用上一個裁切會把揮到最外側的手掌切掉。現在對照的兩欄一起換取景，看片頁也會核對這個剪接點。檢查時從「定位動作細節」跳到第 46、68、97 格，分別看轉腕、拇指和回桌前的肘彎。

**先找抬手的格子，再看整段。** 載入全曲後，展開「逐人看抬臂與轉腕」。挑一個角色的左手或右手，依序查「上臂抬得最高」「前臂轉得最快」「手腕轉得最快」。先慢慢退回到起勢，放到手臂落下，最後按原速看一次。肩頭在頂點可能很順，往上走的途中卻突然折一下。跳起來乾杯時，每個人的最高點也不同。只看六人同一格，很容易漏掉另一隻空手和落地時的手肘。

[取樣程式](kanpai/blender/anime/casting/quest/motionlab/sweep_peaks.py)從 29 個重拍章節裡找出 83 人次，兩邊各有三個檢查項目，共 498 個定位點。有些項目落在同一格。角度出自骨架，鏡頭可能已經切走。例如第 03 鏡最後切到啤酒時，看得見前輩的手指，卻看不到肩膀。看不到的部位要回到較早的全景或補拍側面再查，不能算作通過。

**每一鏡先列出兩隻手各自在做什麼。** 第 21 鏡主角右手拿酒杯，左手停在胸前。放大第 124 格，最容易看到袖內暗縫的反而是左手。握杯的手用杯把做定位，空手要從掌根反查前臂、白襯衫、裡布、袖口和釦子。左袖和右袖各用一份[試衣資料](kanpai/blender/anime/casting/quest/motionlab/sweep_pair_cuffs.py)，同一個人在不同鏡頭也分開量。碰杯時能彎到的角度，換成拍手或指向自己時可能就不夠了。

#### 桌前打字和遞報告

**手指沒有相交，正面看卻還是黏成一片。** [第 15 鏡的六組診間對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-exam.jpg)中，主角聽見檢查結果時，先修手指間距，再把鏡頭放回正片的位置。原本掌心側對觀眾，手背遮掉幾根手指。保留手腕的落點和彎角，讓前臂跟著轉，把拇指和食指之間的空隙轉給觀眾看。側拍能查穿模，最後仍要回到觀眾看得到的構圖。

**鏡頭切到臉，收手的動作還沒結束。** 第 04 鏡第 46 格切成近景。原來右手從第 48 到 58 格、左手從第 57 到 66 格穿過桌板。單看正片找不到手掌是在哪一刻消失的。從[左右兩側及桌下重看](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-edge.jpg)，才發現光把手抬高，指尖還是會撞到桌緣。先把手腕收向身體，讓手指晚一點轉向下，再讓落點跟著轉椅轉。這段要一路看到雙手停住，才能看出手有沒有穿過褲管或坐墊。

**連鍵帽一起查。** 原來第 28 格左手指尖已經低於鍵盤底座的頂面。讓指尖壓下鍵帽，再把過深的兩次左腕動作分別托起約 0.8 和 4.7 毫米。重新檢查[這一鏡的 117 格](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-desk.json)，有 15 格按下按鍵。兩手連指甲對鍵盤與電腦、桌上文件和筆筒、轉椅、褲管共查了 936 次。鍵帽回彈由手指位置決定，沒有模擬鍵軸彈簧。

**口袋為什麼像一道黑色鋸齒？** 第 04 鏡收手時，把[側拍第 54、62 格](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-edge.jpg)放大看。原來每個點各自尋找最近的衣料，坐下時同一條邊會分別跟到不同處。應該先在站立的版型上找出整片口袋的位置，再隨前襟一起彎，連袋口嵌線與壓線一起帶動。下襬翻到腿上，裡布也要跟著轉。兩套西裝坐姿和醫師的白袍都做了[逐格檢查](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-pockets.json)。

**拿報告和指著報告是兩個動作。** 第 15 鏡醫師左手夾著紙，主角右手指出數值，隨後兩手都舉到臉旁。醫師的手指已在紙面兩側，主角的拇指卻還穿過中指。沿用結帳那一鏡較鬆的指向手勢，把拇指放到中指旁，保留兩隻手原來的腕骨位置。聽見結果時右手先張，左手晚約兩格，小指再晚一兩格放鬆。[逐格檢查](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-clinic.json)要連第 25 到 45 格只拍報告的插鏡一起算，才會看到完整的 27 格交疊。

**袖口合身，袖根還會露出內層。** 把第 15 鏡停在第一格。醫師右邊腋下那塊藍色和袖口的襯衫同色。分開標記襯衫、裡布和外套，才看出是襯衫前片從袖根穿了出來。兩側一起收進去，保留領口和門襟的寬度。重看時要連同下巴一起投影，否則還會把下巴後方本來就看不見的 10 個像素誤判成破洞。[十個姿勢的對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-yoke.json)和[整段袖根檢查](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-cuffs-15.json)分開存，前者說明為什麼改，後者檢查轉身後會不會又露出來。

**手離開桌面後，袖子也得離開。** 第 25 鏡倒酒，主角的右手在吧台上方，左手自然垂在吧台後。舊的[桌面碰撞範圍](kanpai/blender/anime/casting/quest/motionlab/sweep_table.py)延伸到桌緣後方 129 毫米，連距桌緣約 94 毫米的左腕附近也受影響。皮膚留在原處，布卻被推上去。單獨收窄左袖，試穿時仍有 40.6 毫米的空隙。把支撐範圍縮到 28 毫米，再依兩隻手各自的姿勢重裁，空隙才降到 8.0 毫米。這裡比較的是 27 個試穿姿勢中，襯衫開口到手臂的最大距離。

**站在攝影機旁再看一次。** 第 15 鏡醫師轉頭，鼻子和聽診器看起來連在一起。先讓[聽診器](kanpai/blender/anime/casting/quest/motionlab/sweep_scope.py)靠在肩上，軟管和聽筒分開跟著動。即使[管線和臉的表面](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-scope.json)已經分開，舊機位仍能把兩者投影到幾乎同一點。保留動作，移到肩側，分別量[鼻尖、藍管和白袍袖根](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-sight.json)。換機位還會看到原本朝後的接縫，要回到衣服上，把[兩片布的邊緣](kanpai/blender/anime/casting/quest/motionlab/sweep_seam.py)逐格接合。醫師入鏡的 67 格中，新機位把鼻尖到可見管線的最小投影間距從 5.94 拉開到 47.09 像素。第 81 格尤其清楚，從 7.62 增加到 48.64 像素。最後回到完整 116 格，查[接合處對右臂的三角面](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-seam.json)。最靠近的一個接縫頂點離手臂還有 3.75 毫米，沒有相交。

**先看這一鏡的角色穿了什麼。** 第 15 鏡前輩換上白袍演醫師。原本只把金錶藏起來，量袖長時仍會空出錶帶的位置。看第 30 格，拿報告的左手特別明顯。先停用配件對衣服的調整，再照手腕重裁。第 64 格換主角舉起雙手，用同一套方法查他的兩隻袖子。下次重用角色，應把配件的可見性、碰撞和衣服預留量一起核對。

#### 手掌與道具的接觸

**手腕沒跑掉，手指還是可能穿過東西。** 第 05 鏡店長拉酒栓。固定轉軸和握把角度，把同一隻手拿去比[新舊兩支拉桿](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-contact-05.json)。舊把手有 116 格跟手臂網格相交。把兩道黃銅環移出手指的活動範圍，重車中間的木柄，重查 116 格都沒再相交。下次先看零件尺寸能不能握，再決定手指要彎多少。做法和近景的檢查格收在[手掌和道具的四組試驗](kanpai/blender/anime/casting/quest/motionlab/sweep.md#手指跟著手腕走為什麼還會穿過道具)。

**整隻手只有一根指頭碰到，也可能通過距離檢查。** 倒酒時拇指靠近壺頸，中指和酒壺還有一條縫。只取五指中最小的距離會漏掉它。固定手腕，把中指末節繞最後一個關節轉，讓指腹跟拇指從兩側靠近壺頸，再[逐指重驗 116 格](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-contact-25.json)。這次中指最近距離的取樣上界從約 4.5 毫米降到 0.72 毫米以內。握杯查把手兩側，捏紙查正反兩面，換成托盤就要查所有承重的指腹。

**手下的東西也會再碰到別的東西。** 第 08 鏡店長擦吧檯。讓毛巾依照掌下的空間壓扁，手掌終於沒再穿過去，第四個杯子卻在第 36 格滑進毛巾的右前角。試著把四角都往內收，拇指下面又騰出一塊空隙。最後只折進碰到杯底的那一角。檢查手、布、木頭和滑動中的杯子時，把店長落手和收手都算進去。只看杯子排好以後的畫面會漏掉這一格。

#### 舉杯時的另一隻手

**兩個人同時舉杯，另一隻手會做一樣的動作嗎？** 跳杯的近景裡，主角和後輩的空手都像還抓著杯把。把兩隻手放到同一個視角看，四指張得幾乎一樣。現在主角把掌心轉開，後輩半握，前輩稍晚才伸食指。短髮女生放鬆指尖，馬尾女生回收時減少彎曲，店長用兩隻手分別回應。

先固定有杯把那側，再沿著沒拿杯子的前臂分配旋轉。用掌根、食指和小指的指根定出手掌平面，讓各節手指在自己的平面裡轉動。試做時後輩握得太緊，手部網格發生自交，改成半握才通過逐格檢查。主角光轉開左掌，左襯衫的裁片就要再調約 1.57 毫米。換完[手勢](kanpai/blender/anime/casting/quest/motionlab/sweep_gesture.py)記得重做試衣。這裡保留原來錄下的手指動作，再為每位角色加上不同的節奏。

**空手也要替手肘留出空間。** 前輩左手高舉杯子，右手收回胸前。第 21 鏡第 62 至 72 格，手肘最深彎到 133°，大臂那段的外套和裡布都擠進前臂。增加細分、再推一次布料，交疊還在。這次把右腕沿原本由肩膀指向手腕的方向送遠一些，按實際臂長重解兩節骨頭，讓手掌順著前臂轉。保留落地時的回彈，最深彎曲約 109°。這個限制只用在空手，拿杯、扶桌和拉袖的手要先保住接觸點。

**伸手的方向會決定該修哪裡。** 同一位前輩，收回來的右手讓手肘彎得太深，左手卻已經握住酒杯，不能再改腕點。試衣時，左肩前緣有 128 格擦進裡布。把裡布往外推，反而變成 153 格。把相交的三角面換算回沒動的手臂，才發現問題都集中在肩前方。讓皮膚在舉杯時局部讓出最多 6 毫米，在肘部以前就把影響降到零。重查 225 格後，這個位置沒有再相穿。這是依抬手幅度驅動的形狀修正，沒有模擬肌肉組織。

**截面有間隙，仍可能在兩圈以外露出皮膚。** 短髮女生落地時，粉色左袖的四圈截面離皮膚都還有空間。八個角度中卻有幾條視線能從第 171 至 173 格的上臂直接看出去。最遠的截面只量到上臂長度的 55%，破口在約 60% 的地方。下次試衣先量截面掌握鬆量，再查全部三角面的交集，最後用原機位和其他角度看相交處真的露出來了沒。

#### 跳起時的袖子和旁邊的人

**起跳和回落要分開測。** 同一件粉色蓬袖，回落時只在上臂外側擦過皮膚。起跳最高的幾格，袖摺卻會從兩側一起壓進去。把布面和人體相交的三角形標回綁定姿勢，才能分辨一片和兩片受力區。最後讓布料保留原有的蓬度，皮膚依姿勢讓出空間。左右手各量兩層，另外把短髮女生左上臂與蓬袖逐格查了 450 次，沒再量到這兩個位置相穿。

**袖子上多了一塊黑影，也要查鏡頭前面。** 第 27 鏡從第 41 格開始轉到桌子對面，馬尾女生右袖突然多了一個黑點，下一格黑點就跑到手肘外。把前景人物的手指投影回畫面，前輩右手小指在這一格落到約 (241, 502) 像素，深度 0.978 公尺，剛好伸過攝影機的 0.974 公尺近裁面。隔桌那件黃衫離鏡頭約 1.9 公尺。這時改黃袖的蒙皮，黑點還是會出現。

[把切鏡前後的五組畫面排在一起](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-reply.jpg)，先看第二排同一格的黑點，再往下看兩位女生第 82 格的袖口和掌心。第二排左圖是這輪初拍，其餘左圖是上一版。查這類問題時，先逐格看黑影相對袖縫移動還是相對畫框移動。把前景單獨切換成[只保留反射和陰影](kanpai/blender/anime/casting/quest/motionlab/sweep_reverse.py)，核對拍手與窗戶反光，再檢查正反打接點。這一鏡要查第 40、41、42、108、109 格，也要能單獨從第 82 格補拍，不能靠前一格的狀態。

**自己的手沒碰到袖子，也要看隔壁的人。** 起跳時先在胸口、肘和腕上找靠得最近的兩組手臂，再回到同一個場景測表面。第 21 鏡主角左手靠近前輩右袖，右手和酒杯靠近後輩左袖。把皮膚、外布、襯裡、袖口和杯子都換到場景座標後，逐格檢查[這兩組鄰座](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-flanks.json)。兩件外套最接近時在第 74 格，取樣距離約 12.8 毫米。單量骨頭中心會多算兩層手臂和衣料的厚度。

#### 許願到拍手的過渡

**再看沒拿東西、還在等的人。** 第 26 鏡壽星低頭許願時，兩旁的人原本已經把手掌張開，手指甚至在等候時跟著掌聲開合。停在合掌那格看不出來。讓兩邊的手先轉向桌面、指節微彎，各自跟著呼吸移動，後輩先準備，前輩稍後接上。[動作曲線](kanpai/blender/anime/casting/quest/motionlab/sweep_waiting.py)在第 180、190 格結束。前輩的左肘另有一段離開桌沿的動作，在第 200 格交回雙手共同的軌跡。兩人第一次拍合仍在第 203、207 格。這段要分開看等待、抬手、接觸、回彈四個時機。

**手是要落下來，還是準備拍手？** [許願到拍手的試剪](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-wish.mp4)裡，兩人的手沒有穿桌，卻一直像要去彈琴。[放大試拍畫面](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-wish.jpg)看第一排。後輩左手和杯把在畫面上重疊，實際沒有碰到。真正的問題在另一隻手。第 83 格後輩右手最低的指頭還離桌約 30 毫米，前輩左手約 42 毫米。

**先找支點，再讓手腕和肩膀跟上。** 把兩人的中指、無名指放在桌邊，手腕繞支點隨呼吸微動，食指可以輕抬。後輩第 27 至 132 格、前輩第 21 至 141 格，各追蹤同兩個指腹頂點。[量測紀錄](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-cuffs-26.json)裡，這四指的最低點離桌約 0.70 至 0.99 毫米，固定頂點的水平偏移都小於 0.01 毫米。只在每格重新找最近點，手沿著桌面滑也會通過。這裡有意保留極小間隙，只表現放鬆搭手，撐桌起身還需要重心轉移和掌根受力。

**支點一改，餐具和袖裡都要重查。** 第一次放低，後輩的小指在第 22 格穿過瓷筷架。把右手落點往杯子挪 25 毫米，重新驗兩層袖布和整桌器皿。前輩左袖又有 35 格碰到前臂。把布面加密、放寬袖筒或重分前臂旋轉都試過，碰撞仍在。沿相交的三角形回查，受壓點已經隨翻掌換邊。讓[前臂的兩個修正形狀](kanpai/blender/anime/casting/quest/motionlab/sweep_sleeve.py)一個放鬆、另一個接手，離桌後再放開。這樣能保住袖口裡的手臂厚度。最後重驗整鏡，也確認第一次拍手的時機沒跑掉。

**看起來像袖口的問題，先查折進去的是哪一塊布。** 第 26 鏡前輩把左手放低後，手腕和手錶的距離都足夠，袖子卻還是會穿進手臂。把相交的三角形追溯到布料攤平時的位置，才看到是肘窩那道摺痕跨到了前臂。前一版手肘彎到 140°，再縮手臂也解決不了。把[手肘離桌的方向和時間](kanpai/blender/anime/casting/quest/motionlab/sweep_table.py)一起調整，從第 172 格開始往前送，到第 200 格放開，這一鏡的最大彎曲降到 116°。接著還要看手背有沒有掃過杯緣，前臂有沒有落進桌板，最後核對拍合的時間和指節。這兩個角度是這個角色的實測值，其他人要依自己的身形試穿。

**把戴在手上的東西也算進去。** 有一版前輩的袖子和手腕彼此留有空間，第 27 鏡試看的 14 格卻都穿進了錶帶或錶殼。把袖口整圈撐大，內側又會穿進外套。最後把左袖、襯衫、裡布和袖扣沿前臂往上收 32 毫米，讓[錶帶下方的皮膚](kanpai/blender/anime/casting/quest/motionlab/sweep_watchseat.py)隨手腕彎曲局部受壓。這裡用的是隨骨架移動的橢圓截面，沒有模擬皮下組織。拍攝時要另查真正的手錶網格，連刻度、指針和軸心都一起算。

**把外套、襯衫和皮膚分開看。** 外套遮住皮膚，襯衫仍可能從腋下翻出來。第 27 鏡前輩拍手時，從胸口不同方向看出去，右邊有 34 格需要複查。只收右側的襯衫，保留左袖和領口的輪廓。兩側都重新跑完 290 格，再看原攝影機。這 34 格指的是側面檢查的提醒，不能直接當作電影畫面裡看得到的破綻。

#### 從交付影片確認修正有沒有剪進去

**每次交片都從輸出的 MP4 倒查。** 先看原速，再逐格比較。記下章節、格號、角色、哪隻手、肢體或衣服、哪個鏡位看得到。比對成片解碼後的每格、已看過的短片和原音軌。全曲裡沿用的步態與片尾碰杯也要核對，這樣才能看出哪段在剪接時退回了舊版本。

**先算保留哪些畫面，再分配剩餘的硬碟。** 短片驗收的是已解碼畫面。把它再壓一次，即使肉眼看不出來，回填全曲也會失去逐格一致的保證。保留定版短片、原音軌和舊章節的容量，另外估算新段落與左右對照。只把可以重算的無字幕分批放進[記憶體暫存](kanpai/blender/anime/casting/quest/motionlab/sweep.md#硬碟放不下分批時)。最後用成片驗收，不能用分批張數代替交片檢查。

**讓發現問題的人能回到同一格。** 一張截圖如果只有「拍手那裡」，同一支片可能要找五遍。[第 11 鏡第 96 格的實例](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-elbow96.jpg)在全曲 01:00.68。左側是前版，右側是修正版。先找短髮女生左肘的深粉色三角形，再看手掌有沒有滑動和桌角有沒有穿進上衣。這裡要同時記鏡號、從 1 起算的格號、角色和左右側。切成多人放大對照時，六個人可能對應同一個時間。[看片程式](kanpai/blender/anime/casting/quest/motionlab/sweep.md#從交片檔回看同一格)會把每個檢查位置和角色分開，再接回同一份全曲時間表。

### 先查哪一層出了錯

| 在正片看到的問題 | 回 Blender 做的第一個測試 | 這次有效的修法 |
| --- | --- | --- |
| 彎肘時，袖管像空的 | 同時顯示試衣人體和實際會渲染的皮膚，從袖口往裡看 | 原本就有 51 根骨骼。西裝只保留袖口附近的腕部皮膚，碰撞用人台不會出現在成片。從[同一套人體網格](kanpai/blender/anime/casting/quest/motionlab/sweep_sleeve.py)保留肩下到指端的皮膚，再查彎肘時有沒有穿出布面 |
| 一舉手就有肩頭凹口或腋下鼓包 | 固定鏡位與手的目標，依序看人體、純蒙皮、雙層布料、細分後的結果 | 原骨架補上左右肩胛控制。先解[鎖骨、肘和腕](kanpai/blender/anime/casting/quest/motionlab/sweep_motion.py)，再把衣身、袖山和內襯接縫兩側一起調。手肘在平滑或細分後仍可能露膚，最後要用[實際機位](kanpai/blender/anime/casting/quest/motionlab/sweep_probe.py)再測 |
| 衣服穿桌，或指尖過關但前臂沉進吧檯 | 同時看桌邊側面和原攝影機。查衣襬、腰帶、扣子、前臂與桌板交叉的面，只查衣服頂點可能漏掉整片三角形 | 先調[椅子、骨盆和上身的支點](kanpai/blender/anime/casting/quest/motionlab/sweep_table.py)，再調肘、腕和小指。衣襬往座位側讓，桌上的袖子往上讓，腿上的布料留在桌下 |
| 酒杯握得穩，空手卻像還握著另一個杯子 | 分左右手單獨播放，記下各自拿什麼、何時放開 | 第 21 鏡讓空手隨起跳張開。碰杯的第 11、28a 鏡要額外鎖住兩杯相遇的世界座標。第 20 鏡兩對擊掌各自對準拍合時間，掌心接觸後再分開 |
| 鞋底不滑，走路還是僵 | 看落地前、落地格、兩格後的膝蓋和骨盆，再看另一腳是否已卸重 | 用[承重點](kanpai/blender/anime/casting/quest/motionlab/sweep_gait.py)限制腳底滑移，保留腳跟轉動、腳尖離地、跑跳騰空，再用[腿部 IK](kanpai/blender/anime/casting/quest/motionlab/sweep_balance.py)分配屈膝和骨盆起伏。改上肢後也要重驗雙腳 |

**為什麼要看拍手前一刻。** 生日鏡頭中，後輩的雙手往胸前合攏，淺色外套的袖山還跟著胸口，裡面的上臂卻整塊往前轉，從第 32 格開始偶爾露出一小片皮膚。第一步改靠近肩頭的蒙皮權重，讓一部分跟著胸廓走，沿著上臂逐漸減少。手肘到手指保留原來的控制。試著縮細整條手臂仍會穿出來，還會讓袖口顯得更空。

第一輪試衣時，前輩左肘在第 40、41 格經過桌沿，剛好落在兩個常用的檢查姿勢之間。讓手肘從桌沿上方通過後，檢查三個時刻。先查[第 10 鏡前輩的 `applause`](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-rig.json)。第 40、41 格，左肘中心比桌面高 111.0、112.5 毫米，還要拿細分後的袖子和手臂實測有沒有碰桌。第 49 格兩腕回到原來的相對位置，兩手共 30 節指骨從這格起一路核對到這個鏡頭結束。第 53 格第一次拍合，再看兩手真正的間距。調整動作後要重算看片頁的骨架資料，否則跳轉會指向舊姿勢。

**從袖子裡往外看。** 第 10 鏡後輩拍手的第 68 格，正面看不到皮膚穿出來，袖管卻扁了。回到三維模型，在肩膀到手肘的四分之一處切一圈。手臂還在，外套的一道摺痕卻深到接近手臂中心。只讓每個布料頂點找最近的皮膚，兩個相鄰頂點有機會被推到手臂的兩側，中間那片布就穿了過去。

1. 看[同一格的正面和側面試衣](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-inset.jpg)。先讓靠近腋下的接縫往肋骨方向讓出空間，外套前片、袖山、縫線和裡布一起動。轉到側面，單獨查看白襯衫有沒有露出，再收襯衫側面。
2. 在最終細分後，從上臂裡往外分別量皮膚、裡布與外套。應該先碰到皮膚。從袖窿開口出去而量不到布的方向要另計。量法和盲點寫在[袖內剖面檢查](kanpai/blender/anime/casting/quest/motionlab/sweep.md#沿著上臂看四個截面)。
3. 換到另一側和另一次拍手，再查整段。後輩第 68 格的右臂通過後，第 203 格的左臂曾出現新的內摺。每次重配權重，都要把準備、動作高點和放鬆之間的過渡格列入檢查。

**射線沒碰到手臂時，先別動衣服。** 前輩的腋下有一圈皮膚在匯出時被裁掉了。拿原始試衣人體和正式渲染的人體比較，才發現這條邊緣最深切到上臂長度的 26.2%，剛好越過 25% 的檢查位置。用原始人體多保留一圈後，邊界退回 21.4%。再多留幾個頂點，拍手前的第 27 到 39 格又從側面露出皮膚。要找剛好足夠的範圍，換身形時也要重新量。

**同一個人換動作要再試衣。** 後輩在團扇、生日拍手、碰杯和辦公室擊掌四種動作裡，即使上臂抬得一樣高，手肘朝向和肩頭扭轉仍然不同。把生日那鏡的權重整套搬過去，團扇鏡頭反而從側面露出皮膚。先用正片鏡頭看，再繞著身體看袖山，最後回頭量拍合時的兩隻手。第 20 鏡兩組擊掌相差約四分之一秒，掌面距離上限分別為 0.322 和 0.356 毫米。[動作格與驗法](kanpai/blender/anime/casting/quest/motionlab/sweep.md#肩膀修好後要回頭驗掌心)

**皮膚沒穿出袖子，手肘還是可能不見。** 生日拍手的前輩在第 186 格正好如此。從側面看，手肘收進了軀幹，手掌和袖口卻還在外面。正面腋下還有一點白色，沿原相機的視線查到是襯衫前片。皮膚檢查無法辨識外套下的另一件衣服。修這一格分三步做。

1. 固定手腕位置和上下臂長度。手肘可落在一個圓上，用胸廓和外套的寬度排除伸進身體的方向。看上一格、這一格和下一格的肘部路徑，確認合掌時沒有突然翻轉。
2. 如果怎麼選肘部方向都太擠，就把兩隻手一起帶到胸前，再重算手肘。以其中一腕為原點，比對兩手共 30 節指骨的位置。放開時讓手略降，留出笑容。
3. 外套和襯衫分開顯示。只收腋下的襯衫側邊，保留門襟和袖口。拿正常材質放回正片，再量掌面、袖口、桌沿和桌上物件。[拍手檢查的步驟與數據](kanpai/blender/anime/casting/quest/motionlab/sweep.md#手肘被衣身遮住時)

**手臂沒有穿出來，襯衫還是可能露出一整條。** 第 09 鏡先看主角舉團扇，再看畫面右側前輩的酒紅色外套。試拍第 48 格時，皮膚和袖管的檢查都通過，腋下卻有一條白邊。沿著白邊追到襯衫前片，才發現收袖窿時還得配合胸廓的弧度調整內層。現在分別查皮膚、襯衫和外套，再把角色放回原機位。[放大比較白邊](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-fan.jpg) · [同一格的材質檢查](kanpai/blender/anime/casting/quest/motionlab/sweep.md#順著白邊找到哪一層穿出來)

#### 拍手時上臂多了一個彎

第 10 鏡的後輩穿淺色西裝。看全曲 **00:50.80、00:51.08、00:53.52**，分別是這一鏡的第 67、74、135 格。先看畫面左側的右肩到右肘，拍開後改看另一側的腋下，最後看手收回來時的肩線。

**袖子裡有手臂，骨頭卻可能偏到一旁。** 有一版在離肩頭三成的位置量到約 55 毫米的偏移，當地皮膚截面的半徑約 37 毫米。皮膚和衣服一起偏，從皮膚往外量仍然有間隙。只增加手臂的厚度，彎曲的位置不會跟著改。

1. **保留手掌和手腕的表演。** 暫時關掉外套，顯示已求解的肩關節與肘關節。沿上臂從 20% 到 70% 每隔 5% 做一次截面，量截面中心到骨頭的距離。用[實際變形後的網格](kanpai/blender/anime/casting/quest/motionlab/sweep_axis.py)，別拿綁定姿勢代替。這次右臂靠近肩膀的胸腔權重上限從 53% 調到 6%。這組數值只適用於這套角色和動作。
2. **重新套回袖山、腋下、裡布。** 把胸腔權重直接歸零，手臂會回到骨頭附近，但抬手時皮膚穿過兩層布。保留少量牽引，再讓袖山跟著上臂向前轉，重新計算兩層布料。最後同時檢查皮膚自己折進去、碰到裡布、穿出外袖這三種情況。
3. **沿畫面上的黑點回查。** 第 74 格從鏡頭追到左袖裡布的背面。細分和碰撞修正會把原本縫合的兩片布分開。讓外袖朝衣身內側多搭最多 8 毫米，腋下就封住了。把同樣的量用在整圈，第 135 格的肩頭又會翻出一條細邊。因此只在腋下保留延伸量，往肩頂逐漸減到零。

[![拍手第 74 格，先看左圖腋下的黑點，再看右圖同一處](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-armhole.jpg)](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-armhole.jpg)

這是[同機位試衣](kanpai/blender/anime/casting/quest/motionlab/sweep_armhole.py)的局部放大。[左腋下 30 × 32 像素的檢查](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-armhole.json)中，能直接看到裡布背面的像素從 30 個降到 0 個。這是針孔相機的幾何結果，沒算進景深和燈光。可用[逐格檢查程式](kanpai/blender/anime/casting/quest/motionlab/sweep_axis_check.py)核對兩側手臂，另看[這五鏡怎麼重做](kanpai/blender/anime/casting/quest/motionlab/sweep.md#依骨架重配上臂與袖山)。驗收時要看全曲裡真正剪進去的畫面，包含後輩在旁邊先拍手、伸手等蛋糕、反打、結帳等段落。

**拍手時肩膀跟手掌都對了，還要追到手放下。** 第 10 鏡第 67 格，從肩往肘走三成，後輩右上臂的皮膚截面中心離骨頭原有 54.5 毫米。調過權重和袖山後，同一格同一處只剩 5.8 毫米。再往後看，左臂在第 205、215、216 格各碰到一次裡布。這三格從鏡頭看不到露出的皮膚。最後沿手臂表面再推開裡布一次，重查全部 218 格才排除這個問題。

**把接觸前後分開驗。** 第 20 鏡後輩擊掌後，兩邊的肘窩都會擠出折痕。第 97 格藏在外套裡的皮膚已經折進自己，從外面量袖管厚度不會發現。先修肘窩彎曲時的形狀，右袖再沿著修過的手肘重新貼合。接著從第一格到第 124 格檢查兩邊的皮膚、外布和裡布，連手掌離開之後也要查。

**不要只加強碰撞。** 第 29a 鏡最後一次拍手，後輩右袖從第 167 到 169 格切進上臂。多做幾次碰撞，前兩格還是卡住。右手往胸前收的時候，先把袖窿靠身體的那一側往肋骨方向移，讓外布和裡布都從手臂的同一側貼回去。這才通過 174 格的複查。左袖維持原來的裁法。

[五鏡的試衣結果](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-axis.json)共 1,554 個角色影格、34,188 個上臂截面。只比相同格號，最遠偏移從 68.1 降到 13.9 毫米。逐格重查新版又量到 15.6 毫米，在第 27 鏡第 74 格的後輩右臂。**只看抽查格，連最大變形發生在哪裡都可能猜錯。** 先從[逐鏡表](kanpai/blender/anime/casting/quest/motionlab/sweep.md#依骨架重配上臂與袖山)找出要看的格號，再回到成片確認肩線、袖管和手掌的方向。

**一種動作可能藏在好幾段不同的戲。** 在動作程式找出所有合掌、拍手的地方，再逐一看舊片。第 09 鏡舉團扇時，後輩已經在旁邊鼓掌。第 26 鏡先是主角許願，吹熄蠟燭後換兩側的人拍手。第 27 鏡兩位女生和三位男生分別出現在正反打，結帳的第 29a 鏡改成站著拍。這次把每個人何時抬手、手肘離胸口多遠寫入[動作與檢查紀錄](kanpai/blender/anime/casting/quest/motionlab/sweep.md#把同樣的問題找齊)。主角許願時雙掌停在面前，保留他原來的停頓。

**把第一拍和最後一拍分開看。** 先看[店長遞帳單和客人站著拍手的五處對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-till.jpg)。第一排深色寬袖在手肘上方堆起一團。修這一段時要同時盯著捏住帳單的拇指，確定手沒跟著外布滑動。到第三排，短髮女生一邊抬手一邊準備拍手。右臂和左臂都照骨架走，兩手之間的空隙卻比後七拍大。用細分後的手掌從左右兩邊互量，第 89 格最近距離的上界為 7.104 毫米。先測試整個手掌橫移多少就會讓指尖相穿，再把兩腕各往內移最多 3.5 毫米。只改第 85 到 92 格，收回和放開各用四格緩進緩出。第 89 格重新量到 1.251 毫米，後面各拍仍在 1.233 到 1.238 毫米之間。

[這段動作](kanpai/blender/anime/casting/quest/motionlab/sweep_motion.py)的檢查要分兩步。先驗證左右腕的距離只變了指定的量，再分別用自己的手腕作原點檢查整隻手的 15 節指骨。最後才看[手指自交與雙手相穿的紀錄](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-claps.json)。有意改兩手距離時，若還要求兩手固定成一整組，求解器會永遠保留那個空隙。

**站著拍手和坐著拍手，要分開試衣。** 結帳時，後輩雙手張開，右腋下露出一點皮膚。把整段上臂往外挪，正面看起來好了，側面卻穿得更多。單修內側也會漏掉合掌前後三格的外側破口。現在用手肘相對胸口的方向切換內外兩個修正形狀。[結帳的試衣紀錄](kanpai/blender/anime/casting/quest/motionlab/sweep.md#拍手時要看兩邊受力)說明如何驗這兩個極端和中間的過渡。

**調過手臂角度，量顏色的位置也要跟著換。** [五人轉身擊掌的第二次試拍](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-pairs.mp4)重調了兩位女生轉身時的肩膀和袖管，也改了後輩接掌的方向。看[六個位置的對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-pairs.jpg)，第 90 格白袖口下方只差幾個像素就會量到背景。從新動作重算材質遮罩，在同一批像素量原生影格和有歌詞的短片。袖口與板面的平均亮度差從 22.71 到 21.95，壓縮後仍能分辨。[編碼前後的取樣位置和數據](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-pairs-contrast.json)

**把圖縮回播放大小再看一次。** [辦公室第 20 鏡的早期試拍](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-fives.mp4)第 90 格，後輩的右手像是懸在袖口上。[四組對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-fives.jpg)第一排看袖口，第二排看主角的雙肩和手肘，最後兩排看左右兩組擊掌。用原攝影機沿八條直線看，手腕、襯衫袖口和西裝袖子連續接在一起，沒有看到背景。問題出在顏色。初拍時，白襯衫袖口和白板在 0 到 255 的亮度範圍裡只差 1.55。保留手勢和衣服，把白板換成偏冷的琺瑯板，重算後在同一批像素[量到的亮度差](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-cuff.json)是 29.46。這類問題要先看[材質與畫面對比](kanpai/blender/anime/casting/quest/motionlab/sweep.md#手腕接著袖口卻像斷掉)，避免誤調手臂長度。

**手掌碰到了，也要看肩膀和手肘在畫面上有多遠。** 辦公室擊掌初拍的第 98 格，短髮女生的肩和肘在 720p 畫面只隔 2.4 像素，袖子像一顆球。讓她在轉身時向外踏一步，等雙手要拍合再把掌心帶回原位。重新投影後肩和肘相距 42.4 像素，拍合時手指位置不變。換站位後，前輩腋下反而多出一條白邊。沿攝影機射線查到是外套側邊收太深，襯衫露了出來。修正後把腳、掌心、兩層袖子都重驗一遍。[四位演員的站位和肩肘對照](kanpai/blender/anime/casting/quest/motionlab/sweep.md#手掌接住了肩膀和手肘卻疊在一起) · [白邊來自哪一層](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-jacket.json)

### 六個人分開驗收

[第 21 鏡完整九秒](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-raise.mp4)在全曲 01:48.36 到 01:57.36。先看[第 56 格的六人肩線](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-six.jpg)，再看[第 124 格的空手和第 172 格的袖根](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-raise.jpg)。放大圖前四排左邊來自這輪第一次試拍，右邊來自這次重拍。第 172 格和六人肩線的左邊取自前版。下表先列在九秒片段中要開始看的時間，再列鏡內從 1 開始的格號。

| 九秒片段 | 動作格 | 逐人看什麼 |
| --- | --- | --- |
| 00:01.04 | 27–78 | 男主角起跳時右肩上旋，左手放鬆。落地時看膝蓋能不能接住身體 |
| 00:00.96 | 25–76 | 後輩的酒杯經過臉旁時，看淺色外套有沒有從肩頭折斷 |
| 00:01.28 | 33–84 | 前輩用左手舉杯，右肘彎向胸前。另查第 212 格的袖管外側 |
| 00:01.04 | 27–78 | 短髮女生的右袖口、前臂和手掌要接得起來。蓬袖留布量，避免肘部擠成圓球 |
| 00:01.04 | 27–78 | 馬尾女生用左手，從側後方看針織袖根和手肘轉向桌心 |
| 00:01.72 | 44–95 | 店長沒有杯子。兩側的寬袖、手指、前臂都要跟吧檯保有合理的距離 |

[起跳全景](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-air.jpg)和[再次抬手的全景](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-landing.jpg)保留原始構圖。兩個廣角都要看，主角近景之後節奏變了，桌子前排的兩位女生也會跟著抬手。

[拍攝紀錄](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-raise.json)包含六人各 225 格，袖管可見性和桌面各檢查 1,350 次，沒有標出待查格。另做的[手部網格檢查](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-hands.json)共 2,700 次單手自交檢查。[五杯酒的另外一份紀錄](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-tankard.json)量的是手指到把手和杯身的距離上界。上述檢查都不能代替原速看動作、慢放看關節和回看最終剪輯。

**先定位出問題的那一圈。** 跳杯時，短髮女生的蓬袖和馬尾女生的針織袖都露出一小塊皮膚。前者要把外布與裡布分開細分，再處理接觸。後者的破口都靠近肘彎，讓捲袖按彎曲角度壓住手臂就有效。把兩人的袖子一起放寬，白費了布量又留下破口。[兩件袖子的試驗和格號](kanpai/blender/anime/casting/quest/motionlab/sweep.md#同一幕裡兩種袖子要分開試)

**桌面沒有穿模，衣服仍可能穿進褲子。** 前輩外套有一塊從酒杯後面凸出來。用拍攝機位追到網格，發現是右側前襟、口袋蓋和下襬堆在大腿上。另一側衣角剛好在桌下與褲面相交。兩邊需要不同做法。右邊讓原本撐起來的布角垂下來，左邊保留前襟在褲面上方的次序。試穿時多收一點雖然輪廓變窄，卻又穿進大腿。以後拍坐姿，同時檢查[桌板、外套和長褲](kanpai/blender/anime/casting/quest/motionlab/sweep.md#桌子上衣長褲要分開檢查)，並在近景切回全景的第一格看衣襬。

[**看調整座位前第 10 鏡的 8.72 秒**](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-cake.mp4) · [六個位置的放大對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-cake.jpg)。先看第 41 格前輩杯後的衣角，第 68 格後輩的腋下，再看第 115 格主角抬手。對照圖區分了上一版與這一輪的初拍，右邊是重拍後的同一格。

**肩膀會抬兩次。** 主角碰杯時，原動作已經抬高鎖骨。再加通用抬肩控制，袖山的接縫也會一起頂起來。第 11 鏡近景先保留杯子和手腕的位置，減少重複的上提，重算手肘，最後才把袖山和接縫收順。第 30 格肩頭高出靠領口那一側的幅度從 16.46 像素降到 5.00 像素。換機位要重新量，不能沿用這個數字當作所有角色的標準。[近景肩線怎麼量](kanpai/blender/anime/casting/quest/motionlab/sweep.md#肩線從哪裡折起來)

**改了衣襬高度，原本過關的桌沿也要重查。** 第 11 鏡初拍時，前輩彎腰去碰杯，程式先把衣服推離桌沿，再把前襟托到大腿上方。第二步把原先低於桌板的腰帶環抬進了桌板。切開第 62 格的實際網格才看清楚。現在先算托高後的位置，再把腰帶、縫線和扣環一起約束在襯衫與外套之間。兩個檢查要用同一格、同一份變形後的網格。第 28a 鏡有同樣的前傾，也要從伸手查到鬆手。

[![第 11 鏡前輩的腰帶、襯衫、前襟與桌沿剖面](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-edge.png)](kanpai/blender/anime/casting/quest/motionlab/sweep.md#抬高衣襬後再查桌沿)

**拿一個一定會出錯的姿勢測檢查工具。** 只看「零穿模」會分不清是修好了，還是檢查漏掉了。保留原來的桌子，另外做一塊較大的測試桌板，讓衣角和手肘穿進去。這次用六人的 38 個姿勢交叉檢查，測試桌板確實抓到 32 個姿勢穿模。[怎麼驗證每個相交面](kanpai/blender/anime/casting/quest/motionlab/sweep.md#只查頂點會漏掉桌邊)

**同樣是五個人碰杯，請把鏡頭轉到桌子另一邊再看。** [兩次碰杯 · 9.32 秒](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-double.mp4)取全曲 00:56.88 和 02:36.88 開始的兩段。短片 00:04.64 換到第二次。第一段先看[主角右肩、袖口和短髮女生的手肘](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-double.jpg)。兩次都別漏掉吧檯後面沒拿杯子的店長。袖子裡還看得到沿著布邊變窄的陰影，可以對照折邊到襯衫的實際距離。把陰影整片打亮，會連袖口厚度也看不見。

**抬手時有一條白邊，先分清是襯衫穿出來，還是袖縫張開。** 第 28a 鏡第 17 格，後輩的襯衫越過左肩，前輩的領口下也露出一截皮膚。桌沿把襯衫往後推，鎖骨下緣和領結卻留在原位。讓這幾層跟著胸口退，再把左肩的襯衫收進外套，回看第 11 鏡第 31 格，白縫還在。原來外套和袖管分開細分後，接縫處裂開了。沿著袖根方向給外布和裡布各留 8 毫米縫份才合得上。後輩伸左手時原本還會聳肩。在他開始伸手時保留鎖骨的動作，等鎖骨接近水平，再讓肩膀承接杯重。第 28a 鏡第 17 格，肩頭比領側高出的部分從 21.08 降到 13.25 像素。以後桌板和皮膚都驗過，還要暫時拿開酒杯和旁人，從拍攝機位看衣領、肩線和腋下有沒有露底。[領口、袖山與前襟六組對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-return.jpg) · [同一格試五種縫份](kanpai/blender/anime/casting/quest/motionlab/sweep.md#沿著白縫找原因) · [兩個鏡頭的試衣數據](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-collar.json)

**袖口像一個黑洞，要量兩圈。** 第 11 鏡第 29 格，主角的手臂已經連到手掌，舉杯時腕上還是出現一圈黑。把手腕到白襯衫最寬的間距從 16.8 收到 8.5 毫米，襯衫和西裝之間反而從 13.9 開到 18.2 毫米。再依手腕轉動時每一側能留的空間收外套，連袖釦一起移，第二圈才縮到 9.4 毫米。先凍結杯柄和手掌，分層量完再改裁片。最後要用原機位播放抬手、碰杯和收手，確認黑邊有沒有跟著手腕跑。[同一格試穿三次](kanpai/blender/anime/casting/quest/motionlab/sweep.md#袖口看起來空的時候要量兩圈)

**同一個招手動作要分衣服看。** [第 19 鏡辦公室的三組對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-wave.jpg)裡，短髮女生舉手時，粉色上衣的布料集中在手肘內側。馬尾女生把前臂立起來，黃色針織袖在腋下擠出一團。先看靠近鏡頭的那隻手，再從手腕沿肩線看回領口。切到五人全景後，把檢查位置移到每一個人的袖口和桌邊。

**手放下來，袖子還在彎。** 第 19 鏡一開始只在手腕舉高時修正肘彎，招手特寫很順。切回五人同桌，兩人已經把手放下，手肘仍然彎著，衣料又折進自己裡面。把姿勢停在第 97、110、116 格試過，才決定讓袖子內外側從打字到招手再回桌前都保留不同的長度。只有前臂的局部增厚和張開虎口的程度跟著抬手改變。[兩件左袖的記錄](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-wave.json)分別列出布對皮膚、布對裡布和外布對自己的檢查。原來兩件袖子的肘彎到袖口在 116 格都會自交，修改後兩件都沒有測到。

**從觀眾那邊數手指。** 招手時五指的網格都在，切到攝影機卻有幾格只讀得出四指。先用正式鏡位把拇指和其他手指分成兩個遮罩，逐格看拇指伸出掌緣多少。手腕位置固定，短髮女生由前臂分擔一小段轉動，再從拇指掌骨打開虎口。馬尾女生只調拇指。[招手的逐格投影](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-thumb.json)裡，短髮女生原來有 13 格、馬尾女生有 8 格看不出獨立的拇指輪廓。調整後，兩段近景的 45 格都看得到。最後切回有衣服、有其他人的畫面，看肩線和肘彎有沒有跟著跑掉。

**先確定哪裡才是手腕。** 這套骨架的前臂骨末端在前臂中段，後面還接一節負責旋轉的骨頭。把它當腕關節，補出的肌肉會擠在手肘附近。從肘關節量到真正的腕骨，先固定手腕截面，才逐步補回袖口下方的前臂厚度。從其他骨架搬動作時也先查骨頭的起點、終點和父子關係。

**主角換動作，畫框邊的人也要重新看。** 第 12 鏡看手錶時，漏掉的是畫面左邊後輩的左肩。西裝改過，裡面那層白襯衫還停在原位。把碰杯姿勢的修法搬來，會把襯衫往下拉，露出鎖骨下緣。手肘靠桌時改成收窄肩側、保留領口高度，連著檢查第 13、28b、28c 鏡。[四個鏡位 48 個姿勢的試穿](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-neighbour.json)會在同一格開關兩層襯衫和鎖骨的修形，先確認能抓到初拍的白塊，再驗新版。正片還要查每格實際上鏡的服裝。

**同一隻手，換了動作就要再驗一次。** [換個角度看杯把和指尖](#杯把上的手指看起來太直)，再回到正面看白袖口。 [舉杯、喝酒和放下的三組對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-drink.jpg)可以並排看手腕轉動的過程。第 11 鏡的手伸向同事，第 13 鏡主角把杯子送到嘴邊。前臂轉過來，白色襯衫內側正好朝向攝影機。看全曲 **01:09.60**，右手在畫面左邊。用同一塊裁片重做喝酒動作，[第 86 格的袖口測量](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-sip.json)從 16.289 縮到 9.362 毫米。這是沿白袖口邊緣取 68 點到前臂的最大距離。保留一點空間，讓手腕能轉動。再看放下杯子時，外套、裡布和白襯衫有沒有互相穿過。

**手臂內側要從袖口往回查到肩頭。** 第 28a 鏡的後輩，左袖外布沒碰到手臂，裡布卻有 7 格切進皮膚。布面兩端的頂點都在手臂外，跨過去的三角形仍會切到彎曲處。把裡布加密一級，再留足間距。前輩的右臂是另一個問題，逐格找出布摺壓到的位置，讓肩頭前側和上臂後側在抬手時各自讓開，放下時回復。兩個人都要分開驗外布、裡布和手腕，並回查使用同一動作的第 11 鏡。[袖管分層檢查](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-barrel.json)

**手收回來也要看。** 第 11 鏡切到桌子另一頭時，短髮女生的左肘有塊深粉色三角形。手臂沒有露出來，袖子也沒碰到桌子。關掉燈光、按材質標色後，第 96 格這一小塊的 108 個取樣點全部是裡布，第 105 格有 127 個。彎肘時，裡布上相鄰的兩點分別貼到上臂和前臂，中間那個面就跨過了外袖。

以[同一條手臂上的位置](kanpai/blender/anime/casting/quest/motionlab/sweep_lining.py)追蹤衣料，保留內外兩層各自算出的鬆量，再限制裡布往外移的距離。重查同一機位、同一格、同一塊區域，243 個點都回到外布。這個測試要搭配[雙臂三層檢查](kanpai/blender/anime/casting/quest/motionlab/sweep.md#反打時左肘多了一塊深色)和成片。下次換衣服，正面舉杯、反打收手、手肘彎到最緊和放回桌邊都要看，尤其要查杯子或另一個人剛移開的那一格。

**同一格裡可能有兩個人的手。** 送蛋糕的近景裡，端盤子的是店長，桌後抬手的是客人。試衣時發現店長上臂有內摺，便把每一格的近裁切面和上臂三角形放在一起量。最靠近時，上臂還在裁切面後方約 14.6 毫米。這個角度能驗證他放下盤子的動作，肩膀還得另查。補回袖內缺掉的皮膚，讓肩頭跟著胸廓轉，兩邊的甚平袖窿也一起改。重查入鏡的 61 格，488 個上臂截面的皮膚取樣都齊全，[手指和盤底的距離](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-service.json)維持在原來的範圍內。換反打鏡頭前要重做[人體、袖管和餐具的分項檢查](kanpai/blender/anime/casting/quest/motionlab/sweep.md#先確認畫面能證明什麼)。

**從準備動作開始看。** 端蛋糕時前輩很快就拍手，許願時他還要等主角吹蠟燭。用第一鏡的時間讓手臂卸力，第二鏡的左前臂就會太早恢復原形，撐出袖子。現在從每次拍手的起點往前算，分開調整受力範圍和卸力速度。[兩鏡的實測格號](kanpai/blender/anime/casting/quest/motionlab/sweep.md#先檢查拍手前的那隻手)能用來重做檢查。

**先看修正實際帶動了哪些裁片。** 店長拉啤酒時穿甚平，袖片名稱和西裝不同。套入袖窿修正後，身片移動了，真正的袖片卻留在原位。現在從服裝的[實際裁片清單](kanpai/blender/anime/casting/quest/motionlab/sweep.md#別把西裝的裁片名稱套到店長身上)找左右袖，連內襯和縫線一起調整。檢查新衣服時，先確認左右各有一片接上動作，再看手有沒有偏離道具。

**換道具就要重看兩隻手。** 前輩在居酒屋會把一隻手放在腿邊。換到會議桌前打字，兩個手肘都往前，左右袖窿一起翻到上臂裡面。後輩同樣在打字，只有右袖在少數幾格卡住。先看手在做什麼，再選要調哪一邊。換場景時可以沿用量測方法，衣服的修正量要按姿勢決定。[怎麼分開看外布、內襯和攝影機](kanpai/blender/anime/casting/quest/motionlab/sweep.md#坐在會議桌前打字)。

**同樣是露出一點皮膚，先找出露在哪裡。** 店長短袖裡缺的是靠肩膀的一圈人體網格。馬尾女生的上臂剖面全都通過，從斜前方看，第 28a 鏡第 115、116 格仍然看到皮膚。加大布面間距沒用，追到手肘才找出袖口壓著的地方。重做時按彎肘角度讓局部皮膚最多內收 1.8 毫米。修完要看她從放下手到抬杯再收回來的每一格。見[兩次碰杯六人逐一試衣](kanpai/blender/anime/casting/quest/motionlab/sweep.md#兩次碰杯都逐人試衣)。

**拿剪進去的那一格檢查。** 第 11 鏡碰杯的第 59 格，對應 Blender 的第 64.5 格。直接把動畫拉到第 59 格會看錯姿勢。用[輸出時刻](kanpai/blender/anime/casting/quest/motionlab/sweep.md#檢查輸出時刻)查子格插值，再比對同一時間的前版和新版。做手腕或腳底放大對照時，先拿掉歌詞遮擋。最後仍要在有歌詞的正片上看一次，確保觀眾看得到想傳達的動作。

#### 杯把上的手指看起來太直

停在 **01:09.60**。從小指往上數，第三根是中指。左邊看起來像四根平行的手指貼在杯把上，右邊移到杯身這一側，才看得見指尖繞回去的角度。

[![同一格的握杯手勢。左圖使用正片機位，右圖保留原手和杯把，從杯身這一側看](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-handle.jpg)](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-handle.jpg)

**先分清楚手指有沒有彎，觀眾能不能看見這個彎。** 第 13 鏡第 86 格，中指靠近手掌的指間關節彎了 57.3°，投影到正片後只剩 17.1°。角度取自相鄰兩節指骨的方向。右圖保留同一格的手、袖子和原杯把，另打工作燈，把透明杯把改成藍色，暫時隱藏杯身。這是診斷鏡位，沒有剪進全曲。

**有彎曲，仍可能握得鬆。** [247 格的雙手、右袖與杯子檢查](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-handle.json)沒有驗到穿模。食指到杯把的最近取樣距離中位數約 0.62 毫米，拇指約 4.71 毫米。這是取樣的上界，不能據此判定五指都壓住了杯把。下次擺位時先試把杯把略轉向攝影機，讓指尖的回彎露出來。杯緣仍需碰到嘴唇，腕部和袖口也要重查。[重做這個檢查](kanpai/blender/anime/casting/quest/motionlab/sweep.md#從杯身那一側看手指)。

### 把修正帶回其他鏡頭

**手放下時也要看。** 前輩伸手和大家碰杯，肩膀撐得住、手指也沒滑開。再播半秒，撤回來的手肘把襯衫擠到了外套外側。從側面檢查，第 11 鏡有 8 格、第 28a 鏡有 12 格需要修。這次只調襯衫的右側接縫。把[兩次試衣](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-shirts.json)和[查找破口的方法](kanpai/blender/anime/casting/quest/motionlab/sweep.md#看完碰杯要多播半秒)留下來，下一次換動作就知道要查哪一層。

**卡片離手的時候**　[任務卡和識別證 · 雙語 9.04 秒](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-pass.mp4) · [六個位置新舊對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-pass.jpg) · [原生影格與剪接紀錄](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-pass.json)

**卡住同一個指尖，仍可能穿過整張紙。** 第 07 鏡停在第 51 格，主角中指的末端原本像被削平。先把手指自交、指甲穿卡、交接時夾爪穿紙分成三項。第一項通過後，後兩項仍可能失敗。檢查[手與道具的三角形](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-stationery.json)時要把浮字、金屬夾和指甲放回去。同一套捏取動作也用在第 17 鏡，兩張卡片有不同厚度，握法得各自試。只算皮膚穿卡，修前分別有 68 和 39 格，修後兩鏡都為零。這裡查的是離散影格上的三角形交叉，沒有測量手指施力。

**步態改完再取道具的世界座標。** 第 17 鏡試修時，手跟著腰胯換了位置，識別證卻從移動前的座標開始往下滑。第 10 格的拇指到卡面從約 0.51 毫米跑到 5.28 毫米。現在先對準[指腹](kanpai/blender/anime/casting/quest/motionlab/sweep_stationery.py)，再做[支撐腳和重心](kanpai/blender/anime/casting/quest/motionlab/sweep_gait.py)，最後從移動後的證件量出放手路徑。重查第 10 格、放手前後和下一個捲袖動作，手腕沒有偏移仍要查實際印刷面。

**切到臉也要驗眼神。** 第 17 鏡切近時，識別證已經移出畫面，低頭的眼神卻被眼鏡框蓋住了。把眼皮和眼鏡的影響拆開量。先保留眼皮看虹膜，再加回鏡框，以同一格的可見面積計算遮擋。放低攝影機並移向正面後，[單眼被遮住的最高比例](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-reaction.json)從 61.1% 降到 2.1%。第 42、43 格雙眼都看不到虹膜，是原來的眨眼，調機位時要保留。

**重取景後再看四個角。** 第 17 鏡換了機位，主角眼睛看清楚了，畫面下緣卻多出兩小片白色。逐列看襯衫領尖與西裝翻領的交界，才看見藏在下面的布邊。把兩側領尖連同滾邊往內收，最多 3.5 毫米，固定領圈。重看切進來的第 30 格、低頭的第 38 格和轉頭的第 45 格。只看臉部裁切會漏掉這種問題。

**把鏡頭裡沒拿東西的手也看完。** 第 17 鏡先看右手有沒有捏住袖子，再遮住右手看左手。原本左手沿用走路時的握法，手腕抬到胸前，小指卻還往掌心勾。右手的食指在收起識別證時也摺得太深。固定捏取點，把彎曲量分給兩節指骨，左手四指依序放鬆。接著回查同樣用到捏取動作的第 07、24 鏡。[雙手逐格紀錄](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-pinch.json)保留了修正前有問題的格號，可回到那幾格看輪廓。

**修好肩頭後，再看袖口整圈。** 左袖原本已有肩部變形鍵，捲袖程式碰到有變形鍵的裁片就跳過，於是袖邊和扣子在動，整片外布與裡布卻留在原處。讓[捲袖和肩頭分開控制](kanpai/blender/anime/casting/quest/stage.py)，兩者都相對於同一個基礎形狀變形。先查左袖上的手指、兩層袖管、袖邊和白襯衫，放手後再看一次。也要重查共用這段程式的兩次看錶，錶帶和錶殼都可能卡住袖口。

**把走路接回手上的事。** [辦公室步態試剪 · 修識別證前的三鏡 · 14.56 秒](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-workwalk.mp4)把第 06、17、18 鏡排在一起。從 00:05.24 看主角收起識別證，00:07.44 看右手指腹捏住左袖，00:09.92 切到窗邊手沖咖啡，後輩抱著文件從主角面前走過。逐格看[捲袖的五個姿勢](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-workwalk.jpg)時，先找指腹和外布相遇的那格，再看袖口、襯衫和扣子有沒有一起往手肘移動。

**兩隻手看起來相穿，先量距離再改姿勢。** 第 28b 鏡從錶面切回三人時，右手食指和左手在畫面上交疊。先量指尖到另一手的距離，再比較正式鏡頭的兩手輪廓，最後從食指第一個指節沿指尖看出去。這三步分別確認有沒有穿模、觀眾能不能看清楚、角色到底指向哪裡。只把兩手拉開，還是可能讓人看不懂他在提醒時間。

**歌詞也會遮住動作。** [第 28b 鏡看錶](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-dial.json)原本連續 20 格都看見兩手交疊。先把右腕從左掌下方帶過來，食指對準分針軸。在原機位重驗，兩手已經分開，右手下緣卻到了第 690 至 719 列。錶面特寫切回來時改用稍寬的三人景，讓手勢留在雙語歌詞上方。驗收要看交付的成片，包含字幕和前後兩個剪接點。

**動作做完以後多播半秒。** 看錶時兩手已經分開，但在收手的[第 84 格](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-lower.json)，試拍的右手有 20 個頂點進入桌板。把手腕下繞的幅度收小，往側面多走一點，重查兩隻手、指甲、兩套袖管和手錶。改角色與道具的相對動作時，保留本來出錯的那格當作測試案例。

**看手錶時，分開驗兩隻手。** 第 12 鏡和第 28b 鏡都在左手戴錶。先看左邊袖管和裡布怎麼避開錶帶，再回頭看右手食指舉高、指向錶盤時，手腕有沒有落在白色袖口裡。[第 12 鏡第 89 格](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-point.json)白袖口內緣到手腕的最大取樣間距從 17.3 毫米縮到 8.8 毫米。這部分靠重裁右袖，左側維持捲袖動作。

**換成棉衫，再量一遍。** [第 24 鏡第 49 和 93 格的對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-knit.jpg)裡，主角抬起來的是左手。主角把髮絲轉到眼前時，白色羅紋袖口和外層之間多了一道暗縫。直接套西裝留給厚裡布的空間，縫仍很寬。這件棉衫另外量 34 個姿勢，再驗兩版各 116 格。[第 93 格的資料](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-mirror.json)顯示，內圈到手腕的最大取樣間距從 17.0 縮到 10.7 毫米。保留袖口裡面自然形成的陰影。

[看錶和高舉右手的五處對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-watch.jpg)把三個容易錯過的位置放在一起。第 42 格先看畫面左邊後輩的淺色外套，再看主角左手錶帶。第 89 和 108 格改看主角的右手和肩頭。左欄標明來源，區分上一版成片和這一輪校正前的試拍。

**袖口太空，先看手背彎起來時另一側還有多少空間。** 第 17 鏡的白襯衫袖口，原本最寬的地方離手腕超過 18 毫米，最窄處卻只剩 3.5 毫米。沿圓周分 17 區，取整段動作每一區最窄的時刻決定收多少。手掌翻過去，袖口仍要貼著手腕走。這個方法也用在第 07 鏡遞卡片的特寫。[看兩個近景的量法和數據](kanpai/blender/anime/casting/quest/motionlab/sweep.md#袖口一邊很空時先量另一邊)。

**白袖合身，外套仍會露出黑洞。** [第 17 鏡第 56 格的對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-outer.jpg)裡，手腕到白襯衫的距離已經改過，深色西裝到白袖口卻還有一邊空了 18.6 毫米。讓外套、裡布和三顆袖扣一起收，最寬處縮到 8.7 毫米，最窄處仍有 1.08 毫米。下次拍捲袖，先看被拉的那隻手，再看拉袖子那隻手的袖管。[兩個動作的整段驗證](kanpai/blender/anime/casting/quest/motionlab/sweep.md#縮小白袖口以後再看外套)

### 從落腳看到最後一格

**腳底不滑，還可能像機器人。** 月台趕車的第一次試拍，支撐點每格滑動量不到 0.001 毫米。放大後才看出左腳幾乎整片平著抬起。重做時分開量鞋跟和前掌。第 41 格左腳前掌還在支撐時，鞋跟已離地約 6 公分。第 43 格兩腳都離開月台。第 45 格換右腳鞋跟先落地。這三個時刻連起來看，才能知道力量如何從後腳交到前腳。詳見[趕車的四個量測點](kanpai/blender/anime/casting/quest/motionlab/sweep.md#不滑的鞋也可能踏得很僵)。

**最後要連歌詞一起看。** [月台跑步的鞋底對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-sprint.jpg)能看清蹬地和落腳，舊版全曲的歌詞卻擋住了兩隻鞋。這鏡右下方有空間，兩句歌詞也都在鏡頭內唱完，因此把日文與正體中文一起移過去。看[燒好歌詞的 4.68 秒](kanpai/blender/anime/casting/quest/motionlab/kanpai-sweep-sprint.mp4)，再查[兩行位置與進出時間](kanpai/blender/anime/casting/quest/motionlab/sweep.md#用燒完歌詞的畫面驗腳步)。跨鏡的歌詞要留在同一位置，避免讀到一半跳動。

**鞋跟落地與雪面壓低各有一個時間。** 把這次六段進店、走路、轉身和跑步的 772 格逐格讀回，在第一格標出鞋跟和前掌，後面跟著同一批頂點。雪地的第 48 格，前腳鞋跟下方的鬆雪已經壓低，左鞋到第 49 格才進入承重範圍。這時鞋跟離基準面 0.42 毫米，前掌還有 10.43 毫米。做比較圖要用[這一格的鞋底位置](kanpai/blender/anime/casting/quest/motionlab/sweep.md#跟著同一批鞋底頂點)，別把場景特效的時間當成接觸時間。

**改步態，也要查整個場景怎麼讀取腳步。** 第 30b 鏡換成鞋跟落地再滾到前掌後，鞋底已經著地，腳踝仍高於舊判斷的門檻，雪地程式找不到任何一步。這次從鞋底真正的承重位置推回腳印中心，分開驅動鞋跟和鞋尖壓雪，保留已經壓過的足跡。下次改步幅、鞋厚或鏡頭時間，記得重查[雪地的 12 次落腳](kanpai/blender/anime/casting/quest/motionlab/sweep.md#鞋底接地後才壓出腳印)。

**看片時通過的片段，要能在最後一支 MP4 找回來。** 把每支短片的鏡號和所有補拍批次記在一起。全曲重新接片後，逐格比對短片和全曲裡的同一段，聲音則另與完整原曲比對。這次先用辦公室接跳杯做測試，兩鏡 349 格逐格相同，保留段也沒動。最後仍要按全部指定鏡號重驗一次。

見到一次穿模，就把鏡號、角色、左右側、問題格、前後相鄰格、機位和檢查方式一併留存。下一次換骨架、衣服、鏡位或剪接時間，先重跑這些格，再掃過該鏡完整動作。

## 先分清這三版

| 比較 | 保留了什麼 | 這一步改了什麼 | 怎麼看差異 |
| --- | --- | --- | --- |
| [Stitch](kanpai/blender/anime/stitch/README.md) | CMU 身體動捕與雙骨 IK | 加入 Ultraleap 逐指運動、杯把接觸、裡布與外布，調整女生造型 | [手與杯把](kanpai/blender/anime/stitch/hands.jpg)、[當時的設計比較](kanpai/blender/anime/stitch/design.jpg) |
| [Casting 初版](https://github.com/clarencechien/omnipoc/tree/eff1c8078a68c53bd80b657272aeb7eb2901b780/kanpai/blender/anime/casting) | 曲子、分鏡節拍和動捕來源 | 按六份三視圖重建身型。擬合 MakeHuman 身體、關節和權重，重解動作與服裝。另做可自由擺姿的骨架 | [當時的六人立姿](https://github.com/clarencechien/omnipoc/blob/eff1c8078a68c53bd80b657272aeb7eb2901b780/kanpai/blender/anime/casting/lineup/height.jpg)、[當時的短髮正側背](https://github.com/clarencechien/omnipoc/blob/eff1c8078a68c53bd80b657272aeb7eb2901b780/kanpai/blender/anime/casting/lineup/Bob.jpg) |
| [這次的臉部修訂](kanpai/blender/anime/casting/) | 各自的身高、肩寬、四肢長度與服裝設計 | 調整面頰往前的體積、下巴收尾、鼻翼、眼瞼、唇緣和額前髮流。眼神光、頰色、眼角與嘴角會隨表情改變 | [頭像設定和模型](kanpai/blender/anime/casting/cast.jpg)、[兩人的三種表情](kanpai/blender/anime/casting/expression.jpg) |

**「手碰得到」和「看起來像她」要分開測。** 前者量腕骨離控制器多遠、手指有沒有穿把手。後者把相同鏡位的頭像、半身動作與角色設定並排看。IK 算得精準，仍可能有聳肩、呆視或嘴角過度對稱的問題。

### 怎麼判斷臉有沒有更貼近設定

先比正面微笑時下眼皮的高度和嘴角的轉折，再看側轉時臉頰有沒有擋住遠側嘴角。最後看大笑時上唇、下顎和眼睛是不是一起動。短髮同事的唇緣仍比設定明顯，馬尾同事的瀏海也能看出較大的髮束。這些差距要回到模型或表情控制裡改，單靠提高算圖採樣數無法修正。

[把設定、棚拍和影片放大到相近的臉部尺寸](kanpai/blender/anime/casting/study/close.jpg)，眼角、唇線和牙齒的差別會比全身圖明顯。再看[抬手時的身形](kanpai/blender/anime/casting/study/standing.jpg)。短髮和馬尾各自從棚拍到影片都沿用原本的角色尺寸，但站位、肩胛反應與頭部轉角會影響身形的讀法。[四個瞬間的表情與視線](kanpai/blender/anime/casting/study/exchange.jpg)顯示並排站著時兩人如何看向對方。三維視線方向和觀眾從銀幕感受到的視線可能有落差。

### 先看哪些影片

| 想看什麼 | 影片 | 看片時留意 |
| --- | --- | --- |
| 三鏡更新版 | [雙語全曲](kanpai/blender/anime/casting/quest/motionlab/kanpai-performance-mv.mp4) · [同步對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-performance-sync.mp4) | 河岸提包與停步、生日拍手、離店時的擺臂。上欄是原版，下欄是試拍 |
| 原版全曲 3D | [Quest，3 分 17.60 秒](kanpai/blender/anime/casting/quest/kanpai-quest-3d-small.mp4) · [母版](kanpai/blender/anime/casting/quest/kanpai-quest-3d.mp4) | 36 鏡全動畫。先看[圖像分鏡與成片對照](kanpai/blender/anime/casting/quest/comparison.jpg)，再下載[逐格對照頁](kanpai/blender/anime/casting/quest/screening.html)和影片，一起放在同一個資料夾 |
| 四套角色工具的效果 | [雙人招手，4.08 秒](kanpai/blender/anime/casting/quest/lab/welcome.mp4) · [近景剪輯版全曲](kanpai/blender/anime/casting/quest/lab/kanpai-quest-3d-alt-small.mp4) | 全曲從 00:15.56 看第 03 鏡。對照[八個姿勢](kanpai/blender/anime/casting/quest/lab/timing.jpg)和[四套工具的接法](#四套開源工具怎麼接進角色) |
| 先看四段演出 | [Casting 四段，20.92 秒](kanpai/blender/anime/casting/four.mp4) · [16 個鏡位](kanpai/blender/anime/casting/cuts.jpg) | 看碰杯、敲鍵、舉杯和河岸步態。[把六位演員和設定並排](kanpai/blender/anime/casting/on-film.jpg) |
| 前版四段加圖像分鏡 | [Casting MV，3 分 17.6 秒](kanpai/blender/anime/casting/mv.mp4) | 四段原生 720p 動畫和 32 段圖像分鏡。日文與繁中字幕可開關 |
| 目前的臉與身型 | [暖簾下的笑聲，5 秒](kanpai/blender/anime/casting/study/five.mp4) · [逐格播放器與重建](kanpai/blender/anime/casting/study/) | 先看腳跟和重心。第 41 格切近景，馬尾先笑，短髮才跟著笑 |
| 笑容的先後 | [兩人棚拍，4.64 秒](kanpai/blender/anime/casting/reactions.mp4) · [檢查紀錄](kanpai/blender/anime/casting/reactions.json) | 無聲。第 51 格馬尾笑，短髮還在忍。第 76 格看兩人交換表情 |
| 六人演出 | [Casting 初版的居酒屋，4.64 秒](kanpai/blender/anime/casting/ref/first-cut.mp4) | 原生 1080p，修圓臉型前的第一段。看乾杯時的手腕與視線 |
| 身體和道具接觸 | [Stitch 四鏡，20.92 秒](kanpai/blender/anime/stitch/four.mp4) | 有聲。看舉杯、打字和雪地走路時的重心 |
| 主角的頭形 | [早期轉面與表情，6 秒](kanpai/blender/anime/sculpt/turntable.mp4) | 無聲。看從正面到側面時，嘴角和下巴有沒有跟著變 |
| 關節在什麼位置 | [Atelier 骨架疊圖](kanpai/blender/anime/atelier/bones.mp4) · [同一版四鏡](kanpai/blender/anime/atelier/four.mp4) | 各 20.92 秒。對照肩、肘與手腕如何連起來 |
| 整首歌的節奏 | [Atelier 全曲，3 分 17.6 秒](kanpai/blender/anime/atelier/mv.mp4) | 4 段 3D 加 32 段圖像分鏡，有歌與雙語字幕 |

GitHub 以 Git LFS 儲存影片。從上面的檔案頁選 **Download raw file** 可以取回 MP4。若已照下方步驟以 `GIT_LFS_SKIP_SMUDGE=1` 下載專案，工作目錄裡的影片一開始只是文字指標。要單獨取回 Quest 全曲、雙人招手與近景剪輯版、Casting 演出、五秒試片或 Atelier 全曲，在專案根目錄執行對應的那一行。

```bash
git lfs pull --include="kanpai/blender/anime/casting/quest/*.mp4" --exclude=""
git lfs pull --include="kanpai/blender/anime/casting/quest/lab/*.mp4" --exclude=""
git lfs pull --include="kanpai/blender/anime/casting/four.mp4,kanpai/blender/anime/casting/mv.mp4" --exclude=""
git lfs pull --include="kanpai/blender/anime/casting/study/five.mp4" --exclude=""
git lfs pull --include="kanpai/blender/anime/atelier/mv.mp4" --exclude=""
```

下載 Quest 後，可在專案根目錄用 `python3 kanpai/blender/anime/casting/quest/release.py` [驗證檔案](kanpai/blender/anime/casting/quest/README.md#下載檢查與剪輯表)。只下載小檔時，在命令最後加 `--small-only`。

### 手腕已經到位，還要檢查什麼

[五秒試片](kanpai/blender/anime/casting/study/)的第一次排練，腕骨和指節都有接上，手背卻會擦進裙子。開場第 1–12 格，短髮同事的右手碰到了裙襬上半部。馬尾同事的左前臂在第 26–107 格也有部分穿進捲袖。只檢查腕部目標會漏掉這兩個問題。可以下載[修正後的 Blender 工程](kanpai/blender/anime/casting/study/five.blend)，按照[時間軸標記](kanpai/blender/anime/casting/study/STAGE.md)逐格看。

1. 先改[手腕路徑](kanpai/blender/anime/casting/study/five.py)。按照重心和抬手的幅度，給短髮的右手最多 24 mm 的側向空間，讓手掌從裙子外面經過。抬高手腕一點，保持肘部微彎。
2. 讓馬尾抬手時的前臂稍微往前，捲袖使用[既有的表面接觸修正](kanpai/blender/anime/casting/contact.py)，在加上布料厚度前替前臂留出空間。
3. 用 [Blender 的實際表面](kanpai/blender/anime/casting/study/inspect_five.py)逐格測手、袖子和衣片。這次 125 格、48 組配對共 6,000 次[檢查](kanpai/blender/anime/casting/study/five.json)都通過。最後打開[檢視器](kanpai/blender/anime/casting/study/five_player.html)看 1.00 秒的抬手弧線和 2.04 秒的袖口，關掉骨架再看一次。

## 左手練習

做一次伸手、停住、收回。先用 Blender 內建的 Rigify 自動產生骨架，再讓同一個目標動作驅動《乾杯》的短髮同事 Bob。這個練習只要 **Blender 4.3.2 和 Git**。Rigify 是練習用的另一套骨架，四鏡成片使用專案的骨架。

![實際骨架位置投影。Rigify 起始展臂，Bob 起始垂手。第 20 格兩人的腕點相對肩部到達同一位置，手肘仍有各自的彎曲角度。](kanpai/blender/anime/casting/study/reach.svg)

圖中的點取自 Blender 算完約束後的骨架。從正面看，Rigify 的手腕幾乎只往身體中間移。換到側面才看得出它向前伸了多少。檢查動作時至少看兩個方向。

### 取得程式

以下是 Bash 指令。把 Blender 加到 PATH，或把 `blender` 換成它的完整路徑。已有這個分支的人，從專案根目錄執行 `cd kanpai/blender/anime`，再從設定 `work` 那行接著做。

```bash
GIT_LFS_SKIP_SMUDGE=1 git clone --depth 1 --single-branch --branch codex/kanpai-native720 https://github.com/clarencechien/omnipoc.git
cd omnipoc/kanpai/blender/anime
work="$(mktemp -d "$HOME/kanpai-practice.XXXXXX")"
printf '%s\n' "$work"
blender --version
```

後面指令在同一個終端機接著做。輸出都在上面印出的新資料夾。

### A　從空場景試 Rigify

```bash
blender -b --factory-startup --python-exit-code 1 -P casting/study/ik_example.py -- "$work/Rigify-reach.blend"
```

用 Blender 打開 `Rigify-reach.blend`，選 `rig` 進入 **Pose Mode**，拖到第 20 格。移動 `hand_ik.L`，看左臂如何彎曲。這份檔只有骨架，適合先學會看控制器。腳本會在當次 Blender 背景程序啟用 Rigify、建立 Basic Human 樣板、產生控制骨架，不會儲存偏好設定。若安裝包沒有 Rigify，可以直接做 B。

### B　換成有臉和衣服的角色

```bash
blender -b --factory-startup --python-exit-code 1 -P casting/rigs.py -- "$work/rigs" Bob --check
blender -b --factory-startup --python-exit-code 1 -P casting/study/ik_example.py -- "$work/Bob-reach.blend" --pose "$work/rigs/Bob.blend"
```

`rigs/Bob.blend` 保留立姿。`Bob-reach.blend` 有動作。要換人，用 `Pony`、`Lead`、`Junior`、`Senior` 或 `Host` 取代指令中的 `Bob`。拿掉第一行的 `Bob` 會建立六人。再做一次時為練習另取新檔名。

1. 第 **1** 格看放鬆的手。第 **20** 格看手腕是否到位。第 **30** 格仍停在同一點，第 **51** 格回到原位。
2. 在 Pose Mode 選 `Reach Wrist.L`，G 移動手、R 轉掌心。再移動菱形 `Pole Forearm.L`，讓手肘稍微朝外。看正面也看側面。
3. 選骨架物件 `Skeleton | Bob`，在 **Object Properties → Custom Properties** 調 `smile`、`cheek`、`look_x`。試著讓眼神早於手移動，手到位後再笑。更多操作見[擺姿說明](kanpai/blender/anime/casting/POSING.md)。

### 兩套骨架怎麼接同一段動作

**IK** 是先給手腕或腳踝一個目標，反推上游關節。**FK** 是從父骨逐節旋轉。**Pole** 用來指定肘或膝彎向哪一邊。控制骨供人操作，變形骨經由權重帶動模型。兩者的名字和數量可以不同。

| 左臂用途 | Rigify Basic Human | 《乾杯》擺姿骨架 |
| --- | --- | --- |
| 下指令給誰 | `hand_ik.L` | `Reach Wrist.L` |
| 量肩、肘、腕的位置 | `DEF-upper_arm.L`、`DEF-forearm.L`、`DEF-hand.L` 的頭端 | `Arm.L`、`Forearm.L`、`Wrist.L` 的頭端 |
| 開啟 IK | `upper_arm_parent.L` 的 `IK_FK = 0` | 骨架物件的 `Wrist_ik_L = 1` |
| 固定臂長 | 同一控制骨的 `IK_Stretch = 0`，再關閉 `MCH-forearm_ik.L` 兩條 IK 約束的 `use_stretch` | [rigs.py](kanpai/blender/anime/casting/rigs.py) 的 `use_stretch = False` |

兩邊的 IK 開關方向恰好相反。交接動作前先把手移開一點，看讀取的變形骨有沒有跟上，再開始寫關鍵格。

[可執行範例](kanpai/blender/anime/casting/study/ik_example.py) 量每一副骨架自己的肩到肘、肘到腕距離，加起來當作臂長。兩套骨架均朝向 −Y，角色左方是 +X，向上是 +Z。伸手目標在骨架座標中為 `肩 + 臂長 × (0.41, −0.57, −0.42)`。用 `convert_space` 把目標轉入控制骨的局部座標後，只給控制器的位置插入關鍵格。這樣換一位較矮的角色也能做相同幅度的動作。

### 手腕到位，手臂還會縮短嗎

會。這次在 Blender 4.3.2 的 Rigify Basic Human 上，只把 `IK_Stretch` 調為 0 時，腕點已經很準，但前臂仍會縮短。從 [Rigify 的四肢程式](https://github.com/blender/blender/blob/v4.3.2/scripts/addons_core/rigify/rigs/limbs/limb_rigs.py#L681-L708)可以看到，這個屬性控制目標的距離限制，求解器另有伸縮開關。範例只關閉左前臂的兩條 IK 約束伸縮，分別管使用和不使用 Pole 的情況。

| 51 格的測試 | 腕骨到目標的最大距離 | 上臂或前臂相對第 1 格的最大長度變化 |
| --- | ---: | ---: |
| Rigify 只改 `IK_Stretch` | 0.057 mm | 5.840 mm |
| Rigify 再關閉約束伸縮 | 0.007 mm | < 0.001 mm |
| Bob 原生 IK | 0.027 mm | < 0.001 mm |

腳本存檔前和重開後各量 51 格，輸出兩行 `IK CHECK`。每格量腕點與兩段臂長，四個關鍵格另比對起點或終點。這個小測試只驗左臂跟隨，不含動捕、握杯、手指接觸或動態布料。以上數值來自這段指定路徑，換成別的骨架、單位或不可達的目標，誤差會不同。

## 真人抬手練習

**先看短髮同事第 25 格。** 手腕已經在最高點，照真人臂長等比縮放的肘點，和按 Bob 的骨長重解後的肘點，仍相差 **7.6 公分**。換成主角 Lead，這一格相差 **10.6 公分**。從正面看很難察覺，轉到側面就清楚了。

下載 [手臂對照練習](kanpai/blender/anime/casting/study/arm.html)，在本機瀏覽器打開即可，不需要裝 Blender。從 GitHub 檔案頁按「Download raw file」取得完整檔案。先拖動格號，再切換七副骨架。轉動 Pole 時，手腕留在原處，手肘會繞著肩到腕的連線轉。按「回到動捕方向」可回到 Blender 的求解結果。

這裡有兩個容易混淆的距離。**7.6 公分**是兩種方法得到的肘點差異。**0.044 毫米**才是 Bob 全段手腕離指定目標的最大誤差。兩者可以同時成立。片中握杯還需要桌面、杯把和手指接觸，單看腕點不夠。

### 在 Blender 重新做一次

沿用[左手練習](#左手練習)建立的 `work` 和 `rigs/Bob.blend`。這次讓兩套控制器各讀一次 [CMU 22_13](kanpai/blender/anime/mocap/clips.json) 的遞飲料與喝飲料片段。專案裡有[關節位置](kanpai/blender/anime/mocap/centres.npz)，不需要另抓 BVH。

```bash
blender -b --factory-startup --python-exit-code 1 -P casting/study/mocap_reach.py -- "$work/Rigify-cmu.blend"
blender -b --factory-startup --python-exit-code 1 -P casting/study/mocap_reach.py -- "$work/Bob-cmu.blend" --pose "$work/rigs/Bob.blend"
```

在時間軸看第 1、25 和 46 格。選手腕控制骨看位置與方向的關鍵格，再看 Rigify 的 `upper_arm_ik_target.L` 或 Bob 的 `Pole Forearm.L`。兩個控制器要一起看，才能解釋肘往哪裡彎。

[抬手程式](kanpai/blender/anime/casting/study/mocap_reach.py)只做三件事。

1. **保留時間。** 從去掉 T 姿勢的 120 Hz 資料取第 0–216 筆，每個剪輯格前進 4.8 筆。碰到小數，用相鄰兩筆線性插值。第 1 到 46 格的取樣時間相隔 1.8 秒。
2. **保留方向。** 用原始的左肩、左肘和左腕，求手腕相對肩膀的位置。以真人臂長為單位，再乘上角色自己的臂長。把肘點投影到肩腕軸上，從投影點往原始肘點的方向就是 Pole 的方向。
3. **保留角色骨長。** 每副骨架各自解算。Bob 的上臂約 20.1 公分、前臂 21.0 公分，Rigify 樣板則約 28.9 和 26.3 公分。即使整條手臂縮到同樣長，肘在中間的位置仍然不同。

腳本存檔前與重開後都會印出 `CMU CHECK`。這個練習固定肩膀，只轉左臂。掌心方向由前臂彎曲平面和原本的手腕姿勢估計，沒有瓶子、指節動捕或服裝碰撞。對照練習內的 0° 資料由 [pole_data.py](kanpai/blender/anime/casting/study/pole_data.py) 讀取 Blender 求解後的骨架。轉動角度只用來觀察肘彎方向，沒有施加人體活動限制。

## 換成自己的模型

從一個角色、一個道具、一個短動作開始。先決定要沿用哪一套骨架，再做服裝和細髮。下列做法可以用在新角色，不必搬整個 MV 工程。

| 你已經有的東西 | 建議先重用 | 你還要做的工作 |
| --- | --- | --- |
| 只有角色圖 | [MakeHuman 的基礎人體、關節與蒙皮權重](kanpai/blender/anime/casting/SOURCES.md#makehuman) | 用正側背圖對準輪廓，重配身高、臂長、肩、髖與手掌。重做角色的臉、髮和服裝 |
| 有自己的網格，沒有骨架 | Blender 隨附的 [Rigify Basic Human 樣板](https://github.com/blender/blender/blob/v4.3.2/scripts/addons_core/rigify/metarigs/Basic/basic_human.py) | 先移動樣板關節，再產生 rig，最後綁網格、修權重。要獨立手指可改用完整 Human 樣板 |
| 已有可用的 FK 骨架 | Blender 的 IK 約束與 Pole。參考 [make_ik](kanpai/blender/anime/casting/rigs.py) 或 [Rigify 手臂實作](https://github.com/blender/blender/blob/v4.3.2/scripts/addons_core/rigify/rigs/limbs/arm.py) | 按現有父子層級增設控制器。保留原本的綁定姿勢與權重，先試一邊 |
| 已綁好的外部角色 | 原本的手、腳、視線控制器 | 找出對應的控制骨與變形骨，校正單位、前向軸和靜止姿勢。先停用會搶同一個關節的第二套 IK |

### 路線一　用 Rigify 綁新的網格

1. **準備基準姿勢。** 在副本裡確認人物身高、腳底平面和左右方向。未綁定的網格先套用旋轉與縮放。肘、膝微彎，使彎曲方向清楚。已經綁好的角色先保留原本的物件變換。
2. **配骨。** 在 Blender 的偏好設定啟用 Rigify。加入 Armature 裡的 Basic Human 或 Human Meta-Rig。切到 Edit Mode，用正面和側面把肩關節放在上臂旋轉中心、肘放在彎折處、腕放在掌根、髖放在腿根。正面對上後從側面看，通常還要把肘往後、膝往前調。
3. **產生控制器。** 在 Object Mode 選樣板，從骨架資料屬性執行 Generate Rig。留下 metarig 供下次修改，動畫操作新產生的 rig。先確認左右手腳與 Pole 的方向，再綁定角色。
4. **蒙皮。** 先選身體、最後選生成的 rig，以 Armature Deform → With Automatic Weights 起步。確認 Armature 修改器指到 rig，頂點群組對應變形骨 `DEF-*`。把手舉過肩、彎肘、轉腕、深蹲。腋下被拉成尖角時，先檢查關節中心，再修肩胸與上臂交界的權重。
5. **換進範例。** 複製 [ik_example.py](kanpai/blender/anime/casting/study/ik_example.py)，在 `posing()` 對應你的骨架物件與 IK 開關，回傳「控制器、肩、肘、腕」四個名字。若面向 +Y，先轉換目標方向。若物件縮放不為 1，量誤差時用 `matrix_world` 把兩點轉到世界座標。示例的 `--pose` 預設只辨識本專案的空白擺姿檔。

### 路線二　替現有 FK 手臂加上 IK

最短的實作是「上臂 → 前臂 → 手掌」。在 Edit Mode 把不參與蒙皮的目標骨放在腕點，另一根 Pole 骨放在肘彎向外延伸的位置。兩者都要能獨立移動，不能掛在正被自己驅動的手腕下。回到 Pose Mode，在前臂加 IK，指定兩根控制骨，Chain Length 設 2，關閉 Stretch。手掌要跟著轉時，再把控制器的旋轉交給手掌。

《乾杯》的手臂多了一根分攤前臂扭轉的 `Twist`。所以約束掛在 `Twist` 上、Chain Length 是 **3**，鎖住這根骨的 IK 轉軸。腿是大腿和小腿，Chain Length 是 **2**。在 [ctrlbones 與 make_ik](kanpai/blender/anime/casting/rigs.py) 可以看到如何算 Pole 的位置和角度。假如還沒移動控制器，手臂就先扭轉，請先校正骨骼局部軸向（Bone Roll）和 Pole Angle。

要切換 IK 與 FK，先把將要啟用的控制器對齊當前姿勢，再切換影響值、寫入關鍵格。直接把權重從 1 拉到 0 可能讓手跳回原本的 FK 姿勢。

### 路線三　沿用《乾杯》的基礎網格

[三視圖](kanpai/blender/anime/turn/refs/)先決定骨架與輪廓，[頭像稿](kanpai/blender/anime/atelier/references/heads.png)決定五官，[表情稿](kanpai/blender/anime/casting/ref/expressions.png)決定笑時怎麼動。以 [sizing.py](kanpai/blender/anime/casting/sizing.py) 的 Bob 為例，身高 1.625 m，髮頂和鞋底在第 19 與 1005 列。每像素對應 `1.625 / (1005 − 19)` 公尺，頭身比約 `(1005 − 19) / (207 − 19) = 5.24`。側面圖提供深度。這些尺寸只用在造型，透視鏡頭另算。

- [fit.py](kanpai/blender/anime/casting/fit.py) 使用 MakeHuman 的 `base.obj`、`default.mhskel` 與 `default_weights.mhw`，重分配關節和權重，再用 libigl 的 ARAP 讓肩肘等區域盡量保住局部形狀。專案已提供[擬合結果](kanpai/blender/anime/casting/data/fit.npz)，照上面的 B 建角色可離線完成。
- [bones.py](kanpai/blender/anime/casting/bones.py) 依尺寸建立 51 根變形骨，含左右手共 30 根指骨。[actor.py](kanpai/blender/anime/casting/actor.py) 用頂點權重和保體積蒙皮帶動網格。自由擺姿版再加四個目標和四個 Pole，共 59 根。
- 要換身材，先在副本改一個現有角色，重做擬合、手掌握點與版型，再重算接觸和動作。只換立姿圖不會更新骨架。新增第七人還要補頭形、髮型、衣服、動作與攝影機配置。目前沒有輸入一張圖就自動得到完整角色的功能。

想單獨研究擬合，可在安裝[完整環境](kanpai/blender/anime/casting/BUILD.md#環境)後執行以下命令。結果會放進工作目錄供比較，保留專案內現有的六人模型。

```bash
python3 casting/fit.py "$work/makehuman" --download --output "$work/fit-test"
```

## 接上真人動捕

**先拿動捕的節奏，再把接觸點交給 IK。** 以 28d 舉杯作例子，肩線與重心來自表演，杯子何時碰到、掌根離杯把多遠，則取決於場景和每個人的手型。

1. **選動作。** [八段 CMU 素材清單](kanpai/blender/anime/mocap/clips.json)含傳飲料、喝飲料、交談、打字和走路。先選其中一段，記下幀率、單位、站姿與左右手。[retarget.py](kanpai/blender/anime/mocap/retarget.py) 和 [capture.py](kanpai/blender/anime/casting/capture.py) 可沿用已選好的片段與時間。新 BVH 要另配來源骨名、靜止姿勢和取樣時間。
2. **先轉髖、胸、鎖骨。** 把動捕骨頭相對靜止姿勢的旋轉換到角色的局部座標。校正 A 姿勢與 T 姿勢的差異，位移按比例換算。腳踩地的時間先固定，手部再解。手過遠時讓胸和鎖骨帶著肩膀往前。
3. **再解手腕與手肘。** [blocking.py](kanpai/blender/anime/casting/blocking.py) 先決定肩點、腕點和肘方向，再用 [joints.triangle](kanpai/blender/anime/casting/joints.py) 依角色的兩段臂長求肘點。這裡的 Pole 參數是方向向量，Blender 的 Pole Target 則指向場景裡的目標骨。若手完全打直，稍微收回腕點，避免彎曲方向突然翻面。
4. **最後合手指。** [Ultraleap 範例](kanpai/blender/anime/stitch/recording.py)提供雙手各 15 條局部指節旋轉，共 2.8 秒，六人共用。空手可保留張合，握杯則先對準[杯把](kanpai/blender/anime/casting/grip_fit.py)，再給[各節手指](kanpai/blender/anime/casting/handpose.py)少量動捕變化。打字另量[按鍵行程](kanpai/blender/anime/casting/key_fit.py)。這段資料沒有六人各自的完整動捕。
5. **烘焙動作。** [performer.py](kanpai/blender/anime/casting/performer.py) 將結果寫回局部骨骼關鍵格。這就是成片和自由擺姿檔的分界。改了擺姿檔不會更新電影。要重拍應更新來源動作或接觸目標，依序重建動作、布料和髮絲。

## 哪些工具值得用

**當前最值得先做的是修袖山和拍手接觸。** 同一幀改一件事，才分得出骨架、布料和表面紋理各自的影響。以下優先順序針對《乾杯》的現有角色和鏡頭。

| 畫面問題 | 工具與用途 | 本片的判斷 |
|---|---|---|
| 西裝肩膀和上臂有一圈凸起 | [袖山與袖窿](kanpai/blender/anime/casting/armscye.py)、[蒙皮](kanpai/blender/anime/casting/actor.py)、[雙層布料](kanpai/blender/anime/casting/drape.py) | **先修形狀。** 同一姿勢下，蒙皮階段已出現凸起。[袖山修正](#肩膀和拍手先修哪裡)收窄了輪廓，手臂骨長和袖窿保持不變。 |
| 拍手像兩片板子同時開合 | [原拍手控制](kanpai/blender/anime/casting/quest/celebrate.py)、[手掌網格檢查](kanpai/blender/anime/casting/quest/inspect_applause.py) | **先改表演。** 一手主拍，一手承接。分開控制開度、速度、接觸後讓位及回彈，連手指一起查穿模。對掌時的遮擋會讓單機位動捕漏掉接觸細節。 |
| 多人走路互踩、手掌滑出提把 | [Conceptual Smooth Rigging](#用-conceptual-smooth-rigging-檢查接觸) | 用本片網格檢查同一時刻的接觸，並從另一個角度重看。 |
| 走路換腳太突然，或要從走路轉成小跑 | [Gait Motion](#gait-motion-對走路有幫助嗎) 提供接地時機與走跑切換範例 | **先試讓後腳多留一格。** 第 23 鏡保留原步幅和提包，在六次換腳時多出雙腳支撐。移植整段腿部動作再鎖腳，小腿單格最大轉角會從 8.7° 增到 18.7°。 |
| 走路擺臂與收步 | [MotionBricks SOMA](https://github.com/NVlabs/motionbricks/blob/54fc563aeaaf819a753d72cc9fdc6713989cdd43/docs/soma_model.md) | **值得用在上半身插補。** 六段試演的上臂單格最大轉角都比只做動作校正小。小腿的同一個指標反而都略高，著地和停步仍交給腳底約束。 |
| 從自己的影片取動作 | [RGB MoCap](https://github.com/toyxyz/toyxyz_RGBMocap/blob/02d07f104cec54d2896d242fb2f6acb262263ecd/README.md) 搭配 [GEM-X](https://github.com/NVlabs/GEM-X/blob/4aef1452e5df171deff4f293c08e643eb450981e/README.md) | **取節拍有用。** [第 27 鏡三次拍點](#gem-x-能找對拍點嗎)全抓到，開合幅度偏小。配合角色的肩寬和 IK 才接近原動作。輸出 BVH 和從影片解出骨架是兩個步驟。 |
| 西裝反光平坦、襯衫和針織衫看起來一樣 | [NVIDIA SimReady Materials](https://github.com/NVIDIA-Omniverse/PhysicalAI-SimReady-Materials/releases/tag/v0.2.0) | **西裝近景值得用。** 從 13 款布料選了 Oxford、Wool Fuzzy 和 Cotton White，分給西裝、針織衫與襯衫。用[裁片座標](kanpai/blender/anime/casting/quest/motionlab/textiles.py)讓織紋跟著衣服動。[同姿勢的四組對照](#布料換到正片裡差多少)裡，針織衫的原材質反而更容易看出織紋。 |
| 打招呼、對望、手型生硬 | [Humanoit、Handcraft](#四套開源工具怎麼接進角色) | **特寫有用。** 第 03 鏡用前者控制眼神，後者提供 64 組手勢。空手可以換指形，握杯和拍手仍需量測實際接觸。 |
| 頭髮成塊、身形偏離設定圖 | [Mesh2Hair、charbaby](#怎麼分辨是哪一項起作用) | **局部有用。** 試拍採用髮絲與輪廓擬合模組。髮根分區、肩線和裁片需要先定好。保留原來的骨長與關節，避免為了貼合單張投影改壞側面。 |
| 轉腕時變細，或換骨架後雙手對不準 | [Google GNM Body](#google-gnm-可以幫哪一段) | **適合核對骨長和學習分段扭轉。** 片中已有保體積蒙皮和前臂扭轉骨。測試後保留六人的骨長，校正動作時用 IK 固定手掌。 |
| 閉眼和開口時機難判斷 | [GNM Head、OpenXR Head 和 GLR Small](#動畫裡的眨眼能讀回來嗎) | **校正後適合檢查表演。** 211 格中有 39 格達到閉眼門檻，抓到 38 格，多報 6 格。若要[讓真人表演帶動眉眼](#用臉部表演帶動眉眼)，還要做左右控制分離和重定向。 |

找 NVIDIA 的布料工具時，先看要改哪一層。**布面紋理和反光**選 SimReady Materials。**遊戲裡衣服的變形和碰撞**可評估 [NvCloth](https://github.com/NVIDIAGameWorks/NvCloth)，這部片已有雙層解算器，為了換布紋不需要移植它。[RTXCR Material Library](https://github.com/NVIDIA-RTX/RTXCR-Material-Library) 提供皮膚次表面散射與毛髮著色，[NVlabs/Fabrics](https://github.com/NVlabs/Fabrics) 用於機器人控制。後三者都沒有用在這次試拍。

### 肩膀和拍手先修哪裡

[![第 27 鏡右肩，原版、修袖山與換牛津布貼圖](kanpai/blender/anime/casting/quest/motionlab/kanpai-shoulder.jpg)](kanpai/blender/anime/casting/quest/motionlab/kanpai-shoulder.jpg)

下載[五層滑動對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-shoulder.html)後用瀏覽器開啟。這是第 27 鏡第 185 格，保留原拍手姿勢，另架一台近攝相機。選「調整袖山」，拖曳分界線看肩頭到上臂的弧度。再選「換上 Oxford」，看反光和織紋。兩邊的肩線重合，因為換材質時共用同一份網格。

**肩膀先調袖型。** 用肩肘連線當軸，量 18 個姿勢的右袖外側。袖山區域每格最大半徑的平均值從 54.36 降到 49.35 mm，袖窿縫合位置保持不變。這是[這件西裝的試衣紀錄](kanpai/blender/anime/casting/quest/motionlab/fit-check.json)。換人時依該角色的肩寬和上臂重算，避免把固定的縮小量套到所有人。

**拍手先調哪隻手主動。** 第 27 鏡的主角在拍合前 4 格，右腕平均移動 64.15 mm，左腕移動 32.60 mm。左右手分別負責主拍與承接，再加上讓位、回彈和手指的時間差。這段[拍手控制](kanpai/blender/anime/casting/quest/motionlab/applause.py)沒有使用 GEM-X。五鏡共檢查 3,223 個角色影格，左右手外露網格和各自的自交檢查均無命中。181 次完整拍合的最近距離估計上界落在 0.51 至 0.68 mm。可查[逐次拍合紀錄](kanpai/blender/anime/casting/quest/motionlab/clap-check.json)、[桌面與鄰座檢查](kanpai/blender/anime/casting/quest/motionlab/service-check.json)及[重做方法](kanpai/blender/anime/casting/quest/motionlab/README.md)。

看[原版與試拍版的拍手對照，9.16 秒](kanpai/blender/anime/casting/quest/motionlab/kanpai-clap.mp4)。前 4.36 秒按原速播放，後段以三分之一速度重播。注意右欄第 125 格，右手主動拍向左手。畫面下方的曲線量手腕與四格前位置的直線距離，這一格右腕移動約 75 mm、左腕約 12 mm。這支分析片無聲，便於慢放。左右欄是原版和改拍版，下一段的時間統計另用改拍過程中的自由拍手試演作基準。

**已有音樂可以先對拍。** 在第 27 鏡的原曲中，主要脈動約每 0.58 秒一次。把主角的 11 次拍合移到選定的音樂起音，快拍時縮短揮手距離，其他四人的節奏不動。相對於先前自由拍手的試演，拍合格距最近起音的平均時間差從 80 降到 10 毫秒，手腕單格最大位移從 41.98 降到 32.63 mm。這是[用同一段音樂選拍點並核對的結果](kanpai/blender/anime/casting/quest/motionlab/beat-check.json)，用來查剪輯同步。動作是否自然仍要看回放。

**換了拍手動作要重新試衣。** 在第 27 鏡[新版全部 290 格](kanpai/blender/anime/casting/quest/motionlab/fit-applause.json)各做兩次布料模擬。逐格用完全相同的姿勢比較有無修袖山，右袖外側平均最大半徑從 53.36 降到 49.92 mm，左袖從 54.11 降到 50.40 mm。兩側每一格都有縮小，袖窿接縫未移位。這項量測檢查上臂輪廓，完整衣服仍須查內裡、腋下、手肘與桌面。

### 舉杯時鼓起的是肩膀還是袖子

先拿[修肩前的雙語片段](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-exchange-lyrics.mp4)找問題，接著看[新版肩胛和袖根](#讓袖山跟著肩胛轉動)。以下四欄沿用原版的動作和裁片。

[![男主角第 1 格和第 57 格的右肩，依序看人台、蒙皮、雙層布料與修形](kanpai/blender/anime/casting/quest/motionlab/kanpai-shoulder-28d.jpg)](kanpai/blender/anime/casting/quest/motionlab/kanpai-shoulder-28d.jpg)

**先看下排第二欄。** 在[居酒屋第 28d 鏡](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-exchange-lyrics.mp4)的第 57 格，男主角右臂抬到最高。碰撞用人台的肩頭有一段緩坡。換上只受骨架帶動的西裝，肩頂和上臂之間已出現 V 形凹口，腋下鼓出一塊。模擬後凹口變淺，細皺卻變多。最後修形抹平小皺摺，仍看得出袖子像接上去的。

在同一個側面視角，從肩關節上方到上臂中段，把輪廓兩端連成直線。男主角的肩線往下凹了多少？人台約 14 毫米，西裝蒙皮後約 40 毫米，布料模擬後約 30 毫米，最後修形後約 28 毫米。這是用來比較外形的投影距離，衣服有多厚、身體有沒有穿出來要另外量。

[六人拆解圖](kanpai/blender/anime/casting/quest/motionlab/kanpai-shoulder-six.jpg)各取持杯側上臂相對胸口抬得最高的一格。後輩的西裝和男主角很像。前輩和店長要另外看袖根的圓弧。兩位女生的蓬袖與針織衫有自己的布量，不適合照西裝的幅度收窄。第一欄顯示原片隱藏的人台，其他三欄用顏色分開衣身和袖子，保留修形前後的表面，省略細分、布厚和裝飾。

**為什麼抬手才出現？** [袖子接到衣身的第一圈](kanpai/blender/anime/casting/armscye.py)沿用[胸口與鎖骨的權重](kanpai/blender/anime/casting/actor.py)。往下才逐漸跟著上臂轉。手放低時兩邊方向相近，抬起時大部分轉角集中在這一小段布上。[這裡拆解的舊版骨架](kanpai/blender/anime/casting/bones.py)用[鎖骨和胸廓帶出肩帶動作](kanpai/blender/anime/casting/quest/motionlab/grip_motion.py)，當時沒有獨立的肩胛骨控制。後續的[逐鏡修正](#先查哪一層出了錯)已在原骨架加上左右肩胛。骨頭的端點接得上，袖子依舊可能折成尖角。

檢查時先固定杯把、手腕和鏡位，關掉布料看抬手過程，再開布料看哪裡被擠皺。若第二欄已經有凹口，先調整袖根的權重過渡，讓上臂抬到不同高度時各有合適的肩頭和腋下形狀。最後重算布料，回原機位檢查抬起和放下時是否跳動。[查看分層量測與重做方法](kanpai/blender/anime/casting/quest/motionlab/README.md#拆開舉杯時的肩線)。這份拆解保留了原版舉杯的動作。

### 讓袖山跟著肩胛轉動

[![同一格看六人的肩線和腋下，淺綠是袖子，藍色是衣身](kanpai/blender/anime/casting/quest/motionlab/kanpai-lift-studio.jpg)](kanpai/blender/anime/casting/quest/motionlab/kanpai-lift-focus.mp4)

**先固定接觸，再改肩膀。** 每個人持杯側多一根肩胛控制骨。手往上舉時，鎖骨帶著肩點往前、往上，肩胛跟著上旋。手收回時肩膀晚一點落下。把腕點和杯把留在原位，從新肩點重新解出手肘。男主角第 57 格的肩點相對胸廓從抬高 10.04 mm 變成 23.38 mm，杯把留在原位。

**試著只看袖山和腋下。** 原本抬手時，布料在很窄的一圈裡轉得太快。把袖子第一圈留在縫線上，讓接下來幾圈先跟肩胛、再逐漸跟上臂。西裝和蓬袖保留不同的圓弧，針織衫的腋下沿著手臂方向收進去。每次修完重算內外兩層布。若衣身透出來，回去調整內層裁片。

[![前輩第 71 格同一個肩頭，左邊有襯衫穿出，右邊由酒紅色外套遮住](kanpai/blender/anime/casting/quest/motionlab/kanpai-lift-shirt-check.png)](kanpai/blender/anime/casting/quest/motionlab/kanpai-lift-shirt-check.png)

前輩第 71 格。左邊是 960 × 540 試拍的局部放大，右邊是 1280 × 720 正式版的原尺寸裁切。白斑來自內層襯衫，收進肩側裁片後再沿同一條相機射線檢查。

男主角第 57 格的肩線凹口由 28.08 mm 降到 9.94 mm，腋下輪廓鼓起量由 12.29 mm 降到 5.98 mm。這些數字來自固定方向的投影。手臂朝鏡頭伸時，杯子、手肘和衣服會互相遮住，單靠正片很難量出差別。先看[對照圖原尺寸](kanpai/blender/anime/casting/quest/motionlab/kanpai-lift-studio.jpg)，再用[逐一慢放](kanpai/blender/anime/casting/quest/motionlab/kanpai-lift-focus.mp4)和[原速片段](kanpai/blender/anime/casting/quest/motionlab/kanpai-lift-28d-lyrics.mp4)檢查抬高和放下的節奏。

[肩帶與 IK](kanpai/blender/anime/casting/quest/motionlab/lift_motion.py) · [袖根權重和裁片](kanpai/blender/anime/casting/quest/motionlab/lift_sleeve.py) · [六人量測與 CPU 重拍方法](kanpai/blender/anime/casting/quest/motionlab/README.md#六人的肩線量測)

### 布料換到正片裡差多少

[看四組原尺寸對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-fabric.png) · [各格雜湊與亮度變化](kanpai/blender/anime/casting/quest/motionlab/kanpai-fabric.json) · [重拍方法](kanpai/blender/anime/casting/quest/motionlab/README.md#在正片裡比較材質)

左右兩欄都已修過袖山。角色、動作、裁片、機位與光線相同，左欄用原材質，右欄改用 SimReady。看圖時放到原尺寸，先比第二排西裝肩頭的光，再看第三排針織衫的直紋。

- **西裝**　在河岸全景，換布料只讓全畫面約 1.70% 的像素亮度差達 3 階。推到近景後是 7.98%，肩頭亮面和翻領邊緣比較容易分辨。生日近景則留意白襯衫和深色西裝的反光差別。
- **針織衫**　馬尾同事的袖口和前襟，原材質的細紋比較清楚。試拍保留 Wool Fuzzy 的結果。若想保留原先的編織感，可以保留原本的紋理與凹凸，單獨試新版粗糙度。

以上比較的是 8 位元畫面的亮度變化。間接照明和降噪也會影響統計，變動範圍大並不能判斷哪個版本比較好。肩形、腋下摺痕和穿模仍要分開處理。

### GEM-X 能找對拍點嗎

[看拍手和走路的五段對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-gem-x.mp4) · [下載逐格檢視器](kanpai/blender/anime/casting/quest/motionlab/kanpai-gem-x.html) · [下載量測結果](kanpai/blender/anime/casting/quest/motionlab/kanpai-gem-x.json)

**可以先用它標節拍。** 取原版第 27 鏡第 121 至 160 格，從成片回推中間壽星的動作。2D 偵測和原始 3D 推算都找到第 130、141、152 格的腕距低點。問題出在幅度。原骨架這三格的腕距約 72 mm，模型只給出 37、40、37 mm。

| 同一段 40 格，25 fps | GEM-X 套入角色骨長 | 再修鎖骨與手臂 IK |
|---|---:|---:|
| 雙腕間距的平均絕對誤差 | 81.50 mm | 11.59 mm |
| 對齊兩肩中點後，左右腕平均位置誤差 | 50.79 mm | 27.18 mm |
| 三次腕距低點相對原版 | 同格、同格、同格 | 慢 1 格、同格、慢 1 格 |

[這次的 IK 校正](kanpai/blender/anime/casting/quest/motionlab/wrist_ik.py)把鎖骨相對胸腔的轉角減半，利用角色的肩寬估算距離，再用 2D 手腕位置和模型的深度解兩節手臂。修正後的開合幅度更接近原片。實作時保留 2D 拍點，檢查 3D 動作，再用掌面和手指網格確認接觸。

**合掌時要看拇指。** 用全身模型的 2D 指尖與原版指骨末端投影比較。雙腕相距超過 20 公分的 20 格，左右拇指末端平均偏差為 12.36 像素。相距小於 10 公分的 9 格，偏差升至 32.86 像素。這是已知相機參數的合成畫面，IK 也在同一段上調整。真人、別的鏡位與獨立手部模型要另測。可參考[還原步驟](kanpai/blender/anime/casting/quest/motionlab/README.md#用畫面回推骨架)與[計分方式](kanpai/blender/anime/casting/quest/motionlab/clap_score.py)。

### GEM-X 能幫忙走路嗎

**值得拿來找支撐腳和複查左右腳。** 用第 23 鏡跟拍的 116 格測試。每隻腳分開算，模型給了 153 次支撐提示，151 次符合鞋底離地不超過 3 mm 的條件，另有 4 次漏報。收緊到 1 mm，提示中符合條件的比例只剩一半。把提示和預測姿勢拿來[自行累計整段水平位移](kanpai/blender/anime/casting/quest/motionlab/README.md#哪一腳是支撐腳)，終點差了 46.6 公分。實作時先用這些提示標出該鎖腳的時間，保留場景裡的路線，再用角色鞋底與 IK 解落腳位置。

**畫面上的點重合，深度仍可能有誤。** 打開上面的檢視器，切到「定機」最後四格。左踝的點跳到右鞋上。只[校正左右腳標記](kanpai/blender/anime/casting/quest/motionlab/leg_labels.py)再跑模型，這四格左踝的平均畫面誤差從 112.84 降到 6.51 像素，3D 位置誤差從 81.39 降到 48.45 mm。轉到側面看骨架，才能看出剩下的距離。這組測試使用已知相機參數的自製動畫，真人拍攝要另驗。

### 用 Humanoit 做自己的角色

**可以先拿來定六個人的比例、表情和服裝輪廓。** 第 03 鏡已試過 Humanoit 的眼神與眨眼程式，見[單項開關對照](kanpai/blender/anime/casting/quest/lab/isolation.png)。目前六人的骨架、頭模、頭髮和戲服仍是本專案的 Blender 資產。以下是用[新版編輯器](https://github.com/azakhary/humanoit/blob/b802c2a8429c640fa871c23e3491e76a5778f9f4/docs/editor.md)試作另一套造型的方法，尚未把六套新模型匯入正片。

1. **拿同一個人做基準。** 用[馬尾女生三視圖](kanpai/blender/anime/turn/refs/Pony.png)開始。把正、側、背三個方向分開，在 `References → Drawings` 分別載入。關掉衣髮顯示，標出頭頂和腳底，選 `Body + pose → Auto Align`。先對照肩寬、手肘、胯高、膝蓋和鞋底，再決定臉部大小。側視手臂垂下時可單獨設 `Side arm pose`。三張圖互相矛盾時，記下採用哪一張的哪個特徵。
2. **身體和臉分開試。** [Anime 模板](https://github.com/azakhary/humanoit/blob/b802c2a8429c640fa871c23e3491e76a5778f9f4/docs/editor.md#start-with-anime)可以只套身體或只換頭。對著[頭像稿](kanpai/blender/anime/atelier/references/heads.png)調下巴、顴骨、眼眶與鼻尖的深度。先留一張中性臉，再試閉眼、看杯口、抬頭微笑。用同一把鏡頭檢查四分之三側面，對照[笑容與眼皮](kanpai/blender/anime/casting/ref/expressions.png)。留一個角度到最後驗收，避免只修好正面。
3. **先做一次匯出測試。** 作者[明列預覽限制](https://github.com/azakhary/humanoit/blob/b802c2a8429c640fa871c23e3491e76a5778f9f4/docs/editor.md#change-the-renderer)。Anime 的插畫頭和成組髮束是畫面效果。匯出網格時用底層幾何與原生頭模，渲染風格要在 Blender 另做。先存 `.humanoit`、尺寸 CSV 和四視圖 PNG，再匯入 GLB，用同一角度比較髮際線、臉頰和下巴。要留存當下的預覽樣子，另存 Viewport image。
4. **檢查重新綁定的成本。** [Rigged model](https://github.com/azakhary/humanoit/blob/b802c2a8429c640fa871c23e3491e76a5778f9f4/README.md#save-and-export) 匯出目前姿態及可見服裝，Animation rig 提供中性骨架與選定片段，OBJ 只帶幾何。即時布料模擬留在編輯器。先核對單位、骨軸、指節、蒙皮和表情通道，再重接眼瞼、嘴形、提包和酒杯。匯出後要重新測一次握杯、轉頭和走路。
5. **區分姿勢和動態。** [Contact inspector](https://github.com/azakhary/humanoit/blob/b802c2a8429c640fa871c23e3491e76a5778f9f4/docs/editor.md#check-a-pose-for-contact) 能檢查當下姿勢的皮膚對平面或另一片皮膚。它不會替人移動關節，衣料與運動中兩格之間的碰撞要另外檢查。接著做下方的[接觸檢查](#用-conceptual-smooth-rigging-檢查接觸)。

準備商用時，先核對[逐項授權](https://github.com/azakhary/humanoit/blob/b802c2a8429c640fa871c23e3491e76a5778f9f4/LICENSES.md#local-inputs)。可匯出 GLB 只代表格式支援。交付成片、交付可編輯人物和把模型放到公開 GitHub 是三種用途，分別查模型、綁定、衣料貼圖、髮型和動作的授權。

#### 帶六個角色的尺寸去試

[六人尺寸表 CSV](kanpai/blender/anime/casting/quest/motionlab/kanpai-cast-measures.csv)來自[本片的比例設定](kanpai/blender/anime/casting/sizing.py)和[骨架](kanpai/blender/anime/casting/bones.py)，單位為公分。原稿中的頭頂、眼睛和地面決定高度基準。肩距量兩個上臂骨的起點，衣服外寬要另看輪廓。臂長用肘關節分段，前臂一直量到手腕，包含前臂扭轉骨。

| 打開三視圖 | 設定身高 | 眼睛離地 | 肩距 | 上臂 | 前臂 |
|---|---:|---:|---:|---:|---:|
| [馬尾同事 Pony](kanpai/blender/anime/turn/refs/Pony.png) | 166.30 | 148.73 | 25.10 | 19.05 | 21.02 |
| [短髮同事 Bob](kanpai/blender/anime/turn/refs/Bob.png) | 162.50 | 143.38 | 25.05 | 20.06 | 21.03 |
| [男主角 Lead](kanpai/blender/anime/turn/refs/Lead.png) | 181.10 | 161.92 | 31.76 | 22.55 | 25.76 |
| [年輕同事 Junior](kanpai/blender/anime/turn/refs/Junior.png) | 177.60 | 159.52 | 31.22 | 22.57 | 24.33 |
| [資深同事 Senior](kanpai/blender/anime/turn/refs/Senior.png) | 168.60 | 147.33 | 43.55 | 21.14 | 23.02 |
| [店主 Host](kanpai/blender/anime/turn/refs/Host.png) | 176.80 | 156.47 | 47.03 | 24.60 | 22.79 |

**先調身高，再看比例。** 馬尾與短髮同事的肩距只差約 0.05 公分，設定身高卻差 3.8 公分。只把全身一起縮放會改到原本接近的肩距。參考官方的 [Humanoit Fitting](https://github.com/azakhary/humanoit/blob/b802c2a8429c640fa871c23e3491e76a5778f9f4/skills/humanoit-fitting/SKILL.md)，先鎖相機和姿勢，一次只動一項，另留一個轉身角度驗收。尺寸反映現有骨架，最後仍要在設定稿旁看輪廓和表演。

**存兩份資料。** Humanoit 的 [Measurements CSV](https://github.com/azakhary/humanoit/blob/b802c2a8429c640fa871c23e3491e76a5778f9f4/src/app/export.js)分開列目標、擬合後和雕刻後的數值。上面的尺寸表供人工對照。要檢查關節，另匯出中性站姿的 Animation rig，用[骨架比對程式](kanpai/blender/anime/casting/quest/motionlab/cast_measure.py)讀 GLB。從專案根目錄執行，Python 需有 NumPy。

```bash
lab=kanpai/blender/anime/casting/quest/motionlab
python3 "$lab/cast_measure.py" sheet my-cast.csv
python3 "$lab/cast_measure.py" compare Pony Pony.glb Pony-delta.csv
blender -b --factory-startup --python-exit-code 1 -P "$lab/check_cast_measure.py"
```

第二行指令可重建表格。比對時把 `Pony.glb` 換成自己的匯出檔。結果列出十項距離、毫米差值和百分比，正值表示匯入的骨段較長。若各項同時偏大，先查整體縮放和單位。若只有右前臂差很多，先對照肘與手腕的軸心，再用握杯動作試手指落點。

程式只讀 GLB 的節點、父子關係和蒙皮關節清單，採用預設變換。支援本片骨名與 Humanoit 原始碼中的 [`upperarm_l`、`lowerarm_l`、`hand_l` 等名稱](https://github.com/azakhary/humanoit/blob/b802c2a8429c640fa871c23e3491e76a5778f9f4/src/motion/retarget-data.js)。同名、缺骨或只有靜態網格會停止比對。它無法判斷預設姿勢是否中立，也不驗證蒙皮權重。已用 [Blender 匯出再讀回](kanpai/blender/anime/casting/quest/motionlab/check_cast_measure.py)六套本片骨架，共 60 項，最大差異 0.000213 毫米。這是讀寫精度。Humanoit 的實際角色檔、臉部表情和衣服仍待另驗。

### 用 Conceptual Smooth Rigging 檢查接觸

[作者的工作流程](https://github.com/gokayfem/conceptual-smooth-rigging/blob/82c346fbb85dd340042d879413f193c151f1019a/skills/conceptual-smooth-rigging/SKILL.md)把場景中的可見表面納入綁定驗收。這一版有 18 份參考指引和 14 支腳本。[示範](https://github.com/gokayfem/conceptual-smooth-rigging/blob/82c346fbb85dd340042d879413f193c151f1019a/README.md#try-the-orc-example)集中在同一名角色的一段跑酷，展示怎樣找錯，不足以預測換角色或換動作會改善多少。我們採用量測方法，保留自己的角色、解算器與 Blender 程式。

**從滑手開始查四層**

| 先看哪裡 | 怎麼查 | 什麼情況要改 |
| --- | --- | --- |
| 道具與接觸時間 | 先定義靠近、抓緊、承重和放手的格數。用杯把或提把的局部座標記錄接觸點，並決定誰帶動誰。 | 握住期間提把可以繞軸擺動。若手和提把各自跟隨不同的路徑，先修時間和約束。 |
| 肩肘腕與 IK | 固定握點，從側面看肩胛、手肘朝向、腕角和軀幹。看前後數格的轉角和加速度。 | 抬杯要把肩帶和胸口一起算進可及距離。手肘突然伸直時，先調身體和肘部朝向。 |
| 真正看得到的皮膚 | 追蹤細分、蒙皮後同一批頂點，分開量沿著握把的位移和離開表面的距離。 | 腕骨到位仍會滑手。肘部夾扁或肩頭鼓包則依序查原始網格、權重、姿勢修形和外層袖山。 |
| 格與格之間 | 另取四分之一格、快門開啟和關閉時刻。在原鏡位及連續第二視角，對照相同時間的同一段動作。 | 若只有中間穿模，檢查骨頭與道具各自的插值。若只在另一角度出錯，修三維位置後重拍。 |

**在《乾杯》實測**

- **第 23 鏡提包**　[提把檢查程式](kanpai/blender/anime/casting/quest/motionlab/stride_grip.py)取第一格靠近握把中段的 4 個手部頂點。25 fps 影像每隔四分之一格取樣，從第 1 格到第 116 格共 461 次。沿把手方向最大位移 0.2113 毫米，徑向距離改變最多 0.6313 毫米。另在量測資料中加入一次 20 毫米偏移，量到 20.0729 毫米。[紀錄](kanpai/blender/anime/casting/quest/motionlab/stride-handle-23.json)只描述這四個位置。把手以半徑 12.1 毫米的直段作近似，結果無法證明所有手指的壓力或零穿模。
- **第 28d 鏡舉杯**　握點穩定後，另架相機比較[人台和衣袖](#舉杯時鼓起的是肩膀還是袖子)。手不滑，袖根仍可能鼓起。
- **第 30a 鏡離店**　單獨看每人鞋底都能踩穩。檢查兩人的[鞋面和鞋底網格](kanpai/blender/anime/casting/quest/motionlab/stride_shoes.py)後，主角與馬尾女生在[原版](kanpai/blender/anime/casting/quest/motionlab/stride-shoes-before.json)的第 35–37、48–49、59–61、71–72 格相交。只將馬尾女生整段平移，世界座標 X 減 10 公分、Y 減 12 公分。比對同樣的 86,400 組物件與影格，[修正後](kanpai/blender/anime/casting/quest/motionlab/stride-shoes-after.json)相交由 10 格降為 0 格。這是隊形修正的成果。換腳的時機另外由 [Gait Motion](#gait-motion-對走路有幫助嗎) 提供。
- **換一個角度再看**　[俯拍](kanpai/blender/anime/casting/quest/motionlab/stride_overhead.py)保留同一套骨架、鞋子和時鐘，以橙色標馬尾女生，藍綠色標主角。地面格距 10 公分。[快門檢查](kanpai/blender/anime/casting/quest/motionlab/stride_clearance.py)在每格中央及前後 0.175 格量測，對應 126° 快門。不同角色的鞋底與鞋跟共 8,640 組投影，最小分隔下界約 38.06 毫米。鞋底投影可用來篩查，仍需分開查上層鞋面、衣服和手。

[原速俯拍 · 2.88 秒](kanpai/blender/anime/casting/quest/motionlab/kanpai-stride-overhead.mp4) · [相機與角色動作紀錄](kanpai/blender/anime/casting/quest/motionlab/kanpai-stride-overhead.json)

看最後半秒。原本藍綠色鞋尖會碰到橙色鞋後緣。俯拍刻意只留這兩人，方便看清接近的位置。判定有沒有穿進彼此，要用相同時間的 3D 三角形再查一次，因為鞋面一高一低時，俯視看來也會重疊。

[![第 30a 鏡第 60 格。左圖原版鞋面相交，右圖調整後兩腳分開](kanpai/blender/anime/casting/quest/motionlab/kanpai-stride-060.png)](kanpai/blender/anime/casting/quest/motionlab/kanpai-stride-060.png)

**比對前先核對版本。** 同名的試演資料夾裡，主角的左手曾在第 62 至 65 格穿進大衣。[重新組合正片的分層動作](kanpai/blender/anime/casting/quest/motionlab/stride_group.py)時，按人比對[原來通過檢查的骨架紀錄](kanpai/blender/anime/casting/quest/motionlab/walk-contacts.json)。這樣才能保留左肩外轉 2.15° 的修正。換步後，仍要對著重新模擬過的衣料逐格檢查。

[接觸與支撐](https://github.com/gokayfem/conceptual-smooth-rigging/blob/82c346fbb85dd340042d879413f193c151f1019a/skills/conceptual-smooth-rigging/references/interaction.md) · [關節轉速與加速度](https://github.com/gokayfem/conceptual-smooth-rigging/blob/82c346fbb85dd340042d879413f193c151f1019a/skills/conceptual-smooth-rigging/references/dynamics.md) · [肩肘和皮膚變形](https://github.com/gokayfem/conceptual-smooth-rigging/blob/82c346fbb85dd340042d879413f193c151f1019a/skills/conceptual-smooth-rigging/references/deformation.md) · [用不同視角驗證](https://github.com/gokayfem/conceptual-smooth-rigging/blob/82c346fbb85dd340042d879413f193c151f1019a/skills/conceptual-smooth-rigging/references/views-and-light.md)

### 走路時襪口為什麼會露出褲管

[河堤提包第 23 鏡的逐格紀錄](kanpai/blender/anime/casting/quest/motionlab/stride-ankles-23.json) · [Blender 重測方法](kanpai/blender/anime/casting/quest/motionlab/README.md#檢查走路的襪口)

[看腳步的原速側拍 · 2.56 秒](kanpai/blender/anime/casting/quest/motionlab/kanpai-stride-side.mp4) · [逐格鞋底離地高度](kanpai/blender/anime/casting/quest/motionlab/kanpai-stride-side.json)

左邊是原版，右邊是新步態和新襪口。開頭先看後腳小腿上的棕色小塊，再看第 50 格。後腳鞋底最低處離地從 9.03 毫米降到 0.75 毫米，前腳也維持 0.75 毫米。判定支撐的門檻是鞋底距地面小於 3 毫米，讓兩腳同時接觸一格，過渡時仍然可以抬起後腳跟。這是幾何上的近似，受力分配還要從骨盆移動、膝蓋彎曲和步幅判斷。

第 50 格從側面看，主角後腳的褲管出現一小片棕色。用相機射線查命中的物件，找到名為 `Ankle` 的襪口。原本整段跟著腳掌轉，腳跟抬起時，上端就會切進褲管。先固定小腿動作、鞋底和鏡位，再只調這一部分。

1. **讓襪口跨過關節。** 上端靠小腿骨，底端保留腳掌權重，中段平滑過渡。這時第 50 格改善了，完整測試仍抓到第 1、2、40、59、60 格的相交。
2. **查相交落在哪一圈。** 接近鞋內的圓環碰到褲腳後緣。沿圓心向內收，最下端的半徑縮小 9%。鞋面、鞋跟、鞋底和原本的 IK 目標都保留。見[襪口蒙皮程式](kanpai/blender/anime/casting/quest/motionlab/stride_cuff.py)。
3. **重測整段。** [檢查程式](kanpai/blender/anime/casting/quest/motionlab/stride_cuff_check.py)對同一件模擬過的褲子，同時測原襪口和新襪口。116 格 × 左右腳 × 三個快門時刻共 696 次。原本有 299 次相交，只有改骨權重和中心線時剩 12 次，最後降為 0 次。這裡每一側、每個時刻只算一次，包含被鞋面遮住的相交。結果只涵蓋襪口與褲管，鞋面和褲腳接觸要分開看。

**同一種修法，逐人決定要不要用。** 離店鏡頭的四位長褲角色各測 432 次。主角相交 254 次，分布在 72 格。後輩相交 142 次，分布在 49 格。兩人換上新襪口後都降為零。馬尾女生和前輩原本就是零，保留原綁定。短髮女生穿包鞋，沒有這段襪口。腳踝被鞋面和褲子包住，幾何相交的次數無法直接推論成畫面上看得到的破綻數。

**角色各自通過，再放回同一個空間。** 對照[五人檢查方式](kanpai/blender/anime/casting/quest/motionlab/README.md#五人走在一起時怎麼檢查)。五人共有十組配對，72 格各取三個時間點。在衣服、圍巾、鞋和頸部以下的身體網格中，用外框排除距離足夠的部分，留下 460 組做三角形相交檢查。調整兩人的襪口後再跑一遍，兩次都沒有測到彼此穿模。這項檢查不涵蓋同一人的衣服與身體，仍需要上面的個別測試。

**把鏡號和服裝分開記。** 主角在 30a 離店就穿上了 30b 的冬裝。[拍攝程式](kanpai/blender/anime/casting/quest/motionlab/stride_departure.py)從實際穿著找 `30b-Lead.json`，同時要求他的動作仍是 30a 的 72 格。查舊快取時，先看是誰、穿哪件衣服，再看是否和當下的動作、長度及取樣相符。

### Gait Motion 對走路有幫助嗎

[看三種步態的 9.6 秒對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-gait-23.mp4) · [下載逐格檢視器](kanpai/blender/anime/casting/quest/motionlab/kanpai-gait-23.html) · [五組量測](kanpai/blender/anime/casting/quest/motionlab/gait-23.json) · [重做方法](kanpai/blender/anime/casting/quest/motionlab/README.md#第-23-鏡的接步測試)

**在河岸提包這鏡，只借換腳的時機最實用。** 先看第 31 格。左欄是原有分層試演，右腳已經著地，左腳剛離地。右欄讓後腳的前掌多留一格，腳跟繼續升起，再把重量交給前腳。這個小變化出現在第 11、21、31、40、50、60 格，保留原本的上身、手腕和提包。右欄用原有的腿部 IK 重新解膝蓋，腳踝位置最多改變 18.9 毫米。這裡的數字屬於骨架試演。重算衣物後的效果見[河堤正片](#從試演回到河堤正片)。

[na-bey/gait-motion](https://github.com/na-bey/gait-motion/tree/2f1475b6e930bafd5151a8ceb9dda7fef9072965) 用手編的角度、兩段式腿部 IK 和 27 關節骨架，產生原地行走、小跑和切換兩者的 BVH。只需 Python 標準庫，沒有動捕資料或訓練步驟。範例每秒 30 格，走路一個週期 32 格，每分鐘 112.5 步。第 23 鏡的主角快得多，分層版前 60 格換了六次支撐腳，約每分鐘 152.5 步。這裡用同一段 3.18 公尺的路線、同一雙皮鞋和同一副含 51 根骨骼的骨架來比較。

| 第 23 鏡，前 60 格 | 雙腳同時接地的格數 | 鞋底水平位移中位數，毫米／格 | 小腿單格最大轉角 |
| --- | ---: | ---: | ---: |
| 原有分層試演 | 0 | <0.01 | 8.7° |
| 移植雙腿，按範例速度 | 19 | 11.5 | 17.8° |
| 移植雙腿，對齊六次換腳 | 19 | 12.8 | 19.6° |
| 再鎖定接地點 | 19 | <0.01 | 18.7° |
| 只借接步時機 | 6 | <0.01 | 8.7° |

中欄可切換三種移植方式。沿用範例速度時，步頻跟不上角色前進的速度。只對齊節拍，鞋底依然會滑。加上原有的[鞋底鎖定](kanpai/blender/anime/casting/quest/motionlab/plant.py)後，再看膝蓋的擺幅，小腿轉得比原本快。量測以鞋底離地小於 3 毫米為接地。兩格連續接地才計算，選前一格最低的鞋底頂點，追蹤同一點在地面方向的位移。這些數字衡量移植到這雙鞋和這條路徑的結果，沒有測到人體受力或觀眾感受到的自然度。

以後要做趕車、離店時由走轉跑，可以參考它的 `mix.csv`。從 0 算起，上身在第 138 格開始改變，腿部在第 147 格才跟上，相差 0.30 秒。這是範例中的起動時間差。這次試驗只測行走，還沒把走跑切換拍進 MV。

**換到自己的角色時**

1. 先標出前腳落地、後腳離地和停步的位置。用秒對齊範例與鏡頭的時間，保留鏡頭中原來的路線和提包抓點。
2. 先試一個換腳位置。讓前腳著地時後腳的前掌暫時留在地面，允許後腳跟抬起。用角色自己的腿長和鞋底，透過 [IK 解算膝蓋](kanpai/blender/anime/casting/quest/motionlab/plant.py)。
3. 對照[只借換腳時機的作法](kanpai/blender/anime/casting/quest/motionlab/gait_trial.py)。先看接地點會不會飄，再從側面看小腿會不會突然加速。這次用的 2.65° 抬跟修正只適合主角這雙鞋。其他人要另量鞋跟、鞋底與腿長。
4. 前後多留幾格檢查接縫。通過骨架檢查後，重新模擬褲管，再用實際鏡位檢查鞋面、提包和衣服的接觸。[授權核對](#商用時要分開核對的授權)也要包含帶入的動作素材。

### 從試演回到河堤正片

[第 23 鏡雙語版 · 4.64 秒](kanpai/blender/anime/casting/quest/motionlab/kanpai-stride-river-lyrics.mp4) · [無字幕版](kanpai/blender/anime/casting/quest/motionlab/kanpai-stride-river.mp4) · [量測和逐格紀錄](kanpai/blender/anime/casting/quest/motionlab/stride-23.json) · [CPU 重拍方法](kanpai/blender/anime/casting/quest/motionlab/README.md#用-cpu-拍走路鏡頭)

**先看前 2.4 秒。** 主角一邊提包一邊走，換腳時後腳前掌還留在地上。這次用[正片的混合版動作](kanpai/blender/anime/casting/quest/motionlab/stride_take.py)重做了六次換腳。讓上面試演的時機回到這套骨架，重解膝蓋，保持原有上身、手腕和提包動作。第 65 格起全部關節回到原來的表演。試演的量測和實際拍攝資料要分開讀。

| 前 60 格，沿用正片表演 | 原版 | 新版 |
| --- | ---: | ---: |
| 雙腳同時支撐的格數 | 0 | 6 |
| 小腿單格轉角峰值 | 9.34° | 9.34° |
| 鞋底超出畫面的格數 | 12 | 0 |
| 鞋底與畫面下緣最小間距 | 超出 74.03 像素 | 留有 46.5 像素 |

**步子調好，還得讓觀眾看得見。** 原鏡頭從第 49 格開始裁掉鞋底。把[推近時間](kanpai/blender/anime/casting/quest/motionlab/stride_camera.py)延到第六步之後，再把兩句歌詞移到畫面右下方。逐格檢查 116 格，兩種語言共用 94 格，換句時保留原曲的停頓。全段支撐腳相鄰格的水平位移最大約 0.011 毫米。這是從鞋底幾何算出的結果，實際觀看還要看重心、步幅和提包擺動。

**重算會入鏡的部分。** 這次在第一輪算圖途中用[側拍](kanpai/blender/anime/casting/quest/motionlab/kanpai-stride-side.mp4)發現襪子穿過褲管。先讓第一輪完整算完，再以修好的襪口重拍前 83 個完整畫面。其餘 33 格已推近，連腳踝周圍預留的範圍都在畫面下方至少 75.72 像素，直接使用這輪走路的原生近景。從零開始可用 `--tail-only` 跳過原版前 83 格。

### 雪夜離店的五個人

[看離店正片 · 2.88 秒](kanpai/blender/anime/casting/quest/motionlab/kanpai-stride-departure.mp4) · [從上方看鞋子](kanpai/blender/anime/casting/quest/motionlab/kanpai-stride-overhead.mp4) · [兩鏡慢放對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-stride-compare.mp4) · [72 格拍攝紀錄](kanpai/blender/anime/casting/quest/motionlab/stride-30a.json)

**從慢放對照的 7.68 秒開始看。** 上排是原版和新版的正片，下排用俯拍追蹤馬尾女生和主角的鞋子。正片中有幾步看起來像踩到對方的鞋。俯拍能分辨是前後遮擋，還是真的走進對方的落腳範圍。

1. **先保留每人的步調。** 用原表演的 29 次落腳安排支撐。五人各自雙腳同時著地的格數合計從 9 變成 30，招手和轉身沿用這一鏡的動作。
2. **再決定整隊站位。** 單獨看每個人都踩穩了，[原版合拍](kanpai/blender/anime/casting/quest/motionlab/stride-shoes-before.json)仍有 10 格鞋子相交。把馬尾女生整條路徑沿場景 X、Y 軸分別移動 −10、−12 公分，保留步幅與節奏。用相同方法[重查鞋子](kanpai/blender/anime/casting/quest/motionlab/stride-shoes-after.json)後沒有再測到相交。
3. **核對冬裝。** 主角在離店時就穿上下一鏡的冬裝。保留第 30a 鏡的動作，載入他在第 30b 鏡的服裝，再重算襪口、褲管、圍巾和髮絲。角色彼此的衣服和鞋子也要在快門期間檢查，見[五人合拍檢查](kanpai/blender/anime/casting/quest/motionlab/README.md#五人走在一起時怎麼檢查)。

兩段加起來 188 格。剪回去時保留兩側剪接點，其餘 4,752 格逐格解碼比對。這兩段調整了步伐和取景，舉杯時的肩線仍沿用上一版，請看[肩線拆解](#舉杯時鼓起的是肩膀還是袖子)。

### 鞋底踩穩了，走起來為什麼還像機器人

把[離店鏡頭](kanpai/blender/anime/casting/quest/motionlab/kanpai-stride-departure.mp4)停在第 37 格，看男主角左腳。鞋底剛接觸地面，骨盆卻在前一格就已經降到最低。接下來四格，支撐膝從約 16° 開始逐漸伸直，觀眾很難看到他接住身體的重量。整段骨盆上下移動約 45 毫米，光把起伏加大還會放大這個彈跳感。

[![鞋子逐格相同，落地前一格和落地後兩格的膝蓋、骨盆對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-load-study.jpg)](kanpai/blender/anime/casting/quest/motionlab/kanpai-load-study.mp4)

**看落地後的第二格。** [側拍對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-load-study.mp4)先原速，再慢放。左邊重播正片主角的骨架，右邊換了骨盆和膝蓋的動作。兩邊鞋子的位置和角度逐格相同。第 39 格，正片的左膝彎了 15.8°，骨盆已經往上升。試版的左膝彎了 28.7°，骨盆此時才降到最低。放大看鞋子以外的部位，就能看出誰在承重。

主角五次換腳都能看出這個差別。試版也付出了代價，小腿轉動會比較急。這段[固定鞋子的試驗](kanpai/blender/anime/casting/quest/motionlab/README.md#固定鞋子看屈膝時機)用來辨認問題，沒有換進全曲。接著要一起調腳跟到前掌的滾動和髖膝的節奏，最後才驗證五個人走在一起的效果。

[逐步紀錄](kanpai/blender/anime/casting/quest/motionlab/stride-rhythm.json)可把三件事分開看。

- **接地。** 用鞋底網格離地低於 3 毫米作為接觸。五人連續支撐時，追蹤前一格最低點的水平移動，結果四捨五入到小數點後五位都是 0 毫米。短髮女生六次著地，鞋底前後兩區最低點的高度差只有約 0.8 至 4.1 毫米，前腳掌落下的過程不明顯。量的是這雙鞋的底面高度差，鞋跟和鞋底弧度都會影響結果。
- **承重。** 五人共 29 次落腳，有 26 次還能往後看滿四格。其中 25 次骨盆沒有再降低，25 次支撐膝多彎不到 1°。骨盆是容易追蹤的參考點，不能由此直接推算全身重心或地面反作用力。
- **節奏。** 同一個人的相鄰兩步共 24 段，其中 20 段只差 12 或 13 格。五人用同一段步行素材打底，招手、提包和左右錯開出腳的時間還不足以拉開個性。

**常見做法。** 先側拍一個人，標出腳跟接觸、屈膝承重、另一腳通過、後腳推離四個姿勢。先調骨盆和膝蓋的先後，再讓支點從腳跟移到前掌，離地時逐漸放開 IK。保留胸廓相對骨盆的反向旋轉，提包側、揮手側分開調。最後讓趕路的人先走、回頭的人延後半步，檢查正片速度下的整隊節奏。鞋跟高度和步態各異，四格只是這次的觀察窗。

動作資料庫夠大時，可參考 [Motion Matching 的控制器](https://github.com/orangeduck/Motion-Matching/blob/main/controller.cpp)。它用腳和髖部速度、腳的位置與預期移動軌跡尋找下一段動作，再處理腳掌接觸和 IK。這次只借鏡檢查方法，沒有匯入該專案的動作素材。[重算方式](kanpai/blender/anime/casting/quest/motionlab/README.md#重查離店的承重時機)可直接讀取已烘焙的動作。

### 走路的改善來自哪裡

[看三版全身動畫，9.92 秒](kanpai/blender/anime/casting/quest/motionlab/kanpai-walk-body.mp4)。第 23 鏡的主角在同一座棚裡走三遍。先看左欄與中欄停下時的腳，再看中欄與右欄的上臂和提包。播完 4.64 秒後，最後 66 格會以半速重播。三欄用同一套衣服與燈光，沒有換上新的西裝材質。

下載[三欄步態檢視器](kanpai/blender/anime/casting/quest/motionlab/kanpai-walk-rig.html)後以瀏覽器開啟。選第 23 鏡，拖到最後半秒看前後腳，再比較三欄手腕的軌跡。要換自己的模型，可以下載[六段 BVH、提包變換和匯入檢查](kanpai/blender/anime/casting/quest/motionlab/kanpai-walk-bvh.zip)。第 23 鏡一人、第 30a 鏡五人，主角出現兩次，共五個不同角色。

| 第 23 鏡，25 fps | 主版 | 收步、動作濾波及 IK | 再加入 MotionBricks |
|---|---:|---:|---:|
| 上臂最大轉角，度／格 | 10.19 | 7.83 | 7.52 |
| 小腿最大轉角，度／格 | 13.73 | 8.70 | 9.34 |
| 上臂轉速變化的第 95 百分位，度／格² | 3.12 | 2.16 | 1.49 |
| 手腕轉速變化的第 95 百分位，度／格² | 2.12 | 1.09 | 1.66 |

**先決定要借哪一段動作。** 比較中欄和右欄，六段試演中，上臂的轉速變化都變小，手腕卻有五段變大。做提包、揮手或碰杯特寫時，保留手掌的朝向和抓點，優先試上臂插補。上表的轉速變化量取自左右兩側逐格旋轉向量的差，較大的值也可能來自刻意的發力。

主角停下時兩腳踝的前後距離從 52.0 公分縮到 12.5 公分。後兩欄的結果相同，這項改善來自重新設計收步。只比較後兩欄，模型使手腕位置平均改變約 3.9 公分。數據描述動作差異，仍需看片判斷節奏、重量感與表演是否合適。其餘角色可查[逐人量測](kanpai/blender/anime/casting/quest/motionlab/assessment.json)。

**換完步態要再看取景。** [第 23 鏡第 96 格的並排畫面](kanpai/blender/anime/casting/quest/motionlab/kanpai-23-shoulder.jpg)中，右邊的主角併步站直，頭部骨骼末端升高 39.7 mm。沿用原本的推鏡會切到髮頂，所以在第 64 至 91 格間[逐漸把取景範圍往上移](kanpai/blender/anime/casting/quest/motionlab/apply_take.py)，在 1280 × 720 畫面上最多移動 49 像素。這組對照同時改了步態、袖山、材質和取景。只想比較動作可看上面的三欄版本。

#### 在 720p 成片裡，差異有多大

看三版對照的 **2.8 秒，第 71 格**。中欄的左手還往前伸，右欄已往身體靠攏。把兩副骨架放進第 23 鏡正片的同一台攝影機，[手腕平均相差 16.09 像素](kanpai/blender/anime/casting/quest/motionlab/on-screen.json)，這格的左腕相差 55.60 像素。單獨平滑空手的轉動，指尖骨端點平均只移動 0.58 像素。這些數字表示動作改變多少，沒有判斷遮擋或演得好不好。

要重用可下載[分層版六段 BVH](kanpai/blender/anime/casting/quest/motionlab/kanpai-walk-layers.zip)。保留混合版的上半身，用 IK 校正版的骨盆與雙腿，只平滑空手。提包和揮手另保留原本的手掌角度。排除這兩隻手，逐段計算空手腕轉速變化的第 95 百分位，再把六段等權平均，從 2.05 降到 1.19 度／格²。只有手腕平滑的差別時，優先檢查近景。

**動作檔和衣服要各驗一次。** 第 30a 鏡的主角通過骨架讀回測試後，左手仍在第 62 至 65 格穿進西裝前片。試拍讓左上臂向外轉最多 2.15°，整條手臂跟著移動，手肘與手指的局部角度不變。正片裡腕心只移動了最多 2.58 像素。換衣服時先[重算布料再檢查接觸](kanpai/blender/anime/casting/quest/motionlab/README.md#組合上半身和腳步)，不要照搬這個角度。

[![第 30a 鏡第 63 格的近攝檢查，修正前指尖卡住西裝下襬，修正後手臂自然離開前片](kanpai/blender/anime/casting/quest/motionlab/kanpai-coat-hand.png)](kanpai/blender/anime/casting/quest/motionlab/kanpai-coat-hand.png)

[逐格檢查紀錄](kanpai/blender/anime/casting/quest/motionlab/walk-contacts.json)涵蓋第 23 鏡一人、第 30a 鏡五人，共 476 個角色影格。指定的 16,116 次表面檢查均無相交。這裡查的是外露手臂與雙手、自己的指定衣片和手部自交。提包和旁人的圍巾另外檢查。

### 開拍前要準備什麼

- **只有角色、沒有走路素材**　用 [Gait Motion](#gait-motion-對走路有幫助嗎) 搭配 Python 3.10 以上產生原地 BVH 和接地表。先排場景中的行走距離和步數，再按鞋底修落腳點。上游範例可離線執行。重做本片對照還需要第 23 鏡的動作和鞋底資料。
- **有骨架和動作片段**　MotionBricks 有預訓練模型。在這次做法中，以 [CMU 02_01](kanpai/blender/anime/mocap/clips.json) 和原分鏡當引導，按 SOMA 的中立關節軸轉成 30 fps。每次給四格起始與四格目標姿勢，生成中段，再回到 25 fps 驗腳底、提包和圍巾。先留一份只做 IK 的版本，才能判斷模型增加了什麼。
- **只有真人影片**　GEM-X 有預訓練權重。取得表演與影像的商用授權，先拍穩定、完整入鏡的正斜側面，拍手時另留一個能看清兩掌的角度做人工參考。RGB MoCap 的 MIT 程式支援匯出。本次直接用它的 [BVH 模組](https://github.com/toyxyz/toyxyz_RGBMocap/blob/02d07f104cec54d2896d242fb2f6acb262263ecd/mocap/source_bvh.py)及 NVIDIA 的獨立推論程式，沒有啟動 Windows 圖形介面。用角色自身的 RGB 畫面做回推，只能測已知動作的還原誤差。
- **只有布料要換**　下載 [Fabric.zip](https://github.com/NVIDIA-Omniverse/PhysicalAI-SimReady-Materials/releases/download/v0.2.0/Fabric.zip)，保留紋理目錄和共用的 USDA 基底。底色讀 sRGB，法線、粗糙度與反光權重讀原始數值。沿展開裁片配置 UV，在同一盞斜光下比較近景，再播一次運動鏡頭檢查有沒有閃爍或紋理漂移。以上做法都可以從現有資源開始，無須自行訓練。

### 商用時要分開核對的授權

- **Google GNM**　[程式](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/LICENSE)、[GLR Small 程式與權重](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/prediction/models/cards/glr_head_v4_0.md#license)和本次使用的 [Body、Head、OpenXR Head v4 模型](https://huggingface.co/google/gnm-v4/tree/8d61589a34a9d2edbaf29a36bf280421f3aab632)採 Apache 2.0。可商用。若隨工具重新散布原始碼、修改版或模型，依授權附上條款、保留適用聲明、標明修改。本專案附量測與表演程式、曲線和驗證結果，沒有附模型權重。
- **Conceptual Smooth Rigging**　檢視[此版本](https://github.com/gokayfem/conceptual-smooth-rigging/tree/82c346fbb85dd340042d879413f193c151f1019a)時，沒有找到可涵蓋整個 repo 的授權聲明。[作者個別標示](https://github.com/gokayfem/conceptual-smooth-rigging/blob/82c346fbb85dd340042d879413f193c151f1019a/skills/conceptual-smooth-rigging/references/deformation.md#use-stride-skin) Stride Skin 1.0.0 為 GPL-3.0-or-later，這項標示只適用該擴充套件。此專案沒有拷入上游程式、角色、動作或音樂。若要整包散布或直接採用範例素材，先取得相應授權。
- **Gait Motion**　[程式與隨附說明採 MIT](kanpai/blender/anime/casting/quest/motionlab/LICENSE-gait-motion.txt)，可商用。散布程式或其實質部分時保留著作權與授權聲明。外部文章、影片、角色和另行取得的動作素材各自核對權利。
- **MotionBricks**　[程式採 Apache 2.0，SOMA 權重適用 NVIDIA Open Model Agreement](https://github.com/NVlabs/motionbricks/blob/54fc563aeaaf819a753d72cc9fdc6713989cdd43/docs/soma_model.md#license-and-terms-of-use)。官方列出的 [Bones 衍生 BVH 和 CSV 範例](https://github.com/NVlabs/motionbricks/blob/54fc563aeaaf819a753d72cc9fdc6713989cdd43/assets/motions/README.md)限內部評估，商用流程排除這批動作及其衍生內容。[CMU 動捕使用說明](https://github.com/una-dinosauria/cmu-mocap/blob/09a07f54f3bbb58797325f009282d0b2048a2871/READMEFIRST.txt#L169-L183)和 Ultraleap 的聲明隨 BVH 包保留。
- **RGB MoCap 與 GEM-X**　[RGB MoCap 程式為 MIT](https://github.com/toyxyz/toyxyz_RGBMocap/blob/02d07f104cec54d2896d242fb2f6acb262263ecd/LICENSE)。各後端另有條款。GEM-X 的預設程式為 Apache 2.0，另查[第三方模組清單](https://github.com/NVlabs/GEM-X/blob/4aef1452e5df171deff4f293c08e643eb450981e/ATTRIBUTIONS.md)。[這次採用的 NVIDIA 權重](https://huggingface.co/nvidia/GEM-X/tree/b111f2dcf3ebcf57965fd53499cb645dfa5ba25c)適用 [模型卡列明的 NVIDIA Open Model License Agreement](https://huggingface.co/nvidia/GEM-X/blob/b111f2dcf3ebcf57965fd53499cb645dfa5ba25c/README.md)。官方標為可商用。倉庫的 Apache 2.0 原始碼授權不涵蓋這些權重。只取單人身體所需元件，手動指定裁切區域。新增偵測、分割、手部或攝影機模型時，先逐項核對權重和用途。
- **骨架和手部權重**　這次用到的 [SOMA-X 中立骨架](https://huggingface.co/nvidia/SOMA-X/blob/75acbe89a5082d2d36f1150bde8fb7d7b8d77f42/SOMA_neutral.npz)採 [Apache 2.0](https://huggingface.co/nvidia/SOMA-X/blob/75acbe89a5082d2d36f1150bde8fb7d7b8d77f42/LICENSE)。GEM-X 另有手部流程，須另外取得 [EgoHand v1 權重](https://huggingface.co/nvidia/EgoHand-v1/tree/a153616c5192e6a8b09dbd302f682093080c5b83)，適用 OpenMDW 1.1。這次量的是全身流程提供的指尖。
- **SimReady Materials**　[官方說明](https://github.com/NVIDIA-Omniverse/PhysicalAI-SimReady-Materials/blob/v0.2.0/README.md#license)明列材質和貼圖使用 [MIT-0](https://github.com/NVIDIA-Omniverse/PhysicalAI-SimReady-Materials/blob/v0.2.0/LICENSE.md)，可商用、改作、散布且無強制署名。保留來源和版本方便重製。

發行前另查角色、真人表演、歌詞、作詞作曲、錄音和歌聲的授權範圍。散布渲染影片、提供可編輯角色包、將模型權重包進產品，三者要分別評估。

## 讓六個人先看彼此再看杯緣

[設定稿與兩次表演的半速對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-gaze.mp4) · [新版雙語片段](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-exchange-lyrics.mp4) · [三組近景和全景](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-exchange.jpg) · [眼睛、嘴唇和全身檢查紀錄](kanpai/blender/anime/casting/quest/motionlab/cheers-exchange-clearance.json)

先看[這輪修改前後的同一段表演](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-retake.mp4)。上排是上輪握杯版，下排是這次重拍，兩排都以半速播放。

再看圍桌初版裡後輩和主角碰杯前的第 31 格。兩人已站得夠近，卻像在看鏡頭旁的第三個人。這時再改手臂，兩人的目光也不會相遇。另一個問題出現在第 69 格，短髮女生笑到幾乎閉眼，眉毛與睫毛之間卻有一小塊白。這兩個問題要分開修。

1. **從眼球模型讀回方向。** [視線解算](kanpai/blender/anime/casting/quest/motionlab/cheers_sight.py)從每隻眼球的中心瞄準對方兩眼的中點。舉杯時把目標滑到靠近對方的杯緣，再回到臉上。眼球做過壓扁和傾斜，先把方向轉回頭部座標，再反算這兩個變形，最後才算水平和垂直角度。左右眼各有自己的驅動值。換頭模時重測 `ORBITS`，並從實際網格核對眼球中心和虹膜方向。
2. **逐對調整回應的時機。** 先安排眼神，讓脖子分擔部分轉動，再用新的頭部朝向重新解算雙眼。短髮女生和前輩要在笑完睜眼前抬起頭，馬尾女生則多看杯緣一拍。[攝影機](kanpai/blender/anime/casting/quest/motionlab/cheers_lens.py)繞著兩人之間的焦點小幅移動，留下看得到瞳孔的角度。保留原來的胸口、手腕和杯把位置，檢查相機移動後是否還看得到手。
3. **把檢查從眼皮接縫擴到整片眼皮。** [在 Blender 逐格檢查](kanpai/blender/anime/casting/quest/motionlab/cheers_exchange_check.py)時，分別取出眼白、虹膜、角膜高光和外眼瞼表面。眼睛閉合得很好，眼球仍可能從外眼角或眉骨下方穿出。[新版臉型](kanpai/blender/anime/casting/quest/motionlab/cheers_exchange.py)讓眉骨順著眼球表面收進眼窩，後輩的眼白外緣也提早收回。嘴巴另查上排牙齒與從皮膚接到開口的 17 圈唇部網格。
4. **從側面複查笑容和髮型。** 前輩側笑只露出一邊牙齒時，先調牙弓深度，再看咬字時嘴唇還能不能閉上。後輩大笑時兩邊眉頭錯開一格抬起。短髮女生耳後的輪廓要能順著下巴轉彎。[調整髮束](kanpai/blender/anime/casting/quest/motionlab/cheers_flow.py)時把外層髮絲和內側髮束一起移動，保留髮根和每根髮絲的識別值，再算一次碰撞。
5. **在成片實際拍到的格數驗收。** [對照片](kanpai/blender/anime/casting/quest/motionlab/cheers_gaze.py)左欄是原始[角色設定稿](kanpai/blender/anime/atelier/references/heads.png)，中欄是圍桌初版，右欄是新版。兩段取同一格，人物各用固定的 400 × 400 像素裁切，保留點頭和眨眼。兩版有調整攝影機、頭髮和臉部造型，畫面差異包含這些因素。

三段雙人近景合計 116 個睜眼的角色姿勢。用相同節奏指定視線目標，從同伴的臉移向杯緣，再回到同伴。每位角色先分別統計兩眼的角度偏差，再讓六位角色等權平均，從 13.10° 降到 1.47°。

| 角色 | 近景睜眼格數 | 初版平均偏差 | 新版平均偏差 |
| --- | ---: | ---: | ---: |
| 後輩 | 24 | 17.55° | 1.18° |
| 主角 | 23 | 12.85° | 1.82° |
| 短髮女生 | 13 | 14.59° | 1.69° |
| 前輩 | 7 | 13.58° | 1.30° |
| 馬尾女生 | 26 | 9.52° | 1.49° |
| 店長 | 23 | 10.52° | 1.32° |

- 另從每人完整的 146 格取樣，包含切到其他人的時間。在碰杯前後 86 個睜眼看同伴的姿勢，平均偏差從 40.61° 降到 1.36°。六人各取靠杯的八格對準杯緣，從 4.37° 降到 0.99°。這裡從移動後的虹膜讀值，與圍桌初版只讀控制器的方法不同。
- 兩次表演各檢查 3,504 次眼球表面與眼皮的關係。初版有 876 次眼白、9 次虹膜碰到外眼瞼網格。新版兩項都是零。每格每眼各算一次眼白與一次虹膜，交疊不一定在鏡頭中可見。新版另有 876 次牙齒與外唇檢查，未見相交。
- 全段比對[握杯檢視器](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-review.zip)的手部資料，共 6,249,968 個頂點位置。換回杯把座標後最大差異為 0.00450 毫米。另取快門前、中、後共 438 個時刻，沒有測到兩人互相穿過或手臂穿入桌面。

**袖口的黑圈怎麼修**

第 41 格，後輩伸手時，襯衫袖口和前臂之間有一圈黑影。從[原版與新版的實測紀錄](kanpai/blender/anime/casting/quest/motionlab/cheers-shirts.json)找出離手腕最遠的區域。每邊沿袖口分成 17 區，[重新裁剪](kanpai/blender/anime/casting/quest/motionlab/cheers_tailoring.py)時保留開口斜度，讓靠手肘的一端少收些。把滾邊和內側反折一起改，前輩的錶殼比皮革錶帶更厚，試穿時先撞到錶帶，放大一圈後又碰到錶殼。最後只在錶面下方和兩側多留布，手腕內側依照原本的袖口調整。再套回同一套骨架和動作，重算衣料，分別檢查袖口外層、滾邊和反折內襯與皮膚、19 個手錶零件是否相交。

三人的六個袖口各取 16 格，每格量 4 圈，每圈 68 個點。只看握杯側最靠近手掌的一圈，布面到手臂網格的最近距離中位數分別為後輩右手 10.0 → 7.3、主角右手 11.7 → 7.6、前輩左手 19.5 → 12.7 毫米。這是外層布面到皮膚的距離，包含布的厚度。

這些角度只代表模型朝向指定目標的準確度。要評估表情是否自然，仍要看正常速度下誰先舉杯、誰在回應。碰撞檢查只覆蓋記錄中的網格和取樣時刻。玻璃杯身最接近時保留約 1.4 毫米的間隔，沒有模擬撞擊反彈或另加碰杯聲。握力與肌肉外形仍由杯重、動作和接觸位置估算。 [工作機重啟後如何繼續檢查和算圖](#長時間-cpu-算圖怎麼接著做)。若手部資料和場景對不上，可先[檢查手臂的頂點編號](#換場景後手真的離開杯把了嗎)。

## 從排排站到同桌碰杯

[看六人圍桌版](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-table-lyrics.mp4) · [三組舉杯與全景](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-table.jpg) · [看站位的半速對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-staging.mp4) · [看手腕的半速對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-compare.mp4) · [實際模型的檢查紀錄](kanpai/blender/anime/casting/quest/motionlab/cheers-table-clearance.json)

上一輪把手指校正好，拉回全景仍像在合照。六個人都向攝影機伸手，觀眾很難看出他們要跟誰碰杯。先把人物放進同一個空間，讓視線、杯口與肩膀有彼此可以回應的對象。三個雙人鏡頭都保留六套人偶、投影、玻璃折射和反光，近處經過的手或肩膀也要算進構圖。

1. **先定演員的站位。** 在 [`cheers_blocking.py`](kanpai/blender/anime/casting/quest/motionlab/cheers_blocking.py) 編輯 `MARKS`。公尺為單位，第三欄是繞地面法線的角度。先把兩個杯子在各格的軸心、杯口和杯底投到平面上。試著改兩人的相對角度和距離，讓杯子在選定的鏡頭內靠近。再把兩人當一組移到桌邊。也要看另一隻手會不會掃到旁人。
2. **留下原來的受力。** [`cheers_table.py`](kanpai/blender/anime/casting/quest/motionlab/cheers_table.py) 完成整段握杯、衣料和頭髮演算後，在人偶的根節點外加一層固定的平移和水平旋轉。杯把、手指、袖口與鞋底一起移動。每格都改站位會引入腳滑和額外加速度，這時須重新解算重心、衣料、頭髮和杯中液體。
3. **用杯口決定視線。** [眼神控制](kanpai/blender/anime/casting/quest/motionlab/cheers_eyeline.py)依照頭部的方向，先算對方杯口在眼睛的哪一側，再讓視線移回對方臉上。視線先走，頭部隔約 2 到 4 格再跟過去。頸部只分擔部分角度，頭轉好後要用新的頭部座標重算瞳孔方向。髮絲也要跟著重算。雙眼睜開後要檢查眼皮是否蓋住瞳孔，也要留意過度轉動造成的眼白。
4. **先試拍再調攝影機。** 最接近時看雙方的眼睛、嘴角和杯緣能不能分清楚。也看最初和最後一格，確保頭髮與字幕都有空間。剪接點兩側的快門取樣各自屬於自己的鏡位。移動眼位或改變俯角通常比硬扭手腕有效。
5. **分開驗收兩種接觸。** 杯把和手掌仍用前一節的皮膚檢查。兩位演員之間則用 [`cheers_clearance.py`](kanpai/blender/anime/casting/quest/motionlab/cheers_clearance.py) 量測各物件的世界座標範圍。先找能分開兩個凸包的平面，仍有疑義的網格再比對三角形。每格在快門開啟、正中、關閉各驗一次。杯壁的距離另用 [GJK 演算法](kanpai/blender/anime/casting/quest/motionlab/cheers_shell.py) 求上下界。
6. **跟前後鏡頭一起看。** 桌面採用前一場的餐具和下酒菜，蛋糕已撤下。和同場版比較時，注意人物左右位置與鏡頭長度也有變。全曲只換 28d 的 146 格，兩行歌詞、章節與原始聲軌沿用原版。

[上下對照的半速片](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-staging.mp4)把原站位放在上方，圍桌版放在下方。每一行都保留 1280×720 的畫面，同一時間點的兩格上下對齊。先只看兩人何時把臉轉向對方，再看握把的手在哪個角度會遮住表情。

### 怎麼分辨鏡頭和衣服的問題

店長的前臂原本順著鏡頭伸出來，袖口正對鏡頭，握把的手遮到了嘴角。先把相機移到側上方，保留手和杯把的相對位置。嘴角已經露出來，捲袖裡面那圈黑影仍在，接著才調裁片。

[捲袖調整程式](kanpai/blender/anime/casting/quest/motionlab/cheers_cuff.py)在原版選 16 格，把店長左右袖口各分成 12 區，量內摺、袖邊和手臂之間的最小距離。每區留出活動空間，用週期三次 B 樣條平滑收量。肩線不動，袖片、捲邊、裡布一起換紙樣。重算兩層衣料後，把六人的手臂、衣袖、杯把和裡布連同這次轉頭的動作一起再驗一次。可以從[調整前後的尺寸](kanpai/blender/anime/casting/quest/motionlab/cheers-sleeves.json)看出哪一側餘量最多。

第 97 格拿杯那隻手的袖口，內摺邊 72 個取樣點到皮膚的距離中位數由 27.9 毫米降為 18.1 毫米，最寬處由 46.0 降為 23.9 毫米。這組數值只描述該排頂點。整段相交檢查見紀錄裡的 `costumes`，依角色和快門時間點列出。

這次試拍發現前輩放下右手時，小指碰到桌沿。把[整張桌子與餐盤](kanpai/blender/anime/casting/quest/motionlab/cheers_supper.py)往鏡頭前移 14.6 公分，讓原來的收手動作有足夠空間。另一個調整是把每對角色各往彼此靠近約 2.5 毫米，縮小玻璃杯身的空隙。

| 演員 | 杯身最接近的格數 | 杯身凸包間距 |
| --- | ---: | ---: |
| 後輩和主角 | 56 | 約 1.42 毫米 |
| 短髮女生和前輩 | 64 | 約 1.41 毫米 |
| 馬尾女生和店長 | 97 | 約 1.41 毫米 |

- 六人每人取靠杯前後八格，計算眼球控制方向和杯口目標之間的平均角度。最初為 24.0°，只轉動眼睛時為 9.7°，讓頭頸跟著轉動後為 4.8°。這項估計只看控制器。實際的瞳孔方向還會受眼球形狀影響。
- 六位角色都用這版頭頸動作重新檢查手指、酒杯和衣服。每人分別測試快門開啟、正中和關閉時的 146 格，共 2,628 個姿勢。
- 每格核對手部檢視器的資料，把新站位的手臂表面轉回杯把座標。共比對 6,249,968 個頂點位置，最大差異為 0.00450 毫米。這也包含檢視器壓縮座標時的捨入誤差。
- 六人與桌面、餐具一起檢查了 438 個時間點。已檢查的跨角色、角色與桌面網格沒有發現相交。

這版把杯壁留在很接近的位置，沒加入碰撞反彈或額外音效。距離是玻璃杯身凸包的幾何間距。檢查範圍限於取樣時間點，逐根頭髮的自碰撞仍由每人本身的髮絲解算器處理。演員之間的髮絲、餐館所有裝飾和任意兩個取樣點之間的碰撞都沒有完整證明。

### 換場景後，手真的離開杯把了嗎

把短髮女生放回六人場景時，第一格一度顯示手臂偏了 30 公分。把皮膚的頂點逐一對回原位後，發現 Blender 細分出的 7,173 個點裡，有 3,585 個的編號換了。兩個編號相同的點可能分別落在指尖和手肘。

1. 在[握杯資料匯出](kanpai/blender/anime/casting/quest/motionlab/grip_capture.py)時記下手臂與杯把的關係，核對每個點在皮膚未變形時的座標。先確認關節、指腹修正檔和檢視器來自同一版。
2. 只在第一格用[未變形的座標配對](kanpai/blender/anime/casting/quest/motionlab/cheers_hand_ids.py)。每個點都要有唯一的對應，拒絕重複、缺漏和歧義。固定這份對照到最後一格。每格再量手臂相對杯把的位置，沿用原本 0.01 毫米的上限。如果直接在動作中的皮膚上找最近點，反而可能漏掉手指滑動。
3. 先跑[單人檢查](kanpai/blender/anime/casting/quest/motionlab/cheers_hand_probe.py)。每人第 146 格複製一份參考資料，刻意把一個點沿杯把座標的 Y 軸移動 0.1 毫米。六個錯誤都應被抓到，再用原始資料跑完[六人同場檢查](kanpai/blender/anime/casting/quest/motionlab/cheers_exchange_check.py)。[這次的單人紀錄](kanpai/blender/anime/casting/quest/motionlab/cheers-hand-probe.json)包含每隻手重排的點數、原始最大差異和故意偏移後的數值。這能驗證資料一致性，握杯的力道與造型仍要靠近景判讀。

這輪六人單獨測試的最大差異為 0.004504 毫米，故意偏移後量得 0.097766 到 0.102160 毫米。要重做這個測試，在 [motionlab 目錄](kanpai/blender/anime/casting/quest/motionlab/README.md#在-cpu-重拍同一段)完成握杯解算和 `cheers_capture.py`，沿用該節的 `$out/arms`、`$work` 和 `$cache`，再執行以下指令。

```bash
blender_run cheers_hand_probe.py "$work" "$cache" "$out/arms" "$out/cheers-hand-probe.json"
```

如果手部檔案的雜湊值對不上，先保留舊檔，另開目錄重新解算、檢查和匯出同一版角色。

### 長時間 CPU 算圖怎麼接著做

居酒屋重拍分成三種工作，分別保存。這次工作機斷線時，最後一行紀錄提到第 90 格。檢查第 85 到 96 格的檔案，發現這一組還沒結束。重新連線後，程式讀回前七組，從第 85 格繼續量，最後拿到[完整的 438 個取樣時間點](kanpai/blender/anime/casting/quest/motionlab/cheers-exchange-clearance.json)。

| 工作 | 保留什麼 | 重開後怎麼核對 |
| --- | --- | --- |
| 單人試穿 | 每人的動作、臉部檢查、掌部修正與衣袖檢查結果 | 核對程式、角色輸入、快門參數和結果的雜湊值，重新驗證衣袖。更換裁片或角色動作後重算。 |
| 六人同場 | 每 12 格存一組，最後一組為第 145、146 格 | [分段檢查程式](kanpai/blender/anime/casting/quest/motionlab/cheers_sections.py)比對場景、服裝、三個快門時間點和資料內容。已完成的片段仍重新核對手臂與杯把，維持整段固定的頂點對應。 |
| Cycles 逐格渲染 | 每格的 PNG 和同名 JSON，另存整段的設定與模擬紀錄 | [拍攝程式](kanpai/blender/anime/casting/quest/motionlab/izakaya_stage.py)先檢查設定，再核對格號和 PNG 的 SHA-256。完整影格會跳過。換鏡位、取樣數或模型後改用新目錄。 |

先確認原來的 Blender 行程已結束，以免兩個程序寫入同一格。在 [motionlab 目錄](kanpai/blender/anime/casting/quest/motionlab/README.md#在-cpu-重拍同一段)完成握杯解算和手部匯出，沿用 `$work`、`$cache`、`$out/arms` 和 `blender_run`。中斷後只要以相同參數重跑中斷的那一步。

```bash
take="$work/exchange-retake"
blender_run cheers_sections.py "$work" "$cache" "$take/check" \
  --width 1280 --shutter 126 --passes 10 --jobs 3 --layers "$out/arms"
blender_run cheers_exchange.py "$work" "$cache" "$take/final" \
  --width 1280 --samples 44 --shutter 126 --passes 10 --jobs 3
```

[測試](kanpai/blender/anime/casting/quest/motionlab/test_cheers_sections.py)會刻意漏掉一組、調換快門取樣或改變資料，確認程式會擋下不完整的紀錄。這裡的 13 組都屬於同一段連續動作，衣服與髮絲沿用整段模擬。

## 從一個笑容看出舉杯的重量

看[同格對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-compare.mp4)時，先遮住酒杯，留意肩膀有沒有聳起、視線落到哪裡。再看酒杯停住時，手指和空著的那隻手有沒有跟著停住。這次第 28d 鏡的六個人各有一個回應別人的時機。最容易辨認的例子是短髮女生收手到胸前、馬尾女生張開手掌接話。

### 先留住接觸，再改動作

1. **把上一版留在相同的時間軸上。** 從[舊版握杯](kanpai/blender/anime/casting/quest/motionlab/kanpai-grip-720p.mp4)和同一份 146 格骨架出發，保留腳步、人物站位和歌曲節拍。[動作控制](kanpai/blender/anime/casting/quest/motionlab/cheers_motion.py)分開安排準備、抬杯、回應和收手。重心先在胸腰轉移，鎖骨跟上，肘部和杯子的軌跡各自有弧度。手肘落點由原本的雙骨 IK 解出，沿前臂分攤旋轉。試著只改一個人的 `BEATS`，就能看清動作節奏的影響。
2. **把握把當成尺。** 在杯把座標檢查手腕有沒有滑走。再量五指末端的位置和每指兩個關節的彎曲角，保留拇指支撐、無名指跟進和小指放鬆的時間差。[皮膚修形](kanpai/blender/anime/casting/quest/motionlab/cheers_anatomy.py)沿手臂改變腕部截面，在拇指根部留凹面，讓手背肌腱延續到前臂。接著才用五個指腹和兩個掌墊的受力調整壓扁與回彈。看數值時要分開「骨頭轉了多少」「皮膚變了多少」與「攝影機拍到多少」。
3. **空手也要有動機。** [另一手的 IK](kanpai/blender/anime/casting/quest/motionlab/cheers_gesture.py)在角色胸腔的局部座標設定目標，讓手掌回到胸前、跟著應答或放鬆。各指分開決定張開角度和起動時間。前輩的右前臂原本向內碰到外套，移出一點再重解手肘，測試時連袖窿一起檢查。
4. **讓眼睛先找到人。** [眼神和表情](kanpai/blender/anime/casting/quest/motionlab/cheers_acting.py)把視線、頭部傾斜、嘴角、左右臉頰和眨眼分開控制。頭轉過去時，眼球會回補一部分角度。大笑前留出吸氣和聆聽的時間，保留原曲既有的閉唇格。[六種頭型](kanpai/blender/anime/casting/quest/motionlab/cheers_faces.py)分別調整虹膜、鼻尖、臉頰、下顎和嘴寬，也調整瀏海與髮頂的體積。檢查時看張眼、閉眼和轉頭三段，尤其留意眼鏡有沒有碰到臉頰。這次把主角和前輩的鏡框前緣分別上移約 4.9 和 2.6 mm，後端仍留在耳朵上。店長的髮根跟著頭巾邊緣收束，頭頂保留高度。
5. **重算衣料和接觸。** 折肘時要檢查內襯和外袖。馬尾女生右肘彎過 92° 後，[袖片修正](kanpai/blender/anime/casting/quest/motionlab/cheers_cloth.py)才開始逐漸生效。保留袖口和袖窿的縫合點，再算兩層衣料。前輩的問題出在手臂動線，改上一步的目標就能處理。先看衝突發生的位置，有助於選對修法。
6. **在出片尺寸看一遍。** [個人鏡頭](kanpai/blender/anime/casting/quest/motionlab/cheers_portrait.py)從眼睛、杯把和杯身取跟拍中心。前臂正對鏡頭時，手腕和深色袖口可能疊成一圈。換角度後要複查握把會不會被杯身遮住。在有歌詞的畫面，將持杯的 15 個指節末端投影到 1280 × 720 畫面，為雙行字幕和指腹厚度保留空間。

### 髮絲卡住時先重現那一格

前輩在第 45 格有一對線段重疊 1.195 微米。用同一組髮根權重重算四次，位置都沒改變。先保存該格的髮根、半徑、引導曲線位移和纖維索引，再以原場景重現。這次保留原始十輪求解，只有在三次局部重算仍有重疊時，才在[第四次修正](kanpai/blender/anime/casting/quest/motionlab/cheers_fibre.py)將髮根最小移動權重從 0.0029 暫時提高到 0.014。還原權重後核對根部和全絲位移上限，再檢查剩餘的碰撞。這一格只有 4 個控制點改變，最大移動 1.36 微米。碰撞紀錄以超過 1 微米的重疊為準。

用 `photography.root_projection.frames` 找出受影響的角色和格號，再看 `grooms` 裡各人的 `refinements`。每次重算都記下候選重疊量和程式版本。單人和多人鏡頭在同一格要有相同的髮絲檢查結果。

### 用剪輯保留笑容的起落

如果近景只有半秒，切入的時機就會決定觀眾看到眼神還是笑到閉眼。馬尾女生的第 50 到 63 格有 8 格雙眼閉合控制值都大於 0.95。把她在正片的出場提前到第 31 到 44 格，可以看見她抬杯回望、嘴角慢慢上揚。這時候杯子還低，所以鏡頭也得跟著退一點、往下移，重新檢查杯底和手指的位置。

同一個動作在 45 格的表演試片裡可以留得更久。短髮女生第 70 到 72 格笑得瞇起眼，如果第 73 格就切走，會漏掉她看回朋友的瞬間。把尾端延到第 78 格，再讓下一個人入鏡。用 [test_cheers.py](kanpai/blender/anime/casting/quest/motionlab/test_cheers.py) 檢查每個單人鏡頭的第一格、試片的頭尾和字幕安全範圍。最後看一次原速，確認節拍接得上。

### 把杯把鎖在畫面上看手指

[杯把特寫](kanpai/blender/anime/casting/quest/motionlab/kanpai-cheers-pressure.jpg)的 [82 mm 鏡頭](kanpai/blender/anime/casting/quest/motionlab/cheers_macro.py)跟著杯把轉動，連畫面裡的杯口傾角也保持一致。先拍剛握著杯子的第 1 格，再從七處接觸資料挑出五個指腹，找它們正向力合計最高的那一格。兩次拍攝都用目標平面寬度 320 mm 的構圖。這個平面每毫米有 4 個像素，離相機較近或較遠的指節會受透視影響。用 [cheers_pressure.py](kanpai/blender/anime/casting/quest/motionlab/cheers_pressure.py) 對照兩次的杯把、杯身中心、杯口、杯底與腕關節投影，偏移超過 0.01 像素就檢查攝影機和手腕是否滑動。

### 怎麼判讀檢查結果

看[逐格記錄](kanpai/blender/anime/casting/quest/motionlab/cheers-tracks.json)和[幾何檢查](kanpai/blender/anime/casting/quest/motionlab/cheers-geometry.json)時，用 `retake` 裡的 `peak_bend_deg` 比較前臂與掌骨方向的最大夾角。`peak_shoulder_rise_mm` 以胸腔跟著轉動的中立鎖骨為基準。兩者各自取全段最高值，可能落在不同的格。角度變小只能說明這一版少了極端折腕。自然度還得看肩膀的節奏、眼神與手勢是否合拍。

[重算說明與六人量測](kanpai/blender/anime/casting/quest/motionlab/README.md#六人舉杯的眼神和手勢)列出完整步驟。每格取快門開始、中心和結束三個姿勢，共 2,628 組。這樣能找出中心格看不到的衣袖穿插，仍可能漏掉取樣之間或檢查範圍以外的碰撞。握力來自杯重和慣性估算，肌肉外形由骨架、負載和皮膚修形共同驅動。這版沒有量測真人握力、重新錄製六人逐指動捕或做完整人體組織的有限元素模擬。

## 從舉杯的重量修手指和前臂

這次只重拍居酒屋第 28d 鏡。上一次先校正了杯把和手腕的位置。抬杯到最高點，即使杯把沒有滑動，整隻手仍容易像一塊硬塑膠。這次把注意力放在三件事上，分別是誰先出力、掌墊怎麼承重，以及放慢動作時肌肉如何鬆開。

### 在自己的角色上重做

1. **先定杯重和支點。** 在手把中段放局部座標，以公尺記下杯心與把手的偏距。從[杯子負載](kanpai/blender/anime/casting/quest/motionlab/grip_load.py)調整空杯質量、液面與半徑。這組卡通杯特別大，裝滿後等效質量約 1.66 至 1.88 公斤。換成咖啡杯時，半徑、重量、重心和手指間距都要重算。
2. **讓肩膀提前，手肘留出弧線。** [骨架演出](kanpai/blender/anime/casting/quest/motionlab/grip_motion.py)先讀舊版的杯速、加速度與傾斜量。每個人的鎖骨提早約 2 至 5 格，肘部和手掌依次跟上。用雙節 IK 保持上臂、前臂長度，前臂分攤旋轉。從側面量肘、腕和四指根的連線，另查腕部截面的旋轉。只盯手腕骨的局部角度會漏掉手背線條。
3. **解五指和兩塊掌墊。** 用新軌跡求玻璃杯和液體的合力與力矩。將它分配到七個接觸區，每區有法向、繞把手方向與上下方向三個分量。限制法向力為正，切向力落在摩擦錐內，這版摩擦係數設為 0.62。拇指對握，食指和中指控制杯頭，小指側掌墊抵住杯身外伸帶來的轉矩。每個人會有不同的握法，同一條杯子軌跡也可能有多組合理的受力。
4. **讓接觸面反過來影響握力。** [指腹求解](kanpai/blender/anime/casting/quest/motionlab/grip_contact.py)在每片三角面取七點估計貼合面積。距杯把 0.15 mm 內算完整貼合，到 0.52 mm 平滑淡出。皮膚壓扁後，支點也會移動。[網格烘焙](kanpai/blender/anime/casting/quest/motionlab/grip_tissue.py)用新支點回算受力，交替更新到差值低於 0.035 N，再檢查指縫和三角面的邊緣。若拇指和食指相交，直接修改接觸和對握位置，不能只把整手外移。
5. **把用力和鬆開傳到前臂。** [肌肉變形](kanpai/blender/anime/casting/quest/motionlab/grip_muscles.py)用屈肌群、伸肌群、肱橈肌與旋前肌四個控制區。每個肌腹以橢球近似，收短為原長的 `λ` 時，兩個橫向半徑乘上 `1 / √λ`。這樣可保住該橢球的體積。另做掌根兩側、掌指關節、手背肌腱和腕部皮膚的變形。長袖下方用相同收縮量逐段更新碰撞體，再解內襯、外衣。這套方法不含人體組織的有限元素分析。
6. **最後在實際光線下看指節。** 先看輪廓，再看彎曲處的皮膚。這次暖色主光會抹平小於一條網格邊長的皺褶。[指節材質](kanpai/blender/anime/casting/quest/motionlab/grip_detail.py)依角色綁定姿勢建立手背座標，在關節兩側放短弧線，並用當格形變調節起伏與色澤。換膚色與光源要重新試拍，避免環形皺紋讓手指像拼裝零件。

### 怎麼驗證

[重建命令與六人數值表](kanpai/blender/anime/casting/quest/motionlab/README.md#六人握杯的受力與肌肉變形) · [逐格資料](kanpai/blender/anime/casting/quest/motionlab/grip-tracks.json) · [檢查報告](kanpai/blender/anime/casting/quest/motionlab/grip-geometry.json)

- **看動作。** 先看手指收緊、杯口減速、肩膀落回去三個時刻。六人最高手腕偏折從 9.52° 降至 8.21°，最大殘餘扭轉從 8.87° 降至 6.59°，肩膀最大抬升從 25.94 降至 21.56 mm。保留每人的差別。這些數字是這一鏡的比較值，換姿勢沒有理由沿用同一個角度。
- **看肉感。** 手掌和前臂因肌肉控制分別移動最多 2.23 和 2.47 mm，另有握把校正。關掉杯把後，選拇指、食指或掌墊，就能看原本被遮住的接觸帶。面積是依間距加權的估計值。數字來自動畫控制和模型尺寸，沒有量測演員逐指握力。
- **隔離變形來源。** [逐格檢視檔](kanpai/blender/anime/casting/quest/motionlab/kanpai-grip-review.zip)解壓後開啟 `kanpai-grip.html`。選短髮，停在第 39 格。固定手腕、指節和杯子，切「只看骨架」和「加上肌肉」比較手背，再切「完整握杯」看指腹如何壓扁。前兩個狀態刻意關閉接觸校正，檢查穿模要切回最後一項。接著移到第 58 格，食指法向力從約 51.2 N 退到 39.5 N，貼合面積從 61.8 降至 52.6 mm²。這是杯子仍握著，手指卻已經放鬆的例子。
- **查穿模。** 每人每格在快門開啟、中心和關閉各測一次，共 2,628 組。這類離散檢查對快門內的突跳有幫助，無法排除取樣點之間的所有交疊。再檢查輸出的 PNG、影片時碼、日中雙語字幕與原有音軌。

## 居酒屋握杯時的手腕

[5.84 秒雙語片段](kanpai/blender/anime/casting/quest/motionlab/kanpai-izakaya-lyrics.mp4) · [六人握杯特寫](kanpai/blender/anime/casting/quest/motionlab/kanpai-izakaya-hands.mp4) · [手腕前後對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-izakaya-wrist.jpg) · [手背與虎口](kanpai/blender/anime/casting/quest/motionlab/kanpai-izakaya-palms.jpg) · [離線關節檢視器](kanpai/blender/anime/casting/quest/motionlab/kanpai-izakaya-rig.html) · [CPU 重建步驟](kanpai/blender/anime/casting/quest/motionlab/README.md#重建居酒屋) · [原速對照與彎折曲線](kanpai/blender/anime/casting/quest/motionlab/kanpai-izakaya-compare.mp4) · [下載逐格檢視器 ZIP](kanpai/blender/anime/casting/quest/motionlab/kanpai-izakaya-review.zip)

**把影片停在短髮女生剛舉高杯子的那一格。** 在檢視器選短髮、第 63 格，先沿手臂看向杯子，再轉到側面。上一輪肩膀已經放低，手腕到四個指根的方向仍然偏離前臂約 24.8°。這次同格約 6.8°。看完整段時，還要留意手腕有沒有突然變細、杯把有沒有在掌心滑動，或袖口轉得比前臂快。

**離線看兩版的動作。** 下載本節的 ZIP 並解壓縮，用瀏覽器開啟裡面的 HTML。先選角色再按「播放」，兩欄會一起抬杯並停在最後一格。切到「居酒屋與側拍」可以對回原鏡。「手背與虎口」固定在第一次舉高的瞬間。若要判斷前臂朝鏡頭伸時的彎折，切到「轉動骨架」拖曳視角。

### 怎麼量手腕

用肘心到腕心作第一條線，腕心到食指、中指、無名指和小指掌指關節的平均位置作第二條線。算兩個單位向量內積的反餘弦，得到掌背相對前臂的偏角。拇指對握時朝向不同，單獨檢查接觸。前臂旋轉要先扣除彎曲，再量繞前臂長軸剩下的扭轉。換骨架時，可以先找這些位置再做骨名對應。

下表把[前一輪舉杯](kanpai/blender/anime/casting/quest/motionlab/toast_acting.py)和[這次演出](kanpai/blender/anime/casting/quest/motionlab/izakaya_motion.py)用相同方式重算，取各人 146 格中的最大值。舊章節「手腕最大彎折」量到腕骨尾端，兩種角度的終點不同。量杯柄接觸時，將手掌和五指分成六區。每格分別找各區距杯柄最近的網格頂點，最後一欄列出這些距離的最大值。

| 角色 | 上輪掌背偏角 | 本次掌背偏角 | 本次肩膀抬升 | 杯柄接觸間隙上限 |
| --- | ---: | ---: | ---: | ---: |
| 短髮 | 24.8° | 7.9° | 16.3 mm | 0.220 mm |
| 後輩 | 24.0° | 9.5° | 22.6 mm | 0.261 mm |
| 馬尾 | 27.5° | 8.6° | 18.5 mm | 0.227 mm |
| 店長 | 25.5° | 8.1° | 23.6 mm | 0.360 mm |
| 主角 | 27.4° | 8.4° | 25.9 mm | 0.264 mm |
| 前輩 | 26.7° | 9.5° | 25.5 mm | 0.284 mm |

在動作對照影片中，兩欄的攝影機分別跟著手腕移動，用相同的焦距、快門和時間點。曲線和數值來自關節的三維位置。把手臂朝向鏡頭時，畫面裡的夾角可能比實際值小得多。

這些數字描述這場戲，換杯型、負重和持物方式時要重新試。手指貼得近只能說明接觸位置，不能由此推算摩擦力或杯子多重。

### 為什麼手腕拉直了，手還是沒握緊

[![短髮第 63 格，調整拇指前後的虎口](kanpai/blender/anime/casting/quest/motionlab/kanpai-izakaya-thumb.jpg)](kanpai/blender/anime/casting/quest/motionlab/kanpai-izakaya-palms.jpg)

第一輪試拍已經通過杯柄距離檢查。從另一側俯拍才看到，短髮的拇指根部貼著把手，指腹離食指還有 5.75 mm。前輩那一格有 9.24 mm。上圖左右是短髮同一格的局部放大，右圖重拍時也拉開取景，讓杯口完整入鏡。

[校正工具](kanpai/blender/anime/casting/quest/motionlab/izakaya_thumb_fit.py)讓同一隻手試握一系列角度，量細分後的兩個指腹，用[沒有互穿的姿勢](kanpai/blender/anime/casting/quest/motionlab/izakaya-thumb.json)估算指骨位置和皮膚間隙的關係。每格用二分法求拇指要再彎多少。主角和後輩的虎口較短，從拇指根部硬轉會把掌心擠到一起。這兩人改從掌指關節開始彎，讓拇指末節分擔更多角度。

最後要用成品皮膚重新量一次。六人的拇指末端到食指間距落在 0.34～0.78 mm。持杯手腕心的截面，前後兩格的寬度最多相差 0.019 mm，厚度最多相差 0.0492 mm。這三個量分別用來查指尖懸空、蒙皮收窄和手腕扁塌。[換手型時的步驟](kanpai/blender/anime/casting/quest/motionlab/README.md#換手型或換把手時)會重做同一組檢查。

### 從哪裡改

1. **先排大動作。** 保留原來的站位、手指表演和表情曲線。讓胸口和鎖骨先向前，手肘沿弧線送杯，停下時肩膀回落，空手晚一點跟上。[兩節 IK](kanpai/blender/anime/casting/joints.py)固定上臂和前臂長度。用食指到小指的方向約束握姿，讓前臂的兩段分擔旋轉。握住時把杯柄掛在相同的局部座標，杯口的傾斜可以獨立微調。這裡是向鏡頭敬酒，杯子彼此有距離。
2. **再看指節和虎口。** [手掌形狀](kanpai/blender/anime/casting/quest/motionlab/izakaya_palm.py)在綁定姿勢修掌根、大魚際、指腹與指節，指甲各自保留硬面。在細分後的手上按杯柄形狀做局部壓平，讓周圍皮膚略微鼓起，將校正值記在穩定的材質座標上。這樣換 Blender 執行緒數，細分點重新排序也能找到原本的地方。[掌背的色澤和凹凸](kanpai/blender/anime/casting/quest/motionlab/izakaya_finish.py)跟著手指走，不改碰撞面。這是接觸形變和著色，沒有解算肌肉、骨骼和脂肪組成的軟組織。
3. **檢查骨架外面的輪廓。** [切面工具](kanpai/blender/anime/casting/quest/motionlab/izakaya_section.py)在每人雙腕各切七個截面，量細分、蒙皮及握杯變形之後的寬度、厚度和中心位置。左右手合計 12,264 個截面。前輩的[錶帶與錶面](kanpai/blender/anime/casting/quest/motionlab/izakaya_watch.py)也要跟著前臂轉，另測錶面、袖口和皮膚的相對位置。
4. **袖口和內襯一起試。** 把短髮和馬尾的袖子分別放長 49 mm 和 44 mm，按前臂重裁袖口，保留鬆緊帶的細褶。這場戲共用 88 塊模擬裁片，每塊分表布和內層，各自有位置和速度。[XPBD 布料求解器](kanpai/blender/anime/casting/cloth.cpp)每格走四小步，每小步迭代六次。粗網格上的間距足夠，細分後的袖山仍可能反折。[袖子修整](kanpai/blender/anime/casting/quest/motionlab/izakaya_layers.py)固定肩縫和袖口，按布面方向分散局部壓縮，再以表布法線限制裡布的深度和滑動。店長的短袖在腋下收緊時，開口邊緣會吸進遠處的布。這裡把袖口附近的接觸搜尋範圍縮到 16 mm，重測抬手和收手。最後檢查成品表布和裡布的實際三角面。裁片會合併成物件，37 對成品表面共檢查 5,402 次。
5. **最後打側光看頭髮。** [髮型修整](kanpai/blender/anime/casting/quest/motionlab/izakaya_hair.py)把厚髮束的輪廓打散，保留較暗的髮根，讓不同長度的髮尾沿切線分開。用[髮絲求解器](kanpai/blender/anime/casting/strand.cpp)檢查各角色自己髮型內有機會碰到的線段，再回居酒屋看轉頭時輪廓和高光會不會一起硬梆梆地移動。

**髮絲推開後，再找一次鄰近的髮絲。** 第 29、58、129、136 格，後輩的髮絲在十輪求解後還有交疊，最深約 0.132 mm。第 136 格即使重算到二十輪，仍有六處沒解開。先保留這格算好的髮形，重新搜尋附近的線段，只把相撞的點和相鄰線段推開。這四格各多做一次搜尋和局部校正就通過了。每格在後輩的 476,326 個取樣點中改動 322 到 760 個，位移最大約 0.136 mm。校正後對照原本的導引位置，再查一次髮根和髮身的移動上限。[補拍程式](kanpai/blender/anime/casting/quest/motionlab/izakaya_refine.py)會把舊格備份，再算出整張新圖。

[驗證紀錄](kanpai/blender/anime/casting/quest/motionlab/izakaya-geometry.json)分開列出人物、手腕截面、持杯接觸、袖口、內襯、臉部、髮絲和攝影機。衣物檢查只涵蓋列出的物件配對，髮絲在每格曝光中點取樣，兩者都不能保證任意兩格之間絕無穿透。六人使用既有動捕、手勢和 GNM 表情資源，這次沒有另外拍動捕、訓練模型或叫用付費 GPU。

## 六人舉杯與臉型校正

[原速試片](kanpai/blender/anime/casting/quest/motionlab/kanpai-toast.mp4) · [設定、棚拍與動作半速並排](kanpai/blender/anime/casting/quest/motionlab/kanpai-toast-design.mp4) · [同格前後對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-toast-compare.jpg) · [可轉角度的骨架](kanpai/blender/anime/casting/quest/motionlab/kanpai-toast-rig.html) · [重建指令](kanpai/blender/anime/casting/quest/motionlab/README.md#六人舉杯與臉型校正)

**先把杯子轉到側面看。** 第 28d 鏡裡六人各拿一杯。正面看，主角的前臂幾乎縮在杯子後面，容易把透視縮短誤認成手腕折斷。下載[骨架檢視器](kanpai/blender/anime/casting/quest/motionlab/kanpai-toast-rig.html)，按「舉杯高點」，切換正面、持杯側和俯視。兩欄使用同一個動作格，空心圓是隨胸廓移動的肩關節起點。先看肩膀有沒有衝向耳朵，再看手肘還能不能吸收杯子的重量，最後檢查手指有沒有跟著握把走。

### 六個人分開看

以下比較[原始骨架與修正版](kanpai/blender/anime/casting/quest/motionlab/toast-audit.json)持杯側各 146 格的極值。每人的峰值可能發生在不同格。肩膀抬升量以當格胸廓帶動的靜止鎖骨為基準。手肘伸直是 0°，腕角取前臂和腕骨的夾角。

| 角色 | 原本最明顯的動作問題 | 肩膀最高抬升 mm | 手肘最小彎曲 ° | 手腕最大彎折 ° |
| --- | --- | ---: | ---: | ---: |
| 主角 | 聳肩，袖山向後鼓 | 76.3 → 34.3 | 75.4 → 49.0 | 28.5 → 21.5 |
| 後輩 | 上臂抬高，前臂縮在身前 | 59.1 → 28.7 | 65.6 → 48.9 | 27.9 → 18.1 |
| 前輩 | 肩膀往前頂，最大前移 105.0 → 71.3 mm | 72.2 → 34.1 | 46.8 → 52.2 | 25.0 → 19.5 |
| 短髮 | 手肘快打直，靠手腕折回來捧杯 | 36.1 → 22.4 | 18.5 → 39.7 | 44.2 → 19.5 |
| 馬尾 | 持杯手快伸直，彎肘時袖子起碎摺 | 54.9 → 24.7 | 23.5 → 42.5 | 36.7 → 22.2 |
| 店長 | 手腕繞著杯柄轉，前臂幾乎立起來 | 58.3 → 32.0 | 78.8 → 53.1 | 37.9 → 18.3 |

**手肘沒有通用的目標角。** 主角、後輩、店長需要把杯子送出去，兩位女生則要在最高點保留多一點彎度。六人的杯口峰值加速度都下降，但後輩只從 1.384 降到 1.365 m/s²。手臂自然度還要配合鏡頭、動作節奏和表情看。[逐格數據](kanpai/blender/anime/casting/quest/motionlab/toast-audit.csv)保留兩版各人的腕角、肘角和杯口路徑量測。

### 怎麼重用已有的動作

1. **先保留演員本來的重心。** 從 Casting 的 28d 讀出 25 fps 全長動作，使用原有 MakeHuman hm08 與 libigl ARAP 身型、腿、胸廓和頭部。記下左右肩、肘、腕、五指骨段及杯柄的座標。先單人試拍，免得把別人的杯子或背景遮擋誤當成關節問題。
2. **把施力順序拉開。** [動作解算](kanpai/blender/anime/casting/quest/motionlab/toast_performance.py)把原來手腕高度的變化和每個人的預備、舉杯、回應節拍混合。鎖骨跟著胸廓轉，先帶一點前移，再讓上臂、前臂送杯。用既有的 [triangle 雙骨 IK](kanpai/blender/anime/casting/joints.py)和各自臂長解手肘，把前臂旋轉分配到 Forearm 和 Twist。空手側也重新求解，避免另一邊僵住。
3. **用杯柄做局部座標。** 固定握把軸到手腕的相對位置，保留原來每手 15 段手指的親子旋轉，把杯身繞握把軸偏轉到手指可見的位置。這項改動可以改變杯口位置。原版和新版都要重查皮膚與玻璃。腕骨不滑動仍可能有指尖離杯的空隙，這輪估算離握把軸表面的最小徑向間隙約 0.24 至 1.69 mm。
4. **把肩關節與袖山分開驗。** 先固定同一版骨架，只開關[衣袖修形](kanpai/blender/anime/casting/quest/motionlab/sleeve_fit.py)。沿布紋保留每一列頂點，在骨架變形後抑制袖山反折，縫線使用相同位移。馬尾的針織袖換純色材質仍有顆粒，最後只在兩袖中下段加權平滑，避開袖窿與袖口。這是逐姿勢網格修形，沒有加入全身多層布料模擬。播放快取不能直接疊在同一件衣服的 drape 快取上。
5. **比對同一台相機的結果。** [左中兩欄](kanpai/blender/anime/casting/quest/motionlab/kanpai-toast-compare.jpg)共用新頭模、燈光與持杯側相機，切換手臂、杯子和衣袖。右欄再換到正面偏側，檢查表情及手指遮擋。[袖口檢查](kanpai/blender/anime/casting/quest/motionlab/toast-sleeves.json)涵蓋六人左右袖各 146 格。袖山相鄰兩段布紋的折角第 95 百分位，主角從 27.0° 降至 5.6°，店長從 40.8° 降至 19.7°。這個角度量的是衣料。

兩版的兩隻手臂都逐格檢查與自己杯子的接觸。短髮女生在側拍看起來像用另一隻手托杯底，實際上空手側和杯子的包圍盒全程相隔至少 2.47 mm。這是距離下限。

這次沿用專案內已備好的骨架、手部動作及 GNM OpenXR 表情曲線。沒有重訓模型、加入新動捕或執行 Modal。需要重新估全身姿態、處理腳滑或換布料材質，再看[工具分工](#哪些工具值得用)。若改成多人碰杯，先在場景座標約束各杯口同一格靠攏，再回解手臂、檢查不同人的杯身與手指。這次六人朝鏡頭舉杯，杯緣沒有相碰。

### 對齊設定稿和笑容

[把設定、上一版和本次棚拍並排](kanpai/blender/anime/casting/quest/motionlab/kanpai-character-compare.jpg)時，可以看到短髮女生的耳後和後頸補上髮量，主角和前輩的臉頰更飽滿。仍有幾處差異。馬尾的額髮比設定集中，後輩的劉海蓋住較多額頭，店長臉頰的轉折也比設定硬。兩次攝影棚的燈光與取景有調整，這張表適合看成像結果。想單獨比較網格，就鎖住同一套表情、燈和相機，再替換頭模。

[六人棚拍對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-character-cast.jpg)每組上排為設定稿，下排為 3D。先比耳朵、瞳心、鼻尖、嘴角和下巴的位置，再比髮型的外輪廓。這是照圖手調，沒有一鍵從設定稿還原背面和遮住的部位。不要把更換鏡頭或燈光帶來的改善都算成建模進步。

- [頭模](kanpai/blender/anime/casting/quest/motionlab/character.py)逐人調整瞳距、虹膜、鼻尖、嘴部位置和下顎。主角保留眼鏡下的臉頰厚度，後輩調整額前髮流和露齒幅度，前輩放寬笑起來的下臉，店長拉開鼻子與笑口的距離。短髮補耳後內層並內收髮尾，馬尾把額髮往眉弓帶。外層髮束和附著細髮一起移動。
- [女生三種表情](kanpai/blender/anime/casting/quest/motionlab/kanpai-character-expressions.jpg)依序看微笑、開口和大笑。先調眼白露出的範圍，再一起修眉毛、睫毛和閉眼形狀。舌頭基準與張嘴形狀鍵用相同座標，避免笑到一半突然往上跳。
- [視線與節拍](kanpai/blender/anime/casting/quest/motionlab/toast_acting.py)沿用 [OpenXR 曲線](kanpai/blender/anime/casting/quest/motionlab/xr-curves.json)。先短看杯口，再看對面的人，嘴角先動、臉頰晚一兩格跟上。短眨眼和笑到閉眼分開調時長。店長第 89 格殘留極小的張嘴值，放鬆時唇縫曾達 0.498 mm。加入平順的閉口區間後，最大值降至 0.130 mm。
- [實際變形網格檢查](kanpai/blender/anime/casting/quest/motionlab/toast-geometry.json)逐格覆蓋 1,752 次單眼狀態和 1,460 次眼鏡檢查。閉眼接縫、瞳心位置、放鬆的唇縫和眼鏡接觸都要檢查。這些測試無法衡量角色討喜程度。仍可見部分髮束連成一片，側轉和笑容需要在正片燈光下繼續確認。

### 從棚拍回到居酒屋

**先驗六人同場的距離。** [檢查程式](kanpai/blender/anime/casting/quest/motionlab/toast_spacing.py)依次算出每人的酒杯、左右手臂與衣袖在舞台座標的包圍盒，再按相同格號比對。這樣做，記憶體只需要容納一個人的變形網格。共 146 格，每格 15 組杯對杯、60 組杯對別人的手臂與衣袖，[10,950 次檢查](kanpai/blender/anime/casting/quest/motionlab/toast-spacing.json)的包圍盒都分開。兩杯最小間距至少 305.787 mm，杯子與另一人的手臂及袖子至少 45.921 mm，後者出現在第 139 格的馬尾與店長右手。這是每格取樣的保守下限，未檢查格與格之間的連續碰撞。

[同一瞬間的四個角度](kanpai/blender/anime/casting/quest/motionlab/kanpai-toast-location.jpg)包括[全景](kanpai/blender/anime/casting/quest/motionlab/kanpai-toast-ensemble.jpg)、[短髮和後輩](kanpai/blender/anime/casting/quest/motionlab/kanpai-toast-bob-junior.jpg)、[馬尾和店長](kanpai/blender/anime/casting/quest/motionlab/kanpai-toast-pony-host.jpg)以及[主角和前輩](kanpai/blender/anime/casting/quest/motionlab/kanpai-toast-lead-senior.jpg)。[場景腳本](kanpai/blender/anime/casting/quest/motionlab/toast_location.py)讀取 [28d 佈景](kanpai/blender/anime/atelier/shots/28d.blend)，沿用原先從 162 格重採樣到 146 格的表演。把六人的世界座標和燈光固定在表演第 63 格，再切換四個鏡位。這樣可以分辨關節問題、前後遮擋與取景差異。

- **看起來打直的手。** 後輩空著的左手在全景幾乎垂直，骨架裡手肘實際彎了 47.5°。先從側面確認肘彎，再決定是否要改姿勢。若只看正面就繼續彎手，回到側面容易像刻意擺拍。
- **持杯手突然變黑。** 後輩伸手時，指節越過棚拍補光燈的平面。先核對手臂與玻璃的網格，再把 [Bounce 面光源](kanpai/blender/anime/casting/quest/motionlab/toast_studio.py)沿臉部中心到燈的方向移到原距離 1.44 倍，燈寬也乘 1.44，功率乘 1.44²。看第 54 格的指節和杯頂，然後整段用同一燈位重算，避免亮度跳動。短髮女生只有原動作會跨過燈面。為了公平比對，用 `--pairs` 在後移的燈位各拍一格原動作和改後動作。影片保留原棚燈位置。
- **手伸出畫面。** 主角與前輩都朝畫面外側伸杯。沿用原來約 44 mm 的雙人鏡會切掉握把和手指。保留機位，把焦距調到 35.5 mm，取景稍微往下移。拍完要檢查兩側邊界、前景杯身和相鄰演員，不能只看眼睛對焦。

## 側面髮量與笑眼

[新版六鏡，9.12 秒](kanpai/blender/anime/casting/quest/motionlab/kanpai-refined-closeups.mp4) · [設定稿、棚拍、影片三欄同步看](kanpai/blender/anime/casting/quest/motionlab/kanpai-refined-design.mp4) · [上一版和本次逐格對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-refined-compare.mp4) · [重建與驗證步驟](kanpai/blender/anime/casting/quest/motionlab/README.md#側面髮量與笑眼)

[![短髮和馬尾。各組第一排是角色設定，第二排是本次棚拍。](kanpai/blender/anime/casting/quest/motionlab/kanpai-refined-expressions.jpg)](kanpai/blender/anime/casting/quest/motionlab/kanpai-refined-expressions.jpg)

### 髮束都變細了，側面怎麼還是那麼厚

看[固定微笑的五角度對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-refined-turns.jpg)。在接近正面時，瀏海和耳朵旁的空隙最明顯。轉到 60°，後腦、後頸和髮尾之間的相對位置決定外輪廓。上一輪已改了單束截面，這次從兩個方向調。

- **短髮**先在耳朵兩側，把大髮束的中心往頭部靠。第一次試拍時，外層一薄就露出後頸一整片深色。於是把內層一起縮窄、上提，再補上 28 束長度不同的回捲髮尾。看左、右兩個側面，確認收尾仍有層次。
- **馬尾**固定髮圈附近的根部，往下逐漸收窄長束分布的範圍，錯開彎曲位置和收尾高度。同步移動外殼和附著的細髮，再重新綁定跑動態檢查。只縮外殼，細髮還會留在原位。

[量測紀錄](kanpai/blender/anime/casting/quest/motionlab/refined-groom.json)配對的是上一版直徑至少 8 mm 的同一批粗髮束截面。短髮耳側平均縮小約 26%，馬尾臉側約 27%，馬尾後方長束約 20%。每次都用各自的前版選截面，兩輪取樣不同，不宜把百分比直接相加。整體輪廓請回到圖和影片判斷。

### 笑容要看開始，也要看結束

[眼神和笑容的時間安排](kanpai/blender/anime/casting/quest/motionlab/reaction.py)沿用原來的表情曲線和頭部動作，另外細調兩人的反應。短髮先往來客看，馬尾稍早換視線。嘴角左右拉起的程度不同，臉頰晚約一至兩格才跟上。笑開時下唇變圓，收笑時眼下的肉還停留一下。停在短髮第 31、38、47 格，或馬尾第 53、63、75 格，分別看開口、笑開和收回。

[四位男生的棚拍](kanpai/blender/anime/casting/quest/motionlab/kanpai-refined-cast.jpg)沿用同組設定稿。主角收窄下顎，拉長臉的下半部，保留眼鏡的落點。後輩提高鼻尖和嘴的位置，縮短下巴。前輩保留顴骨寬度，讓下顎往下延伸。店長加厚兩頰和鼻翼，減少下巴前突。各自的修正量都在[頭模程式](kanpai/blender/anime/casting/quest/motionlab/refinement.py)裡。

看三欄片時先比較設定稿和棚拍，再看同一頭模在居酒屋的演出。正片是獨立選角片，沒有替換全曲。前後版本的鏡頭、身體動作和燈光相同，女生另有細調眼神與笑容節奏，因此影片差異也包含表演上的改動。

## 六人臉型修正

本節保留第二輪修形和當時的試片。

[居酒屋近景，9.12 秒](kanpai/blender/anime/casting/quest/motionlab/kanpai-likeness-closeups.mp4) · [上一版和本次修形，同格半速](kanpai/blender/anime/casting/quest/motionlab/kanpai-likeness-compare.mp4) · [六人設定稿與棚拍](kanpai/blender/anime/casting/quest/motionlab/kanpai-likeness-cast.jpg) · [短髮與馬尾的三種表情](kanpai/blender/anime/casting/quest/motionlab/kanpai-likeness-expressions.jpg)

[![短髮和馬尾的微笑。各組上排是上一版，下排是這次修形。](kanpai/blender/anime/casting/quest/motionlab/kanpai-likeness-turns.jpg)](kanpai/blender/anime/casting/quest/motionlab/kanpai-likeness-turns.jpg)

同一張臉從正面轉到側面，鼻尖、嘴唇和下巴會依序出現在輪廓上。正面笑容很像設定稿，轉身時卻可能看見過厚的下巴、突出的嘴角，或是一整塊遮眼的瀏海。做第二輪時，先鎖住上一版的骨架、動作、燈光與鏡頭，才看得出改動哪裡有效。

1. **用固定的微笑查臉型。** 上圖每組兩排都用同一個表情，讓完整模型向左右轉 30° 和 60°。先在正面看臉頰的最寬點，再看四分之三側面的下顎線有沒有從耳下自然接到下巴，最後看鼻尖和嘴唇誰更往前。這組是棚拍，表演時的頸部動作要到影片裡另外看。
2. **先改基礎網格，再生成表情。** [六個頭模的參數](kanpai/blender/anime/casting/quest/motionlab/likeness.py)分開控制顴骨、下顎角、下巴的高低與前後厚度。後輩保留高臉頰，前輩保留寬下顎，店長的下巴比前輩圓。女生閉嘴時收窄嘴角，張嘴時加寬下唇弧線並把嘴角往臉頰帶。閉眼笑時上下眼瞼共用同一條接縫。這樣可以沿用[上一輪的表情曲線](kanpai/blender/anime/casting/quest/motionlab/xr-curves.json)看相同的表演。
3. **將髮束的寬度和走向分開調。** 先讓髮根留在原處，把瀏海中心線挪開眼睛，讓短髮收向後頸，馬尾長束的彎曲位置錯開。再依每個截面的中心縮減厚度，一起更新髮束外殼與附著的細髮。對照新舊相同的粗髮束截面，短髮與馬尾臉周的平均直徑分別縮小約 19% 和 23%。[量測紀錄](kanpai/blender/anime/casting/quest/motionlab/likeness-groom.json)不包含新增的碎髮。這個數字只描述局部幾何，整頭的蓬鬆度還受走向、重疊與打光影響。
4. **把兩次算圖疊回相同的時間軸。** 看慢放片的短髮第 13 格與第 31 格，比較側臉、回頭和笑開後的嘴角。再切到馬尾第 63 格，看閉眼弧線和髮束。兩欄都按原始像素裁切，沒有左右分別縮放。試片使用原曲間奏，六鏡尚未換進全曲。要重建、驗證或製作可逐格看的離線頁面，見[近景製作步驟](kanpai/blender/anime/casting/quest/motionlab/README.md#六人臉型修正)。

## 六人表情近景

這一節記錄前一輪的表情系統與當時的臉型。

[看居酒屋的六人近景，9.12 秒](kanpai/blender/anime/casting/quest/motionlab/kanpai-xr-closeups.mp4) · [女生前後版同步慢放](kanpai/blender/anime/casting/quest/motionlab/kanpai-xr-compare.mp4) · [六人設定與棚拍](kanpai/blender/anime/casting/quest/motionlab/kanpai-xr-cast.jpg) · [製作、重建與檢查](kanpai/blender/anime/casting/quest/motionlab/README.md#六人表情近景)

[![短髮與馬尾的微笑、開口和閉眼笑，每人上排是設定稿，下排是新版 3D](kanpai/blender/anime/casting/quest/motionlab/kanpai-xr-expressions.jpg)](kanpai/blender/anime/casting/quest/motionlab/kanpai-xr-expressions.jpg)

**先分開看長相和演出。** 上圖每位角色的第一排是設定稿，第二排是新頭模在棚內的渲染。和[前版棚拍](kanpai/blender/anime/casting/expression.jpg)對照，先看正面的眼距、鼻尖和嘴角位置，再看大笑時下顎還剩多少厚度。影片中短髮先回頭，眨眼後才笑。馬尾先看向來客，手舉高後才瞇起眼。第 1.92 秒換到馬尾，第 2.72 秒看她笑到閉眼。這是獨立的選角試片，全曲仍使用前版臉部。

1. **依稿修臉。** [近景頭模](kanpai/blender/anime/casting/quest/motionlab/portrait.py)為兩位女生分開調整眼距和眼裂高度，配合眼球曲率調整瞳孔與視線交會。保留下唇到下巴之間的厚度，重塑鼻翼，收斂上唇尖峰。只把虹膜放大，很容易使眼白比例和視線一起跑掉。
2. **排表演節奏。** [動作曲線](kanpai/blender/anime/casting/quest/motionlab/xr_acting.py)為六個人分別排出注意、微笑、笑開和收笑的時機。用 Google 的 GNM OpenXR Head 實際計算 21 個表情輸入造成的網格變形，從 68 個稀疏標記讀出位移，再用中性臉和單項動作校準到角色。笑的強度、先動哪邊和何時眨眼都由動畫設計決定。這次沒有真人臉捕或重新訓練模型。
3. **對著角色骨架接回去。** 六人都有左右分開的眼瞼、瞇眼、臉頰、眉頭和眉尾控制。標記沒有直接量到蘋果肌，這部分用設計好的臉頰動作混合下眼瞼位移。兩側嘴角先求平均和落差，再驅動微笑與偏移。[眼神](kanpai/blender/anime/casting/quest/motionlab/reaction.py)由對方位置和轉頭後的頭骨方向另算。檢查閉眼的形狀時，睫毛、眼線和眼瞼邊緣都要跟著動。
4. **換到真實鏡位再驗收。** [逐格網格檢查](kanpai/blender/anime/casting/quest/motionlab/xr-geometry.json)量眼瞼閉合、眼球中心露出範圍、嘴唇和眼鏡的接觸。還要看實際渲染。店長在棚拍沒有問題，到了吧台，燈在嘴角下方投出一塊硬影。把環境燈限制在場景，再用較寬的面光照演員，重拍他這一鏡。看[店長補光前後的同格對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-xr-host-light-proof.jpg)。

棚拍仍看得出短髮瀏海較厚，馬尾的髮束也比較整齊，轉頭時鼻尖與下巴的輪廓和圖稿有落差。慢放片用同一個動作格號對齊前後版本。左邊舊片固定放大 1.25 倍，方便對照臉部。視角、轉頭和光線有變，無法把整體差異都歸給表情控制。

## 讓臉、頭髮和衣服跟上動作

先把人物拍小，再拍近。以下每次只改一件事，固定攝影機與燈，留一張改之前的圖。

| 試拍 | 看什麼 | 不自然時先改哪裡 |
| --- | --- | --- |
| 正面、側面、背面 | 頭身比、肩寬、耳朵、下巴與脖子的轉折 | 對齊髮頂和鞋底，從側面校正後腦與胸背厚度。別用廣角的臉估身形 |
| 正面微笑、轉頭大笑 | 嘴角、下眼皮、臉頰是否一起動 | 在[臉部網格](kanpai/blender/anime/casting/face.py)調整蘋果肌向前和向上的量，保留顴骨下方往下巴收的曲線。眼瞼隨臉頰抬起，鼻翼、嘴角和腮紅也有輕微變化 |
| 兩人互看 | 會不會同時眨眼、同時笑 | 讓視線先到、頭再轉。馬尾先笑，短髮先忍住再跟著笑。笑起來再放鬆，兩人錯開節拍 |
| 轉頭、低頭 | 髮際是否像硬帽、側髮是否穿過耳環 | 先調[髮根與髮流](kanpai/blender/anime/casting/groom3.py)，再算[導引髮束](kanpai/blender/anime/casting/wisp.py)和[細絲接觸](kanpai/blender/anime/casting/strand.cpp)。先看大輪廓，再看高光有沒有跳 |
| 舉杯、坐下、打字 | 袖口、腋下、翻領、裙褲與椅面 | 先修人體與接觸位置，再改[裁片](kanpai/blender/anime/casting/data/patterns.svg)、袖窿和[裡外層間距](kanpai/blender/anime/casting/cloth.cpp)。骨架改過後重算快取 |

臉部靠形狀鍵與組合變形。Casting 用人工標記的[音節時間](kanpai/blender/anime/voice.py)，Quest 新拍的段落另用[日文讀音與混音頻譜估時](kanpai/blender/anime/casting/quest/vowels.py)。需要逐字校對時，先看閉唇的格號。這套作法沒有求解皮下肌肉組織。髮絲與布料檢查涵蓋指定的接觸對和取樣時刻。鏡頭間的快動作、衣服內側和未列出的配件仍需要逐格看片。

### Google GNM 可以幫哪一段

**建新角色時值得研究，現有六人保留原骨架。** Google 在 2026 年 12 月 21 日公布 [GNM Body 預覽版](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/README_BODY.md)。它將全身、臉和手接在一起，用 64 個控制關節和 24 個輔助關節分攤四肢扭轉。有現成模型，可在 CPU 上用 NumPy 試，不需要自己收集訓練資料。初版沒有經訓練的姿勢修形，極端彎曲仍可能塌陷或自交。它不會生成走路節奏、決定手掌接觸位置或計算袖子的皺摺。

[![主角左手腕同角度四種蒙皮的截面圖](kanpai/blender/anime/casting/quest/motionlab/kanpai-wrist.jpg)](kanpai/blender/anime/casting/quest/motionlab/kanpai-wrist.jpg)

下載[六人手腕與骨長對照](kanpai/blender/anime/casting/quest/motionlab/kanpai-wrist.html)，用瀏覽器開啟後選角色、左右手和切面。虛線是轉動前，實線是轉動後。先看第 27 鏡主角第 220 格，左前臂在 11 次拍合中轉得最多，約 70.3°。

| 用同一個角度和手掌終點驗證 | 腕關節中心的截面積保留率 |
|---|---:|
| GNM 自己的網格，關閉輔助骨 → 開啟輔助骨 | 67.56% → 97.75% |
| 《乾杯》六人平均，線性蒙皮，只轉手腕 → 前臂分攤 | 65.69% → 92.42% |
| 《乾杯》六人平均，保體積蒙皮，只轉手腕 → 前臂分攤 | 95.20% → 99.05% |

這是[分開測兩套網格](kanpai/blender/anime/casting/quest/motionlab/README.md#量骨長和手腕截面)的結果，應橫向看同一列。GNM 的輔助骨減緩腕部變細，但前臂中段的截面也會稍縮。片中已用 [Blender 保體積蒙皮](kanpai/blender/anime/casting/actor.py)，[手臂求解器](kanpai/blender/anime/casting/quest/players.py)將前臂近端、遠端與手部依序轉到總角度的 29%、88%、100%。腕部測量無法判定肩線和袖子的狀況。

**直接換骨長會破壞拍手接觸。** 主角上臂長 225.5 mm，將 GNM 平均模型縮放到主角身高後，上臂約 274.0 mm。固定雙肩位置和手臂方向，只換上下臂骨長，主角 11 次拍合的單隻腕心平均移位 44.59 mm，左右腕間距平均改變 11.03 mm。做動作轉移時先保留[六人的設定比例](kanpai/blender/anime/casting/sizing.py)，再重解肘點、手掌和手指。可查[逐人骨長](kanpai/blender/anime/casting/quest/motionlab/gnm-arms.json)和[六人的截面量測](kanpai/blender/anime/casting/quest/motionlab/kanpai-twist.json)。

#### 動畫裡的眨眼能讀回來嗎

[看三個角色的臉部測試，12.16 秒](kanpai/blender/anime/casting/quest/motionlab/kanpai-face-readback.mp4) · [逐格控制量](kanpai/blender/anime/casting/quest/motionlab/face-series.csv) · [改變裁切的結果](kanpai/blender/anime/casting/quest/motionlab/face-check.json) · [重做方法](kanpai/blender/anime/casting/quest/motionlab/README.md#用-gnm-量眼瞼和嘴唇)

**做表情和檢查表情分兩步。** [第 03 鏡逐項對照](kanpai/blender/anime/casting/quest/lab/isolation.png)的第一排只開 Humanoit，眼瞼會動。第二排單獨調臉頰、嘴角和下顎，笑容才撐起來。上面的影片再用 Google GNM 的 [GLR Small](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/prediction/models/cards/glr_head_v4_0.md) 從成品回推，看看畫面能不能讀出原來排的動作。中間的點是模型估計的位置，金線是動畫設定，綠線是影像回推。

**大眼睛要先校正。** 短髮同事第 36 格的眼睛已閉上，估出的上下眼瞼間距仍有眼寬的 23.8%。拿正面中性頭的睜眼比例直接換算，閉眼值只有 0.11。用第 03 鏡原版 102 格中的睜眼和閉眼姿勢校正，再取連續三格的中位數，這格得到 0.80。馬尾同事第 61 格從 0.10 到 0.85，戴眼鏡的主角第 132 格從 0.15 到 0.88。三人的原設定都是 1.00。

| 驗證對象 | 總格數 | 閉眼控制值至少 0.70 的格數 | 正確抓到 | 漏掉 | 多報 |
|---|---:|---:|---:|---:|---:|
| 第 03 鏡新版，短髮同事 | 48 | 8 | 7 | 1 | 1 |
| 第 03 鏡新版，馬尾同事 | 54 | 8 | 8 | 0 | 4 |
| 第 27 鏡主角，第 109 至 217 格 | 109 | 23 | 23 | 0 | 1 |
| 合計 | 211 | 39 | 38 | 1 | 6 |

這裡數的是影格，連續閉眼五格會計五次。把臉框左右移動 4% 或調整邊長 8%，同一套校正會抓到 36 至 38 格，多報 6 至 9 格。第 03 鏡兩版共用角色與機位，主角的生日鏡沒參與校正。這是本片的動畫檢查，不能推論到所有真人表演。

**怎麼決定要不要改。** 先看曲線在哪裡分開，再逐格回到畫面。短髮同事第 35 格提早報閉眼，第 41 格又提早報睜眼。下顎張開的趨勢容易讀到，但回推控制量的平均絕對誤差仍有 0.09 至 0.13。保留原本的歌詞時間和閉唇動作，別用估計值覆蓋。臉型、眼距和臉頰體積仍要對著設定圖修。這組回推實驗只量測既有影片。後續的[六人表情近景](#六人表情近景)另用 GNM OpenXR Head 帶動表情。

#### 用臉部表演帶動眉眼

[GNM Head](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/README_HEAD.md#model-parameters)把頭型、表情和頭眼關節分開。[GNM Prediction](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/prediction/README.md#pipeline-overview)能從照片或單機位臉部影片估計這些資料。Head 和 Body 共用 383 維表情，兩套身分參數不能直接互換。前一節測了從動畫讀回眼口動作。以下的真人表演轉移仍待實拍。

**先保留兩個角色的長相，只換表演。** 舊版的[臉部控制器](kanpai/blender/anime/casting/face.py)有十個主要輸入，演出再加上[抿唇](kanpai/blender/anime/casting/performer.py)。閉眼和臉頰左右略有時差，但多半由同一條曲線算出。參考[雙人試片的表情對照](kanpai/blender/anime/casting/study/exchange.jpg)，用第 55 格的忍笑和第 68 格的張嘴大笑來測，最容易看出眼周、嘴角和臉頰有沒有互相呼應。

例如[第 68 格](kanpai/blender/anime/casting/study/exchange.jpg)，依[原始曲線](kanpai/blender/anime/casting/study/duet.py)和[五秒版取樣時間](kanpai/blender/anime/casting/study/five.py)，短髮和馬尾的 `smile` 都約為 0.95，`blink` 各約為 0.02 與 0.80。差異本身可以是表演選擇。問題在於同一角色的左右眼無法獨立指定閉合時刻，嘴角高低和眉毛高低還共用 `asym`。若想做「一邊嘴角先揚，眉毛不跟著動」，需要先把這兩個控制拆開。

1. 分別錄下兩位經同意的表演者，先拍中性臉，再做對望、忍笑、笑出聲和收笑。每段影片只追蹤一張臉。用同一組身分參數擬合整段，匯出逐格表情、頭和眼球旋轉。單有歌曲無法還原這些反應。
2. 用 [OpenXR 轉換器](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/conversion/README.md)把 383 維表情轉成 68 個控制值，先拆出左右眼瞼、眉、臉頰和嘴角的獨立形狀鍵。每個角色分開校正中性位置和最大幅度。保留原本大眼睛、臉型和嘴寬，試拍後修正眼皮閉合與唇齒接觸。
3. **另接眼球方向。** [模型卡](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/conversion/models/cards/v4/openxr_expression_mapper.md#limitations--ethical-considerations)說明原始對映器的八個 `eyes_look_*` 都輸出零。傳入[兩側眼球關節旋轉](https://github.com/google/GNM/blob/69a73d4e70c0daacdb2af9e71cc8e52260868781/gnm/shape/conversion/README.md#eye-look-parameters-from-eye-rotations)，或在 Blender 用對方的雙眼中心當目標。先調整胸、頸與頭部朝向，再讓眼睛補足餘角。[第 36 格](kanpai/blender/anime/casting/study/staging.json)兩人的視線控制方向距離彼此眼睛約 51°、54°，走位也會影響對視。
4. 兩版共用相同鏡頭、燈光、身體動作和時間軸，逐格比較視線、眼白、笑容起落和嘴唇能否閉合。唱歌時沿用[音節標記](kanpai/blender/anime/voice.py)校對雙唇音，必要時補拍跟唱。若輪廓在中性表情下就不對，回到基礎網格修正，再綁表情。

GNM 的人體統計資料適合用來檢查眼窩、側臉和嘴部的空間關係。對誇張的卡通比例，官方未提供一鍵重建原畫造型的保證。身體 IK、頭髮、服裝、場景和 Cycles 拍攝仍沿用本專案的流程。

### 走路像木偶，先檢查哪裡

GNM Body 可以檢查腿長和關節旋轉，落腳位置和節奏要另外設計。可從雪夜河岸的 [145 格鞋底檢查](kanpai/blender/anime/casting/study/stride.json)開始。這段取 [CMU 02_01](kanpai/blender/anime/mocap/clips.json) 的一個步態週期，重複取樣來帶動骨盆、胸肩和手臂。[腿部 IK](kanpai/blender/anime/casting/blocking.py)沿用場景安排的腳步位置，所以用了動捕仍可能顯得機械。

| 檢查項目 | 本版觀察到的現象 | 下一輪可以怎麼試 |
| --- | --- | --- |
| 鞋底停在地面時 | 每段平踩期間，鞋跟水平移動最多 1.46 mm，外底最多 1.36 mm | 保留支撐腳的固定點，先把注意力放在離地和下一次落腳 |
| 左右腳交替 | 兩次平踩起點通常隔 12 格，落點的前進距離在 523.5–524.2 mm 之間 | 取連續的多步動捕，在抬頭或換氣時調整步幅和節奏，再讓髖部帶動胸與手臂 |
| 腳跟到前掌 | 10 次完整支撐中，先碰到鞋跟的時間中位數約 45 ms，離地前只剩前掌貼近支撐面的時間中位數約 10 ms。影片一格是 40 ms | 在腳掌前段建立滾動軸，先抬跟，再讓前掌推離地面，按新落腳點重算雪地腳印 |

[量測程式](kanpai/blender/anime/casting/study/stride.py)使用實際 51 骨架和細分後的鞋跟與外底，量每個平踩區間同一組網格中心的最大水平距離。以支撐平面上方 2 mm 為接觸判準，另以每秒 100 次取樣檢查落地和離地，報告也列出 1 mm 和 4 mm 的結果。這些數據用來追查動作節奏，沒有量到腳底壓力或積雪受力。完成 `prepare` 後從 `kanpai/blender/anime` 執行以下命令即可重測。

```bash
blender -b --factory-startup -t 1 --python-exit-code 1 -P casting/study/stride.py -- \
  "$work" "$work/stride.json" --subsamples 4
```

## 怎麼估算 CPU 和 GPU 需要多久

用[同一支五秒試片](kanpai/blender/anime/casting/study/)先拍全身和近景各兩格，再另外測第一格的暖機。保留同一套人物、鏡位、取樣上限和髮絲接觸。計時分為建立場景、每格曝光、影片編碼，以及拿到完整檔案的時間。先算暖機後的每格平均，再乘各自的影格數。

這次[五格測試](kanpai/blender/anime/casting/study/pace.json)採用 720p、最多 48 次取樣。兩個人站在居酒屋門口，本機四個執行緒跑完 125 格估計要 3 小時 55 分鐘。單張 L40S 實測 23 分 35 秒，含編碼和回傳 28 分 09 秒。六人圍桌碰杯會多出玻璃反射、衣物和髮絲，還有 CPU 端的處理成本。用[本機試拍指令](kanpai/blender/anime/casting/study/README.md#在自己的電腦上測同一段)可以先測自己的機器，不需要雲端帳號。

### 同一台機器開兩個 Blender 會更快嗎

先查所在工作環境實際拿到的資源。這次 Linux 本機的 `cpu.max` 是 `400000 100000`，代表每 0.1 秒可用 0.4 秒 CPU 時間，等效 4 個核心。兩個 Blender 會共用這個額度。居酒屋單一工作已用到約 13 GiB，整台只有 16 GiB。第二個場景同時載入會讓記憶體吃緊。

這次讓本機用四條執行緒拍居酒屋和六人舉杯，另一邊用 Modal 處理雪夜和辦公室。[分段命令與預算檢查](kanpai/blender/anime/casting/BUILD.md#本機和-modal-分段拍攝)列出每批的起始格。只有通過本機驗證的 MP4 與同名紀錄才計入成片。

| 段落與紀錄 | 交回格數 | GPU | 同格 CPU / GPU 加權秒數 | 逐格加速 | 含傳輸總時間 | 本機全段估算 |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| [雪夜河岸](kanpai/blender/anime/casting/study/offload-30b.json) | 145 / 145 | L40S | 88.915 / 7.491 | 11.87× | 21 分 12 秒 | 3.63 小時 |
| [辦公室](kanpai/blender/anime/casting/study/offload-19.json) | 116 / 116 | L4 | 112.445 / 35.158 | 3.20× | 86 分 30 秒 | 3.84 小時 |

每個鏡位選一格，用相同的動作與取樣設定各拍一次，按交回的畫面長度加權。表中的秒數含姿勢、髮絲校正、Cycles、降噪與存圖。辦公室的 GPU 工作也讓 CPU 提前計算下一格髮絲，因此倍數反映整套流程。總時間是各次工作從啟動到關閉的合計，包含中途停止的工作，扣除兩次工作之間的空檔。第一台 L4 送回第 1–38 格時，下一批預計來不及在時限前回傳，因此關閉容器。已算出的第 39–42 格隨下一批重算。

[同格對照程式](kanpai/blender/anime/casting/study/matched.py)也記錄縮至 160 × 90 後的平均色差，便於發現構圖、色調或光照差異。八個樣本的 RGB 平均絕對差約為 2.06–3.08 級，量尺為 0–255。本機測的是 PNG，雲端測的是影片解碼畫面，數值也包含壓縮和降噪差異。

[本機完成 262 格](kanpai/blender/anime/casting/quality.json)，各批合計 10.33 小時。其餘 261 格若由本機分批拍攝，依上面的樣本另估 7.47 小時。純本機合計約 17.80 小時。分流後從第一批開拍到最後一批存妥，實際經過 10 小時 20 分，估計縮短約 42%。這裡只計 523 格的拍攝。準備動作、對照測試、剪輯與驗片需另計。

估費時可先用[公開費率](https://modal.com/pricing)乘以每批的執行上限。容器啟動、上傳、場景建立、輸出和回傳都會占用時間。把重試和映像建置一併列入預算，服務用量依工作區實際帳單核對。

## 重建四鏡

從上面的練習進到完整拍攝時，先按[環境說明](kanpai/blender/anime/casting/BUILD.md#環境)取回 Git LFS 場景和音軌，安裝外部 Python 依賴、C++17 編譯器、FFmpeg 和字型。在 `kanpai/blender/anime` 執行，所有步驟共用同一個 `work`。先看一格，確認光線和人物再算整段。

```bash
bash casting/make.sh "$work" test
bash casting/make.sh "$work" prepare
bash casting/make.sh "$work" still 28d 112
```

| 下一步 | 指令中放在 `"$work"` 後面的參數 | 產物與用途 |
| --- | --- | --- |
| 看整體造型 | `faces` | `cast.jpg`、`expression.jpg`、`lineup/`。先看角色能否分辨，再看比例 |
| 改動作 | `export 28d` | `scenes/28d.blend`，在時間軸檢查肩、手和杯子的相對位置 |
| 檢查 | `audit` | 關節接合、落腳、唇形、視線、布料和指定接觸檢查 |
| 算片與剪接 | `film` | 分段拍攝後組成 `four.mp4`。四段 25 fps，共 523 格、20.92 秒 |
| 確認交片 | `verify` | 在 `audit` 與 `film` 完成後，核對畫面順序、剪接、音軌及報告 |

例如只想看第 28d 鏡的可編輯動畫，準備好動作後執行 `bash casting/make.sh "$work" export 28d`。大幅改模型時請另用新的工作目錄，並依[重新擬合與製版](kanpai/blender/anime/casting/BUILD.md#重新擬合與製版)重建受影響的資料。

## 從四鏡接成全曲

[36 鏡的剪輯與費用表](kanpai/blender/anime/casting/quest/cuts.csv)記錄每鏡從哪一格開始、用哪台機器算、每格花多久和補拍成本。新拍的 4,417 格由本機完成 1,268 格、Modal L4 完成 3,149 格。從第一個本機算圖目錄建立到最後一批驗收，約 18 小時 35 分。這輪雲端已入帳 US$20.88。兩邊的鏡頭難度不同，估算自己的工期時，先挑構圖和演員數相近的鏡頭試幾格，另留傳輸和補拍時間。

[Quest 的 36 鏡流程](kanpai/blender/anime/casting/quest/)把原曲的分鏡時間、骨架動作、影片算圖和剪輯分開。可以在同一個工作目錄沿用已準備好的 18 組動作與關節表。要重拍一隻手時，先找出它在影片裡哪一格、掌心應該接觸什麼、攝影機從哪裡看。

1. **鎖拍點。** [時間表](kanpai/blender/anime/casting/quest/score.py)先用每秒 25 格將原曲切成連續區間，區間尾點歸下一鏡。每鏡的局部格號從 1 開始。這樣第 21 鏡第 51 格對應全曲第 2,760 格，分開算也能剪回同一拍。
2. **重用動作，重算接觸。** 第 30a 鏡的五個人用[同一段走路動作](kanpai/blender/anime/casting/quest/gait.py)錯開步點。按各自的腿長重新求膝關節和腳踝，另排回頭、揮手和前進方向。最後檢查鞋跟與門檻之間還有沒有空隙。
3. **換到觀眾的位置。** 第 21 鏡時，每個人單獨舉杯都沒問題，合在一起看，前排杯子剛好遮住後排的眼睛。先調站位和鏡頭，再把杯心與頭部投影到同一個畫面，找距離最近的幾格檢查。下圖同一排是同一格，左邊是原始站位，右邊是調整後的排演。
4. **算完一小段就驗片。** [分段工具](kanpai/blender/anime/casting/quest/spool.py)每批最多 48 格。收回後檢查格號、雜湊、實際解碼內容與畫面變化。[剪輯工具](kanpai/blender/anime/casting/quest/edit.py)對照每格解碼像素、歌曲音訊封包與字幕。最後以[接點檢查](kanpai/blender/anime/casting/quest/continuity.py)找出急變、停格或單格閃動，人工查看前後幾格。先保留已驗收影片和檢查檔，再決定哪些中間圖可以清理。

[![第 21 鏡的第 51 與 63 格，前排酒杯與後排的臉](kanpai/blender/anime/casting/quest/framing.jpg)](kanpai/blender/anime/casting/quest/framing.jpg)

想知道模型轉動後為何跟分鏡看起來不同，可以用[離線逐格對照](kanpai/blender/anime/casting/quest/README.md#離線逐格對照)。先找第 10 鏡的第 117 格，比較手掌、臉和蛋糕在畫面裡的大小。再以半速看抬手和嘴角上揚的先後。人物站位、鏡頭焦距和姿勢都會改變臉部比例的觀感。要判斷造型修正有沒有效，應在相同焦距和動作時間下換模型拍一次。

## 四套開源工具怎麼接進角色

[**看 4.08 秒同步對照，3.4 MB**](kanpai/blender/anime/casting/quest/lab/side-by-side.mp4) · [**下載離線教學包，11.2 MB**](kanpai/blender/anime/casting/quest/lab/lesson.zip) · [操作畫面](kanpai/blender/anime/casting/quest/lab/lesson.jpg) · [直接看新版](kanpai/blender/anime/casting/quest/lab/welcome.mp4)

第一次使用，建議先試 **Humanoit 的眼神和 Handcraft 的手指**。第 36 格看短髮同事的笑眼，第 49 格換機位，第 61 格看馬尾同事笑著回應。對照影片左邊是用原本的動作重拍的近景，右邊是四套工具加上手調的笑容。兩邊共用機位、光線與手腕路徑。

從 GitHub 選 **Download raw file** 下載教學包。完整解壓縮後開啟 `index.html`，不用安裝 Blender。上半部選一位角色和一項調整，按住按鈕看修改前的畫面。下半部用半速或逐格看完整表演，切換閉眼、臉頰、笑容、下顎與兩指距離的曲線。想試別的手勢，從右上角進入 64 組手勢圖鑑。

[全曲主版](kanpai/blender/anime/casting/quest/kanpai-quest-3d-small.mp4)保留五人同框和預留的那杯酒。[近景剪輯版](kanpai/blender/anime/casting/quest/lab/kanpai-quest-3d-alt-small.mp4)把兩者中間的 53 格換成試拍的第 20 到 72 格，長 2.12 秒，沿用原本的音樂和歌詞。四套工具只在這兩個近景合併演出。也可以[單看剪好的 4.08 秒](kanpai/blender/anime/casting/quest/lab/in-context.mp4)，再用[重剪程式](kanpai/blender/anime/casting/quest/lab/README.md#把近景放回原來的鏡頭)還原高畫質全曲。

[![短髮同事同一機位第 36 格的表演對照](kanpai/blender/anime/casting/quest/lab/smile36.jpg)](kanpai/blender/anime/casting/quest/lab/smile36.jpg)

同一格裡，右邊的拇指和食指分開得更明顯，眼瞼閉合時臉頰也跟著上提。這裡保留手腕路徑，除了四個模組也改過笑容時機與下顎開度。髮絲和衣服的輪廓改動較小，應另外對照下方的投影圖。

| 畫面有什麼問題 | 先用哪個工具 | 在這個專案怎麼接 | 怎麼驗證 |
| --- | --- | --- | --- |
| 笑時眼神僵硬，幾個人同時眨眼 | [Humanoit](https://github.com/azakhary/humanoit) | 從 [eyeMotion](kanpai/blender/anime/casting/quest/lab/groom.mjs) 取得每人不同的微小轉眼和眼瞼閉合。保留角色要看的對象，讓臉頰托起下眼瞼，眨眼跟著笑聲調時間 | 用相同機位檢查笑前、笑到閉眼和睜眼三個姿勢。眼睛閉合時減弱眼球移動，睜眼後仍要看向進門的人 |
| 正面像，轉到側面胸背和衣服差很多 | [charbaby](https://github.com/directed-games/charbaby) | [正側面擬合](kanpai/blender/anime/casting/quest/lab/contours.py)後，對皮膚、衣服、裡布和紙樣套用[同一個位移](kanpai/blender/anime/casting/quest/lab/field.py)。每點最多移 9 毫米，肩、肘、腕、髖的定位點不動 | 先留背面複查。後輩和前輩的背面第一次有退步，改用三面共同擬合，再混回一半原解。這兩個背面已參與調整 |
| 髮束像一整頂假髮 | [Mesh2Hair](https://github.com/vibegameengine/mesh-2-hair) | 在[現有髮型](kanpai/blender/anime/casting/quest/lab/sample.py)追蹤曲線，按長度、生長方向與髮束距離篩選，再[綁回會動的髮束](kanpai/blender/anime/casting/quest/lab/roots.py) | 轉頭看分線、鬢角和髮尾。六人共追出 21,374 條候選線，選用 3,601 條。碰撞仍交給原有的髮絲求解器 |
| 揮手時五指像一塊板 | [Handcraft](https://github.com/kevintngo/handcraft) | [讀取 GLB](kanpai/blender/anime/casting/quest/lab/fingers.py) 的局部旋轉，將 60 fps 轉成 25 fps。用自己的指骨長度重建方向，再把 Wave 疊到空手的 15 節指骨。肩、肘和腕繼續跟著原有 IK | 64 組手勢 × 左右手 × 六人共 768 次骨長檢查。只有 Wave 另做[逐格手部檢查](kanpai/blender/anime/casting/quest/lab/inspect_wave.py)。握杯與端盤仍以道具接觸點為準 |

[![六位角色加上衣物輪廓修正前後及新增髮絲走向](kanpai/blender/anime/casting/quest/lab/fit.jpg)](kanpai/blender/anime/casting/quest/lab/fit.jpg)

圖上的百分比是上半身側面輪廓和設定圖的交集面積除以聯集面積。短髮同事從 85.3% 升到 89.5%，馬尾同事從 76.7% 升到 79.1%。設定圖裡的長髮也會占掉一部分面積。要判斷臉像不像，仍要比眼距、嘴角、臉頰和下巴。[六人量測表](kanpai/blender/anime/casting/quest/lab/results.json)保留正、側、背面和第一次失敗的數字。

### 怎麼分辨是哪一項起作用

[看兩人各七次同機位渲染的局部對照](kanpai/blender/anime/casting/quest/lab/isolation.png)。在這兩個原生 720p 近景裡，**先調眨眼、手指和笑容**。charbaby 最適合拿設定稿核對身形，再看抬手後上衣是否跟著動。Mesh2Hair 只讓髮區的 RGB 通道平均改變不到 1 階（滿刻度 255）。這兩格若仍覺得像假髮，先調髮根、分線與大髮束，等輪廓滿意後再加細髮。[量測方式與限制](kanpai/blender/anime/casting/quest/lab/README.md#每次只開一項)

[每次只開一項](kanpai/blender/anime/casting/quest/lab/README.md#每次只開一項)，比只看整組修改前後更容易決定要用哪套工具。短髮同事第 36 格，單開 Handcraft 就讓拇指與食指兩根指骨的末端距離從 65.5 增至 84.0 毫米，腕骨沒移動。單開 Humanoit 會讓她在這格閉眼，下顎開度仍是 0.36。張嘴笑到 0.67 是另外調整的表情。這兩個數字是 0 到 1 的控制器數值。

可對照[兩人逐項測試結果](kanpai/blender/anime/casting/quest/lab/controls.json)。排練時先試 `--only humanoit` 和 `--only handcraft`，等眨眼、手勢和切鏡時機確定，再用 `--only charbaby`、`--only mesh2hair` 比對上衣外形與頭髮高光。若只需要一個眨眼，能保留已對準歌詞的嘴形。

### 讓兩人笑得不一樣

[![揮手時的指距與閉眼時機，兩人各四格](kanpai/blender/anime/casting/quest/lab/timing.jpg)](kanpai/blender/anime/casting/quest/lab/timing.jpg)

先找出手勢最清楚的那一格，再安排眼睛、臉頰和嘴的先後。這裡每格是 0.04 秒，格號從試拍的第 1 格算起。[逐格控制量](kanpai/blender/anime/casting/quest/lab/motion.json)可以用來重排時機。

| 演員 | 拇指與食指張最開 | 這次笑到閉眼 | 臉頰抬最高 | 下顎張最開 |
| --- | --- | --- | --- | --- |
| 短髮同事 | 第 30 格，89.6 毫米 | 第 36 格 | 第 40 格 | 第 42 格 |
| 馬尾同事 | 第 58 格，92.7 毫米 | 第 61 格 | 第 63 格 | 第 61 格 |

短髮同事先張開手迎接來客，過 0.24 秒笑到閉眼，睜眼時嘴還在張開。馬尾同事已經在笑，手張開後只過 0.12 秒就閉眼，嘴也同時張到最大。若換成別的角色，先決定他何時認出來客，再試著把手勢提前或延後幾格。保留自己的視線目標、手腕路徑和下顎開度，測試哪個時機最好讀。

### 從一隻空手開始試

[![圖鑑中的短髮同事右手，Wave 第 18 格](kanpai/blender/anime/casting/quest/lab/hands.png)](kanpai/blender/anime/casting/quest/lab/hands.html)

[開啟手指動作圖鑑](kanpai/blender/anime/casting/quest/lab/hands.html)可試 64 組動作。從 GitHub 選 **Download raw file**，把 HTML 存到電腦上再開啟，可以離線使用。拖曳骨架轉視角，按左右方向鍵逐格前進或倒退。畫面右上角量的是兩個指尖骨端的距離，沒有扣掉皮膚厚度。

| 想拍的動作 | 在圖鑑裡看哪裡 | 套回場景前要調整什麼 |
| --- | --- | --- |
| 招呼剛進門的人 | 打招呼 → 揮手 `Wave`，跳到第 18 格，切換短髮同事的右手和馬尾同事的左手 | 用手腕控制揮動弧線，確認手指不會遮住臉 |
| 傳遞紙卡 | 握持 → 拿卡片 `Card`，從側面看拇指與食指的間隙 | 用紙卡兩面約束指腹。接手的人夾穩再讓原來的手鬆開 |
| 拿起酒杯 | 握持 → 緊握把手 `Handle`，比較主角和店長 | 先固定杯把尺寸，再配指根和手掌朝向。檢查手背是否撞上桌面 |

如果已準備好 Casting 的 Python 環境，在專案根目錄執行以下幾行，就能單獨轉換 Handcraft 的 64 組手勢。資料放在自己的快取目錄，不需要啟動 Blender 或雲端 GPU。

```bash
cd kanpai/blender/anime/casting/quest/lab
work="$HOME/kanpai-casting"
study="$work/portrait"
python3 sources.py "$work/upstream" --only handcraft --fetch
python3 fingers.py "$work/upstream" "$study"
python3 handbook.py "$work/upstream" "$study" "$study/hands.html"
python3 -m unittest -v test_adapters
```

轉換後看 `$study/hands/catalog.json` 裡的動作名稱和事件。以 Wave 為例，原始 155 格轉成 65 格。`Wave.npz` 中的 `l` 與 `r` 各存五指、每指三節的局部方向，事件從第 0 格起算。要套上有臉、有衣服的角色，再依序做以下三步。

1. 先依[重建說明](kanpai/blender/anime/casting/quest/lab/README.md#重建)準備角色和動作。在獨立資料夾下載[指定版本](kanpai/blender/anime/casting/quest/lab/upstream.json)並核對雜湊。只想用手勢時，重建手勢庫後呼叫 `fingers.fit`，不需要先求髮絲和衣服。
2. [原本的手腕路徑](kanpai/blender/anime/casting/quest/dining.py)先解好，檢查這隻手沒有拿杯子，再把手勢變換到手腕局部座標。[疊加動作](kanpai/blender/anime/casting/quest/lab/audition.py)時在兩端逐漸淡入、淡出。保留原圖裡兩人左右相望的構圖。
3. 在 `kanpai/blender/anime/casting/quest/lab` 目錄裡，沿用準備階段的 `work`、`study` 路徑，對準第 36 格各拍一次。兩張圖用同一盞燈、同一台相機、同一套布料和髮絲求解器。對照組用 `--base` 關掉四套工具和另外手調的笑容。

```bash
blender -b --factory-startup -t 4 --python-exit-code 1 -P audition.py -- \
  "$work" "$study" "$study/before" --who Bob --frames 36 --base
blender -b --factory-startup -t 4 --python-exit-code 1 -P audition.py -- \
  "$work" "$study" "$study/after" --who Bob --frames 36
```

### 商用與散布時要留什麼

- **Humanoit** 的[新版授權清單](https://github.com/azakhary/humanoit/blob/b802c2a8429c640fa871c23e3491e76a5778f9f4/LICENSES.md)把原創程式、文件和 Soft Porcelain v1 三張指定貼圖列為 MIT。角色、綁定和其他素材須逐項確認。SAFE-Hair 照片生髮組合限內部非商業研究。此處只用眼神程式和相依數學函式。
- **Mesh2Hair** 的[主程式和外掛](https://github.com/vibegameengine/mesh-2-hair/blob/c60789fc63832fad98aeb936698229a21e87273e/README.md#-license)採 MIT。另附的 `studio-engine` 編輯器用 GPL-3.0-only，散布整合該編輯器的應用程式要遵守 GPLv3。這裡只跑外掛的髮絲模組。
- **charbaby** 只引入 MIT 的幾何擬合，其他模型權重請另查[個別條款](https://github.com/directed-games/charbaby/blob/cc93f6225e5e929a9e40f76e92c49c9fb28e04a9/LICENSES.md)。**Handcraft** 的手勢使用專案的 [MIT 授權](https://github.com/kevintngo/handcraft/blob/af2c578e6489afe88bf5dcc092a5da5cac11be68/LICENSE)，並保留 NOTICE。這是動畫庫，和前面使用的真人手指動捕來源不同。

MIT 允許商用與修改。散布程式副本或重要部分時，保留[著作權和完整授權聲明](kanpai/blender/anime/casting/quest/lab/NOTICES.md)。單獨發行自有角色渲染的影片，這些 MIT 授權沒有要求公開程式或在片尾署名。音樂、外部角色與素材要分別取得所需權利。

## 資源可以怎麼重用

- **直接用工具**　Rigify 練習呼叫 Blender 隨附的產生器。[Rigify 四肢控制](https://github.com/blender/blender/blob/v4.3.2/scripts/addons_core/rigify/rigs/limbs/limb_rigs.py)可讀到 IK、FK 和拉伸的處理。專案裡的擺姿骨架另用 Blender 原生約束，製片時用自己的雙骨求解。
- **重用資產**　MakeHuman 在此採用的三份資料標示 CC0。CMU 動捕與 Ultraleap 範例各有自己的條款，後者是 Apache 2.0。連同固定版本、雜湊、原作者與授權聲明見[素材來源](kanpai/blender/anime/casting/SOURCES.md)。替換角色、音樂或外部模型時，逐項檢查是否允許改作和再散布。
- **參考演算法**　[XPBD 與 TressFX 對照](kanpai/blender/anime/casting/SOURCES.md#讀過實作後採用的方法)說明布料約束和髮束跟隨的來源。此處自行實作 CPU 求解器，無需另外安裝這兩套引擎。
