# 「讀故事」（content/ja|en/rNN.txt，601～）：讀取、檢查、打包。格式寫在 content/STORY.md
#   python tools/story.py lint [ja|en]           檢查
#   python tools/story.py miss [ja|en] [3 4]     還沒有中文的字，附上出現的句子（補到課文最下面的 W）
#   python tools/story.py fill [ja|en]           還沒有中文的字請 AI 寫進 _story.txt
#   python tools/story.py show ja 3              印成一頁一頁的樣子，念一遍用
#   python tools/story.py asks ja                每一題的答案指到哪一句
#   python tools/story.py sense ja 3             每一句的每個字點下去跳出什麼中文（看對不對）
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
    d = {'lang': lang, 'path': path, 'new': [], 'pages': [], 'asks': [], 'tip': None, 'say': [], 'word': {}, 'only': {}, 'cast': {}}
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
                    if '=' in it:                                        # 大山さん=om 大山先生：課文裡的名字、聲音、畫面上寫的中文名
                        a, _, b = it.partition('=')
                        v, _, zh = b.strip().partition(' ')
                        d['cast'][a.strip()] = {'v': v, 'zh': zh.strip()}
            else:
                d[k] = v.strip()
        elif tag == 'B':
            need(2, 4, '新字「B 外語 | 中文 | 說明 | 圖」')
            d['new'].append({'k': 'block', 't': p[0], 'zh': p[1], 'note': p[2] if len(p) > 2 else '', 'pic': p[3] if len(p) > 3 else '', 'ln': ln})
        elif tag == 'P':
            d['pages'].append({'k': 'page', 'pic': '' if body == '-' else body, 'x': [], 'ln': ln})
        elif tag in '->*=~':
            if not d['pages']:
                raise Bad('第 %d 行：前面要先有一頁 P：%s' % (ln, l))
            need(3 if tag == '>' else 2, 3 if tag == '>' else 2, '「- 旁白 | 中文」「> 誰 | 外語 | 中文」「* 紙上的字 | 中文」「= 紙上的字，會念 | 中文」「~ 聲音 | 中文」')
            x = {'t': p[1], 'zh': p[2], 'who': p[0]} if tag == '>' else {'t': p[0], 'zh': p[1]}
            d['pages'][-1]['x'].append({**x, **({'paper': 1} if tag == '*' else {'paper': 2} if tag == '=' else {'paper': 1, 'sfx': 1} if tag == '~' else {}), 'ln': ln})      # paper：紙條、招牌上的字。1 只給看（棋譜），2 旁白會念、也能點字；sfx：電話響、敲東西的聲音，也只給看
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
            need(2, 3, '講一遍「S 外語 | 中文 | 圖」（圖不寫就用最像的那一頁的）')
            d['say'].append({'k': 'recall', 't': p[0], 'zh': p[1], 'ln': ln, **({'pic': p[2].replace('-', '_')} if len(p) > 2 else {})})
        elif tag == 'W':
            for it in re.split(r'[;；]', body):
                if '=' in it:
                    a, _, b = it.partition('=')
                    m = re.match(r'(q?\d+-\d+|[qs]\d+|t)\s+(.+)$', a.strip())      # 只有那一句才這樣：3-5 第 3 頁第 5 句、q2 第 2 題、q2-1 第 2 題第 1 個選項、s1 講一遍第 1 句、t 小提示
                    (d['only'].setdefault(m.group(1), {}) if m else d['word'])[m.group(2) if m else a.strip()] = b.strip()
        else:
            raise Bad('第 %d 行：看不懂的開頭「%s」：%s' % (ln, tag, l))
    for i, g in enumerate(d['pages']):
        for j, x in enumerate(g['x']):
            x['id'] = '%d-%d' % (i + 1, j + 1)
    for i, a in enumerate(d['asks']):
        a['id'] = 'q%d' % (i + 1)
        for j, o in enumerate(a['opts']):
            o['id'] = 'q%d-%d' % (i + 1, j + 1)
    for i, x in enumerate(d['say']):
        x['id'] = 's%d' % (i + 1)
    if d['tip']:
        d['tip']['id'] = 't'
    for a in d['asks']:
        m = re.match(r'(\d+)-(\d+)$', a['at'])
        if not m:
            raise Bad('第 %d 行：答案在哪一句要寫成「頁-句」：%s' % (a['ln'], a['at']))
        a['at'] = [int(m.group(1)) - 1, int(m.group(2)) - 1]
    return d


