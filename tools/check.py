# 四個 AI 各自檢查每一句（haiku、sonnet、opus、gpt）。結果照句子存，改過的句子才會重問。
#   python tools/check.py run  [ja|en] [關…]     問還沒問過的
#   python tools/check.py show [ja|en] [關…]     列出有人說 bad 的，和學習者的句子有三個以上說 note 的
#   python tools/check.py run|show more          關卡以外的：身邊的東西、聽數字、對方沒聽懂時的反應
#   python tools/check.py run|show zero [ja|en] [課…]   「從零開始」的課（外語、中文、說明都看）
#   python tools/check.py run|show man [ja|en] [課…]    「怎麼講才禮貌」的課
#   python tools/check.py run|show gram [ja|en] [課…]   文法課（規則、變化、故意放的錯句都看）
#   python tools/check.py run|show story [ja|en] [話…]  讀故事、讀文章（1～12 故事、13～24 文章；課文、點字跳出來的中文、題目、小提示都看）
#   python tools/check.py run|show show [ja|en] [集…]   聽短劇（台詞、講快會變成怎樣、選項、點字、題目都看）
#   python tools/check.py run|show boss [ja|en]       對主管、客戶換一句（content/<語言>/_boss.txt）
#   python tools/check.py run new                 只問剛改過的句子，不分關卡一次問完（改很多關、每關只改一兩句的時候用，省很多次）
#   python tools/check.py gate                   上線前的關卡：每一句都要四個問完；兩個以上說 bad 的一定要改，只有一個說 bad 的看過、沒問題就用 pass 放行
#   python tools/check.py pass 理由 句子裡的字…   只有一個說 bad、看過覺得沒問題的，記下理由放行（tools/passed.json），之後不再擋
import concurrent.futures as cf, hashlib, json, os, re, subprocess, sys, threading, time
import course as C

W = 'C:/tmp/kaikou/check/'
ASK = 'C:/tmp/lang_method/test/ask.py'
MODELS = (os.environ.get('KK_MODELS') or 'haiku sonnet opus gpt').split()      # KK_MODELS=gpt：這次只問這一個
DB = os.path.join(C.ROOT, 'tools', 'checked.json')          # 句子 → {模型: [判定, 理由, 建議]}，進 git，之後查得到誰說了什麼
OKS = os.path.join(C.ROOT, 'tools', 'passed.json')         # 只有一個 AI 說錯、人看過沒問題的：句子 → 理由。句子一改就不算了
lock = threading.Lock()

