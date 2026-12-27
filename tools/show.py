# 「聽短劇」（content/ja|en/tNN.txt，701～）：讀取、檢查、打包。格式寫在 content/SHOW.md。很多東西跟讀故事共用（tools/story.py）
#   python tools/show.py lint [ja|en]           檢查
#   python tools/show.py miss [ja|en] [3 4]     還沒有中文的字
#   python tools/show.py fill [ja|en]           還沒有中文的字請 AI 寫進 _show.txt
#   python tools/show.py show ja 3              印成劇本的樣子，念一遍用
#   python tools/show.py asks ja                每一題的答案指到哪一句
#   python tools/show.py sense ja 3             每一句的每個字點下去跳出什麼中文
# 跟讀故事不一樣的地方：先聽、後看字；專門教「講快會變成怎樣」（F）；整集另外混成一個檔（tools/mix.py）。
import glob, json, os, re, subprocess, sys
import course as C
import story as S
from story import Bad

BASE = 700                                                                # 第 1 集是 701
RATE = {1: 4, 2: 8, 3: 12}                                                # 演的人講多快（比那個聲音原本快幾 %）。量出來日文一秒 7.4～8 個音（扣掉停頓）、英文一分鐘 220～240 個字，就是平常聊天的速度：日常會話平均一個音 0.151 秒，https://clrd.ninjal.ac.jp/lrw/lrw2024/i3_A2-paper.pdf
SIZE = (15, 26)                                                           # 一集幾句
# 教的那個講法是哪一種：空的＝講快黏在一起；其他的不是「講快」，是換一個字，畫面上的說法要不一樣（js/show.js 的 KIND）
KIND = {'', '口語', '熟人', '客氣', '新聞'}
SFX = {'alarm', 'alarm2', 'rustle', 'door', 'ring', 'hangup', 'train', 'cell', 'hush', 'crash', 'chime', 'bell', 'close', 'creak', 'clang', 'busy', 'thump', 'meow'}      # 音效代號（tools/mix.py 做的）；沒寫代號的是字幕（「一個小時後」），停一下就好
BG = {'room', 'office', 'karaoke', 'rain', 'platform', 'cafe', 'airport', 'street', 'bus', 'store', 'night', 'home', 'stairs', 'road'}      # 背景聲（@bg 整集的；一頁、一句字幕也可以換）


def files(lang):
    return sorted(glob.glob(os.path.join(C.ROOT, 'content', lang, 't[0-9][0-9].txt')))