def load(lang):
    return [parse(f) for f in files(lang)]


def sents(d):
    """這一話所有的外語：(種類, 項目)。new 新字、say 他要講的、read 故事、paper 只給看的紙條、ask 題目和選項、tip 例子"""
    for x in d['new']:
        yield 'new', x
    for g in d['pages']:
        for x in g['x']:
            yield 'paper' if x.get('paper') == 1 else 'read', x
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


def shared(lang, name='_story.txt'):
    """故事共用的字（content/<語言>/_story.txt，一行一個「外語=中文」）；哪一話意思不一樣，寫在那一話的 W"""
    p = os.path.join(C.ROOT, 'content', lang, name)
    ls = open(p, encoding='utf-8').read().split('\n') if os.path.exists(p) else []
    return {key(lang, l.partition('=')[0]): l.partition('=')[2].strip() for l in ls if '=' in l and not l.startswith('//')}


def known(lang):
    """每一話都查得到的字：全部課程共用的（_common.txt）＋故事共用的"""
    return {**{key(lang, k): v for k, v in C.common(lang).items()}, **shared(lang)}


def gloss(d, com):
    """這一話點得到中文的字"""
    lang = d['lang']
    g = {**com, **{key(lang, k): v for k, v in d['word'].items()}}
    for x in d['new']:
        g[key(lang, x['t'])] = x['zh']
        ws = key(lang, x['t']).split() if lang == 'ja' else []
        for w in ws if len(ws) > 1 else []:
            g.setdefault(w, x['zh'] if w == ws[0] else '')
    d['g1'] = {i: {key(lang, k): v for k, v in m.items()} for i, m in d['only'].items()}
    return {k: v for k, v in g.items() if v}


def key(lang, t):
    """一塊的代號：每個詞去掉標點，中間留空格"""
    m = re.match('」[ ]*(.+)', t.strip()) if lang == 'ja' else None         # 」と：引號後面的 と
    return ('」' if m else '') + ' '.join(k for k in (norm(lang, w) for w in (m.group(1) if m else t).split()) if k)


def norm(lang, w):
    """跟 App 查字用的整理一樣（js/text.js 的 gloss）"""
    w = re.sub('[<>、。，．！？!?…「」『』・:：;；"“”]', '', w)
    if lang == 'ja':
        return w
    return re.sub(r'^[^a-z0-9]+|[^a-z0-9]+$', '', w.lower().replace('’', "'"))


STOP = re.compile('[、。！？，．,.!?;；:：…]["”\'’」』]*$')                     # 這個詞後面有標點：一塊不會跨過去（Mr. 這種縮寫不算）

ENDS = re.compile('[。！？][」』]*$')


