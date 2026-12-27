# 「從零開始」的課（content/ja|en/aNN.txt，101～）、「怎麼講才禮貌」的課（mNN.txt，401～）、「文法」的課（gNN.txt，501～）：讀取、檢查、打包。格式寫在 content/ZERO.md，文法課另外看 content/GRAM.md。
#   python tools/zero.py lint [ja|en] [課…]      檢查
#   python tools/zero.py show ja 1               把一課印成一步一步的樣子，念一遍用
# 最重要的一條：要他開口講的每一塊，前面（這一課或更早）一定教過，不然就是錯。
import glob, os, re, subprocess, sys, unicodedata
import course as C

KAN = r'[%s0-9０-９A-Za-zＡ-Ｚａ-ｚ\-]+' % C.KANJI
# 平假名、片假名是從哪個漢字來的（給認得漢字的人記）
HIRA = dict(zip('あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわをん',
                '安以宇衣於加幾久計己左之寸世曽太知川天止奈仁奴祢乃波比不部保末美武女毛也由与良利留礼呂和遠无'))
KATA = dict(zip('アイウエオカキクケコサシスセソタチツテトナニヌネノハヒフヘホマミムメモヤユヨラリルレロワヲン',
                '阿伊宇江於加幾久介己散之須世曽多千川天止奈二奴祢乃八比不部保万三牟女毛也由與良利流礼呂和乎尓'))
for c in 'つ':
    HIRA[c] = ''
for c in 'キケツトマユワン':
    KATA[c] = ''        # 專家有好幾種說法的，不講（2026-12-25 對過維基百科「平仮名」「片仮名」的對照圖）
SAY = {'こんにちは': 'こんにちわ', 'こんばんは': 'こんばんわ', 'は': 'わ', 'を': 'お', 'へ': 'え', 'では': 'でわ', 'それでは': 'それでわ', 'お名前は': 'おなまえわ'}


BASE = {'a': 100, 'm': 400, 'g': 500}                                           # 檔名開頭 → 編號從幾號開始


class Bad(Exception):
    pass


def beats(tok):
    """一塊日文念起來一拍一拍：[[羅馬拼音, 幾拍, 假名]]。畫面上跟著聲音一拍一拍亮；不出聲的時候一個音一塊拿來排。"""
    core = C.PUNC.sub('', re.sub(r'[<>]', '', tok)) if '[' not in tok else re.sub(r'[<>、。，．！？!?…「」]', '', tok)
    segs, i = [], 0
    for m in C.RUBY.finditer(core):
        if m.start() > i:
            segs.append(core[i:m.start()])
        segs.append(m.group(2))
        i = m.end()
    if i < len(core):
        segs.append(core[i:])
    show = list(segs)                                                      # 寫出來的樣子（は），念的是 わ
    if len(segs) == 1:
        segs = [SAY.get(segs[0], segs[0])]
    elif len(segs) > 1 and segs[-1] == 'は':
        segs[-1] = 'わ'
    out, hold = [], ''
    for s, z in zip(segs, show):
        k, i, first = C.hira(s), 0, True
        while i < len(k):
            u = k[i:i + 2] if len(k[i:i + 2]) == 2 and k[i:i + 2] in C.ROMA else k[i]
            w = z[i:i + len(u)]
            i += len(u)
            if u == 'っ':
                hold = w
                continue
            if u == 'ー':
                if out:
                    out[-1][0] = out[-1][0][:-1] + {'a': 'ā', 'i': 'ī', 'u': 'ū', 'e': 'ē', 'o': 'ō'}.get(out[-1][0][-1], out[-1][0][-1])
                    out[-1][1] += 1
                    out[-1][2] += w
                continue
            r = C.romaji_part(u)
            if hold and out:
                out[-1][0] += 't' if r.startswith('ch') else r[:1]
                out[-1][1] += 1
                out[-1][2] += hold
            hold = ''
            if not first and out and ((u == 'う' and out[-1][0][-1] in 'ou') or (u == 'お' and out[-1][0][-1] == 'o') or (u == 'あ' and out[-1][0][-1] == 'a')):
                out[-1][0] = out[-1][0][:-1] + {'o': 'ō', 'u': 'ū', 'a': 'ā'}[out[-1][0][-1]]
                out[-1][1] += 1
                out[-1][2] += w
                continue
            out.append([r, 1, w])
            first = False
    return out


