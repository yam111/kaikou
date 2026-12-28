# 考日檢的題目：檢查、請別的 AI 不看答案做一次、打包。題目在 content/ja/n5.json、n4.json、n3.json，寫法和出題順序看 content/EXAM.md。
# 前面加哪一級：python tools/exam.py n4 lint（不寫＝n5）
#   python tools/exam.py lint                     寫法、假名、選項、有沒有超出 N5
#   python tools/exam.py solve gpt|haiku|sonnet   不給答案，請這個 AI 自己做一次，再說別的選項通不通、日文自不自然
#   python tools/exam.py show                     有人選的跟答案不一樣、或說別的也通的
#   python tools/exam.py why [題型…]              請 GPT 看中文和說明有沒有寫錯（印出來自己看）
#   python tools/exam.py say                      考卷上的假名句子改寫成平常的寫法，拿去合成聲音
#   python tools/exam.py gate                     上線前要全部是 0
# 會考的字在 content/ja/n5_words.json（一組一組的單字，每個字一句例句），lint、say、gate 會一起看。
# 每個 AI 做過的記在 tools/exam_seen.json（題目改一個字就要重問）。
import hashlib, json, os, random, re, subprocess, sys, unicodedata, concurrent.futures as cf, time
import course as C

SEEN = os.path.join(C.ROOT, 'tools', 'exam_seen.json')
LEVELS = ('n5', 'n4', 'n3')


def use(lv):
    """換一級：題目、念法、單字、題型說明、箭頭都換成那一級的檔案"""
    global LV, SRC, SAYF, WORDS, KDS, PAF, W, KINDS
    J = lambda n: os.path.join(C.ROOT, 'content', 'ja', lv + n)
    LV, SRC, W = lv, J('.json'), 'C:/tmp/kaikou/%s/' % lv                  # W：問 AI 的題目和回答放這裡
    SAYF = J('_say.json')                                                  # 考卷上的句子 → 平常的寫法（有漢字），拿去合成聲音的
    WORDS = J('_words.json')                                               # 會考的字：一組一組，w 平常的寫法、k 念法、t 考卷上的寫法、j 有漢字的寫法、n 提醒、no 同一組裡意思太近不能一起當選項的、l 第一次在哪一課學到
    KDS, PAF = J('_kinds.json'), J('_pa.json')
    KINDS = [k for k in ALL if (k != 'youho' or lv != 'n5') and (k not in ('yomu3', 'gaiyo') or lv == 'n3')]


ASK = 'C:/tmp/lang_method/test/ask.py'
MODELS = ('gpt', 'haiku')                                                 # 至少這兩個都要做對
ALL = ['yomi', 'kaki', 'bun', 'onaji', 'youho', 'bunpo', 'narabe', 'tanbun', 'yomu1', 'yomu2', 'yomu3', 'joho', 'kadai', 'point', 'gaiyo', 'hatsuwa', 'sokuji']
NAME = dict(yomi='漢字怎麼念', kaki='寫成漢字、片假名', bun='填一個最合適的詞', onaji='意思差不多的說法', youho='這個詞怎麼用', bunpo='一句話填空（文法）', narabe='排句子，問 ★ 那一格', tanbun='短文填空', yomu1='讀短文', yomu2='讀中篇文章', yomu3='讀長文', gaiyo='聽整段話抓主旨', joho='看表格找答案', kadai='聽對話：接下來要做什麼', point='聽對話：抓重點', hatsuwa='看圖（用文字說明情況）選該怎麼講', sokuji='聽一句，選怎麼回')
KJ = set('一二九七人入八十三上下口大女山川土千子小中五六円天手日月木水火出右四左本白目立万今分午友少父北半古外母休先名年気百耳男花見足車会多毎行西何来社言学空金雨安国店東長前南後食校時高週魚買道間話電飲聞語読生新駅書')      # N5 會用到的漢字（舊 4 級的範圍，Jonathan Waller 整理的表）
KJ4 = set('力工夕文犬正田元公切太引心方牛止兄冬台市広用世主代写去字早村町赤不仕光同回池考肉自色体作図声売弟走近林青音地有死京夜妹姉明歩画知室思海茶首民以夏家弱紙通強教理鳥黒住医究者研森場朝答楽所事使始服物乗屋度待持界発県送重起院終習転進軽運開集業漢歌親頭顔病好低別注洋特便働意味勉旅員都動悪族寒暑着短野合風問暗銀題館料映私帰春昼秋計区建英飯曜遠門品急真薬堂説試借洗験産質貸菜')      # N4 多出來的（舊 3 級）
KJ3 = set('才王石内太引市他号平打申礼耳交光回当米声形草化両全向曲次直活点科首欠由民付失必未末記組船雪支助君対局役投決馬番絵数所具受和定実泳苦表部乗客相美負談要勝速配酒進落葉路鳴横調頭顔最争伝共好成老位初利努労命放昔育指神追戦良便働庭息流消都商深球陽寒悲期歯港登亡合予反返宿想感暗様福殺然熱選願情疑皆例参完念折望束残求約性格能術晴列式信単変夫昨法晩猫園遠係取守幸箱面喜治笑辞関政留険危存原薬側席敗果因常識非官察愛警覚説告種達類報等座忘洗許静煙加容易財若忙徒得続連困機飛害余難確在夢産倒妻議犯罪論経済判制務資権件断任責増解際認過寝置費示観値吸状収職規割演師備優宅現呼違差供限与渡景抜候構捕慣満掛居突招段腹痛退迷訪怒眠靴途給冷処婦程精絶杯積寄娘怖恐婚遊貧適押更浮越背盗除幾散似富探迎祖雑賛込欲閉窓否暮誤降勤刻遅破互彼恥払舞頼戻抱緒逃御吹到髪疲歳偶偉頂')      # 練習時省略注音的常用漢字，參考日檢分級整理
BL = re.compile(r'（[　 ]*）')
sha = lambda s: hashlib.sha1(s.encode()).hexdigest()


def load(kinds=None):
    kinds = kinds or KINDS
    return {x['id']: x for x in json.load(open(SRC, encoding='utf-8'))['items'] if x['k'] in kinds}


def order(x, n, salt='', j=0):
    """選項打亂的順序：[原本第幾個, …]，每一題固定"""
    r = random.Random(sha(f"{x['id']}|{j}|{salt}")); o = list(range(n)); r.shuffle(o); return o


def qs(x):
    """這一題裡的小題：[(第幾小題, 題目 dict)]"""
    return list(enumerate(x['q'])) if 'q' in x else [(0, x)]


def full(x):
    """單句的題目把答案放回去"""
    if x['k'] == 'youho': return x['u']['t']
    if x['k'] == 'narabe': return re.sub(' (?=[。？！])', '', ' '.join(p for p in [x['pre'], *x['s'], x['post']] if p))
    return BL.sub(lambda m: x['o'][0], x['t']).replace('{', '').replace('}', '')


def sents(x):
    """每一個有 t/g/zh 的句子"""
    out = []
    for k in ('sit', 'ask', 'u'):
        if isinstance(x.get(k), dict): out.append(x[k])
    s = x.get('say')
    out += s if isinstance(s, list) else [s] if s else []
    out += x.get('x', []) + x.get('tb', {}).get('note', []) + [q for q in x.get('q', []) if 't' in q]
    if 't' in x: out.append(x)
    return out


def words_of(t):
    return [w for w in t.split(' ') if re.search(r'\w', w) or BL.search(w)]


