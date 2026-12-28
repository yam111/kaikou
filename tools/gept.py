# 全民英檢的題目：檢查、請別的 AI 不看答案做一次、打包。題目在 content/en/gept1.json（初級）、gept2.json（中級），寫法和出題順序看 content/EXAM.md。
# 前面加哪一級：python tools/gept.py g2 lint（不寫＝g1）
#   python tools/gept.py lint [-w]                寫法、選項、一塊一塊的中文、圖有沒有；-w 連字表外面的字也列
#   python tools/gept.py solve gpt|haiku|sonnet   不給答案，請這個 AI 自己做一次，再說別的答案通不通、英文自不自然
#   python tools/gept.py show                     做出來跟答案不一樣的、說別的也通的、說英文不自然的
#   python tools/gept.py why [題型…]              請 GPT 看中文和說明有沒有寫錯（印出來自己看）
#   python tools/gept.py gate                     上線前要全部是 0
# 每個 AI 做過的記在 tools/gept_seen.json（題目的英文改一個字就要重問）。日檢的在 exam.py，寫法很像，不一樣的地方是這裡多了寫作和口說。
# 句子的寫法：一塊一塊用空格分開，同一塊裡的字用 _ 黏著（the_station、look_for），g 一塊一個中文。答案永遠寫第一個，打包的時候才打亂。
import collections, hashlib, json, os, random, re, subprocess, sys, time, concurrent.futures as cf
import course as C

DIR = os.path.join(C.ROOT, 'content', 'en')
SEEN = os.path.join(C.ROOT, 'tools', 'gept_seen.json')
LEVELS, LVN = ('g1', 'g2'), dict(g1='初級', g2='中級')
ASK = 'C:/tmp/lang_method/test/ask.py'
MODELS = ('gpt', 'haiku')                                                 # 有答案的，這兩個都要做過
ALL = dict(g1=['pic', 'qa', 'conv', 'talk', 'vocab', 'cloze', 'read', 'rewrite', 'combine', 'order', 'essay', 'repeat', 'aloud1', 'aloud2', 'reply'],
           g2=['pic', 'qa', 'conv', 'mono', 'vocab', 'cloze', 'read', 'trans', 'comp', 'aloud2', 'reply', 'reply2', 'photo'])
NAME = dict(pic='看圖，聽問題和幾句話，選跟圖一樣的', qa='聽一句，選最合適的回答', conv='聽對話，回答問題', talk='聽一小段話，選圖', mono='聽一段話，回答問題', vocab='選一個最合適的字', cloze='短文填空', read='讀短文，回答問題', rewrite='改寫句子', combine='兩句合成一句', order='把字排成一句', essay='看三張圖寫一段',
            trans='把一段中文翻成英文', comp='照提示寫一篇作文', repeat='聽了跟著念', aloud1='看著念句子', aloud2='看著念一段', reply='聽問題，開口回答', reply2='聽問題，說說看法（30 秒）', photo='看著圖講一段話')
EAR, PICK = ('pic', 'qa', 'conv', 'talk', 'mono'), ('pic', 'qa', 'conv', 'talk', 'mono', 'vocab', 'cloze', 'read')
WRITE, SAY = ('rewrite', 'combine', 'order'), ('repeat', 'aloud1', 'aloud2', 'reply', 'essay', 'trans', 'comp', 'reply2', 'photo')      # SAY：沒有對錯可以選的，只請 AI 說英文自不自然
CARD = ('table', 'sign', 'clock', 'map', 'bars')


def use(lv):
    """換一級：題目、題型說明、單字都換成那一級的檔案"""
    global LV, SRC, KIND, WORDS, W, KINDS, _w
    J = lambda s: os.path.join(DIR, f'gept{lv[1]}{s}.json')
    LV, SRC, KIND, WORDS, KINDS, _w = lv, J(''), J('_kinds'), J('_words'), ALL[lv], None
    W = 'C:/tmp/kaikou/%s/' % dict(g1='gept').get(lv, lv)                 # 問 AI 的題目和回答放這裡


opts = lambda k: 3 if LV == 'g1' and k in EAR else 4                      # 初級的聽力三選一，其他都四選一
BL, NO = re.compile(r'（([１-５　 ]*)）'), '１２３４５'
sha = lambda s: hashlib.sha1(s.encode()).hexdigest()
plain = lambda t: re.sub(r' (?=[.,?!])', '', t.replace('_', ' '))
flat = lambda t: re.sub(r'\s+', ' ', re.sub(r"[^a-z0-9' ]", ' ', plain(t).lower().replace('’', "'"))).strip()


def load(kinds=None):
    kinds = kinds or KINDS
    return {x['id']: x for x in json.load(open(SRC, encoding='utf-8'))['items'] if x['k'] in kinds}


def order(x, n, salt='', j=0):
    """選項打亂的順序：[原本第幾個, …]，每一題固定"""
    r = random.Random(sha(f"{x['id']}|{j}|{salt}")); o = list(range(n)); r.shuffle(o); return o


def qs(x):
    """這一題裡的小題：[(第幾小題, 題目 dict)]"""
    return list(enumerate(x['q'])) if 'q' in x and x['k'] != 'photo' else [(0, x)]


def full(x):
    """單句的題目把答案放回去"""
    return BL.sub(lambda m: x['o'][0], x['t'])


def sents(x):
    """每一個有 t/g/zh 的句子"""
    out, k = [], x['k']
    if isinstance(x.get('ask'), dict): out.append(x['ask'])
    s = x.get('say'); out += s if isinstance(s, list) else [s] if s else []
    out += x.get('x', []) + [s for p in x.get('ps', []) for s in p['x']] + [q for q in x.get('q', []) if 't' in q]
    if k == 'combine': out += x['s']
    if k == 'reply': out += x['a']
    if k == 'reply2': out += [s for a in x['a'] for s in a]
    if k == 'photo': out += [s for q in x['q'] for s in q['a']]
    if 't' in x: out.append(x)
    if 'ag' in x: out.append({'t': x['a'][0], 'g': x['ag'], 'zh': x['az']})
    return out


def words_of(t):
    return [w for w in t.split(' ') if re.search(r'\w', w) or BL.search(w)]


# ---------- 有沒有超出字表 ----------
IRR = dict(x.split('=') for x in """am=be is=be are=be was=be were=be been=be did=do done=do does=do went=go gone=go had=have has=have made=make said=say told=tell took=take taken=take got=get gotten=get gave=give given=give came=come saw=see seen=see knew=know known=know thought=think found=find left=leave felt=feel kept=keep met=meet paid=pay sent=send spent=spend bought=buy brought=bring taught=teach caught=catch broke=break broken=break chose=choose chosen=choose drank=drink drunk=drink drove=drive driven=drive ate=eat eaten=eat fell=fall fallen=fall forgot=forget forgotten=forget grew=grow grown=grow heard=hear held=hold hid=hide hidden=hide lost=lose ran=run rode=ride ridden=ride rang=ring rose=rise sang=sing sung=sing sat=sit slept=sleep spoke=speak spoken=speak stood=stand stole=steal stolen=steal swam=swim threw=throw thrown=throw understood=understand woke=wake wore=wear worn=wear won=win wrote=write written=write built=build began=begin begun=begin became=become blew=blow drew=draw drawn=draw flew=fly flown=fly lent=lend led=lead meant=mean sold=sell shook=shake shone=shine shot=shoot showed=show shown=show men=man women=woman children=child feet=foot teeth=tooth mice=mouse people=person better=good best=good worse=bad worst=bad more=many most=many less=little least=little me=i my=i mine=i him=he his=he her=she hers=she its=it us=we our=we ours=we them=they their=they theirs=they your=you yours=you myself=i himself=he herself=she itself=it themselves=they yourself=you ourselves=we an=a these=this those=that could=can would=will might=may leaves=leaf knives=knife wives=wife lives=life shelves=shelf loaves=loaf dying=die lying=lie tying=tie further=far cannot=can won=will ca=can wo=will
arose=arise arisen=arise awoke=awake awoken=awake bore=bear born=bear borne=bear beaten=beat bent=bend bound=bind bit=bite bitten=bite bled=bleed bred=breed clung=cling crept=creep dealt=deal dug=dig dreamt=dream fed=feed fought=fight fled=flee forbade=forbid forbidden=forbid forgave=forgive forgiven=forgive froze=freeze frozen=freeze ground=grind hung=hang knelt=kneel laid=lay lain=lie leapt=leap learnt=learn lit=light mistook=mistake mistaken=mistake misunderstood=misunderstand overcame=overcome overslept=oversleep proven=prove sank=sink sunk=sink sewn=sew shrank=shrink shrunk=shrink slid=slide sought=seek sped=speed spelt=spell spun=spin sprang=spring sprung=spring stuck=stick stung=sting struck=strike swept=sweep swollen=swell swore=swear sworn=swear swung=swing tore=tear torn=tear undid=undo undone=undo wept=weep withdrew=withdraw withdrawn=withdraw wound=wind woken=wake
wolves=wolf halves=half thieves=thief scarves=scarf calves=calf geese=goose oxen=ox selves=self whose=who whom=who""".split())
_w = None


