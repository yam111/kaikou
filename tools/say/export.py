# 小判斷器 → onnx（手機用），順便看分數落在哪裡
import sys, json, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.stdout.reconfigure(encoding='utf-8')
import numpy as np, torch, onnx, onnxruntime as ort, os
from train import Head, D
from multiprocessing import Pool
import ev
def exp(pt, lang):
    o = torch.load(f'C:/tmp/kaikou/pron/{pt}.pt', weights_only=False); m = Head(384, len(o['voc']), o['hid']).eval(); m.load_state_dict(o['m'])
    class W(torch.nn.Module):
        def __init__(s): super().__init__(); s.m = m
        def forward(s, x): return s.m(x).log_softmax(-1)
    f = f'C:/tmp/kaikou/pron/{lang}-say.onnx'; x = torch.randn(1, 77, 384); m.eval()
    torch.onnx.export(W(), x, f, input_names=['x'], output_names=['z'], dynamic_axes={'x': {1: 'T'}, 'z': {1: 'T'}}, opset_version=13, dynamo=False)
    s = ort.InferenceSession(f, providers=['CPUExecutionProvider']); d = np.abs(s.run(None, {'x': x.numpy()})[0] - W().eval()(x).detach().numpy()).max(); print(f, os.path.getsize(f), '誤差', d, {n.op_type for n in onnx.load(f).graph.node})
if __name__ == '__main__':
    exp('ja_h128', 'ja'); exp('en_g128', 'en'); sg = lambda s, c, w: 1 / (1 + np.exp(-(np.asarray(s) - c) / w))
    with Pool(12) as P:
        for lang, pt, sets in (('ja', 'ja_h128', ('ja_test', 'ja_test_aug', 'ja_miss', 'ja_miss_n')), ('en', 'en_g128', ('en_libri', 'en_oc_test'))):
            for n in sets:
                voc, R = ev.logits(pt, n); id_ = {p: i for i, p in enumerate(voc)}; ks = list(R)[:700] if 'miss' not in n else list(R)
                out = P.map(ev.job, [(R[k][1], [id_[p] for p in R[k][0]]) for k in ks], 8)
                if 'miss' in n:
                    J = json.load(open('C:/tmp/kaikou/pron/miss/list.json', encoding='utf-8')); a = [sg(s, -3, 1.5).mean() * 100 for k, (s, h) in zip(ks, out) if J[int(k)][3] < 0]; b = [sg(s, -3, 1.5).mean() * 100 for k, (s, h) in zip(ks, out) if J[int(k)][3] >= 0]
                    print(n, '念對的 平均 %.0f，最低一成 %.0f｜念錯一個音的 平均 %.0f，最高一成 %.0f' % (np.mean(a), np.quantile(a, .1), np.mean(b), np.quantile(b, .9)))
                else: 
                    for c, w in ((-3, 1.5), (-4, 2)): a = [sg(s, c, w).mean() * 100 for s, h in out]; print(n, (c, w), '平均 %.0f，最低一成 %.0f，中間 %.0f' % (np.mean(a), np.quantile(a, .1), np.median(a)), flush=True)
