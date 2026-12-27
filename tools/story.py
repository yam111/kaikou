# 「讀故事」（content/ja|en/rNN.txt，601～）：讀取、檢查、打包。格式寫在 content/STORY.md
#   python tools/story.py lint [ja|en]           檢查
#   python tools/story.py miss [ja|en] [3 4]     還沒有中文的字，附上出現的句子（補到課文最下面的 W）
#   python tools/story.py fill [ja|en]           還沒有中文的字請 AI 寫進 _story.txt
#   python tools/story.py show ja 3              印成一頁一頁的樣子，念一遍用
#   python tools/story.py asks ja                每一題的答案指到哪一句
# 最重要的兩條：看得到的每個字點下去都要有中文；每一題的答案，故事裡真的有那一句。
import glob, os, re, subprocess, sys
import course as C
import zero as Z

ASK = 'C:/tmp/lang_method/test/ask.py'                                  # 把一份題目丟給 AI
MAXLEN = {'ja': {1: 24, 2: 34, 3: 44}, 'en': {1: 10, 2: 15, 3: 20}}      # 一句最長：日文幾個字、英文幾個單字
SIZE = {1: (25, 42), 2: (42, 65), 3: (50, 90)}                          # 一話幾句


class Bad(Exception):
    pass


def files(lang):
    return sorted(glob.glob(os.path.join(C.ROOT, 'content', lang, 'r[0-9][0-9].txt')))


def pair(t, ln):
    """外語=中文 → {t, zh}。中文裡可以有等號"""
    a, eq, b = t.partition('=')
    if not eq:
        raise Bad('第 %d 行：選項要寫成「外語=中文」：%s' % (ln, t))
    return {'t': a.strip(), 'zh': b.strip()}


def parse(path):
    lang = 'ja' if '/ja/' in path.replace('\\', '/') else 'en'
    d = {'lang': lang, 'path': path, 'new': [], 'pages': [], 'asks': [], 'tip': None, 'say': [], 'word': {}, 'cast': {}}
    for ln, raw in enumerate(open(path, encoding='utf-8-sig'), 1):
        l = raw.strip()
        if not l or l.startswith('//'):
            continue
        tag, body = l[0], l[1:].strip()
        p = [x.strip() for x in body.split('|')]

        def need(lo, hi, what):
            if not lo <= len(p) <= hi:
                raise Bad('第 %d 行：%s 要 %d～%d 格，現在 %d 格：%s' % (ln, what, lo, hi, len(p), l))
        if tag == '@':
            k, _, v = body.partition(' ')
            if k == 'cast':
                for it in re.split(r'[;；]', v):
                    if '=' in it:
                        a, _, b = it.partition('=')
                        d['cast'][a.strip()] = b.strip()
            else:
                d[k] = v.strip()
        elif tag == 'B':
            need(2, 4, '新字「B 外語 | 中文 | 說明 | 圖」')
            d['new'].append({'k': 'block', 't': p[0], 'zh': p[1], 'note': p[2] if len(p) > 2 else '', 'pic': p[3] if len(p) > 3 else '', 'ln': ln})
        elif tag == 'P':
            d['pages'].append({'k': 'page', 'pic': '' if body == '-' else body, 'x': [], 'ln': ln})
        elif tag in '->*':
            if not d['pages']:
                raise Bad('第 %d 行：前面要先有一頁 P：%s' % (ln, l))
            need(3 if tag == '>' else 2, 3 if tag == '>' else 2, '「- 旁白 | 中文」「> 誰 | 外語 | 中文」「* 紙上的字 | 中文」')
            x = {'t': p[1], 'zh': p[2], 'who': p[0]} if tag == '>' else {'t': p[0], 'zh': p[1]}
            d['pages'][-1]['x'].append({**x, **({'paper': 1} if tag == '*' else {}), 'ln': ln})
        elif tag == 'Q':
            need(5, 5, '中文題「Q 題目 | 對的 | 錯的 | 錯的 | 頁-句」')
            d['asks'].append({'k': 'ask', 'zh': p[0], 'opts': [{'zh': o} for o in p[1:4]], 'at': p[4], 'ln': ln})
        elif tag == 'q':
            need(6, 6, '外語題「q 題目 | 中文 | 對的=中文 | 錯的=中文 | 錯的=中文 | 頁-句」')
            d['asks'].append({'k': 'ask', 't': p[0], 'zh': p[1], 'opts': [{**pair(o, ln), 'ln': ln} for o in p[2:5]], 'at': p[5], 'ln': ln})
        elif tag == 'T':
            need(4, 4, '帶走一個講法「T 標題 | 內文 | 例子 | 中文」')
            d['tip'] = {'k': 'tip', 'title': p[0], 'text': p[1], 't': p[2], 'zh': p[3], 'ln': ln}
        elif tag == 'S':
            need(2, 2, '講一遍「S 外語 | 中文」')
            d['say'].append({'k': 'recall', 't': p[0], 'zh': p[1], 'ln': ln})
        elif tag == 'W':
            for it in re.split(r'[;；]', body):
                if '=' in it:
                    a, _, b = it.partition('=')
                    d['word'][a.strip()] = b.strip()
        else:
            raise Bad('第 %d 行：看不懂的開頭「%s」：%s' % (ln, tag, l))
    for a in d['asks']:
        m = re.match(r'(\d+)-(\d+)$', a['at'])
        if not m:
            raise Bad('第 %d 行：答案在哪一句要寫成「頁-句」：%s' % (a['ln'], a['at']))
        a['at'] = [int(m.group(1)) - 1, int(m.group(2)) - 1]
    return d