def same(s):
    s = C.hira(re.sub(r'\W', '', s))
    for a, b in (('なにを', 'なんを'), ('なにが', 'なんが'), ('よにん', 'よんにん'), ('じゅっぷん', 'じゅうふん'), ('じゅっ', 'じゅう'), ('がいこくじん', 'がいこくにん'), ('おかあさん', 'おははさん'), ('おとうさん', 'おちちさん'), ('まいげつ', 'まいつき'), ('にほん', 'にっぽん'), ('ようび', 'ようひ'), ('なんじ', 'なんどき'), ('くじ', 'きゅうじ'), ('しちじ', 'ななじ'), ('よじ', 'よんじ')): s = s.replace(b, a)
    return s


def sets():
    return json.load(open(WORDS, encoding='utf-8'))['sets'] if os.path.exists(WORDS) else []


def lint_words():
    """單字表：念法、寫法、例句 → 有問題的 [(字, 哪裡)]"""
    out, seen = [], set()
    for s in sets():
        for i, x in enumerate(s['ws']):
            B = lambda m: out.append((f"{s['t']} {x['w']}", m)); key = (x['w'], x['k'])
            if key in seen: B('重複')
            seen.add(key)
            k = x['k'].replace('～', '')
            for f in ('t', 'j'):
                if f in x and C.hira(C.kana(x[f]).replace('～', '')) != C.hira(k): B(f"{x[f]} 念 {C.kana(x[f])}，表上是 {x['k']}")
                if f in x and re.search('[一-鿿々]', re.sub(r'[一-鿿々]+\[[ぁ-んァ-ヶー]+\]', '', x[f])): B('漢字沒標假名 ' + x[f])
            if LV != 'n3' and set(re.findall('[一-鿿]', x['t'])) - KJ - (KJ4 if LV != 'n5' else set()): B('超出範圍的漢字 ' + x['t'])
            sm = set(x['zh']) & C.SIMP - KJ - set('会国来学里')
            if sm: B('簡體字 ' + ''.join(sm))
            if any(j == i or not 0 <= j < len(s['ws']) or i not in s['ws'][j].get('no', []) for j in x.get('no', [])): B('意思太近的那幾個沒有對上')
            if len(s['ws']) - 1 - len(x.get('no', [])) < 6: B('同一組裡可以當選項的不夠')
            e = x.get('ex')
            if not e:
                if s['id'] != '0': B('沒有例句')
                continue
            if len(words_of(e['t'])) != len(e['g']): B(f"例句中文 {len(e['g'])} 塊、日文 {len(words_of(e['t']))} 塊")
            if not 0 <= e.get('at', -1) < len(e['g']): B('沒有標例句裡是哪一塊')
            if re.search('[一-鿿々]', re.sub(r'[一-鿿々]+\[[ぁ-んァ-ヶー]+\]', '', e['t'])): B('例句漢字沒標假名：' + e['t'])
    return out


def lint(D):
    bad, warn = {}, {}
    B = lambda i, m: bad.setdefault(i, []).append(m); Q = lambda i, m: warn.setdefault(i, []).append(m)
    for i, x in D.items():
        k = x['k']; voc = k in ('yomi', 'kaki', 'bun', 'onaji', 'youho')
        for j, q in qs(x):
            o = x['s'] if k == 'narabe' else q.get('o', [])
            n = 3 if k in ('hatsuwa', 'sokuji') else 4
            if len(o) != n or len(set(map(C.plain, o))) != n: B(i, f'選項要 {n} 個、不能一樣：{o}')
            if len(q.get('why', [])) != (1 if k in ('yomi', 'kaki', 'narabe') else n): B(i, f"說明 {len(q.get('why', []))} 個")
            if k in ('onaji', 'youho', 'yomu1', 'yomu2', 'yomu3', 'joho', 'kadai', 'point', 'gaiyo', 'hatsuwa', 'sokuji') and len(q.get('oz', [])) != n: B(i, '選項的中文不夠')
        if k in ('yomi', 'kaki') and not re.search(r'\{[^{}]+\}', x['t']): B(i, '沒有標要考的詞')
        if k in ('bun', 'bunpo') and len(BL.findall(x['t'])) != 1: B(i, '空格不是一個')
        if k == 'youho':
            if any(len(re.findall(r'\{[^{}]+\}', o)) != 1 for o in x['o']): B(i, '每一句都要用大括號標出那個詞')
            if C.hira(C.plain(x['o'][0]).replace('{', '').replace('}', '')) != C.hira(C.plain(x['u']['t'])): B(i, '用對的那一句兩邊寫的不一樣')
        if LV != 'n5' and 'q' in x and len(x['q']) != dict(tanbun=4, yomu1=1, yomu2=3, yomu3=4, joho=2)[k]: B(i, f"{len(x['q'])} 小題")
        if k == 'tanbun':
            s = ' '.join(y['t'] for y in x['x'])
            if [s.count(f'（{c}）') for c in '１２３４'] != [1] * 4 or len(x['q']) != 4: B(i, '四個空格沒有對上')
        for s in sents(x):
            t = s['t']
            if 'g' in s and len(words_of(t)) != len(s['g']) and not (k == 'narabe'): B(i, f"中文 {len(s['g'])} 塊、句子 {len(words_of(t))} 塊：{t}")
            if not s.get('zh'): B(i, '沒有中文：' + t)
        if k == 'narabe' and len(words_of(full(x))) != len(x['g']): B(i, f"中文 {len(x['g'])} 塊、句子 {len(words_of(full(x)))} 塊：{full(x)}")
        # 漢字：都標了假名、沒有超出範圍
        J = [s['t'] for s in sents(x)] + ([full(x)] if k == 'narabe' else []) + [o for _, q in qs(x) for o in q.get('o', []) if k != 'kaki'] + [str(c) for r in x.get('tb', {}).get('rows', []) for c in r] + x.get('tb', {}).get('head', []) + ([x['tb']['title']] if 'tb' in x else [])
        for t in J:
            left = re.sub(r'[一-鿿々]+\[[ぁ-んァ-ヶー]+\]', '', t)
            if re.search('[一-鿿々]', left): B(i, '漢字沒標假名：' + t)
            ks = set(re.findall('[一-鿿]', t))
            if LV != 'n3' and voc and k != 'yomi' and (ks if LV == 'n5' else ks - KJ): B(i, '這種題目不能有這些漢字：' + t)
            if LV != 'n3' and k == 'yomi' and set(re.findall('[一-鿿]', re.sub(r'\{.*?\}', '', t))) - (set() if LV == 'n5' else KJ): B(i, '別的字不能是漢字：' + t)
            if ks - KJ - {'々'} and (LV == 'n5' or LV == 'n4' and k == 'yomi' and ks - KJ - KJ4): Q(i, '超出範圍的漢字 ' + ''.join(ks - KJ) + '：' + t)
            if re.search(r'[一-鿿]\[', t):
                a, b = C.kana(t), C.reading(C.plain(t))
                if a and b and same(a) != same(b): Q(i, f'讀音再看一次：{t}　斷詞念 {b}')
        if k == 'yomi':
            m = re.search(r'\{([^{}]+)\}', x['t'])
            if m and C.kana(m[1]) != x['o'][0]: B(i, f"答案跟標的假名不一樣：{m[1]} {x['o'][0]}")
        if k == 'kaki':
            m = re.search(r'\{([^{}]+)\}', x['t']); y = re.sub(r'\s', '', m[1]) if m else ''
            for n, o in enumerate(x['o']):
                r = C.hira(re.sub(r'\W', '', C.reading(o) or ''))
                if n == 0 and r != C.hira(y): Q(i, f'正確寫法念 {r}，題目是 {y}')
                if n and r == C.hira(y): Q(i, f'錯的選項 {o} 也念 {y}')
        zh = json.dumps([x.get('zh'), x.get('why'), x.get('oz'), [s.get('zh') for s in sents(x)], [s.get('g') for s in sents(x)], [q.get('why') for _, q in qs(x)]], ensure_ascii=False)
        sm = set(zh) & C.SIMP - KJ - set('会国来学')
        if sm: Q(i, '簡體字 ' + ''.join(sm))
        if k in ('yomu1', 'yomu2', 'yomu3', 'tanbun'):
            n = len(re.sub(r'[\s、。「」]', '', ''.join(C.plain(s['t']) for s in x['x']))); lo, hi = (dict(yomu1=(55, 115), yomu2=(200, 300), tanbun=(150, 290)) if LV == 'n5' else dict(yomu1=(125, 210), yomu2=(290, 400), yomu3=(465, 610), tanbun=(200, 410)) if LV == 'n3' else dict(yomu1=(100, 210), yomu2=(380, 520), tanbun=(240, 380)))[k]
            if not lo <= n <= hi: Q(i, f'{n} 個字')
    return bad, warn


