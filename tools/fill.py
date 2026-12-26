# [字] 還沒有中文的詞：別課已經寫過的自動帶過來，剩下的列出來自己寫。
#   python tools/fill.py content/ja/b21.txt …
#   python tools/fill.py set content/ja/b21.txt "間[ま]に合[あ]います=來得及; つもり=打算"      補上、或改掉已經寫的
# 同一個詞別課有好幾種寫法就用最多人用的，並列出來，請確認這一句是不是這個意思。
import collections, glob, os, re, subprocess, sys
import course as C

try:
    import fugashi  # noqa: F401  日文斷詞在另外一個環境裡
except ImportError:
    sys.exit(subprocess.run([C.VENV, os.path.abspath(__file__)] + sys.argv[1:]).returncode)
sys.stdout.reconfigure(encoding='utf-8')


def known(lang, skip):
    """別課寫過的：詞 → {中文: 幾次}"""
    out = collections.defaultdict(collections.Counter)
    for f in glob.glob(os.path.join(C.ROOT, 'content', lang, '*.txt')):
        if os.path.abspath(f) == os.path.abspath(skip) or os.path.basename(f)[0] == '_':
            continue
        s = open(f, encoding='utf-8').read()
        if '\n[字]' not in s:
            continue
        for x in re.split(r'[;\n]', s.split('\n[字]', 1)[1].split('\n[', 1)[0]):
            k, _, v = x.strip().partition('=')
            if v.strip():
                out[C.key_of(lang, k.strip())][v.strip()] += 1
    return out


if sys.argv[1] == 'set':
    f, new = sys.argv[2], [x.strip().partition('=') for x in sys.argv[3].split(';') if '=' in x]
    lang = os.path.basename(os.path.dirname(os.path.abspath(f)))
    s = open(f, encoding='utf-8', newline='').read().replace('\r\n', '\n')
    head, tail = s.split('\n[字]', 1)
    ls, add, on = tail.split('\n'), [], set()
    for i, l in enumerate(ls):
        xs = [x.strip() for x in l.split(';')]
        for j, x in enumerate(xs):
            k = x.partition('=')[0].strip()
            for a, _, b in new:
                if k and C.key_of(lang, k) == C.key_of(lang, a.strip()):
                    xs[j] = '%s=%s' % (k, b.strip())
                    on.add(a)
        ls[i] = '; '.join(xs)
    add = ['%s=%s' % (a.strip(), b.strip()) for a, _, b in new if a not in on]
    open(f, 'w', encoding='utf-8', newline='').write(head + '\n[字]' + '\n'.join(ls).rstrip() + ('\n' + '; '.join(add) if add else '') + '\n')
    print('%s：改 %d 個、加 %d 個' % (os.path.basename(f), len(on), len(add)))
    sys.exit()

for f in sys.argv[1:]:
    lang = os.path.basename(os.path.dirname(os.path.abspath(f)))
    _, err, _ = C.lint(f)
    m = next((e for e in err if e.startswith('這些字沒有中文')), None)
    if not m:
        print('==', os.path.basename(f), '沒有缺字', *[e for e in err][:3])
        continue
    miss, old = m.split('：', 1)[1].split('; '), known(lang, f)
    got, many = [], []
    for k in miss:
        if old.get(k):
            v = old[k].most_common()
            got.append('%s=%s' % (k, v[0][0]))
            if len(v) > 1:
                many.append('%s：%s' % (k, '／'.join(x[0] for x in v[:4])))
    if got:
        s = open(f, encoding='utf-8', newline='').read().rstrip()
        open(f, 'w', encoding='utf-8', newline='').write(s + '\n' + '; '.join(got) + '\n')
    print('== %s 帶進 %d 個：%s' % (os.path.basename(f), len(got), '; '.join(got)))
    if many:
        print('   有好幾種寫法，確認一下：' + '｜'.join(many))
    print('   還要自己寫：' + '; '.join(k for k in miss if not old.get(k)))
