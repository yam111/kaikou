# 英文單字的 KK 音標（台灣學校教的那套）：從 CMU 發音字典轉。用法：python tools/kk.py [cmudict 檔]
import json, os, re, sys, urllib.request
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = 'C:/tmp/kaikou/cmudict.dict'
URL = 'https://raw.githubusercontent.com/cmusphinx/cmudict/master/cmudict.dict'
V = {'AA': 'ɑ', 'AE': 'æ', 'AO': 'ɔ', 'AW': 'aʊ', 'AY': 'aɪ', 'EH': 'ɛ', 'EY': 'e', 'IH': 'ɪ', 'IY': 'i', 'OW': 'o', 'OY': 'ɔɪ', 'UH': 'ʊ', 'UW': 'u'}
K = {'B': 'b', 'CH': 'tʃ', 'D': 'd', 'DH': 'ð', 'F': 'f', 'G': 'g', 'HH': 'h', 'JH': 'dʒ', 'K': 'k', 'L': 'l', 'M': 'm', 'N': 'n', 'NG': 'ŋ', 'P': 'p', 'R': 'r', 'S': 's', 'SH': 'ʃ', 'T': 't', 'TH': 'θ', 'V': 'v', 'W': 'w', 'Y': 'j', 'Z': 'z', 'ZH': 'ʒ'}
# 可以放在一起當字首的子音，重音記號要標在它們前面
ONSET = {(), *((k,) for k in K if k != 'NG'), *((a, b) for a in ('P', 'B', 'K', 'G', 'F') for b in ('L', 'R')), ('T', 'R'), ('D', 'R'), ('TH', 'R'), ('SH', 'R'), ('S', 'L'), ('S', 'W'), ('T', 'W'), ('K', 'W'), ('S', 'P'), ('S', 'T'), ('S', 'K'), ('S', 'M'), ('S', 'N'),
         ('S', 'P', 'R'), ('S', 'T', 'R'), ('S', 'K', 'R'), ('S', 'P', 'L'), ('S', 'K', 'W'), ('S', 'K', 'Y'), ('M', 'Y'), ('F', 'Y'), ('K', 'Y'), ('B', 'Y'), ('P', 'Y'), ('HH', 'Y')}


def kk(ph):
    syl = [i for i, p in enumerate(ph) if p[-1].isdigit()]
    mark = {}
    if len(syl) > 1:
        for n, i in enumerate(syl):
            if ph[i][-1] in '12':
                j = i
                lo = syl[n - 1] + 1 if n else 0
                while j > lo and tuple(ph[j - 1:i]) in ONSET:
                    j -= 1
                if n == 0:
                    j = 0
                mark[j] = {'1': 'ˋ', '2': 'ˏ'}[ph[i][-1]]
    out = ''
    for i, p in enumerate(ph):
        out += mark.get(i, '')
        if p[-1].isdigit():
            b, s = p[:-1], p[-1]
            out += {'AH': 'ə' if s == '0' else 'ʌ', 'ER': 'ɚ' if s == '0' else 'ɝ'}.get(b) or V[b]
        else:
            out += K[p]
    return out


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    if not os.path.exists(SRC):
        req = urllib.request.Request(URL, headers={'User-Agent': 'curl/8'})
        open(SRC, 'wb').write(urllib.request.urlopen(req, timeout=60).read())
    d = {}
    for l in open(SRC, encoding='utf-8'):
        p = l.split('#')[0].split()
        if p and '(' not in p[0]:
            d[p[0]] = p[1:]
    data = json.load(open(os.path.join(ROOT, 'data', 'en.json'), encoding='utf-8'))
    ws = set()

    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k == 't' and isinstance(v, str):
                    ws.update(re.findall(r"[a-z]+(?:'[a-z]+)*", re.sub(r'[<>]', '', v).lower().replace('’', "'")))
                else:
                    walk(v)
        elif isinstance(x, list):
            for y in x:
                walk(y)
    walk(data)
    for k in list(data['common']) + [w for l in data['levels'] for w in l['word']]:
        ws.update(re.findall(r"[a-z]+(?:'[a-z]+)*", k.lower()))
    fix = {'a': 'ə', 'the': 'ðə', 'an': 'ən', 'and': 'ænd', 'to': 'tu', 'of': 'əv', 'for': 'fɔr', 'excuse': 'ɪkˋskjuz', 'use': 'juz', 'live': 'lɪv', 'read': 'rid', 'close': 'kloz', 'coffee': 'ˋkɔfi',
           'wifi': 'ˋwaɪˏfaɪ', 'fi': 'faɪ', 'wi': 'waɪ', 'pop': 'pɑp', 'k': 'ke', 'unsweetened': 'ʌnˋswitn̩d', 'minibar': 'ˋmɪnɪˏbɑr', 'lowercase': 'ˋloɚˏkes', 'ramen': 'ˋrɑmən', 'aids': 'edz'}
    out = {w: fix.get(w) or kk(d[w]) for w in sorted(ws) if w in d or w in fix}
    for w in ws:                                                  # shirt's：原字加 s 的音
        if w not in out and w.endswith("'s") and w[:-2] in d:
            e = d[w[:-2]][-1]
            out[w] = kk(d[w[:-2]] + (['IH0', 'Z'] if e in ('S', 'Z', 'SH', 'ZH', 'CH', 'JH') else ['S'] if e in ('P', 'T', 'K', 'F', 'TH') else ['Z']))
    out = dict(sorted(out.items()))
    miss = [w for w in sorted(ws) if w not in out]
    json.dump(out, open(os.path.join(ROOT, 'tools', 'kk.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('音標 %d 個字；字典沒有 %d 個：%s' % (len(out), len(miss), ' '.join(miss)))
    print({w: out[w] for w in ('water', 'receipt', 'coffee', 'excuse', 'please', 'repeat', 'understand', 'comfortable') if w in out})


if __name__ == '__main__':
    main()
