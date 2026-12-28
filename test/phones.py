# 打分數之前的準備對不對：每一句拆出來的音跟假名一不一樣、畫面上的格子跟分數對不對得上（對不上就會把顏色塗錯格）。
# 用法：python test/phones.py。改了課文、js/phones.js、js/text.js 就跑。順便產生 C:/tmp/kaikou/pron/ph_map.json 給 tools/say/self.mjs 用
import json, os, re, sys
from shot import App, ROOT
sys.path.insert(0, os.path.join(ROOT, 'tools', 'say'))
from ph import moras, kata
sys.stdout.reconfigure(encoding='utf-8')
OUT = 'C:/tmp/kaikou/pron/ph_map.json'
JS = """async lang => { const T = await import('./js/text.js'), P = await import('./js/phones.js'), U = await import('./js/ui.js'), d = (await U.later(lang), kk.C()), el = document.createElement('div'), own = U.taught(999), all = new Map(), out = [];
  for (const l of [...d.zero, ...d.man]) for (const s of [...l.steps, ...(l.more || [])]) for (const x of [s, ...(s.items || []), ...(s.lines || [])]) if (x.t && !all.has(x.t)) all.set(x.t, [x, s.k === 'block', own]);
  for (const l of d.levels) { const w = U.taught(999, l.word); for (const x of [l.say.map(k => k.s), l.sim.turns.map(t => t.ans), l.tell?.pts || []].flat(3)) if (x.t && !all.has(x.t)) all.set(x.t, [x, false, w]); }
  for (const lv of d.exams) { await U.exams(lv.id, lang); for (const x of Object.values(d.xs[lv.id].items)) for (const y of x.k === 'repeat' || x.k === 'aloud1' ? [x] : x.k === 'aloud2' ? x.x : x.k === 'reply' ? x.ans : []) if (!all.has(y.t)) all.set(y.t, [y.gl ? y : { ...y, gl: d.xs[lv.id].gl }, false, {}]); }      // 考試的口說
  for (const [t, [x, big, w]] of all) { const cs = T.chips(lang, x, w, d.common), p = P.phones(lang, x, cs); if (!p) { out.push([t]); continue; }
    el.innerHTML = T.chipsHtml(cs); const a = el.querySelectorAll(lang === 'ja' ? '.ro u' : '.fo u').length; let b = p.of.length;
    if (big) { el.innerHTML = T.bigHtml(lang, x); b = el.querySelectorAll(lang === 'ja' ? '.bt i' : '.one u').length; }
    out.push([t, p.ph, p.of.length, a, b]); }
  return out; }"""


def spoken(t):
    """課文 → 念出來的片假名，一段一段（標點斷開）"""
    o = ''
    for w in re.sub('[<>]', '', t).split():
        b = re.sub(r'[、。？！?!…「」]', '', re.sub(r'[一-鿿々〆ヶ〇0-9０-９A-Za-z\-]+\[([ぁ-んァ-ヶー]+)\]', r'\1', w))
        if '[' not in w:                                                  # 助詞才改念法；歯[は] 還是念 ha
            b = {'は': 'わ', 'では': 'でわ', 'には': 'にわ', 'を': 'お', 'へ': 'え', 'こんにちは': 'こんにちわ', 'こんばんは': 'こんばんわ'}.get(b, b)
        o += kata(b) + ('/' if re.search(r'[、。？！?!…]」?$', w) or w == 'って' else '')      # って 言う：te 和 i 分開念，不是拉長
    return [re.sub('ッ$', '', p) for p in o.split('/')]                    # 「えっ、」句尾的小っ 沒有下一個音可以停，不算


bad, M = 0, {}
for lang in ('ja', 'en'):
    a = App(lang)
    R = a.p.evaluate(JS, lang)
    M[lang] = {r[0]: r[1] for r in R if len(r) > 1}
    no = [r[0] for r in R if len(r) == 1]
    e = [('格子', *r[2:], r[0]) for r in R if len(r) > 1 and not r[2] == r[3] == r[4]] + [('念完沒有分數', t) for t in no if not re.search('リン|Lin|Alex', t)]
    if lang == 'ja':
        for t, p in M[lang].items():
            want, got = [q for s in spoken(t) for m in moras(s) for q in m[1]], [q[1].split('|')[0] for q in p]
            if want != got:
                e.append(('音', t, ' '.join(want), ' '.join(got)))
    bad += len(e) + len(a.err)
    print(lang, len(R), '句，有人名不打分的', len(no), '｜對不上', len(e), a.err[:3])
    for x in e[:30]:
        print('   ', *x, sep=' ｜ ')
    a.close()
if os.path.isdir(os.path.dirname(OUT)):
    json.dump(M, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False)
sys.exit(1 if bad else 0)
