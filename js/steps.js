// 把課文變成一步一步：從零開始的課、每個場合的句型、聽懂對方、複習。走法在 lesson.js。
import { C, sid, shuffle, taught } from './ui.js';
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
  return out;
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
