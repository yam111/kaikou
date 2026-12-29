// 上課：一個畫面只做一件事，照順序一步一步走。沒教過的不會考。每一步都停著等他按，不會自己往下跳。
// 從零開始的課、每個場合的句子、複習，全部都是同一種走法，只是步驟不同（步驟從 steps.js 或課文來）。
// 出聲：按麥克風講，手機聽。不出聲：用點的把句子一塊一塊排出來，按「對答案」（tiles.js）。兩種都是 App 說對不對，不是他自己猜。
import { $, $$, C, ico, pic, heardText, retryText, replayLine, answer, lamp, hear, hearBtns, speak, quiet, hush, esc, wait, shuffle, choose, whom, kkOf, noMic, micErr, lineOf, btns, modeBtn, showMode, onFlip, tail, isZero } from './ui.js';
import { st, save } from './store.js';
import { verdict, missing, plain, hit, musing, repair, NEAR } from './match.js';
import { preload, play } from './voice.js';
import { chips, chipsHtml, chipHtml, bigHtml, rubyHtml, roma, para, quo, czAt, line } from './text.js';
import { phones } from './phones.js';
import { formHtml, explanation, ruleHtml, seeRule, challenge } from './usage.js';
import { fill } from './particles.js';
import { points, whole, pronunciation, paint, wipe, advice, card, compare, wire, mini } from './rate.js';
import { ill, illOf, load, sceneOf, eventOf } from './ill.js';
import { pieces, sounds, TRAY, bankFoot, arrange, grade, praise } from './tiles.js';

const L = () => st().lang;
const src = h => `audio/${L()}/${h}.mp3`;
const NAME = () => L() === 'ja' ? '日文' : '英文';

// 這一句配的圖。複習的句子看它是哪一課的；場合的句子只配看得到的東西；故事的句子有自己的圖
const art = (s, cs, c) => { if (s.art) return [s.art]; const [t, no] = (s.rid || '').split(':'); return illOf(L(), cs, { t: s.t, no: t === 'z' ? +no : c.no, fresh: s.show, noun: t === 's' || !!c.noun }); };
let P = new Map(), T = new Map();                                          // 這次每一句念得多準（最好的一次）；不出聲的排得怎樣（2 一次就對、1 第二次、0 還不熟）
export const expect = v => { window.__ok = v; };                                  // 自動測試用：現在的正確答案

// ---- 畫面：上面進度，中間一件事，下面一顆最該按的按鈕 ----
export function scr(box, tag, mid, foot, cls = '') {
  const d = document.createElement('div');
  d.className = 'scr in ' + cls;
  d.innerHTML = `<div class="tag">${tag}</div><div class="mid hl">${mid}</div><div class="foot">${foot}</div>`;
  box.replaceChildren(d);
  return d;
}
export const setTag = (d, t, cls = '') => { const e = $('.tag', d); e.innerHTML = t; e.className = 'tag ' + cls; };
export const setFoot = (d, h) => { const f = $('.foot', d); f.innerHTML = h; f.classList.remove('up'); void f.offsetWidth; f.classList.add('up'); };
export const next = (t = '下一步', a = 'next') => `<div class="stack"><button class="cta" data-a="${a}">${t}</button></div>`;
// 下面的麥克風：左邊是幫忙（提示、再聽一次），右邊永遠是跳過。不出聲模式（先聽、先看的那一頁）換成一顆大按鈕
const micFoot = (label, { help = [], rest = false, msg = '', skip = '跳過' } = {}) => {
  const left = `<span>${help.filter(Boolean).map(([a, t]) => `<button class="lk" data-a="${a}">${t}</button>`).join('')}</span>`, right = `<span><button class="lk dim" data-a="skip">${skip}</button></span>`;
  return quiet()
    ? `<div class="stack"><button class="cta" data-a="said">記住了，考考我</button></div><div class="lrow q">${left}<span></span>${right}</div>`
    : `<p class="heard">${msg || (st().seen.mic ? '' : '手機會問能不能用麥克風，<br>按「允許」。')}</p><div class="lrow">${left}${lamp(label, rest)}${right}</div>`;
};

// 先放一次示範，放完才換他：上面那行字會跟著變，麥克風亮起來
async function demo(d, s, then, rate = 1) {
  const b = $('.lamp', d), on = () => d.isConnected && (!b || (b.isConnected && b.dataset.s === 'idle'));
  await wait(260);
  if (on()) await speak(s, { v: 0, rate, box: $('.hl', d) });
  if (!d.isConnected || (b && !b.isConnected)) return;                     // 示範還沒放完他就講了：畫面已經往下，不要再動
  if (b) { b.classList.remove('rest'); if (b.dataset.s === 'idle') $('.lamphint', d).textContent = $('.lamphint', d).dataset.t; }
  if ($('.tag', d).classList.contains('pre')) setTag(d, then, 'now');
}

// 等他按旁邊的按鈕。麥克風先不用、換出聲／不出聲：都是 redo（這一步重畫）
const tapped = d => Promise.race([choose(d), onFlip()]).then(a => { if (a === 'nomic') noMic(); return a === 'nomic' || a === 'flip' ? 'redo' : a; });
// 收一次音。xs：可能要講的句子。回傳 { v 聽到的 }；按了旁邊的按鈕是 { a }；離開是 null。ready：示範放完沒；now：直接開始聽；o：停多久才算講完（ui.js 的 hear）
async function ear(d, xs, ready, now, o) {
  for (;;) {
    const tap = tapped(d), q = await Promise.race([hear(d, ready, xs, now, o).then(v => ({ v })), tap.then(a => ({ a }))]);
    ready = null;
    now = false;
    if ('a' in q) { if (q.a === null) return null; hush(); return { a: q.a }; }
    if (q.v.gone) { if (!d.isConnected) return null; const a = await tap; if (a === null) return null; hush(); return { a }; }
    if (!q.v.err && !st().seen.mic) { st().seen.mic = 1; save(); }
    if (!q.v.silent && (q.v.alts?.length || Math.min(...(q.v.fit?.length ? q.v.fit : [99])) <= NEAR[L()])) return q;
    const h = $('.heard', d);
    if (h) h.innerHTML = micErr(q.v);                                      // 麥克風不能用：讓他先不出聲也能上課
  }
}
// 等他講一次。回傳 { lv, heard, n 準確度, pro, clip, … }；按了旁邊的按鈕回傳 { a }，換成出聲／不出聲是 redo（這一步重畫）；離開回傳 null
async function say(d, x, cs, ready, now, retry) {
  expect(plain(L(), x.t));
  showMode();
  if (quiet()) { const a = await tapped(d); if (a === null) return null; if (a === 'said') return { lv: 2, said: true }; hush(); return { a }; }
  const q = await ear(d, [x], ready, now, { retry });
  if (!q || q.a) return q;
  const r = verdict(L(), x, cs, q.v.alts, q.v.fit && { fit: q.v.fit[0], as: q.v.as[0] }), n = points(q.v.pro);
  const raw = q.v.alts[0], thinking = musing(L(), raw, plain(L(), x.t)) && r.level !== 2;
  return { ...r, raw, lv: thinking ? 0 : r.level || +(n >= 80 && whole(x, cs, q.v.pro)), n, pro: q.v.pro, clip: q.v.clip };
}
// 沒聽清楚時保留辨識原文，標記沒對上的詞。
const near = r => heardText(r.raw);
function lost(d, cs, r) {
  const m = missing(cs, r), n = m.filter(Boolean).length, el = $$('.hl .cp', d);
  if (cs.length < 2 || !n || n === cs.length) return near(r) || '跟著聲音慢慢念就好';
  if (el.length === cs.length) el.forEach((e, i) => e.classList.toggle('ms', m[i]));
  const zh = cs.filter((c, i) => m[i] && quo(c)).map(c => `「${esc(quo(c))}」`);
  return zh.length === n && n < 3 ? `${zh.join('')}這裡沒聽清楚` : '框起來的地方沒聽清楚';
}

// 跟著念：聽示範 → 換他 → 停在結果，他自己決定再念一次還是往下
async function follow(d, s, cs, label, now) {
  const r = await say(d, s, cs, demo(d, s, now));
  if (r === null) return null;
  if (r.a) return r.a;                                                     // skip 跳過、redo 換成出聲／不出聲
  return r.said ? 'said' : settle(d, s, cs, r, label);                     // said：不出聲的看好了，接著蓋起來排
}