def base(c):
    """が → (か, ゛)、ぱ → (は, ゜)、か → (か, '')"""
    n = unicodedata.normalize('NFD', c)
    return (n[0], {'\u3099': '゛', '\u309a': '゜'}[n[1]]) if len(n) == 2 else (c, '')


def en_key(t):
    return ' '.join(C.en_words(t))


def key(lang, t):
    """一塊的代號：日文去掉標點，英文轉小寫"""
    return C.PUNC.sub('', re.sub(r'[<>\s]', '', t)) if lang == 'ja' else en_key(t)


def felt(t, ln):
    """不要這樣講的那句，後面寫「字面意思」對方聽起來怎樣 → (字面, 怎樣)"""
    m = re.match(r'「(.+?)」(.+)$', t)
    if not m:
        raise Bad('第 %d 行：不要這樣講的例子要寫成「字面意思」對方聽起來怎樣：%s' % (ln, t))
    return {'zh': m.group(1), 'why': m.group(2)}


def told(t):
    """中文。說明 → (中文, 說明)：最後一個標點後面還有字，就是說明"""
    m = re.match(r'(.*[。！？…])([^。！？…]+)$', t)
    return {'zh': m.group(1), 'note': m.group(2)} if m else {'zh': t}


def parse(path):
    lang = 'ja' if '/ja/' in path.replace('\\', '/') else 'en'
    d = {'lang': lang, 'path': path, 'steps': [], 'more': [], 'word': {}, 'xword': {}, 'base': BASE[os.path.basename(path)[0]]}
    talk = None
    for ln, raw in enumerate(open(path, encoding='utf-8-sig'), 1):
        l = raw.strip()
        if not l or l.startswith('//'):
            continue
        if l[0] == '@':
            k, _, v = l[1:].partition(' ')
            d[k] = v.strip()
            continue
        tag, body = l[0], l[1:].strip()
        p = [x.strip() for x in body.split('|')]

        def need(lo, hi, what):
            if not lo <= len(p) <= hi:
                raise Bad('第 %d 行：%s 要 %d～%d 格，現在 %d 格：%s' % (ln, what, lo, hi, len(p), l))
        p2 = lambda i: p[i] if len(p) > i else ''
        if tag == ':' and talk is not None:                                # 對話中間發生了什麼（拉麵來了）
            talk['lines'].append({'who': 'act', 't': '', 'zh': body, 'ln': ln})
            continue
        if tag in '<>':
            if talk is None:
                raise Bad('第 %d 行：對話的句子要接在 D 或 E 後面：%s' % (ln, l))
            if tag == '>':
                need(2, 2, '對方的話「> 外語 | 中文」')
                talk['lines'].append({'who': 'npc', 't': p[0], 'zh': p[1], 'ln': ln})
            else:
                need(2, 3, '他的話「< 外語 | 要他做什麼 | 中文」')
                talk['lines'].append({'who': 'me', 't': p[0], 'cue': p[1], 'zh': p2(2), 'ln': ln})
            continue
        talk = None
        if tag == 'B':
            need(2, 4, '新的一塊「B 外語 | 中文 | 說明 | 圖」')
            d['steps'].append({'k': 'block', 't': p[0], 'zh': p[1], 'note': p2(2), 'pic': p2(3), 'ln': ln})
        elif tag == 'T':
            need(2, 4, '說明「T 標題 | 內文 | 例子 | 中文」')
            d['steps'].append({'k': 'tip', 'title': p[0], 'text': p[1], 't': p2(2), 'zh': p2(3), 'ln': ln})
        elif tag == 'J':
            need(2, 3, '拼起來「J 外語 | 中文 | 說明」')
            d['steps'].append({'k': 'join', 't': p[0], 'zh': p[1], 'note': p2(2), 'ln': ln})
        elif tag == 'X':
            need(2, 3, '換一塊「X 外語 | 中文 | 情境」')
            d['steps'].append({'k': 'swap', 't': p[0], 'zh': p[1], 'cue': p2(2), 'ln': ln})
        elif tag == 'R':
            need(3, 3, '自己講「R 外語 | 中文 | 情境」')
            d['steps'].append({'k': 'recall', 't': p[0], 'zh': p[1], 'cue': p[2], 'ln': ln})
        elif tag == 'L':
            need(2, 3, '對方會這樣說「L 外語 | 中文 | 說明」')
            d['steps'].append({'k': 'listen', 't': p[0], 'zh': p[1], 'note': p2(2), 'ln': ln})
        elif tag == 'H':
            need(4, 4, '聽聽看「H 外語 | 對的中文 | 錯的 | 錯的」')
            d['steps'].append({'k': 'quiz', 't': p[0], 'zh': p[1], 'opts': p[1:], 'ln': ln})
        elif tag in 'GF':                                                 # G 看完會考聽力，F 看看就好
            need(3, 3, '一組「%s 標題 | 說明 | 外語=中文; …」' % tag)
            items = []
            for it in re.split(r'[;；]', p[2]):
                if it.strip():
                    a, _, b = it.partition('=')
                    items.append({'t': a.strip(), 'zh': b.strip(), 'ln': ln})
            d['steps'].append({'k': 'grid', 'title': p[0], 'text': p[1], 'items': items, 'ln': ln, **({'free': 1} if tag == 'F' else {})})
        elif tag == 'V':
            need(5, 5, '對比「V 情境 | 不要這樣講 | 對方聽起來 | 這樣講 | 中文」')
            d['steps'].append({'k': 'versus', 'cue': p[0], 'bad': [{'t': p[1], **felt(p[2], ln), 'ln': ln}], 't': p[3], **told(p[4]), 'ln': ln})
        elif tag == 'P':
            if len(p) not in (5, 7):
                raise Bad('第 %d 行：選一句要 5 或 7 格「P 情境 | 對的 | 中文 | 不好的 | 對方聽起來 | 不好的 | 對方聽起來」，現在 %d 格：%s' % (ln, len(p), l))
            d['steps'].append({'k': 'pick', 'cue': p[0], 't': p[1], **told(p[2]), 'bad': [{'t': p[i], **felt(p[i + 1], ln), 'ln': ln} for i in range(3, len(p), 2)], 'ln': ln})
        elif tag == 'S':
            need(3, 3, '看出來「S 問句 | 答案 | 外語=中文; 外語=中文」，要看的地方用 <> 框起來')
            items = []
            for it in re.split(r'[;；]', p[2]):
                if it.strip():
                    a, _, b = it.strip().rpartition('=')
                    items.append({'t': re.sub('[<>]', '', a).strip(), 'hi': a.strip(), 'zh': b.strip(), 'ln': ln})
                    if '<' not in a:
                        raise Bad('第 %d 行：這句沒有框出要看的地方：%s' % (ln, it))
            d['steps'].append({'k': 'spot', 'title': p[0], 'text': p[1], 'items': items, 'ln': ln})
        elif tag == 'C':
            need(4, 4, '變一變「C 標題 | 說明 | 考的時候怎麼問 | 原本 > 變成 = 中文 ~ 錯的 ~ 錯的; …」')
            items = []
            for it in re.split(r'[;；]', p[3]):
                m = re.match(r'(.+?) > (.+?) = (.+?) ~ (.+)$', it.strip())
                if it.strip() and not m:
                    raise Bad('第 %d 行：變一變的每一個要寫成「原本 > 變成 = 中文 ~ 錯的 ~ 錯的」：%s' % (ln, it))
                if m:
                    items.append({'t': m.group(2), 'was': {'t': m.group(1), 'ln': ln}, 'zh': m.group(3), 'bad': [{'t': x.strip(), 'ln': ln} for x in m.group(4).split('~')], 'ln': ln})
            d['steps'].append({'k': 'change', 'title': p[0], 'text': p[1], 'ask': p[2], 'items': items, 'ln': ln})
        elif tag == 'K':
            need(1, 3, '認字「K 詞 | 中文 | 說明」')
            d['steps'].append({'k': 'kana', 'word': p[0], 'zh': p2(1), 'note': p2(2), 'ln': ln})
        elif tag == 'D':
            talk = {'k': 'talk', 'open': p[0], 'lines': [], 'ln': ln}
            d['steps'].append(talk)
        elif tag == 'E':
            need(6, 6, '多練的情境「E 標題 | 你在哪裡 | 現場圖 | 講完的字 | 對方是誰 | 聲音」')
            talk = {'k': 'talk', 'title': p[0], 'open': p[1], 'pic': p[2], 'win': p[3], 'who': p[4], 'voice': p[5], 'lines': [], 'ln': ln}
            d['more'].append(talk)
        elif tag == '+':
            d['steps'].append({'k': 'ok', 'toks': body.split(), 'ln': ln})
        elif tag == 'W':
            for it in re.split(r'[;；]', body):
                if '=' in it:
                    a, _, b = it.partition('=')
                    d['xword' if d['more'] else 'word'][a.strip()] = b.strip()      # 多練的情境自己的詞分開放：沒練過的不能當成學過
        else:
            raise Bad('第 %d 行：看不懂的開頭「%s」：%s' % (ln, tag, l))
    return d


