# 點一個字，彈出來的中文是不是「這一句的意思」：每一句換過中文的（cz）全部點一次，再用手指在真的畫面上點幾個。
# 用法：python test/word.py [ja|en]
import json, sys
from shot import App
from walk import EAR, FAST
sys.stdout.reconfigure(encoding='utf-8')
bad = []
ALL = r"""async lang => {
  const { C, taught } = await import('./js/ui.js'), { line, chips, fitAt, WITH, quo } = await import('./js/text.js');
  const d = C(), box = document.createElement('div'), out = { n: 0, w: 0, with: 0, alone: 0, miss: [], odd: [] };
  document.body.append(box);
  const go = (no, x, own, dict) => {
    const cs = chips(lang, x, own, dict);
    if (!cs.some(c => c.cz)) return;                                      // 這個地方拆得不一樣，用字典的
    out.n++;
    box.innerHTML = line(lang, { ...x, g: undefined });
    const ws = [...box.querySelectorAll('.fo .w')], cz = JSON.parse(box.querySelector('.ln').dataset.cz);
    const tk = x.t.replace(/[<>]/g, '').split(/\s+/).filter(Boolean).map(w => /[\p{L}\p{N}]/u.test(w));      // 只有「…」的不能點
    let k = 0, q = 0;
    cs.forEach((c, i) => { for (let j = 0; j < c.n; j++) {
      if (!tk[q++]) continue;
      const g = fitAt(lang, ws[k], cz, own, dict); out.w++;
      if (c.cz && c.zh !== WITH && g.zh !== c.zh) out.miss.push([no, x.t, c.j, c.zh, g.zh || '']);
      if (c.cz && c.zh === WITH) { out.with++; if (g.zh === WITH) out.alone++; else if (!g.zh || g.els.length < 2) out.miss.push([no, x.t, c.j, c.zh, g.zh || '']); }
      if (g.zh && !g.els.includes(ws[k])) out.odd.push([no, x.t, c.j]);
      k++;
    } });
  };
  const deep = (no, o, own, dict) => { if (Array.isArray(o)) o.forEach(v => deep(no, v, own, dict)); else if (o && typeof o === 'object') { if (typeof o.t === 'string' && o.cz) go(no, o, own, dict); for (const [k, v] of Object.entries(o)) if (v && typeof v === 'object' && !['bad', 'word', 'wx', 'cz'].includes(k)) deep(no, v, own, dict); } };
  for (const l of Object.values(d.zby)) deep(l.no, l.steps, taught(l.no), d.dict);
  for (const l of d.levels) deep(l.no, l, taught(999, l.word), d.common);
  box.remove();
  return out;
}"""

for lang in [x for x in sys.argv[1:] if x in ('ja', 'en')] or ['ja', 'en']:
    a = App(lang, ear=FAST + EAR, state={'v': 1, 'lang': lang, 'set': {}, 'seen': {'hi': 1, 'how': 1}})
    p = a.p
    r = p.evaluate(ALL, lang)
    print(lang, '%d 句、%d 個字；「跟前面一起」%d 個，其中自己一格的 %d 個' % (r['n'], r['w'], r['with'], r['alone']))
    for k, m in (('miss', '點了不是這一句的意思'), ('odd', '亮的不是點的那個字')):
        if r[k]:
            bad.append(m)
            print('  ✗', m, len(r[k]), json.dumps(r[k][:6], ensure_ascii=False))
    if not r['n']:
        bad.append('沒有')
        print('  ✗ 沒有一句換過中文')
    a.close() if hasattr(a, 'close') else None
print('全部過' if not bad else '有 %d 種問題' % len(bad))
sys.exit(1 if bad else 0)