// ---- 不出聲 ----
// 標題換個說法：「自己講」→「自己排」
const quietTag = t => t.replace(/講講看|再講一次/, '排排看').replace(/(自己|直接)講/, '$1排').replace('先講之前學的', '先複習之前學的');
const bricks = (s, c) => { const o = { own: c.own, dict: c.dict }; return s.m && L() === 'ja' ? sounds(s, c.no, o) : pieces(s, o); };      // 日文的新詞照音拆，其他的照詞拆
const laid = r => ({ ok: true, good: grade(r) > 0, title: praise(r), text: r.alt ? `<b lang="${L()}">${esc(r.mine)}</b> 這樣講也對。課裡教的是上面這句` : '', again: '再排一次' });
const quizCard = q => card(q.ok, q.title, q.text);
// 排一句。top：上面放什麼（圖、中文）；view：排對了給他看什麼；once：考一考，只能按看答案，不給逐字提示
// 排對了停在結果，想再排幾次都可以。回傳 ok 一次就排對、weak 第二次才對、miss 還不熟、skip 跳過、no（once）沒排對、redo 換成出聲；離開是 null
async function lay(box, s, c, { tag, top, view, note, once, skip, help, go = s.go || '下一步' }) {
  for (let best = 0; ;) {
    const d = scr(box, quietTag(tag), top, TRAY + bankFoot(once ? { help: [['show', '看答案']], skip } : { help, skip }), 'lay');
    showMode();
    const r = await arrange(d, bricks(s, c));
    if (r === null) return null;
    hush();
    if (r.a) return once && r.a === 'show' ? 'no' : r.a;
    best = Math.max(best, grade(r));
    T.set(s.t, best);
    const e = scr(box, '排對了', view + (best > 1 && note?.() || ''), ''), q = laid(r);
    e.classList.add('rated');
    answer(e, true);
    setFoot(e, quizCard(q) + compare('') + (once ? next(go) : pair({ q }, go)));
    wire(e, s, '');
    speak(s, { v: 0, box: $('.hl', e) });
    const a = await rest(e);
    if (a === null) return null;
    hush();
    if (a !== 'again') return ['miss', 'weak', 'ok'][best];
    if (!quiet()) return 'redo';
  }
}

// 句子、手機聽成的文字、發音參考分開說。沒聽清楚不拿推測的答案打分。
function report(box, x, cs, r, was) {
  const heard = heardText(r.raw, !r.wrong ? x : null, true);
  if (r.wrong) return quizCard({ ...r.wrong, text: (L() === 'ja' && heard ? `<span class="asr">${heard}</span>` : '') + r.wrong.text });
  if (!r.lv) {
    wipe(box);
    const where = L() === 'ja' && heard ? '' : lost(box, cs, r);
    return card(false, '沒聽清楚', [heard && `<span class="asr">${heard}</span>`, where !== heard && where].filter(Boolean).join(''));
  }
  const bad = paint(box, r.pro, x, cs), note = advice(bad);
  const title = r.lv === 2 ? '講對了' : '大致對上了';
  const text = heard ? `<span class="asr">${heard}</span>` : '';
  const tip = bad ? `<span class="key">可以再聽聽${esc(bad.where || `「${bad.txt}」`)}</span>` : '';
  return card(true, title, text + tip, pronunciation(r.n, was, note, heard));
}
const good = r => r.q ? r.q.good : !!r.lv;    // 可以往下了：亮的是往下那顆，不然亮的是再念一次。兩顆永遠都在
const againText = t => quiet() ? `${ico('again')}${t || '再排一次'}` : `${ico('mic')}再念一次`;
const pair = (r, t) => `<div class="two"><button class="${good(r) ? 'sub' : 'cta'}" data-a="again">${againText(r.q?.again)}</button><button class="${good(r) ? 'cta' : 'sub'}" data-a="next">${t}</button></div>`;
// 停在結果等他按。這時候換出聲／不出聲：結果留著，只有「再念一次」跟著換成「再排一次」
async function rest(d) {
  for (const tap = choose(d); ;) {
    const a = await Promise.race([tap, onFlip()]), b = a === 'flip' && $('[data-a=again]', d);
    if (a !== 'flip') return a;
    if (b) b.innerHTML = againText();
  }
}

// 念完停在這裡：句子對不對、發音參考、聽自己的跟示範比。再念幾次都可以，按了才往下。
// 回傳 ok 講對了、weak 聽得懂可是不太準、miss 沒講出來（後兩種等一下會再練一次）、redo 換成不出聲再練；離開回傳 null
async function settle(d, x, cs, r, label = '按一下，再念一次') {
  const mid = $('.mid', d);
  let best = r, was;
  for (;;) {
    d.classList.add('rated');
    setTag(d, r.lv ? '聽聽看，跟示範比一比' : '想好可以再念一次');
    setFoot(d, report(mid, x, cs, r, was) + compare(r.clip) + pair(r, x.go || '下一步'));
    wire(d, x, r.clip);
    const a = await rest(d);
    if (a === null) return null;
    hush();
    if (best.lv && best.n !== null) P.set(x.t, Math.max(best.n, P.get(x.t) || 0));
    if (a !== 'again') return !best.lv ? 'miss' : best.n !== null && best.n < 60 ? 'weak' : 'ok';
    if (quiet()) return 'redo';
    wipe(mid);
    setTag(d, '換你，再念一次', 'now');
    setFoot(d, micFoot(label));
    const m = await say(d, x, cs, null, true);
    if (m === null) return null;
    if (m.a) continue;                                                     // 不念了：回到剛剛的結果
    if (r.n !== null) was = r.n;
    r = m;
    if (r.lv > best.lv || (r.lv === best.lv && r.n > best.n)) best = r;
  }
}
// 對話裡他講完一句：停在他那一句，按了對方才接著講。念得怎樣看得到，想再練就再念，幾次都可以。
// b：他那一句的泡泡；o：{ x 哪一句, cs, r 念得怎樣 }，不出聲的 r 是 { q：{ ok, good, title, text, again } }；more()：再來一次，回傳新的 o，沒講是 undefined，離開是 null
export async function stay(d, b, o, more, go = '繼續') {
  for (let was; ;) {
    const { x, cs, r } = o, chat = b.parentElement;
    mini(b, x, r);
    setFoot(d, (r.q ? quizCard(r.q) : report(b, x, cs, r, was)) + pair(r, go));
    chat.scrollTo({ top: chat.scrollHeight, behavior: 'smooth' });
    const a = await rest(d);
    if (a === null) return null;
    hush();
    if (a !== 'again') return o;
    wipe(b);
    const m = await more();
    if (m === null) return null;
    if (m) { if (r.n != null) was = r.n; o = m; }
  }
}

// ---- 對話的畫面 ----
// 上面現場圖和情境，中間一來一回的泡泡，底下換他做事。add(誰, 句子, 拆好的)：多一個泡泡
function room(box, tag, top) {
  const d = document.createElement('div');
  d.className = 'scr in talkbox';
  d.innerHTML = `<div class="tag">${tag}</div><div class="chat">${top}</div><div class="foot"></div>`;
  box.replaceChildren(d);
  const chat = $('.chat', d), down = tail(chat);
  const add = (w, x, cs) => { const b = document.createElement('div'); b.className = `bub ${w} hl in`; b.innerHTML = `${x.by ? `<small class="by">${ill(x.pic, 'av')}${esc(x.by)}</small>` : ''}${chipsHtml(cs, { one: true })}${para('mean sm', x.zh)}`; replayLine(b, x); chat.append(b); down(); return b; };      // by：好幾個人在場的時候，是誰講的
  return { d, chat, down, add };
}
// 不出聲：對話裡的這一句用排的。回傳 { r 排得怎樣, g 幾分 }、{ a } 按了別的（跳過、換成出聲）；離開是 null。last：對方剛剛說的，可以再聽
async function put(d, x, c, down, title, text, last) {
  setFoot(d, `<div class="turn sp"><div><small>${title}</small>${para('', text)}</div>${last ? `<button class="re" data-a="re" aria-label="再聽對方說">${ico('play')}再聽</button>` : ''}</div>${TRAY}${bankFoot()}`);
  showMode();
  down();
  const z = await arrange(d, pieces(x, c), { re: async () => { if (last) await speak(last[0], { v: 0, box: last[1] }); } });
  if (!z || z.a) return z;
  T.set(x.t, grade(z));
  return { r: { q: laid(z) }, g: grade(z) };
}
const keep = (x, r) => { if (r?.lv && r.n != null) P.set(x.t, Math.max(r.n, P.get(x.t) || 0)); return r; };      // 對話裡念得多準也記下來
// 停在他講完的那一句，按「再念一次」就再來。回傳新的 { x, cs, r }；沒講是 undefined，離開是 null。給 stay 用
const redo = (d, x, cs, c, down, text) => async () => {
  for (;;) {
    if (quiet()) { const z = await put(d, x, c, down, '再排一次', text); if (z?.a === 'redo') continue; return z && (z.a ? undefined : { x, cs, r: z.r }); }
    setFoot(d, `<div class="turn"><small>再念一次</small>${para('', text)}</div>${micFoot('按一下，開口講')}`);
    down();
    const m = await say(d, x, cs, null, true);
    return m === null ? null : m.a ? undefined : { x, cs, r: keep(x, m) };
  }
};