def load(lang):
    return [parse(f) for f in files(lang)]


def sents(d):
    """這一話所有的外語：(種類, 項目)。new 新字、say 他要講的、read 故事、paper 紙上的字、ask 題目和選項、tip 例子"""
    for x in d['new']:
        yield 'new', x
    for g in d['pages']:
        for x in g['x']:
            yield 'paper' if x.get('paper') else 'read', x
    for a in d['asks']:
        if a.get('t'):
            yield 'ask', a
        for o in a['opts']:
            if o.get('t'):
                yield 'ask', o
    if d['tip'] and d['tip']['t']:
        yield 'tip', d['tip']
    for x in d['say']:
        yield 'say', x


def titles(lang, ds):
    """每一話的標題也是外語"""
    return [{'t': d['title'], 'zh': d['zh'], 'ln': 0} for d in ds]


def shared(lang):
    """故事共用的字（content/<語言>/_story.txt，一行一個「外語=中文」）；哪一話意思不一樣，寫在那一話的 W"""
    p = os.path.join(C.ROOT, 'content', lang, '_story.txt')
    ls = open(p, encoding='utf-8').read().split('\n') if os.path.exists(p) else []
    return {Z.key(lang, l.partition('=')[0]): l.partition('=')[2].strip() for l in ls if '=' in l and not l.startswith('//')}


def known(lang):
    """App 裡點字查得到中文的：共用的那一份（_common.txt）＋故事共用的字"""
    return {**{Z.key(lang, k): v for k, v in C.common(lang).items()}, **shared(lang)}


def gloss(d, com):
    """這一話點得到中文的字"""
    g = {**com, **{Z.key(d['lang'], k): v for k, v in d['word'].items()}}
    for x in d['new']:
        Z.learn(d['lang'], x, com, g)
    return {k: v for k, v in g.items() if v}


# 辭典只看單字、常挑到另一個念法的（曜日、私、七時…）：兩種都換成同一個再比，剩下的才要人看
SURE = [('わたくし', 'わたし'), ('にっぽんご', 'にほんご'), ('ようひ', 'ようび'), ('たんじょうひ', 'たんじょうび'), ('ななじ', 'しちじ'), ('ろくふん', 'ろっぷん'),
        ('じゅうふん', 'じゅっぷん'), ('じゅうぶん', 'じゅっぷん'), ('なんか', 'なにか'), ('なんが', 'なにが'), ('なんも', 'なにも'), ('なんを', 'なにを'), ('おははさん', 'おかあさん'),
        ('おあねさん', 'おねえさん'), ('あす', 'あした'), ('じゅうぽん', 'じゅっぽん')]


def sure(k):
    for a, b in SURE:
        k = k.replace(a, b)
    return k


