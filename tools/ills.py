# 插圖：原圖（簽字筆畫風）→ App 用的 img/*.webp 和 js/ills.js。
#   python tools/ills.py            有變的才重做
#   python tools/ills.py ramen …    只重做這幾張
# 哪一句配哪張圖寫在 content/ILL.txt。原圖怎麼畫出來的：tools/ills/draw.py（清單 list.json、畫風 style.json）。
# 原圖在這個專案隔壁的 kaikou-art/raw（或環境變數 KK_ART），太大不進 git。
# 每一點只會是固定的幾個顏色之一（墨、紙、紅、黃、藍、綠），所以整套顏色一致；沿著外形剪下來，貼在深色底上。
import hashlib, json, math, os, random, re, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import story
import show
import exam
import gept
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy import ndimage as nd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.environ.get('KK_ART') or os.path.join(os.path.dirname(ROOT), 'kaikou-art', 'raw')
KEEP = os.path.join(ROOT, 'tools', 'ills', 'made.json')                   # 名稱 → [原圖指紋, 檔名, 寬, 高, 幾格]
VER = 4                                                                   # 改了處理方式就加一，全部重做
K = 2                                                                     # 先放大再上色、縮回來，線的邊緣才順
SRC = {'ink': (28, 26, 24), 'paper': (255, 246, 226), 'red': (214, 88, 62), 'must': (226, 174, 62), 'blue': (110, 146, 170), 'green': (134, 154, 82)}
OUT = {'ink': (32, 29, 27), 'paper': (243, 233, 211), 'red': (205, 86, 62), 'must': (226, 176, 72), 'blue': (112, 146, 168), 'green': (139, 158, 88)}
KEYS = list(SRC)
INK, PAPER, RED, MUST, BLUE, GREEN = range(6)


def lab(a):
    a = a / 255.0
    a = np.where(a > .04045, ((a + .055) / 1.055) ** 2.4, a / 12.92)
    x = a @ np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]]).T / np.array([.95047, 1, 1.08883])
    f = np.where(x > .008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1).astype('float32')


PAL = lab(np.array([SRC[k] for k in KEYS], float))


def classes(im):
    """每一點屬於哪個顏色"""
    L = lab(np.asarray(im.convert('RGB').resize((im.width * K, im.height * K), Image.LANCZOS).filter(ImageFilter.MedianFilter(3)), 'float32'))
    w = np.array([.7, 1.25, 1.25], 'float32')                              # 色調比明暗重要：淡一點的紅還是紅
    d = np.stack([(((L - p) * w) ** 2).sum(-1) for p in PAL], -1)
    c = np.argmin(d, -1)
    ch = np.hypot(L[..., 1], L[..., 2])
    c = np.where((ch < 20) & (c >= 2) & (L[..., 2] > -5), np.where(L[..., 0] < 55, INK, PAPER), c)      # 線的灰邊不要認成顏色
    c = np.where((L[..., 2] < -7) & (L[..., 0] > 22), BLUE, c)              # 夜空常常畫得很深，也算藍
    c = np.where((L[..., 1] < -7) & (L[..., 2] > 8) & (L[..., 0] > 18), GREEN, c)
    bad = np.zeros(c.shape, bool)
    for k in range(len(KEYS)):                                             # 小髒點：換成旁邊的顏色
        lb, n = nd.label(c == k)
        if n:
            s = np.bincount(lb.ravel())
            s[0] = 1 << 30
            bad |= s[lb] < (40 if k else 26) * K * K
    if bad.any():
        c = c[tuple(nd.distance_transform_edt(bad, return_distances=False, return_indices=True))]
    return c.astype('uint8')


def cut(c, r, edge, spans=()):
    """沿著外形剪下來：線沒接起來的地方也補滿，外面留一圈紙邊"""
    p = np.pad(c != PAPER, r + edge + 4)
    big = nd.binary_fill_holes(nd.distance_transform_edt(~p) <= r)
    if spans:
        seal(big, spans)
    m = nd.distance_transform_edt(big) > r - edge
    return m


