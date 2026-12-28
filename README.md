# 開口

學日文、英文，從完全不會開始。先教再練：聽一次、跟著念、把外語蓋起來自己講、換一個詞自己拼，最後跟對方真的講一次。

- **從零開始**：日文、英文各 20 課，一句一句帶著講。
- **場合**：各 30 個真的會遇到的情況（點餐、問路、看醫生、跟人聊天），把事情辦成，那塊招牌就亮。
- **進階場合**：簡短聊自己、處理小問題（201～245），再來把事情講清楚、講理由（301～345）。每個場合多一段「講清楚」：一件事分幾點，先一點一點練，再自己從頭講到完，講到的打勾，漏掉的對方會追問。課文另外打包，用到才下載。
- **怎麼講才禮貌**：日文 13 課、英文 12 課，哪一句太直接、換成哪一句。他要講的每一句都寫能對誰講，點開看對長輩、主管、客戶要換哪一句。
- **文法**：各 20 課，學過的句子為什麼這樣講。
- **讀故事**：日英各一本 12 話的連載故事，一頁一頁聽著讀，不懂的字點一下就有中文，讀完有題目，再把故事講一遍。句子越來越長，最後四話跟一般小說一樣的寫法。
- **讀文章**：日英各 12 篇，照真的會看到的樣子：公寓的公告、食譜、店家評論、機器的說明、訂房信、颱風大雪的新聞、遊記、藥盒、雜誌、地方新聞、訪問、隨筆。操作跟讀故事一樣，每一篇教一個看的方法。哪些是編的、哪些事實查過，寫在封面。
- **聽短劇**：日英各一齣 12 集，用平常講話的速度演。先不看字聽一次、猜猜看，再把「講快會變成這樣」一個一個拆開，看著字聽，最後不看字再聽一次。想練的話挑一個人跟著演。
- **考日檢**：N5 十四種題型一種一種練，每個選項都寫為什麼；三回模擬考，題數、時間跟真的一樣。考卷上沒有羅馬拼音，看不懂假名的先一組一組認。會考的字 766 個，一次認八個，每個字都有一句例句，課裡學過的先算對過一次。題目自己出，不是考古題。
- **考英檢**：全民英檢初級十五種題型：聽力、閱讀、寫作、口說都有，每個選項、每一種寫法都寫為什麼；三回模擬考，題數、時間照官網。會考的字 2,218 個。整段作文和回答問題 App 看不出好壞，照官方的級分說明自己打，再照官網的公式算大約幾分。題目自己出，不是考古題。
- 每句講完停在結果：念得多準、哪個音沒念好、聽自己念的跟示範。按了才往下。
- **不方便出聲**：右上角按一下就換。改成把句子一塊一塊排出來，App 直接說對不對、哪一塊錯、為什麼。排過、還沒開口念過的句子會記著，之後在「練口說」補念，才知道準不準。
- **練口說**：學過的句子快問快答，再加兩段換了地方的情境；每課上完多兩段情境可以練，日英各 40 段。
- **聽完怎麼回**在「進階場合」裡。日英各 12 個場合，每個有 3 種狀況。看自己的限制，聽對方的話，選一種回法，讀過理由後再開口或排句。可重聽、放慢、看原文和重練。
- 每課開頭先講幾句之前學的（到期的、前 1、2、4、8 課的），上到一半停一下。會一些的人可以先考一考，會的那課直接打勾。
- 不背單字表、不限制一天上幾課、不照順序也可以。

