# 「開口」課程檔寫法

App 給零基礎的台灣人用，只練「聽」和「說」，目標是日常遇到日本人／英美人能聊天、能把事情辦成。學的人看不懂英文，所有說明一律繁體中文、台灣用語。沒有單字表要背：骨架句＋換字＋真的上場講。

一關一個檔：`content/ja/NN.txt`（日文）、`content/en/NN.txt`（英文），NN 是兩位數。**先看樣本 `content/ja/11.txt` 和 `content/en/11.txt`，照那個樣子寫。** 寫完跑檢查，`✗` 要全部修到沒有，`⚠` 每一條都要看過、確定沒問題才留：

```
python tools/course.py lint content/ja/09.txt
```

找母語者寫的句子（日文 12 萬句、英文 155 萬句，正規式，短的先列）：

```
python tools/find.py ja "はどこですか" 20 60      # 語言 正規式 最長字數 最多幾句
python tools/find.py en "^Where's the" 8 60       # 英文長度算單字數
```

## 最重要：不能教錯

這個 App 的使用者最怕「學到後面才發現一直學錯」。所以：

1. **他要講的句子（骨架的 S）從母語者的句子裡挑，不要自己編。** 先用 find.py 把這個句型找出來，挑日常用得到、自然、不粗魯、不老派的。照抄的寫 `T編號`；只換一個詞的寫 `~T編號`（那個編號要是同一個句型）。八成以上要有 T 或 ~T。真的找不到才自己寫，來源寫 `-`。
2. 例句庫裡也有怪句子（翻譯腔、男性粗魯口氣、過時講法、譯自別國情境）。你要自己判斷「現在三十歲左右的人，對店員或剛認識的人會不會這樣講」，不會就不要用。
3. 日文他要講的一律「です・ます」體，不用 僕／俺／あなた；男女都能講。英文用美式日常講法，禮貌但不文謅謅。
4. **換字之後意思要成立。** 每一句都自己念一遍：在那個情境真的有人這樣講嗎？助詞對嗎？動詞配得起來嗎？（例：行っています 是「已經去了」不是「正在去」；聞いてもいいですか 會被聽成「可以問嗎」；英文當場決定的事用 I'll。）
5. 對方（店員、櫃台、路人）講的話要是真實會聽到的講法：日文店員用客氣話、朋友用普通體和縮短音；英文用 gonna、wanna、You all set? 這種真的會聽到的。**每一關最多上網查三次**（WebSearch，或 web-fetch），用官方或現場用語核對，例如文科省つなひろ、IRODORI、JR／飯店／便利商店的接客用語頁、VOA Learning English、美國海關或航空公司的問答頁。查到依據的，來源寫 `W:網域`（例 `W:tsunagarujp.mext.go.jp`）；是一般常識講法寫 `-`。只參考講法，不要整段抄別人的教材。
6. 事實不能錯（規定、金額、習慣）。沒把握就換掉不寫。

## 檔案內容

```
@no 11
@title 便利商店結帳          ← 關名，中文，十個字內
@sign コンビニ              ← 招牌上的字：外語、短（日文 ≤6 字、英文 ≤14 字母），畫面上做成店家招牌
@goal 順利結完帳：…          ← 這一關辦成什麼事，一句話
@npc 店員，二十幾歲男生，…    ← 對方是誰
@voice m                   ← 對方的聲音（下面有表）
@hear_who 電話那頭的人      ← 可不寫：[聽] 那段講話的人跟對方不一樣的時候才寫
@scene 晚上十點的便利商店，…  ← 場景一句話
@persona …                 ← 給以後的 AI 對話用：這個人的個性、心情、目的、會多問什麼（中文 60～120 字）
```

`[骨架]` 2～3 個骨架，每個 6～8 句：

