# 把「看見日文」的單字和搭配搬進來（content/ja/things.json）。那邊有增減就再跑一次：python tools/things.py
import json, os, re, sys
import course as C
SRC = os.path.expanduser('~/miru-nihongo/data/words.json')
FIX = os.path.join(C.ROOT, 'content', 'ja', 'things_fix.json')          # 四個 AI 查出要改的：{"原文": {t/zh/al 要改的欄位, "v": {"原本的搭配": ["新搭配","新中文"] 或 "新中文" 或 null}}}，整個 null＝不收


def ruby(jp, kana):
    """蛇口＋じゃぐち → 蛇口[じゃぐち]；延長コード → 延長[えんちょう]コード"""
    runs = re.findall(r'[%s]+|[^%s]+' % (C.KANJI, C.KANJI), jp)
    if not any(re.match('[%s]' % C.KANJI, r) for r in runs):
        return jp
    m = re.fullmatch(''.join('(.+?)' if re.match('[%s]' % C.KANJI, r) else '(%s)' % re.escape(C.hira(r)) for r in runs), C.hira(kana))
    if not m:
        return None
    return ''.join('%s[%s]' % (r, g) if re.match('[%s]' % C.KANJI, r) else r for r, g in zip(runs, m.groups()))


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    fix = json.load(open(FIX, encoding='utf-8')) if os.path.exists(FIX) else {}
    out, bad, used = [], [], set()
    for w in json.load(open(SRC, encoding='utf-8'))['words']:
        f = fix.get(w['jp'], {})
        if f is None:
            continue
        t = f.get('t') or ruby(w['jp'], w['kana'])
        if not t:
            bad.append((w['jp'], w['kana']))
            continue
        v, fv = [], dict(f.get('v') or {})
        for a, _, z in w['v']:
            n = fv.pop(re.sub(r'\[[^\]]*\]|\s', '', a), z)
            if n is not None:
                v.append(n if isinstance(n, list) else [a, n])
        if fv:
            sys.exit('things_fix.json：%s 沒有這個搭配 %s' % (w['jp'], list(fv)))
        used.add(w['jp'])
        out.append({'t': t, 'zh': f.get('zh') or w['zh'], 'cat': w['cat'], 'al': f.get('al', w.get('al', [])), 'v': v})
    if set(k for k, f in fix.items() if f) - used:
        sys.exit('things_fix.json 有對不到的字：%s' % (set(fix) - used))
    json.dump(out, open(os.path.join(C.ROOT, 'content', 'ja', 'things.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('單字 %d 個、搭配 %d 句；讀音拆不開 %s' % (len(out), sum(len(x['v']) for x in out), bad))


if __name__ == '__main__':
    if sys.prefix == sys.base_prefix:
        import subprocess
        sys.exit(subprocess.run([C.VENV, os.path.abspath(__file__)]).returncode)
    main()