def base(w):
    """一個字可能的原形"""
    out = [w, IRR.get(w, w)]
    for a, b in (('ies', 'y'), ('es', ''), ('es', 'e'), ('s', ''), ('ied', 'y'), ('ed', ''), ('ed', 'e'), ('ing', ''), ('ing', 'e'), ('ier', 'y'), ('iest', 'y'), ('er', ''), ('er', 'e'), ('est', ''), ('est', 'e'), ('ily', 'y'), ('ly', ''), ('ly', 'le'), ("n't", ''), ("'s", ''), ("'re", ''), ("'ll", ''), ("'ve", ''), ("'d", ''), ("'m", '')):
        if w.endswith(a) and len(w) > len(a) + 1:
            s = w[:-len(a)] + b; out.append(s); out.append(IRR.get(s, s))
            if len(s) > 3 and s[-1] == s[-2]: out.append(s[:-1])
    return out + [IRR.get(y[2:], y[2:]) for y in out if y.startswith('un') and len(y) > 5]


def far(t):
    """這一句裡不在官方字表上的字（名字、數字不算）"""
    global _w
    if _w is None:
        _w = set()
        for lv in LEVELS[:LEVELS.index(LV) + 1]:                          # 中級的題目，初級的字也都能用
            f = os.path.join(DIR, f'gept{lv[1]}_words.json'); J = json.load(open(f if os.path.exists(f) else W + 'words.json', encoding='utf-8'))
            _w |= {y for w in ([x['w'] for s in J['sets'] for x in s['ws']] if 'sets' in J else J) for y in [w.lower(), *re.split(r'[^a-z\']+', w.lower())]}
    out, ws = [], re.findall(r"[A-Za-z][A-Za-z'’]*", plain(t)); head = True
    for w, m in zip(ws, re.finditer(r"[A-Za-z][A-Za-z'’]*", plain(t))):
        head = m.start() == 0 or re.search(r'[.?!:"“]\s*$', plain(t)[:m.start()])
        if w[0].isupper() and not head: continue
        if not any(b in _w for b in base(w.lower().replace('’', "'"))): out.append(w)
    return out


# ---------- 寫法 ----------
count = lambda ss: sum(len(flat(s['t']).split()) for s in ss)
LEN = dict(conv=(42, 86), mono=(46, 84), cloze=(88, 132), trans=(48, 92), comp=(108, 140))


