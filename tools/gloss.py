# 句子拆成格子以後，每一格下面的中文，在那一句對不對：一句一句問 AI，不對的只換那一句的那一格。
# 字典一個字只寫一種意思，可是 when 有時候是「什麼時候」，有時候是「…的時候」；want to go 的 to 也不是「到」。
#   python tools/gloss.py run  [ja|en] [101-120…]   問還沒問過的（gpt）；換過的再問一次，然後請第二個 AI 看換過的
#   python tools/gloss.py show [ja|en] [字]         換了哪些：照字算次數；給一個字就列出那個字的每一句
#   python tools/gloss.py look [ja|en]              兩個 AI 講不攏的，留給人看
#   python tools/gloss.py same [ja|en] [檔]         同一個字、意思一樣只是寫法不同的，請 AI 列出來統一成一種（存成檔，人看過再套）；給檔就套上去
#   python tools/gloss.py gate                      上線前：每一句都問過
# 結果在 tools/gloss.json（進 git）：m 是「外語｜中文」→ {哪一格: 換成什麼}，打包時掛到那一句的 cz；ok 是問過、沒問題的（句子、格子、中文一變就會重問）。
import concurrent.futures as cf, collections, hashlib, json, os, re, subprocess, sys, threading, time

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
DB = os.path.join(ROOT, 'tools', 'gloss.json')
W = 'C:/tmp/kaikou/gl/q/'
ASK = 'C:/tmp/lang_method/test/ask.py'
PER, J = int(os.environ.get('KK_PER', 40)), int(os.environ.get('N', 3))
FIRST, SECOND = 'gpt', os.environ.get('KK_SECOND', 'haiku')
lock = threading.Lock()