def tap(lang, x, g, only=None):
    """點這一句的每個字會跳出什麼：[(字, 查到的那一塊, 中文, 從第幾個字開始, 幾個字)]，查不到是 (字, '', '', …)。
    先找包含它的一整塊（最多 5 個詞，長的先，不跨標點），再找它自己。打包的時候就算好，App 照著顯示"""
    ws = [w for w in x['t'].split() if re.search(r'\w', w)]
    ks, stop, out = [norm(lang, w) for w in ws], [bool(STOP.search(w)) and not re.match(r'\W*(mr|mrs|ms|dr|st)\.$', w, re.I) for w in ws], []
    g = {**g, **(only or {}).get(x.get('id'), {})}
    for at, w in enumerate(ks):
        hit = None
        for n in range(5, 1, -1):
            for i in range(max(0, at - n + 1), at + 1):
                k = ' '.join(ks[i:i + n])
                if not hit and i + n <= len(ks) and not any(stop[i:i + n - 1]) and g.get(k):
                    hit = (w, k, g[k], i, n)
            if hit:
                break
        k, mine = w, (only or {}).get(x.get('id'), {})
        if w == 'do' and lang == 'en' and at + 1 < len(ks) and not stop[at] and ks[at + 1] in ('you', 'we', 'they', 'i') and g.get('do aux'):
            k = 'do aux'                                                       # What do you think：只是問句要用，不是「做」
        if lang == 'ja' and at:
            if re.search('[」』]$', ws[at - 1]) and g.get('」' + w):                # 「…」と：前面是說的話，不是「和」
                k = '」' + w
            elif w == 'です' and not stop[at - 1] and re.search('(?<!せ)(?<!れ)い$|かった$', C.plain(ks[at - 1])) and ks[at - 1] not in ('はい', 'くらい', 'ぐらい'):
                k = 'い です' if g.get('い です') else w                            # 速い です：形容詞後面的 です 只是客氣，不是「是」
            elif w == 'の' and at + 1 < len(ks) and not stop[at] and ks[at + 1] in ('は', 'が', 'を', 'も') and re.search('[うくぐすつぬぶむるた]$|ない$', C.kana(ks[at - 1])) and re.search(r'[うくぐすつぬぶむるただい]$', ks[at - 1]):
                k = 'う の' if g.get('う の') else w                                # 話す のは、待つ のを：把前面的動作當成一件事，不是「的」
            elif w == 'か' and stop[at] and any(re.match('(誰|何|どこ|どう|どちら|どっち|どんな|どれ|いつ|なに|なん)(?!.*[かも]$)', C.plain(y)) for y in ks[max([i + 1 for i in range(at) if ENDS.search(ws[i])] or [0]):at]):
                k = 'どう か' if g.get('どう か') else w                            # 誰が…か：前面有疑問詞，中文是「呢」不是「嗎」
            elif w in ('いる', 'いた', 'います', 'いない') and not (hit and hit[3] < at) and not stop[at - 1] and re.search('[てで]$', ks[at - 1]) and g.get('て ' + w):
                hit, k = None, 'て ' + w                                          # 食べて いる：正在……，不是「有」
            elif w == 'の' and stop[at] and re.search('[うくぐすつぬぶむるたいなん]$', ks[at - 1]):
                k = ('問 の' if re.search('？[」』]*$', ws[at]) else '說 の')           # 短劇：帰ん の？ 是在問，動いてる の。 是在說明，都不是「的」
                k = k if g.get(k) else w
            elif w == 'から' and (stop[at] or at + 1 == len(ks) or ks[at + 1] in ('ね', 'さ')) and re.search('[うくぐすつぬぶむるただいん]$|です$|ます$', ks[at - 1]) and ks[at - 1] != 'いつ':
                k = '說 から' if g.get('說 から') else w                            # 見てた から。：說原因，不是「從」
        if k != w and w in mine and k not in mine:                                # 這一句自己寫了（W 2-5 から=啦），就照他寫的
            k = w
        out.append(hit or ((w, k, g[k], at, 1) if g.get(k) else (w, '', '', at, 1)))
    return out