## 怎麼改課文
- 從零開始的課：寫法和檢查順序在 `content/ZERO.md`，一課一個檔：`content/ja/a01.txt`、`content/en/a01.txt`，工具是 `tools/zero.py`。
- 場合：寫法和品質規則在 `content/SPEC.md`，一關一個檔：`content/ja/11.txt`、`content/en/11.txt`。下面這幾個工具是場合用的，檢查、打包、聲音兩邊共用。
- 進階場合：多出來的寫法和大綱在 `content/SPEC2.md`，檔名 `b01.txt`～＝201～、`c01.txt`～＝301～。打包成 `data/ja2.json`、`ja3.json`。
- 「聽完怎麼回」的情境、行動和解析在 `js/reply-sets.js`，取用現有進階回合和練過的句型。改動時要核對兩種語言所有問法和回應是否都符合情境。進度用場合編號和回合代號記在各語言的 `replies`，與原課程分開。測試用 `python test/replies.py ja` 及 `python test/replies.py en`。
- 讀故事、讀文章：寫法、分級和檢查順序在 `content/STORY.md`，一話（一篇）一個檔：故事 `content/ja/r01.txt`～`r12.txt`、文章 `r13.txt`～`r24.txt`，工具是 `tools/story.py`，打包成 `data/ja_s.json`。
- 怎麼講才禮貌、文法：`content/ZERO.md`、`content/GRAM.md`，檔名 `m01.txt`～＝401～、`g01.txt`～＝501～。
- 聽短劇：寫法和做的順序在 `content/SHOW.md`，一集一個檔：`content/ja/t01.txt`，工具是 `tools/show.py`，單句的聲音由 `tools/mix.py` 混成一整集，打包成 `data/ja_t.json`。
- 考日檢：出題的規矩、格式和檢查順序在 `content/EXAM.md`，題目在 `content/ja/n5.json`，工具是 `tools/exam.py`，打包成 `data/ja_n5.json`。
- 考英檢：同一份 `content/EXAM.md` 的後半段，題目在 `content/en/gept1.json`，工具是 `tools/gept.py`，打包成 `data/en_g1.json`。
- `python tools/tone.py run`、`boss`、`gate`：他要講的每一句能對誰講。三個 AI 各打一次分數，對長輩、主管、客戶不夠客氣的，要寫好換哪一句（`content/ja/_boss.txt`），再由 `check.py run boss` 請四個 AI 查。`gate` 要全部是 0。
- `python tools/fill.py content/ja/b21.txt`：別課寫過的中文自動帶進 `[字]`，列出還要自己寫的；`fill.py set 檔 "詞=中文; …"` 補上。
- `python tools/find.py ja "正規式" 25 10`：在母語者例句庫找句子（日、英各十幾萬句，放在 C:/tmp/lang_method/corpus_native）。
- `python tools/course.py lint content/ja/11.txt`：檢查讀音、中文、來源、每個回答對不對得到。
- `python tools/check.py run ja 11`、`show ja 11`：四個 AI 各自檢查每一句，有人說錯就要改。紀錄在 `tools/checked.json`。
- `python tools/check.py gate`：上線前要是 0 句沒問完、0 句有人說錯（`run more` 是「身邊的東西」、聽數字和通用句）。
- `node test/talks.mjs ja 11`：把一關的上場印成幾場對話來念；`python tools/flow_check.py run ja 11`、`show ja 11`：請兩個 AI 找接不起來的地方。
- `python tools/gloss.py run`、`second`、`gate`：句子拆成格子以後，每一格下面的中文在那一句對不對。字典一個字只寫一種意思（when＝什麼時候），放到句子裡常常不合（when you called＝…的時候），所以一句一句問 GPT，不對的只換那一句的那一格，換過的再請第二個 AI 看一次；結果在 `tools/gloss.json`，打包時掛到那一句的 `cz`。改了課文或 `_common.txt` 就要再跑一次（只問變了的句子）。`same` 是把同一個字的不同寫法統一成一種。
- `python tools/tiles.py run ja`、`show ja zero`、`gate`：不出聲用點的排句子，每一句先查好「換個順序也對的排法」和「多放幾塊用不到的」。GPT 出題、Claude 不看答案自己排一次；換個順序的排法兩邊再各打一次分數，都說「老師會直接打勾」才算對（倒裝、問句順序不對都不算）。改了課文，`build` 之前要跑，`gate` 要是 0 句沒問完。結果在 `tools/tiles.json`。
- `python tools/course.py build`：打包成 `data/*.json`；`python tools/tts.py`：補還沒有的聲音（`--clean` 刪掉沒用到的）；`python tools/credits.py`：例句作者名單。
- `python tools/tts_check.py ja`、`en`：真的把每個聲音檔聽一次，找念錯的字。日文念錯的跑 `python tools/tts_check.py fix`，會自動試別的寫法、聽對了才寫進 `tools/tts_fix.json`，再重跑 build、tts。整句的高低音查不出來。
- `tools/accent.py`（要用有 fugashi、numpy 的 venv python 跑）：單獨念的日文字高低音對不對。量聲音檔的音高線跟字典比，`gate` 要 0 個；合成聲音常把單獨一個字念歪（犬、猫、秋…），`accent.py try 犬 いぬ=0` 會試各種寫法，挑高低音像、念法也對的寫進 `tools/tts_fix.json`。怎麼寫都不對的（飴 會念成 雨）寫進 `tools/tts_cut.json`：放進句子裡念，再把那個字剪出來。看過沒問題的記在 `tools/accent.json`。
- `python tools/tts_ipa.py hear`、`gate`：英文再照音標聽一次。語音辨識分不出「拼法一樣、念法不同」的字（live 住／現場、close 關／近），這個分得出來：聲音念的要跟畫面上標的音標是同一種，`gate` 要 0 處。聲音念錯就在 `tools/tts_fix.json` 換個寫法（close → cloze），音標標錯就改 `tools/kk.py` 的 `FIX`、`NEXT`。
- 英文音標（KK）由 `tools/kk.py` 查字典，`build` 會自己叫它，照台灣課本的寫法。少一個字的音標，有那個字的句子念完就沒有分數：`build` 會列出查不到的字，`test/phones.py` 會列出沒有分數的句子，都要是 0。
- 「身邊的東西」：`content/ja/things_fix.json` 改錯字，再跑 `tools/things.py`（用 C:/tmp/lang_method/venv 的 python）。