RULE = '''
請挑出中文會讓他學錯的格子，寫出應該換成什麼。要挑的只有這幾種：
1. 寫的是另一個意思，這一句不是那個意思%s。
2. 這個字在這一句只是幫忙造句，本身沒有那個意思%s。
3. 幾個字合起來才是一個意思，分開寫的中文會讓他誤會%s。
4. 寫著「沒寫」的，補上。
不要挑：
- 意思對，只是寫得短、寫得籠統，或是可以寫得更漂亮
- 列了兩三個意思，其中一個就是這一句的意思
- 括號裡寫的是這一格在做什麼，而且沒有寫錯
- 中文的順序跟整句不一樣（格子照外語的順序排，本來就會這樣）%s

換上去的中文：
- 越短越好，最多 12 個字，台灣人平常講的話。不要出現文法名稱（不定詞、助動詞、過去分詞、介系詞、子句、完成式、詞尾、敬語形這一類都不要），不要夾外語。
- 本身有意思的字，寫它在這一句的意思就好%s。
- 只是幫忙造句的字，用（）寫它在做什麼。下面這些情形一律照這樣寫，不要自己換說法：
%s
輸出：一格一行，「編號｜格號｜外語｜換成的中文」，照編號順序。沒有要換的句子不用寫；整份都沒有就只寫「沒有」。不要寫別的字。
'''
HEAD = {
    'en': '''你是教台灣人英文的老師，正在校對一個從零開始學英文的 App。學生完全不會英文，他會照格子下面的中文去記「這個字是什麼意思」，所以每一格的中文都要是「這個字在這一句裡的意思」。
下面一行是一句：編號. 英文　｜　整句的中文　｜　拆開的格子，寫成「格號 英文＝現在的中文」。
''' + RULE % ('（I was sleeping when you called 的 when 寫成「什麼時候」）', '（want to go 的 to 寫成「到、去」）', '（Is there a bus? 拆成「是」「那裡」）', '\n- it、they、that、one 這種代替前面那個東西的字，寫「它」「他們」「那個」「一個」就好，不用寫成它指的那樣東西', '（sure＝確定、take＝花（時間）、get＝拿到、like＝像）', '''  want to go、nice to meet、easy to use 的 to＝（接要做的事）
  問句開頭的 do、does＝（問句用）；問以前的事的 did＝（問以前的事）；don't、doesn't＝不；didn't＝（以前）沒有
  正在做的 is、are、am＝（正在…）；那時候正在做的 was、were＝（那時候在…）；I'm waiting 的 I'm＝我（正在…）
  已經、曾經的 have、has、had＝（已經、曾經）；一直到現在的 been＝（一直）
  被怎麼樣的 is、are、was、were、be＝（被…）
  後面接一整句的 that＝（接後面那句）；someone who、the one that 這種說明前面那個的 who、that、which＝（說明是哪個）
  講天氣、時間、遠近的 it＝（講天氣）、（講時間）、（講遠近）；it's hard to say 這種先說感想的 it＝（指後面那件事）
  幾個字合起來才是一個意思：第一格寫合起來的意思，後面那幾格寫（跟前面一起）。Is there a bus 的 Is＝有…嗎、there＝（跟前面一起）；have to 的 have＝必須、to＝（跟前面一起）；look forward to 的 look＝期待、forward 和 to＝（跟前面一起）；would like 的 would＝想要、like＝（跟前面一起）；going to call 的 going＝要、會，to＝（跟前面一起）
'''),
    'ja': '''你是教台灣人日文的老師，正在校對一個從零開始學日文的 App。學生完全不會日文，他會照格子下面的中文去記「這個詞是什麼意思」，所以每一格的中文都要是「這個詞在這一句裡的意思」。
下面一行是一句：編號. 日文　｜　整句的中文　｜　拆開的格子，寫成「格號 日文＝現在的中文」。
''' + RULE % ('（鍵は机の上にあります 的 あります 寫成「有」，這一句是「在」；値段が高い 的 高い 寫成高度的「高」）', '（来るそうです 的 そうです 寫成「是那樣」，這一句是聽來的）', '（気になる 拆成「精神」「變成」）', '\n- は、が、を、に、で、ね、よ 這種小字黏在前一格，沒有另外寫中文\n- 「A和」「拍也」「朋友的」這種照日文順序直接排的寫法', '（高い＝貴、して＝換成）', '''  〜て います、〜て いる＝（正在…、…著）；〜て いません＝（沒在…、還沒…）；〜て あります＝（已經…好了、…著）；〜て ください＝請…
  〜て みます＝試試看；〜て おきます＝先…好；〜て しまいました＝（不小心…了）；〜て もらいます＝請人…；〜て くれます＝幫我…；〜て いただけますか＝可以幫我…嗎
  聽來的 そうです＝聽說；看起來的 そうです＝看起來；聽到、別人說的 って＝（別人說的內容）
  幾個詞合起來才是一個意思，分開寫會看不懂的：第一格寫合起來的意思，後面那幾格寫（跟前面一起）。気に なります 的 気に＝在意、なります＝（跟前面一起）
''')}


AGAIN = '''你是教台灣人%s的老師，正在替一個從零開始學%s的 App 做最後一次校對。句子拆成一格一格，每一格下面寫「這一格在這一句裡是什麼意思」，學生完全不會%s，會照著記。
下面一行是一句：編號. 外語　｜　整句的中文　｜　拆開的格子，寫成「格號 外語＝中文」。前面有 ★ 的格子，中文是剛剛換過的。

請只看有 ★ 的格子，挑出「換錯了」的：在這一句裡不是那個意思、會讓他學錯，或是中文讀不通。
這些是故意這樣寫的，不要挑：
- （跟前面一起）＝這一格要跟前面那一格合起來看，合起來的意思寫在前面那一格
- （）裡寫的是這個字在這一句做什麼，例如（接要做的事）、（問句用）、（正在…）、（被…）、（說明情況）
- 意思對，只是短、籠統、或是可以寫得更漂亮；有幾個意思、其中一個對就可以
- 中文的順序跟整句不一樣
沒有把握就不要挑。

輸出一格一行：「編號｜格號｜外語｜應該寫什麼」。沒有換錯的就只寫「沒有」。不要寫別的字。
'''


def h10(s):
    return hashlib.sha1(s.encode()).hexdigest()[:10]


def load():
    d = json.load(open(DB, encoding='utf-8')) if os.path.exists(DB) else {}
    for l in ('ja', 'en'):
        x = d.setdefault(l, {})
        x.setdefault('m', {}); x.setdefault('hold', {})
        x['ok'] = {k: set(' '.join(v).split()) for k, v in x.get('ok', {}).items()}
    return d