def idle(lang, ss, g, only):
    """「W 3-5 …」寫了卻沒有用上的：那一句沒有這個字（數錯第幾句），或是被更長的一塊蓋過去"""
    by = {x['id']: (kind, x) for kind, x in ss if x.get('id') in only}
    for i, (kind, x) in by.items():
        ks = {k for _, k, *_ in tap(lang, x, g, only)} if kind != 'paper' else set()
        for k in set(only[i]) - ks:
            yield 'W %s 的「%s」用不上：那一句是「%s」' % (i, k, x['t'])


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
        for who, c in d['cast'].items():
            if not c['zh']:
                E(0, '@cast 的「%s」少了中文名（大山さん=om 大山先生）' % who)
        for who, v in [('旁白', d['voice']), *((k, c['v']) for k, c in d['cast'].items())]:
            if v not in VOICE[lang]:
                E(0, '沒有這個聲音：%s=%s' % (who, v))
        lines = [x for g in d['pages'] for x in g['x']]
        used = {x['who'] for x in lines if x.get('who')}
        if used - set(d['cast']):
            E(0, '@cast 少了：%s' % '、'.join(used - set(d['cast'])))
        if set(d['cast']) - used:
            E(0, '@cast 多了：%s' % '、'.join(set(d['cast']) - used))
        n = sum(x.get('paper') != 1 for x in lines)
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
        text = ' '.join(key(lang, x['t']) for x in lines)
        for x in d['new']:
            if key(lang, x['t'].replace('〜', '')) not in text:
                W(x['ln'], '新字在故事裡沒有原樣出現：%s' % x['t'])
        g = gloss(d, com)
        ids = {x.get('id') for _, x in sents(d)}
        for i in set(d['only']) - ids:
            E(0, 'W 指的那一句不存在：%s' % i)
        for m in idle(lang, sents(d), g, d['g1']):
            E(0, m)
        d['miss'] = {}
        for kind, x in [*sents(d), ('read', {'t': d['title'], 'zh': d['zh'], 'ln': 0})]:
            t, ln = x['t'], x['ln']
            if not x['zh']:
                E(ln, '少了中文：%s' % t)
            if kind == 'paper':
                continue
            for w, k, *_ in tap(lang, x, g, d['g1']):
                if not k:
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
    t = re.sub(r"(^|[\s“])'(?=(?:im|em|er|cause|til)\b)", r'\1’', t, flags=re.I)      # tell ’im：前面省掉的那個撇，不是左引號
    return re.sub(r"(^|[\s“])'", r'\1‘', t).replace("'", '’')


RATE = {1: -8, 2: -2, 3: 4}                                               # 旁白念多快：第 1 級慢一點，第 3 級跟平常講話一樣


def shown(t):
    """整句都是大寫的招牌：念的時候改回平常的寫法，不然會被一個字母一個字母念"""
    return re.sub(r'(^|[.!?] )([a-z])', lambda m: m.group(1) + m.group(2).upper(), t.lower()) if t.upper() == t else t


def heard(t, v):
    """日文餵給合成語音的字。「ん。」整個不會發出聲音，要寫成 んんー；大山會念成 だいせん"""
    ws = []
    for w in t.split():
        if re.sub('[「」『』。、…？！]', '', w) == 'ん':
            w = w.replace('ん', 'んんー' if v[:1] == 'o' else 'んー')
            if w.endswith('。'):                                             # 後面還有話：停短一點
                w = w[:-1] + '、'
        ws.append(w)
    return C.plain(' '.join(ws)).replace('大山', 'おおやま')


def filler(lang, g, g1, gl, word, au):
    """補上念法、聲音、每個字點下去跳出什麼（x['g']：這句第幾個字 → gl 的第幾個）。word 收集要拆成一塊一塊的句子裡，每一塊的中文"""
    def full(x, voices, rate=0, tile=False, say=''):
        ws, ks = [w for w in x['t'].split() if re.search(r'\w', w)], []
        for w, k, z, i, n in tap(lang, x, g, g1) if tile is not None else ():      # 新字旁邊就寫著中文，不用點
            part = [re.sub('^[「『“"(]+|[、。，．！？!?…「」『』;；“”"),]+$', '', y) for y in ws[i:i + n]]
            part = [re.sub(r'(?<!\bMr)(?<!\bMrs)(?<!\bMs)[.:]$', '', y) for y in part]
            t = C.plain(' '.join(part)) if lang == 'ja' else curly(' '.join(part))
            kana = C.kana(''.join(part)) if lang == 'ja' else ''
            ks.append(gl.setdefault((t, kana if kana != t else '', z, n), len(gl)))
            if tile:                                                        # 講一遍那幾句要拆成一塊一塊，中文從這裡查
                word[('' if lang == 'ja' else ' ').join(norm(lang, y) for y in ws[i:i + n])] = z
        if ks:
            x['g'] = ks
        if lang == 'ja':
            x['r'] = C.romaji(x['t'])
        hm = lang == 'ja' and re.sub(r'[^\w]', '', x['t']) == 'ん'              # 整句只有一聲「ん。」：念慢一點，不然太短聽不到
        x['a'] = []
        for w in voices:
            t = say or (heard(x['t'], w) if lang == 'ja' else shown(x['t']))
            x['a'].append(au({**x, 'say': t} if t != (C.plain(x['t']) if lang == 'ja' else x['t']) else x, w, rate - 25 if hm else rate))
        if lang == 'en':
            x['t'] = curly(x['t'])
        x.pop('ln', None), x.pop('id', None)
        return x
    return full