def parse(path):
    lang = 'ja' if '/ja/' in path.replace('\\', '/') else 'en'
    d = {'lang': lang, 'path': path, 'new': [], 'pages': [], 'fast': [], 'asks': [], 'tip': None, 'word': {}, 'only': {}, 'cast': {}, 'me': []}
    for ln, raw in enumerate(open(path, encoding='utf-8-sig'), 1):
        l = raw.strip()
        if not l or l.startswith('//'):
            continue
        tag, body = l[0], l[1:].strip()
        p = [x.strip() for x in body.split('|')]

        def need(lo, hi, what):
            if not lo <= len(p) <= hi:
                raise Bad('%s 第 %d 行：%s 要 %d～%d 格，現在 %d 格：%s' % (os.path.basename(path), ln, what, lo, hi, len(p), l))
        if tag == '@':
            k, _, v = body.partition(' ')
            if k == 'cast':
                for it in re.split('[;；]', v):                             # 大山=oyama 大山先生：劇本裡的名字、聲音、畫面上寫的中文名
                    a, _, b = it.partition('=')
                    v2, _, zh = b.strip().partition(' ')
                    d['cast'][a.strip()] = {'v': v2, 'zh': zh.strip()}
            elif k == 'me':
                d['me'] = [x.strip() for x in re.split('[;；]', v)]
            else:
                d[k] = v.strip()
        elif tag == 'B':
            need(2, 3, '新字「B 外語 | 中文 | 說明」')
            d['new'].append({'k': 'block', 't': p[0], 'zh': p[1], 'note': p[2] if len(p) > 2 else '', 'ln': ln})
        elif tag == 'P':
            need(1, 2, '一頁「P 圖 | 背景聲（換地方才寫）」')
            d['pages'].append({'k': 'page', 'pic': '' if p[0] == '-' else p[0], 'bg': p[1] if len(p) > 1 else '', 'x': [], 'ln': ln})
        elif tag in '>~':
            if not d['pages']:
                raise Bad('第 %d 行：前面要先有一頁 P：%s' % (ln, l))
            if tag == '>':
                need(3, 4, '「> 誰 | 外語 | 中文 | 聲音念什麼（可不寫）」')
                d['pages'][-1]['x'].append({'t': p[1], 'zh': p[2], 'who': p[0], **({'say': p[3]} if len(p) > 3 else {}), 'ln': ln})
            else:
                need(2, 3, '「~ 聲音 | 中文 | 音效代號」；字幕（一個小時後）不寫代號，換了地方寫 =背景聲')
                d['pages'][-1]['x'].append({'t': p[0], 'zh': p[1], 'paper': 1, 'sfx': 1, 'fx': p[2] if len(p) > 2 else '', 'ln': ln})
        elif tag == 'F':
            need(5, 6, '講快會變「F 快的 | 完整的 | 中文 | 說明 | 能對誰講 | 哪一種（可不寫）」')
            d['fast'].append({'t': p[0], 'full': '' if p[1] == '-' else p[1], 'zh': p[2], 'note': p[3], 'u': int(p[4]), 'kind': p[5] if len(p) > 5 else '', 'ex': [], 'ln': ln})
        elif tag == '=':
            need(5, 5, '「= 快的句子 | 完整的句子 | 對的中文 | 錯的 | 錯的」')
            if not d['fast']:
                raise Bad('第 %d 行：前面要先有 F：%s' % (ln, l))
            d['fast'][-1]['ex'].append({'t': p[0], 'zh': p[2], 'opts': p[2:5], **({} if p[1] == '-' else {'full': {'t': p[1], 'zh': p[2], 'ln': ln}}), 'ln': ln})      # 「-」：這句本來就這樣講，沒有另一種寫法
        elif tag == 'Q':
            need(5, 6, '題目「Q 題目 | 對的 | 錯的 | 錯的 | 頁-句 | 先」')
            m = re.match(r'(\d+)-(\d+)$', p[4])
            if not m:
                raise Bad('第 %d 行：答案在哪一句要寫成「頁-句」：%s' % (ln, p[4]))
            d['asks'].append({'k': 'ask', 'zh': p[0], 'opts': [{'t': o.split('＝')[0], 'zh': o.split('＝')[1]} if '＝' in o else {'zh': o} for o in p[1:4]],      # 選項是外語的寫「おいしい です＝好吃」
                              'at': [int(m.group(1)) - 1, int(m.group(2)) - 1], **({'first': 1} if len(p) > 5 and p[5] == '先' else {}), 'ln': ln})
        elif tag == 'T':
            need(4, 4, '帶走一個講法「T 標題 | 內文 | 例子 | 中文」')
            d['tip'] = {'k': 'tip', 'title': p[0], 'text': p[1], 't': p[2], 'zh': p[3], 'ln': ln}
        elif tag == 'W':
            at = ''
            for it in re.split('[;；]', body):
                if '=' in it:
                    a, _, b = it.partition('=')
                    m = re.match(r'(\d+-\d+|f\d+-\d+f?|t)\s+(.+)$', a.strip())      # 只有那一句才這樣：3-5 第 3 頁第 5 句、f1-2 第 1 個講快的第 2 句（f1-2f 是完整的那句）、t 小提示。同一行後面的都是那一句的
                    at = m.group(1) if m else at
                    (d['only'].setdefault(at, {}) if at else d['word'])[m.group(2) if m else a.strip()] = b.strip()
        else:
            raise Bad('%s 第 %d 行：看不懂的開頭「%s」：%s' % (os.path.basename(path), ln, tag, l))
    for i, g in enumerate(d['pages']):
        for j, x in enumerate(g['x']):
            x['id'] = '%d-%d' % (i + 1, j + 1)
    for i, f in enumerate(d['fast']):
        for j, x in enumerate(f['ex']):
            x['id'] = 'f%d-%d' % (i + 1, j + 1)
            if 'full' in x:
                x['full']['id'] = x['id'] + 'f'
    if d['tip']:
        d['tip']['id'] = 't'
    return d