def save(d):
    out = {}
    for l, x in d.items():
        ok = {k: [' '.join(sorted(v)[i:i + 16]) for i in range(0, len(v), 16)] for k, v in x['ok'].items()}
        out[l] = {'m': dict(sorted(x['m'].items())), 'hold': x['hold'], 'ok': ok}
    s = json.dumps(out, ensure_ascii=False, indent=0)
    open(DB + '.new', 'w', encoding='utf-8', newline='\n').write(s)
    os.replace(DB + '.new', DB)


def rows(lang, d):
    """每一句現在的格子（換過的已經換上去）"""
    p = subprocess.run(['node', os.path.join(ROOT, 'tools', 'gloss.mjs'), lang], capture_output=True, creationflags=0x08000000)
    if p.returncode:
        sys.exit(p.stderr.decode('utf-8', 'replace')[-900:])
    R = json.loads(p.stdout.decode('utf-8'))
    for x in R:
        x['base'] = [list(t) for t in x['tl']]
    return fresh(lang, d, R)


def fresh(lang, d, R):
    M = d[lang]['m']
    for x in R:
        m = M.get(x['k'], {})
        x['tl'] = [[a, m.get(k, zh), k] for a, zh, k in x['base']]
        x['m'] = any(k in m for _, _, k in x['tl'])
        x['h'] = h10(x['k'] + json.dumps([[a, z] for a, z, _ in x['tl']], ensure_ascii=False))
    return R


def tidy(s):
    s = re.sub(r'\s+', '', s.strip().strip('。｜|')).replace('(', '（').replace(')', '）').replace(',', '、').replace('...', '…').replace('……', '…').replace('～', '…').replace('〜', '…')
    return re.sub(r'^=|^＝', '', s)


def ask(lang, model, xs, tag):
    """問一份 → {第幾句: {格子的名字: 新的中文}}；答案看不懂就回 None"""
    N = {'ja': '日文', 'en': '英文'}[lang]; star = lambda x, j: '★' if tag == 's' and x['tl'][j][1] != x['base'][j][1] else ''
    q = (AGAIN % (N, N, N) if tag == 's' else HEAD[lang]) + '\n' + '\n'.join('%d. %s　｜　%s　｜　%s' % (i + 1, x['t'], x['zh'], '　／　'.join('%s%d %s＝%s' % (star(x, j), j + 1, a, z or '沒寫') for j, (a, z, _) in enumerate(x['tl']))) for i, x in enumerate(xs))
    os.makedirs(W, exist_ok=True)
    f = W + '%s_%s_%s_%s' % (lang, model, tag, h10(q))
    if not os.path.exists(f + '.a'):
        open(f + '.q', 'w', encoding='utf-8').write(q)
        subprocess.run(['python', ASK, model, f + '.q', f + '.a_'], capture_output=True, creationflags=0x08000000)
        if not os.path.exists(f + '.a_') or not open(f + '.a_', encoding='utf-8').read().strip():
            return None
        os.replace(f + '.a_', f + '.a')
    s, out, n = open(f + '.a', encoding='utf-8').read(), {}, 0
    norm = lambda t: re.sub(r'[\W_]+', '', t).lower()
    for l in s.splitlines():
        c = re.split(r'\s*[｜|]\s*', l.strip().strip('｜|').strip().replace('★', ''))
        if len(c) < 4 or not re.fullmatch(r'\d+\.?', c[0]) or not re.fullmatch(r'\d+', c[1]):
            continue
        n += 1
        i, j, zh = int(c[0].strip('.')) - 1, int(c[1]) - 1, tidy(c[3])
        if not 0 <= i < len(xs) or not zh or zh in ('不變', '沒有', '不用換'):
            continue
        tl = xs[i]['tl']
        if not (0 <= j < len(tl) and norm(tl[j][0]) == norm(c[2])):                      # 格號寫錯了：用字找
            js = [j for j, t in enumerate(tl) if norm(t[0]) == norm(c[2])]
            if len(js) != 1:
                continue
            j = js[0]
        if zh != tl[j][1]:
            out.setdefault(i, {})[tl[j][2]] = zh
    if not n and '沒有' not in s[-40:]:
        os.replace(f + '.a', f + '.bad')
        return None
    return out