BASE = 600                                                                # 第 1 話是 601


def pack(lang, au, pics):
    """打包給 App：→ [一話]。au(句子, 聲音, 語速) → 聲音代號；pics 收集用到的小圖示"""
    out, com = [], known(lang)
    for d, err, _ in lint(lang):
        if err:
            print('✗ %s 有錯，跳過：%s' % (os.path.basename(d['path']), err[:3]))
            continue
        a, b = ('f', 'm') if lang == 'ja' else ('us-f', 'us-m')
        lv, r, word, toks, gl = int(d['lv']), RATE[int(d['lv'])], {}, [], {}
        full = filler(lang, gloss(d, com), d['g1'], gl, word, au)
        for x in d['new']:
            full(x, (a, b), 0, None)
            if x['pic']:
                pics.add(x['pic'])
            for f in ('note', 'pic', 'k'):
                if not x[f] or f == 'k':
                    x.pop(f)
        for p in d['pages']:
            for x in p['x']:
                if x.get('paper') == 1:
                    x.pop('ln'), x.pop('id')
                    continue
                toks += [norm(lang, w) for w in x['t'].split() if re.search(r'\w', w)]
                full(x, (d['cast'][x['who']]['v'] if x.get('who') else d['voice'],), r)
            p.pop('ln'), p.pop('k')
            p['pic'] = p['pic'].replace('-', '_')
            if not p['pic']:
                p.pop('pic')
        for q in d['asks']:
            if q.get('t'):
                full(q, (a,), r)
            for o in q['opts']:
                if o.get('t'):
                    full(o, (a,), r)
                o.pop('ln', None), o.pop('id', None)
            q.pop('ln', None), q.pop('k'), q.pop('id', None)
        full(d['tip'], (a,), 0).pop('k')
        for x in d['say']:
            full(x, (a, b), 0, True).pop('k')
        scenes(lang, d)
        title = full({'t': d['title'], 'zh': d['zh']}, (d['voice'],), r)
        out.append({'no': BASE + int(d['no']), 'lv': lv, 'title': title, 'sum': d['sum'], 'cast': {k: v['zh'] for k, v in d['cast'].items()},
                    'new': d['new'], 'pages': d['pages'], 'asks': d['asks'], 'tip': d['tip'], 'say': d['say'],
                    'gl': [list(k) for k in gl], 'word': word, 'toks': list(dict.fromkeys(toks))})
    return out


def scenes(lang, d):
    """講一遍的每一句配哪一張圖：故事裡哪一頁跟它最像（一樣的字越多越像，到處都有的字不算），就用那一頁的。S 後面寫了圖就照寫的"""
    at, pages, num = '', [], {}
    for p in d['pages']:
        at = p.get('pic') or at                                             # 沒有圖的那一頁，算在前一張圖裡
        for x in p['x']:
            ws = {lemma(lang, norm(lang, w)) for w in x['t'].split() if re.search(r'\w', w)}
            pages.append((at, ws))
            for w in ws:
                num[w] = num.get(w, 0) + 1
    last = 0
    for x in d['say']:
        ws = {lemma(lang, norm(lang, w)) for w in x['t'].split() if re.search(r'\w', w)}
        best = max(range(len(pages)), key=lambda i: (sum(1 / num[w] for w in ws & pages[i][1]) + (.12 if i >= last else 0), -i))      # 講的順序跟故事一樣，一樣像就選後面還沒講到的
        last = best
        x['pic'] = x.get('pic') or pages[best][0]