def load(lang):
    return [parse(f) for f in files(lang)]


def sents(d):
    """這一集所有的外語：(種類, 項目)。new 新字、read 劇本、fast 講快的例子、full 同一句的完整講法、tip 例子"""
    for x in d['new']:
        yield 'new', x
    for g in d['pages']:
        for x in g['x']:
            yield 'paper' if x.get('paper') else 'read', x
    for f in d['fast']:
        for x in f['ex']:
            yield 'fast', x
            if 'full' in x:
                yield 'full', x['full']
    if d['tip']:
        yield 'tip', d['tip']


def known(lang):
    """每一集都查得到的字：全部課程共用的、故事的、短劇的（_show.txt）。後面的蓋掉前面的"""
    return {**S.known(lang), **S.shared(lang, '_show.txt')}


def mine(d, who):
    """他演這個人的時候要講的句子"""
    return [x for g in d['pages'] for x in g['x'] if x.get('who') == who]


def lint(lang, ds=None):
    from build import VOICE
    ds, com, out = ds or load(lang), known(lang), []
    for i, d in enumerate(ds):
        err, warn = [], []
        E = lambda ln, m: err.append('第 %s 行：%s' % (ln, m) if ln else m)
        W = lambda ln, m: warn.append('第 %s 行：%s' % (ln, m) if ln else m)
        for k in ('no', 'title', 'zh', 'sum', 'lv', 'bg'):
            if not d.get(k):
                E(0, '少了 @%s' % k)
        if int(d['no']) != i + 1:
            E(0, '編號要照順序：第 %d 個檔寫的是 %s' % (i + 1, d['no']))
        for b in [d.get('bg')] + [g['bg'] for g in d['pages'] if g['bg']] + [x['fx'][1:] for g in d['pages'] for x in g['x'] if x.get('fx', '')[:1] == '=']:
            if b not in BG:
                E(0, '沒有這種背景聲：%s' % b)
        lines = [x for g in d['pages'] for x in g['x']]
        used = {x['who'] for x in lines if x.get('who')}
        for who, c in d['cast'].items():
            if not c['zh']:
                E(0, '@cast 的「%s」少了中文名' % who)
            if c['v'] not in VOICE[lang]:
                E(0, '沒有這個聲音：%s=%s' % (who, c['v']))
        if used != set(d['cast']):
            E(0, '@cast 跟劇本對不上：%s' % '、'.join(used ^ set(d['cast'])))
        if not d['me'] or set(d['me']) - used:
            E(0, '@me 要寫他可以演誰：%s' % '、'.join(d['me']))
        for w in d['me']:
            if w in used and len(mine(d, w)) < 3:
                E(0, '@me %s 只有 %d 句，太少' % (w, len(mine(d, w))))
        n = sum(1 for x in lines if x.get('who'))
        if not SIZE[0] <= n <= SIZE[1]:
            W(0, '這一集 %d 句（大概 %d～%d 句）' % (n, *SIZE))
        if not 3 <= len(d['new']) <= 5:
            E(0, '新字要 3～5 個，現在 %d 個' % len(d['new']))
        if not 2 <= len(d['fast']) <= 3:
            E(0, '講快會變的要 2～3 個，現在 %d 個' % len(d['fast']))
        if len(d['asks']) != 4 or sum(bool(a.get('first')) for a in d['asks']) != 2:
            E(0, '題目要 4 題，其中 2 題寫「先」')
        if not d['tip']:
            E(0, '少了「帶走一個講法」T')
        for g in d['pages']:
            if not 1 <= len(g['x']) <= 12:
                E(g['ln'], '一頁要 1～12 句，現在 %d 句' % len(g['x']))
            for x in g['x']:
                if x.get('fx') and x['fx'][0] != '=' and x['fx'] not in SFX:
                    E(x['ln'], '沒有這個音效：%s' % x['fx'])
        for a in d['asks']:
            p, s = a['at']
            if not (p < len(d['pages']) and s < len(d['pages'][p]['x']) and d['pages'][p]['x'][s].get('who')):
                E(a['ln'], '答案指到的那一句不存在、或不是台詞：%d-%d' % (p + 1, s + 1))
            if len({o['zh'] for o in a['opts']}) < 3:
                E(a['ln'], '選項重複了：%s' % a['zh'])
        for f in d['fast']:
            if not 2 <= len(f['ex']) <= 4:
                E(f['ln'], '例句要 2～4 句，現在 %d 句' % len(f['ex']))
            if f['u'] not in (1, 2, 3, 4, 5):
                E(f['ln'], '能對誰講要寫 1～5（5＝看情況，說明裡要寫清楚）')
            if f['kind'] not in KIND:
                E(f['ln'], '沒有這一種：%s' % f['kind'])
            if (f['kind'] != '新聞') != all('full' in x for x in f['ex']) or (f['kind'] != '新聞') != bool(f['full']):
                E(f['ln'], '新聞的固定講法不寫完整的，其他的都要寫：%s' % f['t'])
            for x in f['ex']:
                if len(set(x['opts'])) < 3:
                    E(x['ln'], '選項重複了：%s' % x['zh'])
        g = S.gloss(d, com)
        text = ' '.join(S.key(lang, x['t']) for x in lines)
        for x in d['new']:
            if S.key(lang, x['t']) not in text:
                W(x['ln'], '新字在劇本裡沒有原樣出現：%s' % x['t'])
        for i2 in set(d['only']) - {x.get('id') for _, x in sents(d)}:
            E(0, 'W 指的那一句不存在：%s' % i2)
        for m in S.idle(lang, sents(d), g, d['g1']):
            E(0, m)
        d['miss'] = {}
        for kind, x in [*sents(d), ('read', {'t': d['title'], 'zh': d['zh'], 'ln': 0})]:
            t, ln = x['t'], x['ln']
            if not x['zh']:
                E(ln, '少了中文：%s' % t)
            if kind not in ('paper', 'full'):
                for w, k, *_ in S.tap(lang, x, g, d['g1']):
                    if not k:
                        d['miss'].setdefault(w, []).append((t, x['zh']))
            if lang == 'ja':
                left = C.RUBY.sub('', t)
                if re.search('[%s]' % C.KANJI, left):
                    E(ln, '漢字沒標讀音：%s' % t)
                if re.search('[0-9０-９A-Za-z]', left):
                    E(ln, '數字或英文字母要標讀音：%s' % t)
                if kind != 'paper' and re.search(r'(?:[、。？！]|(?<=[^\s「『])…)(?=[^\s」』、。？！…])', t):
                    E(ln, '標點後面要空一格（不然羅馬拼音會黏在一起）：%s' % t)
                if kind != 'paper':
                    a, b = C.norm_ja(C.kana(t)), C.norm_ja(C.reading(C.plain(t)))
                    if a != b and S.sure(a) != S.sure(b):
                        W(ln, '讀音跟辭典不同，再確認：%s 你寫「%s」辭典「%s」' % (C.plain(t), a, b))
            elif re.search('[　-鿿＀-￯]', t):
                E(ln, '英文裡有全形字：%s' % t)
        for ln, t in [(0, d['zh']), (0, d['sum']), *((x['ln'], x['zh'] + x.get('note', '') + x.get('title', '') + x.get('text', '')) for _, x in sents(d)), *((f['ln'], f['zh'] + ''.join(o for x in f['ex'] for o in x['opts'])) for f in d['fast']), *((a['ln'], a['zh'] + ''.join(o['zh'] for o in a['opts'])) for a in d['asks']), *((0, v) for m in (d['word'], *d['only'].values()) for v in m.values())]:
            if re.search('[ぁ-んァ-ヶ]', t):
                E(ln, '中文裡有假名，他看不懂，寫成羅馬拼音：%s' % t)
        zh = ''.join(x['zh'] + x.get('note', '') + x.get('text', '') for _, x in sents(d)) + d['zh'] + d['sum'] + ''.join(f['zh'] + f['note'] for f in d['fast']) + ''.join(a['zh'] + ''.join(o['zh'] for o in a['opts']) for a in d['asks'])
        if C.SIMP & set(re.sub('「[^」]*[ぁ-んァ-ヶ][^」]*」', '', zh)):
            W(0, '中文可能有簡體字：%s' % ''.join(sorted(C.SIMP & set(zh))))
        if d['miss']:
            E(0, '%d 個字點了沒有中文：%s' % (len(d['miss']), '、'.join(list(d['miss'])[:12])))
        out.append((d, err, warn))
    return out