def sents(d):
    """這一課所有外語：(誰, 項目)"""
    for s in d['steps'] + d['more']:
        if s['k'] in ('block', 'join', 'swap', 'recall'):
            yield 'me', s
        elif s['k'] in ('listen', 'quiz'):
            yield 'npc', s
        elif s['k'] in ('versus', 'pick'):
            yield 'pick', s
            for x in s['bad']:
                yield 'bad', x
        elif s['k'] == 'tip' and s['t']:
            yield 'me', s
        elif s['k'] == 'grid':
            for x in s['items']:
                yield 'me', x
        elif s['k'] == 'spot':
            for x in s['items']:
                yield 'spot', x
        elif s['k'] == 'change':
            for x in s['items']:
                yield 'me', x
                for y in (x['was'], *x['bad']):
                    yield 'bad', {'zh': x['zh'], **y}
        elif s['k'] == 'talk':
            for x in s['lines']:
                if x['who'] != 'act':
                    yield x['who'], x


def lit_roma(t):
    """食[た]べ<ました> → tabe<mashita>：拼音上要亮的那一截"""
    out = []
    for w in t.split():
        r = C.romaji(re.sub('[<>]', '', w))
        m = re.match(r'(.*)<(.+)>([^<>]*)$', w)
        if not m:
            out.append(r)
            continue
        a, b = C.romaji(m.group(1)) if m.group(1) else '', C.romaji(m.group(2) + m.group(3)) if m.group(1) else r
        at = len(r) - len(b)
        if m.group(1) and r != a + b:                                      # 切開來念的跟整個念的不一樣（っ、長音）：整個詞都亮
            a, b, at = '', r, 0
        tail = re.search(r'[,.?!]*$', b).group(0)
        out.append(r[:at] + '<' + b[:len(b) - len(tail)] + '>' + tail)
    return ' '.join(out)


