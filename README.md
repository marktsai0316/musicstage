# 留一盞燈

原創音樂舞台劇動畫,7 分 31 秒,1080p,附中文字幕。

- [影片](留一盞燈_音樂舞台劇.mp4)
- [劇本](留一盞燈_劇本.md)

意念取材自歌曲〈自己的房間〉的情境;故事、對白、歌詞與旋律皆為新作,未使用原曲錄音或歌詞。語音與歌聲為電腦合成。

## 程式碼(`src/`)

| 檔案 | 用途 |
|---|---|
| `play.py` | 劇本、歌詞、旋律與和弦 |
| `tts.py` | 用 edge-tts 產生對白與歌唱用的單字語音 |
| `audio.py` | 合成歌聲、配樂、音效,輸出 `mix.wav` 與 `timeline.json` |
| `render.py` | 用 Skia 繪製舞台動畫與字幕 |
| `run.py` | 分段平行算圖,合併成 `final.mp4` |
| `book.py` | 由 `play.py` 輸出 Markdown 劇本 |
| `pitch.py` | 檢查合成歌聲的音準(選用) |

## 重新產生影片

需要 Windows(使用內建的標楷體與微軟正黑體)、Python 3.10,以及 PATH 裡的 ffmpeg。以下指令使用 PowerShell:

```powershell
cd src
$env:PYTHONUTF8 = "1"
pip install -r requirements.txt
python tts.py
python audio.py
python run.py
python book.py 劇本.md
```

- `tts.py` 會把台詞與歌詞用字傳到微軟的線上語音服務。服務偶爾會拒絕連線,出現 `FAIL` 時重跑一次即可,已完成的檔案會略過。
- 完整算圖在 8 執行緒的電腦上約需 50 分鐘。
- 預覽單格畫面:`python render.py shot 98`(98 為秒數),輸出 `shot_0098.00.png`。