def lexicon(lex, ds):
    """他演的時候會講到的句子裡的漢字詞 → 讀音，補進手機比對用的詞典"""
    for d in ds:
        for x in [y for w in d['me'] for y in mine(d, w)]:
            for w in C.tokens(x['t']):
                a, b = C.norm_ja(C.plain(w)), C.norm_ja(C.kana(w))
                if a != b:
                    lex.setdefault(a, b)
                for m in C.RUBY.finditer(w):
                    lex.setdefault(C.norm_ja(m.group(1)), C.norm_ja(m.group(2)))


def spoken(x):
    """聲音真的念的字：第 4 格寫了就照念（Whatcha doing?），畫面上還是寫 What are you doing?"""
    return x.get('say') or ''


JP = re.compile(r'[一-龥々ぁ-んァ-ヶー\[\]]*[ぁ-んァ-ヶー][一-龥々ぁ-んァ-ヶー\[\]]*(?: (?=[ぁ-んァ-ヶー])[一-龥々ぁ-んァ-ヶー\[\]]+)*')


def spell(t):
    """說明裡的日文標上念法，不會假名也看得懂：說 食べちゃいました → 說 {食べちゃいました|tabechaimashita}。日文前後要空格，不然會跟中文黏在一起"""
    def one(m):
        ws = [re.sub('(?<=[てでれ])は', 'わ', C.kana(w) if '[' in w else C.reading(w)) for w in m.group().split()]
        return '{%s|%s}' % (C.plain(m.group()), ' '.join(C.romaji(w) for w in ws))
    return re.sub(r'(?<=[，。：、」）]) (?=\{)', '', re.sub(r'(?<=\}) (?=[，。：、「（])', '', JP.sub(one, t)))


