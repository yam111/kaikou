# 進階場合寫法（201～245、301～345）

先讀完 `SPEC.md`，那裡的規矩全部照用。這份只寫進階**多出來、不一樣**的地方，和 90 個場合的大綱。樣本：`content/ja/b31.txt`、`content/en/b31.txt`（231 東西掉了）。

| | 檔名 | 編號 | 程度 | 他講的一句 | 講清楚 |
|---|---|---|---|---|---|
| 第一段 | `b01.txt`～`b45.txt` | 201～245 | 簡短聊、處理小問題 | 日文 22 字內、英文 11 個字內 | 3～4 點 |
| 第二段 | `c01.txt`～`c45.txt` | 301～345 | 把事情講清楚、講理由 | 日文 30 字內、英文 14 個字內 | 4～5 點 |

上完這裡的人已經會前面 20 課和 30 個初階場合。初階教過的句型不要再當骨架教一次，可以直接拿來用。

## 檔頭多的幾格（都可以不寫）

```
@npc 站員，在車站的失物招領窗口，四十幾歲…   ← 逗號前面那段會放在標題和按鈕上，最多 6 個字
@hear_who 車內廣播        ← [聽] 那段是別人在講的時候
@hear_voice f             ← 那個人的聲音
@tell_who 朋友            ← 「講清楚」是講給別人聽的時候（轉告朋友廣播說什麼），最多 6 個字
@tell_voice m             ← 那個人的聲音
```

## [講清楚]：放在 [聽] 和 [上場] 中間

這是進階的重點：一件事分幾點，**自己從頭講到完**，不用對方一句一句問。

```
[講清楚]
O 今天早上九點左右，你把錢包忘在電車上了。錢包是黑色的，裡面有卡片。你去失物招領窗口，把事情講給站員聽。
N どう されました か？ | 怎麼了嗎？ | -
P 今朝[けさ] 九時[くじ] 頃[ごろ] の 電車[でんしゃ] です。 | 是今天早上九點左右的電車。 | 今天早上九點左右的車 | 九時/今朝/朝 | -
? 何時[なんじ] 頃[ごろ] の 電車[でんしゃ] です か？ | 大概是幾點的電車？
Z 分[わ]かりました。 お調[しら]べ します ので、 少々[しょうしょう] お待[ま]ち ください。 | 好的。我幫您查，請稍等。
```

- `O` 情境：中文，把每一點的事實都講出來（他看完就知道要講什麼），不能有外語。
- `N` 對方先問的一句。
- `P` 每一點五格：外語｜中文｜畫面上的提示（中文事實，2～14 字）｜判斷｜來源。
- `?` 跟在每個 P 後面：這一點漏講時，對方會怎麼追問。外語｜中文。
- `Z` 全部講完，對方接的話。就算他跳過某一點，聽起來也要通，不要重複他講的細節。

寫的時候：
1. **全部接起來念一遍，要像一個人真的在講一件事**，不是條列。可以用 それで、でも、あと、so、but、also 接，但是**每一點單獨講也要聽得懂**（他可能一次只講一點，也可能換順序講）。
2. 至少一半的點要用到這一關的骨架句型，不要全部是新句子。
3. **判斷只抓一個最關鍵的詞**，同義的用 `/`。不要用 ` + ` 要求兩件事都講到：手機聽寫常會漏掉一個詞，漏了就不打勾，他會以為自己講錯。只有會跟別點搞混的時候才用 ` + `。
4. 每一點的判斷不能對到別點的句子（檢查程式會擋）。
5. 不要在這裡用人名：有名字的句子不能打準確度。

## [上場] 多一個旗標：`s`

`# when s`＝這件事他前面可能已經自己講出來了；講過就跳過不問，像真的對話。

- 「講清楚」裡的事實，上場時對方會問到的，那個回合都加 `s`（開頭第一個回合不用）。
- `s` 回合的判斷不能用 `^`（句首）和 `*`，也不要用很普通的詞（はい、大丈夫、yes、good），不然前面隨便講一句就會害這一回合被跳過。
- 上場的事實要跟「講清楚」的情境一樣，不要變成另一件事。
- 主要回合 4～6 個、突發 2～3 個不變。突發要是這個場合真的常發生、初階沒教過的。

## 四個 AI 在進階最常退回的

- 中文不要多講：I was on the train around nine 是「九點左右在車上」，不是「搭九點的車」。
- 地雷講兩個詞的差別，要講到真的差在哪，不要只講一種情況（見つかる＝東西出現了；見つける＝有人把它找出來）。
- 他講的是「～んですが」開頭的請求時，後面要接得下去（お湯が出ないんですが。＝可以停在這裡，等對方接）。
- 日文「〜てしまいました」「〜ちゃった」是遺憾、不小心，中文要翻得出來，但不要每句都加「不小心」。

---

# 第一段：201～245 大綱

照這份寫，不要換題目。「講清楚」的事實日英共用，括號裡是兩邊不一樣的地方；換字的方向可以自己加。每一條的順序：場景和對方｜日文骨架｜英文骨架｜講清楚（每一點用／分開）｜上場（s＝講過就跳過、突＝突發、考＝他問，對方給資訊，要三種）。

## 聽不懂怎麼辦

**201 有沒有聽對**　飯店櫃台（女）剛講完接駁車的事，很快。
- 日 ①〇〇という ことです か（無料、予約はいらない、ここで待つ、現金だけ、三時までに戻る）②〇〇です よね（三時、二番乗り場、毎日、この入口、明日も同じ）③〇〇で 合っています か（この道、この時間、この住所、二人で六百円）
- 英 ①So 〇〇, right?（it's free, I wait here, it leaves at three, I don't need a ticket）②Did you say 〇〇?（fifteen or fifty, Tuesday or Thursday, the second floor）③Just to make sure, 〇〇?（it's every day, I pay on the bus, it's this door）
- 講清楚：把櫃台講的重複一遍，確認沒聽錯。接駁車三點開／在北口搭／上車再付錢／最後一班是晚上九點
- 上場：時間 s、在哪搭 s、怎麼付錢 s、考 去車站要多久；突 對方更正（不是三點，是三點半，要聽出來再確認一次）、突 問幾個人要搭
- 地雷：fifteen／fifty 重音；日文「一時（いちじ）／七時（しちじ）」容易聽混，可以反問「なな時ですか」

**202 用別的話講**　不會那個字，跟店員形容。百元商店（英文是大賣場）店員。
- 日 ①〇〇みたいな もの です（傘、小さい箱、テープ、はさみ、ひも）②〇〇とき に 使います（雨の、寝る、料理する、荷物を送る、髪を乾かす）③〇〇て、〇〇もの です（小さくて丸い、薄くて長い、赤くて柔らかい、軽くて透明な）
- 英 ①It's like 〇〇.（a small box, tape, a big clip, a tiny umbrella）②You use it to 〇〇.（open bottles, cut paper, dry your hair, hang clothes）③It's 〇〇 and 〇〇.（small and round, thin and long, made of plastic）
- 講清楚：你要買曬衣夾，可是不會講那個字。洗好衣服以後用的／小小的、塑膠做的／把衣服夾在繩子上／想要十個左右
- 上場：找什麼、什麼時候用 s、長什麼樣子 s、要幾個 s、考 在哪一區；對方猜到以後會講出那個字（洗濯ばさみ／clothespins）；突 對方拿錯東西來問是不是這個、突 只剩二十個一包的

**203 店員的客氣話**　排隊很紅的蛋糕店（英文是博物館咖啡廳）。[聽] 是店員；「講清楚」是轉告剛從廁所回來的朋友（@tell_who 朋友）。
- 日 ①〇〇は だめ という ことです か（写真、持ち帰り、予約、子供、大きい荷物）②〇〇て ほしい という ことです か（並んで、ここで待って、先に払って、外で食べて）③〇〇で 大丈夫です（そのまま、自宅用、一つの袋、これだけ）
- 英 ①So we can't 〇〇?（take photos, sit here, bring food in, pay in cash）②You want us to 〇〇?（wait outside, line up here, order first, come back later）③〇〇 is fine.（just this, one bag, that, no gift wrap／The regular box）
- 聽（日）恐れ入りますが…お並びいただけますか／店内での撮影はご遠慮いただいております／あいにく本日分は売り切れでございます／ご自宅用ですか／保冷剤はお付けしますか／少々お待ちいただけますか　（英）I'm afraid we're fully booked／We ask that you don't…／If you could just wait over there／We're cash-free
- 講清楚：朋友問店員說什麼。要先在外面排隊／裡面不能拍照／草莓蛋糕賣完了／大概要等三十分鐘
- 上場（跟店員）：請他排隊、不能拍照（他確認是不是不行）、想要的賣完了改選別的、自己吃還是送人、考 要等多久；突 要不要保冷劑／gift box、突 座位限時

## 認識人

**204 我的工作**　交流活動上剛認識的人。
- 日 ①〇〇 仕事を しています（動画を作る、写真を撮る、服を売る、人に教える、病院で受付の）②〇〇ことが 多いです（家で働く、夜まで働く、一人で仕事をする、お客さんと話す）③〇〇て、〇年に なります（この仕事を始めて、今の会社に入って、日本語を勉強して…年、か月）
- 英 ①I 〇〇 for a living.（make videos, take photos, teach kids, sell clothes, fix computers）②I usually 〇〇.（work from home, start late, work alone, talk to clients all day）③I've been doing this for 〇〇.（three years, about six months, a long time）／I've been 〇〇 for…
- 講清楚：你做影片剪輯。工作是剪短影片／大部分在家工作／做了三年／最喜歡看到做好的影片
- 上場：做什麼 s、在哪工作 s、做多久 s、喜歡哪裡 s、反問對方的工作（考 三種工作）；突 好像很辛苦？、突 哪裡看得到你做的影片

**205 為什麼學這個語言**　語言交換認識的人，問你怎麼會想學。
- 日 ①〇〇ので、日本語を 勉強しています（日本が好きな、よく旅行に来る、友達が日本にいる、アニメが好きな）②〇〇 たいです（字幕なしで映画を見、お店の人と話し、一人で旅行し、日本で働き）③毎日 〇〇ています・〇〇前に 始めました
- 英 ①I'm learning English because 〇〇.（I travel a lot, I need it for work, I like American movies, my friend lives here）②I want to be able to 〇〇.（watch movies without subtitles, talk to people, travel by myself）③I started 〇〇. / I practice 〇〇.（three months ago, last summer, every day, on my phone）
- 講清楚：三個月前開始學／每天用手機練三十分鐘／想不用翻譯、自己跟人聊天／最難的是聽，大家講話很快
- 上場：學多久 s、怎麼學 s、為什麼 s、哪裡最難 s、考 對方在學什麼、為什麼；突 稱讚你講得好（日文教「まだまだです」、英文教 Thanks, I'm still learning）、突 對方想請你教一句中文