HEAD = {
    'ja': '''你是嚴格的日文母語老師，在日本生活過，知道現場的人真的怎麼講。
下面是一關會話教材。學習者是零基礎的台灣人，會照著括號裡寫「學習者」的句子直接講給日本人聽；寫「對方」的是日本人會對他講的話。方括號裡是讀音。
逐句檢查：
1. 文法、用字有沒有錯，讀音有沒有標錯。
2. 現在的日本人在這個場合真的會不會這樣講。太書面、過時、粗魯、翻譯腔、店員不會這樣說，都算有問題。
3. 等號後面的中文，意思對不對。
看的時候注意：
- 開頭寫「提醒」的，等號後面是給學習者看的說明，不是翻譯。檢查外語句子能不能用、說明講的事情對不對。
- 開頭寫「學習者沒聽懂…換短一點、簡單一點再問一次」的，是店員故意對外國人講的簡單短句。自然、不失禮就是 ok，不用跟原句一樣客氣、一樣完整。
- 中文是給台灣人看的口語意思，不用逐字對，意思一樣就是 ok；會讓人誤會才算 bad。
''',
    'en': '''你是嚴格的英文母語老師，在美國和英國生活過，知道現場的人真的怎麼講。
下面是一關會話教材。學習者是零基礎的台灣人，會照著括號裡寫「學習者」的句子直接講給外國人聽；寫「對方」的是外國人會對他講的話。
逐句檢查：
1. 文法、用字有沒有錯。
2. 現在的人在這個場合真的會不會這樣講。太書面、過時、粗魯、翻譯腔、店員不會這樣說，都算有問題。
3. 等號後面的中文，意思對不對。
看的時候注意：
- 開頭寫「提醒」的，等號後面是給學習者看的說明，不是翻譯。檢查外語句子能不能用、說明講的事情對不對。
- 開頭寫「學習者沒聽懂…換短一點、簡單一點再問一次」的，是店員故意對外國人講的簡單短句。自然、不失禮就是 ok，不用跟原句一樣客氣、一樣完整。
- 中文是給台灣人看的口語意思，不用逐字對，意思一樣就是 ok；會讓人誤會才算 bad。
''',
}
MORE = {
    'things': '''你是嚴格的日文母語老師，在日本生活過。
下面是「身邊的東西」：學習者是零基礎的台灣人，看到一樣東西，想知道現在的日本人日常怎麼叫它、會配什麼動詞。方括號裡是讀音，等號後面是給台灣人看的中文。
逐條檢查：
1. 讀音有沒有標錯。
2. 現在日本人日常是不是真的這樣叫這個東西；動詞搭配自不自然、會不會讓人聽不懂。
3. 中文意思對不對（台灣用語，意思一樣就好，會讓人誤會才算 bad）。
''',
    'nums-ja': '''你是嚴格的日文母語老師，在日本生活過。
下面是「聽數字」練習：店員、站務員會講的話，學習者聽完要打出聽到的數字。方括號裡是讀音。
逐句檢查：數字、時間、日期的讀音對不對（音便、よじ、くじ、はっぴゃく、ついたち 這類），現場的人會不會這樣講，等號後面的中文對不對。
''',
    'nums-en': '''你是嚴格的英文母語老師，在美國和英國生活過。
下面是「聽數字」練習：店員、櫃台、車站會講的話（已經寫成念出來的樣子），學習者聽完要打出聽到的數字。
逐句檢查：這個數字真的會這樣念嗎、這個場合會不會這樣講、等號後面的中文和數字對不對。
''',
}
ZERO = {
    'ja': '''你是嚴格的日文母語老師，在日本生活過，也教過很多完全不會日文的台灣人。
下面是一課給零基礎的人的教材，照順序教。學習者會照著講給日本人聽，所以每一句都要是現在的日本人真的會這樣講、聽了不會覺得奇怪或沒禮貌的。方括號裡是讀音，等號後面是中文。
逐條檢查：
1. 日文的文法、用字、讀音有沒有錯。
2. 學習者講的句子，外國初學者對店員、剛認識的人這樣講，自不自然、有沒有禮貌。句子故意很短，只要自然、對方聽得懂就是 ok，不用要求講得更完整、更客氣。
3. 對方講的話，現場的人真的會不會這樣講。
4. 中文意思對不對（台灣用語，意思一樣就好）。
5. 說明的內容有沒有講錯。說明故意講得很簡單，沒有講全沒關係；講了錯的、會讓人學錯，才算 bad。
''',
    'en': '''你是嚴格的英文母語老師，在美國生活過，也教過很多完全不會英文的台灣人。
下面是一課給零基礎的人的教材，照順序教。學習者會照著講給美國人聽，所以每一句都要是現在的美國人真的會這樣講、聽了不會覺得奇怪或沒禮貌的。等號後面是中文。
逐條檢查：
1. 英文的文法、用字有沒有錯。
2. 學習者講的句子，外國初學者對店員、剛認識的人這樣講，自不自然、有沒有禮貌。句子故意很短，只要自然、對方聽得懂就是 ok，不用要求講得更完整、更客氣。
3. 對方講的話，現場的人真的會不會這樣講。
4. 中文意思對不對（台灣用語，意思一樣就好）。
5. 說明的內容有沒有講錯。說明故意講得很簡單，沒有講全沒關係；講了錯的、會讓人學錯，才算 bad。
''',
}
MAN = '''
這幾課專門教「怎麼講才不會得罪人」。學習者最怕的是：講出去對方覺得被冒犯，自己卻不知道；也怕教材亂嚇人，把其實沒問題的話說成失禮。
- 標「不要這樣講的例子」的，是故意放的壞例子，不要因為它失禮就給 bad。要檢查的是：這句話外語寫得對不對；在這個情境，對方聽了是不是真的會有「」後面寫的那種感覺。寫得太誇張、其實大家都這樣講、或理由講錯了，才算 bad。
- 標「這樣講」的，是要學的那一句：在這個情境對這個人講，自不自然、會不會失禮。
- 說明裡講到「誰會覺得怎樣」「哪一國的人怎樣」，跟你知道的不一樣，就算 bad。
'''
GRAM = '''
這幾課是文法課。學習者已經上完 20 課最基礎的會話，每一課先把學過的句子排在一起、讓他自己看出一條規則，再練。他最怕的是規則記錯，之後一直錯下去。
- 標「看出來」的：【】是框起來要他看的地方。問句、答案講的規則對不對，這幾句是不是真的看得出來。
- 標「變一變」的：每一個從左邊變成右邊，對不對、讀音對不對。標「錯的」的是考試時故意放的錯誤選項，要真的是錯的；其實也對、也有人這樣寫，就算 bad。
- 標「故意放的錯句」的：這句外語本來就是錯的，課本拿它當反例，會跟學習者說「不要這樣講」。所以外語寫錯了是對的，給 ok。只有這三種情況才給 bad：這句其實沒有錯，母語者在這個情境平常也這樣講；「」裡寫的意思不對；「」後面寫的理由不對。
- 標「說明」的：規則故意講得很簡單，例外沒有全部講沒關係。講成「一定、都、不能」可是其實常常不是這樣，會讓人學錯，才算 bad。說明裡用羅馬拼音寫的是日文念法，也看有沒有寫錯。
'''
KIND = {100: 'zero', 400: 'man', 500: 'gram'}
GROUPS = {'more', 'boss', 'story', 'show', *KIND.values()}
STORY = {
    'ja': '''你是嚴格的日文母語編輯，在日本生活，編過給外國人看的分級讀物。
下面是寫給台灣初學者看的連載故事，一話一話照順序。主角小琳（リン）從台灣來，在日本鄉下車站的失物中心上班，故事是她用日文寫的。她會照著大聲念，也會把裡面的講法學起來用，所以每一句都要是日本人真的會這樣寫、這樣講的。
第 1～4 話句子故意很短，用「です・ます」；第 5～8 話長一點；第 9～12 話跟一般小說一樣，用普通形寫。
人物：大山先生是快退休的老站務員，話很少、講話直接，口頭禪是「ん。」。美紀（ミキ）是車站咖啡店的店員，跟小琳很熟，講話很隨便。其他人照年紀、身分講話。小琳對別人講話都要有禮貌。
故事的祕密：大山先生和另一站的川島先生十年沒講話，靠一把「忘在電車上」的紅傘互送將棋的棋步；紅傘每次都由大山先生自己用藍色的筆，在本子上寫假名「田中」領走。
''',
    'en': '''你是嚴格的英文母語編輯，在美國生活，編過給外國人看的分級讀物。
下面是寫給台灣初學者看的連載故事，一話一話照順序。主角小琳（Lin）從台灣搬到美國，手機號碼是別人用過的，一直有人打來找 Danny，故事是她用英文寫的。她會照著大聲念，也會把裡面的講法學起來用，所以每一句都要是美國人真的會這樣寫、這樣講的。
第 1～4 話句子故意很短，用現在式；第 5～8 話長一點，還是用現在式；第 9～12 話跟一般小說一樣，用過去式寫。
''',
}
ARTICLE = {
    'ja': '''你是嚴格的日文母語編輯，在日本生活，編過給外國人看的分級讀物，也很清楚公告、食譜、網友評論、飯店的信、新聞、藥盒說明、雜誌文章真的會怎麼寫。
下面是寫給台灣初學者看的短文，照生活裡真的會看到的樣子寫，讓他以後在日本看得懂。他會照著念，也會把裡面的講法學起來用，所以每一句都要是日本人在這種地方真的會這樣寫的。
第 1～4 篇很短（公告、食譜、評論、說明），第 5～8 篇長一點（信、新聞、部落格、藥的說明），第 9～12 篇是雜誌、報紙、訪問的寫法（用普通形）。新聞、店家、人物都是編的。
''',
    'en': '''你是嚴格的英文母語編輯，在美國生活，編過給外國人看的分級讀物，也很清楚公告、食譜、網友評論、旅館的信、新聞、藥盒說明、雜誌文章真的會怎麼寫。
下面是寫給台灣初學者看的短文，照生活裡真的會看到的樣子寫，讓他以後在美國看得懂。他會照著念，也會把裡面的講法學起來用，所以每一句都要是美國人在這種地方真的會這樣寫的。
第 1～4 篇很短（公告、食譜、評論、說明），第 5～8 篇長一點（信、新聞、部落格、藥的說明），第 9～12 篇是雜誌、報紙、訪問的寫法。新聞、店家、人物都是編的。
''',
}
ARTICLE_MORE = '''8. 標「標題」「第幾步」的，就是那張紙、那個畫面上真的會有的標題和步驟；公告、食譜、藥盒上不寫成完整的句子是正常的，不算錯。
9. 內容有沒有講錯：做菜的步驟、吃藥要注意的事、禮貌的講法、文化上的說明，照著做會出問題、會得罪人的，才算 bad。
'''
STORY_ASK = '''每一條的寫法：（第幾話第幾頁，旁白還是誰講的）外語 ＝ 中文　點字：外語→中文；外語→中文
「點字」是讀的人點那個字的時候跳出來的中文，只寫那個字、那一小塊在這一句裡是什麼意思。
逐條檢查：
1. 外語的文法、用字、讀音（方括號裡是讀音）、時態有沒有錯，前後兩句接不接得起來。
2. 母語者寫故事會不會這樣寫、這個人在這個時候會不會這樣講。句子故意很短、很簡單，只要自然就是 ok，不用要求寫得更漂亮、更豐富。
3. 整句的中文對不對（台灣用語，意思一樣就好）。
4. 點字的中文，放在這一句裡對不對。寫得比較籠統、多寫一個意思沒關係；會讓他以為這個字是別的意思，才算 bad。小字（は、を、a、the）寫的是很簡單的說明，沒有講全沒關係。
5. 標「題目」的：看了後面附的那一段故事，標「對」的那個是不是最合理，標「錯」的是不是真的錯（不能也說得通）。有的題目答案沒有直接寫出來，要從線索想一下：線索夠、一般人都會這樣想，就是 ok。
6. 標「小提示」的：說明有沒有講錯。說明故意講得很簡單，沒有講全沒關係；講了錯的、會讓人學錯、會得罪人，才算 bad。
7. 標「紙上的字」的是故事裡真的寫在紙上、招牌上的字；標「聲音效果」的是電話響、敲東西的聲音；標「他自己講」的，是讀完以後把故事講一遍用的句子。
'''
SHOW = {
    'ja': '''你是嚴格的日文母語老師，在日本生活，平常看很多日劇，也教台灣人聽懂日劇、綜藝裡「講得很快的日文」。
下面是寫給台灣初學者聽的短劇，一集一分多鐘，用平常講話的速度演，重點是「てる、ちゃった、とく、なきゃ、じゃん」這種講快就黏在一起的講法。
場景是日本鄉下車站的失物中心，同一批人，很熟：
- 小琳（リン）從台灣來，在這裡上班半年了。對美紀、雄太講普通形，對大山先生、站長、川島先生、客人用「です・ます」。
- 大山先生：64 歲的站務員，話很少、講話很直接，口頭禪是「ん。」。
- 美紀（ミキ）：33 歲，車站咖啡店的店員，跟小琳是好朋友，講話很隨便；對站長、大山先生熟，但還是用「です・ます」。
- 川島先生：另一站的老站務員，大山先生幾十年的老朋友，講話又大聲又粗。
- 雄太（ユウタ）：八歲的小孩。站長：很客氣的中年人，對誰都用「です・ます」。
''',
    'en': '''你是嚴格的英文母語老師，在美國長大，平常看很多美國影集，也教台灣人聽懂影集裡「講得很快的英文」。
下面是寫給台灣初學者聽的短劇，一集一分多鐘，用平常講話的速度演，重點是「gonna、whatcha、didja、shoulda、'im、outta」這種講快就黏在一起的講法。
場景是美國一個小鎮，同一批年輕朋友常在披薩店窗邊那一桌，很熟：
- 小琳（Lin）從台灣來，剛搬到美國半年，講話簡單、有禮貌。
- 喬（Jo）：27 歲，樂團的吉他手，很會嚷嚷。馬庫斯（Marcus）：30 歲，貝斯手，話非常少。丹尼（Danny）：26 歲，鼓手，在床墊店打工，要扮成國王招攬客人，很怕麻煩。
- 蘿絲（Rose）：丹尼的奶奶，80 歲，見到誰都問吃了沒。鮑伯（Bob）：披薩店老闆。貝爾先生（Mr. Bell）：圖書館員，講話很正式。Monday 是一隻很胖的貓。
''',
}
SHOW_ASK = '''每一條的寫法：（第幾集第幾頁，誰講的）外語 ＝ 中文　點字：外語→中文；外語→中文
「點字」是學的人點那個字的時候跳出來的中文，只寫那個字、那一小塊在這一句裡是什麼意思。
英文有的句子後面寫「聲音念成」，那是配音真的念的樣子；畫面上寫的還是正常的寫法。
逐條檢查：
1. 外語的文法、用字、讀音（方括號裡是讀音）有沒有錯，前後兩句接不接得起來。口語省略助詞、句子講一半是對的，不算錯。
2. 這個人在這個時候、對這個人，會不會這樣講。母語者演短劇會不會這樣演。句子故意很短，只要自然就是 ok，不用要求更精彩。
3. 整句的中文對不對（台灣用語，意思一樣就好；語氣詞翻得活一點沒關係）。
4. 點字的中文，放在這一句裡對不對。寫得比較籠統沒關係；會讓他以為這個字是別的意思，才算 bad。
5. 標「講快會變」的：左邊是講快的樣子，右邊是完整的講法，後面是說明。標「口語會換成這樣講」「對熟人這樣講」「廣播、店員會換成比較客氣的字」的，左邊是那種講法，右邊是一般（或客氣）的講法，本來就不是同一個字講快。標「新聞每天都講的話」的，是整句記起來的固定講法。講法是不是真的、母語者平常是不是真的這樣講；說明有沒有講錯；最後寫的「能對誰講」合不合理（英文把字講快黏在一起，本來就對誰都可以，不算失禮）。說明故意講得很簡單，沒有講全沒關係；講了錯的、會讓人學錯，才算 bad。
6. 標「聽寫」的：學的人只聽到前面那句，要從三個中文裡選一個。兩句的意思是不是一樣；標「對」的中文對不對；標「錯」的是不是真的錯（不能也說得通）。
7. 標「題目」的：看了後面附的那一段，標「對」的那個是不是最合理，標「錯」的是不是真的錯。
8. 標「小提示」的：教他對別人該怎麼講。說明有沒有講錯、例句對不對、對那種對象講會不會失禮。
9. 標「聲音效果」的是電話響、敲東西的聲音，或畫面上的字幕。
10. 後面有「劇情：這一句是故意寫錯的」：演的人講錯是笑點，畫面上也有教正確的講法。不要因為那一句失禮、不自然就寫 bad；只看中文、點字、那段劇情說明對不對。
'''
WHOM = {1: '對誰都可以講', 2: '對長輩、主管、客戶要換一個講法', 3: '不要對長輩、主管、客戶講', 4: '只對很熟的朋友講', 5: '看情況（說明裡寫了）'}
BOSS = {
    'ja': '''你是嚴格的日文母語老師，在日本的公司上過班，知道對主管、客戶真的怎麼講。
下面是「對主管、客戶、年紀大很多的長輩，換成這一句」的教材。學習者是台灣人，程度很初級，會照著講給日本的主管、客戶聽。他最怕的是講出去失禮，自己卻不知道。
每一條最前面是要講的那句（方括號裡是讀音）＝中文，後面是說明，最後括號裡是原本對店員、朋友講的那句。
逐條檢查：
1. 文法、用字、讀音有沒有錯；敬語有沒有用反（把尊敬對方的講法用在自己身上，或反過來）、客氣到奇怪。
2. 對主管、客戶真的會不會這樣講，聽了會不會覺得失禮。只要得體、自然就是 ok，不用要求更客氣。
3. 中文意思對不對（台灣用語，意思一樣就好）。
4. 說明有沒有講錯。說明故意講得很簡單，沒有講全沒關係；講錯、會讓人學錯，才算 bad。
開頭寫【先不要對他們講】的，教材就是在告訴學習者「這一句不要對他們講」。那句話本身失禮是當然的，不要因為這樣標 bad，也不用建議換成哪一句；只檢查後面的理由對不對、有沒有誇張，理由對就是 ok。
''',
    'en': '''你是嚴格的英文母語老師，在美國和英國的公司上過班，知道對主管、客戶真的怎麼講。
下面是「對主管、客戶、年紀大很多的長輩，換成這一句」的教材。學習者是台灣人，程度很初級，會照著講給英美的主管、客戶聽。他最怕的是講出去失禮，自己卻不知道。
每一條最前面是要講的那句＝中文，後面是說明，最後括號裡是原本對店員、朋友講的那句。
逐條檢查：
1. 文法、用字有沒有錯。
2. 對主管、客戶真的會不會這樣講，聽了會不會覺得失禮，會不會客氣到奇怪。只要得體、自然就是 ok，不用要求更客氣。
3. 中文意思對不對（台灣用語，意思一樣就好）。
4. 說明有沒有講錯。說明故意講得很簡單，沒有講全沒關係；講錯、會讓人學錯，才算 bad。
開頭寫【先不要對他們講】的，教材就是在告訴學習者「這一句不要對他們講」。那句話本身失禮是當然的，不要因為這樣標 bad，也不用建議換成哪一句；只檢查後面的理由對不對、有沒有誇張，理由對就是 ok。
''',
}
TAIL = '''
標記：
ok＝正確也自然。
note＝沒有錯，但有更常見的講法，或只有某些地方、某些人才這樣講。
bad＝文法或用字錯、讀音錯、中文意思錯、或在這個場合這樣講會讓對方聽不懂、覺得奇怪、覺得沒禮貌。
每一條都要有結果，不能漏。只輸出 JSON 陣列，不要別的字：
{"id":編號,"v":"ok/note/bad","why":"note 或 bad 才寫，一句繁體中文","fix":"bad 才寫，該怎麼講"}
'''