def lint(D):
    ART = json.load(open(os.path.join(C.ROOT, 'tools', 'ills', 'made.json'), encoding='utf-8'))
    bad, warn = {}, {}
    B = lambda i, m: bad.setdefault(i, []).append(m); Q = lambda i, m: warn.setdefault(i, []).append(m)
    for i, x in D.items():
        k = x['k']
        for j, q in qs(x):
            if k in PICK:
                n = opts(k); o = x['pics'] if k == 'talk' else q.get('o', [])
                if len(o) != n or len({flat(y) for y in o}) != n: B(i, f'選項要 {n} 個、不能一樣：{o}')
                if len(q.get('why', [])) != n: B(i, f"說明 {len(q.get('why', []))} 個")
                if not 0 <= q.get('at', -1) < n: B(i, '沒有寫答案放第幾格')
                if k != 'vocab' and len(q.get('oz', [])) != n: B(i, '選項的中文不夠')
                ln = [len(plain(y)) for y in o]
                if k in ('conv', 'mono', 'read') and ln[0] > 1.6 * max(ln[1:]): Q(i, f'答案比別的長很多：{o}')
        for s in sents(x):
            t = s['t']
            if '  ' in t or t != t.strip(): B(i, '多了空格：' + t)
            if len(words_of(t)) != len(s.get('g', [])): B(i, f"中文 {len(s.get('g', []))} 塊、句子 {len(words_of(t))} 塊：{t}｜{s.get('g')}")
            if not s.get('zh'): B(i, '沒有中文：' + t)
            if any(not str(z).strip() for z in s.get('g', [])): B(i, '有一塊的中文是空的：' + t)
            if re.search('[，。？！；：]', BL.sub('', t)): B(i, '英文裡有中文標點：' + t)
        if k == 'vocab':
            if len(BL.findall(x['t'])) != 1: B(i, '空格不是一個')
            if x.get('w') and flat(x['w']) not in base(flat(x['o'][0])) + [flat(x['o'][0])]: Q(i, f"要考的是 {x['w']}，答案寫 {x['o'][0]}")
        if k == 'cloze':
            s = ' '.join(y['t'] for y in x['x'])
            m = 4 if LV == 'g1' else 5
            if [s.count(f'（{c}）') for c in NO[:m]] != [1] * m or len(x['q']) != m: B(i, f'{m} 個空格沒有對上')
        if k == 'read' and len(x['q']) != 3: B(i, f"要三小題，有 {len(x['q'])} 題")
        if k in ('rewrite', 'combine'):
            a, _, b = x['cue'].partition('____')
            if x['cue'].count('____') != 1: B(i, '提示裡要剛好一條底線：' + x['cue'])
            for y in x['a']:
                if not (flat(y).startswith(flat(a)) and flat(y).endswith(flat(b))): B(i, f"答案跟提示對不上：{x['cue']}｜{y}")
                if not re.search(r'[.?!]$', y): B(i, '答案沒有句尾的標點：' + y)
        if k == 'order':
            for y in [x['s'], *x.get('alt', [])]:
                if isinstance(y, str): y = [y]
                if sorted(map(flat, y)) != sorted(map(flat, x['s'])): B(i, f'排法用的字不一樣：{y}')
            if flat(' '.join([x['pre'], *x['s'], x['post']])) != flat(x['t']): B(i, f"排起來不是那一句：{x['pre']} {x['s']} {x['post']}｜{x['t']}")
            if not 4 <= len(x['s']) <= 6: B(i, f"要 4～6 塊，有 {len(x['s'])} 塊")
        if k == 'essay':
            if not len(x['pics']) == len(x['pz']) == len(x['hint']) == len(x['kw']) == 3: B(i, '三張圖沒有對上')
            n = sum(len(flat(s['t']).split()) for s in x['x'])
            if not 44 <= n <= 66: Q(i, f'範文 {n} 個字')
        if k == 'aloud2':
            n = sum(len(flat(s['t']).split()) for s in x['x'])
            if not ((45, 75) if LV == 'g1' else (72, 100))[0] <= n <= ((45, 75) if LV == 'g1' else (72, 100))[1]: Q(i, f'短文 {n} 個字')
        if k == 'repeat' and not 4 <= len(flat(x['t']).split()) <= 11: Q(i, f"{len(flat(x['t']).split())} 個字：{x['t']}")
        if k in ('reply', 'reply2') and len(x['a']) != 2: B(i, '要兩個範例回答')
        if k in LEN and LV != 'g1':
            a, b = LEN[k]; n = count(x['x'] if 'x' in x else x['say'])
            if not a <= n <= b: Q(i, f'{n} 個字，要 {a}～{b}')
        if k == 'read' and LV != 'g1':
            n = [count(p['x']) + sum(len(flat(str(c)).split()) for r in p.get('tb', {}).get('rows', []) for c in r) for p in x['ps']]
            if len(n) == 1 and not 130 <= n[0] <= 205 or len(n) == 2 and (min(n) < 55 or max(n) > 145 or sum(n) < 140) or len(n) > 2: Q(i, f'文章 {n} 個字')
        if k == 'trans':
            for s in x['x']:
                if not 1 <= len(s.get('alt', [])) <= 5: B(i, f"別種寫法 {len(s.get('alt', []))} 個：{s['t']}")
                if len({opened(t) for t in [s['t'], *s.get('alt', [])]}) != 1 + len(s.get('alt', [])): B(i, '兩種寫法一樣：' + s['t'])
                if not s.get('pt'): B(i, '沒有寫哪裡容易錯：' + s['t'])
                if any(set(flat(w).split()) <= set(flat(s['t']).split()) for w in s.get('w', [])): B(i, f"當錯的那一塊句子裡就有：{s['w']}｜{s['t']}")
        if k == 'comp':
            if x['form'] not in ('作文', 'email') or len(x['pts']) != 2 or len(x['hint']) != 2 or len(x['use']) != 3: B(i, '題目的格式不對')
            if {s.get('n') for s in x['x']} - {0, 1, 2} or not {1, 2} <= {s.get('n') for s in x['x']}: B(i, '沒有寫每一句在講哪一件事')
            if not 8 <= len(x['x']) <= 12: Q(i, f"範文 {len(x['x'])} 句")
            for a, _ in x['use']:
                if not all(w in flat(' '.join(s['t'] for s in x['x'])).split() for w in flat(re.sub('…|\\.\\.\\.', ' ', a)).split()): Q(i, '句型不是從範文裡拿的：' + a)
        if k == 'reply2':
            for a in x['a']:
                if not 40 <= count(a) <= 64: Q(i, f'回答 {count(a)} 個字')
                if any(s.get('r') not in ('先回答', '原因', '例子', '收尾') for s in a) or a[0].get('r') != '先回答': B(i, f"每一句在做什麼不對：{[s.get('r') for s in a]}")
        if k == 'reply' and LV != 'g1' and not (8 <= count(x['a'][:1]) <= 20 and 19 <= count(x['a'][1:]) <= 34): Q(i, f"回答 {count(x['a'][:1])}、{count(x['a'][1:])} 個字")
        if k == 'photo':
            if len(x['q']) != 3 or not 5 <= len(x['hint']) <= 8: B(i, '要三個問題、六個字')
            n = sum(count(q['a']) for q in x['q'])
            if not 74 <= n <= 112: Q(i, f'三題的回答一共 {n} 個字')
        for p in ([x['img']] if x.get('img') else []) + (x['pics'] if k == 'talk' else []):
            if p not in ART: B(i, '沒有這張圖 ' + p)
        if k == 'pic' and ('img' in x) == ('card' in x): B(i, '圖和卡片要剛好有一個')
        if 'card' in x and x['card']['c'] not in CARD: B(i, '沒有這種卡片 ' + x['card']['c'])
        zh = json.dumps([[s.get('zh'), s.get('g')] for s in sents(x)] + [[q.get('why'), q.get('oz')] for _, q in qs(x)] + [x.get(y) for y in ('how', 'sit', 'pz', 'tip', 'tz', 'pts', 'hint', 'use')] + [[s.get('pt') for s in x['x']] if k == 'trans' else [[q['zh'], q['tip']] for q in x['q']] if k == 'photo' else ''], ensure_ascii=False)
        sm = set(zh) & C.SIMP
        if sm: Q(i, '簡體字 ' + ''.join(sm))
        out = sorted({w for t in [s['t'] for s in sents(x)] + [o for _, q in qs(x) for o in q.get('o', [])] for w in far(t)})
        if out: Q(i, '字表外面的字 ' + ' '.join(out))
    return bad, warn


# ---------- 請別的 AI 做一次 ----------
HEAD = '''你是美國人，在台灣教英文，也是全民英檢%s的審題老師。下面 %d 題請你自己作答，再審題。答案我沒有寫，不要猜我想要哪一個，照英文對不對來選。
每一題輸出一行，用 ｜ 分開五格，不要別的字：
%s
'''
ROW = dict(pick='題號｜你的答案（選項的代號）｜還有哪些選項也說得通（美國人看了也會接受的才寫代號，都不通寫 無）｜英文自然嗎（把答案放進去以後，2＝自然、1＝有點怪、0＝沒有人這樣講）｜哪裡有問題（題目本身有問題、看不出答案、英文怪在哪、怎麼改；沒有就寫 無）',
           write='題號｜你寫的整句（完整的一句，含大小寫和標點）｜還有哪些寫法也完全符合題目的指示（整句寫出來，用 ／ 分開，沒有寫 無）｜題目給的英文自然嗎（2、1、0）｜哪裡有問題（指示看不懂、照提示寫不出來、英文怪在哪；沒有就寫 無）',
           order='題號｜你排的整句｜還有哪些排法也對（每一塊都要用到，整句寫出來，用 ／ 分開，沒有寫 無）｜排好的句子自然嗎（2、1、0）｜哪裡有問題（沒有就寫 無）',
           say='題號｜無｜無｜英文自然嗎（美國人真的會這樣講、這樣寫是 2，有點怪 1，不會這樣講 0）｜哪裡有問題（文法、用字、答非所問、念起來拗口；怎麼改；沒有就寫 無）')
ASKQ = dict(pic='這是聽力題的稿子，圖用文字寫出來。看圖，選跟圖一樣的那一句。', qa='聽力題：一個人說了這一句，選最合適的回答。', conv='聽力題的稿子，讀完對話答題。', talk='聽力題的稿子，三個選項是三張圖（用文字寫出來）。', vocab='（　）放哪一個最合適。', cloze='每個空格各答一題，題號照我寫的。', read='讀文章答題。',
            rewrite='照指示改寫句子，寫出來的整句要接得上「提示」裡已經給的字。', combine='照指示把兩句合成一句，整句要接得上「提示」裡已經給的字。', order='把每一塊都用上，排成一句。前面、後面已經給的字不能動。',
            mono='聽力題的稿子，一個人講一段話，讀完答題。', trans='考寫作「中譯英」：每一句先寫中文，再寫標準答案和別種也算對的寫法。每一種寫法都要看：文法對不對、意思跟中文一不一樣、美國人會不會這樣寫。有一種不對就不能給 2。', comp='考寫作「英文作文」的範文，學生程度是中級。看文法、用字、有沒有照題目寫。',
            reply2='考口說「回答問題」（30 秒）：第一行是問題，下面兩段是兩個範例回答，各自獨立。', photo='考口說「看圖敘述」：先寫圖裡有什麼，再寫三個中文問題和範例回答。講圖的句子要跟圖一樣。',
            essay='看圖寫作的範文，學生程度是初級。', repeat='考口說「聽了跟著念」的句子。', aloud1='考口說「看著念」的句子。', aloud2='考口說「看著念」的短文。', reply='考口說「回答問題」：第一行是問題，下面兩行是兩個範例回答，各自獨立。')