def learn(lang, x, com, into):
    """教了一塊：整塊記下來，日文裡面的每個詞也記（いくら です か → いくら、です、か）"""
    into[key(lang, x['t'])] = x['zh']
    ws = toks(lang, x['t']) if lang == 'ja' else []
    for w in ws if len(ws) > 1 else []:
        k = key(lang, w)
        if k not in into:
            into[k] = com.get(k) or (x['zh'] if w == ws[0] else '')


def toks(lang, t):
    return [w for w in t.split() if C.PUNC.sub('', w)] if lang == 'ja' else C.en_words(t)


def cover(lang, t, known):
    """句子用已知的塊去蓋，回傳蓋不到的。從長的開始比。"""
    ja = lang == 'ja'
    ws, i, left = [key(lang, w) for w in toks(lang, t)] if ja else toks(lang, t), 0, []
    while i < len(ws):
        for n in range(min(7, len(ws) - i), 0, -1):
            if ('' if ja else ' ').join(ws[i:i + n]) in known:
                i += n
                break
        else:
            left.append(ws[i])
            i += 1
    return left


def files(lang):
    return sorted(glob.glob(os.path.join(C.ROOT, 'content', lang, '[amg][0-9][0-9].txt')))


def load(lang):
    return [parse(f) for f in files(lang)]