**206 問回去**　聊天不要停在自己講完。語言交換的人，愛聊。
- 日 ①どうして 〇〇んです か（それを始めた、ここに引っ越した、この仕事を選んだ、その町が好きな）②どんな 〇〇です か・〇〇は どうです か（お仕事、所、お店、今の仕事、休みの日）③へえ、〇〇です ね（すごい、いい、大変、楽しそう、面白そう）
- 英 ①How did you 〇〇?（get into that, end up here, find that place, meet）②What's 〇〇 like?（your job, your town, the food there, your boss）③That sounds 〇〇.（fun, hard, amazing, stressful, like a lot of work）
- 講清楚：對方問你放假做什麼。你喜歡爬山／一個月去一次／上個月跟朋友去看日出／最後問對方：你放假都做什麼
- 上場：以「他問、對方答」為主，考 兩回合（對方的興趣怎麼開始的、對方的工作怎麼樣）＋用反應接話；突 對方反問台灣哪裡好玩

**207 家人朋友**　給新朋友看手機裡的照片。
- 日 ①〇〇は 〇〇人 です（姉、父、友達、祖母；面白い、静かな、よく話す、優しい、まじめな）②〇〇に 住んでいます・〇〇で 働いています ③私より 〇〇です（二つ上、三つ下、背が高い、料理が上手）
- 英 ①My 〇〇 is really 〇〇.（sister, dad, best friend; funny, quiet, kind, into sports）②She lives 〇〇. / He works 〇〇. ③She's 〇〇 than me.（two years older, taller, much louder, better at cooking）
- 講清楚：介紹姐姐。比我大三歲／住在台灣南部／在醫院工作／很愛講話，很好笑
- 上場：這是誰、住哪 s、做什麼 s、是怎樣的人 s、反問對方有沒有兄弟姊妹（考）；突 你們很像、突 下次帶她一起來

**208 最近怎麼樣**　街上遇到好久不見的朋友（以前一起上課認識的，客氣但很熟絡）。
- 日 ①最近、〇〇（忙しいです、よく眠れません、料理を始めました、少し太りました、走っています）②〇〇ように なりました（料理をする、早く起きる、毎日歩く、一人で旅行する）③〇〇そう です ね（元気、忙し、楽し、大変）
- 英 ①I've been 〇〇 lately.（really busy, sleeping badly, cooking a lot, running）②I just 〇〇.（moved, started a new job, got back from a trip, got a cat）③You look 〇〇.（great, tired, happy, different）
- 講清楚：上個月搬家了／新家離公司近，走路十分鐘／每天早上開始跑步／可是工作還是很忙
- 上場：最近好嗎、住哪 s、有沒有運動 s、工作 s、反問對方近況（考）；突 換一下聯絡方式、突 對方趕時間要先走

## 吃喝

**209 訂位**　打電話到餐廳。店員（女）。
- 日 ①〇〇 予約したいんです が（今日の七時に二人で、明日の夜六時に四人で、土曜日に個室を、窓の近くの席を）②〇〇は ありますか・〇〇でも いいです か（個室、子供の椅子、カウンター、七時半、外の席）③予約を 〇〇たいんです が（変更し、キャンセルし、確認し、一人増やし）
- 英 ①I'd like to book a table for 〇〇.（two tonight, four on Saturday, six at seven thirty）②Do you have 〇〇?（anything earlier, a table outside, a high chair, a quiet table）③I need to 〇〇 my reservation.（change, cancel, move, check）
- 講清楚：想訂星期六晚上七點／四個人／其中一個是小孩，要兒童椅／想坐安靜的位子
- 上場：星期幾幾點、幾個人 s、有沒有小孩 s、七點滿了只有六點半（要不要）、電話號碼、考 店在哪／有沒有停車場；突 座位限時兩小時、突 會過敏嗎

**210 裡面有什麼**　餐廳店員，點餐前。
- 日 ①〇〇は 入っています か（卵、豚肉、お酒、牛乳、ナッツ、エビ）②〇〇が 食べられません（エビ、生の魚、牛肉、辛いもの、小麦）③〇〇なし に できます か・〇〇を 抜いて もらえます か（ネギ、わさび、チーズ、パクチー、マヨネーズ）
- 英 ①Does this have 〇〇 in it?（eggs, pork, alcohol, milk, nuts, shrimp）②I can't eat 〇〇.（shrimp, raw fish, beef, dairy, anything spicy）③Can you make it without 〇〇?（onions, cheese, cilantro, mayo, the sauce）
- 講清楚：你對蝦子過敏／一點點也不行／魚可以吃／想知道湯裡有沒有蝦
- 上場：有沒有不能吃的、一點點可以嗎 s、其他海鮮呢 s、考 廚房的回答（有／沒有／可以拿掉）、決定點什麼；突 廚房會用同一個鍋子，可以嗎、突 推薦另一道
- 不寫吃了會怎樣的醫療說明；提醒他：不確定就不要點

**211 送錯、少一份**　忙碌的餐廳，店員端上來的不對。
- 日 ①これ、〇〇んです が（頼んでいない、注文と違う、少し冷たい、まだ焼けていない）②〇〇が まだ 来ていません（飲み物、ご飯、サラダ、私の料理、あと一つ）③〇〇を 頼んだんです が（カレー、鶏の、温かいお茶、二つ、小さいの）
- 英 ①I think this is 〇〇.（the wrong order, someone else's, a little cold, undercooked）②We're still waiting for 〇〇.（our drinks, one more dish, the salad, the rice）③I ordered 〇〇, not 〇〇.（chicken, not pork; hot tea, not iced tea; one, not two）
- 講清楚：你點的是雞肉咖哩／來的是豬肉的／飲料也還沒來／已經等三十分鐘了
- 上場：怎麼了、點的是什麼 s、還有沒有別的沒來 s、要重做還是吃這個、考 重做要多久；突 店員說這道送你、突 結帳時多算一份

**212 推薦店**　飯店附近認識的當地人（英文是民宿隔壁的鄰居）。
- 日 ①〇〇 お店を 知りません か（安くておいしい、朝早く開いている、地元の人が行く、一人でも入りやすい、静かな）②〇〇が おすすめ です（牛肉麺、あの店のカレー、朝ごはん、夜の時間、二階の席）③〇〇ほうが いいです か・いいです よ（予約した、早く行った、現金を持って行った、歩いて行った）
- 英 ①Do you know a good place 〇〇?（for ramen, to eat alone, that's open late, near here, for breakfast）②You should 〇〇.（try the beef noodles, go early, order two, sit upstairs）③Do I need to 〇〇?（book, line up, bring cash, dress up）
- 講清楚：對方要去台灣玩，問你推薦哪裡吃。一間牛肉麵店／在車站旁邊，走路五分鐘／便宜又大碗／中午人很多，早一點去比較好
- 上場：想吃什麼、考 對方推薦的店在哪、要不要訂位、換對方問台灣的店（牛肉麵）s、怎麼去 s；突 對方說那家星期三休息、突 對方要幫你寫下來

**213 跟朋友一起吃**　居酒屋／餐廳，跟剛變熟的朋友。
- 日 ①〇〇 ことが あります か（食べた、来た、飲んだ、作った、見た）②〇〇ましょうか（分け、もう一つ頼み、乾杯し、そろそろ出、写真を撮り）③〇〇は 私が 〇〇（ここ／今日／飲み物；払います、出します、頼みます、取ります）
- 英 ①Have you ever 〇〇?（tried this, been here before, had raw oysters, eaten with chopsticks）②Should we 〇〇?（share this, get one more, order dessert, get going）③Let me 〇〇.（get this one, pay you back, order for us, take a picture）
- 講清楚：教朋友吃小籠包。先放到湯匙上／咬一個小洞／先喝裡面的湯／再沾醬油和薑一起吃（英文可加 it's really hot inside）
- 上場：要點什麼一起分、有沒有吃過這個、怎麼吃 s（分兩回合）、還要不要、誰付錢；突 對方不敢吃辣、突 店員說最後點餐
- 地雷（日）：奢ります 聽起來施捨，跟不熟的人用「私が払います／ごちそうします」

## 買東西

**214 別的顏色尺寸**　服飾店店員，架上沒有你要的。
- 日 ①これの 〇〇は あります か（黒、Mサイズ、違う色、新しいの、長いの）②〇〇に あります か・〇〇でも 買えます か（ほかの店、倉庫、ネット、駅前の店）③もう少し 〇〇のが いいんです が（軽い、薄い、安い、明るい色、小さい）
- 英 ①Does this come in 〇〇?（black, a medium, another color, a longer one）②Could you check 〇〇?（in the back, online, another store, the other size）③I'm looking for something 〇〇.（lighter, thinner, a bit cheaper, warmer, less bright）
- 講清楚：想買這件外套，可是要黑色的／M 號／想要輕一點，因為要放行李箱／後天就要回台灣
- 上場：找什麼、尺寸 s、什麼時候要 s、考 庫存結果（只剩展示的／別家店有／星期五進貨）、決定；突 要不要試別的顏色、突 用寄的可以嗎

**215 免稅退稅**　日本：藥妝店收銀台。英文：新加坡的百貨公司（@voice sg-f），因為美國沒有退稅、英國本島已經取消。
- 日（2026/11/1 起的新制：先付含稅的錢，九十天內離境時在機場給海關確認，之後退錢。看 mlit.go.jp/kankocho/tax-free 和 customs.go.jp/kaigairyoko/taxrefund；**舊制「當場扣掉稅、特殊包裝袋」不要寫**）①〇〇は 免税に なります か（これ、全部、食べ物も、薬も、この金額で）②〇〇が 必要です か・〇〇で いいです か（パスポート、レシート、紙、スマホの写真）③どこで 〇〇ば いいです か（お金を受け取れ、手続きすれ、見せれ、並べ）
- 英 ①Can I get 〇〇?（a tax refund on this, the tax back, a refund on food, a receipt for the refund）②Do you need 〇〇?（my passport, my flight details, to see the receipt）③Where do I 〇〇?（get the money back, show this, line up, scan my passport）　新加坡：同一家店當天滿 S$100（含稅）、要出示護照正本、離境時在機場自助機辦（來源 iras.gov.sg）
- 講清楚：這三樣想一起結／想辦免稅（退稅）／護照帶著／星期天從機場回去
- 上場：要不要辦、護照 s、哪天離開 s、考 錢怎麼拿回來（刷回信用卡／機場櫃台／手機）、東西先不能拆？不要寫沒把握的規定；突 金額不夠還差一點、突 護照放在飯店
- 地雷：現在要先付含稅的錢，錢不是當場便宜

**216 挑禮物**　伴手禮店店員。
- 日 ①〇〇への プレゼント（お土産）を 探しています（母、会社の人、友達、子供、先生）②〇〇ものが いいです（軽い、甘くない、一つずつ包んである、長く置ける、日本らしい）③〇〇ぐらいで お願いします・〇〇以内で（三千円、一つ五百円、十個、二千円以内）
- 英 ①I'm looking for a gift for 〇〇.（my mom, my coworkers, a five-year-old, my boss, my roommate）②Something 〇〇 would be great.（light, not too sweet, local, easy to pack, that keeps for a while）③I'd like to keep it 〇〇.（under thirty dollars, small, simple, around twenty each）
- 講清楚：送給公司同事的／大概十個人／想要一個一個包好的／預算三千日圓（三十美元）以內
- 上場：送誰、幾個人 s、要怎樣的 s、預算 s、考 可以放多久（一個月／兩個星期／今天要吃完）、決定；突 要不要試吃、突 要幾個袋子（分裝用）