AB = 'ABCD'
FORM = lambda k: 'order' if k == 'order' else 'write' if k in WRITE else 'say' if k in SAY else 'pick'
_art = None


def scene(n):
    """現成的圖畫了什麼（請 AI 做題的時候用文字講給它聽）"""
    global _art
    if _art is None: _art = json.load(open(os.path.join(C.ROOT, 'tools', 'ills', 'list.json'), encoding='utf-8'))
    return _art.get(n, {}).get('d', n)


def drawn(c):
    """程式畫的卡片，用文字寫出來"""
    k = c['c']
    if k == 'table': return f"a table titled \"{c['title']}\": " + ' ; '.join(' / '.join(map(str, r)) for r in [c['head'], *c['rows']])
    if k == 'sign': return 'a sign that says: ' + ' / '.join(c['lines'])
    if k == 'clock': return f"a clock showing {c['at']}" + (f", with the words \"{c['cap']}\"" if c.get('cap') else '')
    if k == 'map': return f"a map. {c['street']} runs left to right. Above the street, from left to right: {', '.join(c['top'])}. Below the street, from left to right: {', '.join(c['bottom'])}."
    return f"a bar chart titled \"{c['title']}\": " + ', '.join(f'{a} {b}' for a, b in c['rows'])


def page(p, zh=False):
    """一篇文章（便條、告示、表格…）寫成文字"""
    t = [f"[{p['form']}]"] + ([plain(p['title'])] if p.get('title') else []) + [plain(s['t']) + (f"　＝{s['zh']}" if zh else '') for s in p['x']]
    if p.get('tb'): t += [' / '.join(map(str, r)) for r in [p['tb']['head'], *p['tb']['rows']]]
    return '\n'.join(t)


def ask_text(x, j, q, salt):
    k = x['k']; who = lambda s: f"{dict(f='Woman', m='Man').get(s.get('v'), '')}: " if s.get('v') else ''
    J = lambda ss: '\n'.join(who(s) + plain(s['t']) for s in ss)
    card = f"考卷上印的：{drawn(x['card'])}\n" if k in ('conv', 'mono') and 'card' in x else ''
    if k in PICK:
        o = [scene(n) for n in x['pics']] if k == 'talk' else q['o']; od = order(x, len(o), salt, j)
        opt = ('\n' if max(map(len, o)) > 24 else '　').join(f'{AB[n]} {plain(o[m])}' for n, m in enumerate(od))
        if k == 'pic': b = f"圖：{drawn(x['card']) if 'card' in x else scene(x['img'])}\n問題：{plain(x['ask']['t'])}"
        elif k == 'qa': b = plain(x['say']['t'])
        elif k in ('conv', 'mono'): b = card + J(x['say']) + '\n問題：' + plain(x['ask']['t'])
        elif k == 'talk': b = '問題：' + plain(x['ask']['t']) + '\n' + J([{**s, 'v': ''} for s in x['say']])
        elif k == 'vocab': b = plain(x['t'])
        elif k == 'cloze': b = plain(x.get('title', '')) + '\n' + J(x['x']) + f'\n→ 空格（{NO[j]}）' if j == 0 else f'（同一篇）→ 空格（{NO[j]}）'
        else: b = ('\n\n'.join(page(p) for p in x['ps']) if j == 0 else '（同一篇）') + '\n問：' + plain(q['t'])
        return b + '\n' + opt, od
    if k == 'rewrite': return f"原句：{plain(x['t'])}\n指示：{x['how']}\n提示：{plain(x['cue'])}", None
    if k == 'combine': return f"1. {plain(x['s'][0]['t'])}　2. {plain(x['s'][1]['t'])}\n指示：{x['how']}\n提示：{plain(x['cue'])}", None
    if k == 'order': return f"{x['pre']} ＿＿＿ {x['post']}\n每一塊：{' / '.join(x['s'][m] for m in order(x, len(x['s']), salt))}", None
    if k == 'reply': return plain(x['ask']['t']) + ''.join('\n- ' + plain(a['t']) for a in x['a']), None
    if k == 'trans': return '\n'.join(f"中文：{s['zh']}\n  - " + '\n  - '.join(plain(t) for t in [s['t'], *s['alt']]) for s in x['x']), None
    if k == 'comp': return f"題目（{x['form']}）：{x['sit']}　要寫到：{'；'.join(x['pts'])}\n{plain(x['title'])}\n" + J(x['x']), None
    if k == 'reply2': return plain(x['ask']['t']) + ''.join('\n- ' + ' '.join(plain(s['t']) for s in a) for a in x['a']), None
    if k == 'photo': return '圖：' + scene(x['img']) + ''.join(f"\n{n + 1}. {q['zh']}　" + ' '.join(plain(s['t']) for s in q['a']) for n, q in enumerate(x['q'])), None
    if 'x' in x: return plain(x.get('title', '')) + '\n' + ' '.join(plain(s['t']) for s in x['x']), None
    return plain(x['t']), None


def key(x):
    """題目的指紋：只看英文。中文、說明、答案放第幾格改了，不用重問"""
    more = dict(trans=('title', 'pt', 'w'), comp=('pts', 'use', 'form'), reply2=('r',), photo=('title',)).get(x['k'], ())
    cut = lambda o: {k: cut(v) for k, v in o.items() if k not in ('id', 'k', 'g', 'zh', 'oz', 'why', 'at', 'p', 'hz', 'tz', 'lz', 'cz', 'fz', 'ag', 'az', 'ok', 'a' if 'cue' in o or 's' in o else '', 'alt' if x['k'] != 'trans' else '', 'pz', 'hint', 'kw', 'tip', 'v', 'n', 'sit', *more)} if isinstance(o, dict) else [cut(v) for v in o] if isinstance(o, list) else o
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
        n = dict(pic=16, conv=13, mono=13, talk=10, cloze=6, read=5, essay=8, aloud2=12, reply=24, qa=30, repeat=60, aloud1=50, trans=5, comp=6, reply2=10, photo=7).get(k, 24)
        jobs += [(k, xs[a:a + n]) for a in range(0, len(xs), n)]
    print(model, len(jobs), '份', sum(len(b) for _, b in jobs), '題', flush=True)

    def one(job):
        k, xs = job; txt, info, no = [], {}, 0
        for x in xs:
            for j, q in qs(x):
                no += 1; t, od = ask_text(x, j, q, model); info[no] = (x, j, od); txt.append(f'{no}. {t}')
        q = HEAD % (LVN[LV], no, ROW[FORM(k)]) + f'題型：{NAME[k]}。{ASKQ[k]}\n\n' + '\n\n'.join(txt)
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
        none = lambda s: s.strip('。 ') in ('無', '', '-', '没有', '沒有')
        for m, c in out.items():
            x, j, od = info[m]; note = '' if none(c[3]) else c[3]; nat = int(re.search(r'\d', c[2])[0]) if re.search(r'\d', c[2]) else -1
            if od is not None:
                a = re.search('[A-D]', c[0].upper()); ans = od[AB.index(a[0])] if a and AB.index(a[0]) < len(od) else -1
                also = [] if none(c[1]) else sorted({od[AB.index(y)] for y in re.findall('[A-D]', c[1].upper()) if AB.index(y) < len(od)} - {ans})
            else: ans, also = ('' if none(c[0]) else c[0]), ([] if none(c[1]) else [y.strip() for y in re.split('[／/]', c[1]) if y.strip()])
            res.setdefault(key(x), {})[j] = [ans, also, nat, note]
        return k, xs, res

    with cf.ThreadPoolExecutor(int(os.environ.get('N', 5))) as ex:
        for k, xs, res in ex.map(one, jobs):
            keep(model, res)
            print(k, len(xs), '題，回來', len(res), flush=True)


