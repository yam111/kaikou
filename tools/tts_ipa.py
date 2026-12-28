# 英文的合成語音照音標聽一次：聲音念的，跟畫面上標的音標是不是同一種念法。
# 語音辨識（tts_check.py en）抓不到「拼法一樣、念法不同」的字：live 住／現場、close 關／近，寫出來都一樣，這個抓得到。
#   python tools/tts_ipa.py hear          聽（聽過的記住，只聽新的）
#   python tools/tts_ipa.py gate          聲音跟音標念法不同的，要 0 個。聲音錯就在 tools/tts_fix.json 換個寫法（close → cloze），音標錯就改 tools/kk.py 的 FIX、NEXT
#   python tools/tts_ipa.py other [0.9] [ok]  聲音比較像另一個字、意思就變了的（can't 念成 can）；看過沒問題的加 ok 記起來
#   python tools/tts_ipa.py show [0.75]   離字典最遠的列出來看（單獨一個短字常常只是模型聽不準）
# 模型：facebook/wav2vec2-lv-60-espeak-cv-ft（Apache 2.0），放 C:/tmp/kaikou/model_en；字典用 kk.py 那份。聽到的放 C:/tmp/kaikou/tts/heard_ipa.json
import itertools, json, os, re, subprocess, sys
sys.stdout.reconfigure(encoding='utf-8')
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import kk
V = json.load(open(ROOT + '/tools/voice_list.json', encoding='utf-8'))
M, OUT = 'C:/tmp/kaikou/model_en/', 'C:/tmp/kaikou/tts/heard_ipa.json'
E = {h: x for h, x in V.items() if x['lang'] == 'en' and x['v'] != 'mix'}

D = {}
kk.cmu()
for l in open(kk.SRC, encoding='utf-8'):
    w, *p = l.split('#')[0].split()
    D.setdefault(re.sub(r'\(\d+\)$', '', w), []).append(tuple(re.sub(r'\d', '', x) for x in p))
SAY = {'911': 'nine one one', 'lin': None}
MINE = {'xiao': ['SH AW'], 'wi-fi': ['W AY F AY'], 'wifi': ['W AY F AY'], 'lowkey': ['L OW K IY'], 'mochi': ['M OW CH IY'], 'boba': ['B OW B AH'], 'matcha': ['M AA CH AH'], 'mmm': ['M'], 'mm': ['M'], 'hmm': ['HH M'], 'ooh': ['UW'], 'aw': ['AO'], 'ugh': ['AH G', 'AH'], 'gonna': ['G AA N AH', 'G AH N AH'], 'wanna': ['W AA N AH'], 'gotta': ['G AA T AH'], 'app': ['AE P'], 'selfie': ['S EH L F IY'], 'texted': ['T EH K S T AH D'], 'texting': ['T EH K S T IH NG']}
for w, ps in MINE.items():
    D[w] = [tuple(p.split()) for p in ps] + D.get(w, [])
# 字典的音 → 模型寫出來可能的樣子（這些都算同一個音）
OK = {'AA': 'ɑː ɑ ɔ ɔː a aː ɒ ʌ o', 'AE': 'æ ɛ a eə ɐ', 'AH': 'ʌ ə ɐ ᵻ ɪ ɛ ʊ ɑː ɔ i', 'AO': 'ɔː ɔ ɑː ɑ oː o ɒ oʊ', 'AW': 'aʊ æ a', 'AY': 'aɪ', 'EH': 'ɛ e æ eɪ ɪ', 'ER': 'ɚ ɜː ɹ ə r ɜ', 'EY': 'eɪ e eː ɛ', 'IH': 'ɪ ᵻ i ə ɛ iː ɐ', 'IY': 'iː i ɪ j', 'OW': 'oʊ o oː ə ɔ əʊ', 'OY': 'ɔɪ', 'UH': 'ʊ u ə ʌ uː ɚ', 'UW': 'uː u ʊ ʉ ə y',
      'B': 'b', 'CH': 'tʃ', 'D': 'd ɾ t', 'DH': 'ð d θ n', 'F': 'f', 'G': 'ɡ g', 'HH': 'h', 'JH': 'dʒ ʒ', 'K': 'k', 'L': 'l əl', 'M': 'm', 'N': 'n ŋ n̩', 'NG': 'ŋ n', 'P': 'p', 'R': 'ɹ r ɚ', 'S': 's', 'SH': 'ʃ', 'T': 't ɾ d ʔ tʃ', 'TH': 'θ f ð', 'V': 'v', 'W': 'w', 'Y': 'j', 'Z': 'z', 'ZH': 'ʒ'}