**217 機器不會用**　車站售票機旁，按鈴叫站員。
- 日 ①〇〇たいんです が、どう すれば いいです か（英語にし、一枚コピーし、お金を下ろし、チャージし、領収書を出し）②〇〇が 出てきません（お釣り、カード、切符、お金、レシート）③〇〇を 押しても、〇〇（ボタン…動きません、取消…戻りません、ここ…何も出ません）
- 英 ①How do I 〇〇?（change it to English, get a receipt, add money, print from my phone）②The machine 〇〇.（ate my card, won't take my card, didn't give me my change, froze）③I pressed 〇〇, but 〇〇（cancel, but nothing happened）
- 講清楚：放了一千日圓（二十美元）買票／票有出來／可是找的錢沒出來／按了取消也沒反應
- 上場：怎麼了、放了多少 s、票出來了嗎 s、有沒有按什麼 s、考 處理方式（開機器拿給你／到窗口退／等五分鐘）；突 請你寫一下名字、突 哪一台機器

**218 寄包裹**　郵局窗口。
- 日 ①〇〇に 送りたいんです が（台湾、このホテル、空港、この住所、友達の家）②〇〇だと、〇〇です か（航空便…何日かかります か、船便…いくら、一番安いの…いつ着きます か）③中は 〇〇です（服、本、お菓子、割れ物、おもちゃ）
- 英 ①I'd like to send this 〇〇.（to Taiwan, to this address, by air, the cheapest way）②How much is it 〇〇? / How long does it take 〇〇?（by air, to Taiwan, if I send it today）③There's 〇〇 inside.（clothes, books, a mug, some snacks, something breakable）
- 講清楚：要寄到台灣／裡面是衣服和書／還有一個杯子，會破／不急，用最便宜的
- 上場：寄到哪、裡面是什麼 s、有沒有易碎 s、哪種寄法 s、考 要幾天；突 要填單子（可以用手機填嗎）、突 太重要拿掉一點
- 不要寫肉類食品（寄不進台灣）

## 移動

**219 怎麼去最好**　大車站的服務台。
- 日 ①〇〇ば いいです か（どの電車に乗れ、どこで乗り換えれ、どこで降りれ、何番線に行け）②〇〇と 〇〇、どっちが 〇〇です か（電車とバス…早い、これとあれ…安い）③できれば 〇〇たいです（乗り換えなしで行き、座って行き、十二時までに着き、安く行き）
- 英 ①What's the best way to 〇〇?（get to the beach, get to the airport, get downtown, avoid the traffic）②Which one is 〇〇?（faster, cheaper, easier, less crowded）③I'd rather not 〇〇.（change trains, take the stairs, walk too far, stand the whole way）
- 講清楚：想去海邊的水族館／有兩個大行李／不想一直換車／十二點以前要到
- 上場：去哪、有沒有行李 s、幾點要到 s、考 怎麼走（在哪一站換／直達車三號月台／搭公車）、確認一次；突 那條線今天停駛、突 要不要買一日票

**220 車上廣播**　@npc 朋友（坐隔壁，剛剛戴耳機）、@hear_who 車內廣播、@hear_voice 女聲、講清楚也是講給朋友聽。
- 日 聽：まもなく、終点です／お出口は左側です／信号の点検のため、この駅でしばらく止まります／運転を見合わせております／お乗り換えの方は…／携帯電話はマナーモードに…／発車までしばらくお待ちください
- 日 ①〇〇と 言っていました（次は終点だ、二十分遅れる、左のドアが開く、ここで乗り換えだ）②あと 〇〇です（三つ、五分、一駅）③〇〇ほうが いいです よ（降りた、待った、地下鉄にした、急いだ）
- 英 聽：The next stop is…／Stand clear of the closing doors, please／We're being held at the station／Due to a signal problem…／This is the last stop／Please change here for…（真的講法查 mta.info）
- 英 ①They said 〇〇.（this is the last stop, there's a delay, we have to change here, the doors open on the left）②It's 〇〇.（two more stops, the next one, about ten minutes）③We should 〇〇.（get off here, wait, take the subway, move to the front）
- 講清楚：朋友問廣播說什麼。信號有問題／車子會停在這一站／大概晚二十分鐘／可以改搭地鐵
- 上場（跟朋友）：為什麼停 s、要停多久 s、還有幾站、怎麼辦 s、考 朋友用手機查到的（地鐵比較快／公車還有位子／再等五分鐘就開）；突 有人要讓座、突 你的站到了

**221 坐過站**　晚上，終點站的站員。
- 日 ①〇〇て しまいました（乗り過ごし、電車を間違え、寝、終電に乗り遅れ、反対に乗っ）②〇〇に 戻りたいんです が（新宿、さっきの駅、ホテル、空港）③まだ 〇〇は あります か（電車、バス、横浜行き、戻る電車）
- 英 ①I 〇〇.（missed my stop, got on the wrong train, fell asleep, missed the last train, went the wrong way）②How do I get back to 〇〇?（downtown, my hotel, the airport, the last station）③Is there still 〇〇?（a train back, a bus, another train tonight, time to catch it）
- 講清楚：在車上睡著，坐過頭了／本來要在橫濱（Oakland）下車／飯店在那一站旁邊／不知道還有沒有車
- 上場：怎麼了、要去哪 s、考 還有沒有車（十一點半最後一班二號月台／沒車了只有計程車／有夜間公車）、確認月台、怎麼付（要不要補票）；突 你有沒有行李在車上、突 站員說快跑，車要開了

**222 請櫃台叫車**　飯店櫃台。
- 日 ①〇〇 タクシーを 呼んで もらえます か（今、明日の朝六時に、空港まで、二台、大きい）②〇〇んです が、乗れます か（荷物が三つある、四人な、ベビーカーがある、大きい箱がある）③〇〇には、何時に 出れば いいです か（十時の飛行機、九時の新幹線、開店の時間）
- 英 ①Could you call me a cab 〇〇?（for six tomorrow, to the airport, right now, for four people）②We have 〇〇. Is that okay?（three big suitcases, a stroller, a surfboard, four people）③When should I leave 〇〇?（for a ten o'clock flight, to get there by nine, to miss the traffic）
- 講清楚：明天早上五點半要車／要去機場／兩個人，三個大行李／想先知道大概多少錢
- 上場：什麼時候要、去哪 s、行李 s、考 大概多少錢、多久、到了打房間電話嗎；突 建議早一點出門、突 要不要做外帶早餐

**223 租腳踏車**　觀光區租車店。
- 日 ①〇〇 借りたいんです が（自転車を二台、電動のを一日、三時間、子供用のを、大人用を）②〇〇までに 返せば いいです か・どこに 返せば…（何時、明日、別の店に）③〇〇は 付いています か（鍵、ライト、かご、ヘルメット、保険）
- 英 ①I'd like to rent 〇〇.（two bikes, a bike for the day, an electric one, one for my kid）②When do I have to 〇〇? / Where…（bring it back, pay, pick it up）③Does it come with 〇〇?（a lock, a helmet, lights, a basket, insurance）
- 講清楚：想借兩台／借到下午五點／想要電動的，因為要去山上／沒騎過電動的，想請他教
- 上場：幾台、借多久 s、哪一種 s、會不會騎 s、考 要停哪裡／哪裡不能停、付錢和證件；突 下雨怎麼辦、突 椅子太高請他調
- 日本 2023 年起騎車要盡量戴安全帽（努力義務），可以放進聽力

## 住宿

**224 房間有問題**　打電話到櫃台。
- 日 ①〇〇んです が（お湯が出ない、エアコンが冷えない、隣がうるさい、変な匂いがする、トイレが流れない、電気がつかない）②〇〇て もらえます か（見に来、直し、部屋を替え、新しいのを持って来）③もう 〇〇て みました（電池を替え、もう一度つけ、リモコンを押し、窓を開け）
- 英 ①The 〇〇 won't 〇〇. / It 〇〇.（toilet won't flush, AC won't turn on, room smells like smoke, it's really noisy next door）②Could you 〇〇?（send someone up, move me to another room, take a look, bring me a new one）③I already tried 〇〇.（turning it off and on, new batteries, opening the window）
- 講清楚：冷氣不會冷／從昨天晚上就這樣／已經換過電池了／可以的話想換房間
- 上場：怎麼了、什麼時候開始 s、試過什麼 s、要修還是換 s、考 要多久（馬上／三十分鐘／今天客滿，拿電風扇）；突 你在不在房間、突 新房間在別的樓層

**225 多住幾天**　飯店櫃台。
- 日 ①〇〇 延長 できます か（もう一泊、日曜日まで、チェックアウトを十二時まで、同じ部屋で）②〇〇部屋に 変えて もらえます か（もっと広い、禁煙の、静かな、海が見える、ベッドが二つの）③〇〇なら、お願いします（同じ値段、一泊だけ、禁煙、朝食付き）
- 英 ①Can I stay 〇〇?（one more night, until Sunday, till noon, in the same room）②Could I switch to 〇〇?（a bigger room, a quieter room, a room with a view, two beds）③〇〇 is fine.（a smaller room, any floor, the same price, just one night）
- 講清楚：想多住兩個晚上／到星期天／因為飛機改時間了／可以的話想住同一間
- 上場：幾晚 s（第一回合）、為什麼 s、考 有沒有空房（同一間不行要換／可以但比較貴／只有一晚）、決定、付錢方式；突 要早上十點前搬、突 早餐要不要加

**226 推薦行程**　飯店櫃台（英文是青年旅館）。
- 日 ①〇〇たいんです が、いい 所は あります か（自然を見、古い町を歩き、写真を撮り、子供と遊び、静かに過ごし）②〇〇は 混みます か・〇〇も 楽しめます か（週末、朝、雨の日、一人で）③〇〇より、〇〇ほうが 好きです（買い物…散歩、有名な所…静かな所、車…電車）
- 英 ①We'd like to 〇〇. Any ideas?（see some nature, walk around, get good photos, do something indoors）②Is it 〇〇?（worth it, crowded on weekends, easy to get to, okay for kids）③I like 〇〇 better than 〇〇.（old towns…malls, walking…driving, quiet places…famous ones）
- 講清楚：只有明天一天／喜歡老街和拍照／不太想逛百貨公司／沒有車，想搭電車
- 上場：有幾天 s、喜歡什麼 s、怎麼去 s、考 推薦的地方和怎麼去、要不要先買票；突 明天會下雨、突 給你折價券

## 身體