def fits(x, t):
    """這一句是不是已經列出來的答案之一"""
    ok = x['a'] + x.get('ok', []) if x['k'] != 'order' else [x['t']] + [' '.join([x['pre'], *y, x['post']]) for y in x.get('alt', [])]
    return opened(t) in map(opened, ok)


FULL = {"can't": 'can not', 'cannot': 'can not', "won't": 'will not', "shan't": 'shall not', "let's": 'let us', 'two': '2', 'three': '3', 'four': '4', 'five': '5', 'six': '6', 'seven': '7', 'eight': '8', 'nine': '9', 'ten': '10',
        'fifteen': '15', 'twenty': '20', 'thirty': '30', 'forty': '40', 'fifty': '50'}


def opened(t):
    """縮寫拆開、數字換成阿拉伯數字再比。跟 js/exwrite.js 的 open 一樣"""
    out = []
    for w in flat(t).split():
        if w not in FULL:
            w = re.sub(r"^(it|he|she|that|this|there|here|what|who|where|when|how|everything|everyone|somebody|nobody)'s$", r'\1 is', w)
            for a, b in (("n't", ' not'), ("'re", ' are'), ("'m", ' am'), ("'ll", ' will'), ("'ve", ' have')):
                w = re.sub(a + '$', b, w)
        out.append(FULL.get(w, w))
    return ' '.join(out)


def verdict(x, S):
    """這一題各個 AI 怎麼說：[(模型, 第幾小題, 什麼問題)]"""
    out, k = [], x['k']
    both = set() if k not in WRITE else set.intersection(*([{opened(t) for t in [v[0], *v[1]] if t} for r in S.get(key(x), {}).values() if (v := r.get('0'))] or [set()]))
    for m, r in S.get(key(x), {}).items():
        for j, q in qs(x):
            v = r.get(str(j))
            if not v: out.append((m, j, '沒答')); continue
            if k in PICK:
                o = x['pics'] if k == 'talk' else q['o']
                if v[0] != 0: out.append((m, j, f"選了 {plain(o[v[0]]) if v[0] >= 0 else '？'}　{v[3]}")); continue
                if v[1]: out.append((m, j, f"也通：{'、'.join(plain(o[a]) for a in v[1])}　{v[3]}")); continue
            elif k in WRITE:
                no = [t for n, t in enumerate(([v[0]] if v[0] else ['']) + v[1]) if t and not fits(x, t) and (n == 0 or opened(t) in both)]      # 換個說法也對的寫法一定很多，App 也說「別的寫法也可能對」：兩個 AI 都想到的才要收進答案
                if no: out.append((m, j, '寫的不在答案裡：' + ' ／ '.join(no) + (f'　{v[3]}' if v[3] else ''))); continue
            if v[2] < 2: out.append((m, j, f'英文 {v[2]} 分　{v[3]}'))
    return out


def brief(x):
    k = x['k']
    if k == 'pic': return (drawn(x['card']) if 'card' in x else x['img']) + '　' + plain(x['ask']['t'])
    if k == 'qa': return plain(x['say']['t'])
    if k in ('conv', 'talk', 'mono'): return (f"〔{drawn(x['card'])}〕" if 'card' in x else '') + plain(x['ask']['t']) + '　' + ' / '.join(s.get('v', '') + ' ' + plain(s['t']) for s in x['say'])
    if k in ('cloze', 'essay', 'aloud2'): return ' '.join(plain(s['t']) for s in x['x'])
    if k == 'read': return ' ‖ '.join(page(p).replace('\n', ' ') for p in x['ps'])
    if k in ('rewrite', 'combine'): return ' + '.join(plain(s['t']) for s in ([x] if k == 'rewrite' else x['s'])) + f"　【{x['how']}】{plain(x['cue'])}　答：{' ／ '.join(map(plain, x['a']))}"
    if k == 'order': return f"{x['pre']} [{' / '.join(x['s'])}] {x['post']}　答：{plain(x['t'])}"
    if k == 'reply': return plain(x['ask']['t']) + '　' + ' ‖ '.join(plain(a['t']) for a in x['a'])
    if k == 'trans': return ' ‖ '.join(f"{s['zh']} → " + ' ／ '.join(plain(t) for t in [s['t'], *s['alt']]) for s in x['x'])
    if k == 'comp': return x['sit'] + '　' + ' '.join(plain(s['t']) for s in x['x'])
    if k == 'reply2': return plain(x['ask']['t']) + '　' + ' ‖ '.join(' '.join(plain(s['t']) for s in a) for a in x['a'])
    if k == 'photo': return ' ‖ '.join(' '.join(plain(s['t']) for s in q['a']) for q in x['q'])
    return plain(x['t'])


def ask_why(D, kinds):
    """請 GPT 看中文、說明、每一塊的中文有沒有寫錯 → 印出來，人再決定改不改"""
    H = f'''下面是給台灣人練全民英檢{LVN[LV]}的題目，答案和說明都寫好了。請當英文老師檢查「中文」和「說明」：
- 句子的中文翻譯有沒有翻錯、漏掉、講反。
- 選項的中文有沒有錯。
- 說明有沒有講錯（英文老師會說「不是這樣」的），或是說明跟那個選項對不上。
- 一塊一塊的中文，有沒有哪一塊放在這一句裡是錯的。
只挑真的錯的，用字好不好、要不要更詳細都不用管。沒有錯的不要寫。
每一個錯寫一行，用 ｜ 分開：題號｜哪裡（句子中文／選項幾／說明幾／第幾塊）｜現在寫的｜錯在哪｜改成
全部都沒錯就只寫「沒有」。
'''
    jobs = []
    for k in kinds:
        xs, n = [x for x in D.values() if x['k'] == k], dict(pic=12, conv=10, mono=10, talk=10, cloze=5, read=4, essay=8, aloud2=10, reply=20, qa=24, repeat=60, aloud1=48, trans=5, comp=4, reply2=8, photo=5).get(k, 20)
        jobs += [(k, xs[a:a + n]) for a in range(0, len(xs), n)]

    def one(job):
        k, xs = job; T = []
        for i, x in enumerate(xs):
            t = [f"{i + 1}. " + (f"（{NAME[k]}）" if i == 0 else '')]
            if 'card' in x or x.get('img'): t.append('圖：' + (drawn(x['card']) if 'card' in x else scene(x['img'])))
            if 'card' in x and ('hz' in x['card'] or 'lz' in x['card']): t.append(f"圖上的中文：{x['card'].get('tz', '')} {x['card'].get('hz', x['card'].get('lz'))}")
            if x.get('sit'): t.append('題目：' + x['sit'])
            for n, l in (('要寫到', x.get('pts')), ('用得到的字', x.get('hint') if k in ('comp', 'photo') else None), ('可以搬去別篇用的句型', x.get('use'))):
                if l: t.append(n + '：' + json.dumps(clean(l), ensure_ascii=False))
            if k == 'photo': t += [f"第 {n + 1} 個問題：{q['zh']}　提醒：{q['tip']}" for n, q in enumerate(x['q'])]
            if x.get('how'): t.append(f"指示：{x['how']}　提示：{plain(x['cue'])}")
            if x.get('tip'): t.append('提醒：' + x['tip'])
            for s in sents(x):
                t.append(f"{s.get('v', '')} {plain(s['t'])}　＝{s['zh']}　[{' / '.join(s['g'])}]")
                if k == 'trans': t.append(f"  說明：{s['pt']}　放進去一定錯的字：{'、'.join(map(plain, s.get('w', []))) or '無'}")
            for p in x.get('ps', []):
                if p.get('title'): t.append(f"標題 {plain(p['title'])}＝{p.get('tz')}")
                if p.get('tb'): t.append(f"表 {p['tb']['head']}＝{p['tb']['hz']}　{p['tb']['rows']}")
            for j, q in qs(x):
                if k in PICK:
                    o = x['pics'] if k == 'talk' else q['o']; oz = q.get('oz', [''] * 4)
                    t.append((f'空格（{j + 1}）' if k == 'cloze' else '') + '選項（第一個是答案）：' + '；'.join(f"{n + 1} {plain(y)}{'＝' + oz[n] if oz[n] else ''}" for n, y in enumerate(o)) + '　說明：' + '；'.join(f'{n + 1} {y}' for n, y in enumerate(q['why'])))
                elif 'why' in q: t.append('說明：' + '；'.join(q['why']))
            T.append('\n'.join(t))
        q = H + '\n' + '\n\n'.join(T); f = f'{W}q/w_{k}_{sha(q)[:8]}'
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