def show_t(lang, t):
    return re.sub(r'[<>]', '', t) if lang == 'en' else re.sub(r'[<>\s]', '', t)


def told(d):
    """每一句是誰、在什麼情況講的：(說明, 句子, 情境)"""
    L = d['lang']
    for sk in d['say']:
        for s in sk['s']:
            yield '學習者講', s, s['cue']
    for h in d['hear']:
        yield '對方講' + ('（這時候的對方是%s）' % d['hear_who'] if d.get('hear_who') else ''), h, ''
    if d['tell']:                                                          # 一件事分幾點，自己從頭講到完
        tl, zi, to = d['tell'], lambda t: show_t(L, re.sub(r'\[[^\]]+\]', '', t)), '（這時候的對方是%s）' % d['tell_who'] if d.get('tell_who') else ''
        yield '對方%s先問。這時候的情境：%s' % (to, tl['open']), tl['ask'], ''
        for i, x in enumerate(tl['pts']):
            yield '學習者把一件事講給對方%s聽，情境：%s%s' % (to, tl['open'], '　前一句講「%s」，接著講' % zi(tl['pts'][i - 1]['t']) if i else '　第一句'), x, ''
            yield '學習者漏講了「%s」這一點，對方%s追問' % (zi(x['t']), to), x['q'], ''
        yield '學習者全部講完之後，對方%s講' % to, tl['end'], ''
    for t in d['sim']['turns']:
        q = show_t(L, re.sub(r'\[[^\]]+\]', '', t['npc'][0]['t'])) if t['npc'] else ''
        by = {a['k']: show_t(L, re.sub(r'\[[^\]]+\]', '', a['t'])) for a in t['ans']}
        for x in t['npc']:
            yield '對方講', x, ''
        if t['easy']:
            yield '對方講：學習者沒聽懂「%s」，換短一點、簡單一點再問一次' % q, t['easy'], ''
        for a in t['ans']:
            yield ('學習者回答「%s」' % q if q else '學習者先開口'), a, '' if q else t['cue']
        for k, rs in t['react'].items():
            for r in rs:
                yield '對方聽到學習者說「%s」之後講' % by.get(k, ''), r, ''
        for x in t['info']:
            yield '對方聽到學習者說「%s」之後講' % (list(by.values()) or [''])[-1], x, ''
    for z in d['sim']['end']:
        yield '對方講，對話結束', z, ''
    for x in d['trap']:
        yield '提醒：等號後面是給學習者看的說明', x, ''


