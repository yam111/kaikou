# 假名 ↔ 音素。長音寫成 ':'，促音 cl，ん N
import re
V = 'aiueo'
BASE = {}
rows = {'': 'アイウエオ', 'k': 'カキクケコ', 'g': 'ガギグゲゴ', 's': 'サ*スセソ', 'z': 'ザ*ズゼゾ', 't': 'タ**テト', 'd': 'ダ**デド', 'n': 'ナニヌネノ', 'h': 'ハヒ*ヘホ', 'b': 'バビブベボ', 'p': 'パピプペポ', 'm': 'マミムメモ', 'r': 'ラリルレロ'}
for c, ks in rows.items():
    for k, v in zip(ks, V):
        if k != '*': BASE[k] = ([c] if c else []) + [v]
BASE.update({'シ': ['sh', 'i'], 'ジ': ['j', 'i'], 'ヂ': ['j', 'i'], 'チ': ['ch', 'i'], 'ツ': ['ts', 'u'], 'ヅ': ['z', 'u'], 'フ': ['f', 'u'], 'ヤ': ['y', 'a'], 'ユ': ['y', 'u'], 'ヨ': ['y', 'o'], 'ワ': ['w', 'a'], 'ヲ': ['o'], 'ン': ['N'], 'ッ': ['cl'], 'ヴ': ['b', 'u'], 'ヱ': ['e'], 'ヰ': ['i']})
for k, c in {'キ': 'ky', 'ギ': 'gy', 'ニ': 'ny', 'ヒ': 'hy', 'ビ': 'by', 'ピ': 'py', 'ミ': 'my', 'リ': 'ry', 'シ': 'sh', 'ジ': 'j', 'チ': 'ch', 'ヂ': 'j'}.items():
    for y, v in zip('ャュョ', 'auo'): BASE[k + y] = [c, v]
BASE.update({'シェ': ['sh', 'e'], 'ジェ': ['j', 'e'], 'チェ': ['ch', 'e'], 'ファ': ['f', 'a'], 'フィ': ['f', 'i'], 'フェ': ['f', 'e'], 'フォ': ['f', 'o'], 'ティ': ['t', 'i'], 'ディ': ['d', 'i'], 'トゥ': ['t', 'u'], 'ドゥ': ['d', 'u'], 'デュ': ['dy', 'u'], 'テュ': ['ty', 'u'], 'フュ': ['fy', 'u'], 'ウィ': ['w', 'i'], 'ウェ': ['w', 'e'], 'ウォ': ['w', 'o'], 'ツァ': ['ts', 'a'], 'ツィ': ['ts', 'i'], 'ツェ': ['ts', 'e'], 'ツォ': ['ts', 'o'], 'ヴァ': ['b', 'a'], 'ヴィ': ['b', 'i'], 'ヴェ': ['b', 'e'], 'ヴォ': ['b', 'o'], 'クァ': ['kw', 'a'], 'グァ': ['gw', 'a'], 'イェ': ['y', 'e'], 'キェ': ['ky', 'e'], 'ニェ': ['ny', 'e'], 'ヒェ': ['hy', 'e']})
SET = ['<b>', *V, ':', 'N', 'cl', 'k', 'g', 's', 'z', 't', 'd', 'n', 'h', 'b', 'p', 'm', 'y', 'r', 'w', 'f', 'j', 'sh', 'ch', 'ts', 'ky', 'gy', 'hy', 'by', 'py', 'my', 'ny', 'ry']
RARE = {'v': 'b', 'fy': 'f', 'ty': 't', 'dy': 'd', 'kw': 'k', 'gw': 'g', 'I': 'i', 'U': 'u'}
kata = lambda s: ''.join(chr(ord(c) + 0x60) if 'ぁ' <= c <= 'ゖ' else c for c in s)
def moras(kana):
    """假名 → [(假名, [音素…])]，一拍一格；長音自己一格"""
    s = kata(kana); out = []; i = 0
    while i < len(s):
        two = s[i:i + 2]
        if two in BASE and len(two) == 2: k = two
        elif s[i] in BASE: k = s[i]
        elif s[i] in 'ー〜': k = s[i]
        else: i += 1; continue
        i += len(k)
        if k in 'ー〜': p = [':']
        else: p = [RARE.get(x, x) for x in BASE[k]]
        out.append([k, p])
    # 長音：前一拍的母音接同一個母音、おう、えい
    last = None
    for m in out:
        p = m[1]
        if len(p) == 1 and p[0] in V and last and (p[0] == last or (last == 'o' and p[0] == 'u') or (last == 'e' and p[0] == 'i')): m[1] = [':']; continue
        if p[-1] in V: last = p[-1]
        elif p[-1] != ':': last = None
    return out
def fold(ids):
    """老師模型聽到的音素 → 同一套寫法"""
    out = []; last = None
    for p in ids:
        p = RARE.get(p, p)
        if p in ('pau', 'sil', 'PAD', 'UNK', 'SOS', 'EOS'): last = None; continue
        if p in V and out and last and (p == last or (last == 'o' and p == 'u') or (last == 'e' and p == 'i')): out.append(':'); continue
        out.append(p); last = p if p in V else None
    return [o for i, o in enumerate(out) if not (o == ':' and i and out[i - 1] == ':')]
def edit(a, b):
    d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, y in enumerate(b, 1): p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (x != y))
    return d[-1]
if __name__ == '__main__':
    for w in ('ラーメン', 'おねがいします', 'だいじょうぶです', 'ちょっとまって', 'えいごのメニュー', 'きっぷ'): print(w, moras(w))
