# 考題：故意念錯一個音的日文（合成語音照著錯的假名念）
import sys, json, random, re, asyncio, os
sys.stdout.reconfigure(encoding='utf-8'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ph import moras, kata, SET
sys.path.append('C:/tmp/lang_method/venv/Lib/site-packages')
random.seed(5)
d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'ja.json'), encoding='utf-8'))
S = {}
def rd(t): return re.sub(r'[一-鿿々〆ヶ〇0-9０-９A-Za-z\-]+\[([ぁ-んァ-ヶー]+)\]', r'\1', re.sub('[<>]', '', t))
def spoken(t):
    o = ''
    for w in rd(t).split(): b = re.sub(r'[、。？！?!…]', '', w); o += {'は': 'わ', 'を': 'お', 'へ': 'え'}.get(b, 'こんにちわ' if b == 'こんにちは' else b)
    return kata(o)
for l in d['zero']:
    for s in l['steps']:
        for x in ([s] if s.get('t') else []) + s.get('items', []) + s.get('lines', []):
            if x.get('t'): S.setdefault(spoken(x['t']), rd(x['t']))
for l in d['levels']:
    for k in l['say']:
        for x in k['s']: S.setdefault(spoken(x['t']), rd(x['t']))
S = [k for k in S if re.fullmatch('[ァ-ヶー]+', k) and 3 <= len(k) <= 22]; random.shuffle(S)
VO = {'カ': 'ガ', 'キ': 'ギ', 'ク': 'グ', 'ケ': 'ゲ', 'コ': 'ゴ', 'タ': 'ダ', 'テ': 'デ', 'ト': 'ド', 'パ': 'バ', 'ピ': 'ビ', 'プ': 'ブ', 'ポ': 'ボ'}; VO.update({v: k for k, v in list(VO.items())}); VO.update({'ザ': 'サ', 'ズ': 'ス', 'ゼ': 'セ', 'ゾ': 'ソ', 'ジ': 'シ'})
VW = {'ウ段→オ段': dict(zip('クスツヌムルグズ', 'コソトノモロゴゾ')), 'エ段→イ段': dict(zip('ケテネヘメレ', 'キチニヒミリ')), 'オ段→ウ段': dict(zip('コソトノモロ', 'クスツヌムル'))}
OT = {'ラ': 'ダ', 'リ': 'ニ', 'ル': 'ヌ', 'レ': 'デ', 'ロ': 'ノ', 'ツ': 'ス', 'チ': 'シ', 'シ': 'ス', 'フ': 'ホ', 'ヒ': 'シ', 'ナ': 'ラ', 'ニ': 'リ'}
def bad(k):
    """回傳 [(種類, 錯的念法, 哪一拍)]"""
    M = moras(k); at = 0; o = []
    for i, (c, p) in enumerate(M):
        a, b = k[:at], k[at + len(c):]; at += len(c)
        if p == [':']: o.append(('長音沒拉長', a + b, i))
        if p == ['cl']: o.append(('漏了小っ', a + b, i))
        if p == ['N']: o.append(('漏了ん', a + b, i))
        if c in VO: o.append(('清濁音弄反', a + VO[c] + b, i))
        for n, m in VW.items():
            if c in m: o.append((n, a + m[c] + b, i))
        if c in OT: o.append(('子音念成別的', a + OT[c] + b, i))
        if 0 < i < len(M) - 1 and len(M) > 4 and p[0] not in (':', 'cl', 'N'): o.append(('漏一個音', a + b, i))
    return o
J = []; cnt = {}
for k in S:
    J.append(['對的', k, k, -1])
    c = [x for x in bad(k) if moras(x[1]) != moras(k)]; random.shuffle(c); c.sort(key=lambda x: cnt.get(x[0], 0))
    for n, w, i in c[:3]: cnt[n] = cnt.get(n, 0) + 1; J.append([n, k, w, i])
J = J[:2400]; print(len(J), cnt)
import edge_tts
OUT = 'C:/tmp/kaikou/pron/miss/'; os.makedirs(OUT, exist_ok=True)
V = ['ja-JP-NanamiNeural', 'ja-JP-KeitaNeural']
async def main():
    sem = asyncio.Semaphore(8)
    async def go(i, j):
        f = f'{OUT}{i:04d}.mp3'
        if os.path.exists(f) and os.path.getsize(f) > 500: return
        async with sem:
            for t in range(5):
                try: await edge_tts.Communicate(j[2] + '。', V[i % 2], rate='-10%').save(f); return
                except Exception as e: await asyncio.sleep(2 * (t + 1))
    await asyncio.gather(*[go(i, j) for i, j in enumerate(J)])
asyncio.run(main()); json.dump(J, open(OUT + 'list.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('做好', sum(os.path.exists(f'{OUT}{i:04d}.mp3') for i in range(len(J))))