def seal(big, spans):
    """只畫到腰、只畫到膝蓋的人，褲管下面沒有線，剪下來會透出底色：把那幾段的底封起來再補滿"""
    y, x = np.flatnonzero(big.any(1)), np.flatnonzero(big.any(0))
    H, W = y[-1] - y[0], x[-1] - x[0]
    for p, q in spans:
        v = big[:, x[0] + int(W * p):x[0] + int(W * q) + 1]
        y1 = np.flatnonzero(v.any(1))[-1] + 1
        z = y1 - int(H * .1)
        c = v[:y1].copy()
        c[z:] = np.maximum.accumulate(c[z:], 0)
        xs = np.flatnonzero(c[-1])
        c[-1, xs[0]:xs[-1] + 1] = True
        v[:y1] = nd.binary_fill_holes(c)


def paint(c, m, box, size, edge):
    """上色、剪、縮。box 是剪好的範圍（在加了邊的座標裡）"""
    pad = (m.shape[0] - c.shape[0]) // 2
    c = np.pad(c, pad, constant_values=PAPER)[box]
    m = m[box]
    T = np.array([OUT[k] for k in KEYS], 'float32')
    a = T[c] * m[..., None]
    im = [np.asarray(Image.fromarray(x).resize(size, Image.LANCZOS)) for x in (a[..., 0], a[..., 1], a[..., 2], m.astype('float32') * 255)]
    al = np.clip(im[3], 0, 255)
    rgb = [np.clip(x * 255 / np.maximum(al, 1), 0, 255) for x in im[:3]]
    return Image.fromarray(np.dstack(rgb + [al]).round().astype('uint8'), 'RGBA')


def bbox(ms):
    a = np.any(ms, 0) if isinstance(ms, list) else ms
    y, x = np.flatnonzero(a.any(1)), np.flatnonzero(a.any(0))
    return slice(max(0, y[0] - 2), y[-1] + 3), slice(max(0, x[0] - 2), x[-1] + 3)


def fit(box, side):
    h, w = box[0].stop - box[0].start, box[1].stop - box[1].start
    k = min(1, side / max(h, w))
    return max(1, round(w * k)), max(1, round(h * k))


def still(c, side, spans=(), r=26 * K, edge=13 * K):
    m = cut(c, r, edge, spans)
    b = bbox(m)
    return paint(c, m, b, fit(b, side), edge)


def shift(c, dy, dx):
    o = np.full_like(c, PAPER)
    h, w = c.shape
    o[max(0, dy):h + min(0, dy), max(0, dx):w + min(0, dx)] = c[max(0, -dy):h - max(0, dy), max(0, -dx):w - max(0, dx)]
    return o


def alike(a, x, lo):
    """把 x 移到跟 a 的下半部（lo 以下）對齊"""
    p, q = (nd.gaussian_filter((y == INK).astype('float32')[lo:], 2 * K) for y in (a, x))
    k = np.fft.irfft2(np.fft.rfft2(p) * np.conj(np.fft.rfft2(q)), p.shape)
    dy, dx = np.unravel_index(np.argmax(k), k.shape)
    dy, dx = (dy - k.shape[0] if dy > k.shape[0] / 2 else dy), (dx - k.shape[1] if dx > k.shape[1] / 2 else dx)
    return shift(x, int(dy), int(dx)) if max(abs(dy), abs(dx)) < 70 * K else x


def pair(c):
    """左邊的人、右邊的人分開"""
    lb, n = nd.label(nd.binary_dilation(c != PAPER, iterations=8 * K))
    left = [i for i in range(1, n + 1) if np.flatnonzero((lb == i).any(0)).mean() < c.shape[1] / 2]
    m = np.isin(lb, left)
    return np.where(m, c, PAPER).astype('uint8'), np.where(m, PAPER, c).astype('uint8')