**227 預約看診**　打電話到診所。
- 日 ①〇〇 診て もらえます か（今日、明日の午前中に、予約なしで、子供も、歯を）②〇〇は 持っていません・あります（保険証、予約、診察券、旅行保険、パスポート）③〇〇んです が、大丈夫です か（初めてな、日本語があまりできない、熱がある、今から行く）
- 英 ①Can I see a doctor 〇〇?（today, without an appointment, this afternoon, right away）②I have 〇〇. / I don't have 〇〇.（travel insurance, an appointment, a regular doctor here, my card with me）③Do you take 〇〇?（walk-ins, this insurance, new patients, credit cards）
- 講清楚：從昨天開始發燒／喉嚨也痛／第一次去你們那裡／今天下午想去
- 上場：怎麼了、什麼時候開始 s、來過嗎 s、什麼時候可以來 s、考 幾點、要帶什麼；突 先量體溫幾度、突 請戴口罩從旁邊的門進來

**228 哪裡痛、多久了**　診間，醫生。
- 日 ①〇〇と、痛いです（ここを押す、曲げる、歩く、飲み込む、息を吸う）②〇〇から 痛いです（おとといの朝、荷物を持って、転んで、昨日の夜、三日前）③少し 〇〇て います・〇〇ほど じゃないです（よくなっ、悪くなっ、腫れ；我慢できない、寝られない）
- 英 ①It hurts when I 〇〇.（bend down, walk, swallow, press here, breathe in）②It started 〇〇.（two days ago, after I lifted a suitcase, last night, when I fell）③It's 〇〇.（getting better, getting worse, a sharp pain, worse in the morning, not too bad）
- 講清楚：兩天前搬行李之後，腰開始痛／彎下去的時候最痛／吃了止痛藥，有好一點／後天要搭飛機，有點擔心
- 上場：哪裡、什麼時候開始 s、什麼時候最痛 s、有沒有吃藥 s、考 醫生說怎麼辦（這幾天不要搬重的／貼這個一天換一次／痛還在就再來）、他問能不能搭飛機；突 以前有過嗎、突 躺下來讓醫生按

**229 醫生說什麼**　@npc 醫生；講清楚是回去轉告室友（@tell_who 室友）。
- 日 聽：お薬を三日分出しておきますね／水分をよく取ってください／今日はお風呂を控えてください／熱が下がらなかったら、また来てください／安静にしていてください／お大事に
- 日 ①〇〇ても いいです か（お風呂に入っ、お酒を飲ん、仕事に行っ、運動し、飛行機に乗っ）②〇〇たら、どう すれば いいです か（熱が下がらなかっ、また痛くなっ、薬を飲み忘れ、気持ち悪くなっ）③〇〇ば いいんです ね（三日休め、食後に飲め、水をたくさん飲め）
- 英 聽：I'm going to write you a prescription／Take it easy for a few days／Drink plenty of fluids／If it's not better by Friday, come back／Try not to…
- 英 ①Is it okay to 〇〇?（fly, go to work, take a shower, drink coffee, exercise）②What if 〇〇?（it doesn't go away, the fever comes back, I miss a pill, it gets worse）③So I should 〇〇, right?（rest for three days, take it after meals, drink a lot of water）
- 講清楚：室友問醫生怎麼說。說是感冒／藥一天吃三次，飯後吃／要多喝水、多休息／三天沒好再去一次
- 上場（跟醫生）：醫生說明藥怎麼吃（考）、他問可不可以做某件事、醫生交代（他重複確認）、沒好怎麼辦；突 要不要開證明、突 對藥會不會過敏

**230 藥怎麼吃**　藥局的藥師。
- 日 ①〇〇と 一緒に 飲んでも 大丈夫です か（ほかの薬、お酒、コーヒー、牛乳、この目薬…用 使っても）②〇〇たら、飲まなくても いいです か・やめても…（治っ、熱が下がっ、眠くなっ、気分が悪くなっ）③〇〇 なります か（眠く、何日ぐらいでよく、お腹が痛く）
- 英 ①Can I take this with 〇〇?（other medicine, alcohol, coffee, food, my allergy pills）②Can I stop 〇〇? / What if I 〇〇?（when I feel better, forget one, feel sick）③Will it make me 〇〇?（sleepy, dizzy, thirsty, feel sick）
- 講清楚：平常有在吃過敏的藥／以前吃頭痛藥起過疹子／今天等一下要開車／空腹吃胃會不舒服
- 上場：有沒有在吃別的藥 s、有沒有過敏 s、等一下要不要開車 s、考 一天吃幾次、什麼時候吃、他問一個問題；突 要不要跟原廠一樣的／便宜的（generic）、突 要不要袋子
- 藥的事只寫一般常識；地雷：不確定就問藥師，不要自己停藥

## 出事了

**231** 已經寫好（樣本）。

**232 被偷了**　日：交番的警察；英：警察局櫃台。
- 日 ①〇〇を 盗まれました（財布、かばん、自転車、スマホ、カメラ）②〇〇て ください（助け、警察を呼ん、一緒に来、カードを止め…用 止めたいです、待っ）③〇〇人 でした（背が高い、黒い服の、帽子をかぶった、若い男の、マスクをした）
- 英 ①Someone stole my 〇〇.（wallet, bag, bike, phone, camera）②Please 〇〇!（help me, call the police, stop him, stay with me）③He was 〇〇.（tall, wearing a black hoodie, about thirty, on a bike, with another guy）
- 講清楚：包包被偷了／大概十分鐘前，在咖啡店／去點餐的時候，放在椅子上／裡面有護照和錢包
- 上場：怎麼了、什麼時候在哪 s、那時候在做什麼 s、裡面有什麼 s、有沒有看到人、考 接下來要做什麼（寫資料／先打電話停卡／去台灣的辦事處補護照）；突 有沒有受傷、突 監視器要明天才看得到

**233 叫救護車**　日：119；英：911。接電話的人講話快、一次問一件事。
- 問話順序照真的：119 先問「火事ですか、救急ですか」，再問地址，再問怎麼了、有沒有意識和呼吸，最後問名字電話（來源 city.yokohama.lg.jp 119 頁）。911 先問 What's the address of your emergency?
- 日 ①〇〇が 〇〇ました（友達が倒れ、おじいさんが転び、人が車にぶつかり、血が止まりません）②〇〇に います・〇〇の 前です（駅の北口、ホテルの三階、公園の入口、コンビニ）③〇〇たほうが いいです か（動かさない、寝かせ…用 寝かせた、水を飲ませた、ここで待った）
- 英 ①〇〇 (someone) 〇〇.（My friend passed out, An old man fell, Someone's been hit by a car, She can't breathe）②We're 〇〇.（at the park entrance, on the third floor, in front of the station, across from the bank）③Should I 〇〇?（move him, stay on the line, give him water, wait outside）
- 講清楚：需要救護車／在車站北口前面／朋友突然倒下去了／叫他沒有反應，可是有呼吸
- 上場：火災還是救護車、在哪裡 s、怎麼了 s、有沒有意識 s、電話號碼、考 現在該做什麼（不要動他／到路口揮手／注意他的呼吸）；突 幾歲左右、突 附近有沒有大的建築物
- 地雷：日本 110 警察、119 火災救護車；美國全部 911

**234 地震、避難廣播**　@npc 隔壁房客（剛睡醒，沒聽清楚廣播）、@hear_who 館內廣播。日：飯店地震；英：飯店火警警報。
- 日 聽（照氣象廳、消防廳的講法查）：強い揺れに注意してください／エレベーターは使わないでください／落ち着いて行動してください／係員の指示に従ってください／津波の心配はありません／一階のロビーに集まってください
- 日 ①〇〇ないで ください（エレベーターを使わ、走ら、戻ら、窓に近づか、押さ）②〇〇ましょう（階段で降り、靴をはき、外に出、ここで待ち、一緒に行き）③〇〇は どこです か・〇〇は 大丈夫です か（避難所、階段、非常口；けが、お子さん、津波）
- 英 聽：This is not a drill／Please leave the building／Use the stairs／Do not use the elevators／Stay low／Wait for the all clear（查 ready.gov）
- 英 ①Don't 〇〇.（use the elevator, go back, run, open that door）②Let's 〇〇.（take the stairs, wait outside, stay together, put our shoes on）③Where's 〇〇? / Is 〇〇 okay?（the nearest exit, the meeting point, everyone, your family）
- 講清楚：剛剛有地震（英：火警警報響了）／電梯不能用，要走樓梯／大家到一樓大廳（英：對面停車場）集合／護照和外套要帶著
- 上場（跟隔壁房客）：發生什麼事 s、怎麼下去 s、去哪裡 s、要帶什麼 s、考 工作人員說的（可以回房間了／再等一下／搬到別的地方）；突 對方腳不方便、突 又搖了／警報又響了

## 聊天

**235 唱歌、彈吉他**　音樂酒吧隔壁桌的人。
- 日 ①〇〇を 練習して います・習って います（ギター、歌、ピアノ、ドラム、日本語の歌）②〇〇曲が 好きです（静かな、明るい、昔の、歌いやすい、悲しい）③〇〇 歌えます か・弾けます か（この曲、日本語で、一緒に、少し低く）
- 英 ①I've been learning 〇〇.（the guitar, to sing, the drums, this song）②I'm into 〇〇.（slow songs, old rock, sad songs, anything with a guitar）③Can you 〇〇?（play this one, sing it lower, play and sing at the same time, teach me that）
- 講清楚：吉他彈了三年／是自己看影片學的／最常邊彈邊唱慢歌／下個月要第一次在大家面前唱
- 上場：玩音樂嗎、彈多久 s、怎麼學的 s、平常彈什麼 s、反問對方（考 聽什麼／玩什麼樂器）、要不要一起；突 現在唱一句來聽聽、突 對方說他五音不全
- 不寫真的歌手和歌名

**236 遊戲、動畫、影片**　等車時聊起來的人。
- 日 ①〇〇に はまって います（このゲーム、料理の動画、古いアニメ、韓国のドラマ）②〇〇ところが 好きです（絵がきれいな、友達と遊べる、話が短い、音楽がいい）③〇〇まで 見ました（三話、最後、途中、昨日の）
- 英 ①I'm really into 〇〇 right now.（this game, cooking videos, old anime, a Korean show）②I like that 〇〇.（you can play with friends, it looks so good, the episodes are short, it's funny）③I'm on 〇〇.（episode three, the last level, season two）
- 講清楚：推薦一個遊戲。蓋房子、種東西的遊戲／可以跟朋友一起玩／每天睡前玩一個小時／新手也很簡單
- 上場：最近在玩什麼、怎麼玩 s、一個人玩嗎 s、難不難 s、反問（考 對方在看什麼、看到哪）；突 對方說不要講結局、突 問要不要加好友一起玩

