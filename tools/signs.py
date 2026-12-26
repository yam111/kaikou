# 招牌：每一關用哪個字型、直的橫的、什麼顏色；把用到的字裁出來做成 css/signs.css（字型原檔在 tools/fonts，都是開放授權 OFL）。
# 進階場合的招牌放在 css/signs2.css，跟著課文一起，用到才載入。
import base64, io, json, logging, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pylib'))        # brotli：pip install --target tools/pylib brotli
from fontTools import subset
import course as C
from fontTools.ttLib import TTFont

logging.getLogger('fontTools').setLevel(logging.ERROR)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'tools', 'fonts') + os.sep
RED, BLUE, GREEN, INK = '#a3231b', '#1c3f82', '#1d5b3c', '#1b1812'
# 關卡 → (字型, 直的嗎, 亮起來的字色)
S = {
    'ja': {1: ('ZenMaru', 1, INK), 2: ('Mochiy', 0, BLUE), 3: ('Yusei', 1, INK), 4: ('RocknRoll', 0, RED), 5: ('ZenAntique', 1, INK), 6: ('Potta', 0, BLUE), 7: ('KaiseiDecol', 1, GREEN), 8: ('YujiBoku', 1, INK),
           9: ('YujiBoku', 1, RED), 10: ('Reggae', 1, RED), 11: ('Mochiy', 0, GREEN), 12: ('KaiseiDecol', 0, INK), 13: ('Dela', 1, INK), 14: ('RocknRoll', 0, BLUE), 15: ('Dela', 0, RED), 16: ('ZenMaru', 1, BLUE),
           17: ('ZenMaru', 0, BLUE), 18: ('Dela', 1, INK), 19: ('DotGothic', 0, GREEN), 20: ('DotGothic', 1, INK), 21: ('ZenAntique', 1, BLUE), 22: ('Shippori', 0, INK), 23: ('Mochiy', 1, INK), 24: ('ZenMaru', 0, INK),
           25: ('Dela', 1, GREEN), 26: ('Dela', 0, GREEN), 27: ('Potta', 1, INK), 28: ('Yusei', 0, RED), 29: ('Reggae', 1, INK), 30: ('KaiseiDecol', 1, RED)},
    'en': {1: ('Bungee', 0, INK), 2: ('Righteous', 0, BLUE), 3: ('Lobster', 0, RED), 4: ('Chango', 0, INK), 5: ('Bebas', 1, BLUE), 6: ('Righteous', 0, GREEN), 7: ('Abril', 0, INK), 8: ('Shrikhand', 0, RED),
           9: ('Limelight', 0, INK), 10: ('Alfa', 1, RED), 11: ('Bungee', 0, GREEN), 12: ('Lobster', 0, INK), 13: ('Abril', 0, RED), 14: ('Staatliches', 1, BLUE), 15: ('Alfa', 0, RED), 16: ('Limelight', 1, INK),
           17: ('Bebas', 0, GREEN), 18: ('Bungee', 1, INK), 19: ('Staatliches', 0, BLUE), 20: ('Bebas', 1, INK), 21: ('Limelight', 1, RED), 22: ('Abril', 0, INK), 23: ('Righteous', 1, BLUE), 24: ('Staatliches', 0, INK),
           25: ('Bungee', 0, RED), 26: ('Alfa', 1, GREEN), 27: ('Chango', 0, BLUE), 28: ('Shrikhand', 0, INK), 29: ('Righteous', 1, RED), 30: ('Lobster', 0, BLUE)},
}


def look(lang, no):
    """進階的場合照編號輪流換字型、直橫、顏色；想換某一關就寫進上面的 S"""
    if no in S[lang]:
        return S[lang][no]
    fs, i = list(dict.fromkeys(f for f, _, _ in S[lang].values())), no % 100 + (5 if no > 300 else 0)
    return fs[i * 5 % len(fs)], int(i % 5 in (0, 2, 3)), (INK, RED, BLUE, GREEN)[i * 3 % 4]