# ---------- 會考的字 ----------
def ask_words():
    """請 GPT 挑單字的中文、提醒、例句的錯 → 印出來，人再決定改不改"""
    H = f'''下面是給台灣人背全民英檢{LVN[LV]}單字的內容，每一行：編號. 單字｜中文｜提醒｜例句｜一塊一塊的中文｜整句中文。請當英文老師檢查：
- 中文：這個字沒有這個意思，或給的不是{LVN[LV]}最常用的意思。
- 提醒：講錯了（英文老師會說「不是這樣」的）。
- 例句：文法錯，或美國人不會這樣講；這個字在例句裡的意思跟給的中文對不上。
- 一塊一塊的中文、整句中文：翻錯、漏掉、講反。
只挑真的錯的，用字好不好、要不要更詳細都不用管。括號裡寫的（問句用）、（表示目的）是說明小字在做什麼，不用管。沒有錯的不要寫。
每一個錯寫一行，用 ｜ 分開：編號｜哪裡（中文／提醒／例句／第幾塊／整句）｜現在寫的｜錯在哪｜改成
全部都沒錯就只寫「沒有」。

'''
    L = [(s['id'], w) for s in json.load(open(WORDS, encoding='utf-8'))['sets'] for w in s['ws']]

    def one(a):
        xs = L[a:a + 56]; q = H + '\n'.join(f"{n + 1}. {w['w']}｜{w['zh']}｜{w['n'] or '無'}｜{plain(w['ex']['t'])}｜{' / '.join(w['ex']['g'])}｜{w['ex']['zh']}" for n, (_, w) in enumerate(xs)); f = f'{W}q/ww_{sha(q)[:8]}'
        if not os.path.exists(f + '.a'):
            open(f + '.q', 'w', encoding='utf-8').write(q)
            subprocess.run(['python', ASK, 'gpt', f + '.q', f + '.a'], capture_output=True, creationflags=0x08000000)
        t = open(f + '.a', encoding='utf-8').read() if os.path.exists(f + '.a') else '沒回來'
        c = [[y.strip() for y in re.split('[｜|]', l.strip().strip('|｜'))] for l in t.splitlines()]
        return a, t if '沒回來' in t else '', [(*xs[int(y[0].strip('.')) - 1], y[1:]) for y in c if len(y) >= 4 and re.fullmatch(r'\d+\.?', y[0]) and 0 < int(y[0].strip('.')) <= len(xs)]
    with cf.ThreadPoolExecutor(int(os.environ.get('N', 5))) as ex:
        for a, no, out in ex.map(one, range(0, len(L), 56)):
            print(f'== {a} {len(out)} 個 {no}', flush=True)
            for i, w, c in out: print(i, w['w'], '｜'.join(c), flush=True)


def lint_words():
    """[(組, 字, 哪裡不對)]"""
    if not os.path.exists(WORDS): return [('', '', '還沒有單字檔')]
    J, bad = json.load(open(WORDS, encoding='utf-8')), []; ws = [x['w'] for s in J['sets'] for x in s['ws']]
    for w, n in collections.Counter(ws).items():
        if n > 1: bad.append(('', w, '重複'))
    for s in J['sets']:
        zs = collections.Counter(x['zh'] for x in s['ws'])
        for x in s['ws']:
            B = lambda m: bad.append((s['id'], x['w'], m)); e = x['ex']; tk = words_of(e['t'])
            if zs[x['zh']] > 1: B('同一組裡中文一樣：' + x['zh'])
            if len(tk) != len(e['g']): B(f"例句 {len(tk)} 塊、中文 {len(e['g'])} 塊")
            if not 0 <= e['at'] < len(tk): B('沒有寫是第幾塊')
            elif not hits_word(x['w'], tk[e['at']]): B(f"第 {e['at']} 塊是 {tk[e['at']]}，不是這個字")
            if set(json.dumps(x, ensure_ascii=False)) & C.SIMP - {'里'}: B('有簡體字')
            if any(not 0 <= n < len(s['ws']) for n in x.get('no', [])): B('不能放一起的編號不對')
    return bad


def hits_word(w, tk):
    """例句的這一塊裡有沒有這個字（可以變化：went、books）"""
    a, b = flat(w).split(), flat(tk).split()
    return any(all(p in base(q) + [q] or q in base(p) for p, q in zip(a, b[i:i + len(a)])) for i in range(len(b) - len(a) + 1)) if a else True


# ---------- 打包 ----------
NARR, WHO = 'us-m2', dict(f='us-f2', m='us-m')                            # 出題的人、講話的人
# 聽力講話的人、出題的人、要他自己念的句子各講多快。中級照官網的示範音檔量過（同一種量法：一句從第一個字到最後一個字）：
# 官網對話每分鐘約 200 字、一個人講話約 165 字、問題約 150 字；我們的聲音 0 是 254 字，-6 是 239、-14 是 218、-22 是 198。初級還沒有跟官網比過
RATE, MONO = dict(g1=(-8, -8, -8), g2=(-20, -28, -15)), -28
sp = lambda t: t.replace('_', ' ')
ROUND = dict(g1=dict(pic=5, qa=8, conv=6, talk=4, vocab=10, cloze=1, read=2, rewrite=5, combine=5, order=5, essay=1, repeat=5, aloud1=5, aloud2=1, reply=4),
             g2=dict(pic=5, qa=8, conv=6, mono=6, vocab=10, cloze=1, read=2, trans=1, comp=1, aloud2=1, reply=4, reply2=3, photo=1))      # 練習一次幾題


def clean(y):
    """說明、指示裡的英文也有底線：換成空格（圖的名字不動）"""
    return {k: v if k in ('pics', 'pic') else clean(v) for k, v in y.items()} if isinstance(y, dict) else [clean(v) for v in y] if isinstance(y, list) else sp(y) if isinstance(y, str) else y