def lint(lang, ds=None):
    """照順序檢查整套：回傳 [(課, 錯, 提醒)]"""
    ds, out, snap = ds or load(lang), [], {}
    from build import VOICE
    ills = set(re.findall(r'^"?(\w+)"?: ?\[', open(os.path.join(C.ROOT, 'js', 'ills.js'), encoding='utf-8').read(), re.M))
    xgloss, taught, gloss, com, zh_of, kana_done = {}, {}, {}, {key(lang, k): v for k, v in C.common(lang).items()}, {}, set()
    scene_toks = {key(lang, w) for f in glob.glob(os.path.join(C.ROOT, 'content', 'ja', '[0-9][0-9].txt')) for w in re.split(r'[\s|=;/]+', open(f, encoding='utf-8-sig').read())} if lang == 'ja' else set()      # 場合課文用過的斷詞，兩邊要一致
    for d in ds:
        err, warn = [], []
        E = lambda ln, m: err.append('第 %s 行：%s' % (ln, m) if ln else m)
        W = lambda ln, m: warn.append('第 %s 行：%s' % (ln, m) if ln else m)
        for k in ('no', 'title', 'pic', 'can', 'win', 'who', 'voice'):
            if not d.get(k):
                E(0, '少了 @%s' % k)
        man, gram = d['base'] == 400, d['base'] == 500
        solo = man or gram                                                # 可以跳著上的課
        if man and sum(s['k'] == 'versus' for s in d['steps']) != 1:
            E(0, '怎麼講才禮貌的課，要剛好一個對比 V')
        if man and sum(s['k'] == 'pick' for s in d['steps']) < 2:
            E(0, '怎麼講才禮貌的課，至少要兩題 P')
        if gram:
            old = {key(lang, x['t']) for o in ds if o['base'] == 100 or (gram and o['base'] == 500 and int(o['no']) < int(d['no'])) for _, x in sents(o)}
            ks = [s['k'] for s in d['steps'] if s['k'] != 'ok']
            if ks[0] != 'spot':
                E(0, '文法的課，第一步要是「看出來」S')
            if ks.count('pick') < 2:
                E(0, '文法的課，至少要兩題 P')
            for k in ('src', 'term'):
                if not d.get(k):
                    E(0, '少了 @%s' % k)
            for s in d['steps']:
                for x in s['items'] if s['k'] == 'spot' else ():
                    if key(lang, x['t']) not in old:
                        E(x['ln'], '「看出來」要用基礎 20 課、前面文法課學過的句子，這句沒學過：%s' % x['t'])
        if d.get('src') and not re.search(r' \| https://\S+$', d['src']):
            E(0, '@src 要寫成「說明 | https://網址」')
        before = (taught, gloss)
        if solo:                                                          # 這幾組可以跳著上，每一課要自己站得住：別課教過的不算。文法課是上完基礎第幾課（@after）之後上的，那之前教過的算會
            taught, gloss = ({}, {}) if man else tuple(dict(x) for x in snap.get(int(d.get('after') or 20), ({}, {})))
        old_gloss = dict(gloss) if gram else {}
        for k, v in d['word'].items():
            gloss[key(lang, k)] = v
        for k, v in d['xword'].items():
            xgloss[key(lang, k)] = v
        seen_new = 0
        own = {key(lang, k): v for k, v in d['word'].items()}             # 這一課自己有中文的（畫面上點一個字，看到的就是這些）
        for s in d['steps']:
            if s['k'] == 'block':
                learn(lang, s, com, own)
        for s in d['steps'] + d['more']:
            if s['k'] == 'block':
                learn(lang, s, com, taught)
                learn(lang, s, {**com, **gloss}, gloss)
                seen_new += 1
            elif s['k'] in ('grid', 'change'):
                for x in s['items']:
                    taught[key(lang, x['t'])] = gloss[key(lang, x['t'])] = x['zh']
            elif s['k'] == 'ok':
                for w in s['toks']:
                    taught[key(lang, w)] = com.get(key(lang, w), '')
            rows = [('me' if s['k'] in ('join', 'swap', 'recall') else 'npc' if s['k'] in ('listen', 'quiz') else '', s)] if s['k'] not in ('talk', 'spot') else [(x.get('who', ''), x) for x in s.get('lines') or s['items']]
            for who, x in rows if solo or s['k'] in ('versus', 'pick') else ():
                miss = [] if (x.get('who') or x.get('k', '')) in ('act', 'block', 'tip', 'ok', 'change', 'grid', 'kana') else cover(lang, x['t'], {k: v for k, v in {**com, **old_gloss, **own}.items() if v})
                if miss:
                    E(x['ln'], '這一課裡沒有這幾個字的中文（補 W）：「%s」在 %s' % ('、'.join(miss), x['t']))
            for who, x in rows:
                if who == 'me':
                    miss = cover(lang, x['t'], taught)
                    if miss:
                        E(x['ln'], '還沒教過就要他講：「%s」在 %s' % ('、'.join(miss), x['t']))
                elif who == 'npc':
                    miss = cover(lang, x['t'], {**gloss, **com, **(xgloss if s.get('title') and s['k'] == 'talk' else {})})
                    if miss:
                        E(x['ln'], '對方的話有字沒有中文（補 W）：「%s」在 %s' % ('、'.join(miss), x['t']))
                if s['k'] in ('join', 'swap', 'recall'):
                    zh_of[key(lang, x['t'])] = x['zh']
                if s['k'] == 'talk' and who == 'me' and not x['zh']:
                    x['zh'] = zh_of.get(key(lang, x['t']), '') or gloss.get(key(lang, x['t']), '')
                    if not x['zh']:
                        E(x['ln'], '對話裡這句沒有中文，前面也沒教過整句：%s' % x['t'])
            if s['k'] == 'kana':
                new = [c for c in dict.fromkeys(s['word']) if base(c)[0] in HIRA or base(c)[0] in KATA]
                s['new'] = [c for c in new if c not in kana_done]
                kana_done |= set(new)
                if not s['new']:
                    W(s['ln'], '這個字裡沒有新的假名：%s' % s['word'])
                w = re.sub('[をはがに]$', '', s['word']) if len(s['word']) > 2 else s['word']
                if not any(w in C.PUNC.sub('', C.kana(k)) for k in {**taught, **gloss}):
                    W(s['ln'], '認字的這個詞沒教過：%s' % s['word'])
        if not any(s['k'] == 'talk' for s in d['steps']):
            E(0, '少了對話 D')
        for s in d['more']:
            me = [x for x in s['lines'] if x['who'] == 'me']
            if len(me) < 3:
                E(s['ln'], '多練的情境他只講 %d 句，至少要 3 句：%s' % (len(me), s['title']))
            if s['voice'] not in VOICE[lang]:
                E(s['ln'], '沒有這個聲音：%s' % s['voice'])
            if s['pic'] not in ills:
                E(s['ln'], '沒有這張現場圖：%s' % s['pic'])
            for i, x in enumerate(s['lines']):
                if x['who'] == 'act' and (i + 1 == len(s['lines']) or not i):
                    E(x['ln'], '旁白不能放在對話的開頭或最後：%s' % x['zh'])
                if len(x.get('cue', '')) > 14:
                    W(x['ln'], '要他做什麼寫太長（14 個字以內）：%s' % x['cue'])
        if not any(s['k'] in ('join', 'swap', 'recall') for s in d['steps']):
            E(0, '一句自己講的都沒有（J、X、R 至少一個）')
        if seen_new > 6:
            W(0, '新的塊有 %d 個，一課太多' % seen_new)
        for who, x in sents(d):
            t = x['t']
            if lang == 'ja':
                left = C.RUBY.sub('', t)
                if re.search('[%s]' % C.KANJI, left):
                    E(x['ln'], '漢字沒標讀音：%s' % t)
                if re.search('[0-9０-９A-Za-z]', left):
                    E(x['ln'], '數字或英文字母要標讀音：%s' % t)
                a, b = C.norm_ja(C.kana(t)), C.norm_ja(C.reading(C.plain(t)))
                if a != b:
                    W(x['ln'], '讀音跟辭典不同，再確認：%s 你寫「%s」辭典「%s」' % (C.plain(t), a, b))
            if not x.get('zh') and x.get('who') != 'me':
                E(x['ln'], '少了中文：%s' % t)
            if lang == 'ja' and scene_toks:
                odd = [w for w in toks(lang, t) if key(lang, w) not in scene_toks and key(lang, w) not in com]
                if odd:
                    d.setdefault('odd', []).extend(odd)
            bad = C.SIMP & set(x.get('zh', '') + x.get('note', '') + x.get('cue', '') + x.get('text', ''))
            if bad:
                W(x['ln'], '中文可能有簡體字：%s' % ''.join(sorted(bad)))
        if solo:
            taught, gloss = {**taught, **before[0]}, before[1]
        else:
            snap[int(d['no'])] = dict(taught), dict(gloss)
        out.append((d, err, warn))
    return out, kana_done, taught


