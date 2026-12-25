# 語音辨識的模型 → ear/：三個模型、字表、一小段「はい」包成一包，壓縮、切成小塊，手機第一次打開時下載。
# 用法：python tools/ear.py [模型放哪裡，預設 C:/tmp/kaikou/asr]。沒有的檔案會自己去下載。
import base64, glob, gzip, hashlib, json, os, subprocess, sys, urllib.request
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
SRC = (sys.argv + ['C:/tmp/kaikou/asr'])[1]
HF = 'https://huggingface.co/%s/resolve/main/%s'
M = {
    # ReazonSpeech（日文、英文都會），Apache 2.0
    'ja': ('rz', 'csukuangfj/reazonspeech-k2-v2-ja-en', ['encoder-epoch-35-avg-1.int8.onnx', 'decoder-epoch-35-avg-1.int8.onnx', 'joiner-epoch-35-avg-1.int8.onnx', 'tokens.txt'], 2000),
    # icefall GigaSpeech zipformer，Apache 2.0
    'en': ('gs', 'k2-fsa/sherpa-onnx-zipformer-gigaspeech-2023-12-12', ['encoder-epoch-30-avg-1.int8.onnx', 'decoder-epoch-30-avg-1.onnx', 'joiner-epoch-30-avg-1.int8.onnx', 'tokens.txt'], 500),
}
ORT = ('1.18.0', 'esm/ort.wasm.min.js', 'ort-wasm-simd.wasm')                 # onnxruntime-web，MIT。1.19 以後要一次佔 4GB 的位置，iPhone 會拒絕
PART = 12 << 20
CP = [*range(288, 306), *range(308, 319), *range(321, 329), *range(330, 383), *range(384, 423)]
BYTE = {(chr(256 + b) if b < 32 else chr(b) if b < 127 else chr(CP[b - 127])): b for b in range(256)}


def get(path, url):
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        print('下載', url)
        urllib.request.urlretrieve(url, path + '.tmp')
        os.replace(path + '.tmp', path)
    return open(path, 'rb').read()


def tokens(txt, n):
    """每個字寫成一串位元組（latin-1），空白＝一個字的開頭"""
    out = ['<%d>' % i for i in range(n)]
    for l in txt.decode('utf-8').split('\n'):
        t, _, i = l.rpartition(' ')
        if t and 3 <= int(i) < n:
            out[int(i)] = ''.join(' ' if c in '▁⁇' else chr(BYTE[c]) if n > 1000 else c for c in t)
    return out


def split(name, raw):
    z = gzip.compress(raw, 9, mtime=0)
    parts = []
    for i in range(0, len(z), PART):
        b = z[i:i + PART]
        f = 'ear/%s-%s.bin' % (name, hashlib.sha1(b).hexdigest()[:10])
        open(f, 'wb').write(b)
        parts.append([f, len(b)])
    return parts, len(z)


os.makedirs('ear', exist_ok=True)
for f in glob.glob('ear/*.bin'):
    os.remove(f)
npm = 'https://cdn.jsdelivr.net/npm/onnxruntime-web@%s/dist/' % ORT[0]
js = get(SRC + '/../ortweb/%s/package/dist/%s' % (ORT[0], ORT[1]), npm + ORT[1])
open('ear/ort.js', 'wb').write(js.split(b'\n//# sourceMappingURL')[0] + b'\n')
wasm = get(SRC + '/../ortweb/%s/package/dist/%s' % (ORT[0], ORT[2]), npm + ORT[2])
run, rz = split('ort', wasm)
d = json.load(open('data/ja.json', encoding='utf-8'))
hai = next(s['a'][0] for l in d['zero'] for s in l['steps'] if s['k'] == 'block' and s['t'] == 'はい')
x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', 'audio/ja/%s.mp3' % hai, '-f', 'f32le', '-ac', '1', '-ar', '16000', '-'], capture_output=True).stdout, np.float32)
on = np.where(np.abs(x) > .02)[0]
x = x[max(0, on[0] - 800):on[-1] + 1600]
x = x * .075 / np.sqrt(np.mean(x[np.abs(x) > .02] ** 2))
for lang, (dir_, repo, files, n) in M.items():
    b = [get('%s/%s/%s' % (SRC, dir_, f), HF % (repo, f)) for f in files]
    raw, at = b'', {}
    for k, v in zip(('enc', 'dec', 'joi'), b):
        raw += b'\0' * (-len(raw) % 16)
        at[k] = [len(raw), len(v)]
        raw += v
    parts, z = split(lang, raw)
    o = {'raw': len(raw), 'size': z + rz, 'at': at, 'parts': parts, 'run': {'raw': len(wasm), 'parts': run}, 'tok': tokens(b[3], n)}
    if lang == 'ja':
        o['lead'] = base64.b64encode((x * 32767).clip(-32768, 32767).astype('<i2').tobytes()).decode()
    json.dump(o, open('ear/%s.json' % lang, 'w', encoding='utf-8', newline='\n'), ensure_ascii=True, separators=(',', ':'))
    print(lang, '原本 %.1f MB，下載 %.1f MB，%d 塊' % (len(raw) / 1e6, (z + rz) / 1e6, len(parts) + len(run)))