def lint(lang, ds=None):
    from build import VOICE
    ds, com, out = ds or load(lang), known(lang), []
    for i, d in enumerate(ds):
        err, warn = [], []
        E = lambda ln, m: err.append('第 %s 行：%s' % (ln, m) if ln else m)
        W = lambda ln, m: warn.append('第 %s 行：%s' % (ln, m) if ln else m)
        for k in ('no', 'title', 'zh', 'sum', 'lv', 'voice'):
            if not d.get(k):
                E(0, '少了 @%s' % k)
        lv = int(d['lv'])
        if int(d['no']) != i + 1:
            E(0, '編號要照順序：第 %d 個檔寫的是 %s' % (i + 1, d['no']))
        for who, v in [('旁白', d['voice']), *d['cast'].items()]:
            if v not in VOICE[lang]:
                E(0, '沒有這個聲音：%s=%s' % (who, v))
        lines = [x for g in d['pages'] for x in g['x']]
        used = {x['who'] for x in lines if x.get('who')}
        if used - set(d['cast']):
            E(0, '@cast 少了：%s' % '、'.join(used - set(d['cast'])))
        if set(d['cast']) - used:
            E(0, '@cast 多了：%s' % '、'.join(set(d['cast']) - used))
        n = sum(not x.get('paper') for x in lines)
        if not SIZE[lv][0] <= n <= SIZE[lv][1]:
            W(0, '這一話 %d 句（第 %d 級大概 %d～%d 句）' % (n, lv, *SIZE[lv]))
        if not 3 <= len(d['new']) <= 5:
            E(0, '新字要 3～5 個，現在 %d 個' % len(d['new']))
        if not 4 <= len(d['asks']) <= 5:
            E(0, '題目要 4～5 題，現在 %d 題' % len(d['asks']))
        if not 3 <= len(d['say']) <= 5:
            E(0, '講一遍要 3～5 句，現在 %d 句' % len(d['say']))
        if not d['tip']:
            E(0, '少了「帶走一個講法」T')
        for g in d['pages']:
            if not 1 <= len(g['x']) <= 12:
                E(g['ln'], '一頁要 1～12 句，現在 %d 句' % len(g['x']))
        for a in d['asks']:
            p, s = a['at']
            if not (p < len(d['pages']) and s < len(d['pages'][p]['x'])):
                E(a['ln'], '答案指到的那一句不存在：%d-%d' % (p + 1, s + 1))
            if (lv > 1) != bool(a.get('t')):
                E(a['ln'], '第 1 級用中文問（Q），第 2、3 級用外語問（q）')
            if len({o['zh'] for o in a['opts']}) < 3:
                E(a['ln'], '選項重複了：%s' % a['zh'])
        text = ' '.join(Z.key(lang, x['t']) for x in lines)
        for x in d['new']:
            k = Z.key(lang, x['t'].replace('〜', ''))
            if k not in (text if lang == 'en' else text.replace(' ', '')):
                W(x['ln'], '新字在故事裡沒有原樣出現：%s' % x['t'])
        g = gloss(d, com)
        d['miss'] = {}
        for kind, x in [*sents(d), ('read', {'t': d['title'], 'zh': d['zh'], 'ln': 0})]:
            t, ln = x['t'], x['ln']
            if not x['zh']:
                E(ln, '少了中文：%s' % t)
            if kind == 'paper':
                continue
            for w in Z.cover(lang, t, g):
                d['miss'].setdefault(w, []).append((t, x['zh']))
            size = len(C.plain(C.PUNC.sub('', t))) if lang == 'ja' else len(C.en_words(t))
            if kind == 'read' and max([len(C.plain(C.PUNC.sub('', s))) if lang == 'ja' else len(C.en_words(s)) for s in re.split(r'(?<=[。？！.?!])', t)]) > MAXLEN[lang][lv]:
                W(ln, '這句太長（%d）：%s' % (size, C.plain(t) if lang == 'ja' else t))
            if lang == 'ja':
                left = C.RUBY.sub('', t)
                if re.search('[%s]' % C.KANJI, left):
                    E(ln, '漢字沒標讀音：%s' % t)
                if re.search('[0-9０-９A-Za-z]', left):
                    E(ln, '數字或英文字母要標讀音：%s' % t)
                if re.search(r'(?:[、。？！]|(?<=[^\s「『])…)(?=[^\s」』、。？！…])', t):
                    E(ln, '標點後面要空一格（不然羅馬拼音會黏在一起）：%s' % t)
                a, b = C.norm_ja(C.kana(t)), C.norm_ja(C.reading(C.plain(t)))
                if a != b and sure(a) != sure(b):
                    W(ln, '讀音跟辭典不同，再確認：%s 你寫「%s」辭典「%s」' % (C.plain(t), a, b))
            elif re.search('[　-鿿＀-￯]', t):
                E(ln, '英文裡有全形字：%s' % t)
        bad = C.SIMP & set(''.join(x['zh'] + x.get('note', '') + x.get('text', '') for _, x in sents(d)) + d['zh'] + d['sum'])
        if bad:
            W(0, '中文可能有簡體字：%s' % ''.join(sorted(bad)))
        if d['miss']:
            E(0, '%d 個字點了沒有中文：%s' % (len(d['miss']), '、'.join(list(d['miss'])[:12])))
        out.append((d, err, warn))
    return out


