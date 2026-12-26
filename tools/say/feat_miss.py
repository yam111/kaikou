# 考題的聲音 → 特徵
import sys, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.stdout.reconfigure(encoding='utf-8')
import feat
from ph import moras
def it(lst, d, lang):
    for i, j in enumerate(lst):
        f = f'{d}{i:04d}.mp3'
        if os.path.exists(f): yield f'{i}', ' '.join(p for m in moras(j[1]) for p in m[1]) if lang == 'ja' else j[4], open(f, 'rb').read()
if __name__ == '__main__':
    d = 'C:/tmp/kaikou/pron/miss/'; feat.run("ja_miss" + os.environ.get("TAG", ""), it(json.load(open(d + "list.json", encoding="utf-8")), d, "ja"), "ja", bool(os.environ.get("AUG")))