// ---- 把一件事講清楚：他這次講到了哪幾點 ----
// o：{ x 那一點, cs 拆好的, st 還沒講是空的, … }。一次比好幾種：剩下的從頭接起來（全部、少一點…）、每一點單獨
const runs = l => [...l.map((_, i) => l.slice(0, l.length - i)), ...l.slice(1).map(o => [o])];
const glue = l => l.length > 1 ? { t: l.map(o => o.x.t).join(' '), r: l.map(o => o.x.r || '').join(' ') } : l[0].x;
const slack = l => NEAR[L()] + 2 * (l.length - 1);                        // 接越多句，差的加起來越多，放寬一點
// 這一點的關鍵字講到第幾個字才出現：看他先講哪一點
const place = (o, t) => { const j = L() === 'ja' ? '' : ' ', w = t.split(j); for (let i = 1; i <= w.length; i++) if (hit(L(), o.x.p, w.slice(0, i).join(j))) return i; return 999; };
// 他講到了哪幾點，照他講的順序。字對得上就算（換個說法也可以）；聲音就是那幾句的也算
function told(left, way, v) {
  // 「なんだっけ」這種自言自語、「もう一度お願いします」這種求救，剛好有那一點的字也不算講到
  const own = o => plain(L(), o.x.t), says = (o, a) => hit(L(), o.x.p, a) && !musing(L(), a, own(o)) && (!repair(L(), a) || repair(L(), own(o)) || left.filter(x => hit(L(), x.x.p, a)).length > 1);
  const alts = v.alts || [], sure = way[(v.fit || []).findIndex((f, i) => f <= slack(way[i]))] || [], on = a => left.filter(o => says(o, a)), got = left.filter(o => sure.includes(o) || alts.some(a => says(o, a)));
  if (got.length < 2 || got.length === sure.length) return got;
  const t = alts.reduce((a, b) => on(b).length > on(a).length ? b : a);
  return got.map((o, i) => [place(o, t), i, o]).sort((a, b) => a[0] - b[0] || a[1] - b[1]).map(x => x[2]);
}
// 聽完了：先看講到哪幾點，再照那幾點打分數（rate），切開來一點一個。got：[[哪一點, 念得怎樣], …]
const covers = (left, way) => async (v, rate) => {
  const book = way[(v.fit || []).findIndex((f, i) => f <= slack(way[i]))] || [];      // 照課文講的那幾點
  let l = told(left, way, v);
  const sure = l.length > 0;
  if (!sure && !v.alts?.some(a => repair(L(), a))) l = way[(v.fit || []).indexOf(Math.min(...v.fit || []))] || way[way.length - 1];      // 字全聽歪了：看聲音像哪一句
  const ph = l.map(o => phones(L(), o.x, o.cs));
  let at = 0, pro = null;
  if (l.length && ph.every(Boolean)) pro = await rate(ph.flatMap(p => { const q = p.ph.map(([k, s]) => [k + at, s]); at += p.of.length; return q; }));
  if (pro && pro.u.length !== at) pro = null;
  at = 0;
  const got = l.map((o, i) => {
    const m = ph[i]?.of.length || 0, u = pro?.u.slice(at, at += m), n = u?.map((_, k) => ph[i].ph.filter(q => q[0] === k).length), one = u && { u, all: u.reduce((s, x, k) => s + (x ? x[3] * n[k] : 0), 0) / Math.max(1, u.reduce((s, x, k) => s + (x ? n[k] : 0), 0)) }, p = points(one);
    if (!sure) return p >= 80 && whole(o.x, o.cs, one) ? [o, { lv: 1, n: p, pro: one }] : null;      // 每個音都念準了就算講到
    return [o, one && (book.includes(o) || (p >= 60 && whole(o.x, o.cs, one))) ? { lv: 1, n: p, pro: one } : { lv: 1, n: null, pro: null }];      // 分數是照課文那幾句打的，講的是別的說法就不打
  }).filter(Boolean);
  return { got, pro };
};

// 不要這樣講的那句：外語、羅馬拼音、字面的意思、對方聽起來怎樣
export const plainLine = x => `<span class="ln" data-lang="${L()}"><span class="fo" lang="${L()}">${L() === 'ja' ? x.t.split(/\s+/).map(rubyHtml).join('') : esc(x.t)}</span>${x.r ? `<span class="ro">${esc(x.r)}</span>` : ''}</span>`;
const wrong = x => `<div class="ng"><small>${ico('x')}先不要這樣講</small>${plainLine(x)}<p class="lit">「${esc(x.zh)}」</p>${para('why', x.why)}</div>`;

