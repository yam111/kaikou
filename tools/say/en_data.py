# 英文：有聲書真人錄音（LibriSpeech）＋中國腔英文（speechocean762，有專家逐音評分）→ 每句該念哪些音
import sys, json, io, re, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.stdout.reconfigure(encoding='utf-8')
import pyarrow.parquet as pq
import feat
H = 'C:/tmp/kaikou/human/'
D = {}
for l in open('C:/tmp/kaikou/cmudict.dict', encoding='utf-8'):
    p = l.split('#')[0].split()
    if p: D.setdefault(re.sub(r'\(\d+\)$', '', p[0]), []).append([re.sub(r'\d', '', x) for x in p[1:]])
SET = ['<b>', 'AA', 'AE', 'AH', 'AO', 'AW', 'AY', 'EH', 'ER', 'EY', 'IH', 'IY', 'OW', 'OY', 'UH', 'UW', 'B', 'CH', 'D', 'DH', 'F', 'G', 'HH', 'JH', 'K', 'L', 'M', 'N', 'NG', 'P', 'R', 'S', 'SH', 'T', 'TH', 'V', 'W', 'Y', 'Z', 'ZH']
json.dump(SET, open('C:/tmp/kaikou/pron/voc_en.json', 'w'))
def g2p(t):
    o = []
    for w in re.findall(r"[a-z']+", t.lower()):
        w = w.strip("'")
        if not w: continue
        if w not in D: return None
        o += D[w][0]
    return o
def libri(n):
    for i in ('0000', '0001'):
        f = pq.ParquetFile(H + f'libri_{i}.parquet')
        for b in f.iter_batches(64):
            for r in b.to_pylist():
                p = g2p(r['text'])
                if p and 5 <= len(p): yield r['id'], ' '.join(p), r['audio']['bytes']
                n -= 1
                if n <= 0: return
def ocean(split, good=False):
    for r in pq.read_table(H + {'train': 'oc_train', 'test': 'oc'}[split] + '.parquet').to_pylist():
        if good and not (r['accuracy'] >= 8 and min(min(w['phones-accuracy']) for w in r['words']) >= 1): continue
        p = [re.sub(r'\d', '', x) for w in r['words'] for x in w['phones']]
        if any(x not in SET for x in p): continue
        yield json.dumps({'a': r['accuracy'], 't': r['total'], 'f': r['fluency'], 'age': r['age'], 'sp': r['speaker'], 'w': [[w['text'], w['accuracy'], w['phones-accuracy']] for w in r['words']]}), ' '.join(p), r['audio']['bytes']
if __name__ == '__main__':
    aug = 'aug' in sys.argv; w = sys.argv[1]
    if w == 'libri': feat.run('en_libri' + ('_aug' if aug else ''), libri(int(sys.argv[2])), 'en', aug)
    else: feat.run('en_oc_' + w + ('_good' if 'good' in sys.argv else '') + ('_aug' if aug else ''), ocean(w, 'good' in sys.argv), 'en', aug)