def act(im, feet=.5, two=False, spans=(), side=460, r=15 * K, edge=8 * K):
    """2×2 四格 → 橫排四格。每一格照不會動的下半部對齊，不然連起來會跳。feet：從哪裡以下不會動（鞠躬只有腳不動）；two：兩個人各自對齊"""
    c = classes(im)
    h, w = c.shape[0] // 2, c.shape[1] // 2
    f = [c[y:y + h, x:x + w].copy() for y in (0, h) for x in (0, w)]
    for x in f:                                                            # 隔壁那格伸過來的一點點
        for s in (np.s_[:6 * K, :], np.s_[-6 * K:, :], np.s_[:, :6 * K], np.s_[:, -6 * K:]):
            x[s] = PAPER
    f = [np.pad(x, 70 * K, constant_values=PAPER) for x in f]
    lo = int(h * feet) + 70 * K
    if two:
        a = pair(f[0])
        out = [f[0]] + [np.maximum(*(np.where(y == PAPER, 0, y + 1) for y in (alike(m, n, lo) for m, n in zip(a, pair(x))))) for x in f[1:]]
        out[1:] = [np.where(x == 0, PAPER, x - 1).astype('uint8') for x in out[1:]]
    else:
        out = [f[0]] + [alike(f[0], x, lo) for x in f[1:]]
    ms = [cut(x, r, edge, spans) for x in out]
    b = bbox(ms)
    size = fit(b, side)
    W = Image.new('RGBA', (size[0] * 4, size[1]))
    for i, (x, m) in enumerate(zip(out, ms)):
        W.paste(paint(x, m, b, size, edge), (i * size[0], 0))
    return W


# ---------- 要精確的圖解：在原圖上用同一種筆補畫 ----------
def pen(c, pts, w, col=INK, seed=1):
    """手畫的線：粗細和方向有一點點不穩"""
    rnd = random.Random(seed)
    im = Image.fromarray(c)
    d = ImageDraw.Draw(im)
    (x0, y0), (x1, y1) = pts
    n = max(8, int(math.hypot(x1 - x0, y1 - y0) / 6))
    ox = oy = 0
    for i in range(n + 1):
        t = i / n
        ox, oy = ox * .8 + rnd.uniform(-1, 1) * w * .05, oy * .8 + rnd.uniform(-1, 1) * w * .05
        r = w / 2 * (1 + rnd.uniform(-.05, .05))
        x, y = x0 + (x1 - x0) * t + ox, y0 + (y1 - y0) * t + oy
        d.ellipse([x - r, y - r, x + r, y + r], fill=int(col))
    return np.array(im)


def clock(c, h, m):
    """在沒有指針的鐘面上畫時針、分針"""
    f = nd.binary_fill_holes(c != PAPER)
    y, x = np.flatnonzero(f.any(1)), np.flatnonzero(f.any(0))
    cy, cx, R = (y[0] + y[-1]) / 2, (x[0] + x[-1]) / 2, (x[-1] - x[0]) / 2
    c = c.copy()
    yy, xx = np.ogrid[:c.shape[0], :c.shape[1]]
    c[(yy - cy) ** 2 + (xx - cx) ** 2 < (R * .16) ** 2] = PAPER              # 原本的紅點
    for ang, ln, w, col in ((m * 6, .66, R * .055, INK), ((h % 12 + m / 60) * 30, .42, R * .095, RED)):
        a = math.radians(ang)
        c = pen(c, ((cx - math.sin(a) * R * .1, cy + math.cos(a) * R * .1), (cx + math.sin(a) * R * ln, cy - math.cos(a) * R * ln)), w, col, h * 60 + m + int(ln * 100))
    c[(yy - cy) ** 2 + (xx - cx) ** 2 < (R * .06) ** 2] = INK
    return c


