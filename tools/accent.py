# 單獨念的日文字，高低音對不對：量聲音檔的音高線，跟字典（UniDic）的高低音比。合成聲音把常用字單獨念歪不少（犬、猫、耳、秋…），
# 換個寫法（いぬ、ねこ。）多半就對。整句的查不出來，這裡只看一個字一個字念的。要用 venv 的 python 跑（有 fugashi、numpy）。
#   python tools/accent.py                 聽起來比較像別種高低音的，一行一個（人看過沒問題的寫進 tools/accent.json 的 ok）
#   python tools/accent.py gate            只印還要看幾個
#   python tools/accent.py try 犬 いぬ=0 …  各種寫法重念一次，照高低音像不像排（=0 平、=1 第一個音後面降…；不寫就查字典）
# 改法：tools/tts_fix.json 寫「原字 → 換成的寫法」；怎麼寫都念不對的（飴 永遠念成 雨），寫進 tools/tts_cut.json，從別的詞裡剪出來。
import collections, hashlib, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import course as C

W = 'C:/tmp/kaikou/tts/'
OKF = os.path.join(ROOT, 'tools', 'accent.json')                                # {"dic": {"字|念法": [高低音]}, "ok": {"字|念法": "為什麼沒問題"}}：字典查不到、查錯的自己寫
SMALL = 'ゃゅょぁぃぅぇぉ'


def wav(p, sr=16000):
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '1', '-ar', str(sr), '-'], capture_output=True, creationflags=0x08000000).stdout
    return np.frombuffer(b, np.float32)


def track(p):
    """每 10 毫秒一格：(音高，半音；音量；有多像有聲音高的聲音 0～1)。自相關，除掉窗的影響"""
    y, n, h = wav(p), 1024, 160
    if len(y) < 2000:
        return None
    y = np.pad(y, n // 2)
    F = np.stack([y[i:i + n] for i in range(0, len(y) - n + 1, h)]) * np.hanning(n)
    ac = lambda x: np.fft.irfft(np.abs(np.fft.rfft(x, 2 * n)) ** 2)[..., :n]
    r, w = ac(F), ac(np.hanning(n))
    r = r / np.maximum(r[:, :1], 1e-9) / np.maximum(w / w[0], 1e-3)
    lo, hi = 16000 // 420, 16000 // 75
    s = r[:, lo:hi]
    k = s.argmax(1)
    for i in range(len(s)):                                                    # 週期加倍的錯：夠高的峰裡取最短的
        c = np.where((s[i, 1:-1] > .88 * s[i].max()) & (s[i, 1:-1] >= s[i, :-2]) & (s[i, 1:-1] >= s[i, 2:]))[0]
        if len(c):
            k[i] = c[0] + 1
    return [[round(float(v), 2) for v in 12 * np.log2(16000 / (k + lo) / 100)], [round(float(v), 5) for v in np.sqrt((F ** 2).mean(1))], [round(float(v), 2) for v in s[np.arange(len(s)), k]]]


def line(p, n=24):
    """一條音高線縮成 24 點、中間值當 0；量不到回 None"""
    if not p:
        return None
    f, e, q = map(np.array, p)
    on = np.where(e > .05 * e.max())[0]
    f, q = f[on[0]:on[-1] + 1], q[on[0]:on[-1] + 1]
    g = np.where(q > .6, f, np.nan)
    for i in np.where(q > .6)[0]:                                              # 跳八度的拿掉
        if abs(g[i] - np.nanmedian(g[max(0, i - 6):i + 7])) > 9:
            g[i] = np.nan
    ix = np.where(~np.isnan(g))[0]
    if len(ix) < 4:
        return None
    x = np.convolve(np.pad(np.interp(np.arange(len(g)), ix, g[ix]), 2, 'edge'), np.ones(5) / 5, 'valid')
    y = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x)
    return y - np.median(y)


def look(p):
    f, e, q = map(np.array, p)
    on = np.where(e > .05 * e.max())[0]
    k = slice(on[0], on[-1] + 1)
    return ' '.join('%d' % round(a) if c > .6 else '(%d)' % round(a) if c > .4 else '--' for a, c in zip(f[k][::4], q[k][::4]))


def mora(k):
    out = []
    for c in C.hira(k):
        if c in SMALL and out:
            out[-1] += c
        else:
            out.append(c)
    return len(out)


HAND = json.load(open(OKF, encoding='utf-8')) if os.path.exists(OKF) else {'dic': {}, 'ok': {}}
_t = None
flat = lambda r: re.sub(r"[^a-zāīūēō]", '', r.lower())


def dic(word, r):
    """字典的高低音：([第幾個音後面降…], 幾個音)。最後一個音後面才降的，單獨念跟平的一樣，算 0"""
    global _t
    if _t is None:
        import fugashi
        _t = fugashi.Tagger()
    if word + '|' + flat(r) in HAND['dic']:
        a, n = HAND['dic'][word + '|' + flat(r)]
        return {0 if x == n else x for x in a}, n
    tk = _t(word)
    if len(tk) != 1:
        return None
    k, a = tk[0].feature.kana, tk[0].feature.aType
    if not k or k == '*' or not a or a == '*' or flat(C.romaji(C.hira(k))) != flat(r):
        return None
    n = mora(k)
    return {0 if int(x) == n else int(x) for x in a.split(',')}, n


