// 考試的口說：聽了跟著念、看著念句子、看著念一段、回答問題，還有口說模擬考和它的成績。
// 念得準不準 App 打得出分數；回答得好不好打不出來，只寫手機聽到什麼、給範例，有沒有答到自己說。
// 不出聲：都改成排句子。模擬考一定要開口。錄音只放在記憶體裡，不存、不傳。
// 他念的：A[0] = { g 2 念好了／1 還可以／0 還不熟, v: [{ n 準確度, lv, me 手機聽到的 }] }；模擬考的沒有 g（回答問題的，看成績的時候自己說有沒有答到）
import { $, $$, C, ico, esc, choose, speak, stop, hush, quiet, setQuiet, canHear, showMode, hearBtns, reg, wait } from './ui.js';
import { st, save } from './store.js';
import { zh as zhHtml, chips, chipsHtml, para } from './text.js';
import { play } from './voice.js';
import { scr, setTag, setFoot, expect, say, ear, settle, lay, micFoot, wave, bestOf } from './lesson.js';
import { word, tone } from './rate.js';
import { X, K, NO, jp, tx, lit, sound } from './exam.js';
import { back } from './nav.js';

const lk = (a, t) => `<button class="lk" data-a="${a}">${t}</button>`, GL = x => x.gl ? x : { ...x, gl: X().gl }, CS = x => chips(st().lang, GL(x), {}, C().dict), BAG = () => ({ own: {}, dict: C().dict });
const face = (x, cs = CS(x)) => chipsHtml(cs, { big: true, one: true }) + para('mean', x.zh);
const tipOf = x => x.p ? `<p class="note tipl">${ico('mic')}${zhHtml(x.p)}</p>` : '';
const big = x => `<p class="fo exq rdl" lang="en">${tx(x, { tap: true })}</p>`;
const pt = n => n === null || n === undefined ? '' : `<b class="pn ${tone(n)}">${n}%</b>`;
const CLIP = new Map();                                                    // 模擬考這次的錄音：題目:第幾句 → 聲音

// 念兩次，念完麥克風亮起來。他先按了就停。then：念完要做什麼
async function twice(d, x, then) {
  const b = $('.lamp', d), on = () => d.isConnected && (!b || b.isConnected && b.dataset.s === 'idle'), n = $('.tw2', d);
  await wait(400);
  for (let i = 0; i < 2; i++) {
    if (!on()) return;
    if (n) n.textContent = `第 ${i + 1} 次`;
    await speak(x, { v: 0 });
    if (!i) await wait(800);
  }
  if (!on()) return;
  if (n) n.textContent = '';
  if (b) { b.classList.remove('rest'); $('.lamphint', d).textContent = $('.lamphint', d).dataset.t; }
  then?.();
}
const horn = x => `<button class="wave" data-play="${reg(x)}" aria-label="再放一次">${ico('play')}</button><p class="note tw2">會念兩次</p>`;

// ---------- 念一句 ----------
// first：先聽兩次才念，看不到字（聽了跟著念）；不然是看著字念。回傳 { g, n }、'skip'、離開是 null
const G = { ok: 2, weak: 1, miss: 0 };
async function line(box, x, { first = false, go, tag }) {
  x = GL(x);                                                              // gl：每一塊在這一句是什麼意思，拆塊、打分數都照它
  const cs = CS(x), me = { ...x, go };
  for (;;) {
    if (quiet()) {
      if (first) wait(500).then(() => { if ($('.lay', box)) twice($('.scr', box), x); });
      const r = await lay(box, me, BAG(), { tag: first ? '聽完，排出這一句' : '看中文，排出這一句', top: first ? horn(x) : para('mean', x.zh), view: face(x, cs) + tipOf(x) });
      if (r === null || r === 'skip') return r;
      if (r === 'redo') continue;
      return { g: G[r], n: null };
    }
    const d = scr(box, tag, first ? horn(x) : big(x), micFoot(first ? '按一下，跟著念' : '按一下，念出來', { help: [first ? ['peek', '看字'] : ['ex', '先聽一次']], rest: first })), mid = $('.mid', d);
    let ready = first ? twice(d, x) : null, r;
    for (;;) {
      r = await say(d, x, cs, ready, false);
      ready = null;
      if (r === null) return null;
      if (r.a === 'ex') { speak(x, { v: 0, box: mid }); continue; }
      if (r.a === 'peek') { mid.innerHTML = big(x); $('[data-a=peek]', d).style.visibility = 'hidden'; speak(x, { v: 0, box: mid }); continue; }
      break;
    }
    if (r.a === 'skip') return 'skip';
    if (r.a) continue;
    mid.innerHTML = face(x, cs) + tipOf(x);
    const s = await settle(d, me, cs, r);
    if (s === null) return null;
    if (s === 'redo') continue;
    return { g: G[s], n: bestOf(x.t) ?? null };
  }
}
const single = first => async (box, x, last) => {
  const r = await line(box, x, { first, go: last ? '看這一輪的結果' : '下一題', tag: esc(K(x.k).name) });
  return r === null ? null : r === 'skip' ? 0 : [{ g: r.g, v: [{ n: r.n, lv: +(r.g > 0) }] }];
};