def lines(d):
    """這一關要檢查的每一句（一模一樣的只問一次）"""
    seen = set()
    for who, x, cue in told(d):
        s = '（%s）%s ＝ %s%s' % (who, show_t(d['lang'], x['t']), x.get('zh') or x.get('why', ''), '　情境：' + cue if cue else '')
        k = hashlib.sha1((d['lang'] + s).encode()).hexdigest()[:12]
        if k not in seen:
            seen.add(k)
            yield k, who, s


class Lock:
    """好幾個程式會同時寫，輪流來"""
    def __enter__(self):
        lock.acquire()
        while True:
            try:
                self.fd = os.open(W + 'db.lock', os.O_CREAT | os.O_EXCL)
                return
            except (FileExistsError, PermissionError):
                try:
                    if time.time() - os.path.getmtime(W + 'db.lock') > 60:
                        os.remove(W + 'db.lock')
                except OSError:
                    pass
                time.sleep(.1)

    def __exit__(self, *a):
        os.close(self.fd)
        os.remove(W + 'db.lock')
        lock.release()


def load():
    for _ in range(20):
        try:
            return json.load(open(DB, encoding='utf-8')) if os.path.exists(DB) else {}
        except (PermissionError, json.JSONDecodeError):
            time.sleep(.2)
    raise SystemExit('檢查紀錄讀不到')


