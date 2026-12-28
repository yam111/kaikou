# 聽短劇：把一集的每一句混成一整段（audio/<語言>/<代號>.mp3）：人跟人照平常講話的間隔接、有背景聲、有電話鈴和關門聲。
# 人聲是 tools/tts.py 做的；嗶嗶聲、電話鈴、雨聲這些是這支程式算出來的，敲打、開門、床嘎吱是 Kenney 的音效（CC0，tools/sfx/）。
#   python tools/mix.py            缺的混好（tools/tts.py 做完單句會自己跑）
#   python tools/mix.py try 資料夾   每一種音效、背景各存一個檔，聽聽看用
# 每一句從第幾秒到第幾秒記在 tools/mix.json，下一次打包（course.py build）才放進資料。
import hashlib, json, os, subprocess, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR, VER = 24000, 1
TL = os.path.join(ROOT, 'tools', 'mix.json')
LOUD = -21.0                                                              # 講話多大聲（有聲音的地方，dB），跟單句的檔一樣大，換著聽不會忽大忽小


# ---------- 小工具 ----------
def secs(t):
    return np.zeros(int(SR * t), np.float32)


def T(t):
    return np.arange(int(SR * t)) / SR


def rng(seed):
    return np.random.default_rng(seed)


def db(x):
    return 10 ** (x / 20)


def shape(x, f, g):
    """照頻率調大小：f 頻率、g 那個頻率幾 dB，中間照對數接起來"""
    n = len(x)
    X = np.fft.rfft(x, n)
    hz = np.maximum(np.fft.rfftfreq(n, 1 / SR), 1)
    return np.fft.irfft(X * db(np.interp(np.log(hz), np.log(np.maximum(f, 1)), g)), n).astype(np.float32)


def band(x, lo, hi):
    """只留 lo～hi 這一段"""
    return shape(x, [lo / 4, lo, hi, min(hi * 2.5, SR / 2)], [-60, 0, 0, -60])


def rms(x):
    return float(np.sqrt(np.mean(x * x) + 1e-12))


def level(x, d):
    """整段調到幾 dB"""
    return x * (db(d) / rms(x))


def fade(x, a=.005, b=.02):
    x = x.copy()
    n, m = min(len(x), int(SR * a)), min(len(x), int(SR * b))
    if n:
        x[:n] *= np.linspace(0, 1, n)
    if m:
        x[-m:] *= np.linspace(1, 0, m)
    return x


def put(y, x, t, g=1.0):
    """把 x 疊到 y 的第 t 秒；y 不夠長就加長"""
    i = int(SR * t)
    if i + len(x) > len(y):
        y = np.concatenate([y, np.zeros(i + len(x) - len(y), np.float32)])
    y[i:i + len(x)] += x * g
    return y


def room(x, t60, wet, seed=1):
    """房間的回音：t60 幾秒散掉、wet 回音多大（dB）"""
    if not t60:
        return x
    n = int(SR * t60 * 1.1)
    ir = rng(seed).standard_normal(n).astype(np.float32) * 10 ** (-3 * np.arange(n) / SR / t60)
    ir = shape(ir, [100, 300, 3500, 8000], [-20, 0, 0, -18])
    ir[:int(SR * .008)] = 0
    ir /= np.sqrt((ir ** 2).sum())
    m = len(x) + n
    y = np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m).astype(np.float32) * db(wet)
    y[:len(x)] += x
    return y


HAVE = {}


def load(p):
    """讀一個聲音檔成單聲道"""
    if p not in HAVE:
        r = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True)
        if r.returncode or not r.stdout:
            raise SystemExit('讀不到聲音 %s：%s' % (p, r.stderr.decode('utf-8', 'replace')[-300:]))
        HAVE[p] = np.frombuffer(r.stdout, np.float32)
    return HAVE[p]


def kit(name):
    return load(os.path.join(ROOT, 'tools', 'sfx', name + '.ogg'))


def frames(x):
    n = SR // 50
    k = len(x) // n
    return np.sqrt((x[:k * n].reshape(k, n) ** 2).mean(1) + 1e-12)