// ---------- 念一段：先看一遍 → 一句一句念 → 整段念一次，看幾秒 ----------
const text = (x, { cur = -1, z = false, v = [] } = {}) => `<div class="paper"><p class="fo rdp" lang="en">${x.x.map((s, i) => `<span data-l="1-${i}"${i === cur ? ' class="cur"' : ''}>${tx(s, { tap: true })}${pt(v[i]?.n)}</span>`).join(' ')}</p>${z ? lit(x.x.map(s => s.zh).join(''), true) : ''}</div>`;
const secs = x => Math.round(x.rd.tl[x.rd.tl.length - 1][1]);
async function passage(box, x, last) {
  const S = x.x, v = [], q = quiet();
  for (;;) {
    const d = scr(box, esc(K(x.k).name), `<div class="exb"><p class="how">${zhHtml(x.title)}</p>${text(x)}</div>`, `<div class="stack"><button class="cta" data-a="go">${q ? '一句一句排' : '一句一句念'}</button><div class="two">${lk('ex', '先聽一次整段')}${lk('skip', '跳過這題')}</div></div>`, 'exam');
    let a = await choose(d);
    while (a === 'ex') a = await Promise.race([sound(d, x, st().set.rate, x.rd).then(() => 'end'), choose(d)]);      // 播到一半按別的，直接做那件事
    stop();
    if (a === null) return null;
    if (a === 'skip') return 0;
    if (a === 'go') break;
  }
  for (let i = 0; i < S.length; i++) {
    const r = await line(box, S[i], { go: i + 1 < S.length ? '下一句' : quiet() ? '看結果' : '整段念一次', tag: `第 ${i + 1} 句，共 ${S.length} 句` });
    if (r === null) return null;
    v.push(r === 'skip' ? null : { n: r.n, lv: +(r.g > 0), g: r.g });
  }
  let sec = 0;
  if (!quiet()) {
    const d = scr(box, '整段念一次', `<div class="exb">${text(x)}</div>`, '', 'exam');
    setFoot(d, `<div class="stack"><p class="note ctr">這次只算時間，不收音。示範念了 ${secs(x)} 秒。</p><button class="cta" data-a="go">開始念</button>${lk('skip', '不念了，看結果')}</div>`);
    const a = await choose(d);
    if (a === null) return null;
    if (a === 'go') {
      const t0 = Date.now();
      setFoot(d, '<div class="stack"><p class="note ctr tck">0 秒</p><button class="cta" data-a="ok">念完了</button></div>');
      const t = setInterval(() => { const e = $('.tck', d); if (e && d.isConnected) e.textContent = `${Math.round((Date.now() - t0) / 1000)} 秒`; else clearInterval(t); }, 500), b = await choose(d);
      clearInterval(t);
      if (b === null) return null;
      sec = Math.max(1, Math.round((Date.now() - t0) / 1000));
    }
  }
  const did = v.filter(Boolean), g = did.length === S.length && did.every(y => y.g > 0) && did.filter(y => y.g === 2).length >= S.length * .7 ? 2 : did.length ? 1 : 0, A = [{ g, v: v.map(y => y || {}), ...(sec ? { s: sec } : {}) }];
  const d = scr(box, g === 2 ? '這一段念得不錯' : '還可以再練', `<div class="exb" data-no="${NO()}" data-done="1">${body(x, A, true)}</div>`, `<div class="stack"><button class="cta" data-a="next">${last ? '看這一輪的結果' : '下一題'}</button></div>`, 'exam');
  if (g === 2) $('.tag', d).classList.add('g');
  wire(d, x);
  const a = await choose(d);
  stop();
  return a === null ? null : A;
}