def pack(lang, au, mix=None, duo=None):
    """打包給 App：→ [一集]。au(句子, 聲音, 語速) → 聲音代號；mix(一集, 頁面) → 整集混在一起的那個檔 {'a': 代號, 'tl': [[開始, 結束, 第幾頁, 第幾句], …]}；duo(句子, 語速) → 兩個人同時講的那一句"""
    out, com = [], known(lang)
    for d, err, _ in lint(lang):
        if err:
            print('✗ %s 有錯，跳過：%s' % (os.path.basename(d['path']), err[:3]))
            continue
        a, b = ('f', 'm') if lang == 'ja' else ('us-f', 'us-m')
        lv, word, toks, gl = int(d['lv']), {}, [], {}
        full = S.filler(lang, S.gloss(d, com), d['g1'], gl, word, au)
        for x in d['new']:
            full(x, (a, b), 0, None)
            x.pop('k')
            if not x['note']:
                x.pop('note')
        for p in d['pages']:
            for x in p['x']:
                if x.get('paper'):
                    x.pop('ln'), x.pop('id')
                    continue
                toks += [S.norm(lang, w) for w in x['t'].split() if re.search(r'\w', w)]
                say = x.pop('say', '')
                v = d['cast'][x['who']]['v']
                full(x, (v,), RATE[lv], x['who'] in d['me'], say)
                if v == 'duo':                                             # 兩個人同時講
                    x['a'] = [duo(x, RATE[lv])]
                if say:
                    x['f'] = S.curly(say)                                  # 聽起來像這樣
        m = mix(d, d['pages']) if mix else {}
        for p in d['pages']:
            p.pop('ln'), p.pop('k'), p.pop('bg')
            p['pic'] = p['pic'].replace('-', '_')
            if not p['pic']:
                p.pop('pic')
            for x in p['x']:
                x.pop('fx', None)
        fast = []
        for i, f in enumerate(d['fast']):
            for j, x in enumerate(f['ex']):
                v = (a, b)[(i + j) % 2]                                     # 兩個人輪流念，不要只聽得懂一個人
                full(x, (v,), RATE[1])
                if 'full' in x:
                    full(x['full'], (v,), -6, None).pop('zh')               # 分開講的那句給他對照，要點字就點快的那句
                x['opts'] = x['opts'][1:]
            w = S.curly if lang == 'en' else lambda t: re.sub(r'\s', '', t)      # 日文留著漢字的讀音，再加羅馬拼音
            fast.append({'t': w(f['t']), 'full': w(f['full']), **({'r': C.romaji(f['t']), 'fr': C.romaji(f['full'])} if lang == 'ja' else {}), 'zh': f['zh'], 'note': spell(f['note']) if lang == 'ja' else f['note'], 'u': f['u'], **({'k': f['kind']} if f['kind'] else {}), 'ex': f['ex']})
        for q in d['asks']:
            q.pop('ln'), q.pop('k')
            for o in q['opts']:
                if 't' in o and lang == 'ja':
                    o['r'] = C.romaji(o['t'])
        full(d['tip'], (a,), 0).pop('k')
        title = full({'t': d['title'], 'zh': d['zh']}, (d['cast'][d['me'][0]]['v'],), 0)
        out.append({'no': BASE + int(d['no']), 'lv': lv, 'title': title, 'sum': d['sum'], 'cast': {k: v['zh'] for k, v in d['cast'].items()}, 'face': {k: face(v['v']) for k, v in d['cast'].items()},
                    'new': d['new'], 'pages': d['pages'], 'fast': fast, 'asks': d['asks'], 'tip': d['tip'], 'me': d['me'], 'mix': m,
                    'gl': [list(k) for k in gl], 'word': word, 'toks': list(dict.fromkeys(toks))})
    return out


