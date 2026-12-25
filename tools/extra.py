# 「隨身」頁的題目：聽數字、五十音。讀音照規則算出來，tests 會再和 UniDic 對一次。
import re
import course as C

CJK = re.compile(r'(?<=[\u4e00-\u9fff]) (?=[\u4e00-\u9fff])')

D = ['', 'いち', 'に', 'さん', 'よん', 'ご', 'ろく', 'なな', 'はち', 'きゅう']


def jnum(n):
    """數字 → 一段一段的念法，例 1280 → [せん, にひゃく, はちじゅう]"""
    out = []
    if n >= 10000:
        out += [''.join(jnum(n // 10000)) + 'まん']
        n %= 10000
    if n >= 1000:
        k = n // 1000
        out.append({1: 'せん', 3: 'さんぜん', 8: 'はっせん'}.get(k, D[k] + 'せん'))
        n %= 1000
    if n >= 100:
        k = n // 100
        out.append({1: 'ひゃく', 3: 'さんびゃく', 6: 'ろっぴゃく', 8: 'はっぴゃく'}.get(k, D[k] + 'ひゃく'))
        n %= 100
    if n >= 10:
        k = n // 10
        out.append(('' if k == 1 else D[k]) + 'じゅう')
        n %= 10
    if n:
        out.append(D[n])
    return out


def hour(h):
    t, u = h // 10, h % 10
    if h == 10 or h == 20:
        return ('にじゅう' if t == 2 else 'じゅう') + 'じ'
    return ['', 'じゅう', 'にじゅう'][t] + {4: 'よ', 7: 'しち', 9: 'く'}.get(u, D[u]) + 'じ'


def minute(m):
    t, u = m // 10, m % 10
    if not u:
        return ('' if t == 1 else D[t]) + 'じゅっぷん'
    return (('' if t == 1 else D[t]) + 'じゅう' if t else '') + {1: 'いっぷん', 2: 'にふん', 3: 'さんぷん', 4: 'よんぷん', 5: 'ごふん', 6: 'ろっぷん', 7: 'ななふん', 8: 'はっぷん', 9: 'きゅうふん'}[u]


MONTH = ['', 'いち', 'に', 'さん', 'し', 'ご', 'ろく', 'しち', 'はち', 'く', 'じゅう', 'じゅういち', 'じゅうに']
DAY = {1: 'ついたち', 2: 'ふつか', 3: 'みっか', 4: 'よっか', 5: 'いつか', 6: 'むいか', 7: 'なのか', 8: 'ようか', 9: 'ここのか', 10: 'とおか', 14: 'じゅうよっか', 20: 'はつか', 24: 'にじゅうよっか',
       17: 'じゅうしちにち', 19: 'じゅうくにち', 27: 'にじゅうしちにち', 29: 'にじゅうくにち'}
FLOOR = {1: 'いっかい', 2: 'にかい', 3: 'さんがい', 4: 'よんかい', 5: 'ごかい', 6: 'ろっかい', 7: 'ななかい', 8: 'はっかい', 9: 'きゅうかい', 10: 'じゅっかい'}


def ja():
    out = []

    def add(k, f, v, digits, parts, tpl, zh):
        """tpl 裡的 {} 換成「數字[讀音]」；parts 是一段一段的讀音，拼音照這個斷開。"""
        t = tpl.replace('{}', '%s[%s]' % (digits, ''.join(parts)))
        r = C.romaji(tpl.replace('{}', '數')).replace('數', ' '.join(C.romaji(p) for p in parts))
        out.append({'k': k, 'f': f, 'v': v, 't': t, 'zh': CJK.sub('', zh), 'r': r})

    P = [('{} に なります。', '%s 日圓。'), ('お会計[かいけい]、 {} です。', '總共 %s 日圓。'), ('全部[ぜんぶ] で {} です。', '全部 %s 日圓。')]
    for i, n in enumerate([108, 150, 330, 380, 580, 660, 750, 880, 980, 1050, 1100, 1280, 1650, 1800, 2380, 3300, 3680, 4500, 6800, 7150, 8800, 9900, 12800, 13500, 16500, 38000]):
        a, z = P[i % 3]
        add('價錢', '', str(n), '%d円' % n, jnum(n) + ['えん'], a, z % format(n, ','))
    T = [('{} に 出発[しゅっぱつ] します。', '%s 出發。'), ('{} から です。', '%s 開始。'), ('{} まで です。', '到 %s 為止。'), ('{} に お越[こ]し ください。', '請 %s 過來。')]
    for i, (h, m) in enumerate([(4, 0), (7, 0), (9, 0), (4, 30), (7, 30), (9, 30), (6, 15), (8, 45), (10, 10), (11, 50), (1, 20), (2, 40), (5, 5), (12, 25), (7, 8), (9, 15), (4, 16), (14, 0), (17, 30), (19, 0), (20, 15), (21, 45)]):
        a, z = T[i % 4]
        half = m == 30
        parts = [hour(h)] + (['はん'] if half else [minute(m)] if m else [])
        add('時間', 't', '%d:%02d' % (h, m), '%d時%s' % (h, '半' if half else '%d分' % m if m else ''), parts, a, z % ('%d 點%s' % (h, '半' if half else ' %d 分' % m if m else '')))
    for n in (1, 4, 7, 9, 13, 14, 21):
        add('幾號、幾樓', '', str(n), '%d番線' % n, jnum(n) + ['ばんせん'], '{} です。', '%d 號月台。' % n)
    for n in (17, 23, 38, 44, 72, 86, 104, 119):
        add('幾號、幾樓', '', str(n), '%d番' % n, jnum(n) + ['ばん'], '{} の お客様[きゃくさま]。', '%d 號的客人。' % n)
    for n in (1, 3, 4, 6, 8, 9, 10):
        add('幾號、幾樓', '', str(n), '%d階' % n, [FLOOR[n]], '{} です。', '%d 樓。' % n)
    Q = [('{} です。', '%s。'), ('{} から です。', '從 %s 開始。'), ('{} まで です。', '到 %s 為止。')]
    for i, (m, d) in enumerate([(4, 1), (7, 4), (9, 8), (1, 2), (1, 20), (3, 3), (5, 5), (6, 6), (7, 7), (8, 10), (10, 9), (11, 14), (12, 24), (12, 31), (2, 17), (4, 29), (9, 19), (6, 13), (8, 11), (10, 25)]):
        a, z = Q[i % 3]
        add('日期', 'd', '%d/%d' % (m, d), '%d月%d日' % (m, d), [MONTH[m] + 'がつ', DAY.get(d) or ''.join(jnum(d)) + 'にち'], a, z % ('%d 月 %d 日' % (m, d)))
    return out


ONES = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split()
TENS = ' ten twenty thirty forty fifty sixty seventy eighty ninety'.split(' ')


def enum(n):
    return ONES[n] if n < 20 else TENS[n // 10] + ('-' + ONES[n % 10] if n % 10 else '')


ORD = {1: 'first', 2: 'second', 3: 'third', 5: 'fifth', 8: 'eighth', 9: 'ninth', 12: 'twelfth', 20: 'twentieth', 30: 'thirtieth', 21: 'twenty-first', 22: 'twenty-second', 23: 'twenty-third', 31: 'thirty-first'}
MON = ' January February March April May June July August September October November December'.split(' ')


def en():
    out = []

    def add(k, f, v, show, say, tpl, zh):
        out.append({'k': k, 'f': f, 'v': v, 't': tpl.replace('{}', show), 'say': tpl.replace('{}', say), 'zh': CJK.sub('', zh)})

    P = [("That'll be {}.", '一共 %s 元。'), ('Your total is {}.', '總共 %s 元。'), ('It comes to {}.', '加起來 %s 元。')]
    for i, (d, c) in enumerate([(13, 0), (30, 0), (15, 0), (50, 0), (16, 0), (60, 0), (4, 50), (7, 25), (9, 99), (12, 80), (14, 50), (18, 15), (19, 90), (23, 75), (27, 40), (36, 5), (42, 60), (48, 30), (85, 0), (115, 0), (130, 0), (240, 0)]):
        a, z = P[i % 3]
        n = {115: 'a hundred fifteen', 130: 'a hundred thirty', 240: 'two hundred forty'}.get(d) or enum(d)
        say = n + (' ' + ('oh ' if c < 10 else '') + enum(c) if c else ' dollars')
        v = '%d.%02d' % (d, c) if c else str(d)
        add('價錢', 'c', v, '$' + v, say, a, z % v)
    T = [('It leaves at {}.', '%s 出發。'), ('The next one is at {}.', '下一班是 %s。'), ('Boarding starts at {}.', '%s 開始登機。'), ('Your train leaves at {}.', '你的火車 %s 出發。')]
    for i, (h, m, s) in enumerate([(7, 45, ''), (8, 15, 'quarter past eight'), (6, 30, 'half past six'), (8, 50, 'ten to nine'), (9, 5, ''), (11, 0, "eleven o'clock"), (5, 15, ''), (5, 50, ''), (4, 13, ''), (4, 30, ''), (10, 40, ''), (12, 20, ''), (3, 45, 'quarter to four'), (2, 10, ''), (1, 55, ''), (6, 20, 'twenty past six'), (7, 16, ''), (9, 35, ''), (10, 0, 'ten'), (12, 45, '')]):
        a, z = T[i % 4]
        say = s or enum(h) + (' ' + ('oh ' if m < 10 else '') + enum(m) if m else '')
        add('時間', 't', '%d:%02d' % (h, m), s if s and s not in ('ten', "eleven o'clock") else '%d:%02d' % (h, m), say, a, z % ('%d:%02d' % (h, m)))
    G = [("You're in room {}.", '你在 %s 號房。', [('315', 'three fifteen'), ('1508', 'fifteen oh eight'), ('702', 'seven oh two'), ('1140', 'eleven forty'), ('613', 'six thirteen'), ('630', 'six thirty')]),
         ("It's at gate {}.", '在 %s 號登機門。', [('14', 'fourteen'), ('40', 'forty'), ('17', 'seventeen'), ('70', 'seventy'), ('26', 'twenty-six')]),
         ('Take the number {} bus.', '搭 %s 號公車。', [('18', 'eighteen'), ('80', 'eighty'), ('42', 'forty-two'), ('9', 'nine'), ('5', 'five')]),
         ('Go to platform {}.', '到 %s 號月台。', [('13', 'thirteen'), ('3', 'three'), ('8', 'eight'), ('11', 'eleven')])]
    for a, z, ls in G:
        for v, say in ls:
            add('幾號', '', v, v, say, a, z % v)
    Q = [("It's on {}.", '在 %s。'), ("We're open until {}.", '我們開到 %s。'), ('The next one is on {}.', '下一場在 %s。')]
    for i, (m, d) in enumerate([(3, 3), (3, 13), (3, 30), (5, 21), (7, 30), (6, 13), (1, 1), (2, 12), (4, 5), (8, 15), (8, 18), (9, 20), (10, 31), (11, 22), (12, 24), (12, 9), (5, 16), (7, 4), (10, 2), (6, 25)]):
        a, z = Q[i % 3]
        o = ORD.get(d) or (enum(d - d % 10) + '-' if d > 20 else '') + (ORD.get(d % 10) if d > 20 and d % 10 in ORD else enum(d % 10 if d > 20 else d) + 'th')
        suf = 'th' if 10 < d < 14 else {1: 'st', 2: 'nd', 3: 'rd'}.get(d % 10, 'th')
        add('日期', 'd', '%d/%d' % (m, d), '%s %d%s' % (MON[m], d, suf), '%s %s' % (MON[m], o), a, z % ('%d 月 %d 日' % (m, d)))
    return out


def kana():
    """五十音、濁音、拗音：念片假名，免得「は」被念成 wa。"""
    ks = [c for c in 'あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわをんがぎぐげござじずぜぞだぢづでどばびぶべぼぱぴぷぺぽ']
    ks += [a + b for a in 'きしちにひみりぎじびぴ' for b in 'ゃゅょ']
    clear = {'う': 'う', 'お': 'お', 'ふ': 'フ。', 'む': 'ムッ', 'ら': 'ラ。', 'を': 'を', 'だ': 'だ', 'で': 'で', 'ば': 'バ。', 'しゃ': 'しゃ', 'しゅ': 'しゅ', 'にょ': 'ニョ。', 'りょ': 'りょ', 'びゃ': 'ビャ。', 'びゅ': 'びゅ', 'ぴゅ': 'ピュ。'}
    for k in ks:                                                 # clear：這樣寫念得比較清楚（用音素模型一個一個比過）
        yield {'c': k, 'r': C.ROMA[k], 'say': clear.get(k) or ''.join(chr(ord(x) + 0x60) for x in k)}


if __name__ == '__main__':
    import io, sys
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    bad = 0

    def kan(m):
        n, o = int(m.group()), ''
        if n >= 10000:
            o, n = kan(re.match(r'.+', str(n // 10000))) + '万', n % 10000
        for u, c in ((1000, '千'), (100, '百'), (10, '十')):
            if n >= u:
                o, n = o + ('' if n // u == 1 else ' 一二三四五六七八九'[n // u]) + c, n % u
        return o + (' 一二三四五六七八九'[n] if n else '')
    for x in ja():
        a, b = C.norm_ja(C.kana(x['t'])), C.norm_ja(C.reading(re.sub(r'\d+', kan, C.plain(x['t']))))
        if a != b:
            bad += 1
            print('⚠ %s  我「%s」辭典「%s」' % (C.plain(x['t']), a, b))
    print('日文 %d 題，%d 題讀音跟辭典不同；英文 %d 題；五十音 %d 個' % (len(ja()), bad, len(en()), len(list(kana()))))
    for x in ja()[::9] + en()[::7]:
        print(x['k'], x['v'], C.plain(x['t']), '|', x.get('r') or x['say'], '|', x['zh'])