## 插圖
- 哪一句配哪張圖：`content/ILL.txt`。改完跑 `python tools/ills.py`（原圖 → `img/*.webp`、`js/ills.js`），再跑 `node test/ills.mjs ja`、`en` 看每一句配到什麼。
- 只放跟這句話的意思緊扣的：看得到的東西、動作、對方問話時手上在做什麼、那一課的現場。「和、很、什麼」、姓氏、數字不放圖，不拿不相干的圖裝飾（研究說裝飾圖會讓人學得比較差）。
- 畫風固定：黑色簽字筆、最多兩個顏色、沒有背景。每一點都換成固定的六個顏色之一，沿著外形剪下來直接貼在深色底上，不要方框、漸層、發光。
- 固定的人：學的人（黑短髮、紅上衣）、佐藤（鮑伯頭、黃外套）、艾瑪（淺色長髮、藍襯衫）。同一課裡的店員要長得一樣，男女要跟那一課的 `@voice` 一樣。
- 加新圖：在 `tools/ills/list.json` 寫一段英文說明 → `python tools/ills/draw.py 名稱`（要有 Codex）→ `python tools/ills.py`。原圖在隔壁的 `kaikou-art/raw`，不進 git。
- 動作是 2×2 四格，聲音一放就演一次，演完停在最看得懂的那格。