// ---------- 回答問題：聽兩次 → 15 秒回答 → 手機聽到什麼、範例 ----------
const asks = x => `<h3 class="sec3">問題</h3>${chipsHtml(CS(x.ask), { one: true })}${para('mean sm', x.ask.zh)}${hearBtns(x.ask)}`;
const samples = (x, go) => `<h3 class="sec3">可以這樣回答</h3>${x.ans.map((s, i) => `<div class="paper smp hl"><p class="fo" lang="en">${tx(s, { tap: true })}</p>${lit(s.zh, true)}<div class="two">${hearBtns(s)}</div>${go ? `<button class="lk" data-a="try${i}">${quiet() ? '排這一句' : '照著念一次'}</button>` : ''}</div>`).join('')}${x.tip ? `<p class="note tipl">${zhHtml(x.tip)}</p>` : ''}`;
const heard = (t, clip) => `<div class="mine2"><small>手機聽到你說</small><p class="fo" lang="en">${esc(t)}</p>${clip ? `<button class="lk snd" data-clip="${esc(clip)}">${ico('play')}聽自己講的</button>` : ''}</div>`;
async function reply(box, x, last) {
  const go = last ? '看這一輪的結果' : '下一題', name = esc(K(x.k).name);
  let me = '', clip = '', q = false, best = 0;
  for (;;) {
    q = quiet();
    if (q) {
      wait(500).then(() => { if ($('.lay', box)) twice($('.scr', box), x.ask); });
      const r = await lay(box, { ...GL(x.ans[0]), go: '看答案和別種講法' }, BAG(), { tag: '聽問題，排出一種回答', top: `${horn(x.ask)}<p class="how">可以這樣回答：</p>${para('mean', x.ans[0].zh)}`, view: face(x.ans[0]) });
      if (r === null) return null;
      if (r === 'skip') return 0;
      if (r === 'redo') continue;
      best = Math.max(best, G[r]);
    } else {
      const d = scr(box, name, horn(x.ask), micFoot('按一下，開始回答', { help: [['peek', '看問題的字']], rest: true }));
      let ready = twice(d, x.ask), r;
      showMode();
      expect(x.ans[0].t);
      for (;;) {
        r = await ear(d, [], ready, false, { sil: 2500, wait: 15000, max: 15000 });
        ready = null;
        if (r?.a !== 'peek') break;
        $('.mid', d).innerHTML = big(x.ask);
        $('[data-a=peek]', d).style.visibility = 'hidden';
        speak(x.ask, { v: 0, box: $('.mid', d) });
      }
      if (r === null) return null;
      if (r.a === 'skip') return 0;
      if (r.a) continue;
      me = r.v.alts?.[0] || '';
      clip = r.v.clip || '';
    }
    for (let again = false; !again;) {
      const d = scr(box, q ? '排好了' : '說完了', `<div class="exb" data-no="${NO()}" data-done="1">${me ? heard(me, clip) : ''}${asks(x)}${samples(x, true)}</div>`, q ? `<div class="two"><button class="sub" data-a="again">再排一次</button><button class="cta" data-a="next">${go}</button></div>` : `<div class="stack"><p class="note ctr">有回答到他問的嗎？跟範例比一比，自己說。</p><div class="two"><button class="sub" data-a="no">沒有，下次再練</button><button class="cta" data-a="yes">有，${last ? '看結果' : go}</button></div>${lk('again', '再回答一次')}</div>`, 'exam');
      $('.tag', d).classList.add('g');
      wire(d, x);
      const a = await choose(d);
      if (a === null) return null;
      stop();
      if (a === 'again') { again = true; continue; }
      if (/^try/.test(a)) { if (await line(box, x.ans[+a.slice(3)], { go: '回到這一題', tag: '照著念' }) === null) return null; continue; }
      return [{ g: a === 'no' ? 0 : q ? best : 2, v: [{ me }] }];
    }
  }
}

