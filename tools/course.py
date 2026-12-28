# 課程檔（content/ja|en/NN.txt）的讀取、檢查、打包。格式寫在 content/SPEC.md。
# 檢查一關：  python tools/course.py lint content/ja/11.txt [更多檔案…]
# 全部打包：  python tools/course.py build
import glob, io, json, os, re, subprocess, sys, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VENV = 'C:/tmp/lang_method/venv/Scripts/python.exe'          # 有 fugashi＋unidic-lite（日文斷詞、讀音）
NATIVE = 'C:/tmp/lang_method/corpus_native/%s_native.tsv'
KANJI = r'一-鿿々〆ヶ〇'
RUBY = re.compile(r'([%s0-9０-９A-Za-zＡ-Ｚａ-ｚ\-]+)\[([ぁ-んァ-ヶー]+)\]' % KANJI)
PUNC = re.compile(r'[\s、。，．,.!?！？…・「」『』（）()〜～:：;；"“”\'’\-—]')
SIMP = set('这说时会们个为应该没关么让给对吗请谢买卖东车钱饭馆厅药头发开门电话长张见过边还进远连运迟适选递里钟铁银错键问间闹页预领题颜风饮馆骑鱼鸡麦黄龙龟')

# ---------- 檔名和編號 ----------
# 初階的場合 01.txt～30.txt 是 1～30；進階分兩段：b01.txt～ 是 201～（簡短聊、小問題），c01.txt～ 是 301～（把事情講清楚）。
# 101～120 是「從零開始」的課（a01.txt～），在 tools/zero.py。
STAGE = {'': 0, 'b': 200, 'c': 300}


def no_of(name):
    """11、b01、b01.txt、201 都可以 → 編號；不是場合就回傳 None"""
    m = re.fullmatch(r'([bc]?)(\d\d?)(\.txt)?', name)
    return STAGE[m.group(1)] + int(m.group(2)) if m else int(name) if re.fullmatch(r'[23]\d\d', name) else None