```
= 〇〇は大丈夫です | 不要某樣東西，客氣地推掉 | 大丈夫/いりません/いらない/結構
S <袋[ふくろ]> は 大丈夫[だいじょうぶ] です。 | 袋子不用。 | 店員拿起袋子看著你，你自己有帶。 | ~T12024147
```
- `=` 三格：骨架（換字的地方寫 〇〇）｜什麼時候用｜核心詞（講話時一定要出現的詞，`/` 是「或」，` + ` 是「而且」，左右要空格）。同一個骨架裡可以混幾種同義講法，核心詞把它們都列進去。
- `S` 四格：外語｜中文意思｜情境｜來源。`<>` 標出跟別句不一樣的那一塊，每句都要有。
- 情境是給他看著中文就開口的題目：講清楚「發生什麼事、你要幹嘛」，讓人只會想到這一句；25 字左右；不能有外語、不能把句子直接翻出來；要具體、像真的會碰到的事。
- 每句換的東西要真的用得到，而且種類不同（東西、時間、地點、否定、原因輪著換），不要七個都是水果。
- 句子要短、好講：日文 20 字內、英文 9 個字內。

`[聽]` 5～8 句，這個場合對方會講、他要聽得懂的：
```
L お弁当[べんとう]、 温[あたた]めます か？ | 便當要加熱嗎？ | 温[あたた]めます | -
```
四格：外語｜中文意思（彼此不能一樣）｜聽到哪個詞就懂了｜來源。要包含至少一句縮短音、客氣話或口語。

