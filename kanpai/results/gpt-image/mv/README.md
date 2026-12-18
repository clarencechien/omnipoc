# 乾杯クエスト｜動態分鏡 MV

36 張 [GPT Image 分鏡](../) 配上原曲，剪成 41 段，片長 3 分 17.6 秒。兩版皆為 H.264、25 fps、4,940 格、AAC 立體聲。

- [1080p 日中雙語字幕版](kanpai-quest-mv-1080p.mp4)　字幕已燒入畫面。
- [720p 無字幕版](kanpai-quest-mv-720p.mp4)　可搭配[日中雙語 SRT](kanpai-lyrics.srt) 播放。
- [剪輯與運鏡表](camera.txt)　每行依序為鏡號、起始秒、起始倍率與水平／垂直位置、結束倍率與水平／垂直位置。位置以可移動範圍的比例表示，0 為左或上，1 為右或下。切點四捨五入到最近一格。

影片用 Git LFS 保存。可在 GitHub 的影片檔案頁下載，或在已安裝 Git LFS 的儲存庫根目錄執行以下指令。

```sh
git lfs pull --include="kanpai/results/gpt-image/mv/*.mp4"
```

## 重剪 MV

在儲存庫根目錄執行。需要 Python 3.9 以上、C++17 編譯器（`c++` 或環境變數 `CXX`）、FFmpeg 和 ffprobe。FFmpeg 須含 libx264、AAC、libass。字幕與片名使用 Noto Sans CJK JP／TC、Noto Serif CJK JP 和 DejaVu Sans。Linux 上測試使用 FFmpeg 7.1.5。程式只用 Python 標準函式庫，不需要生圖服務或 API 金鑰。

```sh
# 預設直接複製上面兩個 Git LFS 影片的 AAC 音軌，畫面全部從原圖重新渲染
python3 kanpai/results/gpt-image/mv/src/render.py

# 或指定原始 MP3，這種方式只需要 PNG、時間表和程式
python3 kanpai/results/gpt-image/mv/src/render.py --audio "/path/to/乾杯クエスト (Kanpai Quest).mp3"
```

預設在 `kanpai/results/gpt-image/mv/build/` 產生兩版 MP4 與雙語 SRT。重跑會更新該目錄的同名檔案，可用 `--out` 另選目錄。音訊長度須為 197.6 秒。原始 MP3 未收錄在儲存庫。使用 `--portable` 可關閉 CPU 專用編譯選項。

| 要調整的內容 | 檔案 |
|---|---|
| 36 張 1672 × 941 PNG | [frames](../frames/) |
| 41 段切點與推拉位置 | [camera.txt](camera.txt) |
| 日文歌詞、繁中翻譯和逐句時間 | [timeline_v2.json](../../../data/timeline_v2.json) |
| 片名、字幕、雪花、彩紙與閃光 | [overlay.py](src/overlay.py) |
| 運鏡插值與畫面取樣 | [film.cpp](src/film.cpp) |
| 讀取原圖、編譯、合成、輸出與檢查 | [render.py](src/render.py) |

特效依歌曲的絕對時間觸發。若大幅調整鏡頭長度，請一併檢查特效所在的秒數。