_font = {}


def width(name, text):
    if name not in _font:
        f = TTFont(SRC + name + '.ttf')
        _font[name] = (f.getBestCmap(), f['hmtx'], f['head'].unitsPerEm)
    cmap, hmtx, upm = _font[name]
    return sum(hmtx[cmap[ord(c)]][0] if ord(c) in cmap else upm for c in text) / upm


def font64(name, text):
    f = TTFont(SRC + name + '.ttf')
    o = subset.Options()
    o.flavor, o.layout_features, o.notdef_outline = 'woff2', ['vert', 'vrt2', 'kern', 'palt'], False
    o.name_IDs, o.hinting = [], False
    s = subset.Subsetter(o)
    s.populate(text=text)
    s.subset(f)
    miss = [c for c in set(text) if ord(c) not in (f.getBestCmap() or {})]
    if miss:
        print('⚠ %s 沒有這些字：%s' % (name, miss))
    b = io.BytesIO()
    f.flavor = 'woff2'
    f.save(b)
    return base64.b64encode(b.getvalue()).decode()


def main():
    use, use2, out = {}, {}, {'ja': {}, 'en': {}}
    for lang in ('ja', 'en'):
        for no, p in C.scenes(lang):
            m = re.search(r'^@sign\s+(.+)$', open(p, encoding='utf-8-sig').read(), re.M)
            if not m:
                continue
            t, (f, v, c) = m.group(1).strip(), look(lang, no)
            n = len(t)
            if v and (n < 2 or (lang == 'en' and (n > 8 or ' ' in t))):
                v = 0
            w = width(f, t)                                                # 橫的有幾個字寬（em），畫面照這個縮放，不會撐破招牌
            size = min(30, 84 / w) if not v else min(30, 132 / (n * (1.02 if lang == 'ja' else 1.16)))
            size = int(size * 2) / 2
            (use2 if no > 200 else use).setdefault(f, set()).update(t)
            out[lang][no] = {'f': ('g-' if no > 200 else 'f-') + f, 'v': v, 'c': c, 's': size, 'w': round(w, 2)}
    css = ['/* 招牌字型：Google Fonts（OFL），只留用到的字。由 tools/signs.py 產生。 */']
    lat = ''.join(chr(c) for c in range(32, 127)) + 'āīūēōĀĪŪĒŌ’“”–—…·éñ'
    css.append('@font-face{font-family:"Overpass";font-weight:100 900;font-display:swap;src:url(data:font/woff2;base64,%s) format("woff2")}' % font64('Overpass', lat))
    for f, cs in sorted(use.items()):
        css.append('@font-face{font-family:"s-%s";font-display:block;src:url(data:font/woff2;base64,%s) format("woff2")}\n.f-%s{font-family:"s-%s",sans-serif}' % (f, font64(f, ''.join(sorted(cs))), f, f))
    open(os.path.join(ROOT, 'css', 'signs.css'), 'w', encoding='utf-8').write('\n'.join(css) + '\n')
    css2 = ['/* 進階場合的招牌字型。由 tools/signs.py 產生。 */'] + ['@font-face{font-family:"t-%s";font-display:block;src:url(data:font/woff2;base64,%s) format("woff2")}\n.g-%s{font-family:"t-%s",sans-serif}' % (f, font64(f, ''.join(sorted(cs))), f, f) for f, cs in sorted(use2.items())]
    if use2:
        open(os.path.join(ROOT, 'css', 'signs2.css'), 'w', encoding='utf-8', newline='\n').write('\n'.join(css2) + '\n')
    json.dump(out, open(os.path.join(ROOT, 'tools', 'signs.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print('招牌 ja %d、en %d；signs.css %.0f KB、signs2.css %.0f KB' % (len(out['ja']), len(out['en']), *(os.path.getsize(f) / 1024 if os.path.exists(f) else 0 for f in (os.path.join(ROOT, 'css', n) for n in ('signs.css', 'signs2.css')))))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
