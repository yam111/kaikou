// 每一課每一句會配到哪張圖。改了課文或 content/ILL.txt 跑一次：node test/ills.mjs ja [101 102…]
import fs from 'fs';
globalThis.Image = class {};
const { illOf, sceneOf } = await import('../js/ill.js'), { chips, bare } = await import('../js/text.js'), { ILL } = await import('../js/ills.js');
const lang = process.argv[2] || 'ja', only = process.argv.slice(3).map(Number), root = new URL('..', import.meta.url);
const d = JSON.parse(fs.readFileSync(new URL(`data/${lang}.json`, root), 'utf8')), own = {}, none = new Map();
let n = 0, bad = 0;
for (const z of d.zero) {
  Object.assign(own, z.word);
  if (only.length && !only.includes(z.no)) continue;
  console.log(`\n${z.no} ${z.title}　現場：${sceneOf(lang, z.no) || '✗ 沒有'}`);
  for (const s of z.steps) for (const x of s.k === 'grid' ? s.items : s.t ? [s] : []) {
    const g = illOf(lang, chips(lang, x, own, d.common), { t: x.t, no: z.no, fresh: s.show });
    const lost = g.filter(k => !ILL[/^\w+/.exec(k)[0]]);
    n++; bad += lost.length;
    if (!g.length) none.set(bare(lang, x.t), x.zh);
    console.log(`  ${s.k.padEnd(6)} ${bare(lang, x.t)}｜${x.zh} → ${g.join('＋') || '（沒圖）'}${lost.length ? ` ✗ 沒有這張圖：${lost}` : ''}`);
  }
}
for (const z of d.zero) for (const m of z.more || []) if (!ILL[m.pic]) { bad++; console.log(`✗ 第 ${z.no - 100} 課情境「${m.title}」沒有這張圖：${m.pic}`); }
for (const l of d.levels) if (!only.length && !ILL[sceneOf(lang, l.no)]) { bad++; console.log(`✗ 場合 ${l.no} 沒有現場的圖`); }
console.log(`\n${n} 句，沒圖的 ${none.size} 句（虛詞、姓氏、數字本來就不放）：${[...none].map(([a, b]) => `${a}＝${b}`).join('；')}`);
process.exit(bad ? 1 : 0);