def nos(args):
    out = set()
    for a in args:
        if re.fullmatch(r'\d+(-\d+)?', a):
            x = [int(v) for v in a.split('-')]
            out |= set(range(x[0], x[-1] + 1))
    return out


def batches(xs):
    return [xs[i:i + PER] for i in range(0, len(xs), PER)]


def run(lang, args):
    d = load(); D = d[lang]; R = rows(lang, d); only = nos(args); t0 = time.time()
    R = [x for x in R if not only or x['no'] in only]
    was = collections.defaultdict(set)                                                  # 這一句換過哪些樣子：換回以前的就不再換
    for turn in range(1, 5):
        ok = D['ok'].setdefault(FIRST, set())
        todo = [x for x in R if x['h'] not in ok and x['k'] not in D['hold']]
        if turn > 1:
            todo = [x for x in todo if x['m']]
        if not todo:
            break
        bs = batches(todo)
        print('%s 第 %d 輪：%d 句、%d 份' % (lang, turn, len(todo), len(bs)), flush=True)
        done = [0, 0, 0]

        def one(b):
            for k in range(3):
                try:
                    r = ask(lang, FIRST, b, 'r%d' % turn)
                except Exception as e:
                    r = None; print('  ⚠', e, flush=True)
                if r is not None:
                    break
                time.sleep(20 * (k + 1))
            with lock:
                done[0] += 1
                if r is None:
                    done[2] += 1; print('  ⚠ 這一份沒有答案', b[0]['no'], flush=True); return
                for i, x in enumerate(b):
                    f = {k: z for k, z in r.get(i, {}).items() if (x['k'], k, z) not in was}
                    if not f:
                        ok.add(x['h']); continue
                    done[1] += len(f)
                    for a, z, k in x['tl']:
                        was[(x['k'], k, z)] = 1
                    D['m'].setdefault(x['k'], {}).update(f)
                save(d)
                if done[0] % 10 == 0 or done[0] == len(bs):
                    print('  %d／%d 份，換了 %d 格，%.0f 分鐘' % (done[0], len(bs), done[1], (time.time() - t0) / 60), flush=True)
        with cf.ThreadPoolExecutor(J) as ex:
            list(ex.map(one, bs))
        fresh(lang, d, R)
        if done[2]:
            print('  有 %d 份沒有答案，等一下再跑一次' % done[2]); return
    for x in R:                                                                         # 問了四輪還在改：留給人看
        if x['h'] not in D['ok'][FIRST] and x['m']:
            D['hold'].setdefault(x['k'], {'why': '一直改'})
    save(d)
    print('%s：換了 %d 句' % (lang, sum(1 for x in R if x['m'])))


def second(lang, args):
    """換過的，請第二個 AI 看一次：它說不對的留給人看"""
    d = load(); D = d[lang]; R = rows(lang, d); only = nos(args)
    ok = D['ok'].setdefault(SECOND, set())
    todo = [x for x in R if x['m'] and x['h'] not in ok and (not only or x['no'] in only)]
    bs = batches(todo); n = [0, 0]
    print('%s 請 %s 看換過的：%d 句、%d 份' % (lang, SECOND, len(todo), len(bs)), flush=True)

    def one(b):
        r = None
        for k in range(3):
            try:
                r = ask(lang, SECOND, b, 's')
            except Exception as e:
                print('  ⚠', e, flush=True)
            if r is not None:
                break
            time.sleep(20)
        with lock:
            n[0] += 1
            if r is None:
                print('  ⚠ 這一份沒有答案', flush=True); return
            for i, x in enumerate(b):
                mine = d[lang]['m'].get(x['k'], {})
                f = {k: z for k, z in r.get(i, {}).items() if k in mine}                 # 只看換過的那幾格
                if f:
                    n[1] += 1; D['hold'][x['k']] = {'no': x['no'], SECOND: f}
                ok.add(x['h'])
            save(d)
            if n[0] % 10 == 0 or n[0] == len(bs):
                print('  %d／%d 份，講不攏 %d 句' % (n[0], len(bs), n[1]), flush=True)
    with cf.ThreadPoolExecutor(J) as ex:
        list(ex.map(one, bs))


