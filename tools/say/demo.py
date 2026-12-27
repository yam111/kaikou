# 把課文的示範聲音解成 self.mjs 要的格式。用法：python tools/say/demo.py en 名稱 [new]   →  C:/tmp/kaikou/ear/en_名稱.f32、.json
#   先跑 test/phones.py（產生 ph_map.json）。new＝只做上一次沒考過的句子（音拆得跟上次一樣、聲音也沒換的就不用再考）
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
O, P = 'C:/tmp/kaikou/ear/', 'C:/tmp/kaikou/pron/'
lang, name = sys.argv[1:3]
M = json.load(open(P + 'ph_map.json', encoding='utf-8'))[lang]
seen = set()
if 'new' in sys.argv[3:]:
    for f in os.listdir(P):
        if f.startswith('cal_' + lang) and f.endswith('.json'):
            seen |= {(x[0], json.dumps(x[2])) for x in json.load(open(P + f, encoding='utf-8')) if x[2]}
todo = {}


def walk(x):
    if isinstance(x, dict):
        if isinstance(x.get('t'), str) and isinstance(x.get('a'), list) and x['t'] in M:
            for h in x['a'][:2]:
                if (h, json.dumps(M[x['t']])) not in seen:
                    todo[h] = x['t']
        for v in x.values():
            walk(v)
    elif isinstance(x, list):
        for y in x:
            walk(y)


for f in (lang, lang + '2', lang + '3'):
    p = os.path.join(ROOT, 'data', f + '.json')
    if os.path.exists(p):
        d = json.load(open(p, encoding='utf-8'))
        walk({k: d.get(k) for k in ('zero', 'man', 'levels')})


def wav(h):
    b = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(ROOT, 'audio', lang, h + '.mp3'), '-f', 'f32le', '-ac', '1', '-ar', '16000', '-'], capture_output=True, creationflags=0x08000000).stdout
    return np.frombuffer(b, np.float32)


ix, at = [], 0
with open(O + '%s_%s.f32' % (lang, name), 'wb') as f, ThreadPoolExecutor(6) as ex:
    for (h, t), y in zip(todo.items(), ex.map(wav, todo)):
        f.write(y.tobytes())
        ix.append([h, t, at, len(y)])
        at += len(y)
json.dump(ix, open(O + '%s_%s.json' % (lang, name), 'w', encoding='utf-8'), ensure_ascii=False)
print(lang, len(ix), '個聲音，%.0f 分鐘' % (at / 16000 / 60))