HEADQ = '''你是日本人，也是日檢 %s 的審題老師。下面 %d 題請你自己作答，再審題。答案我沒有寫，不要猜我想要哪一個，照日文對不對來選。
每一題輸出一行，用 ｜ 分開五格，不要別的字：
題號｜你的答案（選項的代號）｜還有哪些選項也說得通（日本人看了也會接受的才寫代號，都不通寫 無）｜日文自然嗎（把答案放進去以後，2＝自然、1＝有點怪、0＝日本人不會這樣講）｜哪裡有問題（題目本身有問題、看不出答案、日文怪在哪、怎麼改；沒有就寫 無）
'''
ASKQ = dict(yomi='看劃線（大括號）的詞怎麼念。', kaki='大括號裡的詞，正確的寫法是哪一個。「也說得通」：在這一句裡也可以那樣寫。', bun='（　）放哪一個詞最合適。', onaji='哪一句跟題目那句意思最接近。', youho='每一句都用到題目那個詞（大括號），選用得對的那一句。「也說得通」：日本人平常也會那樣用這個詞。「日文自然嗎」只看你選的那一句。', bunpo='（　）放哪一個。', narabe='四塊排進 ＿ 裡，答案寫「★ 那一格的代號」，第三格寫：有沒有別的排法也對（有就寫出那個排法的四個代號，沒有寫 無）。', tanbun='每個空格各答一題，題號照我寫的。', yomu1='讀文章答題。', yomu2='讀文章答題。', yomu3='讀長文，留意作者的想法和理由。', gaiyo='聽力稿，選出整段話的主旨或說話者的看法。', joho='看條件和表答題。', kadai='這是聽力題的稿子，讀完對話答題。', point='這是聽力題的稿子，讀完答題。', hatsuwa='看圖選該怎麼講，圖用文字寫出來。選的是講話的那個人該講哪一句。', sokuji='對方講了一句，選最自然的回答。')
AB = 'ABCD'


def ask_text(x, j, q, salt):
    k = x['k']; P = C.plain if k != 'yomi' else (lambda t: C.plain(t))
    J = lambda ss: '\n'.join((f"{dict(f='女', m='男').get(s.get('v'), '')}：" if s.get('v') else '') + C.plain(s['t']) for s in ss)
    o = x['s'] if k == 'narabe' else q['o']; od = order(x, len(o), salt, j)
    opt = ('\n' if k == 'youho' else '　').join(f'{AB[n]} {C.plain(o[m])}' for n, m in enumerate(od))
    if k in ('yomi', 'kaki', 'bun', 'onaji', 'youho', 'bunpo'): b = re.sub(r'\[[^\]]*\]', '', x['t']) if k == 'yomi' else C.plain(x['t']) if k != 'kaki' else x['t']
    elif k == 'narabe': b = f"{C.plain(x['pre'])} {' '.join('★' if n + 1 == x['star'] else '＿' for n in range(4))} {C.plain(x['post'])}"
    elif k == 'tanbun': b = J(x['x']) + f"\n→ 空格（{'１２３４'[j]}）" if j == 0 else f"（同一篇）→ 空格（{'１２３４'[j]}）"
    elif k in ('yomu1', 'yomu2', 'yomu3'): b = (J(x['x']) if j == 0 else '（同一篇）') + '\n問：' + C.plain(q['t'])
    elif k == 'joho': b = J(x['x']) + f"\n表「{C.plain(x['tb']['title'])}」\n" + '\n'.join(' / '.join(C.plain(str(c)) for c in r) for r in [x['tb']['head']] + x['tb']['rows']) + '\n' + J(x['tb']['note']) + '\n問：' + C.plain(q['t'])
    elif k in ('kadai', 'point'): b = J([x['sit'], x['ask']]) + '\n' + J(x['say'])
    elif k == 'gaiyo': b = J([x['sit'], *x['say'], x['ask']])
    elif k == 'hatsuwa': b = f"圖：{x['pic']}\n" + C.plain(x['sit']['t'])
    else: b = J([x['sit'], x['say']]) if 'sit' in x else C.plain(x['say']['t'])
    return b + '\n' + opt, od


def key(x):
    """題目的指紋：只看日文。中文、說明、答案放第幾格改了，不用重問"""
    cut = lambda o: {k: cut(v) for k, v in o.items() if k not in ('id', 'k', 'g', 'zh', 'oz', 'why', 'at', 'p', 'hz', 'tz', 'kz')} if isinstance(o, dict) else [cut(v) for v in o] if isinstance(o, list) else o
    return sha(json.dumps(cut(x), ensure_ascii=False, sort_keys=True))[:10]


def db():
    return json.load(open(SEEN, encoding='utf-8')) if os.path.exists(SEEN) else {}


def keep(model, res):
    """存試做的結果：每次重讀再加上去，兩個 AI 可以同時跑"""
    lock = SEEN + '.lock'
    for _ in range(600):
        try: fd = os.open(lock, os.O_CREAT | os.O_EXCL); break
        except (FileExistsError, PermissionError): time.sleep(.1)
    else: raise SystemExit('✗ 等不到 ' + lock + '（上次中斷留下的話，刪掉再跑）')
    try:
        S = db()
        for h, r in res.items(): S.setdefault(h, {})[model] = {str(j): v for j, v in r.items()}
        json.dump(S, open(SEEN + '.tmp', 'w', encoding='utf-8', newline=''), ensure_ascii=False, indent=0, sort_keys=True); os.replace(SEEN + '.tmp', SEEN)
    finally: os.close(fd); os.remove(lock)


