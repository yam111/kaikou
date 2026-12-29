// 把課文變成一步一步：從零開始的課、每個場合的句型、聽懂對方、複習。走法在 lesson.js。
import { C, sid, shuffle, taught, esc } from './ui.js';
import { st, my } from './store.js';
import { chips } from './text.js';
import { plain } from './match.js';
import { best } from './sim.js';
import { guided, ruleStep } from './usage.js';
import { patternNote } from './patterns.js';

const lang = () => st().lang;
const size = s => s.t.split(/\s+/).length;
// 他已經學過的每一塊（上完的課才算）
export function knownSet() {
  const k = new Set();
  for (const l of Object.values(C().zby)) if (my().lv[l.no]?.end) for (const w in l.word) k.add(w);
  return k;
}

// 讀故事用的：看得懂的字都算（上完的課、走過的場合教的那幾組、讀完的故事）。寫法跟 tools/story.py 的 norm 一樣
export function learnt() {
  const K = knownSet(), cut = w => { w = w.replace(/[<>、。，．！？!?…「」『』・:：;；"“”]/g, ''); return lang() === 'ja' ? w : w.toLowerCase().replace(/’/g, "'").replace(/^[^a-z0-9]+|[^a-z0-9]+$/g, ''); };
  for (const l of C().levels) { const v = my().lv[l.no]; if (v?.p || v?.end) l.say.forEach((k, i) => { if (v.end || v.p['s' + i]) k.s.forEach(s => s.t.split(/\s+/).forEach(w => K.add(cut(w)))); }); }
  for (const s of Object.values(C().sby)) if (my().lv[s.no]?.end) s.toks.flat().forEach(w => K.add(w));
  return K;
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
    if (['grid', 'change'].includes(s.k)) s.items.forEach(i => fresh.add(chips(lang(), i, own)[0]?.k));
    if (['join', 'swap', 'recall'].includes(s.k)) {
      const ks = chips(lang(), s, own).map(c => c.k);
      x.rid = `z:${l.no}:${n++}`;
      if (s.k === 'swap') x.show = ks.filter(k => fresh.has(k));
      ks.forEach(k => fresh.delete(k));                                    // 講過一次就不再直接給看
    }
    out.push(x);
  }
  return guided(l, half(out));
}
// 上到一半停一下：找最中間、剛好講完一句的地方，把前面學的列出來看一看、聽一聽
const LONG = { block: 2, join: 4, swap: 2, recall: 2, listen: 1, quiz: 2, grid: 8, kana: 4, tip: 1, talk: 8, versus: 2, pick: 2, spot: 3, change: 8 };
function half(S) {
  const len = s => s.free ? 1 : LONG[s.k], all = S.reduce((a, s) => a + len(s), 0);
  let at = 0, best = 1, sum = 0;
  S.forEach((s, i) => {
    const off = Math.abs(sum / all - .5) + (s.k === 'tip' ? .1 : 0);
    if (i && i < S.length - 2 && ['join', 'swap', 'recall'].includes(S[i - 1].k) && ['block', 'grid', 'listen', 'quiz', 'kana', 'tip', 'pick', 'change'].includes(s.k) && off < best) { best = off; at = i; }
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
  const nu = new Set(l.steps.flatMap(s => s.k === 'block' ? [ks(s)[0]] : ['grid', 'change'].includes(s.k) ? s.items.map(x => ks(x)[0]) : []));
  for (const x of l.steps.flatMap(s => s.k === 'talk' ? s.lines : [])) {
    if (x.who !== 'me' || have.has(plain(lang(), x.t))) continue;
    const k = ks(x);
    if (!k.some(y => nu.has(y)) || (k.length === 1 && old.has(k[0]))) continue;      // 以前就會的、別句裡面已經有的不算
    have.add(plain(lang(), x.t));
    S.push({ ...x, who: undefined });
  }
  return l.sents = S;
}

// ---- 一個場合：幾個句型、聽懂對方、（進階的）把一件事講清楚、真的講一次 ----
export const whoOf = l => l.npc.split(/[，,、]/)[0], hearOf = l => l.hear_who || whoOf(l), tellOf = l => l.tell_who || whoOf(l);      // hearOf：聽力那一段講話的人、tellOf：把事情講給誰聽（多半就是對方）
export function partsOf(l) {
  return [...l.say.map((k, i) => ({ id: 's' + i, title: k.use, sub: `練 ${Math.min(5, k.s.length)} 句，再換情境試試` })),
    { id: 'hear', title: `聽懂${hearOf(l)}會說的話`, sub: `${l.hear.length} 句，聽得懂就好` },
    ...(l.tell ? [{ id: 'tell', title: l.tell_who ? `把事情講給${l.tell_who}聽` : '把這件事講清楚', sub: `${l.tell.pts.length} 個重點，自己從頭講到完` }] : []),
    { id: 'sim', title: `跟${whoOf(l)}真的講一次`, sub: '用剛剛學的句子把事情辦完' }];
}
export function frameSteps(l, k, more = false) {
  const own = taught(999, l.word), dict = C().common, sk = l.say[k], known = knownSet(), out = [];
  const S = sk.s.map((s, i) => ({ ...s, id: sid(l, k, i), rid: `s:${l.no}:${k}`, n: i })).sort((a, b) => size(a) - size(b) || a.n - b.n), use = more ? S.slice(5) : S.slice(0, 5);
  if (more) S.slice(0, 5).forEach(s => chips(lang(), s, own, dict).forEach(c => known.add(c.k)));
  else if (use.length > 1) {
    // 課文標明的可換部分用同色標出，兩句都能單獨聽。說明以第一句的實際用法為準。
    const frame = x => x.t.replace(/<[^>]+>/g, '…').replace(/[、。，,.!?？！]/g, '').toLowerCase();
    const first = use[0], other = use.slice(1).find(x => frame(x) === frame(first)) || use[1];
    out.push({ k: 'frame', title: sk.use, items: [first, other], note: patternNote(lang(), first) });
  }
  use.forEach((s, i) => {
    const cs = chips(lang(), s, own, dict), nu = cs.filter(c => !known.has(c.k));
    if ((!i && !more) || nu.length > 2 || nu.length === cs.length) out.push({ ...s, k: 'join', cue: '' });
    else out.push({ ...s, k: 'swap', cue: '', show: nu.map(c => c.k) });
    cs.forEach(c => known.add(c.k));
  });
  const fresh = x => chips(lang(), x, own, dict).filter(c => !known.has(c.k));
  const trial = !more && S.slice(5).sort((a, b) => fresh(a).length - fresh(b).length)[0];
  shuffle(use).slice(0, trial ? 2 : 3).forEach(s => out.push({ ...s, k: 'recall', tag: '看情況，自己講' }));
  if (trial) {
    const { t, r, zh, a, u, cz, cue } = trial;
    const nu = fresh(trial), show = nu.length < chips(lang(), trial, own, dict).length ? nu.map(c => c.k) : [];
    out.push({ k: 'recall', trial: true, t, r, zh, a, u, cz, cue, show, hint: show.length ? 1 : 0, tag: '換個情境，自己講' });
  }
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
// 把一件事講清楚：先一點一點練熟（聽 → 念 → 蓋起來講），再自己從頭講到完
export const tellSteps = l => [...l.tell.pts.map((x, i, all) => ({ ...x, k: 'join', cue: '', note: `第 ${i + 1} 點，共 ${all.length} 點` })), { k: 'tell', ...l.tell }];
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
  const d = C(), it = id => my().item[id] || {}, ks = (l, s) => chips(lang(), s, taught(l.no), d.dict).map(c => c.k), done = Object.values(d.zby).filter(l => l.no !== no && my().lv[l.no]?.end), back = new Set(), got = [], said = new Set();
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

// ---- 多練的情境、練一輪 ----
// 每課有幾段上完才練的情境（l.more），講的都是那一課以前教過的。對方的話裡的生字放在 wx，跟學過的分開：沒練過的不能算會
export const moreId = (l, i) => `${l.no}:${i}`;
export function moreStep(l, i, o) {
  const own = {};
  for (const x of C().zero) if (x.no < l.no) Object.assign(own, x.wx);
  return { k: 'talk', ...l.more[i], no: l.no, mid: moreId(l, i), own: Object.assign(own, taught(l.no), l.wx), tag: esc(l.more[i].title), ...o };
}
// 可以練的情境：上完的課才有。n：練過幾次
export const moreList = () => C().zero.filter(l => my().lv[l.no]?.end).flatMap(l => (l.more || []).map((s, i) => ({ l, i, s, n: my().did?.[moreId(l, i)] || 0 })));
// 快問快答的題目：對方問一句、他馬上回一句。從上過的課、辦成過的場合裡挑，最近問過的先不問
const ASK = /[?？]|か。/;
function asks(skip) {
  const out = [], late = my().qa || [];
  const add = (id, s) => s.lines.forEach((x, i) => { const y = s.lines[i + 1]; if (x.who === 'npc' && y?.who === 'me' && ASK.test(x.t)) out.push({ ...s, id: `${id}:${i}`, lines: [x, y], t0: x.t }); });
  for (const l of Object.values(C().zby)) {
    if (!my().lv[l.no]?.end) continue;
    l.steps.filter(s => s.k === 'talk').forEach(s => add(`z${l.no}`, { k: 'talk', open: s.open, who: l.who, no: l.no, own: taught(l.no), lines: s.lines }));
    (l.more || []).forEach((s, i) => { if (!skip.has(moreId(l, i))) add(`m${moreId(l, i)}`, moreStep(l, i)); });
  }
  for (const l of C().levels) if (my().lv[l.no]?.end) for (const t of l.sim.turns) { const s = t.npc.length && reviewStep(`t:${l.no}:${t.id}`); if (s) out.push({ ...s, id: `s${l.no}:${t.id}`, no: l.no, t0: s.lines[0].t }); }
  const age = x => { const i = late.indexOf(x.id); return i < 0 ? 999 : i; };      // 沒問過的先；問過的，越久以前的越先
  return shuffle(out).sort((a, b) => age(b) - age(a));
}
// 標題：「情境 1／2」不要從中間斷行
export const nth = (i, n, t) => `<span class="nb">情境 ${i + 1}／${n}</span>　${esc(t)}`;
// 練一輪：先快問快答，再演兩段情境。情境挑練過最少次的，一樣少就挑最近上的課
export function drillSteps(q = 5, m = 2) {
  const all = shuffle(moreList()).sort((a, b) => a.n - b.n || b.l.no - a.l.no), two = [];
  for (const x of all) if (two.length < m && !two.some(y => y.l === x.l && all.length > 4)) two.push(x);
  two.sort((a, b) => a.l.no - b.l.no);
  const said = new Set(), pick = [];
  const take = (skip, n) => { for (const x of asks(skip)) { const k = x.lines[1].t; if (pick.length < n && !said.has(k) && !said.has(x.t0)) { said.add(k); said.add(x.t0); pick.push(x); } } };
  take(new Set(two.map(x => moreId(x.l, x.i))), q);
  take(new Set(), 3);                                            // 才上一兩課、別的題目不夠：等一下情境裡會被問的，先當暖身
  return [...pick.map((x, i) => ({ ...x, quick: true, title: '', mid: '', rid: '', tag: `快問快答　${i + 1}／${pick.length}`, win: '接得上話了' })), ...two.map((x, i) => moreStep(x.l, x.i, { tag: nth(i, two.length, x.s.title) }))];
}

// ---- 考一考：一課一句，會的那課就打勾 ----
export const checkSteps = () => C().zero.filter(l => !my().lv[l.no]?.end).map(l => {
  const S = zeroSents(l), i = S.reduce((a, s, j) => s.t.length > S[a].t.length ? j : a, 0);
  return { ...S[i], k: 'check', cue: '', rid: `z:${l.no}:${i}`, own: taught(l.no), no: l.no, tag: `第 ${l.no - 100} 課：${esc(l.title)}` };
});

// ---- 複習 ----
// 代號 → 一步。z:課:第幾句、s:場合:句型、t:場合:對方的哪一句、v:場合（把那件事從頭講一次）、r:故事:第幾句、f:短劇:第幾個講快的講法
export function reviewStep(id) {
  const [type, no, key] = id.split(':'), d = C();
  if (type === 'u') {
    const step = d.zby[no] && ruleStep(d.zby[no], true);
    return step && { ...step, rid: id };
  }
  if (type === 'z') {
    const s = d.zby[no] && zeroSents(d.zby[no])[+key];
    return s && { ...s, k: 'recall', cue: s.cue || '', rid: id, own: taught(+no) };
  }
  if (type === 'f') { const f = d.sby[no]?.fast[+key]; return f ? { ...shuffle(f.ex)[0], k: 'catch', f, rid: id, no: +no } : null; }      // 聽一次，選意思。每次換一句
  if (type === 'r') { const s = d.sby[no], x = s?.say[+key]; return x ? { ...x, k: 'recall', cue: `${+no > 612 ? '文章' : '故事'}「${s.title.zh}」裡的`, rid: id, own: s.word, art: x.pic, no: +no } : null; }
  const l = d.by[no];
  if (!l) return null;
  const own = taught(999, l.word), dict = d.common;
  if (type === 'v') return l.tell ? { k: 'tell', ...l.tell, rid: id, own, dict, no: l.no, who: tellOf(l), tag: `講清楚：${esc(l.title)}` } : null;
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
