# 考小判斷器：對的念法會不會被冤枉、故意念錯的那一拍抓不抓得到
import sys, json, os, random, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, torch
from multiprocessing import Pool
from train import Head, Set_, D
from gop import score
from ph import moras
def logits(pt, name):
    o = torch.load(f'C:/tmp/kaikou/pron/{pt}.pt', weights_only=False); a, b = o['span']; m = Head(b - a, len(o['voc']), o['hid']).cuda().eval(); m.load_state_dict(o['m'])
    j = json.load(open(D + name + '.json', encoding='utf-8')); f = np.memmap(D + name + '.f16', np.float16, 'r').reshape(-1, j['dim']); R = {}
    with torch.inference_mode():
        for k, p, at, n in j['ix']: R[k] = (p.split(), m(torch.from_numpy(f[at:at + n, a:b].astype(np.float32)).cuda()[None])[0].log_softmax(-1).cpu().numpy())
    return o['voc'], R
def job(a): z, y = a; return score(z.astype(np.float64), y)[:2]
def mora_scores(k, s):
    """每一拍取最差的那個音"""
    o = []; i = 0
    for c, p in moras(k): o.append(min(s[i:i + len(p)])); i += len(p)
    return o
def run(pt, tag='', nh=300, P=None):
    voc, R = logits(pt, 'ja_miss' + tag); id_ = {p: i for i, p in enumerate(voc)}; J = json.load(open('C:/tmp/kaikou/pron/miss/list.json', encoding='utf-8'))
    ks = [k for k in R]; out = P.map(job, [(R[k][1], [id_[p] for p in R[k][0]]) for k in ks], 16); ok = []; bad = {}; other = []
    for k, (s, h) in zip(ks, out):
        t, w, said, at = J[int(k)]; m = mora_scores(w, s)
        if t == '對的': ok += m
        else: bad.setdefault(t, []).append(m[at]); other += [v for i, v in enumerate(m) if abs(i - at) > 1]
    # 真人：聲音是對的，故意拿改過一拍的句子去比，那一拍應該要被抓出來
    voc, H = logits(pt, 'ja_test' + tag); random.seed(3); hk = list(H)[:nh]; ho = P.map(job, [(H[k][1], [id_[p] for p in H[k][0]]) for k in hk], 8); hs = [v for s, h in ho for v in s]
    swap = {'a': 'o', 'i': 'e', 'u': 'o', 'e': 'i', 'o': 'u', 'k': 'g', 'g': 'k', 't': 'd', 'd': 't', 's': 'sh', 'sh': 's', 'z': 's', 'b': 'p', 'p': 'b', 'r': 'd', 'n': 'r', 'm': 'n', 'ts': 's', 'ch': 'sh', 'h': 'f', 'f': 'h', 'j': 'sh', 'w': 'r', 'y': 'r'}; alt = []; al = []
    for k in hk:
        y = H[k][0]; c = [i for i, p in enumerate(y) if p in swap]
        for i in random.sample(c, min(2, len(c))): w = list(y); w[i] = swap[y[i]]; al.append((H[k][1], [id_[p] for p in w])); alt.append(i)
        c = [i for i in range(1, len(y)) if y[i - 1] in 'aiueo' and y[i] not in (':', 'cl', 'N')]          # 多一個長音、多一個小っ：沒念到就要抓得到
        for i in random.sample(c, min(1, len(c))): w = y[:i] + [random.choice([':', 'cl', 'N'])] + y[i:]; al.append((H[k][1], [id_[p] for p in w])); alt.append(i)
    ao = [s[i] for (s, h), i in zip(P.map(job, al, 8), alt)]
    ok, hs, ao, other = map(np.array, (ok, hs, ao, other)); B = np.concatenate([np.array(v) for v in bad.values()])
    line = [pt]
    for fa in (.02, .04):
        th = np.quantile(hs, fa); line.append(f'真人冤枉{fa * 100:.0f}%時：門檻{th:.1f} 合成冤枉{100 * (ok < th).mean():.1f}% 抓到念錯{100 * (B < th).mean():.0f}% 真人改字抓到{100 * (ao < th).mean():.0f}%')
    print(' | '.join(line)); th = np.quantile(hs, .03); print('    ', {k: f'{100 * (np.array(v) < th).mean():.0f}%/{len(v)}' for k, v in bad.items()}, flush=True)
    return dict(ok=ok, bad=bad, hs=hs, ao=ao)
if __name__ == '__main__':
    with Pool(12) as P:
        for pt in sys.argv[2:]: pickle.dump(run(pt, sys.argv[1] if sys.argv[1] != '-' else '', P=P), open(f'C:/tmp/kaikou/pron/ev_{pt}.pkl', 'wb'))
