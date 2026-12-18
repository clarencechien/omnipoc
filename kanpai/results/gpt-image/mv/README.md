# 乾杯クエスト｜動態分鏡 MV

36 張 [GPT Image 分鏡](../) 配上原曲，剪成 41 段，片長 3 分 17.6 秒。兩版皆為 H.264、25 fps、4,940 格、AAC 立體聲。

- [1080p 日中雙語字幕版](kanpai-quest-mv-1080p.mp4)　字幕已燒入畫面。
- [720p 無字幕版](kanpai-quest-mv-720p.mp4)　可搭配[日中雙語 SRT](kanpai-lyrics.srt) 播放。
- [剪輯與運鏡表](camera.txt)　每行依序為鏡號、起始秒、起始倍率與水平／垂直位置、結束倍率與水平／垂直位置。位置以可移動範圍的比例表示，0 為左或上，1 為右或下。切點四捨五入到最近一格。

影片用 Git LFS 保存。可在 GitHub 的影片檔案頁下載，或在已安裝 Git LFS 的儲存庫根目錄執行以下指令。

```sh
git lfs pull --include="kanpai/results/gpt-image/mv/*.mp4"
```