def voice(p):
    """一句：剪掉前後沒聲音的，調到一樣大聲"""
    x = load(p)
    e = frames(x)
    on = np.where(e > e.max() * .02)[0]
    n = SR // 50
    x = x[max(0, on[0] * n - int(.03 * SR)):min(len(x), (on[-1] + 1) * n + int(.09 * SR))]
    e = frames(x)
    return fade(x * (db(LOUD) / float(np.sqrt((e[e > e.max() * .1] ** 2).mean()))), .004, .05)


# ---------- 講話的樣子 ----------
def phone(x):
    """電話那一頭的人"""
    y = band(x, 380, 3300)
    y = np.tanh(y * 5) / 5
    return level(y, 20 * np.log10(rms(x)) - 1).astype(np.float32)


def speaker(x):
    """車站廣播、舞台上的麥克風：擴音器的聲音＋回音"""
    y = level(shape(x, [120, 300, 3800, 7000], [-24, 0, 0, -20]), 20 * np.log10(rms(x)))
    z = np.concatenate([y, secs(.7)])
    for t, g in ((.17, -13), (.33, -19), (.5, -25)):
        z = put(z, y, t, db(g))
    return room(z, .9, -15, 5)[:len(z)]


# ---------- 音效：每一個回傳（聲音, 放到第幾秒可以接下一句） ----------
def tone(hz, t, parts=((1, 1),), a=.004, b=.02):
    return fade(sum(g * np.sin(2 * np.pi * hz * k * T(t)) for k, g in parts).astype(np.float32), a, b)


def beep2(box):
    y = secs(.62)
    for t in (0, .17):
        y = put(y, tone(2050, .09, ((1, 1), (3, .3))), t)
    return level(shape(y, [500, 1500, 2600, 6000], [-20, 0, -8, -40]) if box else y, -27)      # 在箱子裡，悶悶的


def trill(t, hz=(1180, 1480), am=21):
    """辦公室電話：プルルル"""
    x = T(t)
    y = sum(np.sin(2 * np.pi * h * x) for h in hz) * (.55 + .45 * np.sign(np.sin(2 * np.pi * am * x)))
    return fade(shape(y.astype(np.float32), [300, 900, 4000, 9000], [-20, 0, -8, -30]), .01, .12)


def click(seed=3, d=-24):
    x = kit('metalClick')
    return level(fade(x[:int(SR * .16)], .001, .05), d)


def hiss(t, a, b, seed):
    """噗咻：車門"""
    e = np.interp(T(t), [0, .04, a, b, t], [0, 1, .7, .12, 0])
    return (band(rng(seed).standard_normal(int(SR * t)), 1800, 8000) * e).astype(np.float32)


def bell_note(hz, t):
    x = T(t)
    return (sum(g * np.sin(2 * np.pi * hz * k * x) * np.exp(-x * d) for k, g, d in ((1, 1, 2.6), (2, .35, 4), (3.01, .18, 6), (4.2, .08, 9)))).astype(np.float32)


def meow():
    """貓叫：嘴巴張開再合起來，音調先上去再下來"""
    t = .72
    x = T(t)
    f0 = np.interp(x, [0, .12, .3, t], [470, 690, 640, 390])
    ph = np.cumsum(f0) / SR
    src = sum(np.sin(2 * np.pi * k * ph) / k ** .8 for k in range(1, 15))
    y = np.zeros(len(x))
    n = SR // 100
    f1, f2 = np.interp(x, [0, .1, .34, t], [430, 950, 1250, 560]), np.interp(x, [0, .1, .34, t], [2300, 2000, 1750, 1000])
    win = np.hanning(n * 2)
    for i in range(0, len(x) - 2 * n, n):                                    # 一小段一小段換共鳴
        s = src[i:i + 2 * n] * win
        S, hz = np.fft.rfft(s, 1024), np.fft.rfftfreq(1024, 1 / SR)
        g = sum(a / (1 + ((hz - c) / w) ** 2) for c, w, a in ((f1[i], 170, 1), (f2[i], 260, .5), (3600, 500, .12)))
        y[i:i + 2 * n] += np.fft.irfft(S * g, 1024)[:2 * n]
    return level(fade((y * np.interp(x, [0, .07, .4, t], [0, 1, .8, 0])).astype(np.float32), .02, .1), -25)