def show(lang, args):
    d = load(); R = rows(lang, d); q = [a for a in args if not re.fullmatch(r'\d+(-\d+)?', a)]
    C = collections.defaultdict(collections.Counter); n = 0
    for x in R:
        for (a, z, k), (_, b, _) in zip(x['tl'], x['base']):
            if z != b:
                n += 1; w = re.sub(r'#\d+$', '', k); C[w][z] += 1
                if q and w == q[0]:
                    print(x['no'], x['t'], '｜', x['zh'], '｜', a, '：', b, '→', z)
    if not q:
        print('%s 換了 %d 格' % (lang, n))
        for w, c in sorted(C.items(), key=lambda y: -sum(y[1].values()))[:int(os.environ.get('TOP', 60))]:
            print(w, sum(c.values()), '｜', '　'.join('%s %d' % y for y in c.most_common(8)))


SAME = '''下面是一個教台灣人%s的 App。同一個字在不同句子裡，格子下面寫的中文是一句一句分開想的，所以意思一樣的常常寫成好幾種。
一行一個字：「字｜寫法（幾句）／寫法（幾句）…」。

請把「同一個字、意思一樣、只是寫法不同」的統一成一種：
- 挑最短、完全不會的人最看得懂的那一種，通常是次數最多的；可以用它本來就有的寫法，也可以稍微改寫
- （）裡寫的是這個字在這一句做什麼，做的事一樣就統一（「（接感謝的原因）」「（說明謝什麼）」→ 同一種）
- 意思不一樣的絕對不要併（just＝剛剛、just＝只，是兩件事；「在」「在（時間）」可以併成「在」，「在…旁邊」不行）
- 合起來的片語（有…嗎、必須、期待）不要動
- 不要出現文法名稱

輸出一行一個要改的：「字｜原本的寫法｜改成」。不用改的不要寫。整份都不用改就只寫「沒有」。不要寫別的字。

%s'''


def same(lang, args):
    d = load(); D = d[lang]; R = rows(lang, d); C = collections.defaultdict(collections.Counter)
    word = lambda k: re.sub(r'#\d+$', '', k)
    if args:                                                                            # 套上去
        T = {}
        for l in open(args[0], encoding='utf-8'):
            c = re.split(r'\s*[｜|]\s*', l.strip())
            if len(c) >= 3 and c[2] and not l.startswith('#'):
                T[(c[0], c[1])] = tidy(c[2])
        good = {x['k']: x['h'] in D['ok'].get(FIRST, set()) for x in R}; n = 0
        for x in R:
            m = D['m'].get(x['k'], {})
            for k in m:
                z = T.get((word(k), m[k]))
                if z and z != m[k]:
                    m[k] = z; n += 1
        for x in fresh(lang, d, R):
            if good[x['k']]:
                D['ok'][FIRST].add(x['h'])
        save(d); print('%s 統一了 %d 格' % (lang, n)); return
    for x in R:
        for (a, z, k), (_, b, _) in zip(x['tl'], x['base']):
            if z != b:
                C[word(k)][z] += 1
    L = ['%s｜%s' % (w, '／'.join('%s（%d）' % y for y in c.most_common(40))) for w, c in sorted(C.items(), key=lambda y: -sum(y[1].values())) if len(c) > 1]
    os.makedirs(W, exist_ok=True); bs, b = [], []
    for l in L:
        b.append(l)
        if sum(map(len, b)) > 3500:
            bs.append(b); b = []
    bs += [b] if b else []
    out = [None] * len(bs); print('%s 有好幾種寫法的字 %d 個、%d 份' % (lang, len(L), len(bs)), flush=True)

    def one(i):
        q = SAME % ('日文' if lang == 'ja' else '英文', '\n'.join(bs[i])); f = W + 'same_%s_%s' % (lang, h10(q))
        if not os.path.exists(f + '.a'):
            open(f + '.q', 'w', encoding='utf-8').write(q)
            subprocess.run(['python', ASK, FIRST, f + '.q', f + '.a'], capture_output=True, creationflags=0x08000000)
        out[i] = open(f + '.a', encoding='utf-8').read().strip() if os.path.exists(f + '.a') else ''
    with cf.ThreadPoolExecutor(J) as ex:
        list(ex.map(one, range(len(bs))))
    f = W + 'same_%s.txt' % lang; n = 0
    with open(f, 'w', encoding='utf-8') as g:
        for a in out:
            for l in (a or '').splitlines():
                c = re.split(r'\s*[｜|]\s*', l.strip())
                if len(c) >= 3 and c[1] in C.get(c[0], {}) and tidy(c[2]) != c[1]:
                    n += 1; g.write('%s｜%s｜%s｜%d 句\n' % (c[0], c[1], tidy(c[2]), C[c[0]][c[1]]))
    print('要統一的 %d 種，看過再套：python tools/gloss.py same %s %s；沒有答案的 %d 份' % (n, lang, f, sum(not a for a in out)))