def face(v):
    """這個人的頭像（插圖代號）"""
    return 'who_' + {'ekicho_hoarse': 'ekicho'}.get(v, v)


def shows(lang, ss):
    """首頁和目錄要看的（放在主要的那一包）：每一齣的名字、簡介、這些人是誰，每一集的標題"""
    by, out = {s['no'] - BASE: s for s in ss}, []
    p = os.path.join(C.ROOT, 'content', 'shows.json')
    for b in json.load(open(p, encoding='utf-8'))[lang]:
        ls = [by[n] for n in range(b['from'], b['to'] + 1) if n in by]
        if ls:
            first = lambda s: next((p['pic'] for p in s['pages'] if p.get('pic')), '')
            out.append({'t': b['title'], 'zh': b['zh'], **({'r': C.romaji(b['title'])} if lang == 'ja' else {}), 'sub': b['sub'], 'pic': b['pic'], 'lvs': b['lvs'],
                        'who': [{'zh': w[1], 'sub': w[2], 'pic': face(w[0])} for w in b['who']],
                        'list': [{'no': s['no'], 'lv': s['lv'], 'zh': s['title']['zh'], 'sum': s['sum'], 'pic': first(s)} for s in ls]})
    return out


def art():
    """短劇用到的插圖：{代號}"""
    bs = json.load(open(os.path.join(C.ROOT, 'content', 'shows.json'), encoding='utf-8'))
    out = set()
    for l in ('ja', 'en'):
        out |= {b['pic'] for b in bs[l]} | {face(w[0]) for b in bs[l] for w in b['who']}
        for d in load(l):
            out |= {g['pic'].replace('-', '_') for g in d['pages'] if g['pic']} | {face(c['v']) for c in d['cast'].values()}
    return out