def bricks(x):
    """改寫、合併用點的排：中間那一段拆成一塊一塊，和原句裡用不到的幾塊"""
    a, _, b = x['cue'].partition('____'); na, nb = len(flat(a).split()), len(flat(b).split()); toks = x['a'][0].split(' '); n = sum(len(flat(t).split()) for t in toks); at, out = 0, []
    for t in toks:
        ws = [w for w in sp(t).split(' ') if flat(w)]; mid = [w for i, w in enumerate(ws) if na <= at + i < n - nb]; at += len(ws)
        if mid: out.append(' '.join(mid))
    out[-1] = re.sub(r'[.?!]+$', '', out[-1]); out = [re.sub(r'[,]$', '', o) for o in out]
    used = {w for t in out for w in flat(t).split()} | set(flat(a).split()) | set(flat(b).split())
    more = [sp(re.sub(r'[.,?!]+$', '', t)) for s in ([x] if x['k'] == 'rewrite' else x['s']) for t in s['t'].split(' ')]
    more = [m for m in dict.fromkeys(more) if flat(m) and not set(flat(m).split()) & used]
    if x['k'] == 'combine': more += [w for w in ('because', 'so', 'but', 'although', 'when', 'if') if w not in used and flat(w) != flat(x.get('p', ''))][int(sha(x['id']), 16) % 3:][:2]
    low = lambda m: m if m in ('I',) or m.split(' ')[0] in ('I', "I'm", "I'll", "I've") or any(m in s['t'][1:] for s in sents(x)) else m[0].lower() + m[1:]
    return out, [low(m) for m in more][:max(1, min(3, 8 - len(out)))]


def pack(lang, au, voices):
    """→ data/en_g1.json 的內容。au(句子, 聲音, 語速) → 聲音代號；聽力的整題、整篇文章混成一個檔（tools/mix.py）"""
    import mix
    D, kd = json.load(open(SRC, encoding='utf-8')), json.load(open(KIND, encoding='utf-8')); gl, out = {}, {}
    fast, narr, slow = RATE[LV]
    talk = lambda t, v, rate=fast: au({'t': sp(re.sub(r'[{}]', '', t))}, v, rate)
    ask = lambda t: talk(t, NARR, narr)
    card = lambda x: {'card': json.loads(sp(json.dumps(x['card'], ensure_ascii=False)))} if 'card' in x else {}

    def put(s, fill=()):
        """一句：每一個字點下去是哪一塊（gl 的第幾個）。同一塊好幾個字就重複幾次；空格不管答案幾個字都算一個"""
        g, t = [], []
        for w, z in zip(words_of(s['t']), s['g']):
            m = BL.search(w)
            if m: a = fill[NO.find(m[1].strip()) if m[1].strip() else 0] if fill else ''; g.append(gl.setdefault((sp(a), '', z, 1), len(gl))); continue
            ws = [y for y in sp(w).split(' ') if re.search(r'\w', y)]; k = re.sub(r'^[^\w$]+|[^\w%]+$', '', sp(w)) if not re.search(r'\b[ap]\.m\.$|\b(?:Mr|Mrs|Ms|Dr)\.$', sp(w).rstrip(',?!')) else sp(w).rstrip(',?!')
            g += [gl.setdefault((k, '', z, len(ws)), len(gl))] * len(ws)
        return {k: v for k, v in {'t': sp(s['t']), 'zh': s['zh'], 'g': g, 'p': s.get('p') if s.get('p') == 1 else None, 'v': s.get('v')}.items() if v is not None}

    seq = lambda parts: mix.line(lang, [['v', [i, j], [h], g, '', 'studio'] for i, j, h, g in parts], voices)

    def pick(x, q, j, o):
        rest = [i for i in order(x, len(o), '', j) if i]; rest.insert(q['at'], 0); return rest

    def one(s, v):
        """要他念的句子：示範的聲音放兩個人的"""
        return {**put(s), 'a': [talk(s['t'], w, slow) for w in ([v, {'us-f2': 'us-m', 'us-m': 'us-f2'}[v]] if LV == 'g1' else [v])]}
    for x in D['items']:
        k, i = x['k'], x['id']; v = ('us-f2', 'us-m')[int(sha(i), 16) % 2]
        if k in EAR:
            o = x['pics'] if k == 'talk' else x['o']; od = pick(x, x, 0, o); y = {'o' if k != 'talk' else 'pics': [sp(o[n]) if k != 'talk' else o[n] for n in od], 'oz': [x['oz'][n] for n in od], 'a': od.index(0), 'why': [x['why'][n] for n in od]}
            if k == 'talk': y['o'] = []
            P, say = [], [x['say']] if isinstance(x.get('say'), dict) else x.get('say', [])
            if 'ask' in x:
                y['ask'] = put(x['ask'])
                if k not in ('conv', 'mono'): P.append((0, 1, ask(x['ask']['t']), .3))
            if k == 'pic':
                if 'img' in x: y['pic'] = x['img']
                for j, n in enumerate(od): P += [(3, j, ask('ABCD'[j] + '.'), 1.0 if not j else .9), (3, j, ask(o[n]), .35)]
            y.update(card(x))
            if say:
                vs = [WHO[s['v']] if s.get('v') else WHO[x['v']] if x.get('v') else v for s in say]
                for j, s in enumerate(say): P.append((1, j, talk(s['t'], vs[j], MONO if k == 'mono' else fast), 1.1 if not j and P else .3 if not j else .5 if k == 'conv' else .38))
                y['say'] = [put(s) for s in say] if k != 'qa' else put(say[0])
            if k in ('conv', 'mono'): P.append((2, 0, ask(x['ask']['t']), 1.1))
            y['mix'] = seq(P)
        elif k == 'vocab':
            od = pick(x, x, 0, x['o']); y = {**put(x, x['o']), 'o': [sp(x['o'][n]) for n in od], 'a': od.index(0), 'why': [x['why'][n] for n in od], 'au': talk(full(x), v)}; y.pop('p', None)
        elif k in ('cloze', 'read'):
            ans = [q['o'][0] for q in x['q']]; ps = x['ps'] if k == 'read' else [x]
            pp = [{**{a: b for a, b in (('fz', p.get('fz')), ('title', sp(p.get('title') or '')), ('tz', p.get('tz'))) if b}, 'x': [put(s, ans if k == 'cloze' else ()) for s in p['x']], **({'tb': json.loads(sp(json.dumps(p['tb'], ensure_ascii=False)))} if p.get('tb') else {})} for p in ps]
            y = {'ps': pp} if k == 'read' else pp[0]; y['q'] = []
            for j, q in enumerate(x['q']):
                od = pick(x, q, j, q['o']); y['q'].append({**({a: b for a, b in put(q).items() if a != 'p'} if 't' in q else {}), 'o': [sp(q['o'][n]) for n in od], 'oz': [q['oz'][n] for n in od], 'a': od.index(0), 'why': [q['why'][n] for n in od]})
            P, n = [], 0
            for p in ps:
                for j, s in enumerate(p['x']): P.append((1, n, talk(BL.sub(lambda m: ans[NO.index(m[1])], s['t']), v), .3 if not n else 1.0 if not j else .75 if s.get('p') else .4)); n += 1
            y['rd'] = seq(P)
        elif k in ('rewrite', 'combine'):
            a, _, b = x['cue'].partition('____'); bits, more = bricks(x)
            y = {**({z: w for z, w in put(x).items() if z != 'p'} if k == 'rewrite' else {'two': [put(s) for s in x['s']]}), 'how': x['how'], 'cue': [sp(a).strip(), sp(b).strip()], 'ans': [sp(t) for t in x['a']], **({'ok': [sp(t) for t in x['ok']]} if x.get('ok') else {}), 's': put({'t': x['a'][0], 'g': x['ag'], 'zh': x['az']}), 'why': x['why'], 'bits': bits, 'more': more, 'au': talk(x['a'][0], v)}
        elif k == 'order':
            o = [sp(s) for s in x['s']]; ways = [list(range(len(o)))]
            for alt in x.get('alt', []):
                left, w = list(range(len(o))), []
                for t in alt: n = next(n for n in left if flat(x['s'][n]) == flat(t)); left.remove(n); w.append(n)
                if w not in ways: ways.append(w)
            y = {'pre': sp(x['pre']), 'post': sp(x['post']), 'o': o, 'seqs': ways, 's': put({'t': x['t'], 'g': x['g'], 'zh': x['zh']}), 'why': x['why'], 'au': talk(x['t'], v)}
        elif k == 'essay':
            y = {'sit': x['sit'], 'title': sp(x['title']), 'tz': x['tz'], 'pics': x['pics'], 'pz': x['pz'], 'hint': [[[sp(a), b] for a, b in h] for h in x['hint']], 'kw': [[sp(w) for w in l] for l in x['kw']], 'x': [put(s) for s in x['x']], 'rd': seq([(1, j, talk(s['t'], v), .3 if not j else .5) for j, s in enumerate(x['x'])])}
        elif k in ('repeat', 'aloud1'): y = {**one(x, v), 'p': x['p']}
        elif k == 'aloud2': y = {'title': x['title'], 'p': x['p'], 'x': [one(s, v) for s in x['x']], 'rd': seq([(1, j, talk(s['t'], v), .3 if not j else .5) for j, s in enumerate(x['x'])])}
        elif k == 'trans':
            y = {'title': x['title'], 'x': [{**put(s), 'ans': [sp(t) for t in [s['t'], *s['alt']]], 'why': s['pt'], 'au': talk(s['t'], v)} for s in x['x']]}
        elif k == 'comp':
            y = {**{a: x[a] for a in ('form', 'sit', 'pts', 'title', 'tz', 'tip', 'hint', 'use')}, 'x': [{**put(s), 'n': s['n']} for s in x['x']], 'rd': seq([(1, j, talk(s['t'], v), .3 if not j else .75 if s.get('p') else .45) for j, s in enumerate(x['x'])])}
        elif k == 'photo':
            y = {'title': x['title'], 'pic': x['img'], 'hint': x['hint'], 'q': [{'zh': q['zh'], 'tip': q['tip'], 'a': [{**put(s), 'a': [talk(s['t'], v, slow)]} for s in q['a']]} for q in x['q']]}
        else:
            me = WHO[{'f': 'm', 'm': 'f'}[x['v']]]; mine = lambda s: {**put(s), 'a': [talk(s['t'], me, slow)], **({'r': s['r']} if 'r' in s else {})}
            y = {'ask': {**put(x['ask']), 'a': [talk(x['ask']['t'], WHO[x['v']], narr)]}, 'tip': x['tip'], 'ans': [[mine(s) for s in a] if k == 'reply2' else mine(a) for a in x['a']]}
        out[i] = {'id': i, 'k': k, **clean(y)}
    ws = []
    for s in json.load(open(WORDS, encoding='utf-8'))['sets']:           # 會考的字：i 記錄用的代號、a 單字的聲音、x 例句（at 是第幾個字）
        o = []
        for x in s['ws']:
            e = x['ex']; p = put(e); at = sum(len([y for y in sp(w).split(' ') if re.search(r'\w', y)]) for w in words_of(e['t'])[:e['at']])
            y = {'i': x['w'], 't': x['w'], 'zh': x['zh'], **{k: clean({'v': x[k]})['v'] for k in ('n', 'no', 'l') if x.get(k)}, 'a': talk(x.get('say') or x['w'], 'us-f', 0), 'x': {'t': p['t'], 'zh': p['zh'], 'g': p['g'], 'at': at, 'a': au({'t': sp(e['t'])}, e.get('v', 'us-f'), e.get('rate', 0))}}
            o.append(y)
        ws.append({'id': s['id'], 't': s['t'], 'lv': s['lv'], 'ws': o})
    for k in kd['kinds']: k['r'] = ROUND[LV][k['k']]; k['ex'] = D['ex'].get(k['k'])
    return {'lv': kd['lv'], 'secs': kd['secs'], 'kinds': kd['kinds'], 'items': out, 'drill': D['drill'], 'mock': D['mock'], 'words': ws, 'gl': [list(g) for g in gl]}