`[上場]` 跟真人對話的腳本。手機會把他講的話轉成文字，用「判斷」對到其中一個回答，對方照他真正講的反應。
```
O 開場，中文一句：你在哪、手上有什麼、要幹嘛。
# 回合名稱 *            ← 名稱用英文小寫。旗標：* 這幾個回合順序打亂；! 突發狀況（每次隨機抽一個插進來）；? 只有別的回合跳過來才會發生；r 這一回合就是在練「請再說一次」這類求救句。突發和打亂的回合可以加先後條件：`# insta ! >together`＝只能排在 together 之後；`# phone ! <time`＝只能排在 time 之前（可以寫好幾個，只能指主要回合）
C 中文：現在你要開口做什麼（他要先講話的回合才寫）
N 對方講的話 | 中文 | 來源       ← 可以寫 2～3 種講法，每次隨機
E 換簡單一點的講法 | 中文        ← 他聽不懂時對方會改講這句，要真的比較簡單
W 代號 中文任務                  ← 這次隨機抽一個給他（例：W yes 便當要加熱）。不能只寫「要」「不要」，要單獨看得懂
A 代號 | 示範回答 | 中文 | 判斷   ← 由上往下比，先對到先算；要把會攔截別人的排好順序，通常「不要」放前面
R 代號 | 對方的反應 | 中文        ← 可不寫
G 代號 > 回合名稱                ← 這個回答之後跳去某個 ? 回合（例：只說要咖啡，店員追問冷的熱的）
I 對方給的資訊 | 完整中文 | 短答案  ← 他問問題的回合用：每次隨機給一種答案，至少 3 種
Q 中文問題                       ← 有 I 就要有 Q，例：廁所在哪？App 會拿短答案當選項，考他有沒有聽懂
Z 收尾的話 | 中文                ← 1～2 句
```
- 主要回合 4～6 個、突發狀況 2～3 個。至少一個回合是「他問、對方給資訊、他要聽懂」（I＋Q），除非這一關完全不適合。
- 主要回合合起來要把這一關的骨架都用到；突發狀況是沒教過、但真的常碰到的一句。
- 判斷寫「對方聽到什麼詞就懂了」，不是要他一字不差：`トイレ/お手洗い + どこ/あります`。短的詞（はい、いえ、ええ、yes、no、not）要寫 `^はい`、`^no`，代表出現在句首才算。英文會自動處理大小寫、複數、縮寫。
- 聊天的關卡（沒有對錯的問題）用 W 給他這次的設定（例：W travel 你是來玩的），他就有東西可以講。也要安排一個回合叫他反問對方。
- 對方的名字、數字、時間、地點都直接寫死在句子裡；要變化就多寫幾種。
- 他講的示範回答也要過第「不能教錯」的標準。

`[地雷]` 1～2 點，台灣人最容易出糗或聽錯的地方：
```
! 袋[ふくろ] は 大丈夫[だいじょうぶ] です。 | 中文說明：會被誤會成什麼、該怎麼講。
```
前面放正確的那句（App 會念出來）。說明裡如果要提錯的講法，寫清楚那是錯的。

`[字]` 這一關所有句子（骨架、聽、上場、地雷）出現過的詞，點一下會跳中文。`外語=中文`，用 `;` 分開。到處都有的小詞在 `_common.txt` 已經有了，不用再寫；漏掉的檢查程式會列出來。解釋要照這一句裡的意思寫，短。

## 日文的標記
- 詞和詞之間空一格，助詞自己一格：`お水[みず] を 二[ふた]つ ください。` 動詞連同尾巴一格：`食[た]べました`、`待[ま]って ください`。`です か`、`ます` 前面的動詞照樣本。
- 每個漢字都標讀音，送假名放外面：`温[あたた]めます`、`大丈夫[だいじょうぶ]`。數字和英文字也標：`3[さん]番[ばん]`、`Wi-Fi[ワイファイ]`；時間、數量盡量寫漢字：`七時[しちじ]`、`二人[ふたり]`。
- 讀音跟辭典不同會出 ⚠，回頭確認現在日常怎麼念（例：明日 念 あした）。
- 羅馬拼音由程式產生，不用寫。

## 英文的標記
- 照一般寫法。`<>` 包住換字的那一塊，標點放外面：`Can I get <a bag>?`
- `[字]` 可以寫片語：`to go=外帶`、`check in=入住`，長的先比。

## 聲音代號（@voice）
- 日文：f 女、m 男、of 年長女性、om 年長男性
- 英文：us-f、us-m、us-f2、us-m2（美國）、uk-f、uk-m（英國）、au-f、au-m（澳洲）、in-f、in-m（印度）、sg-f、sg-m（新加坡）、ie-m（愛爾蘭）、ca-f（加拿大）。大部分用美國，偶爾換別的口音。

## 四個 AI 最常退回的地方（寫的時候就避開）

寫完、lint 過了之後，還要過四個 AI 的檢查，任何一個說 bad 就不能用：

```
python tools/check.py run ja 9        # 只問還沒問過、改過的句子，一關約一分鐘
python tools/check.py show ja 9       # 列出有人說 bad 的，和他要講的句子有三個以上說 note 的
```

- **對方是店員、櫃台，問客人一律保留客氣**：人數用「何名様」，客人的東西加「お／ご」（お席、お飲み物、お荷物、お部屋），不要直接丟「いりますか」「いいですか」「ありますか」「買いますか」「見せてください」。
- **E（簡單講法）是「短」，不是「沒禮貌」**：「お席は二時間までです。大丈夫ですか？」「現金で大丈夫ですか？」「サイズ、どうですか？」「こちらにしますか？」。E 要比原句短、不能換成別的問題（原本問幾晚就不能改問幾天，原本問要不要換日期就不能改問有沒有空）。英文 E 不要加「Yes or no?」，聽起來不耐煩，用「Want a bag?」「First time here?」這種短問句。
- **對方的反應要接得下去**：不要只有冷冷一句「そうですか。」，後面接有用的（「では、大きいサイズをお持ちしますね。」）。
- **現在的人怎麼講**：スマホ（不是 携帯）、なんて（不是 何と）、「もうちょっと…てもらえますか」比「もう少し…てください」柔和；點餐回冷熱用「アイスで」。
- 對方問你的感想，回答不要加「ね」（おいしいです，不是 おいしいですね）。
- **情境的對象要配得上句子**：學的是「です・ます」，情境就寫剛認識的人、同事、店員，不要寫很熟的朋友。
- **情境不能跟場景打架**：已經在房間裡了還問幾點可以入住、被鎖在門外卻用房間電話、手機快沒電卻說 My phone's dead。
- **問路、問車要把目的地講出來**，不然對方沒辦法回答：Where do I get off for the museum?
- **他的回答要真的回答到問題**：問放假做什麼，就不能只答「喜歡遊戲」。
- **中文意思不多講也不少講**：原文沒有「突然」「也」「昨天」就不要加；「お待ちしておりました」是「恭候光臨」，不是「等您很久了」；final sale 是「賣出不退」，不是「出清」。
- **地雷的說明不要講死**：不寫「一定」「不能」「美國人不會這樣講」「台灣人最常在這裡出事」，寫「通常」「容易被聽成」「比較自然的是」。

## 每一關的骨架（照這份寫，不要換題目；括號裡是換字的方向，可以自己加）

### 日文
1 請再說一次｜①もう一度〇〇（お願いします／言ってください／言ってもらえますか／見せてください／ゆっくり…）②もう少し〇〇てください・お願いします（ゆっくり話して、大きい声で、簡単な日本語で）③〇〇がわかりません（意味、漢字、読み方、使い方、日本語があまり）。上場：對方故意講一長串快又客氣的話，他要用求救句，對方換簡單的說，他再回答。這關回合多用 r 旗標。
2 這個怎麼說｜①〇〇は日本語で何と言いますか（これ、この色、この料理…）②〇〇ってどういう意味ですか（割引、準備中、売り切れ、営業中、禁煙…真的會在街上看到的字）③〇〇てください（ここに書いて、見せて、読んで、教えて、指でさして）
3 叫人、道謝、道歉｜①すみません、〇〇（ちょっといいですか、通してください、お願いします…）②〇〇、ありがとうございます／ました（本当に、手伝ってくれて、教えてくれて、待ってくれて）③すみません、〇〇（間違えました、遅れました、知りませんでした、落としました）
4 名字、從台灣來｜①〇〇です／と言います／と呼んでください（リン、チェン、ワン…）②〇〇から来ました（台湾、台北、台湾の南のほう、昨日台湾から）③〇〇は何ですか・どちらですか（お名前、お国、お仕事、趣味；どこから来ましたか）
5 做什麼、來玩還是工作｜①〇〇で来ました（観光、仕事、旅行、一人、友達と二人）②〇〇の仕事をしています・〇〇をしています（動画の編集、デザイン、会社員…）③〇〇います（五日間、一週間、金曜日まで、来週まで）
6 聊天氣｜①今日は〇〇ですね（暑い、寒い、いい天気、風が強い、蒸し暑い）②〇〇は雨ですか・降りますか（明日、週末、午後、夜）③台湾は〇〇（もっと暑い、雪が降りません、冬も暖かい、雨が多い）
7 給人看照片｜①これは〇〇です（家族、妹、うちの猫、台湾の夜市、私の部屋）②〇〇で撮りました（台北、海、去年京都、友達の家、携帯）③写真、〇〇てもいいですか・てもらえますか（撮っても、一緒に撮っても、撮って、送って）
8 送東西、到別人家｜①これ、〇〇です。どうぞ（台湾のお茶、パイナップルケーキ、お土産、お菓子）②〇〇てもいいですか（トイレを借りて、ここに座って、写真を撮って、手を洗って、窓を開けて）③〇〇ですね（すてきなお部屋、おいしい、かわいい、きれい、いい匂い）。上場要用到 お邪魔します、いただきます、ごちそうさまでした
9 幾位、要等多久｜①〇人です（一人、二人、三人、大人二人と子供一人、あとからもう一人来ます）②待ち時間：どのくらい待ちますか、何分ぐらい、何時ごろ入れますか、ここで待ってもいいですか ③〇〇がいいです・でお願いします（カウンター、テーブル席、窓際、禁煙席、静かな席）
10 指菜單點餐｜①〇〇をください・お願いします（これ、これを二つ、お水、同じもの、取り皿）②〇〇は何ですか・〇〇ですか（おすすめ、一番人気、これは何の肉、これは辛い）③〇〇はありますか（英語のメニュー、写真のあるメニュー、辛くないもの、ノンアルコール）
11 已經寫好（樣本）
12 咖啡店｜①〇〇を一つください（ホットコーヒー、アイスラテ、紅茶、チーズケーキ、これのSサイズ）②〇〇でお願いします（店内、持ち帰り、ホット、Mサイズ、氷少なめ、砂糖なし）③〇〇はありますか・使えますか（Wi-Fi、コンセント、空いている席、豆乳、トイレ）
13 結帳、刷卡｜①〇〇をお願いします（お会計、領収書、別々のお会計…）②〇〇で払えますか・〇〇は使えますか（カード、現金、スマホ、スイカ、台湾のカード）③〇〇でお願いします（一括、別々、一緒、現金、タッチ）
14 東西在哪（店裡）｜①〇〇はどこですか（レジ、薬、日焼け止め、水、エスカレーター、試着室）②〇〇を探しています（お土産、充電器、この本、帽子、友達へのプレゼント）③〇〇は売っていますか・ありますか（電池、傘、切手、同じもの）
15 多少錢、我要這個｜①〇〇はいくらですか（これ、全部で、一つ、三つで、送料、一番安いの）②〇〇にします（これ、こっち、赤いの、小さいほう、やっぱりこれ、両方）③客氣地不買（見ているだけです、ちょっと考えます、また来ます、やっぱりやめます、今日はいいです）
16 試穿、大一號｜①〇〇てもいいですか（試着して、履いてみて、着てみて、触って、かぶってみて）②もう少し〇〇のはありますか（大きい、小さい、長い、安い、明るい色）③ちょっと〇〇です（大きい、きつい、長い、ゆるい、高い、重い）
17 廁所車站在哪（路上）｜①この近くに〇〇はありますか・一番近い〇〇はどこですか（トイレ、駅、コンビニ、バス停、ATM、交番）②〇〇までどうやって行きますか（駅、空港、このホテル、ここ…拿地圖）③重複一次確認：〇〇ですね（まっすぐ、右、二つ目の角、信号の先、歩いて五分）
18 計程車｜①〇〇までお願いします（駅、空港、このホテル、この住所、東口）②〇〇てください（ここで止めて、右に曲がって、まっすぐ行って、トランクを開けて、ここで降ろして）③〇〇かかりますか・いくらぐらいですか（空港までどのくらい、駅までいくらぐらい）
19 這班有沒有到｜①この電車は〇〇に行きますか・止まりますか ②〇〇は何番線ですか（空港行き、京都行き、次の電車、特急）③〇〇は何時ですか（次の電車、終電、始発、次のバス）
20 買票加值｜①〇〇まで〇枚ください（京都まで大人二枚…）②〇〇たいんですが（チャージし、切符を買い、指定席を取り、予約を変更し、払い戻し）③〇〇席をお願いします（窓側の、通路側の、隣同士の、荷物が置ける）
21 飯店入住｜①〇〇で予約しています・予約した〇〇です（リン、ネット、二名、友達の名前）②〇泊です・〇泊します（一泊、二泊、三泊、今日から四泊、明日まで）③〇〇部屋をお願いします（禁煙の、静かな、高い階の、ベッドが二つの、エレベーターから遠い）
22 寄行李、退房｜①〇〇を預かってもらえますか（荷物、このスーツケース、三時まで荷物、鍵、この袋）②〇〇取りに来ます・戻ります（五時に、午後、夕方、明日の朝、食事のあと）③〇〇てもらえますか（タクシーを呼んで、荷物を運んで、地図を書いて、起こして）
23 網路、早餐、東西壞了｜①〇〇は何時からですか・までですか（朝食、お風呂、チェックアウト、売店）②〇〇を教えてください（Wi-Fiのパスワード、使い方、朝食の場所、行き方）③〇〇ません（お湯が出、エアコンがつき、Wi-Fiがつながり、鍵が開き、テレビがつき）
24 入境問話｜①來做什麼（観光です、仕事です、友達に会いに来ました、五日間です）②〇〇に泊まります（このホテル、友達の家、新宿のホテル、旅館）③〇〇は持っていません（食べ物、肉、果物、薬、危ないもの）；上場含「初めてです／二回目です」
25 哪裡不舒服｜①〇〇が痛いです（頭、お腹、喉、足、歯、ここ）②症狀（熱があります、咳が出ます、鼻水が出ます、吐き気がします、めまいがします、寒気がします）③〇〇からです（昨日、今朝、三日前、さっき、ご飯を食べてから）
26 藥局買藥｜①〇〇の薬はありますか（頭痛、風邪、胃、酔い止め、虫刺され、咳）②〇〇飲みますか（一日何回、一回何錠、いつ、何日間、食後に）③〇〇アレルギーがあります・〇〇でも飲めますか（卵、薬、エビ／子供、お酒のあと）。藥的說明只寫一般常識，不要寫療效保證
27 接電話｜①今、〇〇です（電車の中、仕事中、食事中、外、運転中、会議中）②〇〇さんはいますか・いらっしゃいますか・をお願いします（田中さん、店長…）③あとで〇〇ます（かけ直し、電話し、連絡し、メッセージを送り）；突發：聲音聽不到（聞こえますか）
28 約時間｜①〇〇は空いていますか（土曜日、明日の夜、今週末、七時ごろ、来週）②〇〇はどうですか（七時、駅前、日曜日、焼肉、改札の前）③〇〇はちょっと…（その日、明日、朝、お酒、辛いもの）
29 喜歡不喜歡｜①〇〇が好きです（音楽、アニメ、ゲーム、辛いもの、ギターを弾くの、歌うの、猫）②〇〇は苦手です・あまり好きじゃないです（納豆、人混み、甘いもの、早起き、ホラー映画）③どんな〇〇が好きですか（音楽、食べ物、映画、アニメ、ゲーム）
30 昨天做了什麼｜①昨日、〇〇ました（浅草に行き、ラーメンを食べ、友達に会い、映画を見、買い物をし、一日中寝て（い））②〇〇はどうでしたか（旅行、週末、映画、京都、昨日）③感想過去式（楽しかったです、おいしかったです、疲れました、混んでいました、まあまあでした、最高でした）

### 英文
1 請再說一次｜①Could you 〇〇?（say that again, say that one more time, speak more slowly, speak up a little, spell that）②Sorry, I didn't 〇〇.（catch that, hear you, get that, understand, catch your name）③I don't understand 〇〇.（this word, the question, this menu, what this says）。上場：對方故意講一長串快的，他要用求救句，對方換簡單的說，他再回答。這關回合多用 r 旗標。
2 這個怎麼說｜①How do you say 〇〇 in English? / What's 〇〇 called?（this, that, this color…）②What does 〇〇 mean?（this word, this sign, "sold out", "out of order"… 真的會在街上看到的）③Could you 〇〇?（write it down, show me, draw a map, spell it, type it here）
3 叫人、道謝、道歉｜①Excuse me, 〇〇?（is anyone sitting here, do you work here, can I ask you something, can I get by）②Thanks for 〇〇.（your help, waiting, the ride, everything, coming）③Sorry 〇〇.（I'm late, about that, to bother you, I forgot, about the mess）
4 名字、從台灣來｜①My name's 〇〇. / I'm 〇〇. / You can call me 〇〇.（Lin, Kevin, Amy…）②I'm from 〇〇.（Taiwan, Taipei, a small town in Taiwan, the south of Taiwan）③What's your 〇〇? / Where are you from?（name, last name, phone number, favorite food）
5 做什麼、來玩還是工作｜①I'm here 〇〇.（on vacation, on business, with a friend, by myself, for a wedding, for five days）②I'm a 〇〇. / I work 〇〇.（video editor, designer, student, from home, for myself）③Are you here 〇〇? / What do you do?（on vacation, for work, alone, with your family）
6 聊天氣｜①It's so 〇〇 today.（hot, cold, windy, humid, nice）②Is it going to 〇〇?（rain, snow, rain tomorrow, clear up, get colder）③Is it always this 〇〇?（hot, crowded, windy, busy, quiet）
7 給人看照片｜①This is 〇〇.（my sister, my cat, my room, my hometown, a night market in Taiwan, me ten years ago）②I took this 〇〇.（last year, in Japan, at the beach, with my phone, yesterday）③Can I 〇〇? / Can you 〇〇?（拍照相關：take a picture, take a picture with you, take a picture of us, send me that picture, post this）
8 送東西、到別人家｜①I brought you 〇〇.（some tea, a small gift, some snacks from Taiwan, dessert）②Can I 〇〇?（use your bathroom, come in, help you with that, sit here, have some more）③I love 〇〇.（your place, this song, your dog, the view, this cake）。上場要用到 Thanks for having me、I should get going
9 幾位、要等多久｜①A table for 〇〇, please. / Just 〇〇.（two, four, one, two adults and a child）②等多久：How long is the wait? / How long do we have to wait? / Is there a wait? ③Can we sit 〇〇?（outside, by the window, over there, at the bar, inside, together）
10 指菜單點餐｜①I'll have 〇〇.（this, the same, the chicken, the special, the soup and a salad）②What's 〇〇?（good here, in this, the soup of the day, the special, this）③No 〇〇, please. / without 〇〇（onions, ice, cheese, meat, cilantro, mayo）
11 已經寫好（樣本）
12 咖啡店｜①Can I get 〇〇?（a small latte, a medium iced coffee, a hot tea, a muffin, a decaf）②With 〇〇, please.（oat milk, less ice, no sugar, milk, an extra shot）③Is there 〇〇?（Wi-Fi here, an outlet, a restroom, a table free）；上場含 For here or to go
13 結帳、刷卡、小費｜①Can we get 〇〇?（the check, separate checks, a box, the bill, some more water）②Do you take 〇〇?（credit cards, cash, Apple Pay, this card）③Is 〇〇 included?（the tip, service, tax, the drink, breakfast）
14 東西在哪（店裡）｜①Where can I find 〇〇?（the milk, sunscreen, the elevator, the restroom, batteries, a shopping cart）②Do you have any 〇〇?（umbrellas, phone chargers, adapters, postcards, bigger ones）③I'm looking for 〇〇.（a gift, a charger, a gift for my friend, this book, the exit）
15 多少錢、我要這個｜①How much is 〇〇?（this, that one, the blue one, it with tax, shipping）②I'll take 〇〇.（this one, both, two of these, the small one, it）③I'm just 〇〇.（looking, looking around, browsing, waiting for a friend, looking for now）；上場含 I'll think about it
16 試穿、大一號｜①Can I try 〇〇 on?（this, these, a smaller one, these shoes, the black one）②Do you have this in 〇〇?（a larger size, a small, black, another color, a size eight）③It's too 〇〇.（big, small, tight, long, short, expensive）
17 廁所車站在哪（路上）｜①Is there 〇〇 near here?（a restroom, a subway station, an ATM, a convenience store, a pharmacy）②How do I get to 〇〇?（the station, the airport, this address, this hotel, the museum）③重複一次確認：So I 〇〇?（turn left, go straight, cross the street, take the second right, go past the bank）
18 計程車／叫車｜①Can you take me to 〇〇?（this address, the airport, this hotel, the train station, downtown）②Can you 〇〇?（stop here, drop me off here, open the trunk, turn on the AC, slow down, wait here）③How long does it take 〇〇?（to get there, to the airport, by car, from here, on foot）
19 這班有沒有到｜①Does this 〇〇?（bus go downtown, train go to the airport, bus stop at the museum, train stop here）②Where do I 〇〇?（get off, change trains, buy a ticket, get on, wait）③Is this 〇〇?（the right platform, the train to Boston, seat taken, the last stop, the express）
20 買票加值｜①〇〇 to 〇〇, please.（Two tickets to…, One adult to…, A round trip to…, One way to…）②I'd like to 〇〇.（top up my card, change my ticket, reserve a seat, cancel my ticket, sit together）③What time does 〇〇?（it leave, the train leave, we get there, the last bus leave, the next one come）
21 飯店入住｜①I have 〇〇.（a reservation, a reservation for tonight, a reservation for two nights, a reservation under Lin, two suitcases）②I'd like 〇〇.（a quiet room, a non-smoking room, a room with two beds, a room on a high floor, an extra key）③What time is 〇〇?（check-out, check-in, breakfast, it now, the last shuttle）
22 寄行李、退房｜①Can I leave 〇〇 here?（my bags, this suitcase, my luggage, this box, my coat）②I'll be back 〇〇.（at five, in an hour, this afternoon, before dinner, tomorrow morning）③Could you 〇〇?（call me a taxi, help me with my bags, hold this for me, print this, watch my bag）
23 網路、東西壞了｜①What's 〇〇?（the Wi-Fi password, the network name, my room number, the front desk number）②〇〇 isn't working.（the air conditioner, the TV, the shower, my key card, the Wi-Fi, the light）③Could I have 〇〇?（some more towels, another pillow, a blanket, an extra key, some toilet paper）
24 入境問話｜①I'm staying 〇〇.（for five days, at this hotel, with a friend, in New York, until Sunday）②It's my 〇〇.（first time here, second time, first trip to the US, third visit）③I don't have 〇〇.（anything to declare, any food, any fruit, any meat, any relatives here）。問話參考美國海關官方頁
25 哪裡不舒服｜①My 〇〇 hurts.（head, stomach, back, throat, knee, tooth）②I have 〇〇.（a fever, a headache, a cough, a cold, a runny nose, diarrhea）③I feel 〇〇.（sick, dizzy, tired, cold, weak, better）；上場含 since yesterday
26 藥局買藥｜①Do you have anything for 〇〇?（a headache, a cold, a cough, allergies, an upset stomach, mosquito bites, motion sickness）②Do I take it 〇〇? / How often…（with food, before meals, every day, at night, twice a day）③I'm allergic to 〇〇.（penicillin, nuts, aspirin, eggs, seafood）。藥的說明只寫一般常識，不要寫療效保證
27 接電話｜①Can I 〇〇?（call you back, talk to Emma, leave a message, call you later, speak to the manager）②I'm 〇〇 right now.（on the train, at work, driving, in a meeting, having dinner）③I can't 〇〇.（hear you, talk right now, hear you very well, find it, call you tonight）
28 約時間｜①Are you free 〇〇?（on Saturday, tonight, this weekend, tomorrow night, for lunch）②How about 〇〇?（seven, Sunday, Italian food, the coffee shop near the station, next week）③Sorry, I 〇〇.（can't make it, have to work, have plans, have to go now, have an appointment）
29 喜歡不喜歡｜①I like 〇〇.（music, playing games, singing, Japanese food, playing the guitar, cats）②I don't really like 〇〇.（coffee, horror movies, crowds, sweets, getting up early）③What kind of 〇〇 do you like?（music, food, movies, games, books）
30 昨天做了什麼｜①I 〇〇 yesterday.（went shopping, had pizza, met a friend, watched a movie, stayed home, worked all day）②How was 〇〇?（your trip, your weekend, the movie, dinner, your flight）③It was 〇〇.（great, fun, okay, boring, really crowded, amazing）

## 交件前自己再看一次
- 每一句外語念出來，像不像真的會講的話？中文意思有沒有對？
- 情境的中文，換一個人看會不會想到別句？
- 上場從頭走一遍：任務抽到每一種時，對話接得起來嗎？對方的反應合理嗎？順序打亂後還通嗎？
- 突發狀況插在任何位置都不突兀嗎？
- 檔案存成 UTF-8。
