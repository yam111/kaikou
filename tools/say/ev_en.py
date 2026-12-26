# 英文：判斷器給的分數，跟五位專家的評分像不像
import sys, os, json, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.stdout.reconfigure(encoding='utf-8')
import numpy as np
from multiprocessing import Pool
import ev
def run(pt, name, P):
    voc, R = ev.logits(pt, name); id_ = {p: i for i, p in enumerate(voc)}; ks = list(R)
    out = P.map(ev.job, [(R[k][1], [id_[p] for p in R[k][0]]) for k in ks], 16); rows = []
    for k, (s, h) in zip(ks, out): rows.append((json.loads(k), R[k][0], np.array(s), [voc[x] for x in h]))
    return rows
def auc(pos, neg):
    from numpy import argsort
    a = np.concatenate([pos, neg]); r = np.empty(len(a)); r[a.argsort()] = np.arange(1, len(a) + 1); return (r[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / len(pos) / len(neg)
sg = lambda s, c, w: 1 / (1 + np.exp(-(s - c) / w))
def feats(rows, c, w):
    ph = []; wd = []; ut = []
    for m, p, s, h in rows:
        v = sg(s, c, w); i = 0; ws = []
        for t, a, pa in m['w']:
            q = v[i:i + len(pa)]; i += len(pa); ph += list(zip(pa, q)); ws.append(q.mean()); wd.append((a, q.mean(), q.min()))
        ut.append((m['a'], m['t'], np.mean(ws), v.mean(), np.mean(np.minimum(ws, 1))))
    return np.array(ph), np.array(wd), np.array(ut)
if __name__ == '__main__':
    with Pool(12) as P:
        for pt in sys.argv[1:]:
            tr, te = run(pt, 'en_oc_train', P), run(pt, 'en_oc_test', P); pickle.dump((tr, te), open(f'C:/tmp/kaikou/pron/ev_{pt}.pkl', 'wb'))
            best = max(((np.corrcoef(feats(tr, c, w)[2][:, 0], feats(tr, c, w)[2][:, 3])[0, 1], c, w) for c in (-8, -6, -4, -2, 0, 2) for w in (1, 2, 3, 5)), key=lambda x: x[0]); ph, wd, ut = feats(te, best[1], best[2])
            s = np.concatenate([r[2] for r in te]); pa = np.concatenate([[a for w in r[0]['w'] for a in w[2]] for r in te])
            print(pt, '設定', best, '｜逐音相關 %.2f，念錯(0分)對念對(2分)的分辨 AUC %.3f｜單字相關 %.2f｜整句準確度相關 %.2f 總分相關 %.2f' % (np.corrcoef(ph.T)[0, 1], auc(s[pa >= 1.8], s[pa <= .5]), np.corrcoef(wd[:, 0], wd[:, 1])[0, 1], np.corrcoef(ut[:, 0], ut[:, 3])[0, 1], np.corrcoef(ut[:, 1], ut[:, 3])[0, 1]))
            for th in (-6, -4, -2, 0): print('   門檻', th, '念對的被冤枉 %.1f%%，念錯的抓到 %.0f%%，普通(1分)被標 %.0f%%' % (100 * (s[pa >= 1.8] < th).mean(), 100 * (s[pa <= .5] < th).mean(), 100 * (s[(pa > .5) & (pa < 1.5)] < th).mean()))
            ut = feats(te, best[1], best[2])[2]
            print('   專家總分 → 我們的平均', {t: '%.0f (%d句)' % (100 * ut[ut[:, 1] == t, 3].mean(), (ut[:, 1] == t).sum()) for t in range(2, 11) if (ut[:, 1] == t).any()}, flush=True)
