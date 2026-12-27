# 查合成語音有沒有念錯字：真的把每個聲音檔聽一次，跟該念的比。聽過的會記住，只聽新的。
#   python tools/tts_check.py ja     音素模型聽 → 跟畫面上的羅馬拼音比（漢字念錯、助詞念錯都抓得到；重音高低不在內）
#   python tools/tts_check.py en     語音辨識聽 → 跟原句比
#   python tools/tts_check.py show ja|en [差多少以上才列]
#   python tools/tts_check.py fix    （KK_ONLY='紙|傘立て' 只修有這幾個字的）日文念錯的：把那個詞換成假名重念、重聽，聽對了才寫進 tools/tts_fix.json（再重跑 build、tts、ja）
# 聽到的放 C:/tmp/kaikou/tts/heard_*.json。
import asyncio, difflib, hashlib, json, os, re, subprocess, sys
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V = {h: x for h, x in json.load(open(os.path.join(ROOT, 'tools', 'voice_list.json'), encoding='utf-8')).items() if x['v'] != 'mix'}      # 混好的整集短劇不在這裡聽（裡面每一句都有單獨的檔）
W = 'C:/tmp/kaikou/tts/'
MODEL = 'C:/tmp/kaikou/model_ph'                 # prj-beatrice/japanese-hubert-base-phoneme-ctc-v4（Apache 2.0）
path = lambda h: os.path.join(ROOT, 'audio', V[h]['lang'], h + '.mp3')
CONS = ('ky', 'gy', 'sh', 'ch', 'ts', 'ny', 'hy', 'by', 'py', 'my', 'ry', 'dy', 'ty', 'fy')


def wav(p, sr=16000):
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '1', '-ar', str(sr), '-'], capture_output=True, creationflags=0x08000000).stdout
    return np.frombuffer(b, np.float32)


def phones(r):
    """羅馬拼音 → 音素"""
    r = r.lower()
    for a, b in {'ā': 'aa', 'ī': 'ii', 'ū': 'uu', 'ē': 'ee', 'ō': 'oo'}.items():
        r = r.replace(a, b)
    r = re.sub(r"[^a-z' ]", ' ', r)
    r = re.sub(r'(?<!k)iu(?!i)', 'yuu', r)           # 言う、っていう：寫 iu、念 yuu
    out = []
    for w in r.split():
        i = 0
        while i < len(w):
            c = w[i]
            if c in 'aiueo':
                out.append(c); i += 1
            elif c == "'":
                i += 1
            elif c == 'n' and (i + 1 == len(w) or w[i + 1] not in 'aiueoy'):
                out.append('N'); i += 1
            elif w[i:i + 3] == 'tch' or (i + 1 < len(w) and w[i + 1] == c):
                out.append('cl'); i += 1
            elif w[i:i + 2] in CONS:
                out.append(w[i:i + 2]); i += 2
            else:
                out.append(c); i += 1
    return out


def same(p):
    """長音兩種寫法算一樣、氣音母音算一樣、促音停頓不分"""
    out = []
    for x in p:
        x = {'I': 'i', 'U': 'u', 'dy': 'd', 'ty': 't', 'v': 'b'}.get(x, x)
        if x in ('pau', 'sil'):
            continue
        if out and (out[-1], x) in (('o', 'u'), ('e', 'i')):
            x = out[-1]
        out.append(x)
    return out


def far(want, got):
    """差幾個音素（插入、刪除、換掉）"""
    a, b = same(want), same(got)
    d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, y in enumerate(b, 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (x != y))
    return d[-1]


def load(l):
    f = W + 'heard_%s.json' % l
    return json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}