def write(c, text, cx, cy, size, col=INK, rot=0, face='segoepr.ttf', bold=True):
    """在圖上寫字（菜單封面的「中」「A」、錢上的數字）"""
    im = Image.new('L', (c.shape[1], c.shape[0]))
    f = ImageFont.truetype(face, size)
    ImageDraw.Draw(im).text((cx, cy), text, font=f, fill=255, anchor='mm', stroke_width=max(1, size // 40) if bold else 0)
    if rot:
        im = im.rotate(rot, center=(cx, cy), resample=Image.BICUBIC)
    c = c.copy()
    c[np.asarray(im) > 127] = col
    return c


def flat(c):
    """中間那塊空白的正中央和大小"""
    f = c != PAPER
    lb, n = nd.label(~f)
    k = np.bincount(lb.ravel())
    k[0] = 0
    k[lb[2, 2]] = 0                                                        # 外面的背景不算
    b = lb == np.argmax(k)
    y, x = np.flatnonzero(b.any(1)), np.flatnonzero(b.any(0))
    return (x[0] + x[-1]) / 2, (y[0] + y[-1]) / 2, x[-1] - x[0], y[-1] - y[0]


def people(c, n):
    """六個人的那張，留前面 n 個"""
    f = nd.binary_dilation(c != PAPER, iterations=9 * K)
    lb, k = nd.label(f)
    s = np.bincount(lb.ravel())
    s[0] = 0
    ids = sorted(np.argsort(s)[-6:], key=lambda i: np.flatnonzero((lb == i).any(0)).mean())
    o = np.where(np.isin(lb, ids[:n]), c, PAPER)
    return o.astype('uint8')


MADE = {'turnleft': ('turnright', lambda c: c[:, ::-1]), 'onleft': ('onright', lambda c: c[:, ::-1])}
for _h in range(1, 13):
    MADE['t%d' % _h] = ('clock', lambda c, h=_h: clock(c, h, 0))
MADE['t0630'], MADE['t0730'], MADE['t1015'] = ('clock', lambda c: clock(c, 6, 30)), ('clock', lambda c: clock(c, 7, 30)), ('clock', lambda c: clock(c, 10, 15))
for _n in range(1, 7):
    MADE['ppl%d' % _n] = ('people6', lambda c, n=_n: people(c, n))


def on(c, text, k, face, rot=0, col=INK):
    x, y, w, h = flat(c)
    return write(c, text, x, y, int(min(w * k / max(1, len(text)) ** .8, h * .74)), col, rot, face)


MADE['menu_zh'] = ('menubook', lambda c: on(c, '中', .62, 'C:/Windows/Fonts/msjhbd.ttc', 2, RED))
MADE['menu_en'] = ('menubook', lambda c: on(c, 'A', .72, 'C:/Windows/Fonts/segoeprb.ttf', 2, RED))
for _v, _b in (('100', 'coin'), ('500', 'coin'), ('1000', 'note'), ('2000', 'note'), ('5000', 'note'), ('10000', 'note')):
    MADE['y' + _v] = (_b, lambda c, v=_v: on(c, v, {3: 1, 4: .9, 5: .86}[len(v)], 'C:/Windows/Fonts/segoeprb.ttf'))
MADE['d20'] = ('note', lambda c: on(c, '$20', .95, 'C:/Windows/Fonts/segoeprb.ttf'))


def swap(c, a, b, box=(0, 0, 1, 1)):
    """box（上、左、下、右，比例）裡面的 a 色換成 b 色"""
    h, w = c.shape
    c = c.copy()
    v = c[int(h * box[0]):int(h * box[2]), int(w * box[1]):int(w * box[3])]
    v[v == a] = b
    return c


def wipe(c, box):
    """擦掉一塊（觀眾多畫了一個）"""
    H, W = c.shape
    c = c.copy()
    c[int(H * box[0]):int(H * box[2]), int(W * box[1]):int(W * box[3])] = PAPER
    return c


def wall(c, x, y, h, m):
    """牆上的鐘（大概在哪裡，比例）：把畫好的指針擦掉，照故事裡的時間重畫"""
    H, W = c.shape
    lb, _ = nd.label(c == PAPER)
    ok = []
    for i, (a, b) in enumerate(nd.find_objects(lb), 1):
        if a.start < H * y < a.stop and b.start < W * x < b.stop and .75 < (a.stop - a.start) / (b.stop - b.start) < 1.33 and b.stop - b.start > W * .05:
            ok.append((b.stop - b.start, i, a, b))
    _, i, a, b = min(ok)
    c = c.copy()
    c[nd.binary_fill_holes(lb == i)] = PAPER
    cy, cx, R = (a.start + a.stop) / 2, (b.start + b.stop) / 2, (b.stop - b.start) / 2
    for ang, ln, w in ((m * 6, .7, .09), ((h % 12 + m / 60) * 30, .46, .13)):
        t = math.radians(ang)
        c = pen(c, ((cx, cy), (cx + math.sin(t) * R * ln, cy - math.cos(t) * R * ln)), R * w, INK, h * 60 + m)
    return c


# 顏色要換掉的：溫泉的水畫成紅色會像血池、啤酒畫成紅色不像啤酒。故事：同一個東西前後要同一個顏色，牆上的鐘要跟故事裡同一個時間
FIX = {'onsen': lambda c: swap(c, RED, BLUE), 'ja1': lambda c: swap(c, RED, MUST, (0, .55, .55, 1)),
       'en_r04_6': lambda c: swap(wipe(c, (.2, .79, .385, .915)), BLUE, RED, (.55, .4, .92, .64)), 'en_r02_6': lambda c: swap(c, BLUE, RED, (.15, .55, .85, .85)),
       'ja_r02_4': lambda c: wall(c, .8, .2, 7, 0), 'ja_r09_5': lambda c: wall(c, .73, .18, 7, 20), 'en_r06_1': lambda c: wall(c, .72, .13, 8, 0)}


ALL = [(0, 1)]
# 下面要封起來的左右範圍（比例）。整張只有一個人就是 ALL
SEAL = {n: ALL for n in 'bow dontget hold nod shakehead really thumbs love morning night okinawa tokyo mayi'.split()}
SEAL.update({
    'askfavor': [(.62, .97)], 'bothbow': [(0, .5)], 'bye': [(.08, .3), (.72, .92)], 'chef': [(.05, .5)], 'downstairs': [(0, .35)], 'goodbye_bow': [(.05, .45)],
    'help': [(0, .32)], 'here': [(0, .25)], 'hi': [(0, .2), (.7, 1)], 'howmanyq': [(.1, .72)], 'ihave_res': [(0, .34)], 'ikura': [(.74, 1)], 'kyoto': [(.8, 1)],
    'like': [(0, .55)], 'meetup': [(.05, .3)], 'metoo_en': [(0, .45), (.58, 1)], 'onright': [(.1, .42)], 'onleft': [(.58, .9)], 'onsen': [(0, .65)], 'order_en': [(0, .2)],
    'pardon': [(0, .6)], 'photo_us': [(.42, .69), (.69, .94)], 'shake': [(0, .3), (.64, .95)], 'sit': [(.2, .5)], 'straight': [(.12, .45)], 'takeit': [(0, .3)],
    'tellme': [(.7, .84)], 'that_near': [(0, .33)], 'tryon': [(0, .44)], 'turnright': [(0, .42)], 'turnleft': [(.58, 1)], 'waitq': [(.4, 1)], 'went_en': [(.68, .98)],
    'whatisit': [(0, .28)], 'wifi': [(.4, 1)], 'yoroshiku': [(0, .36)], 'youtoo': [(.1, .42)],
    'ja9': [(.28, .43)], 'ja11': [(0, .3)], 'ja17': [(.22, .42)], 'ja109': [(.02, .2)],
    'en1': [(0, .16)], 'en4': [(.25, .42)], 'en6': [(.3, .72)], 'en27': [(.2, .5)], 'en106': [(.25, .42)], 'en109': [(.02, .2)], 'en115': [(.2, .46)], 'en117': [(.33, .53)],
})


def raw(n):
    return os.path.join(RAW, MADE[n][0] if n in MADE else n) + '.webp'


def one(a):
    n, kind = a
    im = Image.open(raw(n)).convert('RGB')
    if kind == 'act':
        o, k = act(im, .68 if n in ('bow', 'bothbow') else .5, n == 'bothbow', SEAL.get(n, ())), 4
    else:
        c = classes(im)
        if n in MADE:
            c = np.ascontiguousarray(MADE[n][1](c))
        if n in FIX:
            c = FIX[n](c)
        o, k = still(c, 1000 if kind in ('scene', 'place') else 600, SEAL.get(n, ())), 1
    p = os.path.join(ROOT, 'img', '_%s.webp' % n)
    o.save(p, 'WEBP', quality=66, alpha_quality=66, method=6)
    b = open(p, 'rb').read()
    f = hashlib.sha1(b).hexdigest()[:10]
    os.replace(p, os.path.join(ROOT, 'img', f + '.webp'))
    return n, [f, o.width // k, o.height, k], len(b)


def mark(n):
    return '%d-%s' % (VER, hashlib.sha1(open(raw(n), 'rb').read() + (repr(SEAL[n]).encode() if n in SEAL else b'')).hexdigest()[:10])


def key(lang, s):
    """跟 js/ill.js 的 key 一樣：去掉標點，英文去掉開頭的 a、the"""
    if lang == 'ja':
        return re.sub(r'[、。，．？！…]', '', s)
    return re.sub(r'^(?:a|an|the) ', '', re.sub(r"[^a-z0-9' -]", '', s.lower())).strip()


def table():
    """content/ILL.txt → 每一塊、每一課、每件事配哪張圖"""
    W, S, E, lang = {'ja': {}, 'en': {}}, {}, {}, ''
    G = {}
    for i, l in enumerate(open(os.path.join(ROOT, 'content', 'ILL.txt'), encoding='utf-8'), 1):
        l = l.split('//')[0].strip()
        if not l:
            continue
        if l.startswith('=='):
            lang = l[2:].strip()
            continue
        k, v = [x.strip() for x in l.rsplit('=', 1)]
        if lang in W:
            n, w = (v.split() + ['2'])[:2]
            no, k = re.match(r'(\d+:)?(.+)', k).groups()
            k = (no or '') + key(lang, k)
            if k in W[lang]:
                sys.exit('ILL.txt 第 %d 行：「%s」重複了' % (i, k))
            W[lang][k] = [n, float(w) if '.' in w else int(w)]
        else:
            {'scene': S, 'event': E, 'group': G}[lang][k] = v
    return W, S, E, G


def main(only):
    W, S, E, G = table()
    kinds = {n: j['k'] for n, j in json.load(open(os.path.join(ROOT, 'tools', 'ills', 'list.json'), encoding='utf-8')).items()}
    use = {v[0].split('*')[0] for l in W.values() for v in l.values()} | set(S.values()) | {x for v in E.values() for x in v.split()} | set(G.values()) | {'cup1', 'cal_today'} | story.art() | show.art() | exam.art() | gept.art()
    os.makedirs(os.path.join(ROOT, 'img'), exist_ok=True)
    made = json.load(open(KEEP, encoding='utf-8')) if os.path.exists(KEEP) else {}
    miss = sorted(n for n in use if not os.path.exists(raw(n)) and n not in made)
    big = set(S.values())                                                   # 拿來當現場的小圖，要做大張的才不會糊
    jobs = [(n, 'place' if n in big and kinds.get(n) != 'act' else kinds.get(MADE[n][0] if n in MADE else n, 'thing')) for n in sorted(use) if os.path.exists(raw(n)) and (n in only or made.get(n, [0])[0] != mark(n) or not os.path.exists(os.path.join(ROOT, 'img', made[n][1] + '.webp')))]
    with ProcessPoolExecutor(int(os.environ.get('N') or min(8, os.cpu_count() or 4))) as ex:
        for n, q, size in ex.map(one, jobs):
            made[n] = [mark(n)] + q
            print('  %-14s %d×%d %d 格 %.0f KB' % (n, q[1], q[2], q[3], size / 1024), flush=True)
    made = {n: made[n] for n in sorted(made) if n in use}
    json.dump(made, open(KEEP, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=0)
    keep = {q[1] + '.webp' for q in made.values()}
    for f in os.listdir(os.path.join(ROOT, 'img')):
        if f not in keep:
            os.remove(os.path.join(ROOT, 'img', f))
    js = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':'))
    ill = {n: q[1:4] + ([q[4]] if q[4] > 1 else []) for n, q in made.items()}
    open(os.path.join(ROOT, 'js', 'ills.js'), 'w', encoding='utf-8', newline='\n').write(
    '// 插圖清單，由 tools/ills.py 產生，不要手改。名稱 → [檔名, 寬, 高, 幾格]\nexport const ILL = %s;\n// 哪一塊配哪張圖：[圖, 多優先]\nexport const WORD = %s;\n// 哪一課、哪個場合的現場；對話裡發生的事；首頁的分類\nexport const SCENE = %s;\nexport const EVENT = %s;\nexport const GROUP = %s;\n' % (
            js(ill).replace('],"', '],\n"'), js(W), js(S), js(E), js(G)))
    tot = sum(os.path.getsize(os.path.join(ROOT, 'img', f)) for f in os.listdir(os.path.join(ROOT, 'img')))
    print('插圖 %d 張，共 %.1f MB%s' % (len(made), tot / 1e6, '；還沒有原圖：' + '、'.join(miss) if miss else ''))
    return miss


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.exit(1 if main(set(sys.argv[1:])) else 0)