OK = {k: set(v.split()) for k, v in OK.items()}
VOW = {'AA', 'AE', 'AH', 'AO', 'AW', 'AY', 'EH', 'ER', 'EY', 'IH', 'IY', 'OW', 'OY', 'UH', 'UW'}
NEAR = [{'S', 'Z'}, {'UW', 'Y'}]                                                        # 清濁差一點也要算差
CONSO = {'b', 'tʃ', 'd', 'ɾ', 'ð', 'f', 'ɡ', 'h', 'dʒ', 'k', 'l', 'm', 'n', 'ŋ', 'p', 'ɹ', 's', 'ʃ', 't', 'θ', 'v', 'w', 'j', 'z', 'ʒ', 'ʔ'}
SOFT = {'T', 'D', 'HH', 'AH', 'IH', 'Y', 'R', 'ER', 'DH', 'V', 'G', 'K', 'P', 'B'}          # 句子裡常常念得很輕、聽不到的：漏掉只算半個


def cost(a, b):
    """字典的音 a、聽到的音 b 差多少：一樣 0；都是母音 1；子音母音對不起來 1.5"""
    if b in OK[a]:
        return 0
    return 1 if (a in VOW) == (b not in CONSO) else 1.5


SPLIT = {'ɑːɹ': ['ɑː', 'ɹ'], 'ɔːɹ': ['ɔː', 'ɹ'], 'oːɹ': ['oː', 'ɹ'], 'ɛɹ': ['ɛ', 'ɹ'], 'ɪɹ': ['ɪ', 'ɹ'], 'ʊɹ': ['ʊ', 'ɹ'], 'aɪɚ': ['aɪ', 'ɚ'], 'aɪə': ['aɪ', 'ə'], 'iə': ['i', 'ə'], 'əl': ['ə', 'l'], 'ts': ['t', 's'], 'dz': ['d', 'z'], 'ks': ['k', 's']}


def flat(ps):
    return [y for x in ps for y in SPLIT.get(x, [x])]


def dist(want, got):
    n, m = len(want), len(got)
    d = np.zeros((n + 1, m + 1))
    for i in range(1, n + 1):
        d[i, 0] = d[i - 1, 0] + (.5 if want[i - 1] in SOFT else 1)
    d[0] = np.arange(m + 1) * .7
    for i in range(1, n + 1):
        dl = .5 if want[i - 1] in SOFT else 1
        for j in range(1, m + 1):
            d[i, j] = min(d[i - 1, j] + dl, d[i, j - 1] + .7, d[i - 1, j - 1] + cost(want[i - 1], got[j - 1]))
    return d[n, m]


def toks(t):
    t = t.lower().replace('’', "'")
    for a, b in SAY.items():
        if b:
            t = re.sub(r'\b%s\b' % a, b, t)
    return re.findall(r"[a-z]+(?:[-'][a-z]+)*'?", t)


def prons(w):
    if w in D:
        return D[w]
    if w.endswith("'") and w[:-1] in D:
        return D[w[:-1]]
    if '-' in w:
        ps = [prons(x) for x in w.split('-')]
        return [sum(c, ()) for c in itertools.product(*ps)] if all(ps) else []
    if w.endswith("'s") and prons(w[:-2]):
        return [p + ('S' if p[-1] in ('P', 'T', 'K', 'F', 'TH') else 'Z',) for p in prons(w[:-2])]
    if w.endswith('s') and prons(w[:-1]):
        return [p + ('S' if p[-1] in ('P', 'T', 'K', 'F', 'TH') else 'Z',) for p in prons(w[:-1])]
    if w.endswith("'ll") and prons(w[:-3]):
        return [p + ('AH', 'L') for p in prons(w[:-3])]
    if w.endswith("'d") and prons(w[:-2]):
        return [p + ('D',) for p in prons(w[:-2])]
    if w.endswith("'re") and prons(w[:-3]):
        return [p + ('ER',) for p in prons(w[:-3])]
    if w.endswith("'ve") and prons(w[:-3]):
        return [p + ('AH', 'V') for p in prons(w[:-3])]
    return []


def best(t, got, force=None):
    """每個字挑最像的那種念法（一個字一個字試，其他先固定）"""
    ws = toks(t)
    ch = [(force or {}).get(w) or prons(w)[:4] or [()] for w in ws]
    pick = [0] * len(ws)
    f = lambda: dist(sum((c[k] for c, k in zip(ch, pick)), ()), got)
    b = f()
    for _ in range(2):
        for i, c in enumerate(ch):
            for k in range(len(c)):
                old = pick[i]
                pick[i] = k
                v = f()
                if v < b - 1e-9:
                    b = v
                else:
                    pick[i] = old
    return b, [c[k] for c, k in zip(ch, pick)]