// ---- 每一種步驟 ----
export const DO = {
  gapJa: (box, s) => fill(box, s, scr),
  async frame(box, s, c) {
    const rows = s.items.map(x => `<div class="it hl">${line(L(), { ...x, no: c.no })}${btns(x)}</div>`).join('');
    const d = scr(box, '這個句型什麼時候用？',
      `${para('say', s.title)}<div class="rows">${rows}</div>${s.note ? para('frameNote', '看第一句，' + explanation(s.note)) : ''}`,
      `<p class="note">金色是這組句子可以替換的部分</p>${next('開始練習')}`, 'list frameStudy');
    if (await choose(d) === null) return null;
    hush();
    return 'ok';
  },
  // 看懂兩種說法，再把對話的情境換掉。錯了只解釋剛選的那一項，等他自己重選。
  async usage(box, s, c) {
    const { q, answer: right } = s;
    if (!s.review) {
      const d = scr(box, '為什麼這樣說', ruleHtml(q, s.example), next('換個情境試試') + '<button class="lk" data-a="skip">先跳過</button>', 'useStep');
      const a = await choose(d);
      hush();
      if (a === null) return null;
      if (a === 'skip') return 'skip';
    }
    const options = shuffle([0, 1]).map(i => `<button data-a="${i === right ? 'ok' : 'try'}">${formHtml(q[2 + i])}</button>`);
    const prompt = para('ask cue', q[2 + right][3]);
    const d = scr(box, s.review ? '換個情境，還記得嗎？' : '這次怎麼說？',
      `${prompt}<div class="opts pick usePick">${options.join('')}</div><p class="useReply" role="status"></p>`,
      '<div class="useLinks"><button class="lk" data-why>再看說明</button><button class="lk" data-a="skip">先跳過</button></div>', 'useStep');
    let clean = true;
    $('[data-why]', d).onclick = () => { clean = false; seeRule(s); };
    expect('ok');
    for (;;) {
      const a = await choose(d);
      if (a === null) return null;
      if (a === 'skip') return 'skip';
      if (a === 'ok') break;
      clean = false;
      answer(d, false, '再想一下，可以重選');
      $('[data-a=try]', d).classList.add('nope');
      $('.useReply', d).textContent = explanation(q[3 - right][2]);
    }
    const drill = s.review && !s.extra && challenge(C().zby[s.no], true);
    const e = scr(box, '', `${prompt}<div class="useNote"><div class="useRow good">${formHtml(q[right + 2])}<p>${esc(explanation(q[right + 2][2]))}</p></div></div>`,
      next(drill ? (quiet() ? '換你排一句' : '換你講一句') : s.go || '繼續') + '<button class="lk" data-why>再看說明</button>', 'useStep');
    $('[data-why]', e).onclick = () => seeRule(s);
    answer(e, true, clean ? '選對了' : '這次選對了');
    if (await choose(e) === null) return null;
    hush();
    if (drill) {
      const result = await DO.recall(box, drill, { ...c, own: drill.own });
      if (result === null) return null;
      if (result !== 'ok') return 'miss';
    }
    return clean ? 'ok' : 'miss';
  },
  // 新的詞：聽 → 跟著念。不出聲：聽 → 蓋起來，日文一個音一個音排、英文挑出那個字
  async block(box, s, c) {
    const cs = chips(L(), s, c.own, c.dict), kk = L() === 'en' ? kkOf(s.t) : '', im = ill(art(s, cs, c)), big = `${im}${bigHtml(L(), s)}${kk ? `<p class="kk">${esc(kk)}</p>` : ''}${para('mean', s.zh)}`;
    for (;;) {
      const d = scr(box, '先聽', `${big}
        ${s.note ? `${para('note', s.note)}` : ''}${c.first && kk ? '<p class="note first">大字下面那排是音標，看不懂沒關係，跟著聲音念就好。</p>' : ''}
        ${hearBtns(s)}`, micFoot('按一下，跟著念', { rest: true }));
      $('.tag', d).classList.add('pre');
      const r = await follow(d, s, cs, '按一下，跟著念', quiet() ? '看著念，嘴巴動就好' : '換你，跟著念'), z = r === 'said' ? await lay(box, s, c, { tag: `${NAME()}蓋起來，排排看`, top: im + para('ask', s.zh), view: big }) : r;
      if (z !== 'redo') return z === 'skip' ? 'ok' : z;
    }
  },

  // 拼起來：看著念一次 → 把外語蓋起來，看中文再講一次
  async join(box, s, c) {
    const cs = chips(L(), s, c.own, c.dict);
    for (;;) {
      const d = scr(box, '先聽', `${ill(art(s, cs, c))}${chipsHtml(cs, { big: true, one: true })}${para('mean', s.zh)}${whom(s)}${s.note ? `${para('note', s.note)}` : ''}${hearBtns(s)}`, micFoot('按一下，念整句', { rest: true }));
      $('.tag', d).classList.add('pre');
      const r = await follow(d, s, cs, '按一下，念整句', quiet() ? '看著念，嘴巴動就好' : '換你，念一整句');
      if (r === null) return null;
      if (r === 'skip') return 'ok';
      if (s.read && r !== 'redo') return r === 'said' ? 'ok' : r;          // 補念：看著念一次就好
      if (r !== 'redo') break;
    }
    return DO.recall(box, { ...s, k: 'recall', tag: `${NAME()}蓋起來，再講一次`, cue: '', note: '', u: 0 }, c);      // u：能對誰講，前一頁寫過了
  },

  // 換一個詞：新的那個看得到，其他的只留中文，自己拼
  async swap(box, s, c) {
    const nu = chips(L(), s, c.own, c.dict).filter(x => s.show?.includes(x.k) && quo(x));
    return DO.recall(box, { ...s, tag: nu.length === 1 ? `換成「${esc(nu[0].zh)}」，用${NAME()}講講看` : `自己拼一句，用${NAME()}講講看`, hint: 1, swap: true }, c);
  },

  // 看中文，自己講。順序、單詞和答案由他自己點開。不出聲用排的
  async recall(box, s, c) {
    const cs = chips(L(), s, c.own, c.dict), show = new Set(s.show || []), im = ill(art(s, cs, c));
    let hint = s.hint || 0, got = null, peek = false, msg = '', tag = s.tag || `用${NAME()}講講看`, retry;      // hint：0 只有中文、1 看得到順序、2 看答案
    const proud = () => s.swap && !peek && c.proud?.() ? '<p class="note g">這一句沒有人教你，是你自己拼出來的。</p>' : '';
    for (;;) {
      if (quiet()) {
        const nu = cs.filter(x => show.has(x.k) && x.zh);                  // 還沒學過的那一塊：先告訴他是什麼意思
        const z = await lay(box, s, c, { tag, top: `${im}${s.cue ? para('scene', s.cue) : ''}${para('ask', s.zh)}${nu.length && nu.length < cs.length ? chipsHtml(nu) : ''}`, view: `${im}${chipsHtml(cs, { big: true, one: true })}${para('mean', s.zh)}${whom(s)}`, note: proud });
        if (z === 'redo') continue;
        return z === 'skip' ? 'miss' : z;
      }
      const full = hint >= 2;
      const d = scr(box, full ? '先聽' : tag, `
        ${im}${s.cue ? `${para('scene', s.cue)}` : ''}${para('ask', s.zh)}
        ${hint ? chipsHtml(cs, { mask: full ? null : x => !show.has(x.k) }) : ''}${hint === 1 && !msg ? '<p class="note">想不起來，就點問號看。</p>' : full ? hearBtns(s) : ''}`,
      micFoot(full ? '按一下，跟著念' : '按一下，講講看', { help: [!full && (hint ? ['show', '看答案'] : ['hint', '提示'])], rest: full, msg }), hint ? '' : 'solo');
      let ready = null;
      if (full) { $('.tag', d).classList.add('pre'); ready = demo(d, s, '換你，跟著念'); }
      d.addEventListener('click', e => {                                   // 點問號：只掀開那一格
        const b = e.target.closest('.cp.off'), i = b ? $$('.cp', d).indexOf(b) : -1;
        if (i < 0) return;
        show.add(cs[i].k);
        peek = true;
        b.outerHTML = chipHtml(cs[i], false);
        const h = C().snd[cs[i].j] || C().snd[cs[i].k];
        if (h) play(src(h[0]), { rate: st().set.rate });
      });
      const r = await say(d, s, cs, ready, false, retry);
      if (r === null) return null;
      if (r.a === 'redo') continue;
      if (r.a === 'hint') { hint = 1; msg = ''; tag = '想不起來，可以點問號'; continue; }
      if (r.a === 'show') { hint = 2; peek = true; msg = L() === 'ja' && retry ? retryText(retry.raw, s, true) : ''; continue; }
      if (r.a === 'skip') { got = 0; break; }
      if (r.lv && !full) {
        got = peek ? 0 : 1;
        const e = scr(box, '', `${im}${chipsHtml(cs, { big: true, one: true })}${para('mean', s.zh)}${whom(s)}${proud()}`, '');
        speak(s, { v: 1, box: $('.hl', e) });
        const z = await settle(e, s, cs, r);
        if (z === null) return null;
        if (z === 'redo') continue;
        if (got && z === 'weak') return 'weak';
        break;
      }
      if (full) {                                                          // 看著答案念：念得怎樣都停在結果
        const z = await settle(d, s, cs, r);
        if (z === null) return null;
        if (z === 'redo') continue;
        got = 0;
        break;
      }
      retry = r;
      tag = '這次沒聽清楚';
      msg = retryText(r.raw, s, false, !hint);
    }
    return got ? 'ok' : 'miss';
  },

  // 考一考：聽不出來或排錯先留在原題，自己決定要不要對照範例
  async check(box, s, c) {
    const cs = chips(L(), s, c.own, c.dict), im = ill(art(s, cs, c)), ans = chipsHtml(cs, { big: true, one: true }) + para('mean', s.zh) + whom(s) + hearBtns(s);
    let retry = null;
    for (;;) {
      const top = im + para('ask', s.zh), q = quiet();
      let r = null, ok = false;
      if (q) {
        const z = await lay(box, s, c, { tag: s.tag, top, view: im + ans, once: true, skip: '不會', go: '下一句' });
        if (z === 'redo') continue;
        if (z !== 'no') return z === 'skip' ? 'miss' : z;
      } else {
        const d = scr(box, retry ? '這次沒聽清楚' : s.tag, top, micFoot('按一下，講講看', { help: [['show', '看答案']], msg: retry ? retryText(retry.raw, s) : '', skip: '不會' }), 'solo');
        r = await say(d, s, cs, null, false, retry);
        if (r === null) return null;
        if (r.a === 'redo') continue;
        if (r.a && r.a !== 'show') return 'miss';
        if (r.a === 'show') r = retry;
        else if (!r.lv) { retry = r; continue; }
        else ok = true;
      }
      const two = q ? '<button class="cta" data-a="no">還不會</button><button class="sub" data-a="yes">我會，只是點錯了</button>' : '<button class="cta" data-a="yes">我會，只是講得不一樣</button><button class="sub" data-a="no">還不會</button>';
      const e = scr(box, ok ? '講對了' : '這裡教的是這樣講', im + ans, ok ? next('下一句') : `${r?.raw ? `<p class="heard">${heardText(r.raw, s, true)}</p>` : ''}<div class="stack">${two}</div>`);
      if (ok) answer(e, true, q ? '排對了' : '講對了');
      speak(s, { v: 0, box: $('.hl', e) });
      const a = await choose(e);
      if (a === null) return null;
      hush();
      return a === 'no' ? 'miss' : 'ok';
    }
  },

  // 上到一半，停一下：剛剛學的都在這裡，看一看、點來聽。累了可以先休息，下次從這裡接著上
  async pause(box, s, c) {
    const rows = s.items.map(x => `<div class="it hl">${ill(art({ ...x, rid: '' }, chips(L(), x, c.own, c.dict), c), 'tiny') || '<i class="ill tiny"></i>'}${lineOf(x)}${btns(x)}</div>`);
    const d = scr(box, '上到一半了，停一下', `<h1 class="big">剛剛學了這些</h1><p class="note">看一看、點喇叭聽一聽，不用背。</p><div class="rows">${rows.join('')}</div>`, `<div class="stack"><button class="cta" data-a="next">繼續</button><button class="lk" data-a="rest">先休息，下次從這裡接著上</button></div>`, 'list');
    const a = await choose(d);
    if (a === null) return null;
    hush();
    if (a === 'rest') { c.rest?.(); return null; }
    return 'ok';
  },

  // 說明：一次講一件事
  async tip(box, s, c) {
    const cs = s.t ? chips(L(), s, c.own, c.dict) : null;
    const d = scr(box, '', `${cs && ill(art(s, cs, c), 'sm') || `<div class="pic sm">${pic('lightbulb')}</div>`}${para('ask', s.title)}${para('say', s.text)}${cs ? chipsHtml(cs) + `${para('mean sm', s.zh)}` + hearBtns(s) : ''}`, next('知道了'));
    if (cs) speak(s, { v: 0, box: $('.hl', d) });
    if (await choose(d) === null) return null;
    hush();
    return 'ok';
  },

  // 對比：這種情況很容易這樣講 → 對方聽起來怎樣 → 那要怎麼講。不好的那句不放聲音，免得耳朵記到錯的
  async versus(box, s, c) {
    const cs = chips(L(), s, c.own, c.dict);
    const top = para('say cue', s.cue) + ill(art(s, cs, c));                // 兩頁上面一樣：情況沒變，只有講的那句換掉
    let d = scr(box, '先看這個情況', `${top}${wrong(s.bad[0])}`, next('那要怎麼講？'));
    if (await choose(d) === null) return null;
    d = scr(box, '這樣講就好', `${top}${chipsHtml(cs, { big: true, one: true })}${para('mean', s.zh)}${whom(s)}${s.note ? para('note', s.note) : ''}${hearBtns(s)}`, next('知道了'));
    $('.tag', d).classList.add('g');
    speak(s, { v: 0, box: $('.hl', d) });
    if (await choose(d) === null) return null;
    hush();
    return 'ok';
  },

  // 選一句：這種情況會怎麼講。選錯了寫對方聽起來怎樣，可以再選；選對了停在結果，把別句為什麼不行列出來
  async pick(box, s, c) {
    const cs = chips(L(), s, c.own, c.dict), opts = shuffle([{ ...s, ok: 1 }, ...s.bad]);
    let bad = 0;
    expect('ok');
    const d = scr(box, '你會怎麼講？', `${para('ask cue', s.cue)}<div class="opts pick say">${opts.map((o, i) => `<button data-a="${o.ok ? 'ok' : i}">${plainLine(o)}<em class="lit" hidden>「${esc(o.zh)}」</em>${o.ok ? '' : `<em class="why" hidden>${esc(o.why)}</em>`}</button>`).join('')}</div>`, `<div class="stack"><button class="lk" data-a="zh">看不懂？顯示中文</button></div>`);
    for (;;) {
      const a = await choose(d);
      if (a === null) return null;
      if (a === 'ok') break;
      if (a === 'zh') { $$('.lit', d).forEach(e => { e.hidden = false; }); $('[data-a=zh]', d).hidden = true; continue; }
      const b = $(`.pick [data-a="${a}"]`, d);
      bad++;
      answer(d, false, '這次選錯了，再試一次');
      b.classList.add('nope');
      b.disabled = true;
      $$('em', b).forEach(e => { e.hidden = false; });
    }
    const e = scr(box, bad ? '是這一句' : '選對了', `${para('say cue', s.cue)}${ill(art(s, cs, c))}${chipsHtml(cs, { big: true, one: true })}${para('mean', s.zh)}${s.note ? para('note', s.note) : ''}${hearBtns(s)}<div class="nos"><small>這些先不要講</small>${s.bad.map(x => `<p><b lang="${L()}">${L() === 'ja' ? x.t.split(/\s+/).map(rubyHtml).join('') : esc(x.t)}</b>「${esc(x.zh)}」${esc(x.why)}</p>`).join('')}</div>`, next());
    answer(e, true, bad ? '這次答對了' : '選對了');
    speak(s, { v: 0, box: $('.hl', e) });
    if (await choose(e) === null) return null;
    hush();
    return 'ok';
  },

  // 看出來（文法）：學過的句子排在一起，要看的地方亮著。先自己想，按了才看答案
  async spot(box, s, c) {
    const lit = (t, html) => t.split(/(<[^>]+>)/).map(p => (p[0] === '<' ? `<mark>${html(p.slice(1, -1))}</mark>` : html(p))).join('');
    const fo = x => (L() === 'ja' ? x.hi.split(/\s+/).map(w => lit(w, rubyHtml)).join('') : lit(x.hi, esc)), ro = x => (x.hr ? `<span class="ro">${lit(x.hr, esc)}</span>` : '');
    const d = scr(box, '先看一看', `${para('ask', s.title)}<div class="rows">${s.items.map(x => `<div class="it hl"><span class="ln" data-lang="${L()}"${czAt(x)}><span class="fo" lang="${L()}">${fo(x)}</span>${ro(x)}<span class="zh">${esc(x.zh)}</span></span>${btns(x)}</div>`).join('')}</div>`, next('看答案', 'see'), 'list spot');
    if (await choose(d) === null) return null;
    $('.rows', d).insertAdjacentHTML('beforebegin', `<div class="got">${para('say', s.text)}</div>`);
    d.classList.add('seen');
    setTag(d, '原來是這樣', 'g');
    setFoot(d, next('知道了'));
    if (await choose(d) === null) return null;
    hush();
    return 'ok';
  },

  // 變一變（文法）：一組字從這個樣子變成那個樣子，先從頭播一遍，再一個一個考。錯的只給看，不給聲音
  async change(box, s, c) {
    const it = s.items, html = t => (L() === 'ja' ? rubyHtml(t) : esc(t));
    // 變的是哪一截：從前面數，第一個不一樣的地方開始亮（切在漢字的讀音中間，就整個字亮）
    const tail = x => {
      const a = x.was.t, b = x.t;
      let i = 0;
      while (i < a.length && a[i] === b[i]) i++;
      const cut = /[^ぁ-ゖ\]]*\[[^\]]*$/.exec(b.slice(0, i));
      if (cut) i = cut.index;
      return i < b.length ? `${html(b.slice(0, i))}<mark>${html(b.slice(i))}</mark>` : html(b);
    };
    const word = (h, r) => `<span class="cw"><b lang="${L()}">${h}</b>${r ? `<i class="ro">${roma(r)}</i>` : ''}</span>`;
    const pair = x => word(html(x.was.t), x.was.r) + ico('next') + word(tail(x), x.r);
    const d = scr(box, s.title, `${para('say', s.text)}<div class="chg">${it.map((x, i) => `<button class="cg" data-i="${i}">${pair(x)}<em>${esc(x.zh)}</em></button>`).join('')}</div>`, next('記住了，考考我'), 'list'), all = $$('.cg', d);
    const one = async i => {
      all.forEach((x, j) => x.classList.toggle('on', i === j));
      const ok = await speak(it[i].was, { v: 0 }) && await speak(it[i], { v: 0 });
      all[i].classList.remove('on');
      return ok;
    };
    let auto = true;
    d.addEventListener('click', e => { const b = e.target.closest('.cg'); if (b) { auto = false; one(+b.dataset.i); } });
    (async () => { await wait(450); for (let i = 0; i < it.length && auto && d.isConnected; i++) { if (!await one(i)) return; await wait(260); } })();
    if (await choose(d) === null) return null;
    auto = false;
    hush();
    const q = shuffle(it).slice(0, 5);
    for (let n = 0; n < q.length; n++) {
      const x = q[n], opts = shuffle([{ ...x, ok: 1 }, ...x.bad]);
      let bad = 0;
      expect('ok');
      const e = scr(box, `${esc(s.ask)}　${n + 1}／${q.length}`, `<div class="cgq">${word(html(x.was.t), x.was.r)}</div>${para('mean', x.zh)}<div class="opts pick say">${opts.map((o, i) => `<button data-a="${o.ok ? 'ok' : i}">${plainLine(o)}</button>`).join('')}</div>`, '');
      for (;;) {
        const a = await choose(e);
        if (a === null) return null;
        if (a === 'ok') break;
        bad++;
        const b = $(`.pick [data-a="${a}"]`, e);
        answer(e, false, '這次選錯了，再試一次');
        b.classList.add('nope');
        b.disabled = true;
      }
      const f = scr(box, bad ? '是這一個' : '選對了', `<div class="cgq">${pair(x)}</div>${para('mean', x.zh)}${hearBtns(x)}`, next(n + 1 < q.length ? '下一個' : '下一步'));
      answer(f, true, bad ? '這次答對了' : '選對了');
      speak(x, { v: 0, box: $('.hl', f) });
      if (await choose(f) === null) return null;
      hush();
    }
    return 'ok';
  },

  // 對方會這樣說：聽，不用講
  async listen(box, s, c) {
    const cs = chips(L(), s, c.own, c.dict);
    const d = scr(box, `${esc(c.who || '對方')}會這樣說，聽得懂就好`, `${ill(art(s, cs, c))}${chipsHtml(cs, { big: true, one: true })}${para('mean', s.zh)}${s.note ? `${para('note', s.note)}` : ''}${hearBtns(s)}`, next('聽懂了'));
    await wait(260);
    if (!d.isConnected) return null;
    speak(s, { v: 0, box: $('.hl', d) });
    if (await choose(d) === null) return null;
    hush();
    return 'ok';
  },

  // 聽聽看：聽聲音選意思
  async quiz(box, s, c) {
    const cs = chips(L(), s, c.own, c.dict), opts = shuffle(s.opts);
    let bad = 0;
    expect(s.zh);
    const d = scr(box, `${esc(c.who || '對方')}在說什麼？`, wave(s), `<div class="opts">${opts.map((o, i) => `<button data-a="${i}">${esc(o)}</button>`).join('')}</div>`, 'center');
    $('.wave', d).onclick = () => speak(s, { v: 0 });
    await wait(300);
    if (!d.isConnected) return null;
    speak(s, { v: 0 });
    for (;;) {
      const a = await choose(d);
      if (a === null) return null;
      if (a === 'see') { see(d, s); continue; }
      const b = $(`.opts [data-a="${a}"]`, d);
      if (opts[a] === s.zh) { b.classList.add('yes'); break; }
      bad++;
      answer(d, false, '這次選錯了，再試一次');
      b.classList.add('nope');
      b.disabled = true;
    }
    hush();
    const e = scr(box, bad ? '是這個意思' : '聽對了', `${ill(art(s, cs, c))}${chipsHtml(cs, { big: true, one: true })}${para('mean', s.zh)}${hearBtns(s)}`, next());
    answer(e, true, bad ? '這次聽對了' : '聽對了');
    speak(s, { v: 0, rate: bad ? .85 : 1, box: $('.hl', e) });
    if (await choose(e) === null) return null;
    hush();
    return 'ok';
  },

  // 一組小東西（數字、幾個、幾點）：先從頭播一遍，點哪個念哪個 → 聽聲音選哪一個
  async grid(box, s, c) {
    const ja = L() === 'ja', it = s.items, im = new Map(it.map(x => [x, ill(art(x, chips(L(), x, c.own, c.dict), c))])), some = it.filter(x => im.get(x)).length > it.length / 2;      // 一半以上有圖才放，不然會缺一塊缺一塊的
    const cell = (x, i) => `<button class="gc" data-i="${i}">${ico('play')}${some ? im.get(x) : ''}<b lang="${L()}">${ja ? rubyHtml(x.t) : esc(x.t)}</b>${x.r ? `<i class="ro">${roma(x.r)}</i>` : ''}<em>${esc(x.zh)}</em></button>`;
    const d = scr(box, s.title, `${para('say', s.text)}<div class="gd n${it.length > 9 ? 4 : it.length > 6 || (some && it.length > 4) ? 3 : 2}${some ? ' im' : ''}">${it.map(cell).join('')}</div>`, next(s.free ? '下一步' : '記住了，考考我')), all = $$('.gc', d);
    const one = async i => { all.forEach((x, j) => x.classList.toggle('on', i === j)); const ok = await speak(it[i], { v: 0 }); all[i].classList.remove('on'); return ok; };
    let auto = true;
    d.addEventListener('click', e => { const b = e.target.closest('.gc'); if (b) { auto = false; one(+b.dataset.i); } });
    (async () => { await wait(450); for (let i = 0; i < it.length && auto && d.isConnected; i++) { if (!await one(i)) return; await wait(220); } })();
    if (await choose(d) === null) return null;
    auto = false;
    hush();
    if (s.free) return 'ok';
    const q = shuffle(it).slice(0, Math.min(it.length, 5));
    for (let n = 0; n < q.length; n++) {
      const x = q[n];
      expect(x.zh);
      const opts = shuffle([x, ...shuffle(it.filter(y => y !== x)).slice(0, 3)]);
      const e = scr(box, `聽聽看，是哪一個？　${n + 1}／${q.length}`, wave(x), `<div class="gd n2 pick${some ? ' im' : ''}">${opts.map((o, i) => `<button class="gc" data-a="${i}">${some ? im.get(o) : ''}<em>${esc(o.zh)}</em></button>`).join('')}</div>`, 'center');
      $('.wave', e).onclick = () => speak(x, { v: 0 });
      await wait(240);
      if (!e.isConnected) return null;
      speak(x, { v: 0 });
      for (;;) {
        const a = await choose(e);
        if (a === null) return null;
        if (a === 'see') { see(e, x); continue; }
        const b = $(`.pick [data-a="${a}"]`, e);
        if (opts[a] === x) break;
        answer(e, false, '這次選錯了，再試一次');
        b.classList.add('nope');
        b.disabled = true;
      }
      const f = scr(box, '聽對了', `${im.get(x)}<p class="one" lang="${L()}">${ja ? rubyHtml(x.t) : esc(x.t)}</p>${x.r ? `<p class="bt">${roma(x.r)}</p>` : ''}${para('mean', x.zh)}${hearBtns(x)}`, next(n + 1 < q.length ? '下一個' : '下一步'));
      answer(f, true);
      speak(x, { v: 0, box: $('.hl', f) });
      if (await choose(f) === null) return null;
      hush();
    }
    return 'ok';
  },

  // 認字：剛剛講過的詞，日文長什麼樣子
  async kana(box, s, c) {
    if (!st().set.zi || L() !== 'ja') return 'ok';
    const K = C().kana || {}, new_ = s.cs.map(x => x[0]), hold = c.kana;
    const cell = ch => { const o = s.cs.find(x => x[0] === ch); return `<button class="kc${o ? ' nu' : ''}" data-c="${ch}"><b lang="ja">${ch}</b><i>${K[toH(ch)]?.r || ''}</i></button>`; };
    const d = scr(box, '認字', `<p class="say">${s.zh ? `「${esc(s.zh)}」` : '這個詞'}你會講了，日文是這樣寫的。每個字點點看。</p><div class="kr">${[...s.word].map(cell).join('')}</div><p class="note ori">亮的是這次新的字</p>${s.note ? `${para('note', s.note)}` : ''}`,
      '<div class="stack"><button class="cta" data-a="next">認得了，考考我</button><button class="lk" data-a="off">先不學認字</button></div>');
    const tap = e => {
      const b = e.target.closest('.kc');
      if (!b) return;
      const ch = b.dataset.c, o = s.cs.find(x => x[0] === ch), k = K[toH(ch)];
      $$('.kc.on', d).forEach(x => x.classList.remove('on'));
      b.classList.add('on');
      if (k) play(src(k.a), { rate: st().set.rate });
      $('.ori', d).innerHTML = `<b lang="ja">${ch}</b> 念 ${k?.r || ''}${o?.[1] ? `，是從漢字「<b lang="ja">${o[1]}</b>」變來的` : o?.[3] ? `，「<b lang="ja">${o[2]}</b>」右上角加${o[3] === '゛' ? '兩點' : '圈圈'}` : ''}`;
    };
    d.addEventListener('click', tap);
    const a0 = await choose(d);
    if (a0 === null) return null;
    hush();
    if (a0 === 'off') { st().set.zi = false; save(); return 'ok'; }
    new_.forEach(x => hold.add(x));
    const pool = [...hold].filter(x => K[toH(x)] && kata(x) === kata(new_[0]));
    for (const ch of shuffle(new_).slice(0, 5)) {
      const k = K[toH(ch)];
      if (!k) continue;
      expect(ch);
      const more = shuffle([...pool, ...(kata(ch) ? 'アイウエオカキク' : 'あいうえおかきく')].filter(x => x !== ch && K[toH(x)]?.r !== k.r)).filter((x, i, l) => l.indexOf(x) === i).slice(0, 3), opts = shuffle([ch, ...more]);
      const e = scr(box, '認字', `<p class="ask" style="text-align:center">哪一個念 <span class="g">${k.r}</span>？</p>`, `<div class="kr pick">${opts.map(o => `<button class="kc" data-a="${o}"><b lang="ja">${o}</b></button>`).join('')}</div>`, 'center');
      play(src(k.a), { rate: st().set.rate });
      for (;;) {
        const a = await choose(e);
        if (a === null) return null;
        const b = $(`.pick [data-a="${a}"]`, e);
        if (a === ch) break;
        answer(e, false, '這次選錯了，再試一次');
        b.classList.add('nope');
        b.insertAdjacentHTML('beforeend', `<i>${K[toH(a)]?.r || ''}</i>`);
        b.disabled = true;
      }
      const f = scr(box, '答對了', `<p class="one zi" lang="ja">${ch}</p><p class="mean">念 ${k.r}</p><p class="note">在「<span lang="ja">${s.word}</span>」${s.zh ? `（${esc(s.zh)}）` : ''}裡</p>`, next('下一個'));
      answer(f, true);
      play(src(k.a), { rate: st().set.rate });
      if (await choose(f) === null) return null;
      hush();
    }
    return 'ok';
  },

  // 來真的：跟對方一來一回。要講什麼用中文寫出來，日文、英文自己想；想不起來有提示。他每講完一句都停住，按了對方才接著講
  async talk(box, s, c) {
    const who = esc(c.who || '對方');
    const place = ill(s.pic || sceneOf(L(), c.no), 'pl'), lesson = isZero(c.no) && !s.quick;      // quick：快問快答，對方直接問；s.pic：多練的情境有自己的現場圖；s.on：接著上一段演，不用再按開始
    let nth = 0;
    if (lesson) {                                                          // 先講清楚現在在哪裡、等一下要做什麼
      const e = scr(box, s.tag || '來真的，講一次', `${place}${para('say open', s.open)}<p class="note">要講什麼會用中文寫出來，${NAME()}自己想。<br>想不起來就按提示。</p>`, next('開始'));
      if (await choose(e) === null) return null;
    }
    const { d, chat, down, add } = room(box, s.tag || '來真的，講一次', place + (s.open ? para('scene', s.open) : ''));
    if (!lesson && !s.quick && !s.on) { setFoot(d, next('開始')); if (await choose(d) === null) return null; }
    if (s.quick || s.on) await wait(500);
    const win = esc(s.win || '講完了');
    let last = null, res = 'ok';
    for (const [i, x] of s.lines.entries()) {
      const nx = s.lines[i + 1];
      if (x.who === 'act') { const b = document.createElement('p'); b.className = 'scene act in'; b.innerHTML = `${s.pic ? '' : ill(eventOf(L(), c.no, nth++), 'ev')}${esc(x.zh)}`; chat.append(b); if (!nx) { down(); break; } setFoot(d, nx.who === 'me' ? '' : next('繼續')); down(); setTimeout(down, 250); if (nx.who === 'me') await wait(700); else if (await choose(d) === null) return null; if (!d.isConnected) return null; continue; }      // 旁白：看完按了，對方才開口
      const cs = chips(L(), x, c.own, c.dict);
      if (x.who === 'npc') {
        setFoot(d, `<p class="wait">${x.by ? esc(x.by) : who}在說話…</p>`);
        const b = add('npc', x, cs);
        last = [x, b];
        await speak(x, { v: 0, rate: c.slow ? .92 : 1, box: b });
        await wait(350);
        if (!d.isConnected) return null;
        if (nx?.who === 'npc' || nx?.who === 'act') {
          setFoot(d, next(nx.who === 'npc' ? '聽下一句' : '繼續'));
          if (await choose(d) === null) return null;
          hush();
        }
        continue;
      }
      let hint = 0, msg = '', retry = null, fresh = false, mine = null;
      const again = async () => { if (last) await speak(last[0], { v: 0, box: last[1] }); };
      for (;;) {
        if (quiet()) {
          const z = await put(d, x, c, down, '換你，排出來', x.zh || x.cue, last);
          if (z === null) return null;
          if (z.a === 'redo') continue;
          if (z.a) { res = 'miss'; break; }
          mine = z.r;
          if (!z.g) res = 'miss';
          break;
        }
        const full = hint >= 2, cue = x.cue && x.cue !== x.zh && (!x.zh || x.cue.length <= 12) ? x.cue : '';      // 長的就不重複寫，中文那句已經夠清楚
        setFoot(d, `<div class="turn${retry ? ' bad' : ''}"><small>${retry ? '這次沒聽清楚，想好再試' : `換你講${cue ? `：${esc(cue)}` : ''}`}</small>${para('', x.zh || cue)}</div>${hint ? `<div class="hintbox hl">${chipsHtml(cs, { mask: full ? null : 'all', one: true })}</div>` : ''}${micFoot('按一下，開口講', { help: [last && ['re', '再聽對方說'], !full && ['hint', hint ? '看答案' : '提示']], msg })}`);
        down();
        const ready = fresh ? speak(x, { v: 0, box: $('.hintbox', d) }) : null;
        fresh = false;
        const r = await say(d, x, cs, ready, false, retry);
        if (r === null) return null;
        if (r.a === 'redo') continue;
        if (r.a === 're') { await again(); if (!d.isConnected) return null; continue; }
        if (r.a === 'hint' || r.a === 'show') {
          hint = r.a === 'show' ? 2 : hint + 1;
          msg = hint >= 2 && L() === 'ja' && retry ? retryText(retry.raw, x, true) : '';
          if (hint >= 2) { res = 'miss'; fresh = true; }
          continue;
        }
        if (r.a === 'skip') { res = 'miss'; break; }
        if (r.lv) { mine = r; break; }
        retry = r;
        msg = retryText(r.raw, x, full, !hint);
      }
      const b = add('me', x, cs);
      if (s.whom) b.insertAdjacentHTML('beforeend', whom(x));              // 短劇的台詞課裡沒教過：講完那一句，下面寫能對誰講
      if (!mine) { await wait(260); if (!d.isConnected) return null; continue; }      // 他按了跳過
      keep(x, mine);
      if (!nx) setTag(d, win, 'g');
      if (mine.q) speak(x, { v: 0, box: b });                              // 不出聲：念一次給他聽
      if (await stay(d, b, { x, cs, r: mine }, redo(d, x, cs, c, down, x.zh || x.cue), nx ? '繼續' : '下一步') === null) return null;
      if (!nx) return res;                                                 // 最後一句是他講的：按這一次就好
    }
    setTag(d, win, 'g');
    setFoot(d, next());
    if (await choose(d) === null) return null;
    return res;
  },

  // 把一件事講清楚：對方先問，他自己從頭講。一次講一點、一口氣講完都可以，講到哪一點就打勾；漏掉的，可以讓對方來問。
  // 每講一次都停住等他，想再念就再念，全部講到了對方才接話。不出聲：照順序一點一點排
  async tell(box, s, c) {
    const who = esc(c.who || '對方'), N = s.pts.length;
    for (let round = 0, res = 'ok'; ; round++) {
      const { d, down, add } = room(box, s.tag || '把這件事從頭講到完', ill(sceneOf(L(), c.no), 'pl') + para('scene', s.open));
      const all = s.pts.map((x, i) => ({ i, x, cs: chips(L(), x, c.own, c.dict), st: '' }));      // st：還沒講是空的、me 自己講到的、ask 對方問了才講、saw 看了答案、skip 跳過；b：他那一句的泡泡
      d.classList.add('tellbox');
      if (!round) { setFoot(d, next('開始')); if (await choose(d) === null) return null; }
      let last = null, times = 0;                                          // last：對方剛剛說的；times：講了幾次才講完
      const npc = async (x, rate = c.slow ? .92 : 1) => {
        setFoot(d, `<p class="wait">${who}在說話…</p>`);
        const b = last?.[0] === x ? last[1] : add('npc', x, chips(L(), x, c.own, c.dict));
        last = [x, b];
        await speak(x, { v: 0, rate, box: b });
        await wait(300);
        return d.isConnected;
      };
      const done = (o, st, r) => {                                         // 這一點講到了。r：念得怎樣，泡泡上看得到，也可以再念一次
        o.st = st;
        o.b ||= add('me', o.x, o.cs);
        if (!r) return;
        keep(o.x, r);
        mini(o.b, o.x, r);
        $('.mn', o.b).insertAdjacentHTML('beforeend', `<button data-a="n${o.i}">${ico('mic')}再念</button>`);
      };
      const again = async a => {                                           // 按了某一句的「再念」。離開是 null
        const o = all[+a.slice(1)], m = await redo(d, o.x, o.cs, c, down, o.x.zh)();
        if (m && m.r.pro !== undefined) done(o, o.st, m.r);
        return m === null ? null : m ? hintOf(o, m.r) : '';
      };
      const todo = (at, title, bad) => `<div class="todo${bad ? ' bad' : ''}"><small>${title}</small>${all.map(o => `<p class="${o.st === 'skip' ? 'skip' : o.st ? 'ok' : o === at ? 'at' : ''}"><i>${o.st && o.st !== 'skip' ? ico('ok') : o.i + 1}</i><span>${esc(o.x.o)}</span></p>`).join('')}</div>`;
      if (!await npc(s.ask)) return null;
      let ask = null, hint = 0, retry = null, reveal = false, msg = '';
      const fresh = m => { ask = retry = null; hint = 0; reveal = false; msg = m; };
      for (let left; (left = all.filter(o => !o.st)).length;) {
        const at = ask || left[0], n = left.length;
        if (quiet()) {
          expect(plain(L(), at.x.t));
          const z = await put(d, at.x, c, down, `第 ${at.i + 1} 點，共 ${N} 點`, at.x.o, last);
          if (z === null) return null;
          if (z.a === 'redo') continue;
          done(at, z.a ? 'skip' : z.g ? 'me' : 'saw');
          fresh('');
          if (z.a) continue;
          speak(at.x, { v: 0, box: at.b });
          if (await stay(d, at.b, { x: at.x, cs: at.cs, r: z.r }, redo(d, at.x, at.cs, c, down, at.x.o), n > 1 ? '接著排' : '繼續') === null) return null;
          continue;
        }
        const full = hint > 1, way = runs(left);
        expect(left.map(o => plain(L(), o.x.t)).join(' '));
        setFoot(d, `${todo(hint || ask ? at : null, retry ? '這次沒聽清楚，想好再試' : ask ? `${who}在問你這一點` : n < N ? `還有 ${n} 點，接著講` : `換你講，把這 ${N} 點都講到`, retry)}${hint ? `<div class="hintbox hl">${chipsHtml(at.cs, { mask: full ? null : 'all', one: true })}</div>` : ''}<p class="heard">${msg}</p><div class="lrow"><span>${full ? '<button class="lk" data-a="re">再聽一次</button>' : `<button class="lk" data-a="hint">${hint ? '看答案' : '提示'}</button>`}</span>${lamp(n < N ? '按一下，接著講' : '按一下，開始講')}<span><button class="lk" data-a="${ask ? 'skip' : 'ask'}">${ask ? '跳過這點' : '讓對方問'}</button></span></div>`);
        showMode();
        down();
        const ready = reveal ? speak(at.x, { v: 0, box: $('.hintbox', d) }) : null;
        reveal = false;
        const q = await ear(d, way.map(glue), ready, false, { many: { near: way.map(slack), after: covers(left, way) }, retry, sil: 2600, max: 45000 });
        if (q === null) return null;
        if (q.a) {
          if (q.a === 'hint') { reveal = ++hint === 2; msg = reveal && L() === 'ja' && retry && (ask || n === 1) ? retryText(retry.alts[0], at.x, true) : ''; }
          else if (q.a === 're') reveal = true;
          else if (q.a === 'ask') { fresh(''); ask = at; if (!await npc(at.x.q)) return null; } else if (q.a === 'skip') { done(at, 'skip'); fresh(''); speak(at.x, { v: 0, box: at.b }); } else if (q.a[0] === 'n') { if ((msg = await again(q.a)) === null) return null; }
          continue;
        }
        const got = q.v.got || told(left, way, q.v).map(o => [o, { lv: 1, n: null, pro: null }]);      // 用手機內建的語音辨識時沒有分數
        if (got[0]) got[0][1].clip = q.v.clip;
        times++;
        if (got.length) {
          for (const [o, r] of got) done(o, o === at && hint > 1 ? 'saw' : o === ask ? 'ask' : 'me', r);
          fresh(hintOf(...got[got.length - 1]));
          continue;
        }
        if (musing(L(), q.v.alts[0] || '')) { retry = q.v; msg = '慢慢想，想好了再按一次麥克風'; times--; continue; }
        const help = q.v.alts.map(a => repair(L(), a)).find(Boolean);
        if (help) { msg = ''; if (!await npc(last[0], help === 'slow' ? .75 : .9)) return null; continue; }      // 他說聽不懂：對方再講一次
        retry = q.v;
        msg = retryText(q.v.alts[0], ask || n === 1 ? at.x : null, full);
      }
      if (!await npc(s.end)) return null;
      const num = k => all.filter(o => o.st === k).length, own = num('me'), clean = own === N, not = [['ask', '點對方問了才講'], ['saw', '點看了答案'], ['skip', '點跳過']].filter(x => num(x[0])).map(([k, t]) => `${num(k)} ${t}`).join('，');
      if (!round) res = num('saw') + num('skip') ? 'miss' : 'ok';          // 算第一次的
      setTag(d, num('skip') ? '講完了' : `${N} 點都${quiet() ? '排好' : '講到'}了`, 'g');
      const text = !clean ? `${own ? `自己講到 ${own} 點，` : ''}${not}。` : quiet() ? '能出聲的時候，再從頭講一次給對方聽。' : times > 1 ? '都是你自己講的，對方不用問。再講一次的話，試著一口氣講完。' : '一口氣從頭講到完，對方不用再問。';
      for (let a = ''; a !== 'again';) {
        setFoot(d, `${card(clean, !clean ? '再來一次會更順' : quiet() ? '順序和用詞都對' : '講得很清楚', text)}<div class="cmp"><button data-a="all">${ico('play')}聽一次，從頭講到完</button></div><div class="two"><button class="${clean ? 'sub' : 'cta'}" data-a="again">${ico('again')}從頭再講</button><button class="${clean ? 'cta' : 'sub'}" data-a="next">${s.go || '下一步'}</button></div>`);
        down();
        a = await choose(d);
        if (a === null) return null;
        hush();
        if (a === 'next') return res;
        if (a[0] === 'n') { if (await again(a) === null) return null; } else if (a === 'all') (async () => { for (const o of all) { if (!d.isConnected || !await speak(o.x, { v: 0, box: o.b })) return; await wait(250); } })();
      }
    }
  },
};
// 這一點念得怎樣，一句話：哪個音要改
const hintOf = (o, r) => { const bad = r.pro && paint(o.b, r.pro, o.x, o.cs); return bad ? esc(advice(bad)) : ''; };
// 聽力題的喇叭。不出聲、連聲音都不能放的時候（沒帶耳機）：改成看字，這次打開期間都記得
let SEE = false;
const face = x => `<p class="see" lang="${L()}">${L() === 'ja' ? x.t.split(/\s+/).map(rubyHtml).join('') : esc(x.t)}</p>${x.r ? `<p class="bt">${roma(x.r)}</p>` : ''}`;
export const wave = x => `<button class="wave" data-re aria-label="再放一次">${ico('play')}</button>${SEE && quiet() ? face(x) : `<p class="note">點喇叭再聽一次</p>${quiet() ? '<button class="lk" data-a="see">不能放聲音？改成看字</button>' : ''}`}`;
export const see = (d, x) => { SEE = true; hush(); $('.mid', d).innerHTML = wave(x); $('.wave', d).onclick = () => speak(x, { v: 0 }); };
const toH = c => c.replace(/[ァ-ヶ]/g, x => String.fromCharCode(x.charCodeAt(0) - 0x60)), kata = c => /[ァ-ヶ]/.test(c);