def books(lang, ss):
    """首頁和目錄要看的（放在主要的那一包）：每一本書的書名、簡介，每一話的標題"""
    import json
    by = {s['no'] - BASE: s for s in ss}
    out = []
    for b in json.load(open(os.path.join(C.ROOT, 'content', 'stories.json'), encoding='utf-8'))[lang]:
        ls = [by[n] for n in range(b['from'], b['to'] + 1) if n in by]
        if ls:
            first = lambda s: next((p['pic'] for p in s['pages'] if p.get('pic')), '')
            out.append({'t': b['title'], 'zh': b['zh'], **({'r': C.romaji(b['title'])} if lang == 'ja' else {}), 'sub': b['sub'], 'pic': b['pic'], 'lvs': b['lvs'],
                        'list': [{'no': s['no'], 'lv': s['lv'], 'zh': s['title']['zh'], 'sum': s['sum'], 'pic': first(s)} for s in ls]})
    return out


def art(lang=None):
    """故事用到的插圖：{代號}"""
    import json
    bs = json.load(open(os.path.join(C.ROOT, 'content', 'stories.json'), encoding='utf-8'))
    return {g['pic'].replace('-', '_') for l in ([lang] if lang else ['ja', 'en']) for d in load(l) for g in d['pages'] if g['pic']} | {b['pic'] for l in bs for b in bs[l]}


# ---------- 這一話有幾個字、學過幾個 ----------
# 學過的字換了樣子（来ます → 来ました、go → went）也算學過。英文不規則的寫在這裡，規則的（-s、-ed、-ing）用算的
IRR = """ate=eat went=go gone=go said=say did=do done=do had=have has=have was=be is=be are=be am=be were=be been=be got=get gave=give took=take came=come saw=see told=tell knew=know thought=think left=leave
sat=sit stood=stand heard=hear held=hold wore=wear brought=bring bought=buy made=make felt=feel found=find lost=lose put=put ran=run rang=ring sang=sing slept=sleep spoke=speak wrote=write read=read paid=pay
sent=send met=meet kept=keep threw=throw fell=fall broke=break drove=drive drew=draw flew=fly grew=grow hid=hide hung=hang laid=lay lit=light rode=ride rose=rise shook=shake shut=shut woke=wake won=win
better=good best=good worse=bad worst=bad men=man women=woman children=child feet=foot people=person me=i my=i mine=i us=we our=we him=he his=he her=she them=they their=they your=you its=it these=this those=that
can't=can couldn't=can could=can don't=do doesn't=do didn't=do won't=will i'll=will i'm=i i've=i it's=it that's=that he's=he she's=she they're=they we're=we you're=you what's=what where's=where there's=there
isn't=be aren't=be wasn't=be weren't=be let's=let here's=here how's=how who's=who hers=she theirs=they ours=we yours=you does=do news=news yes=yes
bigger=big smaller=small older=old younger=young faster=fast louder=loud harder=hard colder=cold longer=long later=late nicer=nice closer=close stronger=strong"""
IRR = dict(x.split('=') for x in IRR.split())
_lem = {}


def lemma(lang, w):
    """這個字的原形（拿來對有沒有學過）"""
    if w in _lem:
        return _lem[w]
    if lang == 'ja':
        import fugashi
        C._tag = C._tag or fugashi.Tagger()
        ms = [m for m in C._tag(C.plain(w)) if m.feature.pos1 not in ('助詞', '助動詞', '補助記号', '記号')]
        k = '+'.join((m.feature.lemma or m.surface).split('-')[0] for m in ms) or C.plain(w)
    else:
        k = IRR.get(w, w)
    _lem[w] = k
    return k