def save(db):
    tmp = DB + '.%d.tmp' % os.getpid()
    json.dump(db, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=0, sort_keys=True)
    for _ in range(50):
        try:
            return os.replace(tmp, DB)
        except PermissionError:
            time.sleep(.1)


def files(args):
    langs = [a for a in args if a in ('ja', 'en')] or ['ja', 'en']
    nos = [n for n in map(C.no_of, args) if n]                              # 11、b01、201 都可以
    for l in langs:
        for _, f in C.scenes(l, nos):
            yield l, f


def key(s):
    return hashlib.sha1(s.encode()).hexdigest()[:12]


def more():
    """關卡以外、他看得到聽得到的外語：(名稱, 語言, 題目開頭, [(代號, 是誰, 句子)])"""
    import extra
    zi = lambda t: re.sub(r'[<>\s]', '', t)
    for cat in ('home', 'kitchen', 'things', 'outside', 'food'):
        ls = []
        for x in json.load(open(os.path.join(C.ROOT, 'content', 'ja', 'things.json'), encoding='utf-8')):
            if x['cat'] == cat:
                for t, zh in [(x['t'], x['zh'])] + [tuple(v) for v in x['v']]:
                    s = '%s ＝ %s' % (zi(t), zh)
                    ls.append((key('things' + s), '東西', s))
        yield 'things-' + cat, 'ja', MORE['things'], ls
    for lang in ('ja', 'en'):
        ls = []
        for x in (extra.ja() if lang == 'ja' else extra.en()):
            s = '%s ＝ %s' % (zi(x['t']) if lang == 'ja' else x['say'], x['zh'])
            ls.append((key('nums' + lang + s), '數字', s))
        yield 'nums-' + lang, lang, MORE['nums-' + lang], ls
        ls = []
        for l in open(os.path.join(C.ROOT, 'content', lang, '_generic.txt'), encoding='utf-8-sig'):
            if l.strip() and not l.startswith('//'):
                t, zh = [x.strip() for x in l.split('|')]
                s = '（對方講：沒聽清楚學習者剛剛講什麼）%s ＝ %s' % (show_t(lang, t), zh)
                ls.append((key('generic' + lang + s), '對方講', s))
        yield 'generic-' + lang, lang, HEAD[lang] + '\n場景：店裡或路上，學習者講了一句話，對方沒聽清楚\n', ls


def zero_rows(args=()):
    """從零開始的課、怎麼講才禮貌的課、文法課，五課一批：(名稱, 語言, 題目開頭, [(代號, 是誰, 句子)])。args 有 zero、man、gram 就只給那一種"""
    import zero as Z
    nos = [int(a) for a in args if a.isdigit()]
    for lang, base in [(l, b) for l in [a for a in args if a in ('ja', 'en')] or ['ja', 'en'] for b, w in KIND.items() if w in args or not set(KIND.values()) & set(args)]:
        ds, f, note = [d for d in Z.load(lang) if d['base'] == base and (not nos or int(d['no']) in nos)], lambda t: show_t(lang, t), lambda x: '　說明：' + x['note'] if x.get('note') else ''
        for at in range(0, len(ds), 5):
            ls, seen, part = [], set(), ds[at:at + 5]
            for d in part:
                def add(who, s):
                    k = key('zero' + lang + who + s)
                    if k not in seen:
                        seen.add(k)
                        ls.append((k, who, '（第 %s 課，%s）%s' % (d['no'], who, s)))
                for s in d['steps'] + d['more']:
                    k = s['k']
                    if k == 'block':
                        add('教這一塊', '%s ＝ %s%s' % (f(s['t']), s['zh'], note(s)))
                    elif k in ('join', 'swap', 'recall'):
                        add('學習者講', '%s ＝ %s%s%s' % (f(s['t']), s['zh'], note(s), '　情境：' + s['cue'] if s.get('cue') else ''))
                    elif k == 'tip':
                        add('說明', '%s：%s%s' % (s['title'], s['text'], '　例：%s ＝ %s' % (f(s['t']), s['zh']) if s['t'] else ''))
                    elif k == 'grid':
                        add('一組', '%s：%s　%s' % (s['title'], s['text'], '；'.join('%s＝%s' % (f(x['t']), x['zh']) for x in s['items'])))
                    elif k == 'spot':
                        lit = lambda t: re.sub(r'\s' if lang == 'ja' else '$^', '', t.replace('<', '【').replace('>', '】'))
                        add('看出來', '%s　答案：%s　句子：%s' % (s['title'], s['text'], '；'.join('%s＝%s' % (lit(x['hi']), x['zh']) for x in s['items'])))
                    elif k == 'change':
                        add('變一變', '%s：%s　考的時候問「%s」　%s' % (s['title'], s['text'], s['ask'], '；'.join('%s → %s＝%s（錯的：%s）' % (f(x['was']['t']), f(x['t']), x['zh'], '、'.join(f(y['t']) for y in x['bad'])) for x in s['items'])))
                    elif k in ('versus', 'pick'):
                        for x in s['bad']:
                            add('故意放的錯句' if base == 500 else '不要這樣講的例子', '%s　「%s」%s　情境：%s' % (f(x['t']), x['zh'], x['why'], s['cue']))
                        add('這樣講', '%s ＝ %s%s　情境：%s' % (f(s['t']), s['zh'], s.get('note', ''), s['cue']))
                    elif k in ('listen', 'quiz'):
                        add('對方講', '%s ＝ %s%s' % (f(s['t']), s['zh'], note(s)))
                    elif k == 'kana':
                        o = ['%s←%s' % (c, Z.HIRA.get(c) or Z.KATA.get(c)) for c in dict.fromkeys(s['word']) if Z.HIRA.get(c) or Z.KATA.get(c)]
                        add('說明', '假名「%s」每個字是從哪個漢字變來的：%s%s' % (s['word'], '、'.join(o), note(s)))
                    elif k == 'talk':
                        prev = s['open']
                        for x in s['lines']:
                            if x['who'] == 'act':
                                prev = x['zh']
                                continue
                            zh = x['zh'] or next((y['zh'] for y in d['steps'] if y.get('t') and Z.key(lang, y['t']) == Z.key(lang, x['t']) and y.get('zh')), '')
                            add('對話%s，前面是「%s」，%s' % ('「%s」（%s 對方是%s）' % (s['title'], s['open'], s['who']) if s.get('title') else '', prev, '對方講' if x['who'] == 'npc' else '學習者講'), '%s%s' % (f(x['t']), ' ＝ ' + zh if zh else ''))
                            prev = re.sub(r'\[[^\]]+\]', '', f(x['t']))
            yield '%s-%s-%02d' % (KIND[base], lang, int(part[0]['no'])), lang, '%s\n這幾課是：\n%s\n' % (ZERO[lang] + {400: MAN, 500: GRAM}.get(base, ''), '\n'.join('第 %s 課：%s%s。對方是%s。上完要會講「%s」' % (d['no'], d['title'], '（課本上叫「%s」）' % d['term'] if d.get('term') else '', d['who'], d['can']) for d in part)), ls


