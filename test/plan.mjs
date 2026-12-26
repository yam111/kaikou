// 照順序把 20 課一天上完，看每課開頭會挑哪幾句舊的、教過的塊有幾塊之後再也沒回來。node test/plan.mjs ja|en [show]
import fs from 'fs';
const [lang, show] = process.argv.slice(2), root = new URL('..', import.meta.url), mem = {};
globalThis.localStorage = { getItem: k => mem[k] ?? null, setItem: (k, v) => { mem[k] = v; } };
globalThis.addEventListener = () => {};
const el = new Proxy(function () {}, { get: (t, k) => k === Symbol.toPrimitive ? () => '' : k === 'length' ? 0 : k === Symbol.iterator ? [][Symbol.iterator].bind([]) : el, apply: () => el, set: () => true });
globalThis.document = { addEventListener() {}, querySelector: () => el, querySelectorAll: () => [], createElement: () => el, hidden: false, body: el };
globalThis.window = globalThis; globalThis.location = { search: '' }; globalThis.Image = class {}; globalThis.Audio = class { addEventListener() {} };
globalThis.fetch = async u => ({ ok: true, json: async () => JSON.parse(fs.readFileSync(new URL(String(u).split('?')[0], root), 'utf8')) });
const { course, C, taught } = await import('../js/ui.js'), { st, my, plant, grade } = await import('../js/store.js'), { oldZero, zeroSents, zeroSteps, checkSteps } = await import('../js/steps.js'), { chips, bare } = await import('../js/text.js');
st().lang = lang;
await course();
const d = C(), ks = (l, x) => chips(lang, x, taught(l.no), d.dict).map(c => c.k), born = new Map(), back = new Map();
let n = 0;
for (const l of d.zero) {
  const old = oldZero(l.no, []);
  n += old.length;
  if (show) console.log(`\n第 ${l.no - 100} 課 ${l.title}\n  先講：${old.map(s => `${bare(lang, s.t)}（第 ${s.rid.split(':')[1] - 100} 課）`).join('　') || '（沒有）'}\n  停一下：${zeroSteps(l).map((s, i, all) => s.k === 'pause' ? `第 ${i + 1}／${all.length} 步：${s.items.map(x => bare(lang, x.t)).join('、')}` : '').join('') || '✗ 沒有'}`);
  for (const s of old) { const z = d.zby[s.rid.split(':')[1]]; ks(z, s).forEach(k => { if (born.has(k)) back.set(k, (back.get(k) || 0) + 1); }); grade(s.rid, 2); }
  const now = l.steps.flatMap(s => s.k === 'talk' ? s.lines.filter(x => x.who === 'me') : ['block', 'join', 'swap', 'recall'].includes(s.k) ? [s] : []).flatMap(x => ks(l, x));
  for (const k of new Set(now)) if (born.has(k) && born.get(k) !== l.no) back.set(k, (back.get(k) || 0) + 1);
  for (const s of l.steps) if (s.k === 'block') { const k = ks(l, s)[0]; if (!born.has(k)) born.set(k, l.no); }
  (my().lv[l.no] ||= {}).end = 1;
  zeroSents(l).forEach((s, i) => plant(`z:${l.no}:${i}`));
}
const lost = [...born].filter(([k, no]) => !back.has(k) && no < 120);
console.log(`\n${lang}：教了 ${born.size} 塊，每課開頭一共叫他講 ${n} 句舊的。之後再也沒回來的 ${lost.length} 塊：${lost.map(([k, no]) => `${bare(lang, k)}（${no - 100}）`).join('、')}`);
for (const l of d.zero) delete my().lv[l.no];
if (show) console.log('考一考：', checkSteps().map(s => bare(lang, s.t)).join('｜'));
process.exit(0);