def forms(w):
    """英文規則變化可能的原形"""
    out = [w]
    if w in IRR:
        return [w, IRR[w]]
    for a, b in (('ies', 'y'), ('ied', 'y'), ('es', ''), ('s', ''), ('ed', ''), ('ed', 'e'), ('ing', ''), ('ing', 'e'), ("'s", '')):
        if w.endswith(a) and len(w) - len(a) >= 2:
            x = w[:-len(a)] + b
            out += [x] + ([x[:-1]] if not b and len(x) > 3 and x[-1] == x[-2] else [])
    return out


def learned(lang, ss, keys):
    """toks 每一個字換成 [字, 課裡教過的同一個字的其他樣子…]；人名、地名不算在裡面"""
    by = {}
    for k in keys:
        by.setdefault(lemma(lang, k), set()).add(k)
    for s in ss:
        names, out, done = NAMES[lang], [], {}
        for w in s['toks']:
            if (C.plain(w) if lang == 'ja' else w) in names or re.fullmatch(r'[0-9:.]+', w):
                continue
            alt = set(by.get(lemma(lang, w), ()))
            for x in forms(w) if lang == 'en' else ():
                alt |= by.get(IRR.get(x, x), set())
            root = lemma(lang, w) if lang == 'ja' else next((IRR.get(x, x) for x in forms(w)[1:] if IRR.get(x, x) in s['toks'] or x in by), IRR.get(w, w))
            if root in done:                                             # 同一個字的不同樣子只算一個
                done[root].update({w} | alt)
                continue
            done[root] = {w} | alt
            out.append(root)
        s['toks'] = [sorted(done[k]) for k in out]


NAMES = {'ja': set('リン リンさん 大山さん 大山 田中さん 田中 田中さま 川島さん 川島 ミキさん ユウタ ユウタくん もり駅 みなと駅 いちのせ'.split()),
         'en': set("lin danny danny's daniel reed rose rose's jo jo's marcus monday's bell president new york taiwan mom".split())}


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


def fill(lang, model='gpt', size=60, lint=lint, head=FILL, name='_story.txt', top='讀故事：點一個字跳出來的中文，每一話共用'):
    """還沒有中文的字，請 AI 照句子的意思寫，加進 _story.txt（寫完要自己看過一遍）。短劇也用這個（tools/show.py）"""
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
        rs = ask(model, 'fill_%s%s%d' % (lang, name[:-4], i), '%s\n%s\n\n%s' % (head[lang], FILL_TAIL, body))
        print('  第 %d 份：%d/%d' % (i + 1, len(rs), len(part)), flush=True)
        return [(r['k'].strip(), r['zh'].strip()) for r in rs if r.get('k') and r.get('zh')]
    with ThreadPoolExecutor(3) as ex:
        got = [x for rs in ex.map(one, enumerate(jobs)) for x in rs]
    p, have, new = os.path.join(C.ROOT, 'content', lang, name), shared(lang, name), []
    for k, zh in got:
        if key(lang, k) not in have:
            have[key(lang, k)] = zh
            new.append('%s=%s' % (k, zh.replace('=', '＝')))
    old = open(p, encoding='utf-8').read().rstrip() if os.path.exists(p) else '// %s。一行一個「外語=中文」。哪一話意思不一樣，寫在那一話最下面的 W' % top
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
            elif cmd == 'sense':
                g = gloss(d, known(lang))
                print('== %s %s' % (name, d['zh']))
                for kind, x in sents(d):
                    if kind != 'paper':
                        print('%s｜%s\n    %s' % (C.plain(x['t']) if lang == 'ja' else x['t'], x['zh'], '　'.join('%s＝%s' % (C.plain(k) if lang == 'ja' else k, z) for k, z in dict.fromkeys((k, z) for _, k, z, *_ in tap(lang, x, g, d['g1'])))))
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
