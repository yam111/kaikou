# 聽力模型多拿幾個中間層出來（權重一個字都沒改），給「哪個音沒念準」的小判斷器用
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, onnx, onnxruntime as ort
from onnx import helper, TensorProto
from proto import fbank, sess
A = 'C:/tmp/kaikou/asr/'
P = {'ja': A + 'rz/encoder-epoch-35-avg-1.int8.onnx', 'en': A + 'gs/encoder-epoch-30-avg-1.int8.onnx'}
TAPS = ['/encoder/0/layers.1/bypass/Add_output_0', '/encoder/1/out_combiner/Add_output_0', '/encoder/2/out_combiner/Add_output_0', '/encoder/3/out_combiner/Add_output_0', '/encoder/Concat_6_output_0']
def tapped(lang):
    out = f'C:/tmp/kaikou/pron/{lang}_tap.onnx'
    if not os.path.exists(out):
        m = onnx.load(P[lang])
        for t in TAPS: m.graph.output.append(helper.make_tensor_value_info(t, TensorProto.FLOAT, None))
        onnx.save(m, out)
    return out
def level(x):
    n = len(x) // 160
    return 10 * np.log10((x[:n * 160].reshape(n, 160).astype(np.float64) ** 2).mean(1) + 1e-10)
def voiced(db, gap=24):
    """跟 js/hear.js 的 voiced 一樣"""
    if len(db) < 12: return []
    m = np.array([db[max(0, i - 2):i + 3].mean() for i in range(len(db))]); q = np.sort(m)
    low = max(q[int(len(q) * .1)], -72); top = q[int(len(q) * .985)]; th = low + min(14, max(5, (top - low) * .35)); out = []
    if top - low < 7 or top < -62: return []
    a = -1
    for i in range(len(m) + 1):
        if i < len(m) and m[i] > th:
            if a < 0: a = i
        elif a >= 0:
            if out and a - out[-1][1] < gap: out[-1][1] = i; out[-1][2] = max(out[-1][2], i - a)
            else: out.append([a, i, i - a])
            a = -1
    return [(r[0], r[1]) for r in out if r[2] >= 10]
RNG = np.random.default_rng(0)
def piece(x, loud=.075, sand=.00046, rng=RNG, pad=3200):
    """講話的那一段切出來、調到一樣大聲、加一點沙沙聲：跟 js/hear.js 的 piece 一樣"""
    rs = voiced(level(x))
    if not rs: return None
    db = level(x); k = np.concatenate([db[a:b] for a, b in rs]); rms = np.sqrt((10 ** (k / 10)).mean() + 1e-12); g = min(loud / rms, 40)
    y = x[max(0, rs[0][0] * 160 - pad):min(len(x), rs[-1][1] * 160 + pad)] * g
    return (np.clip(y, -1, 1) + (rng.random(len(y)) - .5) * sand * np.sqrt(12)).astype(np.float32)
class Enc:
    def __init__(s, lang, th=1): s.s = sess(tapped(lang), th)
    def __call__(s, y):
        f = fbank(y); o = s.s.run(None, {'x': f[None], 'x_lens': np.array([len(f)], np.int64)})
        return [o[0][0, :o[1][0]]] + [a[:, 0] for a in o[2:]]
if __name__ == '__main__':
    import soundfile as sf, time
    x, r = sf.read(A + 'rz/test_ja_1.wav', dtype='float32'); x = x if x.ndim == 1 else x[:, 0]
    import torchaudio, torch
    x = torchaudio.functional.resample(torch.from_numpy(x), r, 16000).numpy()
    for lang in ('ja', 'en'):
        e = Enc(lang); y = piece(x); t = time.time(); o = e(y); print(lang, len(y) / 16000, '秒', [a.shape for a in o], '花', round(time.time() - t, 2))