def story_rows(args=()):
    """讀故事、讀文章，三話一批（前後文一起看）：(名稱, 語言, 題目開頭, [(代號, 是誰, 句子)])"""
    import story as S
    nos = [int(a) % 600 for a in args if a.isdigit()]
    for lang in [a for a in args if a in ('ja', 'en')] or ['ja', 'en']:
        every, f = [d for d in S.load(lang) if not nos or int(d['no']) in nos], lambda t: show_t(lang, t)
        groups = {}
        for d in every:
            groups.setdefault(S.book(lang, d['no'])[0]['from'], []).append(d)
        for ds in groups.values():
            art = bool(S.book(lang, ds[0]['no'])[0].get('u'))               # 是文章：叫「第幾篇」，題目開頭也換一種
            u, what = ('篇', '文章') if art else ('話', '故事')
            for at in range(0, len(ds), 3):
                ls, seen = [], set()
                for d in ds[at:at + 3]:
                    g, no = S.gloss(d, S.known(lang, d['no'])), S.book(lang, d['no'])[1]

                    def dots(x):
                        return '；'.join('%s→%s' % (f(k), z) for k, z in dict.fromkeys((k if n > 1 else w, z) for w, k, z, _, n in S.tap(lang, x, g, d['g1']) if z))      # 只有一個字的寫畫面上看到的那個字（代號可能是「どう か」）

                    def add(who, s):
                        k = key('story' + lang + who + s)
                        if k not in seen:
                            seen.add(k)
                            ls.append((k, who, '（%s）%s' % (who, s)))
                    one = lambda x: '%s ＝ %s　點字：%s' % (f(x['t']), x['zh'], dots(x))
                    add('第 %d %s標題' % (no, u), '%s ＝ %s' % (f(d['title']), d['zh']))
                    for x in d['new']:
                        add('第 %d %s新字' % (no, u), '%s ＝ %s%s' % (f(x['t']), x['zh'], '　說明：' + x['note'] if x['note'] else ''))
                    for i, pg in enumerate(d['pages']):
                        for x in pg['x']:
                            who = d['cast'].get(x.get('who'), {}).get('zh') or x.get('who')
                            add('第 %d %s第 %d 頁，%s' % (no, u, i + 1, who + ('寫的' if art and pg.get('on') else '講的') if who else '聲音效果' if x.get('sfx') else '紙上的字' if x.get('paper') else '標題' if x.get('h') else '第 %d 步' % x['n'] if x.get('n') else {'paper': '紙上的字', 'web': '畫面上的字'}.get(pg.get('on'), '內文') if art else '旁白'), '%s ＝ %s' % (f(x['t']), x['zh']) if x.get('paper') == 1 else one(x))
                    for a in d['asks']:
                        part, p = d['pages'][a['at'][0]]['x'], a['at'][1]
                        src = '　'.join(('★' if i == p else '') + f(y['t']) for i, y in enumerate(part) if p - 4 <= i <= p + 3)      # 有的題目要看前後幾句才知道
                        o = ['%s%s' % (f(y['t']) + ' ＝ ' if y.get('t') else '', y['zh']) for y in a['opts']]
                        add('第 %d %s題目' % (no, u), '%s%s　對：%s　錯：%s　錯：%s　（%s這一段：%s。主要看★那一句）' % (f(a['t']) + ' ＝ ' if a.get('t') else '', a['zh'], *o, what, src))
                    if d['tip']:
                        t = d['tip']
                        add('第 %d %s小提示' % (no, u), '%s：%s　例：%s ＝ %s' % (t['title'], t['text'], f(t['t']), t['zh']))
                    for x in d['say']:
                        add('第 %d %s，他自己講' % (no, u), one(x))
                num = lambda d: S.book(lang, d['no'])[1]
                yield 'story-%s-%02d' % (lang, int(ds[at]['no'])), lang, '%s\n%s%s\n這幾%s是：\n%s\n' % ((ARTICLE if art else STORY)[lang], STORY_ASK.replace('第幾話第幾頁', '第幾篇第幾頁').replace('母語者寫故事會不會', '母語者在這種地方會不會').replace('那一段故事', '那一段文章').replace('把故事講一遍', '用自己的話講給別人聽') if art else STORY_ASK, ARTICLE_MORE if art else '', u, '\n'.join('第 %d %s《%s》：%s%s' % (num(d), u, d['zh'], d['sum'], '（%s）' % d['src'] if d.get('src') else '') for d in ds[at:at + 3])), ls