def made(n, t):
    """這麼長的字太少、算不出平均線的，照一般的樣子畫一條"""
    if t == 0:
        ps = [(0, -5), (.7, -5), (1.5, 0), (2, 1), (n, -1)]
    elif t == 1:
        ps = [(0, 0), (1, 3), (1.5, 2.5), (2.3, -4), (n, -8)]
    else:
        ps = [(0, -5), (.7, -5), (1.5, 0), (t, 2), (t + .5, .5), (t + 1.2, -5), (max(n, t + 1.3), -8)]
    y = np.interp(np.linspace(0, n, 24), *zip(*ps))
    return y - np.median(y)


def clips():
    """整個 App 單獨念的字：[(代號, 字, 念法, 聲音, 高低音, 幾個音, 線, 原始)]"""
    V = {h: x for h, x in json.load(open(os.path.join(ROOT, 'tools', 'voice_list.json'), encoding='utf-8')).items() if x['lang'] == 'ja' and x['v'] != 'mix'}
    f = W + 'pitch_ja.json'
    T = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}
    one = {}
    for h, x in V.items():
        w = re.sub(r'[。、！「」]', '', C.plain(x['src']))
        if len(w) <= 9 and '？' not in w:
            d = dic(w, x['r'])
            if d:
                one[h] = (w, x['r'], x['v'][6:-6], d[0], d[1], x['text'])
    path = lambda h: os.path.join(ROOT, 'audio', 'ja', h + '.mp3')
    key = lambda h: h + ':%d' % os.path.getsize(path(h))                        # 檔案換過就重量
    todo = [h for h in one if os.path.exists(path(h)) and key(h) not in T]
    with ThreadPoolExecutor(6) as ex:
        for h, p in zip(todo, ex.map(lambda h: track(path(h)), todo)):
            T[key(h)] = p
    if todo:
        json.dump(T, open(f, 'w', encoding='utf-8'))
    out = []
    for h, (w, r, v, a, n, tx) in one.items():
        p = T.get(key(h)) if os.path.exists(path(h)) else None
        l = line(p)
        if l is not None:
            out.append((h, w, r, v, a, n, l, p, tx))
    return out


def middles(rows):
    """每種（聲音、幾個音、高低音）的平均線，離群的不算"""
    g = collections.defaultdict(list)
    for h, w, r, v, a, n, l, p, tx in rows:
        if len(a) == 1:
            g[(v, n, min(a))].append(l)
    m = {}
    for k, ls in g.items():
        if len(ls) >= 8:
            L = np.array(ls)
            c = np.median(L, 0)
            for _ in range(3):
                d = np.abs(L - c).mean(1)
                c = L[d <= np.quantile(d, .7)].mean(0)
            m[k] = c
    return m


def far(m, v, n, l):
    """跟每種高低音差多少"""
    return {t: float(np.abs(l - m.get((v, n, t), made(n, t))).mean()) for t in range(n)}


def bad(rows, m):
    out, seen = [], set()
    for h, w, r, v, a, n, l, p, tx in rows:
        if n < 2 or w + '|' + flat(r) in HAND['ok'] or (tx, v) in seen:
            continue
        seen.add((tx, v))
        d = far(m, v, n, l)
        b, mine = min(d, key=d.get), min(d[t] for t in a if t in d)
        if b not in a and mine - d[b] > .25:
            out.append((mine - d[b], w, r, v, sorted(a), b, tx, look(p), h))
    return sorted(out, reverse=True)


def attempt(args):
    m = middles(clips())
    kata = lambda s: ''.join(chr(ord(c) + 0x60) if 'ぁ' <= c <= 'ゖ' else c for c in s)
    os.makedirs(W + 'alt', exist_ok=True)
    at = lambda v, t: W + 'alt/' + hashlib.sha1((v + '|' + t).encode()).hexdigest()[:14] + '.mp3'
    word, want = args[0], None
    fs = []
    for a in args:
        a, _, t = a.partition('=')
        want = {int(t)} if t else want
        k = C.reading(a)
        fs += [a, k, kata(k)]
    fs = [f + e for f in dict.fromkeys(fs) for e in ('', '。', '、', '！')]
    n = mora(C.reading(args[-1].partition('=')[0]))
    if want is None:
        want = dic(word, C.romaji(C.reading(word)))[0]
    want = {0 if t == n else t for t in want}
    for v in ('Nanami', 'Keita'):
        todo = [(at(v, f), {'v': 'ja-JP-%sNeural' % v, 'rate': 0, 'pitch': 0, 'text': f}) for f in fs if not os.path.exists(at(v, f))]
        if todo:                                                               # 做聲音要系統的 python
            json.dump(todo, open(W + 'try.json', 'w', encoding='utf-8'), ensure_ascii=False)
            subprocess.run(['python', os.path.join(ROOT, 'tools', 'tts.py'), W + 'try.json'], check=True, stdout=subprocess.DEVNULL)
        rs = []
        for f in fs:
            p = track(at(v, f))
            l = line(p)
            if l is not None:
                d = far(m, v, n, l)
                rs.append((min([x for t, x in d.items() if t not in want] or [9]) - min(d[t] for t in want), f, look(p)))
        print('== %s %s 要 %s' % (word, v, sorted(want)))
        for x in sorted(rs, reverse=True):
            print('   %+.1f 「%s」 %s' % x)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if sys.argv[1:2] == ['try']:
        attempt(sys.argv[2:])
    else:
        rows = clips()
        b = bad(rows, middles(rows))
        if sys.argv[1:2] != ['gate']:
            for x in b:
                print('%.1f %s（%s）%s 字典 %s 像 %d ｜念「%s」｜ %s' % x[:8])
        print('單獨念的字：量了 %d 個聲音，高低音要看的 %d 個' % (len(rows), len(b)))