// ---- 照順序走完 ----
// c：own 教過的字典、dict 其他字、who 對方是誰、from 從第幾步開始、at(第幾步) 記進度、done(步, 結果)
// 回傳沒講出來的句子；中途離開回傳 null
export async function runSteps(root, steps, c) {
  root.classList.add('full', 'ls');
  root.innerHTML = `<div class="hd"><button class="ic" data-back aria-label="離開">${ico('x')}</button><div class="bar"><i></i></div>${modeBtn()}</div><div class="box"></div>`;
  const box = $('.box', root), bar = $('.bar i', root), q = [...steps], miss = [];
  c.kana ||= new Set();
  P = c.pts = new Map();
  T = c.tl = new Map();
  let again = false, proud = false, at = c.from || 0;
  c.proud = () => proud ? false : (proud = true);
  const arts = s => (s.k === 'tell' ? [sceneOf(L(), s.no ?? c.no)] : s.k === 'talk' ? s.pic ? [s.pic] : [sceneOf(L(), s.no ?? c.no), eventOf(L(), s.no ?? c.no, 0), eventOf(L(), s.no ?? c.no, 1)] : (s.items || (s.t ? [s] : [])).flatMap(x => art(x, chips(L(), x, s.own || c.own, s.dict || c.dict), c))).filter(Boolean);
  load(q.flatMap(arts));                                                   // 這一課的圖一次抓好，斷網也看得到
  const sounds = s => (s.k === 'tell' ? [s.ask, s.end, ...s.pts, ...s.pts.map(x => x.q)] : s.k === 'talk' ? s.lines.filter(x => x.a) : s.k === 'change' ? s.items.flatMap(x => [x.was, x]) : s.items || (s.a ? [s] : [])).flatMap(x => x.a.map(src));
  for (let i = c.from || 0; i < q.length; i++) {
    bar.style.width = `${100 * i / q.length}%`;
    preload(q.slice(i, i + 3).flatMap(sounds));
    // 剛剛沒講出來的，在對話之前再練一次
    if (!again && miss.length && (q[i].k === 'talk' || q[i].k === 'tell' || i === q.length - 1)) { again = true; q.splice(i, 0, ...miss.sort((a, b) => !!a.old - !!b.old).slice(0, 4).map(s => ({ ...s, k: 'recall', tag: '剛剛不太順的，再一次', cue: '', hint: 0, show: null, swap: false, redo: true, go: '' }))); }
    const s = q[i], r = await DO[s.k](box, s, { ...c, no: s.no ?? c.no, own: s.own || c.own, dict: s.dict || c.dict, who: s.who || c.who });
    if (r === null || !root.isConnected) return null;
    if (s.k === 'block') c.first = false;
    if ((r === 'miss' || r === 'weak') && s.t && !again && !['check', 'catch'].includes(s.k)) miss.push(s);      // 只用聽的（catch）不用補講
    c.done?.(s, r === 'weak' ? 'ok' : r);
    if (!s.redo) c.at?.(++at);
    if (c.stop?.()) break;
  }
  bar.style.width = '100%';
  return miss;
}
// 考試的口說（exsay.js）也用同一套收音、打分數、排句子
export { say, ear, settle, lay, micFoot };
export const bestOf = t => P.get(t);
