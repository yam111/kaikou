// 把課文變成一步一步：從零開始的課、每個場合的句型、聽懂對方、複習。走法在 lesson.js。
import { C, sid, shuffle, taught, esc } from './ui.js';
import { st, my } from './store.js';
import { chips } from './text.js';
import { plain } from './match.js';
import { best } from './sim.js';

const lang = () => st().lang;
const size = s => s.t.split(/\s+/).length;
// 他已經學過的每一塊（上完的課才算）
export function knownSet() {
  const k = new Set();
  for (const l of C().zero) if (my().lv[l.no]?.end) for (const w in l.word) k.add(w);
  return k;
}

// ---- 從零開始的一課 ----
// 換一塊的題目：還沒開口講過的那塊看得到，其他的蓋起來
export function zeroSteps(l) {
  const own = taught(l.no), out = [];
  const fresh = new Set();
  let n = 0;
  for (const s of l.steps) {
    const x = { ...s };
    if (s.k === 'block') fresh.add(chips(lang(), s, own)[0]?.k);
    if (s.k === 'grid') s.items.forEach(i => fresh.add(chips(lang(), i, own)[0]?.k));
    if (['join', 'swap', 'recall'].includes(s.k)) {
      const ks = chips(lang(), s, own).map(c => c.k);
      x.rid = `z:${l.no}:${n++}`;
      if (s.k === 'swap') x.show = ks.filter(k => fresh.has(k));
      ks.forEach(k => fresh.delete(k));                                    // 講過一次就不再直接給看
    }
    out.push(x);
  }
  return half(out);
}
// 上到一半停一下：找最中間、剛好講完一句的地方，把前面學的列出來看一看、聽一聽
const LONG = { block: 2, join: 4, swap: 2, recall: 2, listen: 1, quiz: 2, grid: 8, kana: 4, tip: 1, talk: 8 };
function half(S) {
  const len = s => s.free ? 1 : LONG[s.k], all = S.reduce((a, s) => a + len(s), 0);
  let at = 0, best = 1, sum = 0;
  S.forEach((s, i) => {
    const off = Math.abs(sum / all - .5) + (s.k === 'tip' ? .1 : 0);
    if (i && i < S.length - 2 && ['join', 'swap', 'recall'].includes(S[i - 1].k) && ['block', 'grid', 'listen', 'quiz', 'kana', 'tip'].includes(s.k) && off < best) { best = off; at = i; }
    sum += len(s);
  });
  if (!at) return S;
  const was = S.slice(0, at), say = was.filter(s => ['join', 'swap', 'recall'].includes(s.k)), one = was.filter(s => s.k === 'block');
  const top = say.reduce((a, b) => b.t.length > a.t.length ? b : a);                       // 詞最多列四個，最後放目前最完整的那一句
  const items = one.length ? [...one.slice(-4), ...(one.some(s => plain(lang(), s.t) === plain(lang(), top.t)) ? [] : [top])] : say.slice(-4);
  return [...was, { k: 'pause', items }, ...S.slice(at)];
}
// 這一課他會講的句子（順序跟 z:課:第幾句 對得起來）：一句一句練過的，後面加上對話裡用到新東西的
export function zeroSents(l) {
  if (l.sents) return l.sents;
  const own = taught(l.no), ks = x => chips(lang(), x, own, C().dict).map(c => c.k), S = l.steps.filter(s => ['join', 'swap', 'recall'].includes(s.k)), have = new Set(S.map(s => plain(lang(), s.t))), old = new Set(S.flatMap(ks));
  const nu = new Set(l.steps.flatMap(s => s.k === 'block' ? [ks(s)[0]] : s.k === 'grid' ? s.items.map(x => ks(x)[0]) : []));
  for (const x of l.steps.flatMap(s => s.k === 'talk' ? s.lines : [])) {
    if (x.who !== 'me' || have.has(plain(lang(), x.t))) continue;
    const k = ks(x);
    if (!k.some(y => nu.has(y)) || (k.length === 1 && old.has(k[0]))) continue;      // 以前就會的、別句裡面已經有的不算
    have.add(plain(lang(), x.t));
    S.push({ ...x, who: undefined });
  }
  return l.sents = S;
}