def sfx(k, lang):
    if k == 'alarm':
        return beep2(True), .7
    if k == 'alarm2':
        return put(put(secs(.1), beep2(True), 0), beep2(True), .95), 1.75
    if k == 'rustle':
        y = secs(.1)
        for i, (n, t) in enumerate((('cloth1', 0), ('bookFlip1', .28), ('cloth3', .62), ('cloth2', .95), ('bookFlip2', 1.15))):
            y = put(y, kit(n), t, (1, .8, .9, 1, .7)[i])
        return level(y, -29), 1.35
    if k == 'door':
        return put(level(kit('doorOpen_1'), -29), level(kit('doorClose_1'), -25), .85), 1.6
    if k == 'ring':
        if lang == 'en':                                                   # 手機放在桌上響
            y = put(put(secs(.1), trill(.75, (960, 1210), 16), 0), trill(.75, (960, 1210), 16), 1.05)
            return level(y, -28), 2.0
        return put(put(level(trill(1.0), -27), level(trill(.8), -27), 1.5), click(), 2.45), 2.75
    if k == 'hangup':
        y = put(secs(.1), click(4), 0)
        for t in (.35, 1.05):
            y = put(y, level(tone(400, .42, ((1, 1), (2, .2))), -31), t)
        return y, 1.75
    if k == 'busy':
        y = secs(.1)
        for i in range(3):
            y = put(y, level(tone(480, .26) + tone(620, .26), -28), i * .5)
        return y, 1.75
    if k == 'train':
        y = put(secs(.1), level(hiss(1.0, .3, .7, 11), -27), 0)
        y = put(y, level(kit('doorClose_4'), -27), .75)
        n = int(SR * 3.4)
        r = shape(rng(12).standard_normal(n).astype(np.float32), [30, 90, 400, 2500], [-10, 0, -12, -40]) * np.interp(np.arange(n) / SR, [0, .8, 2, 3.4], [0, 1, .7, 0])
        y = put(y, level(r, -31), 1.2)
        for i, t in enumerate((1.7, 1.9, 2.55, 2.73, 3.25, 3.41, 3.85, 3.99)):      # 喀噠、喀噠，越來越快、越來越遠
            y = put(y, level(shape(kit('impactMetal_heavy_000'), [60, 200, 900, 3000], [0, 0, -14, -40]), -29 - i * 1.3), t)
        return y, 3.1
    if k == 'close':
        return put(level(hiss(.9, .25, .6, 13), -27), level(kit('doorClose_4'), -26), .7), 1.35
    if k == 'bell':                                                       # 發車鈴
        x = T(1.9)
        y = sum(g * np.sin(2 * np.pi * h * x) for h, g in ((1320, 1), (2110, .6), (2790, .35), (3600, .2))) * (.6 + .4 * np.sin(2 * np.pi * 24 * x) ** 2)
        return room(level(fade(y.astype(np.float32), .01, .15), -29), .8, -14, 3), 2.15
    if k == 'cell':
        y = secs(.1)
        for r in range(2):
            for i, h in enumerate((1319, 1047, 1568, 1319, 2093)):
                y = put(y, bell_note(h, .4), r * .95 + i * .12, .8)
        return level(y, -28), 1.9
    if k == 'chime':
        y = secs(.1)
        for i, h in enumerate((523, 659, 784, 1047)):
            y = put(y, bell_note(h, 1.8), i * .52)
        return speaker(level(y, -29)), 2.9
    if k == 'crash':
        g, y = rng(21), secs(.1)
        for i in range(26):                                                # 棋子撒一地
            y = put(y, kit(('impactWood_light_000', 'impactWood_light_002', 'impactWood_medium_001')[i % 3]), .05 + abs(g.normal(0, .33)), db(-6 - 9 * g.random()))
        y = put(y, kit('impactPlate_heavy_000'), 0, 1.1)
        y = put(y, kit('impactGlass_heavy_001'), .09, .7)
        return level(y, -25), 1.9
    if k == 'clang':
        y = put(put(secs(.1), kit('metalPot1'), 0, 1.2), kit('impactPlate_heavy_002'), .01, .8)
        return level(room(y, .35, -14), -23), 1.15
    if k == 'thump':
        y = put(put(secs(.1), shape(kit('impactSoft_heavy_000'), [40, 160, 700, 3000], [6, 4, -4, -20]), 0, 1.4), kit('impactSoft_heavy_002'), .16, .8)
        return level(room(y, .5, -13), -23), 1.5
    if k == 'creak':
        return level(put(put(secs(.1), kit('creak2'), 0), kit('creak1'), .5, .7), -25), 1.35
    if k == 'meow':
        return put(level(meow(), -25), secs(.1), 0), 1.05
    if k == 'hush':
        return level(fade(kit('metalLatch')[:int(SR * .04)], .001, .02), -44), 1.7      # 安靜到只聽得到時鐘
    raise SystemExit('沒有這個音效：%s' % k)