**237 週末**　星期五，語言學校／公司的同事。
- 日 ①〇〇 つもり です（友達と出かける、家でゆっくりする、海に行く、何もしない）②〇〇たり、〇〇たり しました（掃除・洗濯、買い物・料理、寝・映画を見）③よかったら、〇〇ません か（一緒に行き、日曜日に会い、うちに来、写真を見）
- 英 ①I'm going to 〇〇 this weekend.（go hiking, stay home, see a friend, do nothing）②I ended up 〇〇.（staying home, sleeping all day, cleaning my room, going out）③You should 〇〇.（come with us, join us, stop by, bring a friend）
- 講清楚：星期六要跟朋友去爬山／早上六點就要起床／中午在山上吃自己帶的便當／星期天要在家睡一整天
- 上場：週末要做什麼、幾點出門 s、吃什麼 s、星期天呢 s、反問（考）、約不約；突 天氣好像不好、突 上週末呢（用過去式答）
- 地雷（日）：〜つもりです 問別人計畫時不要直接說「〜つもりですか」，像在質問；用「〜ますか」「予定はありますか」

**238 去過哪裡**　青年旅館的客廳，其他旅客。
- 日 ①〇〇 ことが あります（京都に行った、雪を見た、富士山に登った、船に乗った、一人で旅行した）②〇〇が 一番 よかったです（朝の町、温泉、海、夜の景色、食べ物）③次は 〇〇 たいです（冬に行き、雪を見、友達と来、もっと長くい）
- 英 ①I've 〇〇.（been to New York twice, never seen snow, been there for work, never traveled alone）②The best part was 〇〇.（the food, the old town, walking at night, the people）③Next time I want to 〇〇.（go in winter, stay longer, see the snow, bring my family）
- 講清楚：去年秋天去了京都（英：芝加哥）／住了五天／最喜歡早上安靜的街道／下次想冬天去看雪
- 上場：最喜歡去過的哪裡、什麼時候 s、最好的是什麼 s、下次 s、反問（考 對方推薦的地方）；突 台灣哪個季節好、突 給你看照片

**239 兩邊不一樣**　剛認識的人問你來這裡有沒有嚇一跳。
- 日 ①台湾では、〇〇ます（朝ごはんを外で買い、バイクに乗り、夜遅くまで店が開いてい、冬も泳げ）②日本の ほうが 〇〇です（静か、寒い、高い、電車が多い）③〇〇のに、びっくりしました（電車が静かな、ゴミ箱が少ない、店が早く閉まる、水が無料な）
- 英 ①In Taiwan, we 〇〇.（buy breakfast outside, ride scooters, eat really late, don't tip）②It's 〇〇 here.（much bigger, more expensive, drier, quieter at night）③I was surprised that 〇〇.（people talk to strangers, the portions are so big, stores close so early, tax isn't included）
- 講清楚（日）電車裡很安靜，嚇一跳／路上垃圾桶很少，可是很乾淨／店比較早關／台灣的夜市開到半夜　（英）東西份量很大，嚇一跳／陌生人會跟你聊天／要另外給小費／台灣的夜市開到半夜
- 上場：有沒有嚇一跳、還有呢 s、台灣呢 s、反問（考 對方對台灣的印象或問題）、比較喜歡哪邊；突 夜市有什麼好吃、突 習慣了嗎
- 地雷：講差別不要講成誰比較差（用 違います、びっくりしました，不用 変です；英文用 different，不用 weird）

**240 節日**　鄰居／民宿主人，問台灣過什麼節。
- 日 ①〇〇は、〇〇日 です（中秋節…月を見る、お正月…家族が集まる、端午節…船の試合をする）②〇〇に 〇〇ます（秋、一月か二月、夜；肉を焼き、赤い袋をもらい、みんなで食べ）③日本では、〇〇に 何を しますか（お正月、クリスマス、夏休み、誕生日）
- 英 ①It's a day when 〇〇.（families get together, we look at the moon, kids get money）②We 〇〇 together.（eat, barbecue, watch the moon, clean the house）③What do you do 〇〇?（for New Year's, on Halloween, for your birthday, at Christmas）
- 講清楚：介紹中秋節。在秋天，九月或十月／是大家一起看月亮的日子／台灣人會在外面烤肉／還會吃一種圓圓的餅，叫月餅
- 上場：最喜歡哪個節、什麼時候 s、做什麼 s、吃什麼 s、反問（考 對方的節日怎麼過）；突 可以邀我去嗎、突 為什麼要烤肉（可以說「我也不太清楚，大家都這樣」）

**241 流行語、方言**　年輕店員／同輩朋友。用詞要是現在（2026）還在用的，**寫之前上網查一次**，過時的不要。
- 日 ①〇〇って、どういう 時に 使います か（「なるほど」「やばい」「推し」「それな」「めっちゃ」）②〇〇は 失礼です か・〇〇に 使っても いいです か（先生、友達、お店の人、会社で）③台湾では、〇〇と 言います（「食べた？」、「加油」、「讚」）
- 英 ①What does "〇〇" mean?（"my bad", "no worries", "I'm down", "for real", "hang out"）②Is it okay to say that 〇〇?（at work, to my boss, to a stranger, in a text）③In Taiwan, we say "〇〇".（"Have you eaten?", "Add oil!"）
- 講清楚：教對方一句台灣的招呼語。台灣人會問「吃飽了沒」／不是真的在問有沒有吃／就跟你好差不多／年紀大的人比較常說
- 上場：聽到一個不懂的詞（考 意思，三個詞）、什麼時候用、跟長輩能不能用、教對方一句 s、那是什麼意思 s；突 對方學你講，問發音對不對、突 對方用錯地方

**242 天氣、新聞隨口聊**　早上，飯店早餐隔壁桌／公寓電梯裡的鄰居。
- 日 ①〇〇そうです よ（明日雪が降る、台風が来る、電車が止まる、来月高くなる；聽說的，用普通形）②〇〇と いいです ね（早く晴れる、間に合う、週末は降らない、電車が動く）③〇〇かもしれません（遅れる、もっと寒くなる、店が閉まる、傘が要る）
- 英 ①I heard 〇〇.（it's going to snow tomorrow, there's a storm coming, prices are going up）②I hope 〇〇.（it clears up, my flight's okay, it's not too bad, you stay dry）③It might 〇〇.（snow tonight, be late, get worse, stop by noon）
- 講清楚：看到新聞說明天有颱風（英：暴風雪）／下午開始雨（雪）會變大／電車（飛機）可能會停／所以想今天先去買水和麵包
- 上場：聽說明天的天氣、什麼時候開始 s、車還開嗎 s、你要怎麼辦 s、反問（考 對方的計畫）；突 對方今天要搭飛機、突 你們那裡也有嗎（颱風／雪）

## 約人

**243 約、答應、婉拒**　語言交換認識的朋友。
- 日 ①〇〇ません か（今度ご飯を食べ、映画を見に行き、一緒に歌い、うちに来）②〇〇たいんです が、〇〇（行き…その日は仕事です、会い…今週は忙しくて、食べ…お金がなくて）③〇〇なら 大丈夫です（日曜日、来週、夕方から、一時間ぐらい）
- 英 ①Do you want to 〇〇?（grab dinner sometime, see a movie, go singing, come over）②I'd love to, but 〇〇.（I have to work, I already have plans, I'm not feeling well, I'm broke this week）③I'm free 〇〇.（on Sunday, next week, after six, for an hour）
- 講清楚：對方約星期六看電影。很想去，可是星期六不行／那天要幫朋友搬家／星期天下午有空／可以改星期天嗎
- 上場：邀約（W 可以／不行）、為什麼不行 s、哪天可以 s、考 對方提的時間地點、確認；突 可以帶朋友來嗎、突 臨時想改吃飯
- 地雷（日）：「ちょっと…」就是拒絕；「また今度」常常是客氣話

**244 改時間、會遲到**　打電話給約好的朋友。
- 日 ①〇〇 遅れます（十分ぐらい、少し、三十分、一時間）②〇〇ので（電車が止まっている、道が混んでいる、仕事が終わらない、道に迷った）③〇〇ても いいです か（時間を変え、七時にし、場所を変え、先に行ってもらっ）
- 英 ①I'm running 〇〇 late.（a little, ten minutes, about an hour）②I'm stuck 〇〇.（in traffic, at work, on the train, in a meeting）③Can we 〇〇?（push it to seven, meet somewhere else, do it tomorrow, make it eight）
- 講清楚：會晚到二十分鐘／因為電車停了（英：路上塞車）／現在還在新宿（英：高速公路上）／先進去點菜沒關係
- 上場：現在在哪 s、會晚多久 s、為什麼 s、考 對方怎麼辦（在裡面等／去旁邊咖啡店／改時間）、道歉和道謝；突 手機快沒電、突 餐廳說超過十五分鐘就取消

**245 請人轉告**　打去公司找人，接電話的是他同事。
- 日 ①〇〇と 伝えて もらえます か（少し遅れます、明日は休みます、また電話します、ありがとうございました）②〇〇は 何時頃 〇〇ます か（田中さん…戻り、店長…来、会議…終わり）③〇〇に 電話して ほしいんです が・〇〇て ほしいんです が（あとで電話し、メールを見、写真を送っ）
- 英 ①Could you tell her 〇〇?（I called, I'll be late, the meeting's at three, thank you）②When will she 〇〇?（be back, be free, get this, finish）③Could you ask her to 〇〇?（call me back, check her email, bring the photos）
- 講清楚：請同事轉告。明天的見面改到三點／地方跟之前一樣／照片我會帶去／有問題的話請她打給我
- 上場：找誰、考 不在，什麼時候回來、要不要留言、內容（s 兩回合）、電話號碼；突 對方請你再講慢一點、突 剛好回來了，換她聽
- 地雷（日）：跟外面的人講自己公司的同事不加「さん」，所以對方可能會說「田中は席を外しております」

---

# 第二段：301～345 大綱

句子可以長一點，要用到講理由、順序、比較、假設：ので・から・のに・たら・ても・けど；because, so, but, if, even though, instead。「講清楚」4～5 點，要有頭有尾：怎麼開始、中間怎樣、所以呢。

## 聽不懂怎麼辦

**301 對方講太長**　租屋處的管理員一口氣講完規定。
- 日 ①つまり、〇〇という ことです ね（ゴミは朝出す、鍵は返す、十時からは静かにする）②〇〇までは 分かったんです が、〇〇（ゴミの日、そのあと；もう一度お願いします）③〇〇の ところを、もう一度 説明して もらえます か
- 英 ①So basically, 〇〇.（I take the trash out in the morning）②I got the part about 〇〇, but 〇〇.（the keys…not the trash）③Could you go over 〇〇 again?（the trash part, the last bit, the rules for guests）
- 講清楚：重複規定。垃圾星期二、五早上丟／瓶罐要分開／晚上十點以後安靜／鑰匙最後放信箱／其他不清楚的再傳訊息問
- 上場：對方講三大段，每段他抓重點確認；考 客人能不能過夜；突 洗衣機在哪、突 對方以為你聽懂了要走

**302 誤會了**　訊息寫太短，朋友以為你生氣。
- 日 ①そういう 意味 じゃなくて、〇〇 ②〇〇と 言いたかったんです ③〇〇つもりは なかったんです（怒らせる、断る、急がせる）
- 英 ①That's not what I meant. I meant 〇〇. ②What I was trying to say is 〇〇. ③I didn't mean to 〇〇.（sound rude, say no, upset you）
- 講清楚：不是不想去旅行／那個週末剛好家裡有事／訊息回得太短，看起來很冷淡／其實很期待／下個月一起去好嗎
- 上場：對方問是不是不想去、為什麼 s、訊息 s、和好、改時間（考）；突 對方說他也有不對、突 還有別的朋友也誤會