// ---- 一個場合：三個句型、聽懂對方、真的講一次 ----
export const whoOf = l => l.npc.split(/[，,、]/)[0], hearOf = l => l.hear_who || whoOf(l);      // hearOf：聽力那一段講話的人（多半就是對方）
export function partsOf(l) {
  return [...l.say.map((k, i) => ({ id: 's' + i, title: k.use, sub: `教你講 ${Math.min(5, k.s.length)} 句` })),
    { id: 'hear', title: `聽懂${hearOf(l)}會說的話`, sub: `${l.hear.length} 句，聽得懂就好` },
    { id: 'sim', title: `跟${whoOf(l)}真的講一次`, sub: '用剛剛學的句子把事情辦完' }];
}
export function frameSteps(l, k, more = false) {
  const own = taught(999, l.word), dict = C().common, sk = l.say[k], known = knownSet(), out = [];
  const S = sk.s.map((s, i) => ({ ...s, id: sid(l, k, i), rid: `s:${l.no}:${k}`, n: i })).sort((a, b) => size(a) - size(b) || a.n - b.n), use = more ? S.slice(5) : S.slice(0, 5);
  if (more) S.slice(0, 5).forEach(s => chips(lang(), s, own, dict).forEach(c => known.add(c.k)));
  use.forEach((s, i) => {
    const cs = chips(lang(), s, own, dict), nu = cs.filter(c => !known.has(c.k));
    if ((!i && !more) || nu.length > 2 || nu.length === cs.length) out.push({ ...s, k: 'join', cue: '' });
    else out.push({ ...s, k: 'swap', cue: '', show: nu.map(c => c.k) });
    cs.forEach(c => known.add(c.k));
  });
  shuffle(use).slice(0, 3).forEach(s => out.push({ ...s, k: 'recall', tag: '看情況，自己講' }));
  if (!more && k === l.say.length - 1) l.trap.forEach(t => out.push({ k: 'tip', title: '小心這一點', text: t.why, t: t.t, r: t.r, a: t.a, zh: '' }));
  return out;
}
// 聽到哪個詞就懂了：把那個詞的念法一起寫出來
function catchWord(h) {
  if (!h.key) return '';
  if (lang() !== 'ja') return `聽到 ${h.key.replace(/[<>]/g, '')}，就知道對方在說什麼。`;
  const strip = s => s.replace(/[<>、。？！\s]/g, ''), ws = h.t.split(/\s+/).filter(w => strip(w)), rs = h.r.split(' '), ks = h.key.split(/\s+/).map(strip).filter(Boolean);
  const i = ws.findIndex((_, a) => ks.every((k, j) => strip(ws[a + j] || '') === k));
  const r = i < 0 ? '' : rs.slice(i, i + ks.length).join(' ').replace(/[,.?!]/g, '');
  return `聽到 ${r || plain('ja', h.key)}，就知道對方在說什麼。`;
}
export function hearSteps(l) {
  const out = [];
  for (let i = 0; i < l.hear.length; i += 3) {
    const g = l.hear.slice(i, i + 3);
    g.forEach(h => out.push({ ...h, k: 'listen', note: catchWord(h) }));
    shuffle(g).forEach(h => out.push({ ...h, k: 'quiz', opts: [h.zh, ...shuffle([...g, ...shuffle(l.hear)].filter((x, a, all) => x !== h && all.indexOf(x) === a)).slice(0, 2).map(x => x.zh)] }));
  }
  return out;
}