def look(lang):
    d = load(); R = {x['k']: x for x in rows(lang, d)}
    for k, v in d[lang]['hold'].items():
        x = R.get(k)
        if x:
            print(x['no'], x['t'], '｜', x['zh'], '｜', '／'.join('%s＝%s' % (a, z) for a, z, _ in x['tl']), '｜', json.dumps({a: b for a, b in v.items() if a != 'no'}, ensure_ascii=False))
    print('%s 留給人看 %d 句' % (lang, len(d[lang]['hold'])))


def gate():
    d = load(); bad = 0
    for lang in ('ja', 'en'):
        R = rows(lang, d); D = d[lang]; ok = D['ok'].get(FIRST, set()); no = [x for x in R if x['h'] not in ok and x['k'] not in D['hold']]
        long = [(x['no'], a, z) for x in R for (a, z, _), (_, b, _) in zip(x['tl'], x['base']) if z != b and len(z) > 14]
        dead = [k for k in D['m'] if k not in {x['k'] for x in R}]
        print('%s：%d 句，還沒問 %d 句，講不攏還沒看 %d 句，換過 %d 句；中文太長 %d 格%s' % (lang, len(R), len(no), len(D['hold']), sum(x['m'] for x in R), len(long), '；課文已經沒有的 %d 句' % len(dead) if dead else ''))
        for x in no[:5]:
            print('   還沒問', x['no'], x['t'])
        for x in long[:8]:
            print('   太長', *x)
        bad += len(no) + len(D['hold'])
    sys.exit(1 if bad else 0)


def pack(lang, *data):
    """打包時用：每一句換過的那幾格，掛到 cz（格子的字一樣、中文不一樣的那幾格）"""
    M = load()[lang]['m']; n = 0

    def deep(o):
        nonlocal n
        if isinstance(o, list):
            for v in o:
                deep(v)
        elif isinstance(o, dict):
            if isinstance(o.get('t'), str) and o.get('zh') and 'gl' not in o:
                m = M.get('%s｜%s' % (o['t'], o['zh']))
                if m:
                    o['cz'] = m; n += 1
            for k, v in list(o.items()):
                if k not in ('bad', 'word', 'wx', 'cz') and isinstance(v, (dict, list)):
                    deep(v)
    for x in data:
        deep(x)
    return n


if __name__ == '__main__':
    a = sys.argv[1:]; langs = [x for x in a if x in ('ja', 'en')] or ['en', 'ja']; rest = [x for x in a[1:] if x not in ('ja', 'en')]
    if a[:1] == ['run']:
        for l in langs:
            run(l, rest)
    elif a[:1] == ['second']:
        for l in langs:
            second(l, rest)
    elif a[:1] == ['show']:
        for l in langs:
            show(l, rest)
    elif a[:1] == ['same']:
        for l in langs:
            same(l, rest)
    elif a[:1] == ['look']:
        for l in langs:
            look(l)
    elif a[:1] == ['gate']:
        gate()
    else:
        print(open(__file__, encoding='utf-8').read().split('import ')[0])
