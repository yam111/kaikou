# 在母語者寫的例句裡找句子。用法：python find.py ja "正規式" [最長字數] [最多幾句]
# 輸出：T編號<TAB>句子（短的在前）。英文的長度算單字數、不分大小寫。
import re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
F = {'ja': 'jpn', 'en': 'eng'}
lang, pat = sys.argv[1], sys.argv[2]
mx = int(sys.argv[3]) if len(sys.argv) > 3 else (24 if lang == 'ja' else 10)
n = int(sys.argv[4]) if len(sys.argv) > 4 else 30
rx = re.compile(pat, 0 if lang == 'ja' else re.I)
size = (lambda s: len(s)) if lang == 'ja' else (lambda s: len(s.split()))
out = []
for l in open('C:/tmp/lang_method/corpus_native/%s_native.tsv' % F[lang], encoding='utf-8'):
    i, s = l.rstrip('\n').split('\t', 1)
    if rx.search(s) and size(s) <= mx:
        out.append((len(s), i, s))
out.sort()
print('共 %d 句' % len(out))
for _, i, s in out[:n]:
    print('T%s\t%s' % (i, s))