## 程式
- `js/lesson.js`：上課的每一種步驟。`js/steps.js`：把場合的句子也排成一樣的步驟。`js/path.js`：首頁、怎麼上課、上完課。
- `js/story.js`：讀故事、讀文章的目錄、一頁一頁、題目、讀完、講一遍。`js/show.js`：聽短劇，整集播放、猜題、講快的拆開聽、跟著演。
- `js/exam.js`：考日檢、考英檢的題型、練習、模擬考、成績（`js/exwrite.js` 寫作、`js/exsay.js` 口說、`js/excard.js` 表和牌子）。`js/kana.js`：看得懂假名。`js/words.js`：會考的字。
- `js/tiles.js`：不出聲的時候怎麼把句子拆成一塊一塊、怎麼對答案、怎麼說哪裡不對。`js/talk.js`：「練口說」那一頁、練一輪、補念。
- `js/ill.js`：這一句配哪張圖、怎麼排、聲音一放就動。
- `js/fit.js`：每個畫面裝不下的時候自己縮小（圖 → 字和間距），還是不夠才讓他往下滑，底下的按鈕不會擋到字。
- `js/match.js`：判斷他講的對不對、漏了哪一塊（App 和課文檢查共用）。`js/sim.js`、`js/stage.js`：場合的對話怎麼走。`js/voice.js`：放聲音。
- 聽他講話（全部在手機裡算，聲音不會傳出去）：
  - `js/mic.js`、`js/mic-tap.js`：開麥克風收音。`js/ear.js`：畫面叫它聽、它回答聽到什麼。`js/ear-work.js`：在背景下載模型、邊聽邊看他講完了沒。`js/hear.js`：聲音 → 文字，還有「這段聲音跟該講的那句差多少」。
  - 念得多準：`js/phones.js` 把句子拆成一個一個音，`js/say.js` 算每個音像不像，`js/rate.js` 畫成分數和顏色。怎麼來的、準不準看 `tools/say/README.md`。他自己的錄音只留在記憶體，關掉就沒了。
  - 差 3 以內＝講對了，日文 6 以內、英文 8 以內＝聽得懂（`match.js` 的 `verdict`）。這幾個數字是拿一萬多段合成的聲音（正常、很小聲、很慢、很吵、台灣口音）和兩千四百段公開的真人錄音（日文 Common Voice、中國腔英文 speechocean762）試出來的，改了要重試。
  - 真人的聲音偶爾會被模型整句當成沒人講話（合成的聲音試不出這件事），所以對不上的時候會換音量和底噪再聽，最多聽三次（`hear.js` 的 `WAYS`）。
  - 為什麼不用 iPhone 內建的網頁語音辨識：iOS 26 只要用 `<audio>` 放過聲音，它就聽不到，也不報錯（WebKit 321436）；iOS 27.0～27.2.1 每次打開只有第一次聽得到（326069）。改用 `getUserMedia` 自己收音就沒事。內建的只留給電腦、Android 在模型還沒下載好的時候頂著用。
  - `python tools/ear.py`：把模型打包成 `ear/`（日文約 61 MB、英文約 62 MB，第一次打開時下載，存在手機的 `ear-1` 那一格，換版不會重抓）。onnxruntime-web 停在 1.18：1.19 以後一開始就要佔 4 GB 位址，iPhone 會拒絕。
  - 設定裡的「麥克風檢查」可以把最近幾次的狀況複製出來看。