**303 插話、換話題、結束**　朋友家聚會，主人很會聊。
- 日 ①お話し中 すみません、〇〇 ②そういえば、〇〇 ③そろそろ 〇〇ないと（帰ら、行か、寝）
- 英 ①Sorry to interrupt, but 〇〇. ②Speaking of 〇〇, 〇〇. ③I should probably 〇〇.（get going, head home, let you go）
- 講清楚：跟主人道別。今天很開心／菜都很好吃，尤其是那個湯／可是末班車快到了／要先走了／下次換我請大家來
- 上場：插話問一件事、換話題、說要走、主人留你（再喝一杯）、考 下次什麼時候；突 要你帶菜回去、突 外面下雨

## 認識人

**304 怎麼走到這行**　工作場合認識的人。
- 日 ①もともと 〇〇て いました ②〇〇が きっかけで、〇〇 ③だんだん 〇〇ように なりました
- 英 ①I used to 〇〇. ②I got into it because 〇〇. ③Eventually, 〇〇.
- 講清楚：以前在餐廳工作／晚上自己看影片學剪輯／幫朋友剪了第一支影片／後來別人也來找我／現在這變成我的工作
- 上場：以前做什麼 s、怎麼開始 s、什麼時候變成工作 s、最難的是什麼、反問（考）；突 有沒有後悔、突 給想入行的人一句話

**305 將來想做什麼**　語言學校的老師面談。
- 日 ①〇〇たら、〇〇たいと 思っています ②〇〇ために、〇〇て います ③もし 〇〇なかったら、〇〇
- 英 ①I'm hoping to 〇〇 when 〇〇. ②I'm saving up so I can 〇〇. ③If that doesn't work out, 〇〇.
- 講清楚：兩年後想在這裡住一年／為了這個每個月存錢／先把語言學好／最擔心的是找房子／不行的話先住三個月試試看
- 上場：想做什麼、現在準備什麼 s、擔心什麼 s、不行怎麼辦 s、考 老師的建議；突 家人怎麼說、突 想做什麼工作

**306 介紹朋友認識**　聚會上把一個朋友介紹給另一個人。
- 日 ①こちらは 〇〇で、〇〇 ②〇〇さんも 〇〇ので、話が 合うと 思います ③〇〇で 知り合いました
- 英 ①This is my friend 〇〇. She 〇〇. ②You two both 〇〇, so 〇〇. ③We met 〇〇.
- 講清楚：我大學的朋友／做設計的／上個月剛搬來這裡／很喜歡爬山／你也愛爬山，應該聊得來
- 上場：怎麼認識的 s、做什麼的 s、共同點 s、對方問問題、考 對方約什麼；突 你先離開一下讓他們聊、突 對方忘記名字

**307 家人、煩惱**　熟一點的朋友，晚上散步。
- 日 ①〇〇て、困っています ②どう すれば いいか 〇〇 ③〇〇の 気持ちも 分かるんです けど、〇〇
- 英 ①I'm having a hard time 〇〇. ②I don't know how to 〇〇. ③I get why 〇〇, but 〇〇.
- 講清楚：爸媽希望我回老家工作／可是我想繼續現在的工作／每次講電話都會吵起來／我懂他們會擔心／不知道該怎麼說
- 上場：怎麼了、為什麼不想回去 s、講過了嗎 s、考 對方的建議、道謝；突 對方也有一樣的經驗、突 對方講錯話先道歉

## 吃喝

**308 說清楚不能吃什麼**　打電話跟餐廳先講，兩天後要去。
- 日 ①〇〇は だめなんです が、〇〇は 大丈夫です ②〇〇を 使わない 料理に して もらう ことは できます か ③〇〇だけ、別に して もらえます か
- 英 ①I can't have 〇〇, but 〇〇 is fine. ②Would it be possible to 〇〇? ③Could you put 〇〇 on the side?
- 講清楚：後天晚上有訂位／有一個人不吃牛肉／高湯裡有也不行／雞肉和魚沒問題／其他人什麼都可以吃
- 上場：訂位資訊、不能吃什麼 s、高湯呢 s、其他人 s、考 店家怎麼調整、確認；突 要加錢、突 甜點有沒有問題

**309 教人做一道菜**　朋友想學番茄炒蛋。
- 日 ①まず 〇〇て、それから 〇〇ます ②〇〇まで、〇〇て ください（柔らかくなる、色が変わる）③〇〇すぎると、〇〇に なります
- 英 ①First, 〇〇. Then 〇〇. ②Cook it until 〇〇. ③If you 〇〇 too much, 〇〇.
- 講清楚：番茄切大塊，蛋打散加一點鹽／先炒蛋，拿起來放旁邊／再炒番茄，加一點糖／番茄變軟了再把蛋放回去／最後撒蔥
- 上場：要準備什麼、先做什麼 s、糖要多少、什麼時候好 s、考 對方家裡少一樣東西怎麼辦；突 焦掉了、突 可以不加糖嗎

**310 比較兩家店**　跟朋友決定晚上吃哪家。
- 日 ①〇〇は 〇〇けど、〇〇 ②〇〇ほど 〇〇ない ③〇〇から、〇〇に しません か
- 英 ①〇〇 is 〇〇, but 〇〇. ②It's not as 〇〇 as 〇〇. ③Let's go with 〇〇, since 〇〇.
- 講清楚：車站前那家便宜，可是要排很久／另一家貴一點，可是可以訂位／味道兩家都很好／今天很冷，不想在外面等／所以去可以訂位的那家吧
- 上場：兩家怎麼樣 s（兩回合）、對方有不同意見、決定、考 對方打電話問到的；突 有人想吃別的、突 客滿了

## 買東西

**311 退換貨**　服飾店，隔天拿回來。
- 日 ①昨日 ここで 買ったんです が、〇〇 ②〇〇て もらう ことは できます か（交換し、返金し）③まだ 〇〇て いません（着、使っ、タグを取っ）
- 英 ①I bought this 〇〇, but 〇〇. ②Could I 〇〇?（exchange it, get a refund, return it）③I haven't 〇〇.（worn it, used it, taken the tag off）
- 講清楚：昨天在這裡買的／回到飯店試穿，拉鍊壞了／吊牌還在，沒有穿出去過／收據也帶來了／想換一件新的
- 上場：怎麼了、哪裡壞 s、有沒有收據 s、換還是退 s、考 店家怎麼處理、付款卡；突 同款沒貨、突 要店長同意

**312 問細節再決定**　電器行買耳機（行李箱也可以）。
- 日 ①〇〇と 〇〇は、何が 違います か ②〇〇時でも 〇〇ます か ③〇〇に よります（値段、使い方）
- 英 ①What's the difference between 〇〇 and 〇〇? ②Does it still work if 〇〇? ③It depends on 〇〇.
- 講清楚：平常搭車的時候用／現在的聽兩個小時就沒電／耳朵小，常常會掉／預算一萬日圓（一百美元）左右／要能用在現在的手機上
- 上場：什麼時候用 s、現在的哪裡不好 s、預算 s、考 兩款的差別、保固、決定；突 特價到今天、突 要不要試戴

**313 殺價**　日：跳蚤市場／家電行；英：二手市集。日本一般商店不殺價（放地雷）。
- 日 ①二つ 買うので、〇〇 ②もう少し 〇〇なりません か ③〇〇なら、買います
- 英 ①If I take two, 〇〇? ②Could you do 〇〇? ③I'll take it for 〇〇.
- 講清楚：很喜歡這個杯子／可是這裡有一點缺角／想兩個一起買／兩個算兩千日圓可以嗎／可以的話現在就付現金
- 上場：喜歡哪個、開價、理由 s、兩個一起 s、考 老闆的條件、成交；突 別人也在看、突 沒零錢

**314 客訴**　飯店／網購客服電話。要講清楚，可是不要罵人。
- 日 ①〇〇はずなんです が、〇〇 ②前にも 〇〇ました が、まだ 〇〇 ③〇〇て いただけると 助かります
- 英 ①It was supposed to 〇〇, but 〇〇. ②I've already 〇〇, but 〇〇. ③I'd appreciate it if you could 〇〇.
- 講清楚：上星期在網路上買了鞋子／收到的尺寸不對／已經寄過兩次信，沒有人回／星期五就要用了／希望明天以前寄對的來
- 上場：怎麼了、訂單、錯在哪 s、聯絡過嗎 s、什麼時候要 s、考 處理方式；突 先等一下幫你轉接、突 送折價券補償

**315 辦門號、網路**　電信門市／機場 SIM 卡櫃台。
- 日 ①〇〇だけ 使いたいんです が（二週間、ネット、この国）②〇〇たら、〇〇 どうなります か（使いすぎ、期限が切れ）③〇〇で 使えます か（この電話、地方でも、台湾でも）
- 英 ①I just need 〇〇.（data, it for two weeks）②What happens if 〇〇?（I go over, it runs out）③Will it work 〇〇?（on this phone, outside the city）
- 講清楚：待兩個星期／主要用地圖和看影片／不太會打電話／手機可以用 eSIM／會去鄉下，希望那邊也收得到
- 上場：待多久 s、用什麼 s、打不打電話 s、考 兩種方案、設定、付錢；突 要看護照、突 連不上網

## 移動

**316 哪種票划算**　車站窗口。
- 日 ①〇〇だけ なら、〇〇ほうが 安いです か ②〇〇回 乗ると、元が 取れます か ③〇〇は 使えます か（特急、バス、地下鉄）
- 英 ①Is it cheaper to 〇〇 or 〇〇? ②If I only 〇〇, is it worth it? ③Does the pass cover 〇〇?
- 講清楚：在這裡待三天／明天要去兩個比較遠的地方／後天只在市區走走／兩個人一起／想知道買周遊券划不划算
- 上場：待幾天 s、去哪 s、幾個人 s、考 站員算給你聽、決定、從哪天開始用；突 有學生票嗎、突 特急要另外買

**317 班機取消**　機場櫃台。
- 日 ①〇〇便が 欠航に なったんです が、〇〇 ②〇〇までに 着かないと いけないんです ③〇〇でも かまいません（乗り換え、違う空港、別々の席）
- 英 ①My flight 〇〇 got canceled. 〇〇? ②I have to be 〇〇 by 〇〇. ③I don't mind 〇〇.（a layover, a different airport, sitting apart）
- 講清楚：今天下午飛台北的班機取消了／明天晚上以前一定要到／轉機也沒關係／我們兩個人，希望同一班／今天沒走的話，飯店怎麼辦
- 上場：哪一班、什麼時候要到 s、可不可以轉機 s、幾個人 s、考 改成哪一班、飯店和餐券；突 行李已經托運、突 只剩一個位子