def hear():
    import torch
    from transformers import Wav2Vec2ForCTC, Wav2Vec2Config
    from concurrent.futures import ThreadPoolExecutor
    voc = {v: k for k, v in json.load(open(M + 'vocab.json', encoding='utf-8')).items()}
    m = Wav2Vec2ForCTC(Wav2Vec2Config.from_pretrained(M))
    sd = torch.load(M + 'pytorch_model.bin', map_location='cpu', weights_only=True, mmap=True)
    sd = {k.replace('weight_g', 'parametrizations.weight.original0').replace('weight_v', 'parametrizations.weight.original1') if 'pos_conv' in k else k: v for k, v in sd.items()}
    miss = m.load_state_dict(sd, strict=False)
    print('沒對上的', miss.missing_keys[:5], miss.unexpected_keys[:5], flush=True)
    del sd
    cpu = os.environ.get('KK_CPU')                                         # 顯示卡有別人在用，改用處理器慢慢聽
    if cpu:
        torch.set_num_threads(5)
    m = m.float().eval() if cpu else m.half().cuda().eval()
    done = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}
    todo = [h for h in E if h not in done]
    print('要聽 %d 個' % len(todo), flush=True)

    def wav(h):
        b = subprocess.run(['ffmpeg', '-v', 'error', '-i', ROOT + '/audio/en/%s.mp3' % h, '-f', 'f32le', '-ac', '1', '-ar', '16000', '-'], capture_output=True, creationflags=0x08000000).stdout
        return np.frombuffer(b, np.float32)

    def dec(y, pad):
        z = np.concatenate([np.zeros(pad, np.float32), y, np.zeros(pad, np.float32)])
        z = (z - z.mean()) / (z.std() + 1e-7)
        with torch.inference_mode():
            t = torch.from_numpy(z)[None]
            ids = m(t if cpu else t.half().cuda()).logits[0].float().argmax(-1).tolist()
        return ' '.join(voc[k] for j, k in enumerate(ids) if k > 3 and (j == 0 or ids[j - 1] != k))
    with ThreadPoolExecutor(6) as ex:
        for i, (h, y) in enumerate(zip(todo, ex.map(wav, todo))):
            a = [dec(y, 4000)]
            if best(E[h]['text'], flat(a[0].split()))[0] > 0:                 # 第一次就對的不用再聽
                a += [dec(y, 12000), dec(y, 0)]
            done[h] = list(dict.fromkeys(a))
            if i % 200 == 199:
                print(i + 1, flush=True)
                json.dump(done, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    json.dump(done, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)


def show(least):
    done, rows, no = json.load(open(OUT, encoding='utf-8')), [], {}
    for h, a in done.items():
        if h not in E:
            continue
        t = E[h]['text']
        for w in toks(t):
            if not prons(w):
                no.setdefault(w, t)
        k, g = min((best(t, flat(x.split()))[0], x) for x in a)
        rows.append((k, k / max(2, len(toks(t))), E[h]['v'][6:9], t, g))
    rows.sort(key=lambda r: (-r[1], -r[0]))
    print('字典沒有的字', len(no), list(no.items())[:60])
    bad = [r for r in rows if r[1] >= least]
    print('聽過 %d，平均每個字差 %.2f 以上的 %d' % (len(rows), least, len(bad)))
    for r in bad:
        print('%.1f %.2f %s %s  ｜ %s' % r)


# 念法不同、意思也不同的字：字典裡的別種念法只有這些真的要分（其他是口音，不算錯）
TELL = 'live lives close closer read use used excuse lead wind tear minute minutes house row bow separate desert dessert wound object present record refund content perfect resume bass buffet project produce permit polish invalid estimate graduate moderate alternate address transfer increase decrease insult suspect conduct contract conflict'.split()
MORE = {'live': ['L IH V', 'L AY V'], 'lives': ['L IH V Z', 'L AY V Z'], 'close': ['K L OW Z', 'K L OW S'], 'closer': ['K L OW S ER'], 'use': ['Y UW Z', 'Y UW S'], 'used': ['Y UW Z D', 'Y UW S T'], 'row': ['R OW', 'R AW'], 'bow': ['B AW', 'B OW'], 'read': ['R IY D', 'R EH D']}
_u = dict((v, k) for k, v in json.load(open(os.path.join(ROOT, 'tools', 'tts_fix.json'), encoding='utf-8')).items())
bare = lambda k: re.sub('[ˋˏ]', '', k or '').replace('ʌ', 'ə').replace('ɝ', 'ɚ')


def gate():
    done, bad, n = json.load(open(OUT, encoding='utf-8')), [], 0
    miss = [h for h in E if h not in done]
    for h, a in done.items():
        if h not in E:
            continue
        t = E[h]['text']
        if t in _u:                                                          # 已經換過寫法的（cloze）：念法是固定的，句尾的 z 變輕是自然的
            continue
        ws = toks(t)
        for i, w in enumerate(ws):
            if w not in TELL or (w == 'used' and ws[i + 1:i + 2] and (ws[i + 1] == 'to' or ws[i + 1][0] == 's')):           # used to 連著講，z 和 s 本來就分不出來
                continue
            want = kk.NEXT.get('%s %s' % (w, ws[i + 1] if i + 1 < len(ws) else '')) or kk.NEXT.get('%s+%s' % (ws[i - 1] if i else '', w)) or kk.one(w)
            ps = list(dict.fromkeys([tuple(p.split()) for p in MORE.get(w, [])] + prons(w)))
            n += 1
            far_ = {p: min(best(t, flat(x.split()), {w: [p]})[0] for x in a) for p in ps}
            say = lambda p: bare(kk.kk([x + ('1' if x in VOW else '') for x in p]))
            mine = [far_[p] for p in ps if say(p) == bare(want)]
            other = min(((v, p) for p, v in far_.items() if say(p) != bare(want)), default=(99, ''))
            if mine and other[0] <= min(mine) - .9:
                bad.append((w, want, ' '.join(other[1]), E[h]['v'][6:9], h, t, a[0]))
    print('一字多種念法的 %d 處，還沒聽的聲音 %d 個，聲音跟音標不同的 %d 處' % (n, len(miss), len(bad)))
    for b in bad:
        print('  %s 音標 [%s]，聲音像 %s ｜ %s %s ｜ %s ｜ %s' % b)
    return len(bad) + len(miss)



# 逐句看過沒問題的（自然連音、模型聽岔）：{代號: [聽成什麼…]}。看過一批沒問題就 other .9 ok 記起來，下次只列新的
OKAY = os.path.join(ROOT, 'tools', 'heard_ok.json')


def other(least=.9, keep=False):
    """整句的聲音聽起來更像「另一個字」，意思就變了的：was 念成 is、could 念成 can、has 念成 is。
    語音辨識聽成別的字、音標模型也覺得那個字比較像，兩邊都這樣才算。改法：tools/tts_fix.json 在那個字後面加逗號（What does, your friend like?）"""
    import difflib
    he, done, bad = json.load(open('C:/tmp/kaikou/tts/heard_en.json', encoding='utf-8')), json.load(open(OUT, encoding='utf-8')), []
    fine = json.load(open(OKAY, encoding='utf-8')) if os.path.exists(OKAY) else {}
    for h, x in E.items():
        if h not in he or h not in done:
            continue
        a, b = toks(x['text']), toks(re.sub(r'\d+', ' ', he[h]))
        if a == b or len(a) < 2:
            continue
        for t, i, j, k, l in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
            if t != 'replace' or j - i > 2 or l - k > 2 or not all(prons(w) for w in a[i:j] + b[k:l]):
                continue
            c = [min(best(' '.join(v), flat(y.split()))[0] for y in done[h]) for v in (a, a[:i] + b[k:l] + a[j:])]
            if c[1] <= c[0] - least and ' '.join(b[k:l]) not in fine.get(h, []):
                bad.append((' '.join(a[i:j]), ' '.join(b[k:l]), x['v'][6:9], h, x['text'], done[h][0]))
    print('聲音比較像另一個字的 %d 處' % len(bad))
    for r in bad:
        print('  %s → 聽起來像 %s ｜ %s %s ｜ %s ｜ %s' % r)
    if keep:
        fine = {h: w for h, w in fine.items() if h in E}
        for r in bad:
            fine[r[3]] = sorted({*fine.get(r[3], []), r[1]})
        json.dump(fine, open(OKAY, 'w', encoding='utf-8', newline=''), ensure_ascii=False, indent=0)
    return len(bad)


if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'hear':
        hear()
    elif c == 'show':
        show(float(sys.argv[2]) if len(sys.argv) > 2 else .75)
    elif c == 'other':
        other(float(sys.argv[2]) if len(sys.argv) > 2 else .9, 'ok' in sys.argv)
    else:
        sys.exit(1 if gate() else 0)
