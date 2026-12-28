# 不出聲的時候，他用點的把一句話排出來（js/tiles.js）。每一句要先準備兩樣東西：
#   alt：同樣這幾塊換個順序，哪些排法也對。沒列進來，他排對了 App 會說順序不對
#   x  ：多出來、用不到的那幾塊。要像、可是不能真的排得出另一句也對的，不然他排對了 App 會說錯
# 做法：GPT 先出題，Claude 不看它的答案、自己把「這些塊排得出來的對的句子」全部列一次。
#   換個順序的排法（常常只有一邊想到），兩邊再各打一次分數：老師會直接打勾 2、口語倒裝 1、不會這樣講 0。兩邊都是 2 才算也對。
#   python tools/tiles.py run  [ja|en] [zero|scene]    問還沒問過的
#     環境變數 N＝同時幾題（預設 3）、WHO=gpt＝只先出題
#   python tools/tiles.py show [ja|en] [zero|scene]    印出來看
#   python tools/tiles.py gate                         上線前：每一句都要兩邊問完
# 結果在 tools/tiles.json（進 git），course.py build 會放進 data/*.json。
import concurrent.futures as cf, hashlib, json, os, re, subprocess, sys, threading, time
import course as C

W = 'C:/tmp/kaikou/check/'
ASK = 'C:/tmp/lang_method/test/ask.py'
DB = os.path.join(C.ROOT, 'tools', 'tiles.json')
MAKE, TRY = 'gpt', 'sonnet'                                                # 出題的、驗題的
lock = threading.Lock()
EDGE = re.compile(r'[、。，．！？!?…「」『』・:：;；"“”]')


def bits(lang, t):
    """一句拆成一塊一塊（照空格）。日文留著讀音，標點拿掉；英文句首的大寫由 App 處理。跟 js/tiles.js 的 bits 一樣"""
    out = []
    for w in re.sub(r'[<>]', '', t).split():
        w = EDGE.sub('', w)
        w = re.sub(r'[.,]+$', '', w) if lang == 'en' else re.sub(r'[.,]', '', w)
        if re.search(r'\w', w):
            out.append(w)
    return out


def norm(lang, w):
    return w.lower().replace('’', "'") if lang == 'en' else w


def key(lang, t):
    return ' '.join(norm(lang, w) for w in bits(lang, t))


def load():
    return json.load(open(DB, encoding='utf-8')) if os.path.exists(DB) else {}


def save(db):
    tmp = DB + '.tmp'
    json.dump(db, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=0, sort_keys=True)
    for _ in range(50):
        try:
            return os.replace(tmp, DB)
        except PermissionError:
            time.sleep(.1)