def play_rows(args=()):
    """聽短劇，兩集一批：(名稱, 語言, 題目開頭, [(代號, 是誰, 句子)])"""
    import show as H, story as S
    nos = [int(a) % 700 for a in args if a.isdigit()]
    for lang in [a for a in args if a in ('ja', 'en')] or ['ja', 'en']:
        com, ds, f = H.known(lang), [d for d in H.load(lang) if not nos or int(d['no']) in nos], lambda t: show_t(lang, t)
        for at in range(0, len(ds), 2):
            ls, seen = [], set()
            for d in ds[at:at + 2]:
                g, no = S.gloss(d, com), int(d['no'])

                def dots(x):
                    return '；'.join('%s→%s' % (f(k), z) for k, z in dict.fromkeys((k if n > 1 else w, z) for w, k, z, _, n in S.tap(lang, x, g, d['g1']) if z))

                def add(who, s):
                    k = key('show' + lang + who + s)
                    if k not in seen:
                        seen.add(k)
                        ls.append((k, who, '（%s）%s' % (who, s)))
                joke = dict(y.strip().partition(' ')[::2] for y in d.get('joke', '').split(';') if y.strip())      # @joke 2-4 為什麼：劇情裡故意講錯的那一句
                one = lambda x: '%s ＝ %s%s　點字：%s%s' % (f(x['t']), x['zh'], '　聲音念成：' + x['say'] if x.get('say') else '', dots(x), '　（劇情：這一句是故意寫錯的。%s）' % joke[x['id']] if x['id'] in joke else '')
                add('第 %d 集標題' % no, '%s ＝ %s' % (f(d['title']), d['zh']))
                for x in d['new']:
                    add('第 %d 集新字' % no, '%s ＝ %s%s' % (f(x['t']), x['zh'], '　說明：' + x['note'] if x['note'] else ''))
                for i, pg in enumerate(d['pages']):
                    for x in pg['x']:
                        add('第 %d 集第 %d 頁，%s' % (no, i + 1, d['cast'][x['who']]['zh'] + '講的' if x.get('who') else '聲音效果'), one(x) if x.get('who') else '%s ＝ %s' % (f(x['t']), x['zh']))
                for x in d['fast']:
                    n1, a, b = {'': ('講快會變', '快的', '完整的'), '口語': ('口語會換成這樣講', '口語', '一般講法'), '熟人': ('對熟人這樣講', '對熟人', '客氣一點'), '客氣': ('廣播、店員會換成比較客氣的字', '廣播', '平常講'), '新聞': ('新聞每天都講的話', '新聞', '')}[x['kind']]
                    add('第 %d 集%s' % (no, n1), '%s%s ＝ %s　說明：%s　能對誰講：%s' % (f(x['t']), ' ← ' + f(x['full']) if x['full'] else '', x['zh'], x['note'], WHOM[x['u']]))
                    for y in x['ex']:
                        add('第 %d 集聽寫' % no, '%s：%s%s　對：%s　錯：%s　錯：%s　點字：%s' % (a, f(y['t']), '　%s：%s' % (b, f(y['full']['t'])) if 'full' in y else '', *y['opts'], dots(y)))
                for a in d['asks']:
                    part, p = d['pages'][a['at'][0]]['x'], a['at'][1]
                    src = '　'.join(('★' if i == p else '') + (d['cast'][y['who']]['zh'] + '：' if y.get('who') else '') + f(y['t']) for i, y in enumerate(part) if p - 5 <= i <= p + 4)
                    add('第 %d 集題目' % no, '%s　對：%s　錯：%s　錯：%s　（劇本這一段：%s。主要看★那一句）' % (a['zh'], *[(f(y['t']) + '＝' if 't' in y else '') + y['zh'] for y in a['opts']], src))
                t = d['tip']
                add('第 %d 集小提示' % no, '%s：%s　例：%s ＝ %s' % (t['title'], t['text'], f(t['t']), t['zh']))
            whole = '\n'.join('第 %d 集《%s》：%s\n%s' % (int(d['no']), d['zh'], d['sum'], '\n'.join('%s%s' % (d['cast'][x['who']]['zh'] + '：' if x.get('who') else '（聲音、字幕）', re.sub(r'\[[^\]]+\]', '', f(x['t']))) for p in d['pages'] for x in p['x'])) for d in ds[at:at + 2])
            yield 'show-%s-%02d' % (lang, int(ds[at]['no'])), lang, '%s\n%s\n這兩集的劇本（給你看前後文，這一段不用檢查）：\n%s\n\n要檢查的是下面這些：\n' % (SHOW[lang], SHOW_ASK, whole), ls


def boss_rows(args=()):
    """對主管、客戶換一句：(名稱, 語言, 題目開頭, [(代號, 是誰, 句子)])"""
    import tone
    for lang in [a for a in args if a in ('ja', 'en')] or ['ja', 'en']:
        ls = []
        for o, x in tone.boss(lang).items():
            if x:
                s = '%s ＝ %s　說明：%s　（原本：%s）' % (show_t(lang, x['t']), x['zh'], x['why'], o) if x.get('t') else '【先不要對他們講】%s　說明：%s' % (o, x['why'])
                ls.append((key('boss' + lang + s), '對主管、客戶講', s))
        yield 'boss-' + lang, lang, BOSS[lang], ls