def lexicon(lex, ds):
    """他會講到的句子（新字、講一遍）裡的漢字詞 → 讀音，補進手機比對用的詞典"""
    for d in ds:
        for kind, x in sents(d):
            if kind in ('new', 'say'):
                for w in C.tokens(x['t']):
                    a, b = C.norm_ja(C.plain(w)), C.norm_ja(C.kana(w))
                    if a != b:
                        lex.setdefault(a, b)
                    for m in C.RUBY.finditer(w):
                        lex.setdefault(C.norm_ja(m.group(1)), C.norm_ja(m.group(2)))


def curly(t):
    """英文的引號換成書上那種彎的"""
    t = re.sub(r"(?<=\w)'(?=\w)", '’', t)
    t = re.sub(r'(^|[\s(])"', r'\1“', t).replace('"', '”')
    return re.sub(r"(^|[\s“])'", r'\1‘', t).replace("'", '’')


RATE = {1: -8, 2: -2, 3: 4}                                               # 旁白念多快：第 1 級慢一點，第 3 級跟平常講話一樣


def pack(lang, au, pics):
    """打包給 App：→ [一話]。au(句子, 聲音, 語速) → 聲音代號"""
    out, com = [], known(lang)
    for d, err, _ in lint(lang):
        if err:
            print('✗ %s 有錯，跳過：%s' % (os.path.basename(d['path']), err[:3]))
            continue
        a, b = ('f', 'm') if lang == 'ja' else ('us-f', 'us-m')
        lv, r = int(d['lv']), RATE[int(d['lv'])]

        def full(x, voices, rate=0):
            if lang == 'ja' and x.get('t'):
                x['r'] = C.romaji(x['t'])
            if x.get('t'):
                x['a'] = [au(x, w, rate) for w in voices]
            x.pop('ln', None)
            return x
        words = {Z.key(lang, k): v for k, v in d['word'].items()}
        for x in d['new']:
            Z.learn(lang, x, com, words)
            if lang == 'ja':
                x['m'] = [Z.beats(w) for w in x['t'].split()]
            full(x, (a, b))
            if x['pic']:
                pics.add(x['pic'])
            for f in ('note', 'pic'):
                if not x[f]:
                    x.pop(f)
        toks = []
        for g in d['pages']:
            for x in g['x']:
                if x.get('paper'):
                    x.pop('ln')
                    continue
                toks += [Z.key(lang, w) for w in Z.toks(lang, x['t'])]
                full(x, (d['cast'][x['who']] if x.get('who') else d['voice'],), r)
                if lang == 'en':
                    x['t'] = curly(x['t'])
            g.pop('ln')
            if not g['pic']:
                g.pop('pic')
        for q in d['asks']:
            full(q, (a,), r)
            for o in q['opts']:
                full(o, (a,), r)
            q['ok'] = q['opts'][0]['zh']
        full(d['tip'], (a,))
        for i, x in enumerate(d['say']):
            full(x, (a, b))
        title = full({'t': d['title'], 'zh': d['zh']}, (d['voice'],), r)
        out.append({'no': 600 + int(d['no']), 'lv': lv, 'title': title, 'sum': d['sum'], 'cast': {k: v for k, v in d['cast'].items()} if lv < 3 else {},
                    'steps': d['new'] + d['pages'] + d['asks'] + [d['tip']], 'say': d['say'], 'word': {k: v for k, v in words.items() if v}, 'toks': list(dict.fromkeys(toks))})
    return out