def rows(lang, what):
    """一批一批的題目：(名稱, [(代號, 中文, [一塊一塊])], 可以拿來當多出來的塊)。一樣的句子只問一次"""
    import zero as Z
    seen = set()

    def one(ls, t, zh):
        k, b = key(lang, t), bits(lang, t)
        if k and k not in seen and zh:
            seen.add(k)
            ls.append((k, zh, b))
    if what in ('', 'zero'):
        rs, _, _ = Z.lint(lang)
        bag, part = {}, []
        for i, (d, err, _) in enumerate(rs):
            ls = []
            for s in d['steps'] + d['more']:
                if s['k'] in ('block', 'join', 'swap', 'recall'):
                    one(ls, s['t'], s['zh'])
                elif s['k'] == 'grid':
                    for x in s['items']:
                        for w in bits(lang, x['t']):
                            bag.setdefault(norm(lang, w), w)
                elif s['k'] == 'talk':
                    for x in s['lines']:
                        if x['who'] == 'me':
                            one(ls, x['t'], x['zh'])
            for _, _, b in ls:
                for w in b:
                    bag.setdefault(norm(lang, w), w)
            yield '%s-%s-%02d' % ({400: 'man', 500: 'gram'}.get(d['base'], 'zero'), lang, int(d['no'])), ls, list(bag.values())
    if what in ('', 'scene'):
        for no, f in C.scenes(lang):
            d, ls, bag = C.parse(f), [], {}
            for sk in d['say']:
                for s in sk['s']:
                    one(ls, s['t'], s['zh'])
            for t in d['sim']['turns']:
                for a in t['ans']:
                    one(ls, a['t'], a['zh'])
            for x in d['tell']['pts'] if d['tell'] else []:
                one(ls, x['t'], x['zh'])
            for _, _, b in ls:
                for w in b:
                    bag.setdefault(norm(lang, w), w)
            yield '%s-%s-%02d' % ('adv' if no > 200 else 'scene', lang, no), ls, list(bag.values())
    if what in ('', 'story'):
        import story
        for d in story.load(lang):
            ls = []
            for x in d['say']:
                one(ls, x['t'], x['zh'])
            yield 'story-%s-%02d' % (lang, int(d['no'])), ls, list({norm(lang, w): w for g in d['pages'] for x in g['x'] if not x.get('paper') for w in bits(lang, x['t'])}.values())


    if what in ('', 'show'):
        import show
        for d in show.load(lang):
            ls = []
            for w in d['me']:
                for x in show.mine(d, w):
                    one(ls, x['t'], x['zh'])
            yield 'show-%s-%02d' % (lang, int(d['no'])), ls, list({norm(lang, w): w for g in d['pages'] for x in g['x'] if x.get('who') for w in bits(lang, x['t'])}.values())


    for lv in ('g1', 'g2') if what in ('', 'exam') and lang == 'en' else ():      # 考英檢的口說：要他念的每一句、回答問題的第一個範例；中級還有翻譯的標準寫法
        import gept
        gept.use(lv)
        if not os.path.exists(gept.SRC):
            continue
        ss = [s for x in gept.load(('repeat', 'aloud1', 'aloud2', 'reply', 'reply2', 'photo', 'trans')).values()
              for s in ([x] if 't' in x else x.get('x') or ([y for q in x['q'] for y in q['a']] if 'q' in x else x['a'][0] if isinstance(x['a'][0], list) else [x['a'][0]]))]
        bag = list({norm(lang, w): w for s in ss for w in bits(lang, s['t'].replace('_', ' '))}.values())
        for n in range(0, len(ss), 24):
            ls = []
            for s in ss[n:n + 24]:
                one(ls, s['t'].replace('_', ' '), s['zh'])
            yield 'exam-%s-%02d' % (lv, n // 24), ls, bag[n * 3 % max(1, len(bag) - 160):][:160]


NAME = {'ja': '日文', 'en': '英文'}
MAKE_HEAD = '''你是嚴格的%(n)s母語老師，教過很多零基礎的台灣人。
下面是一個學%(n)s的 App 的「排句子」題目：畫面上寫一句中文，學生用點的，把幾塊%(n)s照順序排成那句話。每一題有編號、中文、正確答案（一塊一塊用「 / 」隔開%(ruby)s）。
請替每一題想兩件事：

1. alt：把完全一樣的這幾塊（一塊不多、一塊不少）換個順序，還有哪些排法也是%(who)s平常真的會講、意思跟這句中文一樣、聽起來不奇怪的？全部列出來。只有文法勉強說得通、平常不會這樣講的不要列。沒有就給空陣列。
   一題裡如果是兩句話（中間有句號），兩句對調之後照樣自然、意思一樣的，也要列。
2. x：從「可以挑的」裡面挑 4 塊，當成多出來、用不到的。挑會讓人想一下的：跟答案裡某一塊同一類、長得像、或時態不同的最好。
   一定要保證：不管怎麼加進去、或拿去換掉答案裡的哪一塊，都排不出另一句「也可以表達這句中文」的話。意思相近的（像%(near)s）、加了或換了也通的小字（像%(tiny)s）都不能挑。
   寫法要跟「可以挑的」一模一樣。真的挑不到 4 塊，少幾塊沒關係。

可以挑的：%(bag)s

只輸出 JSON 陣列，每一題都要有，不要別的字：
{"id":編號,"alt":[["第一塊","第二塊"]],"x":["塊","塊","塊","塊"]}

題目：
'''
TRY_HEAD = '''你是嚴格的%(n)s母語老師。
下面每一題有一句中文、一句標準的%(n)s（一塊一塊用「 / 」隔開%(ruby)s），還有幾塊「另外給的」。
學生只能用這些塊（標準的那幾塊加上另外給的，每一塊最多用一次，可以不用完）來排，想辦法表達那句中文。
請把「除了標準答案以外，還有哪些排法也能表達這句中文，而且是%(who)s平常真的會講、不奇怪的」全部列出來，包括：
- 標準的那幾塊換個順序（兩句話對調也算）
- 用到另外給的塊，不管是加進去還是換掉一塊
- 少用一塊，意思還是完整的（這句中文講到的每件事都還在）
只有文法勉強說得通、平常不會這樣講的不要列；意思跟中文不一樣的也不要列。沒有就給空陣列。

只輸出 JSON 陣列，每一題都要有，不要別的字：
{"id":編號,"ok":[["第一塊","第二塊"]]}

題目：
'''
WORDS = {'ja': dict(n='日文', who='日本人', ruby='，方括號裡是讀音', near='「ください」跟「お願[ねが]いします」', tiny='「は」「が」「を」「も」「ね」「よ」'),
         'en': dict(n='英文', who='美國人', ruby='', near='「please」跟「thanks」、「want」跟「like」', tiny='「a」「the」「to」「so」「and」')}


JUDGE_HEAD = '''你是嚴格的%(n)s母語老師，學生是零基礎的台灣人。
學生在 App 裡用點的，把幾塊%(n)s排成一句話。下面每一題有一句中文、課本教的排法，還有學生排的順序：用的是同樣那幾塊，只是順序不一樣（一塊一塊用「 / 」隔開%(ruby)s）。
請替學生排的順序打分數：
- 2：你會直接打勾。這也是標準、完整的講法，%(who)s平常就這樣講，意思跟這句中文一樣。%(two)s
- 1：聽得懂，隨口講話也許聽得到，可是不是標準的順序，你會請零基礎的學生先學課本那種。%(one)s
- 0：不會這樣講，或意思變了、修飾的對象跑掉、聽起來怪怪的
只看順序，標點不用管。中文是問句，就要是標準問句的順序才能給 2。拿不定主意就給低的那一個。

只輸出 JSON 陣列，每一題都要有，不要別的字：
{"id":編號,"g":2}

題目：
'''
TWO = {'ja': '例如「お名前を もう一度 教えて…」跟「もう一度 お名前を 教えて…」；兩句短的話對調；「すみません」放最後面',
       'en': "例如「Sorry, I didn't catch that」跟「I didn't catch that, sorry」；時間、地點放前面放後面都通的；兩句短的話對調"}
ONE = {'ja': '例如倒裝，把主題、受詞、地點、副詞補在句尾：「何時ですか、終電は」「お願いします、これ」',
       'en': '例如直述句當問句用「This is the bus to the airport?」、疑問詞留在後面「The tour is what time?」、把受詞搬到最前面「This I took with my phone」'}


def ask(model, name, head, items):
    """items：一行一題的字。回傳 {第幾題: 那一題的答案}"""
    body = '\n'.join('%d. %s' % (i + 1, s) for i, s in enumerate(items))
    f = W + 'tile_%s_%s_%s' % (name, model, hashlib.sha1((head + body).encode()).hexdigest()[:6])
    open(f + '.txt', 'w', encoding='utf-8').write(head + body + '\n')
    for go in range(3):
        try:
            subprocess.run([sys.executable, ASK, model, f + '.txt', f + '.out'], capture_output=True, timeout=1600, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            m = re.search(r'\[.*\]', open(f + '.out', encoding='utf-8').read(), re.S)
            return {int(r['id']) - 1: r for r in json.loads(m.group())}
        except Exception as e:
            print('  %s %s 第 %d 次沒成功：%s' % (name, model, go + 1, str(e)[:90]), flush=True)
            time.sleep(20 * (go + 1))
    return {}


def one(job):
    lang, name, ls, bag = job
    w, t0, near = WORDS[lang], time.time(), {norm(lang, b): b for b in bag}
    with lock:
        db = load()
    todo = [x for x in ls if 'made' not in db.get(lang + ' ' + x[0], {})]
    if todo:
        r = ask(MAKE, name, MAKE_HEAD % {**w, 'bag': '、'.join(bag)}, ['%s ＝ %s' % (zh, ' / '.join(b)) for _, zh, b in todo])
        with lock:
            db = load()
            for i, (k, zh, b) in enumerate(todo):
                if i in r:
                    me = sorted(norm(lang, x) for x in b)
                    alt = [[norm(lang, y) for y in a] for a in r[i].get('alt') or [] if isinstance(a, list)]
                    db[lang + ' ' + k] = {'zh': zh, 'made': {
                        'alt': [' '.join(a) for a in alt if sorted(a) == me and ' '.join(a) != k],
                        'x': [near[norm(lang, y)] for y in dict.fromkeys(r[i].get('x') or []) if norm(lang, y) in near and norm(lang, y) not in me][:4]}}
            save(db)
    if os.environ.get('WHO') == MAKE:                                       # 只先出題（驗題那邊沒額度的時候）
        return print('%s　出題 %d 句　%.0f 秒' % (name, len(todo), time.time() - t0), flush=True)
    todo = [x for x in ls if 'made' in db.get(lang + ' ' + x[0], {}) and 'ok' not in db[lang + ' ' + x[0]]]
    if todo:
        r = ask(TRY, name, TRY_HEAD % w, ['%s ＝ %s　另外給的：%s' % (zh, ' / '.join(b), '、'.join(db[lang + ' ' + k]['made']['x']) or '沒有') for k, zh, b in todo])
        with lock:
            db = load()
            for i, (k, _, b) in enumerate(todo):
                if i in r:
                    db[lang + ' ' + k]['ok'] = [' '.join(norm(lang, y) for y in a) for a in r[i].get('ok') or [] if isinstance(a, list)]
            save(db)
    print('%s　%d 句　%.0f 秒' % (name, len(ls), time.time() - t0), flush=True)


def others(k, v):
    """兩邊列出來的、同樣那幾塊換個順序的排法"""
    me = sorted(k.split())
    return [o for o in dict.fromkeys(v['made']['alt'] + v.get('ok', [])) if o != k and sorted(o.split()) == me]


def judge(jobs):
    """每一種排法，兩邊都打一次分數"""
    db, todo = load(), {}
    for lang, _, ls, _ in jobs:
        for k, zh, b in ls:
            v = db.get(lang + ' ' + k, {})
            for o in others(k, v) if 'ok' in v else []:
                for who in (MAKE, TRY):
                    if who not in v.get('g', {}).get(o, {}):
                        todo.setdefault((lang, who), []).append((k, zh, o, {norm(lang, w): w for w in b}))

    def part(x):
        (lang, who), i, ls = x
        t0, face = time.time(), lambda k, m: ' / '.join(m[w] for w in k.split())
        r = ask(who, 'judge-%s-%03d' % (lang, i), JUDGE_HEAD % {**WORDS[lang], 'two': TWO[lang], 'one': ONE[lang]}, ['%s ＝ 課本：%s　學生：%s' % (zh, face(k, m), face(o, m)) for k, zh, o, m in ls])
        with lock:
            db = load()
            for j, (k, _, o, _) in enumerate(ls):
                if j in r:
                    db[lang + ' ' + k].setdefault('g', {}).setdefault(o, {})[who] = int(r[j].get('g') or 0)
            save(db)
        n = [int(y.get('g') or 0) for y in r.values()]
        print('打分數　%s %s　%d 種：打勾 %d、口語 %d、不行 %d　%.0f 秒' % (lang, who, len(ls), n.count(2), n.count(1), n.count(0), time.time() - t0), flush=True)

    with cf.ThreadPoolExecutor(6) as ex:
        list(ex.map(part, [(who, i, ls[i:i + 80]) for who, ls in todo.items() for i in range(0, len(ls), 80)]))


def settle(lang, k, v):
    """兩邊的答案合起來。回傳 (也對的排法, 用不到的塊, 少了一塊也通的)"""
    me, made, ok, g = sorted(k.split()), v['made'], v.get('ok', []), v.get('g', {})
    alt = [o for o in others(k, v) if min(g.get(o, {}).get(MAKE, 0), g.get(o, {}).get(TRY, 0)) == 2]
    used = {w for o in ok for w in o.split()} - set(me)
    x = [w for w in made['x'] if norm(lang, w) not in used]
    less = [o for o in ok if o != k and len(o.split()) < len(me) and not set(o.split()) - set(me)]
    return alt, x, less


def pack(lang):
    """給 App 的：句子 → [也對的排法, 用不到的塊（日文後面寫念法）]"""
    out = {}
    for k, v in load().items():
        if k[:2] == lang and 'ok' in v:
            alt, x, _ = settle(lang, k[3:], v)
            if alt or x:
                out[k[3:]] = [alt, [[w, C.romaji(w)] if lang == 'ja' else [w] for w in x]]
    return out


def main():
    cmd, args = sys.argv[1], sys.argv[2:]
    langs, what = [a for a in args if a in ('ja', 'en')] or ['ja', 'en'], next((a for a in args if a in ('zero', 'scene', 'story', 'show', 'exam')), '')
    jobs = [(l, *r) for l in langs for r in rows(l, what)]
    if cmd == 'run':
        with cf.ThreadPoolExecutor(int(os.environ.get('N', 3))) as ex:
            list(ex.map(one, jobs))
        if os.environ.get('WHO') != MAKE:
            judge(jobs)
    db, wait, none, tot, alts, drop, half = load(), 0, [], 0, 0, 0, 0
    for lang, name, ls, _ in jobs:
        for k, zh, b in ls:
            v = db.get(lang + ' ' + k, {})
            tot += 1
            if 'ok' not in v:
                wait += 1
                continue
            alt, x, less = settle(lang, k, v)
            alts += bool(alt)
            half += sum(len(v.get('g', {}).get(o, {})) < 2 for o in others(k, v))
            drop += len(v['made']['x']) - len(x)
            if len(x) < 2:
                none.append('%s %s' % (name, k))
            if cmd == 'show':
                one_ = [a for a in others(k, v) if a not in alt]
                print('%s　%s ＝ %s\n    多的：%s%s%s%s' % (name, k, zh, '、'.join(x), '　拿掉：' + '、'.join(w for w in v['made']['x'] if w not in x) if len(x) < len(v['made']['x']) else '',
                      '\n    也對：' + '｜'.join(alt) if alt else '', '\n    不算對：' + '｜'.join(one_) if one_ else '') + ('\n    少一塊也通：' + '｜'.join(less) if less else ''))
    print('共 %d 句，還沒問完 %d 句、%d 種順序；有別種順序也對的 %d 句；怕排出另一句也對的、拿掉 %d 塊；多的塊不到兩塊的 %d 句：%s' % (tot, wait, half, alts, drop, len(none), '、'.join(none[:12])))
    sys.exit(1 if cmd == 'gate' and wait + half else 0)


if __name__ == '__main__':
    if sys.prefix == sys.base_prefix:
        sys.exit(subprocess.run([C.VENV, os.path.abspath(__file__)] + sys.argv[1:]).returncode)
    sys.stdout.reconfigure(encoding='utf-8')
    main()