def ask(job):
    lang, no, model, d, items = job
    name = '%s%s_%s_%s' % (lang, no, model, hashlib.sha1(''.join(k for k, _, _ in items).encode()).hexdigest()[:6])
    pf, of = W + name + '.txt', W + name + '.out'
    body = '\n'.join('%d. %s' % (i + 1, s) for i, (_, _, s) in enumerate(items))
    head = d if isinstance(d, str) else '%s\n場景：%s\n對方：%s' % (HEAD[lang], d['scene'], d['npc'])
    open(pf, 'w', encoding='utf-8').write('%s\n\n%s\n%s' % (head, body, TAIL))
    for go in range(3):
        t = time.time()
        try:
            subprocess.run([sys.executable, ASK, model, pf, of], capture_output=True, timeout=1600, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            out = open(of, encoding='utf-8').read()
            m = re.search(r'\[.*\]', out, re.S)
            rs = {int(r['id']): r for r in json.loads(m.group())}
        except Exception as e:
            print('  %s 第 %d 次沒成功：%s' % (name, go + 1, str(e)[:90]), flush=True)
            time.sleep(20 * (go + 1))
            continue
        got = {k: rs[i + 1] for i, (k, _, _) in enumerate(items) if i + 1 in rs}
        with Lock():
            db = load()
            for k, r in got.items():
                db.setdefault(k, {})[model] = [r.get('v', '?'), r.get('why', ''), r.get('fix', '')]
            save(db)
        bad = sum(r.get('v') == 'bad' for r in got.values())
        print('%s%s %-6s %d/%d 句　bad %d　note %d　%.0f 秒' % (lang, no, model, len(got), len(items), bad, sum(r.get('v') == 'note' for r in got.values()), time.time() - t), flush=True)
        return len(got) < len(items)
    return True


def fresh_rows():
    """剛改過、還沒四個問完的句子，全部放在一起：(名稱, 語言, 題目開頭, [(代號, 是誰, 句子)])"""
    db = load()
    for lang in ('ja', 'en'):
        ls = []
        for _, f in files([lang]):
            d = C.parse(f)
            ls += [(k, who, '【場合：%s。%s 對方是%s】%s' % (d['title'], d['scene'], d['npc'], s)) for k, who, s in lines(d) if len(db.get(k, {})) < 4]
        for _, l2, _, rows in [*zero_rows(), *story_rows([lang]), *play_rows([lang])]:
            if l2 == lang:
                ls += [x for x in rows if len(db.get(x[0], {})) < 4]
        if ls:
            yield 'new-' + lang, lang, HEAD[lang] + MAN + GRAM + '\n有些句子是連載故事裡的，前面會寫第幾話第幾頁、誰講的。' + STORY_ASK + '\n有些是短劇的台詞，前面會寫第幾集第幾頁、誰講的。' + SHOW_ASK + '\n下面的句子來自好幾關不同的場合，每一句前面【】裡寫了是什麼場合、對方是誰，各看各的。\n', ls


def run(args):
    db, jobs = load(), []
    if 'new' in args:
        for name, lang, head, ls in fresh_rows():
            for m in MODELS:
                todo = [x for x in ls if m not in db.get(x[0], {})]
                for i in range(0, len(todo), 110):
                    jobs.append((lang, name, m, head, todo[i:i + 110]))
        args = ['more']
        more_ = []
    else:
        more_ = None
    if GROUPS & set(args):
        for name, lang, head, ls in (more_ if more_ is not None else more() if 'more' in args else boss_rows(args) if 'boss' in args else story_rows(args) if 'story' in args else play_rows(args) if 'show' in args else zero_rows(args)):
            for m in MODELS:
                todo = [x for x in ls if m not in db.get(x[0], {})]
                for i in range(0, len(todo), 110):
                    jobs.append((lang, name, m, head, todo[i:i + 110]))
    for lang, f in [] if GROUPS & set(args) else files(args):
        d, err, _ = C.lint(f)
        if err:
            print('✗ %s 還有錯，先不問' % os.path.basename(f))
            continue
        ls = list(lines(d))
        for m in MODELS:
            todo = [x for x in ls if m not in db.get(x[0], {})]
            for i in range(0, len(todo), 110):
                jobs.append((lang, os.path.basename(f)[:-4], m, d, todo[i:i + 110]))
    print('要問 %d 次' % len(jobs), flush=True)
    ex = {m: cf.ThreadPoolExecutor(3 if m == 'gpt' else 4) for m in MODELS}
    list(cf.as_completed([ex[j[2]].submit(ask, j) for j in jobs]))
    print('問完了')


def fine(k, r, ok):
    """這一句過不過：沒有人說 bad，或只有一個說、而且看過放行了"""
    n = sum(v[0] == 'bad' for v in r.values())
    return not n or n == 1 and k in ok


def passes():
    return json.load(open(OKS, encoding='utf-8')) if os.path.exists(OKS) else {}


def rows():
    """關卡要看的每一句：(哪裡, 句子的編號, 句子)"""
    for lang, f in files([]):
        yield from ((lang + os.path.basename(f)[:-4], k, s) for k, _, s in lines(C.parse(f)))
    for name, _, _, ls in [*more(), *zero_rows(), *story_rows(), *play_rows(), *boss_rows()]:
        yield from ((name, k, s) for k, _, s in ls)


def let(args):
    """pass 理由 字…：把只有一個 AI 說錯、句子裡有這些字的放行"""
    db, ok = load(), passes()
    for x in args[1:]:
        hit = [(w, k, s) for w, k, s in rows() if x in s and any(v[0] == 'bad' for v in db.get(k, {}).values())]
        if len({k for _, k, _ in hit}) != 1:
            sys.exit('「%s」對到 %d 句，要剛好一句' % (x, len({k for _, k, _ in hit})))
        w, k, s = hit[0]
        if sum(v[0] == 'bad' for v in db[k].values()) > 1:
            sys.exit('兩個以上的 AI 說錯，要改，不能放行：%s %s' % (w, s[:60]))
        ok[k] = [s[:80], args[0]]
        print('放行 %s %s' % (w, s[:60]))
    json.dump(dict(sorted(ok.items())), open(OKS, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=0)


def gate():
    """每一句的狀況：(還沒四個問完的, 有人說 bad、還沒放行的)，各是 [(哪裡, 句子)]"""
    db, ok, wait, bad = load(), passes(), [], []
    for where, k, s in rows():
        r = db.get(k, {})
        if len(r) < 4:
            wait.append((where, s))
        if not fine(k, r, ok):
            bad.append((where, s))
    return wait, bad


def show_gate(args):
    wait, bad = gate()
    for t, ls in (('還沒四個問完', wait), ('有人說錯', bad)):
        by = {}
        for w, s in ls:
            by.setdefault(w, []).append(s)
        print('%s：%d 句　%s' % (t, len(ls), '、'.join('%s×%d' % (w, len(v)) for w, v in by.items())))
    sys.exit(1 if wait or bad else 0)


def show(args):
    db, ok, tot, bad, wait = load(), passes(), 0, 0, 0
    if GROUPS & set(args):
        for name, lang, _, ls in (more() if 'more' in args else boss_rows(args) if 'boss' in args else story_rows(args) if 'story' in args else play_rows(args) if 'show' in args else zero_rows(args)):
            print('== ' + name)
            for k, who, s in ls:
                r = db.get(k, {})
                tot += 1
                wait += len(r) < 4
                b = [m for m in r if r[m][0] == 'bad' and not fine(k, r, ok)]
                n = [m for m in r if r[m][0] == 'note']
                if b or len(n) >= 3:
                    bad += bool(b)
                    print('  %s\n%s' % (s, '\n'.join('      %s %s：%s%s' % (r[m][0], m, r[m][1], '　→ ' + r[m][2] if r[m][2] else '') for m in b + n)))
    for lang, f in [] if GROUPS & set(args) else files(args):
        try:
            d = C.parse(f)
        except C.Bad as e:
            print('✗', f, e)
            continue
        out = []
        for k, kind, s in lines(d):
            r = db.get(k, {})
            tot += 1
            wait += len(r) < 4
            b = [m for m in r if r[m][0] == 'bad' and not fine(k, r, ok)]
            n = [m for m in r if r[m][0] == 'note']
            if b or (kind.startswith('學習者') and len(n) >= 3) or ('all' in args and len(n) >= 2):
                bad += bool(b)
                out.append('  %s\n%s' % (s, '\n'.join('      %s %s：%s%s' % (r[m][0], m, r[m][1], '　→ ' + r[m][2] if r[m][2] else '') for m in b + n)))
        if out:
            print('== %s/%s %s（%d 條）\n%s' % (lang, os.path.basename(f), d.get('title'), len(out), '\n'.join(out)))
    print('共 %d 句，有人說錯 %d 句，還沒問完 %d 句' % (tot, bad, wait))


if __name__ == '__main__':
    if sys.prefix == sys.base_prefix:
        sys.exit(subprocess.run([C.VENV, os.path.abspath(__file__)] + sys.argv[1:]).returncode)
    sys.stdout.reconfigure(encoding='utf-8')
    {'run': run, 'show': show, 'gate': show_gate, 'pass': let}[sys.argv[1]](sys.argv[2:])