FILL = {
    'ja': """你在幫一個正在學日文的台灣人，寫「點一個字就跳出來的中文」。下面每一行是一個字，後面是它在故事裡出現的句子和整句中文。
請寫出這個字「在這句裡」的意思：
1. 繁體中文、台灣用語，越短越好（最好 6 個字以內），看了馬上懂。不要寫詞性、不要寫文法術語、不要寫讀音。
2. 照這個字現在的樣子翻：来ました＝來了；ぬれて＝濕了；見えない＝看不到；歩け＝快走（命令，很兇）；話しやすい＝很好講話。後面接 います、ください 的，寫前面那一段的意思就好。
3. 要跟旁邊的字合起來才有意思的（気 が ついた＝發現；きっと …），把整塊寫在 "k"，中間照樣空格，例如 "k":"気[き] が ついた"。
4. 很粗、很隨便的字（お前、あいつ、おれ、食った、言え），中文後面加「（很粗，熟的人才用）」。
5. 助詞、だろう、のに 這種，寫它在這句裡做什麼，例如 のに＝明明…卻。
6. 人名、地名：大山[おおやま]さん＝大山先生、田中[たなか]さん＝田中先生、川島[かわしま]さん＝川島先生、ミキさん＝美紀、リンさん／リン＝小琳、ユウタくん＝雄太、もり駅＝森站、みなと駅＝港站。""",
    'en': """你在幫一個正在學英文的台灣人，寫「點一個字就跳出來的中文」。下面每一行是一個字，後面是它在故事裡出現的句子和整句中文。
請寫出這個字「在這句裡」的意思：
1. 繁體中文、台灣用語，越短越好（最好 6 個字以內），看了馬上懂。不要寫詞性、不要寫文法術語。
2. 照這個字現在的樣子翻：ate＝吃了；rings＝（電話）響；bigger＝比較大；closed＝關上了。
3. 要跟旁邊的字合起來才是這個意思的（picks up＝接電話；a lot＝很多；hangs up＝掛電話；copy shop＝影印店；left town＝離開這裡），把整塊寫在 "k"，全部小寫，例如 "k":"picks up"。
4. 人名、地名：Lin＝小琳、Danny＝丹尼、Daniel＝丹尼爾、Rose＝蘿絲、Jo＝喬、Marcus＝馬庫斯、Mr. Bell＝貝爾先生；Monday 是貓的名字時寫「星期一（貓的名字）」。""",
}
FILL_TAIL = '只回一個 JSON 陣列，每個字一個物件，id 照題號，k 是字（或整塊），zh 是中文。例：[{"id":1,"k":"傘[かさ]","zh":"傘"}]。每一題都要有。'


