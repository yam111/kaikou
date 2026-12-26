# 日文真人錄音 → 每一句真的念了哪些音（老師模型聽的），跟照字典該念的比一比
import sys, os, tarfile, io, json, csv, re
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.append('C:/tmp/lang_method/venv/Lib/site-packages')
import numpy as np, soundfile as sf, torch, torchaudio
import fugashi
from ph import moras, fold, edit, kata
from enc import piece
from transformers import HubertForCTC
split = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 10**9
H = 'C:/tmp/kaikou/human/'
tag = fugashi.Tagger()
def canon(t):
    o = ''
    for w in tag(t):
        if re.fullmatch(r'[\s、。，．,.!?！？…・「」『』（）()〜～:：;；"“”‥―ー\-]+', w.surface): continue
        p = getattr(w.feature, 'pron', None)
        if not p or p == '*': p = kata(w.surface)
        if not re.fullmatch(r'[ァ-ヶー]+', p): return None
        o += p
    return o
T = {r['path']: r['sentence'] for r in csv.DictReader(open(H + f'tsv/{split}.tsv', encoding='utf-8'), delimiter='\t', quoting=csv.QUOTE_NONE)}
voc = {v: k for k, v in json.load(open('C:/tmp/kaikou/model_ph/vocab.json')).items()}
m = HubertForCTC.from_pretrained('C:/tmp/kaikou/model_ph').cuda().eval()
out = []; buf = []; rng = np.random.default_rng(1); full = 0
WAYS = ((.05, .005, 8000), (.05, .01, 16000), (.1, .02, 16000), (.05, .003, 16000))
def hear(y):
    r = np.sqrt((y ** 2).mean()) + 1e-9
    return y, r
def one(y, want):
    best = (99, [])
    for g, n, pad in WAYS:
        z = np.concatenate([np.zeros(pad), y * (g / (np.sqrt((y ** 2).mean()) + 1e-9)), np.zeros(pad)]); z += rng.standard_normal(len(z)) * n
        with torch.inference_mode(): ids = m(torch.from_numpy(z.astype(np.float32)).cuda()[None]).logits[0].argmax(-1).tolist()
        got = fold([voc[k] for j, k in enumerate(ids) if k > 3 and (j == 0 or ids[j - 1] != k)]); d = edit(want, got)
        if d < best[0]: best = (d, got)
        if d <= .06 * len(want): break
    return best
def flush():
    global full
    for n, c, y in buf:
        want = [p for x in moras(c) for p in x[1]]; d, got = one(y, want); full += d == 0
        out.append([n, c, want, got, d, round(len(y) / 16000, 2)])
    buf.clear()
tf = tarfile.open(H + {'train': 'train0', 'dev': 'dev0', 'test': 'test0'}[split] + '.tar')
for ti in tf:
    if not ti.name.endswith('.mp3'): continue
    n = ti.name.split('/')[-1]; t = T.get(n)
    if not t: continue
    c = canon(t)
    if not c or len(c) < 2 or len(c) > 45: continue
    x, r = sf.read(io.BytesIO(tf.extractfile(ti).read()), dtype='float32')
    if x.ndim > 1: x = x[:, 0]
    if r != 16000: x = torchaudio.functional.resample(torch.from_numpy(x), r, 16000).numpy()
    y = piece(x, .05, 0, rng)
    if y is None or len(y) < 4800 or len(y) > 16000 * 9: continue
    buf.append((n, c, y))
    if len(buf) >= 24: flush()
    if len(out) >= N: break
flush()
json.dump(out, open(f'C:/tmp/kaikou/pron/lab_ja_{split}.json', 'w', encoding='utf-8'), ensure_ascii=False)
E = sum(o[4] for o in out); W = sum(len(o[2]) for o in out)
ok = [o for o in out if o[4] <= .12 * len(o[2])]
print(split, '能用', len(ok), '句', round(sum(o[5] for o in ok) / 3600, 2), '小時')
print(split, len(out), '句', round(sum(o[5] for o in out) / 3600, 2), '小時；老師跟字典差', round(100 * E / W, 1), '%；完全一樣', full, '句')
for o in out[:6]: print(o[1], ' '.join(o[2]), '|', ' '.join(o[3]))