- 測試（都用看不到的背景瀏覽器、手機尺寸；網址加 `?nosw` 不裝離線檔）：
  - `test/walk.py ja 101 [wrong|quiet|hands|weak|old|twice]`：把一課走完，每個畫面截圖拼成總覽圖；`test/walk.py all` 每一課都走，`all quiet` 用不出聲走。按鈕都用真的手指點：程式的 `click()` 測不出「同一下傳到下一頁、整頁被跳過」（結果頁曾經這樣不見）。
  - `python test/still.py ja 101 [quiet]`、`ja scene 11 [quiet]`：每個結果頁放著不管都不會自己往下，按「再念一次」真的能再念。
  - `python test/mode.py ja`：右上角換出聲／不出聲，換了留在同一步。
  - `python test/tiles.py ja`：不出聲排句子。每一句都拆得開、拼得回來；排對、多一塊、少一塊、順序錯、換個順序也對、提示、跳過、補念，說的話都要對。
  - `python test/word.py ja`、`node test/join.mjs`：每一個換過中文的字點下去，跳出來的是那一句的意思；小字（と、から、の…）併進前一格以後的中文。
  - `python test/talk.py ja`：練口說。分頁、每一段課後情境、練一輪，都從頭講到尾。
  - `python test/fit.py [quiet] ja:101-107`、`ja:s1-8`（s＝場合、m＝課後情境、q＝練一輪）：每個畫面用六種手機大小量一次，有沒有字被切掉、被擋住、按不到。
  - `python test/check.py ja`：開頭先講舊的、停一下、先休息再接著上、考一考。
  - `node test/plan.mjs ja show`：把 20 課一次上完，看每課開頭會挑哪幾句舊的、中間停在哪、哪幾塊教完就再也沒回來。
  - `python test/tell.py ja 231 [shot]`、`all [ja:201-222]`：進階的「講清楚」各種走法：一次講完、只講一點、漏掉再補、講錯、看提示、跳過、不出聲。
  - `python test/story.py ja:601-624 [quiet]`：讀故事（601～612）、讀文章（613～624）從封面走到講完一遍。每個字點下去都有中文、念完停住、選錯找得到那一句、上一頁下一頁、離開再回來，六種手機大小都量。
  - `python test/show.py ja:701-712 [quiet]`：聽短劇從頭走到跟著演、隔天複習。字幕和亮的人跟聲音對不對得上、停、倒回去、慢一點、每一句能對誰講點得開。
  - `python test/exam.py`、`exam.py drill bun`、`mock 1`、`kana 0`、`words 0 W`：考日檢每一種題目從頭做到結果，模擬考三段走完、中間離開再回來、時間到了，成績要跟自己算的一樣。英檢在前面加 `g1`：`exam.py g1 drill essay`、`g1 loud`（說的四種開口走一遍）、`g1 talk`（寫作和口說的模擬考）。
  - `python test/roam.py ja|en [幾層]`：到處按一遍，看得到的每一種按鈕各按一次，有沒有錯、會不會跑出空白頁。改了頁面一定要跑。
  - `test/flow.py ja 11 [wrong|quiet]`、`test/flow.py all [quiet]`：場合從頭走到尾。
  - `python test/hear.py ja 12`：用真的聲音檔當麥克風，看語音辨識整條路通不通；`ja lesson 101-120`、`ja scene 1-30`、`ja tell 201-245`：整課、整個場合每一句都用聲音回答；`cases`：沒講話、有雜音、講到一半停下來這些狀況。
  - `python test/phones.py`：打分數用的音拆得對不對、畫面的格子對不對得上。
  - `python test/get.py`：模型下載很慢、沒網路、下載到一半換語言。
  - `node test/sim_all.mjs 60 [201-245]`：每個場合各模擬 60 場，照任務講要過、亂講不能過；進階的一開口就講完整件事，後面不可以再問。
  - `node test/asr_zero.mjs ja <聽寫結果>`：用真的語音聽寫結果測判斷準不準。
  - `test/upgrade.py`（舊進度不會掉、會自己換新版）、`test/offline.py`（沒網路也能上課）、`test/pages.py`（每一頁都打得開）。
  - `KK_WEBKIT=1` 換成 Safari 核心，`KK_URL=網址` 改測線上版。
- commit 前自動跑 `tools/release.py` 更新離線檔的版本，commit 完自動推上 GitHub Pages。

## 來源
- 例句：Tatoeba（CC BY 2.0 FR），作者名單在 `credits.html`。
- 招牌字型：Google Fonts（SIL OFL 1.1），只保留用到的字；原檔放 `tools/fonts/`（不進 git）。
- 插圖：用 AI 畫，再自己重新上色、剪裁。圖示：Phosphor Icons（MIT）。
- 英文音標：CMU Pronouncing Dictionary（BSD）。
- 日檢 N5 考哪些字：open-anki-jlpt-decks（MIT，原本是 Jonathan Waller 整理的，不是官方公布的）；題數、時間、版面照日檢官網。
- 英檢初級考哪些字：[語言訓練測驗中心公布的字表](https://www.lttc.ntu.edu.tw/tw/vocabulary)（只看要考哪些字，中文、例句都是自己配的）；題數、時間、給分照全民英檢官網。
- 語音辨識：日文 ReazonSpeech、英文 k2-fsa icefall（GigaSpeech），都是 Apache 2.0；ONNX Runtime Web（MIT）。
- 發音準確度：用 Common Voice 17（CC0）、LibriSpeech 和 speechocean762（CC BY 4.0）的真人錄音訓練的小模型。
- 音效：Kenney（CC0），嗶嗶聲、鈴聲、雨聲是程式算的。
- 句子的聲音是合成語音（edge-tts），目前只供自用，要對外賣之前得換掉。