**318 跟司機說位置**　電話裡，叫的車找不到你。
- 日 ①〇〇の 向かい側に います ②〇〇を 過ぎて、〇〇の 手前です ③〇〇が 見えます か
- 英 ①I'm across from 〇〇. ②Go past 〇〇, and 〇〇. ③Can you see 〇〇?
- 講清楚：在車站南口出來的地方／對面有一間銀行／旁邊有一個大的紅色招牌／我穿黃色外套，有兩個行李箱／那裡不能停車的話，我走到轉角
- 上場：在哪個出口 s、看得到什麼 s、穿什麼 s、考 司機在哪、約定地點；突 單行道開不進去、突 上錯車（確認車牌）

**319 租車出問題**　打電話給租車公司。
- 日 ①〇〇て、動きません ②〇〇の 近くに 止めて います ③〇〇 かかります か・誰が 払います か（修理代）
- 英 ①The car 〇〇.（won't start, has a flat, is making a weird noise）②I'm pulled over 〇〇. ③Who pays for 〇〇? / Is 〇〇 covered?
- 講清楚：昨天在你們機場店租的車／輪胎破了／停在超市的停車場，很安全／沒有人受傷／下午五點要還車，會來不及
- 上場：怎麼了、在哪 s、有沒有人受傷 s、什麼時候還 s、考 怎麼處理、多久到；突 有沒有備胎、突 要拍照傳過去
- 事實：台灣駕照在日本要附日文譯本，不是國際駕照（警察廳規定；JAF、台灣日本關係協會）

## 住宿

**320 訂的跟現場不一樣**　飯店櫃台。
- 日 ①〇〇で 予約した はずなんです が ②写真では 〇〇のに、〇〇 ③〇〇か、〇〇か、どちらかに して ほしいです
- 英 ①I booked 〇〇, but 〇〇. ②In the photos, 〇〇, but 〇〇. ③Either 〇〇 or 〇〇 would be fine.
- 講清楚：訂的是兩張床的禁菸房／現在的房間只有一張床，還有菸味／這是確認信，上面寫兩張床／今天很累，希望可以馬上換／沒有的話，希望退差額
- 上場：怎麼了、訂的是什麼 s、確認信 s、想怎麼處理 s、考 飯店的辦法、決定；突 只剩吸菸的兩張床、突 升等但是要等一小時

**321 請飯店安排**　朋友生日，想給他驚喜。
- 日 ①〇〇に、〇〇て おいて もらえます か ②〇〇には 内緒に して ください ③〇〇時に なったら、〇〇
- 英 ①Could you have 〇〇 ready 〇〇? ②Please don't 〇〇. It's a surprise. ③When 〇〇, could you 〇〇?
- 講清楚：明天是朋友生日／我們晚上八點左右會回來／想請你們先把蛋糕放在房間／蛋糕我下午會拿過來／請不要跟他說
- 上場：什麼事、幾點 s、蛋糕怎麼來 s、考 飯店能做到什麼、寫卡片、費用；突 朋友剛好走過來、突 他對什麼過敏

**322 民宿規矩**　民宿主人帶你看房子。
- 日 ①〇〇ても かまいません か ②〇〇時は、〇〇て おきます（出る、使ったあと）③〇〇は 自由に 使って いいんです か
- 英 ①Do you mind if I 〇〇? ②Before I 〇〇, I'll 〇〇. ③Can I just help myself to 〇〇?
- 講清楚：回主人的話，說明自己的作息。晚上大概十一點回來／會很小聲，不吵到人／早上七點想用廚房／會把用過的東西洗乾淨／星期天早上六點就要走，鑰匙放哪裡好
- 上場：幾點回來 s、廚房 s、洗衣服、退房 s、考 規矩（浴室時間／垃圾／鞋子）；突 有貓會跑進房間、突 其他客人在睡

## 身體

**323 症狀怎麼變**　回診，跟醫生講這三天。
- 日 ①最初は 〇〇だけ でした が、〇〇 ②〇〇ても、〇〇ません（薬を飲ん、寝；よくなり、下がり）③〇〇たり、〇〇たり します（熱が上がっ・下がっ）
- 英 ①At first 〇〇, but then 〇〇. ②Even after 〇〇, 〇〇. ③It comes and goes. / It gets 〇〇 at night.
- 講清楚：一開始只有喉嚨痛／第二天開始發燒，咳嗽／吃了藥，燒有退一點／可是晚上又燒起來／咳到睡不好
- 上場：這幾天怎樣、什麼時候開始燒 s、藥有沒有效 s、晚上呢 s、考 醫生接下來怎麼做、能不能旅行；突 身邊有人生病嗎、突 要做檢查

**324 受傷經過**　急診，護理師先問。
- 日 ①〇〇て いたら、〇〇ました（走っ、降り；転び、滑り、ぶつかり）②〇〇を 〇〇ました（足首をひねり、頭を打ち、手を切り）③〇〇は できます が、〇〇は できません（歩く、曲げる、力を入れる）
- 英 ①I was 〇〇 when 〇〇. ②I 〇〇 my 〇〇.（twisted my ankle, hit my head, cut my hand）③I can 〇〇, but I can't 〇〇.
- 講清楚：下樓梯的時候在看手機／沒踩好，摔下去了／左腳腳踝扭到／可以動，可是一踩就痛／頭沒有撞到
- 上場：怎麼受傷 s、哪裡 s、能不能走 s、頭 s、考 接下來（照 X 光／冰敷等一下／要等多久）；突 有沒有懷孕或吃藥（問藥就好）、突 要不要輪椅

**325 陪朋友看病**　朋友講不出來，你幫他說。@npc 醫生。
- 日 ①〇〇と 言っています（痛い、昨日から食べていない）②〇〇さんは 〇〇んです（薬のアレルギーがある、日本語が話せない）③〇〇か 聞いて みます
- 英 ①She says 〇〇. ②She 〇〇, so 〇〇. ③Let me ask her. / She wants to know if 〇〇.
- 講清楚：朋友不會講這裡的話，我幫他說／從昨天晚上一直吐／今天什麼都沒吃，只喝水／昨天中午吃了生蠔／他想知道明天能不能搭飛機
- 上場：怎麼了、吃了什麼 s、吃得下嗎 s、問朋友再回答（過敏）、考 醫生交代、轉達朋友的問題 s；突 要簽名、突 朋友說他很冷

## 出事了

**326 報案講經過**　警察局做紀錄。
- 日 ①〇〇た ところ、〇〇 → 改用好講的 〇〇た時、〇〇 ②気が ついたら、〇〇 ③〇〇かどうかは、分かりません
- 英 ①I was 〇〇 when I noticed 〇〇. ②By the time 〇〇, 〇〇. ③I'm not sure if 〇〇.
- 講清楚：昨天晚上八點左右，在車站前的餐廳／外套掛在椅子上，手機放在口袋／要付錢的時候，手機不見了／隔壁桌的兩個人剛走／不確定是不是他們拿的
- 上場：什麼時候在哪 s、東西放哪 s、什麼時候發現 s、有沒有看到誰 s、考 報案單怎麼用、多久有消息；突 能不能用定位找、突 請你確認內容再簽名

**327 災害時問情況**　避難所／機場，跟工作人員和旁邊的人。
- 日 ①〇〇か 分かります か（いつ電車が動く、どこで水がもらえる）②〇〇が 必要な 人が います ③〇〇ましょうか（持ち、手伝い、通訳し）
- 英 ①Do you know 〇〇?（when the trains will be running, where we can get water）②There's someone who 〇〇. ③Do you want me to 〇〇?
- 講清楚：我們四個人，住車站旁的飯店／飯店停電，不能回去／有一個人腳受傷，走不動／需要毯子和水／手機快沒電了，有地方可以充電嗎
- 上場：幾個人 s、有沒有人受傷 s、需要什麼 s、考 最新消息、幫旁邊的老人家；突 廣播、突 有人找家人

**328 弄壞別人東西**　民宿／朋友家，不小心打破。
- 日 ①〇〇て しまって、本当に すみません ②弁償させて ください／〇〇させて ください（払わ、片付け）③わざと じゃない → 改用 不注意 でした
- 英 ①I'm so sorry, I 〇〇.（broke, spilled, knocked over）②Let me 〇〇.（pay for it, clean it up, replace it）③I should've 〇〇.（been more careful, told you sooner）
- 講清楚：真的很對不起，把杯子打破了／拿書的時候手碰到／碎片已經掃好了／沒有人受傷／請讓我賠，一個多少錢
- 上場：先開口道歉、怎麼打破的 s、有沒有受傷 s、賠償 s、考 對方的反應（沒關係／那是紀念品／買一樣的就好）；突 對方問還有沒有別的壞掉、突 地板濕了

**329 被警察問話**　路上。禮貌、講短、照實講。
- 日 ①〇〇に 泊まって います・〇〇へ 行く ところ です ②〇〇は ホテルに あります／今 持って います ③〇〇ても いいです か（電話し、荷物を開け）
- 英 ①I'm just 〇〇.（heading back to my hotel, waiting for a friend, visiting）②My 〇〇 is 〇〇.（passport is in my bag）③Is it okay if I 〇〇?（get my passport out, call someone）
- 講清楚：來觀光的，前天到／住在這附近的飯店／現在要走回飯店／護照在包包裡／可以拿出來嗎
- 上場：在這裡做什麼、住哪 s、什麼時候來的 s、證件 s、考 為什麼攔你（附近有案子／要你小心／走錯路）；突 看一下包包可以嗎、突 聽不懂請他慢慢講
- 地雷：英文要拿東西先說一聲再動手

## 聊天

**330 一件事從頭講完**　朋友問你昨天怎麼那麼晚回來。
- 日 ①最初に 〇〇て、次に 〇〇、最後に 〇〇 ②〇〇と 思ったら、〇〇 ③結局、〇〇
- 英 ①First 〇〇, and then 〇〇. ②Just when I thought 〇〇, 〇〇. ③In the end, 〇〇.
- 講清楚：下班後去看朋友唱歌／結束以後發現鑰匙不見了／走回去店裡找，沒有／結果就在外套口袋裡／到家已經一點了
- 上場：昨天去哪 s、發生什麼 s、找到了嗎 s、幾點到家 s、反問（考 對方也掉過東西）；突 怎麼不打給我、突 唱得怎麼樣

**331 好笑、丟臉的事**　聚會輪流講。
- 日 ①〇〇と 思って いたら、実は 〇〇でした ②恥ずかしくて、〇〇 ③みんなに 〇〇られました（笑わ、見ら）
- 英 ①I thought 〇〇, but it turned out 〇〇. ②I was so embarrassed, 〇〇. ③Everyone 〇〇.
- 講清楚：在餐廳看到朋友的背影／從後面拍他的肩膀，還大聲叫／回頭是不認識的人／我說對不起，趕快走掉／結果發現朋友就坐在旁邊，全部看到了
- 上場：發生什麼、你做了什麼 s、對方的反應 s、後來呢 s、反問（考 對方丟臉的事）；突 大家追問細節、突 換人講你接話