# ---------- 背景 ----------
def pink(n, seed):
    return shape(rng(seed).standard_normal(n).astype(np.float32), [20, 200, 2000, 12000], [0, -10, -20, -28])


def babble(t, lang, seed, hush=1400):
    """很多人在講話：拿別的句子疊起來，聽不出在講什麼"""
    d, g = os.path.join(ROOT, 'audio', lang), rng(seed)
    V = json.load(open(os.path.join(ROOT, 'tools', 'voice_list.json'), encoding='utf-8'))
    ls = sorted(h for h, x in V.items() if x['lang'] == lang and x['v'] != 'mix' and len(x['text']) > 25)
    y = secs(t + 6)
    for _ in range(9):
        at = -g.random() * 3
        while at < t:
            p = os.path.join(d, ls[g.integers(len(ls))] + '.mp3')
            if not os.path.exists(p):
                continue
            x = voice(p)[::-1]                                             # 倒著放：是人聲，可是不會聽到字
            if at > 0:
                y = put(y, x, at, db(-6 * g.random()))
            at += len(x) / SR * (.8 + .5 * g.random())
    HAVE.clear()
    return room(shape(y, [120, 300, hush, 4500], [-14, 0, 0, -34]), .6, -4, 7)[:int(SR * t)]


def ground(k, t, lang):
    """t 秒的背景聲"""
    n, g = int(SR * t), rng(sum(map(ord, k)))
    x = np.arange(n) / SR
    air = level(shape(pink(n, 2), [40, 120, 900, 5000], [-6, 0, -8, -40]), -58)
    if k in ('room', 'office', 'store', 'home', 'stairs'):
        y = air
        if k in ('room', 'office'):                                        # 牆上的時鐘
            for i, s in enumerate(np.arange(.4, t, 1.0)):
                y = put(y, level(fade(kit('metalLatch')[:int(SR * .03)], .001, .02), -53 - (i % 2) * 2), s)[:n]
        if k == 'home':                                                    # 冰箱
            y = y + level(sum(np.sin(2 * np.pi * h * x) / (i + 1) for i, h in enumerate((60, 120, 180, 300))).astype(np.float32), -56)
        if k == 'stairs':
            y = room(y, .8, 0)[:n]
        return y
    if k == 'night':                                                       # 蟲叫
        c = np.sin(2 * np.pi * 4300 * x) * np.clip(np.sin(2 * np.pi * 27 * x), 0, 1) * (np.sin(2 * np.pi * .9 * x) > .1)
        return air + level(c.astype(np.float32), -57)
    if k == 'rain':
        y = level(shape(g.standard_normal(n).astype(np.float32), [200, 900, 5000, 11000], [-14, 0, -4, -16]), -47)
        for s in np.arange(0, t, .11):                                     # 滴滴答答
            h = 700 + 1500 * g.random()
            y = put(y, tone(h, .02, a=.001, b=.015), min(s + g.random() * .1, t - .05), db(-50 - 10 * g.random()))[:n]
        return y
    if k == 'karaoke':                                                     # 隔壁包廂的音樂，悶悶的
        y, bpm = secs(t), 118
        for i, s in enumerate(np.arange(0, t, 60 / bpm)):
            kick = np.sin(2 * np.pi * np.cumsum(np.interp(T(.22), [0, .06, .22], [130, 58, 46])) / SR) * np.exp(-T(.22) * 14)
            y = put(y, kick.astype(np.float32), s)[:n]
            root = (110, 87.3, 130.8, 98)[i // 8 % 4]
            if i % 2:
                y = put(y, tone(root * (2, 3, 4)[i % 3], .3, ((1, .22), (2, .1)), .01, .2), s)[:n]
        return level(shape(y, [30, 60, 260, 900], [-6, 0, -4, -34]), -40)
    if k == 'platform':
        y = level(shape(pink(n, 4), [30, 90, 500, 4000], [0, 0, -8, -30]) * (1 + .4 * np.sin(2 * np.pi * .13 * x)).astype(np.float32), -50)
        for s in np.arange(2.2, t, 5.3):                                   # 小鳥
            for j in range(3):
                u = T(.07)
                y = put(y, fade((np.sin(2 * np.pi * np.cumsum(np.interp(u, [0, .07], [3900 - 250 * j, 3100])) / SR)).astype(np.float32), .01, .03), s + j * .13, db(-49))[:n]
        return y
    if k in ('street', 'road'):
        y = level(shape(pink(n, 5), [30, 80, 700, 4000], [-4, 0, -6, -30]), -49)
        for i, s in enumerate(np.arange(.6, t, 3.7 if k == 'road' else 5.1)):      # 一台車開過去
            w = np.exp(-((x - s - 1) / (.55 + .2 * (i % 2))) ** 2)
            y = y + level(shape(pink(n, 30 + i), [40, 150, 1200, 5000], [-6, 0, 0, -24]), -33) * w.astype(np.float32) * db(-10 - 3 * (i % 3))
        return y
    if k == 'bus':
        m = sum(np.sin(2 * np.pi * h * x + .6 * np.sin(2 * np.pi * 7 * x)) * a for h, a in ((52, 1), (78, .7), (104, .6), (156, .4), (260, .15)))
        return level(m.astype(np.float32), -44) + level(shape(pink(n, 6), [40, 150, 900, 5000], [0, 0, -10, -34]), -50)
    if k in ('cafe', 'airport'):
        y = air + level(babble(t, lang, 8 if k == 'cafe' else 9), -43 if k == 'cafe' else -45)
        for s in np.arange(1.7, t, 4.3):                                   # 杯盤聲
            if k == 'cafe':
                y = put(y, level(kit('impactGlass_light_001'), -46 - 6 * g.random()), min(s + g.random() * 2, t - .5))[:n]
        return y
    if k == 'studio':                                                      # 考試的聽力：什麼背景聲都沒有
        return secs(t)
    raise SystemExit('沒有這種背景：%s' % k)


ROOM = {'room': (.28, -21), 'office': (.28, -21), 'home': (.28, -21), 'store': (.5, -19), 'karaoke': (.4, -17), 'platform': (.7, -21), 'cafe': (.4, -20), 'airport': (1.1, -17),
        'stairs': (.9, -14), 'bus': (.18, -19), 'night': (.25, -22), 'rain': (.28, -21), 'street': (0, 0), 'road': (0, 0), 'studio': (0, 0)}


# ---------- 一集 ----------
def gap(a, b):
    """這兩句中間停多久：a 前一句、b 後一句（外語）。同一個人自己接著講，跟別人馬上回，不一樣"""
    if not a:
        return .25
    t = .34 if a['who'] == b['who'] else .24
    if a['t'].rstrip('。.」』"”').endswith('…') or a['t'].endswith('...'):
        t += .3                                                            # 話講到一半
    if b['t'].lstrip('「"“')[:1] == '…' or b['t'].startswith('...'):
        t += .42                                                           # 愣一下才講
    if a['t'].rstrip('」』"”')[-1:] in '！!' and b['t'].rstrip('」』"”')[-1:] in '！!？?':
        t -= .1                                                            # 你一句我一句
    return t


def ask(lang, d, pages, voices):
    """一集要怎麼混：存進 voices（跟單句的聲音放在一起），回傳 {'a': 代號, 'tl': 時間表}。還沒混過的沒有時間表"""
    parts, bg, last = [], d['bg'], None
    far = {k: set(re_split(d.get(k, ''))) for k in ('phone', 'pa')}
    for i, p in enumerate(pages):
        if p.get('bg'):
            bg = p['bg']
        for j, x in enumerate(p['x']):
            at = [i, j]
            if x.get('who'):
                fx = next((k for k, s in far.items() if x['who'] in s or '%d-%d' % (i + 1, j + 1) in s), '')
                parts.append(['v', at, x['a'], round(gap(last, x) + (.3 if j == 0 and last else 0), 2), fx, bg])
                last = x
            elif x.get('fx', '')[:1] in ('', '='):
                bg = x.get('fx', '')[1:] or bg
                parts.append(['c', at, bg])                                # 字幕（一個小時後）：背景淡掉、停一下、換場
                last = None
            else:
                parts.append(['s', at, x['fx'], bg])
                last = None
    spec = [VER, lang, parts]
    h = hashlib.sha1(json.dumps(spec, ensure_ascii=False).encode()).hexdigest()[:10]
    voices[h] = {'lang': lang, 'v': 'mix', 'text': '', 'parts': parts}
    tl = times().get(h)
    return {'a': h, **({'tl': tl} if tl else {})}


def line(lang, parts, voices):
    """照單子把一串聲音接成一個檔（日檢的聽力、整篇文章念一遍）：→ {'a': 代號, 'tl': 時間表}"""
    h = hashlib.sha1(json.dumps([VER, lang, 'line', parts], ensure_ascii=False).encode()).hexdigest()[:10]
    voices[h] = {'lang': lang, 'v': 'mix', 'text': '', 'parts': parts}
    tl = times().get(h)
    return {'a': h, **({'tl': tl} if tl else {})}


def both(lang, hs, voices):
    """兩個人同時講一句"""
    h = hashlib.sha1(json.dumps([VER, lang, 'both', hs]).encode()).hexdigest()[:10]
    voices[h] = {'lang': lang, 'v': 'mix', 'text': '', 'both': hs}
    return h


def re_split(s):
    return [x.strip() for x in s.replace('；', ';').split(';') if x.strip()]


def times():
    return json.load(open(TL, encoding='utf-8')) if os.path.exists(TL) else {}


def render(x):
    """照單子混一集：（聲音, 時間表）"""
    lang = x['lang']
    A = lambda h: os.path.join(ROOT, 'audio', lang, h + '.mp3')
    if x.get('both'):
        a, b = [voice(A(h)) for h in x['both']]
        return put(put(secs(.05), a, .03, .85), b, .09, .85), None
    y, t, tl, scenes = secs(1), .7, [], [[0, x['parts'][0][-1]]]
    for p in x['parts']:
        i, j = p[1]
        if p[0] == 'v':
            _, _, hs, g, fx, bg = p
            v = voice(A(hs[0]))
            t += g
            s = phone(v) if fx == 'phone' else speaker(v) if fx == 'pa' else room(v, *ROOM[bg])
            y = put(y, s, t)
            tl.append([t, t + len(v) / SR, i, j])
            t += len(v) / SR - .06                                         # 剪的時候句尾多留了一點
        elif p[0] == 'c':
            t += .5
            tl.append([t, t + 1.5, i, j])
            scenes.append([t + .75, p[2]])
            t += 1.6
        else:
            s, hold = sfx(p[2], lang)
            t += .28
            s = s if p[2] in ('chime', 'bell', 'ring', 'cell', 'busy', 'hangup') else room(s, *ROOM[p[3]])
            y = put(y, s, t)
            tl.append([t, t + hold - .15, i, j])
            t += hold
        if p[0] != 'c' and p[-1] != scenes[-1][1]:
            scenes.append([max(t - .1, 0), p[-1]])
    end = t + .9
    y = np.concatenate([y, secs(max(0, end - len(y) / SR))])[:int(SR * end)]
    quiet = [(a, b) for a, b, i, j in tl if ['s', [i, j], 'hush'] == next(p for p in x['parts'] if p[1] == [i, j])[:3]]
    for k, (a, name) in enumerate(scenes):                                 # 背景：換場的時候淡出、淡入
        b = scenes[k + 1][0] if k + 1 < len(scenes) else end
        a, b = max(0, a - .1), min(end, b + .1)
        if b - a < .3:
            continue
        s = fade(ground(name, b - a, lang), .5, .45)
        for u, v in quiet:                                                 # 一片安靜：背景也收掉
            q = np.arange(len(s)) / SR + a
            s = s * np.interp(q, [u - .1, u + .15, v, v + .4], [1, .06, .06, 1]).astype(np.float32)
        y[int(SR * a):int(SR * a) + len(s)] += s[:len(y) - int(SR * a)]
    y = np.where(np.abs(y) > .75, np.sign(y) * (.75 + .22 * np.tanh((np.abs(y) - .75) / .22)), y)
    return fade(y.astype(np.float32), .02, .4), [[round(a, 2), round(b, 2), i, j] for a, b, i, j in tl]


def save(y, p, plain=False):
    """plain：只有人聲、都從頭放的（考試的聽力），用跟單句一樣的變動位元率，小三分之一。短劇會跳到中間放，要固定的"""
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-map_metadata', '-1', '-id3v2_version', '0', '-c:a', 'libmp3lame', *(['-q:a', '7', '-compression_level', '0'] if plain else ['-b:a', '64k']), '-f', 'mp3', p + '.tmp'], input=y.astype(np.float32).tobytes(), capture_output=True)
    if r.returncode:
        raise SystemExit(r.stderr.decode('utf-8', 'replace')[-400:])
    os.replace(p + '.tmp', p)


def make(V):
    """缺的混好。V：tools/voice_list.json"""
    tl, new = times(), 0
    ls = sorted((h for h, x in V.items() if x['v'] == 'mix'), key=lambda h: 'parts' in V[h])      # 兩個人同時講的先做
    for h in ls:
        p = os.path.join(ROOT, 'audio', V[h]['lang'], h + '.mp3')
        if os.path.exists(p) and (h in tl or 'both' in V[h]):
            continue
        y, t = render(V[h])
        save(y, p, all(x[-1] == 'studio' for x in V[h].get('parts', [['']])))
        new += 1
        if t:
            tl[h] = t
            print('混好 %s %s　%.0f 秒　%.0f KB' % (V[h]['lang'], h, len(y) / SR, os.path.getsize(p) / 1024), flush=True)
        HAVE.clear()
    tl = {h: t for h, t in tl.items() if h in V}
    open(TL, 'w', encoding='utf-8', newline='\n').write('{\n' + ',\n'.join('"%s": %s' % (h, json.dumps(t)) for h, t in sorted(tl.items())) + '\n}\n')
    if new:
        print('混好 %d 個。要再跑一次 python tools/course.py build，時間表才會放進資料' % new)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if sys.argv[1:2] == ['try']:
        import show
        os.makedirs(sys.argv[2], exist_ok=True)
        for k in sorted(show.SFX):
            for lang in ('ja', 'en') if k == 'ring' else ('ja',):
                save(put(secs(.3), sfx(k, lang)[0], .3), os.path.join(sys.argv[2], 's_%s_%s.mp3' % (k, lang)))
        for k in sorted(show.BG):
            save(ground(k, 8, 'en'), os.path.join(sys.argv[2], 'b_%s.mp3' % k))
    else:
        make(json.load(open(os.path.join(ROOT, 'tools', 'voice_list.json'), encoding='utf-8')))