// ---- 先講舊的 ----
// 每課開頭先講幾句之前學的（隔幾課再想一次，比當下多念幾次更記得住）：到期的先，再從前 1、2、4、8 課各挑一句，一共四句。
// 挑哪一句：裡面有「教完之後就沒再講過」的那塊的先，再來是講過最少次的、最不準的、最長的
export function oldZero(no, due) {
  const d = C(), it = id => my().item[id] || {}, ks = (l, s) => chips(lang(), s, taught(l.no), d.dict).map(c => c.k), done = d.zero.filter(l => l.no !== no && my().lv[l.no]?.end), back = new Set(), got = [], said = new Set();
  const take = (id, l, s) => { got.push(id); said.add(plain(lang(), s.t)); ks(l, s).forEach(k => back.add(k)); };
  for (const l of done) zeroSents(l).forEach((s, i) => ks(l, s).forEach(k => { if (it(`z:${l.no}:${i}`).n || !(k in l.word)) back.add(k); }));
  for (const id of due.filter(x => x[0] === 'z')) { const [, n, i] = id.split(':'), l = d.zby[n], s = l && zeroSents(l)[+i]; if (s && got.length < 3 && +n !== no && !said.has(plain(lang(), s.t))) take(id, l, s); }
  for (const far of [1, 2, 4, 8, 1, 2, 4, 8]) {
    const l = done.find(x => x.no === no - far);
    if (got.length >= 4 || !l) continue;
    const x = zeroSents(l).map((s, i) => ({ s, id: `z:${l.no}:${i}` })).filter(x => !said.has(plain(lang(), x.s.t))).map(x => ({ ...x, nu: ks(l, x.s).filter(k => !back.has(k)).length }))
      .sort((a, b) => b.nu - a.nu || (it(a.id).n || 0) - (it(b.id).n || 0) || (it(a.id).p ?? 100) - (it(b.id).p ?? 100) || b.s.t.length - a.s.t.length)[0];
    if (x) take(x.id, l, x.s);
  }
  return old(got);
}
// 場合也一樣：到期的先，再挑之前別的場合學的句型（剛學的、隔一個、隔三個），一共三句。複習句型本來就會換一個詞
export function oldSay(no, due) {
  const mine = id => { const [t, n] = id.split(':'); return t === 's' && +n !== no && C().by[n]; }, got = due.filter(mine).slice(0, 2);
  const seen = Object.keys(my().item).filter(id => mine(id) && !got.includes(id)).reverse();
  for (const i of [0, 1, 3]) if (got.length < 3 && seen[i]) got.push(seen[i]);
  return old(got);
}
const old = ids => ids.map(reviewStep).filter(Boolean).map((s, i, all) => ({ ...s, old: true, tag: `先講之前學的　${i + 1}／${all.length}`, ...(i === all.length - 1 ? { go: '開始上新的' } : {}) }));

// ---- 考一考：一課一句，會的那課就打勾 ----
export const checkSteps = () => C().zero.filter(l => !my().lv[l.no]?.end).map(l => {
  const S = zeroSents(l), i = S.reduce((a, s, j) => s.t.length > S[a].t.length ? j : a, 0);
  return { ...S[i], k: 'check', cue: '', rid: `z:${l.no}:${i}`, own: taught(l.no), no: l.no, tag: `第 ${l.no - 100} 課：${esc(l.title)}` };
});

// ---- 複習 ----
// 代號 → 一步。z:課:第幾句、s:場合:句型、t:場合:對方的哪一句
export function reviewStep(id) {
  const [type, no, key] = id.split(':'), d = C();
  if (type === 'z') {
    const s = d.zby[no] && zeroSents(d.zby[no])[+key];
    return s && { ...s, k: 'recall', cue: s.cue || '', rid: id, own: taught(+no) };
  }
  const l = d.by[no];
  if (!l) return null;
  const own = taught(999, l.word), dict = d.common;
  if (type === 's') {
    const sk = l.say[key];
    if (!sk) return null;
    const it = my().item[id] || {}, used = it.u || [], known = knownSet(), S = sk.s.map((s, i) => ({ s, i })), seen = S.slice().sort((a, b) => size(a.s) - size(b.s)).slice(0, 5);
    seen.forEach(x => chips(lang(), x.s, own, dict).forEach(c => known.add(c.k)));
    const left = S.filter(x => !used.includes(x.i)), x = shuffle(left.length ? left : S)[0], nu = chips(lang(), x.s, own, dict).filter(c => !known.has(c.k)).map(c => c.k);
    return { ...x.s, k: 'recall', rid: id, own, dict, use: x.i, left: left.length, ...(nu.length ? { hint: 1, show: nu, tag: '換一個詞，自己講講看' } : {}) };
  }
  const t = l.sim.turns.find(x => x.id === key);
  if (!t || !t.npc.length) return null;
  const want = t.want.length ? shuffle(t.want)[0] : null, a = best(t, want);
  return { k: 'talk', rid: id, own, dict, who: whoOf(l), tag: '對方這樣說，你怎麼回？', open: l.scene, lines: [{ who: 'npc', ...shuffle(t.npc)[0] }, { who: 'me', ...a, cue: want ? want.zh : t.cue || a.zh }] };
}