**332 電影動畫心得**　剛看完走出電影院。
- 日 ①〇〇より 〇〇（思った、前の；面白かったです、長かったです）②〇〇ところで、泣きそうに なりました ③〇〇のが、少し 残念でした（最後が短かった）
- 英 ①It was 〇〇 than I expected. ②The part where 〇〇 〇〇. ③I just wish 〇〇.
- 講清楚：比想像中好看／畫面很漂亮，音樂也好／弟弟離開家那一段，差點哭出來／可是最後有點太快／還是想再看一次
- 上場：覺得怎樣、最喜歡哪段 s、有沒有不滿意 s、幾分、反問（考 對方的看法不同）；突 對方睡著了、突 會推薦給誰

**333 為什麼喜歡這首歌**　一起聽歌。
- 日 ①〇〇を 聞くと、〇〇を 思い出します ②歌詞の 〇〇ところが 好きです ③〇〇時に、よく 聞きます
- 英 ①It reminds me of 〇〇. ②I love the way 〇〇. ③I listen to it when 〇〇.
- 講清楚：學生的時候，朋友放給我聽的／一開始聽不懂歌詞，只覺得旋律好聽／後來查了意思，更喜歡了／一個人搬到別的城市的時候每天聽／現在一聽就想起那個時候
- 上場：為什麼喜歡、什麼時候開始聽 s、歌詞在講什麼 s、什麼時候會聽 s、反問（考）；突 唱一段、突 對方說他不喜歡這種

**334 比較兩個國家**　更深一點聊：工作、生活。
- 日 ①〇〇に 比べると、〇〇 ②〇〇は いいんです が、〇〇は 大変です ③どちらが いいかは、〇〇に よります
- 英 ①Compared to 〇〇, 〇〇. ②The good thing about 〇〇 is 〇〇, but 〇〇. ③It depends on 〇〇.
- 講清楚：台灣的店開得比較晚，很方便／可是在那裡上班的人很辛苦／這裡晚上安靜，可以好好休息／不過半夜想買東西就麻煩／兩邊我都喜歡
- 上場：哪裡不一樣 s、你比較喜歡哪邊、工作 s、反問（考 對方想住哪）；突 房租、突 會不會想家

**335 同意、不同意**　一起決定事情／聊看法。
- 日 ①私も そう 思います。〇〇から ②そう です けど、〇〇じゃない です か ③〇〇は 分かります が、〇〇
- 英 ①I think so too. 〇〇. ②I see your point, but 〇〇. ③I'm not so sure 〇〇.
- 講清楚：對方說旅行不用先計畫。我懂他的意思，自由很好／可是熱門的地方訂不到／上次什麼都沒訂，走了一個小時才找到飯店／所以我覺得飯店先訂比較好／其他的可以到了再決定
- 上場：對方講看法、你同意或不同意（W）、理由 s、折衷 s、考 對方的結論；突 第三個人意見不同、突 對方有點不高興

**336 給建議**　朋友睡不好／想換工作。
- 日 ①〇〇たら どうです か ②〇〇ほうが いいと 思います けど、〇〇 ③無理に 〇〇なくても いいと 思います
- 英 ①Have you tried 〇〇? ②If I were you, I'd 〇〇. ③You don't have to 〇〇.
- 講清楚：朋友最近睡不好。我以前也有過／睡前把手機放遠一點／早上去走路，曬太陽／咖啡中午以後就不喝／還是不行的話，去看醫生比較好
- 上場：朋友說狀況（聽懂）、你的經驗 s、建議 s（兩回合）、朋友說試過了、考 朋友後來怎麼決定；突 「你覺得是我的問題嗎」、突 他想聊別的

**337 聊新聞**　咖啡店，桌上有報紙。不碰政治和災難細節，挑生活類（漲價、新車站、天氣、動物）。
- 日 ①〇〇という ニュースを 見ました ②〇〇らしいです よ ③〇〇て、〇〇と 思いました
- 英 ①Did you hear about 〇〇? ②Apparently, 〇〇. ③It made me think 〇〇.
- 講清楚：看到新聞說動物園有熊跑出來／好像跑進旁邊的學校／幸好是星期天，沒有人／三個小時後睡著了被抓到／我覺得牠可能只是想散步
- 上場：什麼新聞、在哪 s、有沒有人受傷 s、後來 s、反問（考 對方看到的新聞）；突 真的嗎，在哪看到的、突 台灣也有嗎

**338 學生時代**　同年紀的朋友聊以前。
- 日 ①〇〇頃、よく 〇〇ました ②〇〇て ばかり いました（寝、遊ん、ゲームをし）③〇〇て おけば よかったです
- 英 ①Back in 〇〇, I used to 〇〇. ②All I did was 〇〇. ③I wish I'd 〇〇.
- 講清楚：高中的時候很不愛念書／每天放學都跟朋友練樂團／上課常常睡著，被老師罵／可是那時候的朋友到現在還有聯絡／只後悔沒有好好學語言
- 上場：以前是怎樣的學生、社團 s、老師 s、現在還聯絡嗎 s、反問（考）；突 有沒有喜歡的人、突 看舊照片

**339 一起規劃旅行**　跟朋友看地圖。
- 日 ①〇〇日目は 〇〇て、〇〇ことに しましょう ②〇〇ば、〇〇も 行けます ③もし 雨だったら、〇〇
- 英 ①On day 〇〇, we could 〇〇. ②If we 〇〇, we can also 〇〇. ③In case it rains, 〇〇.
- 講清楚：第一天中午到，先去飯店放行李／下午在老街走一走／第二天早上早點起床去山上看日出／下雨的話，就改去博物館／最後一天留給你決定
- 上場：第一天 s、第二天 s、雨天 s、對方想加一個地方、考 車票或價錢、分工；突 對方膝蓋不好不能爬山、突 預算超過

**340 工作壓力**　下班後跟朋友喝一杯。
- 日 ①〇〇なければ ならなくて、〇〇 ②〇〇のに、〇〇（頑張っている、寝ていない）③〇〇と、気分が よく なります
- 英 ①I've had to 〇〇, so 〇〇. ②No matter 〇〇, 〇〇. ③〇〇 helps.
- 講清楚：這個月有三個案子撞在一起／客人一直改，每天做到半夜／昨天終於全部交出去了／今天睡到中午，舒服多了／下個月想請三天假，去海邊
- 上場：最近怎麼了、為什麼那麼忙 s、現在好一點了嗎 s、怎麼放鬆 s、反問（考）；突 對方說那就別做了、突 對方約你一起去

## 工作

**341 問客戶要什麼**　線上討論，客戶想做一支短影片。
- 日 ①〇〇は 決まって います か（長さ、締め切り、見せたい人）②〇〇ような 感じが いいです か（明るい、落ち着いた、この動画の）③〇〇を 送って いただけます か
- 英 ①Do you have 〇〇 in mind?（a length, a deadline, a style）②Are you going for 〇〇?（something fun, a calm look, this kind of feel）③Could you send me 〇〇?
- 講清楚：跟客戶確認整理好的需求。影片大概六十秒／給沒聽過這家店的人看／感覺要明亮、輕鬆／素材星期三以前給我／有喜歡的影片也請傳給我參考
- 上場：要做什麼、長度（考）、給誰看、感覺、素材什麼時候 s、確認重點 s；突 客戶說「你決定就好」、突 想加一段訪問

**342 價格、交期、修改次數**　同一個客戶，談條件。
- 日 ①〇〇で、〇〇円に なります ②〇〇は 〇回まで 無料です。そのあとは 〇〇 ③〇〇なら、〇〇までに できます
- 英 ①It'd be 〇〇 for 〇〇. ②〇〇 includes two rounds of changes. After that, 〇〇. ③I can have it done by 〇〇 if 〇〇.
- 講清楚：一支六十秒，三萬日圓（三百美元）／包含兩次修改／第三次開始一次五千日圓（五十美元）／收到素材以後，五天給第一版／確定的話，今天寄報價單
- 上場：多少錢 s、可以改幾次 s、多久 s、客戶殺價、考 客戶的決定；突 急件明天要、突 要不要收據發票
- 價錢是舉例，不要寫成行情

**343 線上會議斷線**　跟國外客戶開會。
- 日 ①音が 〇〇んです が（途切れる、聞こえない、二重に聞こえる）②一度 〇〇て、〇〇（切っ・入り直し、画面を共有し）③どこまで 〇〇た か（聞こえまし、話しまし）→ どこまで 聞こえました か
- 英 ①You're 〇〇.（breaking up, on mute, frozen）②Let me 〇〇.（call back in, turn my camera off, share my screen）③Where 〇〇?（did I lose you, were we）
- 講清楚：對不起，剛剛網路斷了／現在改用手機連／聽到你說要改片頭，後面就沒聲音了／請從那邊再講一次／萬一又斷掉，我會寫信給你
- 上場：聽得到嗎、斷在哪 s、對方重講（考 要改哪裡）、分享畫面、整理結論；突 你忘了開麥克風、突 對方那邊很吵

## 全部用上

**344 十分鐘的聊天**　飛機／長途車上，坐隔壁的人。沒有任務，照骨架從自我介紹聊到興趣、旅行、工作，再好好結束。
- 日 ①〇〇んです か？　実は 私も 〇〇（追問＋拉近）②〇〇と いえば、〇〇（接話題）③お話 できて、〇〇（結束）
- 英 ①Oh, you 〇〇? Me too! / So 〇〇? ②That reminds me, 〇〇. ③It was really nice 〇〇.
- 講清楚：一分鐘介紹自己。從台灣來，做影片的工作／這是第三次來／這次想去北邊看雪／喜歡唱歌和彈吉他／學這個語言三個月了，講慢一點就聽得懂
- 上場：主要回合 6 個，他問三次、對方問三次（考 兩回合）；突 飲料車來了、突 對方請你推薦台灣的東西、突 對方想睡了

**345 三個突發狀況**　回程那天：行李箱壞了、車誤點、打電話到機場改報到。
- 日 骨架各取一個：〇〇て しまいました（出事）、〇〇て もらえます か（請人幫）、〇〇に 間に 合いますか（趕時間）
- 英 ①My 〇〇 just 〇〇.（broke, got canceled）②Is there any way 〇〇? ③Will I still make 〇〇?
- 講清楚：今天三點的飛機要回台灣／行李箱的輪子壞了，拖不動／電車又停了／現在在離機場三站的地方／請問最晚幾點要到
- 上場：同一個人（機場櫃台電話）問狀況，三件事一件一件處理（考 兩回合：最晚幾點、有什麼辦法）；突 手機快沒電、突 旁邊有人說可以一起搭計程車

---

## 交件前（進階多看這幾件）
- 「講清楚」全部接起來念一遍，像不像一個人真的在講？倒過來講、只講一點，對方的追問接得上嗎？
- 上場的 `s` 回合：把「講清楚」全部先講完，會不會有該問的被跳過、或沒講卻被跳過？
- 同一組的場合對方不要都是同一種人：年紀、口氣、男女、口音輪著換。