def ask(model, name, text):
    """丟一份題目給 AI，拿回 JSON 陣列"""
    import json, tempfile
    d = os.path.join(tempfile.gettempdir(), 'kk_story')
    os.makedirs(d, exist_ok=True)
    pf, of = os.path.join(d, name + '.txt'), os.path.join(d, name + '.out')
    open(pf, 'w', encoding='utf-8').write(text)
    if os.path.exists(of):
        os.remove(of)
    for go in range(3):
        subprocess.run([sys.executable, ASK, model, pf, of], capture_output=True, timeout=1600, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        try:
            return json.loads(re.search(r'\[.*\]', open(of, encoding='utf-8').read(), re.S).group())
        except Exception as e:
            print('  %s 第 %d 次沒成功：%s' % (name, go + 1, str(e)[:80]), flush=True)
    return []


def fill(lang, model='gpt', size=60):
    """還沒有中文的字，請 AI 照句子的意思寫，加進 _story.txt（寫完要自己看過一遍）"""
    from concurrent.futures import ThreadPoolExecutor
    miss = {}
    for d, _, _ in lint(lang):
        for w, ss in d['miss'].items():
            miss.setdefault(w, []).extend(x for x in ss[:2] if x not in miss.get(w, []))
    ws = list(miss)
    jobs = [ws[i:i + size] for i in range(0, len(ws), size)]
    print('%s 還沒有中文的 %d 個，分 %d 份問 %s' % (lang, len(ws), len(jobs), model), flush=True)

    def one(j):
        i, part = j
        body = '\n'.join('%d. %s　← %s' % (n + 1, w, '／'.join('%s（%s）' % x for x in miss[w][:3])) for n, w in enumerate(part))
        rs = ask(model, 'fill_%s_%d' % (lang, i), '%s\n%s\n\n%s' % (FILL[lang], FILL_TAIL, body))
        print('  第 %d 份：%d/%d' % (i + 1, len(rs), len(part)), flush=True)
        return [(r['k'].strip(), r['zh'].strip()) for r in rs if r.get('k') and r.get('zh')]
    with ThreadPoolExecutor(3) as ex:
        got = [x for rs in ex.map(one, enumerate(jobs)) for x in rs]
    p, have, new = os.path.join(C.ROOT, 'content', lang, '_story.txt'), shared(lang), []
    for k, zh in got:
        if Z.key(lang, k) not in have:
            have[Z.key(lang, k)] = zh
            new.append('%s=%s' % (k, zh.replace('=', '＝')))
    old = open(p, encoding='utf-8').read().rstrip() if os.path.exists(p) else '// 讀故事：點一個字跳出來的中文，每一話共用。一行一個「外語=中文」。哪一話意思不一樣，寫在那一話最下面的 W'
    open(p, 'w', encoding='utf-8', newline='\n').write(old + '\n' + '\n'.join(new) + '\n')
    print('%s 加了 %d 個，還缺 %d 個' % (lang, len(new), len({w for d, _, _ in lint(lang) for w in d['miss']})))


def main():
    cmd, args = sys.argv[1], sys.argv[2:]
    langs, nos = [a for a in args if a in ('ja', 'en')] or ['ja', 'en'], {int(a) for a in args if a.isdigit()}
    for lang in langs:
        if cmd == 'fill':
            fill(lang)
            continue
        try:
            rs = lint(lang)
        except Bad as e:
            sys.exit('%s ✗ %s' % (lang, e))
        for d, err, warn in rs:
            no = int(d['no'])
            if nos and no not in nos:
                continue
            name = '%s r%02d' % (lang, no)
            if cmd == 'lint':
                n = sum(len(g['x']) for g in d['pages'])
                print('%s %s　%d 頁 %d 句　錯 %d　提醒 %d' % (name, d['zh'], len(d['pages']), n, len(err), len(warn)))
                for m in err:
                    print('  ✗ ' + m)
                for m in warn:
                    print('  ・' + m)
            elif cmd == 'miss':
                for w, ss in d['miss'].items():
                    print('%s\t%s\t%s\t%s' % (name, w, ss[0][0], ss[0][1]))
            elif cmd == 'asks':
                for q in d['asks']:
                    x = d['pages'][q['at'][0]]['x'][q['at'][1]]
                    print('%s　%s → %s\n　　%s｜%s' % (name, q['zh'], q['opts'][0]['zh'], C.plain(x['t']) if lang == 'ja' else x['t'], x['zh']))
            elif cmd == 'show':
                print('\n＝＝ %s　%s　%s' % (name, C.plain(d['title']) if lang == 'ja' else d['title'], d['zh']))
                for i, g in enumerate(d['pages']):
                    print('—— 第 %d 頁 %s' % (i + 1, g['pic']))
                    for x in g['x']:
                        print('  %s%s　｜%s' % (x['who'] + '：' if x.get('who') else '［紙］' if x.get('paper') else '', C.plain(x['t']) if lang == 'ja' else x['t'], x['zh']))


if __name__ == '__main__':
    try:
        import fugashi  # noqa: F401  日文斷詞在另外一個環境裡
    except ImportError:
        sys.exit(subprocess.run([C.VENV, os.path.abspath(__file__)] + sys.argv[1:]).returncode)
    sys.stdout.reconfigure(encoding='utf-8')
    main()