def stem(no):
    return {2: 'b', 3: 'c'}.get(int(no) // 100, '') + '%02d' % (int(no) % 100)


def scenes(lang, nos=()):
    """場合的課文檔：[(編號, 路徑)]，照編號排。nos 沒給就是全部"""
    out = [(no_of(os.path.basename(f)), f) for f in glob.glob(os.path.join(ROOT, 'content', lang, '*.txt'))]
    return sorted((n, f) for n, f in out if n is not None and (not nos or n in nos))

# ---------- 讀檔 ----------

class Bad(Exception):
    pass


def parse(path):
    lang = 'ja' if '/ja/' in path.replace('\\', '/') else 'en'
    d = {'lang': lang, 'say': [], 'hear': [], 'sim': {'open': '', 'turns': [], 'end': []}, 'tell': None, 'trap': [], 'word': {}}
    sec, sk, turn = None, None, None
    for ln, raw in enumerate(open(path, encoding='utf-8-sig'), 1):
        l = raw.strip()
        if not l or l.startswith('//'):
            continue
        def need(parts, lo, hi, what):
            if not lo <= len(parts) <= hi:
                raise Bad('第 %d 行：%s 要 %d～%d 格（用 | 分開），現在 %d 格：%s' % (ln, what, lo, hi, len(parts), l))
        if l[0] == '@':
            k, _, v = l[1:].partition(' ')
            d[k] = v.strip()
            continue
        if l[0] == '[' and l.endswith(']') and l[1:-1] in ('骨架', '聽', '講清楚', '上場', '地雷', '字'):
            sec = l[1:-1]
            if sec == '講清楚':
                d['tell'] = {'open': '', 'ask': None, 'pts': [], 'end': None}
            continue
        if sec == '字':
            for it in re.split(r'[;；]', l):
                if not it.strip():
                    continue
                if '=' not in it:
                    raise Bad('第 %d 行：字要寫成「外語=中文」：%s' % (ln, it))
                a, _, b = it.partition('=')
                d['word'][a.strip()] = b.strip()
            continue
        tag, body = l[0], l[1:].strip()
        p = [x.strip() for x in body.split('|')]
        if sec == '骨架':
            if tag == '=':
                need(p, 3, 3, '骨架「= 標題 | 用途 | 核心詞」')
                sk = {'title': p[0], 'use': p[1], 'core': p[2], 's': []}
                d['say'].append(sk)
            elif tag == 'S':
                need(p, 4, 4, '句子「S 外語 | 中文 | 情境 | 來源」')
                sk['s'].append({'t': p[0], 'zh': p[1], 'cue': p[2], 'src': p[3], 'ln': ln})
            else:
                raise Bad('第 %d 行：骨架區只能是 = 或 S 開頭：%s' % (ln, l))
        elif sec == '聽':
            need(p, 4, 4, '聽「L 外語 | 中文 | 抓的字 | 來源」')
            d['hear'].append({'t': p[0], 'zh': p[1], 'key': p[2], 'src': p[3], 'ln': ln})
        elif sec == '講清楚':                                        # 一件事分幾點，自己從頭講到完
            tl = d['tell']
            if tag == 'O':
                tl['open'] = body
            elif tag == 'N':
                need(p, 3, 3, '對方先問的「N 外語 | 中文 | 來源」')
                tl['ask'] = {'t': p[0], 'zh': p[1], 'src': p[2], 'ln': ln}
            elif tag == 'P':
                need(p, 5, 5, '要講的一點「P 外語 | 中文 | 畫面上的提示 | 判斷 | 來源」')
                tl['pts'].append({'t': p[0], 'zh': p[1], 'o': p[2], 'pat': p[3], 'src': p[4], 'q': None, 'ln': ln})
            elif tag == '?' and tl['pts']:
                need(p, 2, 2, '漏掉這一點時對方追問的「? 外語 | 中文」')
                tl['pts'][-1]['q'] = {'t': p[0], 'zh': p[1], 'ln': ln}
            elif tag == 'Z':
                need(p, 2, 2, '講完了對方接的「Z 外語 | 中文」')
                tl['end'] = {'t': p[0], 'zh': p[1], 'ln': ln}
            else:
                raise Bad('第 %d 行：講清楚區只能是 O N P ? Z 開頭：%s' % (ln, l))
        elif sec == '地雷':
            need(p, 2, 2, '地雷「! 外語 | 中文說明」')
            d['trap'].append({'t': p[0], 'why': p[1], 'ln': ln})
        elif sec == '上場':
            sim = d['sim']
            if tag == 'O':
                sim['open'] = body
            elif tag == 'Z':
                need(p, 2, 2, '收尾「Z 外語 | 中文」')
                sim['end'].append({'t': p[0], 'zh': p[1], 'ln': ln})
            elif tag == '#':
                a = body.split()
                turn = {'id': a[0], 'flag': ''.join(x for x in a[1:] if x[0] not in '<>'), 'after': [x[1:] for x in a[1:] if x[0] == '>'], 'before': [x[1:] for x in a[1:] if x[0] == '<'], 'cue': '', 'npc': [], 'easy': None, 'want': [], 'ans': [], 'react': {}, 'jump': {}, 'info': [], 'q': '', 'ln': ln}
                sim['turns'].append(turn)
            elif tag == 'C':
                turn['cue'] = body
            elif tag == 'N':
                need(p, 3, 3, '對方的話「N 外語 | 中文 | 來源」')
                turn['npc'].append({'t': p[0], 'zh': p[1], 'src': p[2], 'ln': ln})
            elif tag == 'E':
                need(p, 2, 2, '講簡單一點「E 外語 | 中文」')
                turn['easy'] = {'t': p[0], 'zh': p[1], 'ln': ln}
            elif tag == 'W':
                k, _, v = body.partition(' ')
                turn['want'].append({'k': k, 'zh': v.strip()})
            elif tag == 'A':
                need(p, 4, 4, '回答「A 代號 | 外語 | 中文 | 判斷」')
                turn['ans'].append({'k': p[0], 't': p[1], 'zh': p[2], 'pat': p[3], 'ln': ln})
            elif tag == 'R':
                need(p, 3, 3, '反應「R 代號 | 外語 | 中文」')
                turn['react'].setdefault(p[0], []).append({'t': p[1], 'zh': p[2], 'ln': ln})
            elif tag == 'G':
                k, _, v = body.partition('>')
                turn['jump'][k.strip()] = v.strip()
            elif tag == 'I':
                need(p, 3, 3, '資訊「I 外語 | 中文 | 短答案」')
                turn['info'].append({'t': p[0], 'zh': p[1], 'o': p[2], 'ln': ln})
            elif tag == 'Q':
                turn['q'] = body
            else:
                raise Bad('第 %d 行：看不懂的開頭「%s」：%s' % (ln, tag, l))
        else:
            raise Bad('第 %d 行：還沒寫區段名稱（[骨架] [聽] [講清楚] [上場] [地雷] [字]）：%s' % (ln, l))
    return d

# ---------- 日文 ----------

def plain(t):
    """拿掉讀音、換字記號、斷詞空格，變成一般日文。"""
    return re.sub(r'[<>\s]', '', RUBY.sub(r'\1', t))


def kana(t):
    return re.sub(r'[<>\s]', '', RUBY.sub(r'\2', t))


def hira(s):
    return ''.join(chr(ord(c) - 0x60) if 'ァ' <= c <= 'ヶ' else c for c in s)


def tokens(t):
    return [w for w in re.sub(r'[<>]', '', t).split() if PUNC.sub('', w)]


ROMA = {}
for row, cs in {'': 'あいうえお', 'k': 'かきくけこ', 's': 'さしすせそ', 't': 'たちつてと', 'n': 'なにぬねの', 'h': 'はひふへほ', 'm': 'まみむめも', 'r': 'らりるれろ',
                'g': 'がぎぐげご', 'z': 'ざじずぜぞ', 'd': 'だぢづでど', 'b': 'ばびぶべぼ', 'p': 'ぱぴぷぺぽ'}.items():
    for c, v in zip(cs, 'aiueo'):
        ROMA[c] = row + v
ROMA.update({'し': 'shi', 'ち': 'chi', 'つ': 'tsu', 'ふ': 'fu', 'じ': 'ji', 'ぢ': 'ji', 'づ': 'zu', 'や': 'ya', 'ゆ': 'yu', 'よ': 'yo', 'わ': 'wa', 'を': 'o', 'ん': 'n', 'ゔ': 'vu'})
for a, b in {'き': 'ky', 'ぎ': 'gy', 'し': 'sh', 'じ': 'j', 'ち': 'ch', 'に': 'ny', 'ひ': 'hy', 'び': 'by', 'ぴ': 'py', 'み': 'my', 'り': 'ry'}.items():
    for c, v in zip('ゃゅょ', 'auo'):
        ROMA[a + c] = b + v
ROMA.update({'ふぁ': 'fa', 'ふぃ': 'fi', 'ふぇ': 'fe', 'ふぉ': 'fo', 'てぃ': 'ti', 'でぃ': 'di', 'とぅ': 'tu', 'どぅ': 'du', 'うぃ': 'wi', 'うぇ': 'we', 'うぉ': 'wo',
             'しぇ': 'she', 'じぇ': 'je', 'ちぇ': 'che', 'つぁ': 'tsa', 'ゔぁ': 'va', 'ゔぃ': 'vi', 'ゔぇ': 've', 'ゔぉ': 'vo', 'でゅ': 'dyu'})
SPECIAL = {'は': 'wa', 'へ': 'e', 'を': 'o', 'ては': 'tewa', 'こんにちは': 'konnichiwa', 'こんばんは': 'konbanwa', 'では': 'dewa', 'には': 'niwa', 'とは': 'towa', 'それでは': 'soredewa', 'じゃあ': 'jā'}


def romaji_part(k):
    k, out, i = hira(k), '', 0
    while i < len(k):
        if k[i] == 'っ':
            nxt = romaji_part(k[i + 1:i + 3]) if i + 1 < len(k) else ''
            out += ('t' if nxt.startswith('ch') else nxt[:1])
            i += 1
        elif k[i] == 'ー':
            out = out[:-1] + {'a': 'ā', 'i': 'ī', 'u': 'ū', 'e': 'ē', 'o': 'ō'}.get(out[-1:], out[-1:])
            i += 1
        elif k[i:i + 2] in ROMA and len(k[i:i + 2]) == 2:
            out += ROMA[k[i:i + 2]]
            i += 2
        elif k[i] in ROMA:
            r = ROMA[k[i]]
            if k[i] == 'ん' and i + 1 < len(k) and k[i + 1] in 'あいうえおやゆよを':
                r = "n'"
            out += r
            i += 1
        else:
            out += k[i]
            i += 1
    return out


def macron(r):
    for a, b in (('ou', 'ō'), ('oo', 'ō'), ('uu', 'ū'), ('aa', 'ā')):
        r = r.replace(a, b)
    return r


def romaji(t):
    out = []
    for w in re.sub(r'[<>]', '', t).split():
        core = re.sub(r'[、。，．！？!?…「」]', '', w)
        tail = ''.join({'、': ',', '。': '.', '？': '?', '！': '!', '?': '?', '!': '!'}.get(c, '') for c in w if c in '、。？！?!')
        if core in SPECIAL:
            r = SPECIAL[core]
        else:
            # 漢字讀音和後面的送假名分開轉，免得「思う」被併成長音 omō
            segs, i = [], 0
            for m in RUBY.finditer(core):
                if m.start() > i:
                    segs.append(core[i:m.start()])
                segs.append(m.group(2))
                i = m.end()
            if i < len(core):
                segs.append(core[i:])
            r = ''
            for j, s in enumerate(segs):
                if j + 1 < len(segs) and s[-1] in 'っッ':             # 三[みっ]つ：促音要跟後面的字一起轉（mittsu）
                    s, segs[j + 1] = s[:-1], 'っ' + segs[j + 1]
                x = macron(romaji_part(s))
                r += ("'" if r.endswith('n') and x[:1] in tuple('aiueoyāīūēō') and segs[j - 1][-1] in 'んン' else '') + x
            if core.startswith(('っ', 'ッ')):
                r = r.lstrip()
        out.append(r + tail)
    s = ' '.join(x for x in out if x)
    return re.sub(r'([!?])\.', r'\1', re.sub(r'\s+([,.?!])', r'\1', s))          # 「すみません！」。→ sumimasen! 後面不要再一個點


_tag = None


def reading(text):
    """UniDic 斷詞讀音（平假名）。只有在 VENV 裡跑才有。"""
    global _tag
    if _tag is None:
        import fugashi
        _tag = fugashi.Tagger()
    out = ''
    for w in _tag(text):
        k = getattr(w.feature, 'kana', None) or getattr(w.feature, 'pron', None)
        out += k if k and k != '*' else w.surface
    return hira(out)

# ---------- 比對用的整理（和 js/match.js 同一套規則） ----------

def norm_ja(s):
    return hira(PUNC.sub('', unicodedata.normalize('NFKC', s)))


def pats(p):
    """判斷式：「a/b + c/d」→ [[a,b],[c,d]]"""
    return [[y.strip() for y in x.split('/') if y.strip()] for x in p.split(' + ')]


def segs(t):
    """一句話拆成 [(漢字, 讀音)]，沒標讀音的字一個一個放"""
    t, out, i = re.sub(r'[<>\s]', '', t), [], 0
    for m in RUBY.finditer(t):
        out += [(c, c) for c in t[i:m.start()]] + [(m.group(1), m.group(2))]
        i = m.end()
    return [(norm_ja(a), norm_ja(b)) for a, b in out + [(c, c) for c in t[i:]] if norm_ja(a)]


def said_as(w, sents):
    """這個寫法在這一關的句子裡怎麼念（辭典念「三泊、小さ」會念錯，以課文標的為準）"""
    got = []
    for ss in sents:
        for i in range(len(ss)):
            a = b = ''
            for x, y in ss[i:]:
                a, b = a + x, b + y
                if a == w:
                    got.append(b)
                if not w.startswith(a):
                    break
    return got


def pat_forms(lang, p, sents=()):
    """每個寫法補上讀音，語音辨識不管寫漢字還是假名都對得到。"""
    out = []
    for grp in pats(p):
        g = []
        for w in grp:
            if w == '*':
                g.append('*')
                continue
            head = '^' if w.startswith('^') else ''
            w = w.lstrip('^')
            if lang == 'ja':
                forms = [norm_ja(plain(w)), norm_ja(kana(w))]
                forms += said_as(forms[0], sents) or [norm_ja(reading(plain(w)))]
            else:
                forms = [w.lower().replace('’', "'")]
            for f in forms:
                if f and head + f not in g:
                    g.append(head + f)
        out.append(g)
    return out

# ---------- 檢查 ----------

def common(lang):
    f = os.path.join(ROOT, 'content', lang, '_common.txt')
    w = {}
    if os.path.exists(f):
        for l in open(f, encoding='utf-8-sig'):
            for it in re.split(r'[;；]', l.strip()):
                if '=' in it and not it.startswith('//'):
                    a, _, b = it.partition('=')
                    w[a.strip()] = b.strip()
    return w


_native = {}


def native(lang):
    if lang not in _native:
        _native[lang] = dict(l.rstrip('\n').split('\t', 1) for l in open(NATIVE % {'ja': 'jpn', 'en': 'eng'}[lang], encoding='utf-8'))
    return _native[lang]


def en_words(t):
    return re.findall(r"[a-z0-9]+(?:['\-][a-z0-9]+)*", re.sub(r'[<>]', '', t).lower().replace('’', "'"))


def key_of(lang, w):
    return PUNC.sub('', re.sub(r'[<>]', '', w)) if lang == 'ja' else ' '.join(en_words(w))


def all_lines(d):
    """這一關所有外語句子：(種類, 項目)。種類 say 是他要講的，npc 是對方講的。"""
    for sk in d['say']:
        for s in sk['s']:
            yield 'say', s
    for h in d['hear']:
        yield 'npc', h
    if d.get('tell'):
        for x in [d['tell']['ask'], *(p['q'] for p in d['tell']['pts']), d['tell']['end']]:
            if x:
                yield 'npc', x
        for x in d['tell']['pts']:
            yield 'say', x
    for t in d['sim']['turns']:
        for x in t['npc'] + ([t['easy']] if t['easy'] else []) + t['info'] + [r for rs in t['react'].values() for r in rs]:
            yield 'npc', x
        for a in t['ans']:
            yield 'say', a
    for z in d['sim']['end']:
        yield 'npc', z
    for x in d['trap']:
        yield 'trap', x


def lint(path):
    err, warn = [], []
    try:
        d = parse(path)
    except Bad as e:
        return None, [str(e)], []
    lang, no = d['lang'], no_of(os.path.basename(path))
    if d.get('no') != str(no):
        return d, ['@no 要寫 %s（檔名是 %s），現在寫「%s」' % (no, os.path.basename(path), d.get('no'))], []
    E = lambda ln, m: err.append(('第 %s 行：' % ln if ln else '') + m)
    W = lambda ln, m: warn.append(('第 %s 行：' % ln if ln else '') + m)
    for k in ('no', 'title', 'sign', 'goal', 'npc', 'voice', 'scene', 'persona'):
        if not d.get(k):
            E(0, '少了 @%s' % k)
    if no > 200:
        for k, x in (('npc', re.split('[，,、]', d.get('npc') or '')[0]), ('tell_who', d.get('tell_who') or ''), ('hear_who', d.get('hear_who') or '')):
            if len(x) > 6:
                E(0, '@%s 的「%s」會放在標題和按鈕上，最多 6 個字' % (k, x))
    if not 2 <= len(d['say']) <= 3:
        E(0, '骨架要 2～3 個，現在 %d 個' % len(d['say']))
    for sk in d['say']:
        if not 6 <= len(sk['s']) <= 9:
            E(0, '骨架「%s」要 6～9 句，現在 %d 句' % (sk['title'], len(sk['s'])))
        if not re.search(r'[\u4e00-\u9fff]', sk['use']):
            E(0, '骨架「%s」少了中文用途' % sk['title'])
    if not 5 <= len(d['hear']) <= 8:
        E(0, '聽要 5～8 句，現在 %d 句' % len(d['hear']))
    if len({h['zh'] for h in d['hear']}) < len(d['hear']):
        E(0, '聽的中文意思有重複，選項會分不出來')
    if not 1 <= len(d['trap']) <= 2:
        E(0, '地雷要 1～2 點，現在 %d 點' % len(d['trap']))
    # 每一句
    seen, gloss, com, miss = {}, {key_of(lang, k): v for k, v in d['word'].items()}, common(lang), {}
    multi = [g for g in list(gloss) + list(com) if lang == 'en' and ' ' in g]
    for kind, x in all_lines(d):
        t = x['t']
        if lang == 'ja':
            left = RUBY.sub('', t)
            if re.search('[%s]' % KANJI, left):
                E(x['ln'], '漢字沒標讀音：%s' % t)
            if re.search('[0-9０-９A-Za-z]', left):
                E(x['ln'], '數字或英文字母要標讀音（例 3[さん]、Wi-Fi[ワイファイ]）：%s' % t)
            a, b = norm_ja(kana(t)), norm_ja(reading(plain(t)))
            if a != b:
                W(x['ln'], '讀音跟辭典不同，再確認一次：%s 你寫「%s」辭典「%s」' % (plain(t), a, b))
            if len(plain(t)) > 34:
                W(x['ln'], '太長了（%d 字），講不完也聽不完：%s' % (len(plain(t)), plain(t)))
        elif len(en_words(t)) > 14:
            W(x['ln'], '太長了（%d 個字）：%s' % (len(en_words(t)), t))
        if kind != 'trap':
            if not re.search(r'[。？！.?!]$', re.sub(r'[<>」”"]', '', t)):
                E(x['ln'], '句尾要有標點：%s' % t)
            if t.count('<') != t.count('>'):
                E(x['ln'], '換字記號 <> 沒有成對：%s' % t)
            if not re.search(r'[\u4e00-\u9fff]', x['zh']):
                E(x['ln'], '少了中文意思：%s' % t)
            bad = SIMP & set(x['zh'] + x.get('cue', ''))
            if bad and lang:
                W(x['ln'], '中文可能有簡體字：%s' % ''.join(sorted(bad)))
        for w in (tokens(t) if lang == 'ja' else []):
            k = key_of(lang, w)
            if k and k not in gloss and k not in com:
                miss.setdefault(k, x['ln'])
        if lang == 'en':
            s = ' ' + ' '.join(en_words(t)) + ' '
            for g in sorted(multi, key=len, reverse=True):
                s = s.replace(' ' + g + ' ', '  ')
            for w in s.split():
                if w not in gloss and w not in com:
                    miss.setdefault(w, x['ln'])
    if miss:
        E(0, '這些字沒有中文（補進 [字]）：' + '; '.join('%s' % k for k in miss))
    # 他要講的句子：情境、來源、換字
    nat = native(lang)
    src = {'T': 0, '~': 0, 'W': 0, '-': 0}

    def source(s):
        m = re.match(r'(~?)T(\d+)$', s['src'])
        if m:
            o = nat.get(m.group(2))
            if o is None:
                E(s['ln'], '例句庫裡沒有 T%s' % m.group(2))
            elif not m.group(1):
                same = (norm_ja(reading(o)) == norm_ja(reading(plain(s['t'])))) if lang == 'ja' else (en_words(o) == en_words(s['t']))
                if not same:
                    E(s['ln'], '寫 T%s 但跟原句不一樣（改過就寫 ~T%s）：原句「%s」' % (m.group(2), m.group(2), o))
                else:
                    src['T'] += 1
            if m.group(1):
                src['~'] += 1
        elif s['src'].startswith('W:'):
            src['W'] += 1
        elif s['src'] == '-':
            src['-'] += 1
        else:
            E(s['ln'], '來源要寫 T編號、~T編號、W:網站 或 -：%s' % s['src'])
    for sk in d['say']:
        core = pat_forms(lang, sk['core'])
        for s in sk['s']:
            k = plain(s['t']) if lang == 'ja' else s['t']
            if k in seen:
                E(s['ln'], '重複的句子：%s' % k)
            seen[k] = 1
            if not s['cue'] or len(s['cue']) < 5:
                E(s['ln'], '情境太短：%s' % s['cue'])
            if len(s['cue']) > 36:
                W(s['ln'], '情境太長（%d 字）' % len(s['cue']))
            if re.search(r'[ぁ-んァ-ヶ]', s['cue']) or (lang == 'en' and re.search(r'[A-Za-z]{4,}', s['cue'])):
                W(s['ln'], '情境裡有外語，會洩漏答案：%s' % s['cue'])
            source(s)
    n = sum(src.values())
    if n and (src['T'] + src['~']) / n < .7:
        W(0, '母語者例句庫挑的不到七成（原句 %(T)d、換字 %(~)d、網站 %(W)d、自己寫 %(-)d）' % src)
    # 講清楚：一件事分幾點
    tl = d['tell']
    if no > 200 and not tl:
        E(0, '進階的場合要有 [講清楚]')
    if tl:
        lo, hi = (4, 5) if no > 300 else (3, 4)
        if not lo <= len(tl['pts']) <= hi:
            E(0, '講清楚要 %d～%d 點，現在 %d 點' % (lo, hi, len(tl['pts'])))
        for k, m in (('open', 'O 情境'), ('ask', 'N 對方先問的話'), ('end', 'Z 講完了對方接的話')):
            if not tl[k]:
                E(0, '講清楚少了 %s' % m)
        for x in tl['pts']:
            source(x)
            if not x['q']:
                E(x['ln'], '這一點少了「?」（漏講的時候對方怎麼追問）：%s' % x['t'])
            if not 2 <= len(x['o']) <= 14:
                E(x['ln'], '畫面上的提示要 2～14 個字：%s' % x['o'])
            if re.search(r'[ぁ-んァ-ヶ]', x['o']) or (lang == 'en' and re.search(r'[A-Za-z]{4,}', x['o'])):
                W(x['ln'], '畫面上的提示有外語，會洩漏答案：%s' % x['o'])
            if x['t'] in [s['t'] for sk in d['say'] for s in sk['s']]:
                W(x['ln'], '這一點跟句型裡的句子一模一樣，換一句或講得更完整：%s' % x['t'])
            if (len(plain(x['t'])) > 28) if lang == 'ja' else (len(en_words(x['t'])) > 13):
                W(x['ln'], '這一點太長，記不住：%s' % x['t'])
        if len({x['o'] for x in tl['pts']}) < len(tl['pts']):
            E(0, '講清楚的提示有重複')
    # 上場
    sim, ids = d['sim'], [t['id'] for t in d['sim']['turns']]
    if not sim['open']:
        E(0, '上場少了 O 開場')
    if not sim['end']:
        E(0, '上場少了 Z 收尾')
    main = [t for t in sim['turns'] if '!' not in t['flag'] and '?' not in t['flag']]
    order = [t['id'] for t in main]
    for t in sim['turns']:
        for x in t['after'] + t['before']:
            if x not in order:
                E(t['ln'], '回合 %s 的先後條件寫了「%s」，沒有這個主要回合' % (t['id'], x))
        if (t['after'] or t['before']) and '!' not in t['flag'] and '*' not in t['flag']:
            E(t['ln'], '回合 %s：先後條件（>回合、<回合）只給突發（!）和打亂（*）的用' % t['id'])
    sup = [t for t in sim['turns'] if '!' in t['flag']]
    if not 3 <= len(main) <= 7:
        E(0, '上場主要回合要 3～7 個，現在 %d 個' % len(main))
    if len(sup) < 2:
        E(0, '突發狀況（# 名稱 !）至少 2 個，現在 %d 個' % len(sup))
    if len(set(ids)) != len(ids):
        E(0, '回合名稱重複')
    for t in sim['turns']:
        if not t['cue'] and not t['npc']:
            E(t['ln'], '回合 %s 要有 C（叫他開口）或 N（對方先講）' % t['id'])
        if not t['ans']:
            E(t['ln'], '回合 %s 沒有 A' % t['id'])
        ks = [a['k'] for a in t['ans']]
        for w in t['want']:
            if w['k'] not in ks:
                E(t['ln'], '回合 %s 的任務 %s 沒有對應的 A' % (t['id'], w['k']))
        for k in list(t['react']) + list(t['jump']):
            if k not in ks:
                E(t['ln'], '回合 %s 的 R/G 代號 %s 沒有對應的 A' % (t['id'], k))
        for k, v in t['jump'].items():
            if v not in ids:
                E(t['ln'], '回合 %s 要跳去的 %s 不存在' % (t['id'], v))
        if t['info'] and (len(t['info']) < 3 or len({i['o'] for i in t['info']}) < len(t['info'])):
            E(t['ln'], '回合 %s 的 I 至少 3 種、短答案不能重複' % t['id'])
        if t['info'] and not t['q']:
            E(t['ln'], '回合 %s 有 I 就要有 Q' % t['id'])
        if t['npc'] and not t['easy']:
            E(t['ln'], '回合 %s 少了 E（他聽不懂時，對方換簡單的講法）' % t['id'])
    for m in matcher(d):
        (warn if m[0] == '⚠' else err).append(m.lstrip('⚠'))
    d['_src'] = src
    return d, err, warn


def matcher(d):
    """用 App 同一支比對程式跑一次：每個回答句要對到自己，不能被前面的攔走。"""
    pack(d)
    p = subprocess.run(['node', os.path.join(ROOT, 'tools', 'match_lint.mjs')], input=json.dumps(d, ensure_ascii=False).encode('utf-8'), capture_output=True)
    if p.returncode:
        return ['比對程式出錯：' + p.stderr.decode('utf-8', 'replace')[-400:]]
    return json.loads(p.stdout.decode('utf-8'))


def pack(d):
    lang = d['lang']
    sents = [segs(x['t']) for _, x in all_lines(d)] if lang == 'ja' else []
    for sk in d['say']:
        sk['corep'] = pat_forms(lang, sk['core'], sents)
    for a in [a for t in d['sim']['turns'] for a in t['ans']] + (d['tell']['pts'] if d['tell'] else []):
        a['p'] = pat_forms(lang, a['pat'], sents)
    for _, x in all_lines(d):
        if lang == 'ja':
            x['r'] = romaji(x['t'])
    return d

# ---------- 指令 ----------

def lexicon(ds):
    """課程裡出現過的漢字詞 → 讀音，給手機把辨識結果轉成假名再比。"""
    lex = {}
    for d in ds:
        for _, x in all_lines(d):
            for w in tokens(x['t']):
                a, b = norm_ja(plain(w)), norm_ja(kana(w))
                if a != b:
                    lex.setdefault(a, b)
                for m in RUBY.finditer(w):
                    lex.setdefault(norm_ja(m.group(1)), norm_ja(m.group(2)))
        for w in d['word']:
            a, b = norm_ja(plain(w)), norm_ja(kana(w))
            if a != b:
                lex.setdefault(a, b)
    return lex


def main():
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    cmd = sys.argv[1]
    if cmd == 'lint':
        bad = 0
        for f in sys.argv[2:]:
            d, err, warn = lint(f)
            print('== %s %s' % (os.path.basename(os.path.dirname(f)) + '/' + os.path.basename(f), (d or {}).get('title', '')))
            for e in err:
                print('  ✗ ' + e)
            for w in warn:
                print('  ⚠ ' + w)
            if d and not err:
                ns = sum(len(k['s']) for k in d['say'])
                print('  ✓ 通過：骨架 %d 個 %d 句、聽 %d%s、回合 %d、字 %d（他要講的：母語者原句 %d、換字 %d、網站 %d、自己寫 %d）' % (
                    len(d['say']), ns, len(d['hear']), '、講清楚 %d 點' % len(d['tell']['pts']) if d['tell'] else '', len(d['sim']['turns']), len(d['word']), d['_src']['T'], d['_src']['~'], d['_src']['W'], d['_src']['-']))
            bad += bool(err)
        sys.exit(1 if bad else 0)
    if cmd == 'pack':                                            # 單獨打包一關，印成 JSON（test/talks.mjs 用）
        d, err, _ = lint(os.path.join(ROOT, 'content', sys.argv[2], stem(no_of(sys.argv[3])) + '.txt'))
        if err:
            sys.exit('\n'.join(err))
        print(json.dumps(d, ensure_ascii=False))
    if cmd == 'build':
        import build, credits
        build.main()
        credits.main()                                           # 例句是誰寫的，跟著課文一起更新（授權要求標作者）


if __name__ == '__main__':
    if sys.prefix == sys.base_prefix and 'lang_method' not in sys.executable:
        sys.exit(subprocess.run([VENV, os.path.abspath(__file__)] + sys.argv[1:]).returncode)
    main()
