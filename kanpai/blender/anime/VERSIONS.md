# 乾杯クエスト｜3D 實驗版本索引

本次實驗集中在 `codex/kanpai-native720`。最新的[六人三視圖、造型與新骨架](casting/)、[逐指動捕、雙層裁片與女生造型](stitch/)、[真人動捕與六人服裝](mocap/)、[身形與手勢](silhouette/)、[手部、肩頸、身體與服裝](physique/)、[六人頭模、口型與四鏡](company/)、[六人臉部網格、髮流和四鏡連剪](sculpt/)、[前版三視圖建模](turn/)、[參考圖對位](pattern/)、[六人造型與場景](atelier/) 和[原生 720p 初版](native/) 分開保存。

**Quest 全曲 3D**　[下載小檔](casting/quest/kanpai-quest-3d-small.mp4) · [高畫質母版](casting/quest/kanpai-quest-3d.mp4) · [36 鏡逐一對照](casting/quest/comparison.jpg) · [製作說明](casting/quest/README.md)。新拍的 32 鏡與原有四段同為 Cycles 原生 720p 動畫，保留原曲和雙語歌詞。[另拍的兩個招手近景](casting/quest/lab/)可檢查眼神、手指、衣服與髮絲。

**前版 Casting**　[Casting 四段連剪](casting/four.mp4)為 20.92 秒，含 16 個鏡位。[全曲 MV](casting/mv.mp4)為 3 分 17.6 秒，包含這四段和 32 段圖像分鏡。[同一拍的 Stitch 與 Casting](casting/compare.jpg)和[六位角色與設定稿](casting/on-film.jpg)取自影片實際畫面。

Casting 當前的[五秒有聲試片](casting/study/five.mp4)從全身切到近景，使用最新的臉型與身形。[五秒試片的技術說明](casting/study/)有逐格骨架、碰撞檢查及重建步驟。另保留[改臉前的 1080p 居酒屋演出](casting/ref/first-cut.mp4)和[新舊版笑容對照](casting/smiles.jpg)。

以下 11 個版本已透過 [PR #7](https://github.com/clarencechien/omnipoc/pull/7) 一起合併，點選提交可查看該階段完整的檔案和程式。舊分支名稱留在表中供比對。大型影片及 Blender 工程由 Git LFS 管理。

| 舊分支 | 內容 | 提交 |
| --- | --- | --- |
| `codex/kanpai-full-greybox` | 36 鏡灰模、GPT Image 原圖與剪輯程式 | [89a21fce](https://github.com/clarencechien/omnipoc/tree/89a21fce8784bf41f7914e947bc9147735f1f28b/kanpai) |
| `codex/kanpai-3d-cast` | 六位角色與四鏡 3D 剪輯 | [46aee238](https://github.com/clarencechien/omnipoc/tree/46aee238a3bc2c7f9235ad5a14b3652c58c5ea95/kanpai) |
| `codex/kanpai-anime` | 日系角色與場景 | [984bfa49](https://github.com/clarencechien/omnipoc/tree/984bfa498d0fc4640bab3baaa69dfcd0f241adfb/kanpai) |
| `codex/kanpai-performance` | 全身動作、手指和臉部表演 | [76359826](https://github.com/clarencechien/omnipoc/tree/7635982660529a8c7ffb6bd45d52be06f6e9a7c7/kanpai) |
| `codex/kanpai-cinema` | 人像、髮型、服裝與光影 | [9627376c](https://github.com/clarencechien/omnipoc/tree/9627376cc3256be87daa64c1116a508a8a106538/kanpai) |
| `codex/kanpai-feature` | 四鏡近拍、表情和口型 | [caab2381](https://github.com/clarencechien/omnipoc/tree/caab2381175df7a8aa5c37c3fd43ac5e54266808/kanpai) |
| `codex/kanpai-motion` | 對嘴檢視與全曲剪接 | [da055bfe](https://github.com/clarencechien/omnipoc/tree/da055bfe688ac9d860261beac2df1203b51a8e5e/kanpai) |
| `codex/kanpai-portrait` | 主角臉部與側分髮型 | [d707c277](https://github.com/clarencechien/omnipoc/tree/d707c277ac1d38c02921f098f2b5e34bbfa91024/kanpai) |
| `codex/kanpai-ensemble` | 群戲造型和西裝 | [8fa173e4](https://github.com/clarencechien/omnipoc/tree/8fa173e44986afa198fba15b65c06993926969b7/kanpai) |
| `codex/kanpai-reel` | 全身演出與分層動畫 | [508dcce6](https://github.com/clarencechien/omnipoc/tree/508dcce65bfdbfb95e5dfcedd57c70dbeba30865/kanpai) |
| `codex/kanpai-cycles` | 前版 Cycles、骨架檢視與全曲 MV | [7b213e2e](https://github.com/clarencechien/omnipoc/tree/7b213e2e606e6f350690f3abd39caf0b53ff4097/kanpai) |

## 查看舊版

可以在另一個目錄開啟舊提交，讓目前的工作目錄留在本次實驗。以下從儲存庫根目錄取出上一版 Cycles 檔案。

```bash
GIT_LFS_SKIP_SMUDGE=1 git worktree add --detach ../kanpai-review 7b213e2e
git -C ../kanpai-review lfs pull --include="kanpai/blender/anime/cycles/**"
```