def source(lang):
    """他要講的整句，跟母語者例句庫對一次：一模一樣的標編號。"""
    nat = C.native(lang)
    norm = (lambda s: C.norm_ja(s)) if lang == 'ja' else (lambda s: ' '.join(C.en_words(s)))
    by = {}
    for i, s in nat.items():
        by.setdefault(norm(s), i)
    got = {}
    for d in load(lang):
        for who, x in sents(d):
            if who == 'me' and x.get('zh') is not None:
                t = C.plain(x['t']) if lang == 'ja' else x['t']
                got[t] = by.get(norm(t), '')
    return got


def lexicon(lex):
    """課文裡的漢字詞 → 讀音，補進手機比對用的詞典"""
    for d in load('ja'):
        for _, x in sents(d):
            for w in C.tokens(x['t']):
                a, b = C.norm_ja(C.plain(w)), C.norm_ja(C.kana(w))
                if a != b:
                    lex.setdefault(a, b)
                for m in C.RUBY.finditer(w):
                    lex.setdefault(C.norm_ja(m.group(1)), C.norm_ja(m.group(2)))


def strip(x, *more):
    for k in ('ln', *more):
        x.pop(k, None)
    return x


def pack(lang, au, pics):
    """打包給 App：每一步加上聲音、羅馬拼音、拍子。au(句子, 聲音, 語速) → 聲音代號"""
    rs, _, _ = lint(lang)
    out, com = [], {key(lang, k): v for k, v in C.common(lang).items()}
    for d, err, _ in rs:
        if err:
            print('✗ %s 有錯，跳過：%s' % (os.path.basename(d['path']), err[:3]))
            continue
        a, b = ('f', 'm') if lang == 'ja' else ('us-f', 'us-m')
        v = d['voice']
        mine = b if v[-1:] == 'f' or v in ('of', 'us-f2') else a
        steps, words, own = [], {}, {key(lang, k): z for k, z in d['word'].items()}

        def full(x, voices, rate=0):
            if lang == 'ja':
                x['r'] = C.romaji(x['t'])
            x['a'] = [au(x, w, rate) for w in voices]
            return strip(x)
        for s in d['steps']:
            k = s['k']
            if k == 'ok':
                continue
            if k == 'block':
                learn(lang, s, com, words)
                if lang == 'ja':
                    s['m'] = [beats(w) for w in s['t'].split()]
                full(s, (a, b))
                if s['pic']:
                    pics.add(s['pic'])
            elif k in ('join', 'swap', 'recall'):
                full(s, (a, b))
            elif k == 'tip':
                if s['t']:
                    full(s, (a,))
                strip(s)
            elif k in ('listen', 'quiz'):
                full(s, (v,), 4)
            elif k in ('versus', 'pick'):                                  # 不好的講法只給看，不給聲音，免得耳朵記到錯的那句
                full(s, (a, b))
                for x in s['bad']:
                    if lang == 'ja':
                        x['r'] = C.romaji(x['t'])
                    strip(x)
            elif k == 'grid':
                for x in s['items']:
                    words[key(lang, x['t'])] = x['zh']
                    full(x, (a, b))
                strip(s)
            elif k == 'spot':
                for x in s['items']:
                    full(x, (a, b))
                    if lang == 'ja':
                        x['hr'] = lit_roma(x['hi'])
                strip(s)
            elif k == 'change':                                            # 錯的只給看，不給聲音
                for x in s['items']:
                    words[key(lang, x['t'])] = x['zh']
                    full(x, (a, b))
                    full(x['was'], (a, b))
                    for y in x['bad']:
                        if lang == 'ja':
                            y['r'] = C.romaji(y['t'])
                        strip(y)
                strip(s)
            elif k == 'kana':
                s['cs'] = [[c, HIRA.get(c) or KATA.get(c) or '', *(base(c) if base(c)[1] else ())] for c in s.pop('new')]
                strip(s)
            elif k == 'talk':
                s['win'] = d['win']
                for x in s['lines']:
                    if x['who'] == 'act':
                        x.pop('t')
                        strip(x)
                    else:
                        full(x, (v,) if x['who'] == 'npc' else (mine,), 4 if x['who'] == 'npc' else 0)
                strip(s)
            for f in ('note', 'pic', 'cue', 'zh', 't', 'title', 'text'):
                if s.get(f) == '':
                    s.pop(f)
            steps.append(s)
        for s in d['more']:                                              # 多練的情境：每段有自己的對方、聲音、現場圖
            w = s.pop('voice')
            me = b if w[-1:] == 'f' or w in ('of', 'us-f2') else a
            for x in s['lines']:
                if x['who'] == 'act':
                    x.pop('t')
                    strip(x)
                else:
                    full(x, (w,) if x['who'] == 'npc' else (me,), 4 if x['who'] == 'npc' else 0)
                    if x.get('cue') == '':
                        x.pop('cue')
            strip(s, 'k')
        pics.add(d['pic'])
        src = [x.strip() for x in d['src'].split(' | ')] if d.get('src') else None
        out.append({'no': d['base'] + int(d['no']), **({'src': src} if src else {}), **({'term': d['term'], 'after': int(d.get('after') or 20)} if d.get('term') else {}), 'title': d['title'], 'pic': d['pic'], 'can': d['can'], 'who': d['who'], 'steps': steps, 'more': d['more'], 'wx': {key(lang, k): z for k, z in d['xword'].items()}, 'word': {**{k: v for k, v in words.items() if v}, **own}})
    return out


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    cmd, args = sys.argv[1], sys.argv[2:]
    langs = [x for x in args if x in ('ja', 'en')] or ['ja', 'en']
    nos = [int(x) for x in args if x.isdigit()]
    for lang in langs:
        try:
            rs, kd, taught = lint(lang)
        except Bad as e:
            print('✗', lang, e)
            continue
        if cmd == 'lint':
            for d, err, warn in rs:
                if nos and int(d['no']) not in nos:
                    continue
                n = {k: sum(s['k'] == k for s in d['steps']) for k in ('block', 'join', 'swap', 'recall', 'listen', 'quiz', 'talk')}
                print('%s %s/%s 第 %s 課 %s　新塊 %d、拼 %d、換 %d、自己講 %d、聽 %d、步 %d、多練 %d 段' % ('✗' if err else '✓', lang, os.path.basename(d['path']), d.get('no'), d.get('title'), n['block'], n['join'], n['swap'], n['recall'], n['listen'], len(d['steps']), len(d['more'])))
                for e in err:
                    print('    ✗ ' + e)
                for w in warn:
                    print('    ⚠ ' + w)
                if d.get('odd') and 'odd' in args:
                    print('    · 場合裡沒出現過的詞：' + '、'.join(dict.fromkeys(C.plain(w) for w in d['odd'])))
            print('%s：%d 課、教過 %d 塊' % (lang, len(rs), len(taught)))
            if lang == 'ja':
                print('  還沒教到的平假名：' + ''.join(c for c in HIRA if c not in kd))
        elif cmd == 'src':
            got = source(lang)
            full = {t: i for t, i in got.items() if len(toks(lang, t) if lang == 'en' else t) > (1 if lang == 'en' else 4)}
            print('%s：他要講的 %d 句，母語者例句庫有一模一樣的 %d 句' % (lang, len(full), sum(bool(i) for i in full.values())))
            print('  沒有的：' + '｜'.join(t for t, i in full.items() if not i))
        elif cmd == 'show':
            for d, _, _ in rs:
                if int(d['no']) in nos:
                    print('== 第 %s 課 %s｜%s' % (d['no'], d['title'], d['can']))
                    for i, s in enumerate(d['steps'] + d['more'], 1):
                        t = lambda x: (C.plain(x['t']) + '（' + C.romaji(x['t']) + '）' if lang == 'ja' else x['t'])
                        if s['k'] == 'talk':
                            print('%2d %s：%s' % (i, '多練的情境「%s」（%s）' % (s['title'], s['who']) if s.get('title') else '對話', s['open']))
                            for x in s['lines']:
                                if x['who'] == 'act':
                                    print('     （%s）' % x['zh'])
                                    continue
                                print('     %s %s ＝ %s%s' % ('對方' if x['who'] == 'npc' else '你　', t(x), x['zh'], '　［' + x['cue'] + '］' if x.get('cue') else ''))
                        elif s['k'] == 'grid':
                            print('%2d 一組 %s：%s' % (i, s['title'], '、'.join(t(x) + '＝' + x['zh'] for x in s['items'])))
                        elif s['k'] == 'kana':
                            print('%2d 認字 %s → %s' % (i, s['word'], ' '.join(s.get('new', []))))
                        elif s['k'] == 'tip':
                            print('%2d 說明【%s】%s %s' % (i, s['title'], s['text'], t(s) + '＝' + s['zh'] if s['t'] else ''))
                        elif s['k'] in ('versus', 'pick'):
                            print('%2d %s %s\n     ○ %s ＝ %s%s' % (i, {'versus': '對比', 'pick': '選一句'}[s['k']], s['cue'], t(s), s['zh'], ''.join('\n     ✗ %s … %s' % (t(x), x['zh']) for x in s['bad'])))
                        elif s['k'] != 'ok':
                            print('%2d %s %s ＝ %s　%s' % (i, {'block': '新塊', 'join': '拼起來', 'swap': '換一塊', 'recall': '自己講', 'listen': '對方說', 'quiz': '聽聽看'}[s['k']], t(s), s['zh'], s.get('note') or s.get('cue') or ''))


if __name__ == '__main__':
    if sys.prefix == sys.base_prefix:
        sys.exit(subprocess.run([C.VENV, os.path.abspath(__file__)] + sys.argv[1:]).returncode)
    main()