// ---------- 給 exam.js 用的 ----------
const clips = (x, i = 0) => CLIP.get(`${x.id}:${i}`);
const mineOf = (x, y, i) => { const c = clips(x, i); return y && (y.n >= 0 && y.n !== null || c) ? `<div class="mine2 row"><small>你念的</small>${pt(y.n)}${y.n >= 0 && y.n !== null ? `<span>${word(y.n)}</span>` : ''}${c ? `<button class="lk snd" data-clip="${c}">${ico('play')}聽自己念的</button>` : ''}</div>` : ''; };
function body(x, A, done) {
  const a = A?.[0], v = a?.v || [];
  if (x.k === 'reply') return `${v[0]?.me ? heard(v[0].me, clips(x)) : ''}${asks(x)}${samples(x)}`;
  if (x.k === 'aloud2') return `<p class="how">${zhHtml(x.title)}</p>${text(x, { z: true, v })}<button class="lk snd" data-rd>${ico('play')}念給我聽</button>${a?.s ? `<p class="note">整段念了 ${a.s} 秒，示範是 ${secs(x)} 秒。</p>` : ''}${v.length && x.x.some((s, i) => clips(x, i)) ? `<div class="mine2"><small>你念的</small>${x.x.map((s, i) => clips(x, i) ? `<button class="lk snd" data-clip="${clips(x, i)}">${ico('play')}第 ${i + 1} 句</button>` : '').join('')}</div>` : ''}${tipOf(x)}`;
  return `${mineOf(x, v[0], 0)}${face(x)}${hearBtns(x)}${tipOf(x)}`;
}
function wire(d, x) {
  $$('[data-clip]', d).forEach(b => { b.onclick = () => play(b.dataset.clip); });
  const b = $('[data-rd]', d);
  if (b) b.onclick = () => sound(d, x, st().set.rate, x.rd);
}
const good = (x, a) => !a ? false : a.g !== undefined ? a.g === 2 : x.k === 'reply' ? !!a.v?.[0]?.me : !!a.v?.length && a.v.every(y => y?.lv && !(y.n !== null && y.n < 60));
const kind = { body, wire, ok: good, has: (x, a) => !!a?.v, keep: A => A, tell: x => ({ say: (x.ask ? x.ans[0] : x.x ? x.x[0] : x).t }) };
export const SAY = {
  repeat: { ...kind, one: single(true), sounds: x => [x.a[0]], name: x => x.t, sum: (n, ok) => ok === n ? `${n} 句都念好了` : `${n} 句，${ok} 句念好了` },
  aloud1: { ...kind, one: single(false), sounds: x => [x.a[0]], name: x => x.t, sum: (n, ok) => ok === n ? `${n} 句都念好了` : `${n} 句，${ok} 句念好了` },
  aloud2: { ...kind, one: passage, sounds: x => [x.rd.a, ...x.x.map(s => s.a[0])], name: x => x.x[0].t, sum: () => '念完了一段' },
  reply: { ...kind, one: reply, sounds: x => [x.ask.a[0], x.ans[0].a[0]], name: x => x.ask.t, sum: (n, ok) => ok === n ? `${n} 題都答到了` : `${n} 題，答到 ${ok} 題` },
};