def solve(model, D, kinds):
    S = db(); jobs = []
    for k in kinds:
        xs = [x for x in D.values() if x['k'] == k and model not in S.get(key(x), {})]
        n = dict(tanbun=3, yomu2=3, yomu3=2, gaiyo=4, yomu1=8, joho=5, kadai=8, point=8, hatsuwa=14).get(k, 22)
        jobs += [(k, xs[a:a + n]) for a in range(0, len(xs), n)]
    print(model, len(jobs), '份', sum(len(b) for _, b in jobs), '題', flush=True)

    def one(job):
        k, xs = job; txt, info, no = [], {}, 0
        for x in xs:
            for j, q in qs(x):
                no += 1; t, od = ask_text(x, j, q, model); info[no] = (x, j, od); txt.append(f'{no}. {t}')
        q = HEADQ % (LV.upper(), no) + f'題型：{NAME[k]}。{ASKQ[k]}\n\n' + '\n\n'.join(txt)
        f = f'{W}q/s_{model}_{k}_{sha(q)[:8]}'
        for _ in range(2):
            if not os.path.exists(f + '.a'):
                open(f + '.q', 'w', encoding='utf-8').write(q)
                subprocess.run(['python', ASK, model, f + '.q', f + '.a'], capture_output=True, creationflags=0x08000000)
            out = {}
            for l in (open(f + '.a', encoding='utf-8').read() if os.path.exists(f + '.a') else '').splitlines():
                c = [y.strip() for y in re.split('[｜|]', l.strip().strip('|｜'))]
                if len(c) < 4 or not re.fullmatch(r'\d+\.?', c[0]): continue
                m = int(c[0].strip('.'))
                if m in info: out[m] = c[1:] + ['無'] * (5 - len(c))
            if len(out) >= no * .9: break
            if os.path.exists(f + '.a'): os.replace(f + '.a', f + '.bad')
        res = {}
        for m, c in out.items():
            x, j, od = info[m]; a = re.search('[A-D]', c[0].upper())
            ans = od[AB.index(a[0])] if a and AB.index(a[0]) < len(od) else -1
            also = [] if c[1] in ('無', '', '-', '無。') else [c[1]]
            if x['k'] != 'narabe': also = sorted({od[AB.index(y)] for y in re.findall('[A-D]', c[1].upper()) if AB.index(y) < len(od)} - {ans})
            else: also = [''.join(str(od[AB.index(y)]) for y in re.findall('[A-D]', z.upper()) if AB.index(y) < len(od)) for z in also]; also = [z for z in also if len(z) == 4 and z != '0123']
            res.setdefault(key(x), {})[j] = [ans, also, int(re.search(r'\d', c[2])[0]) if re.search(r'\d', c[2]) else -1, '' if c[3] in ('無', '無。') else c[3]]
        return k, xs, res

    with cf.ThreadPoolExecutor(int(os.environ.get('N', 5))) as ex:
        for k, xs, res in ex.map(one, jobs):
            keep(model, res)
            print(k, len(xs), '題，回來', len(res), flush=True)


def right(x, j):
    return x['star'] - 1 if x['k'] == 'narabe' else 0


def verdict(x, S):
    """這一題各個 AI 怎麼說：[(模型, 第幾小題, 什麼問題)]"""
    out = []
    for m, r in S.get(key(x), {}).items():
        for j, q in qs(x):
            v = r.get(str(j))
            if not v: out.append((m, j, '沒答')); continue
            o = x['s'] if x['k'] == 'narabe' else q['o']
            if v[0] != right(x, j): out.append((m, j, f"選了 {C.plain(o[v[0]]) if v[0] >= 0 else '？'}　{v[3]}"))
            elif v[1]: out.append((m, j, f"也通：{'、'.join(C.plain(o[a]) if isinstance(a, int) else a for a in v[1])}　{v[3]}"))
            elif v[2] < 2: out.append((m, j, f'日文 {v[2]} 分　{v[3]}'))
    return out


def brief(x):
    if x['k'] in ('tanbun', 'yomu1', 'yomu2', 'yomu3'): return ' '.join(C.plain(s['t']) for s in x['x'])
    if x['k'] == 'joho': return ' '.join(C.plain(s['t']) for s in x['x']) + ' ' + str(x['tb']['rows'])
    if x['k'] in ('kadai', 'point', 'gaiyo'): return C.plain(x['ask']['t']) + '　' + ' / '.join(s['v'] + ' ' + C.plain(s['t']) for s in x['say'])
    if x['k'] == 'hatsuwa': return C.plain(x['sit']['t'])
    if x['k'] == 'sokuji': return C.plain(x['say']['t'])
    return f"{C.plain(x['pre'])} [{' / '.join(map(C.plain, x['s']))}] {C.plain(x['post'])}　★{x['star']}" if x['k'] == 'narabe' else C.plain(x['t'])


def ask_why(D, kinds):
    """請 GPT 看中文、說明、每一塊的中文有沒有寫錯 → 印出來，人再決定改不改"""
    H = '''下面是給台灣人練日檢 ''' + LV.upper() + ''' 的題目，答案和說明都寫好了。請當日文老師檢查「中文」和「說明」：
- 句子的中文翻譯有沒有翻錯、漏掉、講反。
- 選項的中文有沒有錯。
- 說明有沒有講錯（日文老師會說「不是這樣」的），或是說明跟那個選項對不上。
- 一塊一塊的中文，有沒有哪一塊放在這一句裡是錯的。
只挑真的錯的，用字好不好、要不要更詳細都不用管。沒有錯的不要寫。
每一個錯寫一行，用 ｜ 分開：題號｜哪裡（句子中文／選項幾／說明幾／第幾塊）｜現在寫的｜錯在哪｜改成
全部都沒錯就只寫「沒有」。
'''
    jobs = []
    for k in kinds:
        xs, n = [x for x in D.values() if x['k'] == k], dict(tanbun=4, yomu1=6, yomu2=3, yomu3=2, gaiyo=4, joho=5, kadai=6, point=6, hatsuwa=14).get(k, 20)
        jobs += [(k, xs[a:a + n]) for a in range(0, len(xs), n)]

    def one(job):
        k, xs = job; T = []
        for i, x in enumerate(xs):
            t = [f"{i + 1}. " + (f"（{NAME[k]}）" if i == 0 else '')]
            for s in sents(x): t.append(f"{s.get('v', '')} {C.plain(s['t'])}　＝{s['zh']}" + (f"　[{' / '.join(s['g'])}]" if s.get('g') and k != 'narabe' else ''))
            if k == 'narabe': t.append(f"{C.plain(full(x))}　＝{x['zh']}　[{' / '.join(x['g'])}]")
            if 'tb' in x: t.append(f"表 {C.plain(x['tb']['title'])}＝{x['tb']['tz']}　{x['tb']['head']}＝{x['tb']['hz']}")
            for j, q in qs(x):
                o = q.get('o') or x['s']; oz = q.get('oz', [''] * 4)
                t.append((f'空格（{j + 1}）' if k == 'tanbun' else '') + '選項（第一個是答案）：' + '；'.join(f"{n + 1} {C.plain(y)}{'＝' + oz[n] if oz[n] else ''}" for n, y in enumerate(o)) + '　說明：' + '；'.join(f'{n + 1} {y}' for n, y in enumerate(q['why'])))
            T.append('\n'.join(t))
        q = H + '\n' + '\n\n'.join(T)
        f = f'{W}q/w_{k}_{sha(q)[:8]}'
        if not os.path.exists(f + '.a'):
            open(f + '.q', 'w', encoding='utf-8').write(q)
            subprocess.run(['python', ASK, 'gpt', f + '.q', f + '.a'], capture_output=True, creationflags=0x08000000)
        out = []
        for l in (open(f + '.a', encoding='utf-8').read() if os.path.exists(f + '.a') else '沒回來').splitlines():
            c = [y.strip() for y in re.split('[｜|]', l.strip().strip('|｜'))]
            if len(c) >= 4 and re.fullmatch(r'\d+\.?', c[0]) and 0 < int(c[0].strip('.')) <= len(xs): out.append((xs[int(c[0].strip('.')) - 1]['id'], c[1:]))
            elif '沒回來' in l: out.append((k, [l]))
        return k, len(xs), out
    with cf.ThreadPoolExecutor(int(os.environ.get('N', 5))) as ex:
        for k, n, out in ex.map(one, jobs):
            print(f'== {k} {n} 題，{len(out)} 個', flush=True)
            for i, c in out: print(i, '｜'.join(c))