def save(l, d):
    json.dump(d, open(W + 'heard_%s.json' % l, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)


def cut(y, gap=12):
    """在停頓的地方切開（整句一起聽，模型會漏掉停頓前面那段）"""
    w = 160
    e = np.array([np.abs(y[i:i + w]).max() for i in range(0, len(y), w)])
    out, s, q = [], None, 0
    for i, v in enumerate(e > .02 * np.abs(y).max()):
        if v:
            s, q = i if s is None else s, 0
        elif s is not None:
            q += 1
            if q >= gap:
                out.append((s, i - q + 1)); s = None
    if s is not None:
        out.append((s, len(e)))
    return [y[max(0, a * w - 800):b * w + 800] for a, b in out]


def ear():
    """回傳 listen(聲音檔, 該念的羅馬拼音) → (差幾個音, 聽到的音素)"""
    import torch
    from transformers import HubertForCTC
    voc = {v: k for k, v in json.load(open(MODEL + '/vocab.json')).items()}
    dev = 'cpu' if os.environ.get('KK_CPU') else 'cuda'                    # KK_CPU=1：顯示卡有別人在用，改用處理器
    m = HubertForCTC.from_pretrained(MODEL).to(dev).eval()
    rng = np.random.default_rng(0)

    def dec(y, n, pad):
        """完全乾淨的合成音這個模型反而聽不到，要加一點底噪、前後留白"""
        z = np.concatenate([np.zeros(pad), y * (.05 / max(1e-6, np.sqrt((y ** 2).mean()))), np.zeros(pad)])
        z += rng.standard_normal(len(z)) * n
        with torch.inference_mode():
            ids = m(torch.from_numpy(z.astype(np.float32)).to(dev)[None]).logits[0].argmax(-1).tolist()
        return [voc[k] for j, k in enumerate(ids) if k > 3 and (j == 0 or ids[j - 1] != k)]

    def listen(y, r):
        want, best = phones(r), (99, '')
        for parts, n, pad in ((cut(y), .005, 16000), (cut(y), .01, 16000), ([y], .02, 16000), (cut(y), .01, 8000), (cut(y), .02, 16000), ([y], .01, 16000)):
            got = sum([dec(p, n, pad) for p in parts], [])
            best = min(best, (far(want, got), ' '.join(got)))
            if best[0] == 0:                         # 有一種聽法完全對上就算念對
                break
        return best
    return listen


def ja():
    from concurrent.futures import ThreadPoolExecutor
    listen, done = ear(), load('ja')
    todo = [h for h, x in V.items() if x['lang'] == 'ja' and h not in done]
    print('要聽 %d 個' % len(todo), flush=True)
    with ThreadPoolExecutor(8) as ex:
        for i, (h, y) in enumerate(zip(todo, ex.map(lambda h: wav(path(h)), todo))):
            done[h] = listen(y, V[h]['r'])[1]
            if i % 100 == 99:
                save('ja', done)                                       # 中途被停掉，下次從這裡接
                print(i + 1, flush=True)
    save('ja', done)
    show('ja', 1)


def diff(want, got):
    """對齊之後不一樣的地方：[(第幾個音, 該, 聽)]"""
    a, b = same(want), same(got)
    D = np.zeros((len(a) + 1, len(b) + 1), int)
    D[:, 0], D[0, :] = np.arange(len(a) + 1), np.arange(len(b) + 1)
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            D[i, j] = min(D[i - 1, j] + 1, D[i, j - 1] + 1, D[i - 1, j - 1] + (a[i - 1] != b[j - 1]))
    i, j, out = len(a), len(b), []
    while i or j:
        if i and j and D[i, j] == D[i - 1, j - 1] + (a[i - 1] != b[j - 1]):
            if a[i - 1] != b[j - 1]:
                out.append((i - 1, a[i - 1], b[j - 1]))
            i, j = i - 1, j - 1
        elif i and D[i, j] == D[i - 1, j] + 1:
            out.append((i - 1, a[i - 1], '')); i -= 1
        else:
            out.append((min(i, len(a) - 1), '', b[j - 1])); j -= 1
    return out[::-1]


CLEAR = {'k': 'g', 's': 'z', 'sh': 'j', 't': 'd', 'ch': 'j', 'ts': 'z', 'h': 'bp', 'f': 'bp', 'hy': 'bypy', 'p': 'hf', 'g': 'k', 'z': 's', 'j': 'shch', 'd': 't', 'b': 'h'}


def fix():
    import course as C
    import tts
    f = os.path.join(ROOT, 'tools', 'tts_fix.json')
    now, heard, who, bad = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}, load('ja'), {}, {}
    for h, x in V.items():
        if x['lang'] == 'ja' and h in heard:
            who.setdefault(x['src'], []).append(h)
    only = os.environ.get('KK_ONLY')                                        # 只修有這幾個字的句子（正規表示式），其他的先不管
    for src, hs in who.items():
        if not C.RUBY.search(src) or (only and not re.search(only, C.plain(src))):
            continue
        ds = [diff(phones(V[h]['r']), heard[h].split()) for h in hs]
        w = max(range(len(hs)), key=lambda k: len(ds[k]))
        d = ds[w]
        if not d or (len(d) == 1 and not (d[0][0] and d[0][2] and d[0][2] in CLEAR.get(d[0][1], ''))):
            continue                                 # 只差一個音：清濁音不同才算念錯，其他多半是模型聽歪
        toks, at = src.split(), []
        for k, t in enumerate(toks):
            at += [k] * len(same(phones(C.romaji(t))))
        hit = {at[min(p, len(at) - 1)] for p, _, _ in d} if at else set()
        hit = {k for k in hit if C.RUBY.search(toks[k])}
        near = {k + e for k in hit for e in (-1, 1) if 0 <= k + e < len(toks) and C.RUBY.search(toks[k + e])}
        kata = lambda s: ''.join(chr(ord(c) + 0x60) if 'ぁ' <= c <= 'ゖ' else c for c in s)
        put = lambda ks, g: ''.join(C.RUBY.sub((lambda m: g(m.group(2))) if k in ks else r'\1', t) for k, t in enumerate(toks))
        alls = set(range(len(toks)))
        cs = [put(hit, str), put(hit, kata), put(hit | near, str), put(alls, str), put(alls, kata)] if hit else [put(alls, str)]
        bad[src] = (hs, max(map(len, ds)), list(dict.fromkeys(c for c in cs if c != V[hs[0]]['text'])))
    print('要重念的句子 %d' % len(bad), flush=True)
    todo, at = [], lambda h, c: W + 'alt/' + hashlib.sha1(('%s|%s|%s|%s' % (V[h]['v'], V[h]['rate'], V[h]['pitch'], c)).encode()).hexdigest()[:14] + '.mp3'
    os.makedirs(W + 'alt', exist_ok=True)
    for hs, _, cs in bad.values():
        todo += [(at(h, c), {**V[h], 'text': c}) for h in hs for c in cs if not os.path.exists(at(h, c))]
    todo = list({p: (p, x) for p, x in todo}.values())
    print('要試念 %d 個' % len(todo), flush=True)
    asyncio.run(tts.make(todo))
    listen, left = ear(), []
    for src, (hs, d0, cs) in bad.items():
        best = (d0, '', '')
        for c in cs:
            rs = [listen(wav(at(h, c)), V[h]['r']) for h in hs]
            k = max(rs)
            if k[0] < best[0]:
                best = (k[0], c, k[1])
            if best[0] == 0:
                break
        plain = C.plain(src)
        if best[1] and (best[0] == 0 or best[0] <= d0 - 2):
            now[plain] = best[1]
            print('%d→%d %s ⇒ %s%s' % (d0, best[0], plain, best[1], '' if not best[0] else '　還差：' + best[2]))
        else:
            left.append((d0, plain, V[hs[0]]['r'], [heard[h] for h in hs][:2]))
    json.dump(dict(sorted(now.items())), open(f, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=0)
    print('---- 換假名也沒變好（多半是模型聽歪，要人看）%d' % len(left))
    for x in left:
        print(*x)


def en():
    import torch
    lib = os.path.join(os.path.dirname(torch.__file__), 'lib')     # 語音辨識要用的顯卡檔在 torch 裡
    os.add_dll_directory(lib)
    os.environ['PATH'] = lib + os.pathsep + os.environ['PATH']
    from faster_whisper import WhisperModel
    # KK_CPU=1：顯示卡有別人在用，改用處理器慢慢聽
    m = WhisperModel('medium', device='cpu', compute_type='int8', cpu_threads=5) if os.environ.get('KK_CPU') else WhisperModel('medium', device='cuda', compute_type='int8_float16')
    done = load('en')
    todo = [h for h, x in V.items() if x['lang'] == 'en' and h not in done]
    print('要聽 %d 個' % len(todo), flush=True)
    for i, h in enumerate(todo):
        seg, _ = m.transcribe(path(h), language='en', beam_size=5, condition_on_previous_text=False)
        done[h] = ' '.join(s.text.strip() for s in seg)
        if i % 100 == 99:
            print(i + 1, len(todo), flush=True)
            save('en', done)
    save('en', done)
    show('en', 1)


def words(s):
    s = re.sub(r"[’]", "'", s.lower())
    for a, b in ((r"\bgonna\b", 'going to'), (r"\bwanna\b", 'want to'), (r"\bgotta\b", 'got to'), (r'\bokay\b', 'ok'), (r'\ball right\b', 'alright'), (r"[-–—]", ' '), (r'\$(\d+)', r'\1 dollars')):
        s = re.sub(a, b, s)
    return re.sub(r"[^a-z0-9' ]", '', s).split()


def show(l, least):
    d, rows = load(l), []
    for h, got in d.items():
        x = V.get(h)
        if not x:
            continue
        if l == 'ja':
            want = phones(x['r'])
            k = far(want, got.split())
            rows.append((k, k / max(3, len(want)), x, ' '.join(same(want)), ' '.join(same(got.split()))))
        else:
            a, b = words(x['text']), words(got)
            k = sum(max(j - i, n - m) for t, i, j, m, n in difflib.SequenceMatcher(None, a, b, False).get_opcodes() if t != 'equal')
            rows.append((k, k / max(1, len(a)), x, x['text'], got))
    rows.sort(key=lambda r: (-r[1], -r[0]))
    bad = [r for r in rows if r[0] >= least]
    print('聽過 %d 個，差 %d 以上的 %d 個' % (len(rows), least, len(bad)))
    for k, p, x, a, b in bad:
        print('%d %.2f %s %s%s\n    該：%s\n    聽：%s' % (k, p, x['v'][6:12], x['text'] if l == 'ja' else '', '', a, b))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if sys.argv[1] == 'show':
        show(sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 2)
    else:
        {'ja': ja, 'en': en, 'fix': fix}[sys.argv[1]]()
