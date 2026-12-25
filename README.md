# 開口

日文、英文開口練習。每一關是一個真的會遇到的場合：對方講話、你開口回，把事情辦成，那塊招牌就亮。

## 怎麼改課文
- `content/SPEC.md`：課文的寫法和品質規則。一關一個檔：`content/ja/11.txt`、`content/en/11.txt`。
- `python tools/find.py ja "正規式" 25 10`：在母語者例句庫找句子（日、英各十幾萬句，放在 C:/tmp/lang_method/corpus_native）。
- `python tools/course.py lint content/ja/11.txt`：檢查讀音、中文、來源、每個回答對不對得到。
- `python tools/check.py run ja 11`、`show ja 11`：四個 AI 各自檢查每一句，有人說錯就要改。紀錄在 `tools/checked.json`。
- `python tools/check.py gate`：上線前要是 0 句沒問完、0 句有人說錯（`run more` 是「身邊的東西」、聽數字和通用句）。
- `node test/talks.mjs ja 11`：把一關的上場印成幾場對話來念；`python tools/flow_check.py run ja 11`、`show ja 11`：請兩個 AI 找接不起來的地方。
- `python tools/course.py build`：打包成 `data/*.json`；`python tools/tts.py`：補還沒有的聲音（`--clean` 刪掉沒用到的）；`python tools/kk.py`：英文音標；`python tools/credits.py`：例句作者名單。
- `python tools/tts_check.py ja`、`en`：真的把每個聲音檔聽一次，找念錯的字。日文念錯的跑 `python tools/tts_check.py fix`，會自動試別的寫法、聽對了才寫進 `tools/tts_fix.json`，再重跑 build、tts。重音高低查不出來。
- 「身邊的東西」：`content/ja/things_fix.json` 改錯字，再跑 `tools/things.py`（用 C:/tmp/lang_method/venv 的 python）。

## 程式
- `js/match.js`：判斷他講的對不對（App 和課文檢查共用）。`js/sim.js`：上場的對話怎麼走。`js/ear.js`：手機內建語音辨識。
- `node test/sim_all.mjs 60`：每一關上場各模擬 60 場，照任務講要過、亂講不能過。
- `test/shot.py`、`test/flow.py`：背景瀏覽器用手機尺寸走一遍並截圖；網址加 `?nosw` 不裝離線檔。
- commit 前自動跑 `tools/release.py` 更新離線檔的版本，commit 完自動推上 GitHub Pages。

## 來源
- 例句：Tatoeba（CC BY 2.0 FR），作者名單在 `credits.html`。
- 招牌字型：Google Fonts（SIL OFL 1.1），只保留用到的字；原檔放 `tools/fonts/`（不進 git）。
- 英文音標：CMU Pronouncing Dictionary（BSD）。
- 句子的聲音是合成語音（edge-tts），目前只供自用，要對外賣之前得換掉。