FILL = {
    'ja': """你在幫一個正在學日文的台灣人，寫「點一個字就跳出來的中文」。下面每一行是一個字，後面是它在短劇裡出現的句子和整句中文。這些是熟人講話的口語，很多字講快就黏在一起、縮短了。
請寫出這個字「在這句裡」的意思：
1. 繁體中文、台灣用語，越短越好（最好 6 個字以內），看了馬上懂。不要寫詞性、不要寫文法術語、不要寫讀音。
2. 照這個字現在的樣子翻：してんの＝在做…啊；食べちゃった＝吃掉了；買っとく＝先買好；帰んなきゃ＝得回家了；見て ない＝沒看。
3. 要跟旁邊的字合起來才有意思的（気 に すんな＝別放在心上），把整塊寫在 "k"，中間照樣空格，例如 "k":"気[き] に"。
4. 很粗、很隨便的字（おれ、お前、うめえ、しろ、だろ），中文後面加「（很粗，熟的人才用）」或「（男生隨便講）」。
5. 助詞、ね、よ、じゃん、でしょ 這種，寫它在這句裡做什麼，例如 じゃん＝…啊（你看吧）。
6. 人名、地名：大山さん＝大山先生、川島さん＝川島先生、ミキさん＝美紀、リンさん＝小琳、ユウタくん＝雄太、駅長さん＝站長。""",
    'en': """你在幫一個正在學英文的台灣人，寫「點一個字就跳出來的中文」。下面每一行是一個字，後面是它在短劇裡出現的句子和整句中文。這些是熟人講話的口語。
請寫出這個字「在這句裡」的意思：
1. 繁體中文、台灣用語，越短越好（最好 6 個字以內），看了馬上懂。不要寫詞性、不要寫文法術語。
2. 照這個字現在的樣子翻：ate＝吃了；gonna＝要、會；should've＝早該；it's＝這是。
3. 要跟旁邊的字合起來才是這個意思的（come on＝拜託啦；what's going on＝怎麼回事；out of the way＝讓開；got to＝得），把整塊寫在 "k"，全部小寫，例如 "k":"come on"。
4. 人名、地名：Lin＝小琳、Danny／Daniel＝丹尼、Rose＝蘿絲、Jo＝喬、Marcus＝馬庫斯、Bob＝鮑伯、Mr. Bell＝貝爾先生；Monday 是貓的名字時寫「星期一（貓的名字）」。""",
}


def main():
    cmd, args = sys.argv[1], sys.argv[2:]
    langs, nos = [a for a in args if a in ('ja', 'en')] or ['ja', 'en'], {int(a) for a in args if a.isdigit()}
    for lang in langs:
        if cmd == 'fill':
            S.fill(lang, lint=lint, head=FILL, name='_show.txt', top='聽短劇：點一個字跳出來的中文，每一集共用')
            continue
        try:
            rs = lint(lang)
        except Bad as e:
            sys.exit('%s ✗ %s' % (lang, e))
        for d, err, warn in rs:
            no = int(d['no'])
            if nos and no not in nos:
                continue
            name = '%s t%02d' % (lang, no)
            f = lambda t: C.plain(t) if lang == 'ja' else t
            if cmd == 'lint':
                print('%s %s　%d 頁 %d 句　錯 %d　提醒 %d' % (name, d['zh'], len(d['pages']), sum(1 for g in d['pages'] for x in g['x'] if x.get('who')), len(err), len(warn)))
                for m in err:
                    print('  ✗ ' + m)
                for m in warn:
                    print('  ・' + m)
            elif cmd == 'miss':
                for w, ss in d['miss'].items():
                    print('%s\t%s\t%s\t%s' % (name, w, ss[0][0], ss[0][1]))
            elif cmd == 'sense':
                g = S.gloss(d, known(lang))
                print('== %s %s' % (name, d['zh']))
                for kind, x in sents(d):
                    if kind not in ('paper', 'full'):
                        print('%s｜%s\n    %s' % (f(x['t']), x['zh'], '　'.join('%s＝%s' % (f(k), z) for k, z in dict.fromkeys((k, z) for _, k, z, *_ in S.tap(lang, x, g, d['g1'])))))
            elif cmd == 'asks':
                for q in d['asks']:
                    x = d['pages'][q['at'][0]]['x'][q['at'][1]]
                    print('%s　%s%s → %s\n　　%s：%s｜%s' % (name, '（先）' if q.get('first') else '', q['zh'], q['opts'][0]['zh'], x['who'], f(x['t']), x['zh']))
            elif cmd == 'show':
                print('\n＝＝ %s　%s　%s' % (name, f(d['title']), d['zh']))
                for i, g in enumerate(d['pages']):
                    print('—— 第 %d 頁 %s' % (i + 1, g['pic']))
                    for x in g['x']:
                        print('  %s%s　｜%s' % (d['cast'][x['who']]['zh'] + '：' if x.get('who') else '［聲音］', x.get('say') or f(x['t']), x['zh']))


if __name__ == '__main__':
    try:
        import fugashi  # noqa: F401  日文斷詞在另外一個環境裡
    except ImportError:
        sys.exit(subprocess.run([C.VENV, os.path.abspath(__file__)] + sys.argv[1:]).returncode)
    sys.stdout.reconfigure(encoding='utf-8')
    main()
