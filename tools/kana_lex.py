# 手機常把課文裡寫假名的詞聽寫成漢字（素敵、綺麗、頃），或寫成同音的別的字（二泊→二拍）。
# 這支把「跟課文裡某個詞念起來一樣」的漢字寫法都找出來，做成 漢字→讀音 表，打包時併進 data/ja.json。
#   python tools/kana_lex.py      課文改很多時再跑（用 C:/tmp/lang_method/venv 的 python，會自己換過去）
import collections, glob, json, os, re, subprocess, sys
import course as C
OUT = os.path.join(C.ROOT, 'tools', 'kana_lex.json')
KANJI = re.compile(r'[一-鿿々〆ヶ]')
# 斷詞器認不出來、但手機常這樣寫的
HAND = {'下さい': 'ください', '頂き': 'いただき', '頂け': 'いただけ', '致し': 'いたし', '宜し': 'よろし', '有難う': 'ありがとう', '有り難う': 'ありがとう', '御座い': 'ござい',
        '苗字': 'みょうじ', '名字': 'みょうじ', '頃': 'ごろ|ころ', '後': 'あと|ご|のち|うし', '方': 'かた|ほう', '辛': 'から|つら', '何': 'なに|なん', '泊': 'はく|ぱく|と', '拍': 'はく|ぱく',
        '杯': 'はい|ぱい|ばい', '本': 'ほん|ぽん|ぼん', '匹': 'ひき|ぴき|びき', '分': 'ふん|ぷん|ぶん|わ', '階': 'かい|がい', '回': 'かい', '私': 'わたし', '良い': 'いい|よい', '好い': 'いい', '行': 'い|おこな',
        '一日': 'いちにち|ついたち', '人': 'ひと|にん|じん', '日': 'ひ|にち|か', '月': 'つき|がつ|げつ', '時': 'じ|とき', '家': 'いえ|うち', '他': 'ほか', '外': 'そと|ほか', '中': 'なか|ちゅう|じゅう', '止め': 'とめ|やめ', '開': 'あ|ひら', '空': 'あ|そら|から', '入': 'はい|い'}


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    import fugashi
    tag = fugashi.Tagger()

    def toks(t):
        for w in tag(t):
            k = getattr(w.feature, 'kana', None)
            yield C.norm_ja(w.surface), C.hira(k) if k and k != '*' else C.norm_ja(w.surface)
    want = set()
    for f in sorted(glob.glob(os.path.join(C.ROOT, 'content', 'ja', '[0-9][0-9].txt'))) + [os.path.join(C.ROOT, 'content', 'ja', '_common.txt')]:
        for ln in open(f, encoding='utf-8'):
            m = re.match(r'(?:S|A \S+ \|)\s+(.+?)\s*\|', ln)
            if m:
                want |= {r for s, r in toks(C.plain(m.group(1))) if len(r) > 1 or KANJI.search(s)}
                want |= {C.norm_ja(x.group(2)) for x in C.RUBY.finditer(m.group(1))}
    print('他會講到的詞（讀音）%d 個' % len(want))
    n = collections.defaultdict(collections.Counter)
    for ln in open('C:/tmp/lang_method/corpus_native/jpn_native.tsv', encoding='utf-8'):
        for s, r in toks(ln.rstrip('\n').split('\t')[2 if ln.count('\t') > 1 else 1]):
            if KANJI.search(s) and re.fullmatch(r'[ぁ-んー]+', r):
                n[s][r] += 1
    out = {}
    for s, c in n.items():
        tot = sum(c.values())
        rs = [r for r, k in c.most_common() if k >= max(2, tot * .1)]
        if any(r in want for r in rs):
            out[s] = '|'.join(rs[:3])
    out.update({C.norm_ja(k): v for k, v in HAND.items()})
    json.dump(dict(sorted(out.items())), open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('漢字寫法 %d 個，兩種以上念法 %d 個，%.0f KB' % (len(out), sum('|' in v for v in out.values()), os.path.getsize(OUT) / 1024))


if __name__ == '__main__':
    if os.path.normcase(sys.executable) != os.path.normcase(C.VENV) and os.path.exists(C.VENV):
        sys.exit(subprocess.run([C.VENV, os.path.abspath(__file__)]).returncode)
    main()
