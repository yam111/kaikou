# 小判斷器：聽力模型的中間層 → 每 0.02 秒是哪個音（CTC）。用法 train.py ja 名稱 層數起訖 訓練檔… -- 驗證檔
import sys, json, math, time, os
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
sys.stdout.reconfigure(encoding='utf-8'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
D = 'C:/tmp/kaikou/pron/f/'
class Head(nn.Module):
    def __init__(s, d, v, h=256, k=5):
        super().__init__(); s.n = nn.LayerNorm(d); s.i = nn.Linear(d, h); s.c1 = nn.Conv1d(h, h, k, padding=k // 2, groups=1); s.n1 = nn.LayerNorm(h); s.c2 = nn.Conv1d(h, h, k, padding=k // 2); s.n2 = nn.LayerNorm(h); s.o = nn.Linear(h, v); s.d = nn.Dropout(.15)
    def forward(s, x):
        x = F.gelu(s.i(s.n(x))); x = s.d(x)
        x = x + F.gelu(s.c1(s.n1(x).transpose(1, 2)).transpose(1, 2)); x = s.d(x)
        x = x + F.gelu(s.c2(s.n2(x).transpose(1, 2)).transpose(1, 2)); return s.o(s.d(x))
class Set_:
    def __init__(s, name, voc):
        j = json.load(open(D + name + '.json', encoding='utf-8')); s.dim = j['dim']; s.ix = []; id_ = {p: i for i, p in enumerate(voc)}
        s.f = np.memmap(D + name + '.f16', np.float16, 'r').reshape(-1, s.dim)
        for k, p, a, n in j['ix']:
            y = [id_[q] for q in p.split() if q in id_]; rep = sum(y[i] == y[i - 1] for i in range(1, len(y)))
            if len(y) >= 2 and n >= len(y) + rep + 2: s.ix.append((a, n, y, k))
def batches(sets, bs, rng, span):
    al = [(s, *r) for s in sets for r in s.ix]; al.sort(key=lambda r: r[2]); bl = [al[i:i + bs] for i in range(0, len(al), bs)]
    if rng is not None: rng.shuffle(bl)
    for b in bl:
        T = max(r[2] for r in b); X = np.zeros((len(b), T, span[1] - span[0]), np.float32)
        for i, (s, a, n, y, k) in enumerate(b): X[i, :n] = s.f[a:a + n, span[0]:span[1]]
        yield torch.from_numpy(X), torch.tensor([r[2] for r in b]), torch.tensor([q for r in b for q in r[3]]), torch.tensor([len(r[3]) for r in b]), b
def greedy(z):
    o = z.argmax(-1).tolist(); return [k for i, k in enumerate(o) if k and (i == 0 or o[i - 1] != k)]
def evalu(m, S, span):
    from ph import edit
    m.eval(); E = W = 0
    with torch.inference_mode():
        for X, n, Y, L, b in batches([S], 64, None, span):
            Z = m(X.cuda()).float().cpu()
            for i, r in enumerate(b): g = greedy(Z[i, :r[2]]); E += edit(r[3], g); W += len(r[3])
    m.train(); return E / W
if __name__ == '__main__':
    lang, name = sys.argv[1:3]; span = [int(v) for v in sys.argv[3].split(':')]; r = sys.argv[4:]; k = r.index('--')
    voc = json.load(open(f'C:/tmp/kaikou/pron/voc_{lang}.json'))
    tr = [Set_(n, voc) for n in r[:k]]; te = Set_(r[k + 1], voc); ep = int(os.environ.get('EP', '14')); rng = np.random.default_rng(0)
    m = Head(span[1] - span[0], len(voc), int(os.environ.get('HID', '256'))).cuda(); print(name, '參數', sum(p.numel() for p in m.parameters()), '訓練', sum(len(s.ix) for s in tr), '句', flush=True)
    n_b = sum(math.ceil(len(s.ix)) for s in tr) // 32 + 1; opt = torch.optim.AdamW(m.parameters(), 2e-3, weight_decay=.02); sch = torch.optim.lr_scheduler.OneCycleLR(opt, 3e-3, total_steps=n_b * ep + 10, pct_start=.1)
    for e in range(ep):
        t0 = time.time(); tot = c = 0
        for X, n, Y, L, b in batches(tr, 32, rng, span):
            X = X.cuda(non_blocking=True)
            if rng.random() < .7:                                        # 隨機蓋掉幾段，不要只靠前後文猜
                for _ in range(2): t = rng.integers(0, X.shape[1]); X[:, t:t + rng.integers(1, 8)] = 0
            z = m(X).log_softmax(-1).transpose(0, 1).float(); l = F.ctc_loss(z, Y.cuda(), n.cuda(), L.cuda(), zero_infinity=True)
            opt.zero_grad(); l.backward(); nn.utils.clip_grad_norm_(m.parameters(), 5); opt.step(); sch.step(); tot += l.item(); c += 1
        if e % 3 == 2 or e == ep - 1: print(f'  第{e + 1}輪 loss {tot / c:.3f} 聽錯音 {100 * evalu(m, te, span):.1f}% {time.time() - t0:.0f}秒', flush=True)
    torch.save({'m': m.state_dict(), 'span': span, 'voc': voc, 'hid': int(os.environ.get('HID', '256'))}, f'C:/tmp/kaikou/pron/{name}.pt')