// ---------- 口說模擬考 ----------
// 照真的考試：跟著念的、回答問題的放兩次就開始收音；中間不說準不準。每一題錄好了，他自己按下一題
const PART = { repeat: ['聽了跟著念', '每一句放兩次，放完就開始錄，跟著念一次。'], aloud1: ['看著念', '先看一分鐘，再把句子和短文念出來。真的考試是一分鐘內一口氣念完；這裡一句一句錄，才看得出哪一句不準。'], reply: ['回答問題', '每一題放兩次，放完就開始錄，15 秒內用英文回答。'] };
const partOf = k => k === 'aloud2' ? 'aloud1' : k;
export async function sayMock(root, P, R, X0) {
  const steps = P.flatMap(p => (p.x.k === 'aloud2' ? p.x.x : [p.x]).map((s, i, l) => ({ p, s: p.x.k === 'reply' ? p.x.ask : s, i, last: i + 1 === l.length }))), done = s => R.a[s.p.id]?.[0]?.v?.[s.i];
  const put = (s, v) => { const a = (R.a[s.p.id] ||= [{ v: [] }]); a[0].v[s.i] = v; save(); }, page = (mid, foot) => { root.innerHTML = X0('', true) + `<div class="scr in excov">${mid}<div class="foot"><div class="stack">${foot}</div></div></div>`; return choose(root); };
  const loud = async () => {                                               // 口說要開口才考得了
    while (quiet() || !canHear()) {
      const a = await page(`<div class="tag">口說模擬考</div><div class="mid"><h1 class="big">這一份要開口講</h1><p class="say">${canHear() ? '現在是不出聲的模式。找個可以講話的地方，再開始考。' : '這個瀏覽器不能用麥克風，考不了這一份。每一種題目還是可以先用排的練。'}</p></div>`, `${canHear() ? '<button class="cta" data-a="on">改成出聲，開始考</button>' : ''}${lk('out', '先不考')}`);
      if (a !== 'on') { if (a === 'out') back(); return null; }
      setQuiet(false);
    }
    return true;
  };
  if (!await loud()) return null;
  let seen = '';
  for (let i = steps.findIndex(s => !done(s)); i >= 0 && i < steps.length; i++) {
    const s = steps[i], x = s.p.x, k = x.k, pk = partOf(k), names = Object.keys(PART);
    if (pk !== seen) {
      seen = pk;
      const a = await page(`<div class="tag">第 ${names.indexOf(pk) + 1} 部分，共 ${names.length} 部分</div><div class="mid"><h1 class="big">${PART[pk][0]}</h1><p class="say">${zhHtml(PART[pk][1])}</p></div>`, `<button class="cta" data-a="go">${pk === 'aloud1' ? '先看一分鐘' : '開始'}</button>`);
      if (a === null) return null;
      if (pk === 'aloud1') {
        const all = steps.filter(y => partOf(y.p.x.k) === 'aloud1'), c = page(`<div class="tag">先看一遍，不用念出來</div><div class="mid"><div class="exb">${all.filter(y => y.p.x.k === 'aloud1').map((y, j) => `<p class="fo exq sm" lang="en"><i class="no">${j + 1}</i>${tx(y.s)}</p>`).join('')}${all.some(y => y.p.x.k === 'aloud2') ? `<div class="paper"><p class="fo rdp" lang="en">${all.filter(y => y.p.x.k === 'aloud2').map(y => tx(y.s)).join(' ')}</p></div>` : ''}</div></div>`, '<p class="note ctr tck">還有 60 秒</p><button class="cta" data-a="go">看好了，開始念</button>');
        let n = 60;
        const t = setInterval(() => { const e = $('.tck', root); if (!e) return clearInterval(t); n--; e.textContent = n > 0 ? `還有 ${n} 秒` : '時間到了，準備好就開始念'; }, 1000), b = await c;
        clearInterval(t);
        if (b === null) return null;
      }
    }
    const one = async () => {
      root.innerHTML = X0(`<div class="bar"><i style="width:${100 * i / steps.length}%"></i></div>`, true) + '<div class="box"></div>';
      const auto = k === 'repeat' || k === 'reply', box = $('.box', root), name = `第 ${s.p.n} 題　${esc(K(k).name)}`, d = scr(box, name, auto ? horn(s.s).replace(/data-play="[^"]*"/, 'disabled') : k === 'aloud2' ? `<div class="exb">${text(x, { cur: s.i })}</div>` : big(s.s), micFoot(auto ? '按一下，開始講' : '按一下，念出來', { rest: auto, skip: '這題跳過' }));
      showMode();
      if (k === 'reply') expect(x.ans[0].t);
      const ready = auto ? twice(d, s.s, () => { const b = $('.lamp', d); if (b?.dataset.s === 'idle') b.click(); }) : null;      // 放完自己開始錄，跟真的考試一樣
      const cs = k === 'reply' ? null : CS(s.s), r = cs ? await say(d, GL(s.s), cs, ready, false) : await ear(d, [], ready, false, { sil: 2500, wait: 15000, max: 15000 });
      if (r === null) return null;
      if (r.a) return r.a;
      const clip = cs ? r.clip : r.v.clip;
      put(s, cs ? { n: r.n, lv: r.lv, me: r.heard || '' } : { me: r.v.alts?.[0] || '' });
      if (clip) CLIP.set(`${x.id}:${s.i}`, clip);
      setTag(d, '錄好了', 'g');
      setFoot(d, `<div class="stack"><button class="cta" data-a="next">${i + 1 === steps.length ? '考完了，看成績' : s.last ? '下一題' : '下一句'}</button>${lk('again', '這題重錄')}</div>`);
      const a = await choose(d);
      stop();
      return a;
    };
    for (;;) {
      const a = await one();
      if (a === null) return null;
      if (a === 'again') continue;
      if (a === 'redo') { if (!await loud()) return null; continue; }
      if (a === 'skip') put(s, { skip: 1 });
      break;
    }
  }
  hush();
  return true;
}

// 口說的成績：念的有準確度；兩個級分自己照官方的說明打，(甲＋乙)×10
const TALK = ['沒有講，或等於沒有講', '錯得很多，常常停在不該停的地方，很難聽懂', '常常有錯，會影響對方聽懂', '有時候有錯，不過還聽得懂', '大致正確、自然，有錯但不影響聽懂', '正確、自然，講得流利，溝通沒有問題'];
const GRAM = ['沒有回答，或等於沒有回答', '幾乎不成句子，會的字很少，講不出意思', '錯很多，常常只講得出片段，字不夠用，講得很吃力', '很多地方聽不懂意思，文法常常錯，字也不夠', '大致有回答到，基本的文法和用字大致正確，還不能用得很順', '有回答到問題，基本的文法和用字都掌握得住'];
const levels = (w, on) => `<div class="lvs" data-w="${w}">${(w ? GRAM : TALK).map((t, i) => `<button data-lv="${i}" aria-pressed="${on === i}"><b>${i}</b><span>${t}</span></button>`).reverse().join('')}</div>`;
const mean = (M, r) => { const l = M.filter(m => m.k.k !== 'reply').map(m => [m.k.name, m.ids.flatMap(id => r.a[id]?.[0]?.v || []).map(y => y?.n).filter(n => n !== null && n !== undefined)]); return l.map(([t, v]) => [t, v.length ? Math.round(v.reduce((a, b) => a + b, 0) / v.length) : null, v.length]); };
export const sayMarks = {
  html(M, r) {
    const it = X().items, q = M.find(m => m.k.k === 'reply'), lv = r.lv || [];
    return `<div class="res"><h1 class="tot"></h1><p class="tos"></p></div>
      ${mean(M, r).map(([t, n, c]) => `<div class="exm"><span><b>${esc(t)}</b><small>${c ? `念了 ${c} 句，平均準確度` : '沒有念'}</small></span><i><i class="${n >= 75 ? 'ok' : ''}" style="width:${n || 0}%"></i></i><em>${n === null ? '－' : `${n}%`}</em></div>`).join('')}
      <h2 class="sec">你的回答</h2><p class="secp">有沒有答到問題，App 聽不出來，自己說。點題目看範例。</p>
      ${q.ids.map((id, i) => { const a = r.a[id]?.[0], me = a?.v?.[0]?.me, c = clips(it[id]); return `<div class="paper rp" data-r="${id}"><button class="lk rq" data-id="${id}"><b lang="en">${i + 1}. ${jp(it[id].ask.t)}</b>${ico('next')}</button>${me ? `<p class="fo" lang="en">${esc(me)}</p>` : '<p class="note">沒有回答</p>'}${me ? `<div class="rpb">${c ? `<button class="lk snd" data-clip="${c}">${ico('play')}聽自己講的</button>` : '<span></span>'}<span class="seg"><button data-g="2" aria-pressed="${a.g === 2}">有答到</button><button data-g="0" aria-pressed="${a.g === 0}">沒答到</button></span></div>` : ''}</div>`; }).join('')}
      <h2 class="sec">自己打兩個級分</h2><p class="secp">照官網的說明，挑最像自己剛剛的那一個。準確度只看發音，語調和順不順要自己聽。</p>
      <h3 class="sec3">發音、語調、流利</h3>${levels(0, lv[0])}<h3 class="sec3">文法和用字（只看回答問題）</h3>${levels(1, lv[1])}
      <p class="secp">總分照官網的算法：（兩個級分加起來）× 10，80 分通過。級分是你自己打的，跟真的老師打的會有一點差。錄音只留到關掉這個 App。</p>`;
  },
  wire(root, M, r) {
    const lv = (r.lv ||= []), show = () => { const n = lv[0] >= 0 && lv[1] >= 0 ? (lv[0] + lv[1]) * 10 : null; $('.tot', root).textContent = n === null ? '考完了' : `大約 ${n} 分`; $('.tos', root).textContent = n === null ? '往下滑，照官網的說明打兩個級分，就算得出大約幾分。' : n >= 80 ? '80 分通過，照這樣有機會過。' : `80 分通過，還差 ${80 - n} 分。`; };
    $$('[data-clip]', root).forEach(b => { b.onclick = e => { e.stopPropagation(); play(b.dataset.clip); }; });
    $$('.lvs [data-lv]', root).forEach(b => { b.onclick = () => { lv[+b.parentElement.dataset.w] = +b.dataset.lv; $$('[data-lv]', b.parentElement).forEach(y => y.setAttribute('aria-pressed', y === b)); save(); show(); }; });
    $$('.rp [data-g]', root).forEach(b => { b.onclick = () => { r.a[b.closest('.rp').dataset.r][0].g = +b.dataset.g; $$('[data-g]', b.parentElement).forEach(y => y.setAttribute('aria-pressed', y === b)); save(); }; });
    show();
  },
  was: (M, r) => [mean(M, r).map(y => y[1]), r.lv || []],
};