# 斷詞器會說成別的念法，不過這樣寫、合成的聲音念得對
SURE = dict([x.split('=') for x in '私=わたし 誕生日=たんじょうび お兄さん=おにいさん お姉さん=おねえさん 富士山=ふじさん 外国人=がいこくじん 箱=はこ 日本=にほん 日本人=にほんじん 日本語=にほんご'.split()] + [(d + '曜日', k + 'ようび') for d, k in zip('月火水木金土日', 'げつ か すい もく きん ど にち'.split())])
KN = dict(zip('〇一二三四五六七八九', range(10)))


def numval(w):
    """4、四、二十、千五百 → 數字"""
    w = unicodedata.normalize('NFKC', w).replace(',', '')
    if w.isdigit(): return int(w)
    n = c = 0
    for x in w:
        if x == '万': n, c = (n + c or 1) * 10000, 0
        elif x in '十百千': n, c = n + (c or 1) * {'十': 10, '百': 100, '千': 1000}[x], 0
        else: c = c * 10 + (KN[x] if x in KN else int(x))
    return n + c


def numkana(n):
    d = ['', 'いち', 'に', 'さん', 'よん', 'ご', 'ろく', 'なな', 'はち', 'きゅう']
    o = '' if n < 10000 else numkana(n // 10000) + 'まん'
    n %= 10000
    if n >= 1000: o += {1: 'せん', 3: 'さんぜん', 8: 'はっせん'}.get(n // 1000, d[n // 1000] + 'せん')
    n %= 1000
    if n >= 100: o += {1: 'ひゃく', 3: 'さんびゃく', 6: 'ろっぴゃく', 8: 'はっぴゃく'}.get(n // 100, d[n // 100] + 'ひゃく')
    n %= 100
    if n >= 10: o += (d[n // 10] if n >= 20 else '') + 'じゅう'
    return o + d[n % 10]


def count(n, c):
    """數字＋量詞的標準念法（可能不只一種）"""
    b, e = numkana(n), n % 10
    def end(**k):                                                          # 個位數換一種念法
        r = {1: 'いち', 4: 'よん', 6: 'ろく', 7: 'なな', 8: 'はち', 9: 'きゅう'}
        return [b[:-len(r[e])] + x for x in k.get('n%d' % e, '').split('|')] if e and 'n%d' % e in k else [b]
    small = lambda: b[:-3] + 'じゅっ' if e == 0 and n % 100 else b[:-1] + 'っ' if e == 0 and b.endswith('ひゃく') else None      # 十回、百回
    if c == '月': return [x + 'がつ' for x in end(n4='し', n7='しち', n9='く')]
    if c in ('時', '時間'): return [x + ('じ' if c == '時' else 'じかん') for x in end(n4='よ', n7='しち|なな', n9='く')]
    if c in ('年', '年間'): return [x + ('ねん' if c == '年' else 'ねんかん') for x in end(n4='よ', n7='なな|しち', n9='きゅう|く')]
    if c == '円': return [x + 'えん' for x in (end(n4='よ') if n < 10 else [b])]
    if c == '人': return ['ひとり'] if n == 1 else ['ふたり'] if n == 2 else [x + 'にん' for x in end(n4='よ', n7='しち|なな', n9='きゅう|く')]
    if c == 'つ': return [dict(enumerate('ひとつ ふたつ みっつ よっつ いつつ むっつ ななつ やっつ ここのつ'.split(), 1)).get(n, '')]
    if c == '日':
        t = {2: 'ふつか', 3: 'みっか', 4: 'よっか', 5: 'いつか', 6: 'むいか', 7: 'なのか', 8: 'ようか', 9: 'ここのか', 10: 'とおか', 14: 'じゅうよっか', 20: 'はつか', 24: 'にじゅうよっか'}
        return [] if n == 1 else [t[n]] if n in t else [x + 'にち' for x in end(n7='しち', n9='く')]      # 一日 有兩種念法，寫假名
    k = {'回': 'かい', '階': 'かい', '個': 'こ', 'か月': 'かげつ', 'ヶ月': 'かげつ', 'キロ': 'きろ', '冊': 'さつ', '歳': 'さい', '週間': 'しゅうかん', 'センチ': 'せんち', '本': 'ほん', '杯': 'はい', '匹': 'ひき', '分': 'ふん', '分間': 'ふんかん', 'ページ': 'ぺーじ',
         '枚': 'まい', '台': 'だい', '度': 'ど', '番': 'ばん', 'メートル': 'めーとる', 'グラム': 'ぐらむ', '番目': 'ばんめ', '代': 'だい', '': ''}.get(c)
    if k is None: return []
    if not k or k[0] not in 'かきくけこさしすせそはひふへほ' and c != 'ページ': return [b + k]
    p, v = dict(zip('はひふへほ', 'ぱぴぷぺぽ')), dict(zip('はひふへほ', 'ばびぶべぼ'))
    if e in (1, 8) or e == 6 and k[0] not in 'さしすせそぺ' or e == 0:      # いっかい、ろっぽん、はっさつ、じゅっぷん
        h = small() if e == 0 else b[:-1] + 'っ'
        return [(h or b) + (p.get(k[0], k[0]) + k[1:] if h else k)] + ([b + k] if c == 'ページ' or n % 100 == 0 else [])
    if e == 3 and k[0] in v: return [b + (p if c[0] == '分' else v)[k[0]] + k[1:]]
    if e == 3 and c == '階': return []                                     # さんがい、さんかい 都有人講，寫假名
    if e == 4 and c[0] == '分': return [b + 'ぷ' + k[1:]]
    return [b + k]


NUM = '[0-9０-９一二三四五六七八九十百千万]+'
UNIT = '時間|年間|週間|分間|番目|か月|ヶ月|ページ|センチ|メートル|グラム|キロ|[月日時年円人つ回階個冊歳本杯匹分枚台代度番]?'


def std(w, k):
    """「4月4日」「六本」這種，標準念法就是 k"""
    if not re.fullmatch(f'(?:{NUM}(?:{UNIT}))+', w): return False
    rs = ['']
    for n, c in re.findall(f'({NUM})({UNIT})', w): rs = [a + b for a in rs for b in count(numval(n), c)]
    return k in rs


def counted(num, u, r):
    """數字＋單位實際怎麼念。r 是標的念法：8時[じ]、9時半[くじはん]、2時半[じはん]、1日[ついたち] 都有人寫"""
    n = numval(num)
    for i in range(len(u), 0, -1):
        c = count(n, u[:i])
        if not c: continue
        if any(r.startswith(x) for x in c): return r                       # 連數字一起標的
        if i == len(u): return c[0]
        k = next((k for k in range(len(c[0])) if r.startswith(c[0][k:])), len(c[0]))
        return c[0] + r[len(c[0]) - k:]                                    # いちじ＋じはん → いちじはん
    return r if n == 1 and u == '日' or r.startswith(numkana(n)) else numkana(n) + r


def kana(t):
    """8時[じ] 這種，前面的數字留著；3日[みっか] 這種連數字一起標的，照標的念"""
    t = re.sub(r'([0-9][0-9,]*)([一-鿿々]+)\[([^\]]*)\]', lambda m: f'{m[2]}[{m[3]}]' if counted(*m.groups()) == m[3] else m[0], t)
    return C.kana(re.sub(r'([0-9]+)(?=[^ \[\]0-9]+\[)', r'\1 ', t))


def spell(t):
    """實際怎麼念（聽聲音有沒有念錯的時候要對的）：8時[じ]半[はん] → はちじ半[はん]；助詞的 は、へ 念 わ、え"""
    U = {'かい': '回', 'まい': '枚', 'さい': '歳', 'ばん': '番', 'キロ': 'キロ'}
    t = re.sub(r'([0-9][0-9,]*)(?:([一-鿿々]+)\[([^\]]*)\]|(%s))' % '|'.join(U), lambda m: C.hira(counted(m[1], m[2] or U[m[4]], m[3] or '')), t)
    t = re.sub('では(?=あり|な[いか])', 'でわ', t)
    t = re.sub(r'へ(?=[のはも]\W*(?: |$))', 'え', t)                         # 母への → ははえの
    return ' '.join(w if re.fullmatch('はは\\W*', w) else re.sub(r'([はへ])(?=\W*$)', lambda m: 'わえ'['はへ'.index(m[1])], w) for w in t.split(' '))


def mend(t, y):
    """改寫好的句子 y，哪幾個字念起來跟原句 t 不一樣（明日 念成 あす、リンさん 寫成 林さん、十分 念成 じゅうぶん），那幾個字換回假名 → (句子, 對齊了沒)"""
    import difflib, fugashi
    if C._tag is None: C._tag = fugashi.Tagger()
    K = kana(t); H, toks = C.hira(K), []
    for w in C._tag(y):
        k = getattr(w.feature, 'kana', None) or getattr(w.feature, 'pron', None)
        toks.append((w.surface, C.hira(k if k and k != '*' else w.surface)))
    i = 0
    while i < len(toks):                                                   # お＋兄＋さん、誕生＋日、十＋時＋半 這種拆開的先併起來
        for n in (4, 3, 2):
            w = ''.join(x[0] for x in toks[i:i + n])
            if len(toks[i:i + n]) == n and (w in SURE or re.fullmatch(f'{NUM}(?:{UNIT})', w)): toks[i:i + n] = [(w, ''.join(x[1] for x in toks[i:i + n]))]; break
        i += 1
    R, at = '', []
    for w, r in toks: at.append((len(R), len(R) + len(r))); R += r
    ops = difflib.SequenceMatcher(None, R, H, autojunk=False).get_opcodes()
    bad = [any(o != 'equal' and (a < i2 and i1 < b or i1 == i2 and a < i1 <= b) for o, i1, i2, _, _ in ops) for a, b in at]

    for i in range(1, len(toks)):                                          # 何階、何分：一起換
        if bad[i] and toks[i - 1][0] == '何': bad[i - 1] = True

    def to(p):                                                             # 改寫那邊的第 p 個音 → 原句的第幾個（中間多出來的音算前一個字的）
        more = [j2 for o, i1, i2, _, j2 in ops if o == 'insert' and i1 == p > 0]
        if more or not p: return more[-1] if more else 0
        return next((j1 + p - i1 if o == 'equal' else j2 if p == i2 else j1 for o, i1, i2, j1, j2 in ops if i1 < p <= i2), len(H))
    out, chk, i = '', '', 0
    while i < len(toks):
        j = i
        while j < len(toks) and bad[j]: j += 1
        if j == i:                                                         # 人名原本是片假名的，不要寫成漢字（リン → 凛）
            w = K[to(at[i][0]):to(at[i][1])]
            out += w if re.fullmatch('[ァ-ヶー]{2,}', w) else toks[i][0]; chk += toks[i][1]; i += 1; continue
        a, b = to(at[i][0]), to(at[j - 1][1]); k, w = K[a:b], ''.join(x[0] for x in toks[i:j])
        out += w if SURE.get(w) == H[a:b] or std(w, H[a:b]) else k; chk += H[a:b]; i = j
    for W, r in re.findall(r'([一-鿿々]+)\[([ぁ-ん]+)\]', t):                # は入れる（はいれる 斷詞念 いれる，只在前面補了一個 は）→ 整個寫假名
        for p in (r[:i] + W for i in range(1, len(r))):
            if p in out and same(C.hira(C.reading(out.replace(p, r, 1)) or '')) == same(H): out = out.replace(p, r, 1)
    return tts(out, H), chk == H


def tts(y, h):
    """十分 會念成 じゅうぶん，寫 10分 就對"""
    return re.sub('(?<![一二三四五六七八九百千])十分', '10分', y) if 'じゅっぷん' in h else y


def ask_say():
    """考卷上大半是假名，直接拿去合成聲音會念錯、重音也不對：請 GPT 寫成平常的寫法，念法跟原來一模一樣的才用"""
    S, need = json.load(open(SAYF, encoding='utf-8')) if os.path.exists(SAYF) else {}, {}
    pack('ja', lambda x, v, rate=0: '0' if x.get('word') else need.setdefault(C.plain(x['t']), x['t']) and '0', {})
    S = {k: v for k, v in S.items() if k in need}
    todo = [k for k in need if k not in S]
    print('要念的', len(need), '句，還沒改寫的', len(todo), flush=True)
    json.dump(S, open(SAYF, 'w', encoding='utf-8', newline=''), ensure_ascii=False, indent=0, sort_keys=True)      # 用不到的句子順便拿掉
    H = '''把下面每一句日文改寫成日本人平常的寫法：平常會寫漢字的就寫漢字，外來語寫片假名，平常寫假名的（です、あります、ください、いつも、とても…）就留著假名。
只改寫法，一個字都不能多、不能少、不能換，念出來要跟原來一模一樣。人名用最常見的漢字。原本的標點照留。
每一句輸出一行：編號｜改寫好的句子。不要別的字。
'''
    def one(ks):
        q = H + '\n' + '\n'.join(f'{i + 1}｜{C.plain(need[k])}' + (f'（念 {C.kana(need[k])}）' if '[' in need[k] else '') for i, k in enumerate(ks))
        f = f'{W}q/y_{sha(q)[:8]}'
        if not os.path.exists(f + '.a'):
            open(f + '.q', 'w', encoding='utf-8').write(q)
            subprocess.run(['python', ASK, 'gpt', f + '.q', f + '.a'], capture_output=True, creationflags=0x08000000)
        out = {}
        for l in (open(f + '.a', encoding='utf-8').read() if os.path.exists(f + '.a') else '').splitlines():
            m = re.match(r'\s*(\d+)\s*[｜|]\s*(.+)', l)
            if m and 0 < int(m[1]) <= len(ks): out[ks[int(m[1]) - 1]] = re.sub(r'（念 .*?）|\s', '', m[2])
        return out
    no, fix = [], []
    with cf.ThreadPoolExecutor(int(os.environ.get('N', 6))) as ex:
        for out in ex.map(one, [todo[a:a + 60] for a in range(0, len(todo), 60)]):
            for k, y in out.items():
                h = C.hira(kana(need[k])); name = re.findall('[ァ-ヶー]{2,}', need[k])
                if same(h) == same(C.reading(y) or '') and all(w in y for w in name): S[k] = tts(y, h); continue
                m, ok = mend(need[k], y)
                if ok: S[k] = m; fix.append((k, y, m))
                else: no.append((k, y, m))
            json.dump(S, open(SAYF, 'w', encoding='utf-8', newline=''), ensure_ascii=False, indent=0, sort_keys=True)
    print('改好', len(S), '句，其中換回幾個假名的', len(fix), '；念法還是對不上、要看一下的', len(no))
    for k, y, m in no: print(' ✗', need[k], '→', y, '→', m, '　斷詞念', C.reading(m))
    for k, y, m in fix: print('  ', y, '→', m)


# ---------- 打包 ----------
NARR, WHO, SLOW = 'of', {'f': 'f2', 'm': 'm'}, -8                         # 出題的人聲音低一點、慢一點，跟對話裡的女生分得出來；對話比平常慢一點，跟真的考試差不多


# 單字的羅馬拼音：照規則轉會不對的（は 單獨一個會變成 wa），還有長的要分開寫才看得懂的
RO = dict(x.split('=') for x in 'は=ha|または=matawa|じつは=jitsuwa|すう=suu|おはようございます=ohayō gozaimasu|ありがとうございます=arigatō gozaimasu|おねがいします=onegai shimasu|よろしくおねがいします=yoroshiku onegai shimasu|ごちそうさまでした=gochisōsama deshita|しつれいします=shitsurei shimasu|おだいじに=odaiji ni|おめでとうございます=omedetō gozaimasu|どういたしまして=dō itashimashite|コピーする=kopī suru|おとこのこ=otoko no ko|おんなのこ=onna no ko'.split('|'))


def pack(lang, au, voices):
    """→ data/ja_n5.json 的內容。au(句子, 聲音, 語速) → 聲音代號；聽力的整題混成一個檔（tools/mix.py）"""
    import mix
    D, kd = json.load(open(SRC, encoding='utf-8')), json.load(open(KDS, encoding='utf-8'))
    pace = -3 if LV == 'n3' else SLOW
    PA = json.load(open(PAF, encoding='utf-8')) if os.path.exists(PAF) else {}
    SAY, gl, out = json.load(open(SAYF, encoding='utf-8')) if os.path.exists(SAYF) else {}, {}, {}      # 全部假名的句子，念的時候用平常的寫法才不會念錯

    def talk(t, v, rate=0):
        t = re.sub('[「」]', '', re.sub(r'(^|(?<= ))[A-D](?=「)', '', t)) if re.search('[A-D]「', t) else t
        t = t.replace('{', '').replace('}', ''); s = SAY.get(C.plain(t))
        return au({'t': t, **({'say': s} if s else {}), 'r': C.romaji(spell(t))}, v, rate)

    def put(s, fill=()):
        """一句：每一塊的中文換成 gl 的第幾個"""
        def one(m):
            n = '１２３４'.find(m[1].strip()) if m[1].strip() else 0
            return fill[n] if n < len(fill) else ''
        g = []
        for w, z in zip(words_of(s['t']), s['g']):
            w = re.sub(r'（([１-４　 ]*)）', one, w.replace('{', '').replace('}', ''))
            w = re.sub(r'^(?:[A-D](?=「))?[「『（]*|[、。？！」』）…]+$', '', w)
            t, y = C.plain(w), C.kana(w)
            g.append(gl.setdefault((t, y if y != t else '', z, 1), len(gl)))
        return {k: v for k, v in {'t': s['t'], 'zh': s['zh'], 'g': g, 'p': s.get('p'), 'v': s.get('v')}.items() if v is not None}

    def seq(parts):
        """[(第幾段, 第幾句, 聲音, 前面停幾秒)] → 混成一個檔"""
        return mix.line(lang, [['v', [i, j], [h], g, '', 'studio'] for i, j, h, g in parts], voices)

    def pick(x, q, j, o):
        """選項的順序：答案放在 q['p'] 那一格，其他的照代號打亂"""
        rest = [i for i in order(x, len(o), '', j) if i]
        rest.insert(q['at'], 0)
        return rest
    for n, x in enumerate(D['items']):
        k = x['k']; v = 'fm'[int(sha(x['id']), 16) % 2]
        if k == 'narabe':
            od = order(x, 4)
            if od == [0, 1, 2, 3]: od = [2, 0, 3, 1]
            s = put({'t': full(x), 'g': x['g'], 'zh': x['zh']})
            y = {'pre': x['pre'], 'post': x['post'], 'o': [x['s'][i] for i in od], 'seq': [od.index(i) for i in range(4)], 'star': x['star'], **s, 'why': x['why'], 'au': talk(full(x), v, -4)}
            y['a'] = y['seq'][x['star'] - 1]
        elif k == 'youho':                                                 # u：用對的那一句，對完答案每個字點得開
            od = pick(x, x, 0, x['o'])
            y = {**put({'t': x['t'], 'g': [x['zh']], 'zh': x['zh']}), 'zh': f"{x['j']}：{x['zh']}" if x['j'] != x['t'] else x['zh'], 'u': put(x['u']), 'o': [x['o'][i] for i in od], 'oz': [x['oz'][i] for i in od], 'a': od.index(0), 'why': [x['why'][i] for i in od], 'au': talk(x['u']['t'], v, -4)}
        elif 'q' in x:
            ans = [q['o'][0] for q in x['q']]
            y = {'x': [put(s, ans if k == 'tanbun' else ()) for s in x['x']], 'q': []}
            for key in ('title', 'tz', 'kind', 'kz'):
                if x.get(key): y[key] = x[key]
            if 'tb' in x: y['tb'] = {**x['tb'], 'note': [put(s) for s in x['tb']['note']]}
            for j, q in qs(x):
                od = pick(x, q, j, q['o'])
                y['q'].append({**(put(q) if 't' in q else {}), 'o': [q['o'][i] for i in od], **({'oz': [q['oz'][i] for i in od]} if 'oz' in q else {}), 'a': od.index(0), 'why': [q['why'][i] for i in od]})
            t = [re.sub(r'（([１-４])）', lambda m: ans['１２３４'.index(m[1])], s['t']) for s in x['x']]
            y['rd'] = seq([(1, j, talk(s, v, -6), .3 if not j else .8 if x['x'][j].get('p') else .5) for j, s in enumerate(t)])
        elif k in ('kadai', 'point', 'gaiyo', 'hatsuwa', 'sokuji'):
            od = pick(x, x, 0, x['o'])
            y = {'o': [x['o'][i] for i in od], 'oz': [x['oz'][i] for i in od], 'a': od.index(0), 'why': [x['why'][i] for i in od]}
            say = x.get('say'); say = say if isinstance(say, list) else [say] if say else []
            P = []
            if 'sit' in x: y['sit'] = put(x['sit']); P.append((0, 0, talk(x['sit']['t'], NARR), .2))
            if 'ask' in x:
                y['ask'] = put(x['ask'])
                if k != 'gaiyo': P.append((0, 1, talk(x['ask']['t'], NARR), .5))
            for j, s in enumerate(say): P.append((1, j, talk(s['t'], WHO[s['v']], pace), 1.1 if not j and P else .2 if not j else .42))
            if say: y['say'] = [put(s) for s in say] if k in ('kadai', 'point', 'gaiyo') else put(say[0])
            if 'ask' in x: P.append((2, 0, talk(x['ask']['t'], NARR), 1.1))
            if k in ('hatsuwa', 'sokuji', 'gaiyo'):
                me = 'narr' if k == 'gaiyo' else x['v'] if k == 'hatsuwa' else {'f': 'm', 'm': 'f'}[say[0]['v']]      # 回答的是另一個人
                for j, o in enumerate(y['o']):
                    P += [(3, j, talk('一[いち]。 二[に]。 三[さん]。 四[よん]。'.split()[j], NARR), 1.0 if not j else .9), (3, j, talk(o, NARR if me == 'narr' else WHO[me], pace), .3)]
            y['mix'] = seq(P)
            if x.get('pic'): y['pic'], y['pa'] = pic_of(x), PA.get(x['id'], [50, 20])      # 箭頭的尖端：從左邊、從上面算起的百分比
        else:
            od = pick(x, x, 0, x['o']); one = len(x['why']) == 1
            y = {**put(x, x['o']), 'o': [x['o'][i] for i in od], **({'oz': [x['oz'][i] for i in od]} if 'oz' in x else {}), 'a': od.index(0), 'why': x['why'] if one else [x['why'][i] for i in od], 'au': talk(full(x), v, -4)}
        out[x['id']] = {'id': x['id'], 'k': k, **y}
    ws = []                                                                # 會考的字：i 記錄用的代號、a 單字的聲音、x 例句（at 是第幾塊）
    many = [x['w'] for s in sets() for x in s['ws']]
    for s in sets():
        o = []
        for x in s['ws']:
            w = x['w'].strip('～'); y = {'i': x['w'] if many.count(x['w']) == 1 else f"{x['w']}:{x['k']}", 't': x['t'], 'zh': x['zh'], 'r': RO.get(x['k']) or C.romaji(C.plain(x['k'].strip('～')))}
            for k in ('j', 'n', 'no', 'l'):
                if x.get(k): y[k] = x[k]
            y['a'] = au({'word': 1, 't': x['k'].strip('～'), 'say': x.get('say') or (w if C.hira(C.reading(w) or '') == C.hira(x['k'].strip('～')) else x['k'].strip('～')), 'r': y['r']}, x.get('voice', 'f'))
            if 'ex' in x:
                e = x['ex']; p = put(e)
                y['x'] = {'t': p['t'], 'zh': p['zh'], 'g': p['g'], 'at': e['at'], 'a': talk(e['t'], WHO[e['v']] if e['rate'] == 'SLOW' else e['v'], SLOW if e['rate'] == 'SLOW' else e['rate'])}
            o.append(y)
        ws.append({'id': s['id'], 't': s['t'], 'ws': o})
    for k in kd['kinds']:
        if LV == 'n3':
            k['ns'] = 1
            k['kj'] = ''.join(sorted(KJ | KJ4 | KJ3))
        elif LV != 'n5': k.update({'kj': ''.join(sorted(KJ | KJ4 if k['k'] in ('yomu1', 'yomu2', 'yomu3', 'joho') else KJ))} if k['sec'] < 2 else {}, **({'ns': 1} if k['k'] in ('yomu1', 'yomu2', 'yomu3', 'joho') else {}))      # kj：考卷上不標假名的漢字；ns：詞和詞中間不空格
        k['r'] = dict(tanbun=1, yomu1=3, yomu2=1, yomu3=1, gaiyo=3, joho=2 if LV == 'n5' else 1, kadai=4, point=4, hatsuwa=5, sokuji=6, onaji=8, youho=6, narabe=6).get(k['k'], 10)
        k['ex'] = D['ex'].get(k['k'])
    return {'lv': kd['lv'], 'secs': kd['secs'], 'kinds': kd['kinds'], 'items': out, 'drill': D['drill'], 'mock': D['mock'], 'words': ws, 'gl': [list(g) for g in gl]}


def pic_of(x):
    if x.get('art'): return x['art']
    return f"x{x['id'][1]}_" + x['id'].split('-', 2)[2].replace('-', '_') if x['id'][0] == 'n' else 'x5_' + x['id'].split('-', 1)[1].replace('-', '_')


def art():
    """看圖題用到的插圖"""
    old, out = LV, set()
    for lv in LEVELS:
        use(lv)
        if os.path.exists(SRC): out |= {pic_of(x) for x in load(['hatsuwa']).values()}
    use(old)
    return out


def gate():
    D = load(); b, w = lint(D); S = db()
    no = [i for i, x in D.items() if not all(m in S.get(key(x), {}) for m in MODELS)]
    bad = [i for i, x in D.items() if x['id'] not in ok4() and verdict(x, S)]
    J = json.load(open(SRC, encoding='utf-8')); used = [i for m in J['mock'] for ids in m.values() for i in ids] + [i for ids in J['drill'].values() for i in ids] + list(J['ex'].values())
    print(f'共 {len(D)} 題；寫法要改 {len(b)}；還沒兩個 AI 都做過 {len(no)}；做出來跟答案不一樣、或別的也通 {len(bad)}；重複用到 {len(used) - len(set(used))}；沒有的題目 {len(set(used) - set(D))}')
    print(' '.join((list(b) + no + bad)[:12]))
    L = lint_words(); print(f"會考的字 {sum(len(s['ws']) for s in sets())} 個；要改 {len(L)}"); [print('  ✗', *x) for x in L[:20]]


OK = {                                                                    # 看過、確定題目沒問題的（AI 看錯了）
    'yomi-10-0', 'yomi-10-2',                                             # 九月只念 くがつ、九時只念 くじ，きゅうがつ、きゅうじ 不對
    'kaki-5-11', 'bunpo-3-9', 'bunpo-3-11', 'narabe-3-6', 'joho-1-0',     # 有一個 AI 選錯：ノード、二千円で でした、六時半に に、を 放在 ★、九百圓以下選了 950
    'yomu2-1-0',                                                          # 沒有直接寫原因，要從「下個月開始爸爸六點就上班、我想自己做便當」推出來，這就是要考的
    'bun-0-8', 'bun-2-1', 'bun-2-5', 'bun-2-9',                           # 說日期講兩次、顏色接在 おなじ 後面怪：是為了看得出答案，日本人會這樣講
}


def ok4():
    """N4 起看過沒問題的寫在 tools/exam_ok.txt：一行一題，代號 理由"""
    f = os.path.join(C.ROOT, 'tools', 'exam_ok.txt')
    return OK | ({l.split()[0] for l in open(f, encoding='utf-8') if l.strip() and l[0] != '#'} if os.path.exists(f) else set())


use('n5')
if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] in LEVELS: use(a.pop(0))
    D = load([k for k in a if k in KINDS] or KINDS); cmd = a[0] if a else ''
    if cmd == 'lint':
        b, w = lint(D); print(len(D), '題，要改', len(b), '題，再看', len(w), '題')
        for x in lint_words(): print('✗ 單字', *x)
        for i, m in b.items(): print('✗', i, '；'.join(m)[:300])
        if '-w' in a:
            for i, m in w.items(): print('？', i, '；'.join(m)[:300])
    elif cmd == 'solve': solve(a[1], D, [k for k in a if k in KINDS] or KINDS)
    elif cmd == 'why': ask_why(D, [k for k in a if k in KINDS] or KINDS)
    elif cmd == 'say': ask_say()
    elif cmd == 'gate': gate()
    elif cmd == 'show':
        S, n = db(), 0
        for i, x in D.items():
            v = verdict(x, S)
            if v:
                n += 1; print(f"\n{i} {x.get('w') or x.get('p') or ''}｜{brief(x)[:420]}")
                for j, q in qs(x): print('   ', j + 1 if 'q' in x else '', '／'.join(map(C.plain, x['s'] if x['k'] == 'narabe' else q['o'])))
                for m, j, t in v: print(f'   {m} 第{j + 1}小題 {t}' if 'q' in x else f'   {m} {t}')
        print('\n有問題的', n, '題，共', len(D))
