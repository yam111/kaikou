# 錄音 → 聽力模型中間層的特徵，存成一大塊。用法：feat.py ja train 9000 [aug]
import sys, tarfile, io, json, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from multiprocessing import Pool
H = 'C:/tmp/kaikou/human/'; O = 'C:/tmp/kaikou/pron/f/'
KEEP = [int(k) for k in os.environ.get('LAY', '2,3,5').split(',')]      # 要留哪幾層（enc.py 的順序：0 最後輸出、1..5 中間層）
def init(lang):
    global E, rng, sf, ta, torch, sig
    import soundfile as sf, torch, torchaudio.functional as ta
    torch.set_num_threads(1)
    from enc import Enc
    E = Enc(lang); rng = np.random.default_rng(os.getpid())
def augment(x):
    """手機收音會遇到的：回音、低音被削掉、旁邊有雜音、講快講慢"""
    from scipy.signal import lfilter, butter, fftconvolve
    r = rng.random()
    if r < .35:                                                          # 小房間的回音
        n = int(16000 * rng.uniform(.08, .3)); h = rng.standard_normal(n) * np.exp(-np.arange(n) / (n / rng.uniform(4, 8))) * rng.uniform(.05, .35); h[0] = 1; x = fftconvolve(x, h)[:len(x)]
    if rng.random() < .4: b, a = butter(2, rng.uniform(80, 300) / 8000, 'high'); x = lfilter(b, a, x)
    if rng.random() < .3: b, a = butter(2, rng.uniform(3400, 7000) / 8000, 'low'); x = lfilter(b, a, x)
    if rng.random() < .5:                                                # 冷氣、街上的底噪
        w = np.fft.rfft(rng.standard_normal(len(x))); f = np.maximum(np.arange(len(w)), 1) ** (-rng.uniform(0, 1)); z = np.fft.irfft(w * f, len(x)); s = np.sqrt((x ** 2).mean() / ((z ** 2).mean() + 1e-12)) * 10 ** (-rng.uniform(8, 30) / 20); x = x + z * s
    return x.astype(np.float32)
def one(a):
    from enc import piece
    b, aug = a
    x, r = sf.read(io.BytesIO(b), dtype='float32')
    if x.ndim > 1: x = x[:, 0]
    if r != 16000: x = ta.resample(torch.from_numpy(x), r, 16000).numpy()
    if aug: x = augment(x)
    y = piece(x, float(10 ** rng.uniform(-1.5, -.9)) if aug else .075, float(10 ** rng.uniform(-3.7, -2.5)) if aug else .00046, rng)
    if y is None or len(y) < 4800: return None
    o = E(y); T = min(len(o[k]) * (2 if k == 0 else 1) for k in KEEP)
    return np.concatenate([(np.repeat(o[k], 2, 0) if k == 0 else o[k])[:T] for k in KEEP], 1).astype(np.float16)
def ja(split, N, aug):
    lab = {o[0]: o for o in json.load(open(f'C:/tmp/kaikou/pron/lab_ja_{split}.json', encoding='utf-8')) if o[4] <= .12 * len(o[2])}
    tf = tarfile.open(H + {'train': 'train0', 'dev': 'dev0', 'test': 'test0'}[split] + '.tar'); n = 0
    for ti in tf:
        k = ti.name.split('/')[-1]
        if k in lab:
            yield k, ' '.join(lab[k][2]), tf.extractfile(ti).read(); n += 1
            if n >= N: return
def run(name, it, lang, aug):
    os.makedirs(O, exist_ok=True); t0 = time.time(); ix = []; at = 0; names = []
    f = open(O + name + '.f16', 'wb')
    def gen():
        for k, p, b in it: names.append((k, p)); yield b, aug
    with Pool(10, init, (lang,)) as P:
        for i, z in enumerate(P.imap(one, gen(), 8)):
            if z is None: continue
            f.write(z.tobytes()); ix.append([*names[i], at, len(z)]); at += len(z)
    f.close(); json.dump({'dim': z.shape[1] if z is not None else 0, 'keep': KEEP, 'ix': ix}, open(O + name + '.json', 'w', encoding='utf-8'), ensure_ascii=False)
    print(name, len(ix), '句', round(at / 50 / 3600, 2), '小時，花', round(time.time() - t0), '秒', flush=True)
if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    lang, split, N, aug = sys.argv[1], sys.argv[2], int(sys.argv[3]), len(sys.argv) > 4 and sys.argv[4] == 'aug'
    run(f'{lang}_{split}{"_aug" if aug else ""}{os.environ.get("TAG", "")}', ja(split, N, aug), lang, aug)