def art():
    """用到的插圖（每一級都算）"""
    fs = [f for f in (os.path.join(DIR, f'gept{lv[1]}.json') for lv in LEVELS) if os.path.exists(f)]
    return {p for f in fs for x in json.load(open(f, encoding='utf-8'))['items'] for p in ([x['img']] if x.get('img') else []) + (x['pics'] if x['k'] in ('talk', 'essay') else [])}


def gate():
    D = load(); b, _ = lint(D); S = db(); solo = [i for i, x in D.items() if i not in OK and verdict(x, S)]
    no = [i for i, x in D.items() if not all(m in S.get(key(x), {}) for m in (MODELS if x['k'] not in SAY else MODELS[:1]))]      # 念的、範文只問自不自然，問一個就好
    J = json.load(open(SRC, encoding='utf-8')); used = [i for m in J['mock'] for ids in m.values() for i in ids] + [i for ids in J['drill'].values() for i in ids] + list(J['ex'].values())
    print(f'{LVN[LV]}　共 {len(D)} 題；寫法要改 {len(b)}；還沒兩個 AI 都做過 {len(no)}；做出來跟答案不一樣、別的也通、或英文怪 {len(solo)}；重複用到 {len(used) - len(set(used))}；沒有的題目 {len(set(used) - set(D))}')
    print(' '.join((list(b) + no + solo)[:12]))
    L = lint_words(); print(f"會考的字 {sum(len(s['ws']) for s in json.load(open(WORDS, encoding='utf-8'))['sets']) if os.path.exists(WORDS) else 0} 個；要改 {len(L)}"); [print('  ✗', *x) for x in L[:20]]


# 看過、確定題目沒問題的：一行一個「題號　為什麼」，寫在 tools/gept_ok.txt
OKF = os.path.join(C.ROOT, 'tools', 'gept_ok.txt')
OK = {l.split()[0] for l in open(OKF, encoding='utf-8') if l.strip() and l[0] != '#'} if os.path.exists(OKF) else set()

use('g1')
if __name__ == '__main__':
    a = sys.argv[1:]
    if a and a[0] in LEVELS: use(a.pop(0))
    ks = [k for k in a if k in KINDS] or KINDS; D = load(ks) if os.path.exists(SRC) else {}; cmd = a[0] if a else ''
    if cmd == 'lint':
        b, w = lint(D); print(len(D), '題，要改', len(b), '題，再看', len(w), '題')
        for i, m in b.items(): print('✗', i, '；'.join(m)[:300])
        if '-w' in a:
            for i, m in w.items(): print('？', i, '；'.join(m)[:300])
    elif cmd == 'words':
        for x in lint_words(): print('✗', *x)
    elif cmd == 'solve': solve(a[1], D, ks)
    elif cmd == 'why': ask_words() if 'words' in a else ask_why(D, ks)
    elif cmd == 'gate': gate()
    elif cmd == 'show':
        S, n = db(), 0
        for i, x in D.items():
            v = verdict(x, S)
            if v and (i not in OK or '-a' in a):
                n += 1; print(f"\n{i} {x.get('w') or x.get('p') or ''}｜{brief(x)[:int(os.environ.get('LEN', 420))]}")
                if x['k'] in PICK:
                    js = {j for _, j, _ in v}
                    for j, q in qs(x):
                        if j in js: print('   ', j + 1 if 'q' in x else '', plain(q['t']) if 'q' in x and 't' in q else '', '／'.join(map(plain, x['pics'] if x['k'] == 'talk' else q['o'])))
                for m, j, t in v: print(f'   {m} 第{j + 1}小題 {t}' if 'q' in x else f'   {m} {t}')
        print('\n有問題的', n, '題，共', len(D))
