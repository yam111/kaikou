// 上課：一個畫面只做一件事，照順序一步一步走。沒教過的不會考。每一步都停著等他按，不會自己往下跳。
// 從零開始的課、每個場合的句子、複習，全部都是同一種走法，只是步驟不同（步驟從 steps.js 或課文來）。
import { $, $$, C, ico, pic, lamp, hear, hearBtns, speak, quiet, hush, esc, wait, shuffle, choose, kkOf, noMic, micErr, lineOf, btns, modeBtn, showMode, onFlip } from './ui.js';
import { st, save } from './store.js';
import { verdict, missing, romaOf, plain, NEAR } from './match.js';
import { preload, play } from './voice.js';
import { chips, chipsHtml, chipHtml, bigHtml, rubyHtml, roma, para } from './text.js';
import { points, whole, word, paint, wipe, advice, card, compare, wire, mini } from './rate.js';
import { ill, illOf, load, sceneOf, eventOf } from './ill.js';

const L = () => st().lang;
const src = h => `audio/${L()}/${h}.mp3`;
const NAME = () => L() === 'ja' ? '日文' : '英文';

// 這一句配的圖。複習的句子看它是哪一課的；場合的句子只配看得到的東西
const art = (s, cs, c) => { const [t, no] = (s.rid || '').split(':'); return illOf(L(), cs, { t: s.t, no: t === 'z' ? +no : c.no, fresh: s.show, noun: t === 's' || !!c.noun }); };
let P = new Map();                                                         // 這次每一句念得多準（最好的一次）
const tell = v => { window.__ok = v; };                                    // 自動測試用：現在的正確答案

// ---- 畫面：上面進度，中間一件事，下面一顆最該按的按鈕 ----
function scr(box, tag, mid, foot, cls = '') {
  const d = document.createElement('div');
  d.className = 'scr in ' + cls;
  d.innerHTML = `<div class="tag">${tag}</div><div class="mid hl">${mid}</div><div class="foot">${foot}</div>`;
  box.replaceChildren(d);
  return d;
}
const setTag = (d, t, cls = '') => { const e = $('.tag', d); e.innerHTML = t; e.className = 'tag ' + cls; };
const setFoot = (d, h) => { const f = $('.foot', d); f.innerHTML = h; f.classList.remove('up'); void f.offsetWidth; f.classList.add('up'); };
const next = (t = '下一步', a = 'next') => `<div class="stack"><button class="cta" data-a="${a}">${t}</button></div>`;
// 下面的麥克風：左邊是幫忙（提示、再聽一次），右邊永遠是跳過。不出聲模式換成一顆大按鈕
const micFoot = (label, { help = [], said = '念好了', rest = false, msg = '', skip = '跳過' } = {}) => {
  const left = `<span>${help.filter(Boolean).map(([a, t]) => `<button class="lk" data-a="${a}">${t}</button>`).join('')}</span>`, right = `<span><button class="lk dim" data-a="skip">${skip}</button></span>`;
  return quiet()
    ? `<div class="stack"><button class="cta" data-a="said">${said}</button></div><div class="lrow q">${left}<span></span>${right}</div>`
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

// 等他講一次。回傳 { lv, heard, n 準確度, pro, clip, … }；按了旁邊的按鈕回傳 { a }，換成出聲／不出聲是 redo（這一步重畫）；離開回傳 null。ready：示範放完沒；now：直接開始聽
async function say(d, x, cs, ready, now) {
  tell(plain(L(), x.t));
  showMode();
  for (;;) {
    const tap = Promise.race([choose(d), onFlip()]).then(a => { if (a === 'nomic') noMic(); return a === 'nomic' || a === 'flip' ? 'redo' : a; });
    if (quiet()) { const a = await tap; if (a === null) return null; if (a === 'said') return { lv: 2, said: true }; hush(); return { a }; }
    const q = await Promise.race([hear(d, ready, [x], now).then(v => ({ v })), tap.then(a => ({ a }))]);
    ready = null;
    now = false;
    if ('a' in q) { if (q.a === null) return null; hush(); return { a: q.a }; }
    if (q.v.gone) { if (!d.isConnected) return null; const a = await tap; if (a === null) return null; hush(); return { a }; }
    if (!q.v.err && !st().seen.mic) { st().seen.mic = 1; save(); }
    if (q.v.alts?.length || q.v.fit?.[0] <= NEAR[L()]) {
      const r = verdict(L(), x, cs, q.v.alts, q.v.fit && { fit: q.v.fit[0], as: q.v.as[0] }), n = points(q.v.pro);
      return { ...r, lv: r.level || +(n >= 80 && whole(x, cs, q.v.pro)), n, pro: q.v.pro, clip: q.v.clip };      // 字聽錯了，可是每個音都念準了：算對
    }
    const h = $('.heard', d);
    if (h) h.innerHTML = micErr(q.v);                                      // 麥克風不能用：讓他先不出聲也能上課
  }
}
// 沒聽清楚：哪一格沒聽到就框起來，並且說是哪個詞。只有一格就寫手機聽到什麼（日文寫成羅馬拼音）
const near = r => { const t = r.sim >= .34 ? L() === 'ja' ? romaOf(r.heard, C().kana) : r.heard : ''; return t ? `手機聽到的是 <b>${esc(t)}</b>` : ''; };
function lost(d, cs, r) {
  const m = missing(cs, r), n = m.filter(Boolean).length, el = $$('.hl .cp', d);
  if (cs.length < 2 || !n || n === cs.length) return near(r) || '跟著聲音慢慢念就好';
  if (el.length === cs.length) el.forEach((e, i) => e.classList.toggle('ms', m[i]));
  const zh = cs.filter((c, i) => m[i] && c.zh).map(c => `「${esc(c.zh)}」`);
  return zh.length === n && n < 3 ? `${zh.join('')}這裡沒聽清楚` : '框起來的地方沒聽清楚';
}

// 跟著念：聽示範 → 換他 → 停在結果，他自己決定再念一次還是往下
async function follow(d, s, cs, label, now) {
  const r = await say(d, s, cs, demo(d, s, now));
  if (r === null) return null;
  if (r.a) return r.a;                                                     // skip 跳過、redo 換成出聲／不出聲
  return r.said ? 'ok' : settle(d, s, cs, r, label);
}

// 念得怎樣：左邊一圈準確度，右邊一句話說哪裡要改。box：他念的那一句，念準的亮、沒念準的紅；was：上次幾分
function report(box, cs, r, was) {
  const bad = paint(box, r.pro), n = r.n, far = r.lv < 2 && near(r), key = r.pro && (st().seen.sc || 0) < 4 ? '<small class="key">亮的念準了，<em>紅的</em>還差一點</small>' : '';      // 前幾次說明一下顏色的意思
  const text = n === null ? r.lv === 2 ? '' : far || (r.lv ? '' : lost(box, cs, r)) : n < 60 && far ? far : advice(bad) || '每個音都念到了';
  if (key) { st().seen.sc = (st().seen.sc || 0) + 1; save(); }
  return card(n, r.lv, n === null ? r.lv === 2 ? '手機聽得很清楚' : r.lv ? '對方聽得懂' : '沒聽清楚' : `${word(n)}${was !== undefined && was !== n ? `<small>上次 ${was}%</small>` : ''}`, text + key);
}
const good = r => r.lv && !(r.n !== null && r.n < 60);                     // 可以往下了：亮的是往下那顆，不然亮的是再念一次。兩顆永遠都在
const pair = (r, t) => `<div class="two"><button class="${good(r) ? 'sub' : 'cta'}" data-a="again">${ico('mic')}再念一次</button><button class="${good(r) ? 'cta' : 'sub'}" data-a="next">${t}</button></div>`;

// 念完停在這裡：準確度、哪個音要改、聽自己的跟示範比。再念幾次都可以，按了才往下。
// 回傳 ok 講對了、weak 聽得懂可是不太準、miss 沒講出來（後兩種等一下會再練一次）；離開回傳 null
async function settle(d, x, cs, r, label = '按一下，再念一次', title = '') {
  const mid = $('.mid', d);
  let best = r, was;
  for (;;) {
    d.classList.add('rated');
    setTag(d, title || (r.lv ? good(r) ? '講對了' : '聽得懂' : r.n >= 60 ? '差一點點' : '再念一次看看'), r.lv ? 'g' : '');
    setFoot(d, report(mid, cs, r, was) + compare(r.clip) + pair(r, x.go || '下一步'));
    wire(d, x, r.clip);
    if (!r.lv) { let hand = false; d.addEventListener('click', () => { hand = true; }, { once: true }); wait(700).then(() => { if (!hand && $('.cmp', d)) speak(x, { v: 0, rate: .72, box: mid }); }); }      // 沒念對：放慢放一次示範，聽完再決定
    const a = await choose(d);
    if (a === null) return null;
    hush();
    if (best.n !== null) P.set(x.t, Math.max(best.n, P.get(x.t) || 0));
    if (a !== 'again') return !best.lv ? 'miss' : best.n !== null && best.n < 60 ? 'weak' : 'ok';
    wipe(mid);
    setTag(d, '換你，再念一次', 'now');
    title = '';
    setFoot(d, micFoot(label));
    const m = await say(d, x, cs, null, true);
    if (m === null) return null;
    if (m.a || m.said) continue;                                           // 不念了：回到剛剛的結果
    if (r.n !== null) was = r.n;
    r = m;
    if (r.lv > best.lv || (r.lv === best.lv && r.n > best.n)) best = r;
  }
}
// 對話裡他講完一句：停在他那一句，按了對方才接著講。念得怎樣看得到，想再練就再念，幾次都可以。
// b：他那一句的泡泡；o：{ x 哪一句, cs, r 念得怎樣（不出聲的只有 said）}；more()：再聽他講一次，回傳新的 o，沒講是 undefined，離開是 null
export async function stay(d, b, o, more, go = '繼續') {
  for (let was; ;) {
    const { x, cs, r } = o, chat = b.parentElement;
    mini(b, x, r);
    setFoot(d, r.said ? next(go) : report(b, cs, r, was) + pair(r, go));
    chat.scrollTo({ top: chat.scrollHeight, behavior: 'smooth' });
    const a = await choose(d);
    if (a === null) return null;
    hush();
    if (a !== 'again') return o;
    wipe(b);
    const m = await more();
    if (m === null) return null;
    if (m) { if (r.n !== null) was = r.n; o = m; }
  }
}

// ---- 每一種步驟 ----
const DO = {
  // 新的詞：聽 → 跟著念
  async block(box, s, c) {
    const cs = chips(L(), s, c.own, c.dict), kk = L() === 'en' ? kkOf(s.t) : '';
    for (;;) {
      const d = scr(box, '先聽', `
        ${ill(art(s, cs, c))}
        ${bigHtml(L(), s)}${kk ? `<p class="kk">${esc(kk)}</p>` : ''}
        ${para('mean', s.zh)}
        ${s.note ? `${para('note', s.note)}` : ''}${c.first && kk ? '<p class="note first">大字下面那排是音標，看不懂沒關係，跟著聲音念就好。</p>' : ''}
        ${hearBtns(s)}`, micFoot('按一下，跟著念', { rest: true }));
      $('.tag', d).classList.add('pre');
      const r = await follow(d, s, cs, '按一下，跟著念', '換你，跟著念');
      if (r !== 'redo') return r === 'skip' ? 'ok' : r;
    }
  },

  // 拼起來：看著念一次 → 把外語蓋起來，看中文再講一次
  async join(box, s, c) {
    const cs = chips(L(), s, c.own, c.dict);
    for (;;) {
      const d = scr(box, '先聽', `${ill(art(s, cs, c))}${chipsHtml(cs, { big: true, one: true })}${para('mean', s.zh)}${s.note ? `${para('note', s.note)}` : ''}${hearBtns(s)}`, micFoot('按一下，念整句', { rest: true }));
      $('.tag', d).classList.add('pre');
      const r = await follow(d, s, cs, '按一下，念整句', '換你，念一整句');
      if (r === null) return null;
      if (r === 'skip') return 'ok';
      if (r !== 'redo') break;
    }
    return DO.recall(box, { ...s, k: 'recall', tag: `${NAME()}蓋起來，再講一次`, cue: '', note: '' }, c);
  },

  // 換一個詞：新的那個看得到，其他的只留中文，自己拼
  async swap(box, s, c) {
    const nu = chips(L(), s, c.own, c.dict).filter(x => s.show?.includes(x.k) && x.zh);
    return DO.recall(box, { ...s, tag: nu.length === 1 ? `換成「${esc(nu[0].zh)}」，用${NAME()}講講看` : `自己拼一句，用${NAME()}講講看`, hint: 1, swap: true }, c);
  },

  // 看中文，自己講。講對的詞會掀開，沒聽到的留著問號；再不行就給答案、放慢帶他念
  async recall(box, s, c) {
    const cs = chips(L(), s, c.own, c.dict), show = new Set(s.show || []), im = ill(art(s, cs, c));
    let hint = s.hint || 0, got = null, peek = false, msg = '', tag = s.tag || `用${NAME()}講講看`, slow = 1;      // hint：0 只有中文、1 看得到順序、2 看答案
    for (let miss = 0; ;) {
      const full = hint >= 2;
      const d = scr(box, full ? '先聽' : tag, `
        ${im}${s.cue ? `${para('scene', s.cue)}` : ''}${para('ask', s.zh)}
        ${hint ? chipsHtml(cs, { mask: full ? null : x => !show.has(x.k) }) : ''}${hint === 1 && !msg ? '<p class="note">想不起來，就點問號看。</p>' : full ? hearBtns(s) : ''}`,
      micFoot(full ? '按一下，跟著念' : '按一下，講講看', { help: [!full && (hint ? ['show', '看答案'] : ['hint', '提示'])], said: full ? '念好了' : '想好了，看答案', rest: full, msg }), hint ? '' : 'solo');
      let ready = null;
      if (full) { $('.tag', d).classList.add('pre'); ready = demo(d, s, '換你，跟著念', slow); }
      d.addEventListener('click', e => {                                   // 點問號：只掀開那一格
        const b = e.target.closest('.cp.off'), i = b ? $$('.cp', d).indexOf(b) : -1;
        if (i < 0) return;
        show.add(cs[i].k);
        peek = true;
        b.outerHTML = chipHtml(cs[i], false);
        const h = C().snd[cs[i].j] || C().snd[cs[i].k];
        if (h) play(src(h[0]), { rate: st().set.rate });
      });
      const r = await say(d, s, cs, ready);
      if (r === null) return null;
      if (r.a === 'redo') continue;
      if (r.a === 'hint') { hint = 1; msg = ''; continue; }
      if (r.a === 'show') { hint = 2; peek = true; msg = ''; continue; }
      if (r.a === 'skip') { got = 0; break; }
      if (r.said && !full) {                                               // 不出聲：看答案，自己說有沒有講對
        const e = scr(box, '答案', `${im}${para('ask sm', s.zh)}${chipsHtml(cs, { big: true })}${hearBtns(s)}`, '<div class="two"><button class="sub" data-a="bad">沒講對</button><button class="cta" data-a="good">有講對</button></div>');
        speak(s, { v: 0, box: $('.hl', e) });
        const a = await choose(e);
        if (a === null) return null;
        hush();
        return a === 'good' ? 'ok' : 'miss';
      }
      if (r.said) { got = 0; break; }
      if (r.lv && !full) {
        got = peek ? 0 : 1;
        const proud = s.swap && !peek && c.proud?.();
        const e = scr(box, '', `${im}${chipsHtml(cs, { big: true, one: true })}${para('mean', s.zh)}${proud ? '<p class="note g">這一句沒有人教你，是你自己拼出來的。</p>' : ''}`, '');
        speak(s, { v: 1, box: $('.hl', e) });
        const z = await settle(e, s, cs, r, undefined, r.n < 60 && r.n !== null ? '句子對了，發音再練一下' : r.lv === 2 || r.n >= 75 ? '講對了' : '對方聽得懂');
        if (z === null) return null;
        if (got && z === 'weak') return 'weak';
        break;
      }
      if (full) { got = 0; if (await settle(d, s, cs, r) === null) return null; break; }      // 看著答案念：念得怎樣都停在結果
      miss++;
      const m = missing(cs, r), some = m.some(Boolean) && !m.every(Boolean);
      if (hint && !(some && miss < 2)) { hint = 2; peek = true; msg = lost(d, cs, r); slow = miss > 1 ? .72 : 1; continue; }      // 有提示還是沒講出來：給答案，帶他念
      if (some) cs.forEach((x, i) => { if (!m[i]) show.add(x.k); });       // 有聽到的掀開，剩下的再想想
      hint = 1;
      tag = '再講一次';
      msg = some ? '問號的地方沒聽到' : near(r) || '沒聽清楚，看著順序再講一次';
    }
    return got ? 'ok' : 'miss';
  },

  // 考一考：講一次，不給提示。手機沒聽出來的，看了答案自己說會不會（同一個意思常常不只一種講法）
  async check(box, s, c) {
    const cs = chips(L(), s, c.own, c.dict), im = ill(art(s, cs, c)), ans = chipsHtml(cs, { big: true, one: true }) + para('mean', s.zh) + hearBtns(s);
    for (;;) {
      const d = scr(box, s.tag, `${im}${para('ask', s.zh)}`, micFoot('按一下，講講看', { said: '想好了，看答案', skip: '不會' }), 'solo'), r = await say(d, s, cs);
      if (r === null) return null;
      if (r.a === 'redo') continue;
      if (r.a) return 'miss';
      const ok = r.lv && !r.said, e = scr(box, ok ? '講對了' : '這裡教的是這樣講', im + ans, ok ? next('下一句') : `${near(r) ? `<p class="heard">${near(r)}</p>` : ''}<div class="stack"><button class="cta" data-a="yes">${r.said ? '有講對' : '我會，只是講得不一樣'}</button><button class="sub" data-a="no">還不會</button></div>`);
      $('.tag', e).classList.toggle('g', !!ok);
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
    tell(s.zh);
    const d = scr(box, `${esc(c.who || '對方')}在說什麼？`, WAVE, `<div class="opts">${opts.map((o, i) => `<button data-a="${i}">${esc(o)}</button>`).join('')}</div>`, 'center');
    $('.wave', d).onclick = () => speak(s, { v: 0 });
    await wait(300);
    if (!d.isConnected) return null;
    speak(s, { v: 0 });
    for (;;) {
      const a = await choose(d);
      if (a === null) return null;
      const b = $(`.opts [data-a="${a}"]`, d);
      if (opts[a] === s.zh) { b.classList.add('yes'); break; }
      bad++;
      b.classList.add('nope');
      b.disabled = true;
      speak(s, { v: 0, rate: .8 });
    }
    hush();
    const e = scr(box, bad ? '是這個意思' : '聽對了', `${ill(art(s, cs, c))}${chipsHtml(cs, { big: true, one: true })}${para('mean', s.zh)}${hearBtns(s)}`, next());
    $('.tag', e).classList.toggle('g', !bad);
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
      tell(x.zh);
      const opts = shuffle([x, ...shuffle(it.filter(y => y !== x)).slice(0, 3)]);
      const e = scr(box, `聽聽看，是哪一個？　${n + 1}／${q.length}`, WAVE, `<div class="gd n2 pick${some ? ' im' : ''}">${opts.map((o, i) => `<button class="gc" data-a="${i}">${some ? im.get(o) : ''}<em>${esc(o.zh)}</em></button>`).join('')}</div>`, 'center');
      $('.wave', e).onclick = () => speak(x, { v: 0 });
      await wait(240);
      if (!e.isConnected) return null;
      speak(x, { v: 0 });
      for (;;) {
        const a = await choose(e);
        if (a === null) return null;
        const b = $(`.pick [data-a="${a}"]`, e);
        if (opts[a] === x) break;
        b.classList.add('nope');
        b.disabled = true;
        speak(x, { v: 0, rate: .8 });
      }
      const f = scr(box, '聽對了', `${im.get(x)}<p class="one" lang="${L()}">${ja ? rubyHtml(x.t) : esc(x.t)}</p>${x.r ? `<p class="bt">${roma(x.r)}</p>` : ''}${para('mean', x.zh)}${hearBtns(x)}`, next(n + 1 < q.length ? '下一個' : '下一步'));
      $('.tag', f).classList.add('g');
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
      tell(ch);
      const more = shuffle([...pool, ...(kata(ch) ? 'アイウエオカキク' : 'あいうえおかきく')].filter(x => x !== ch && K[toH(x)]?.r !== k.r)).filter((x, i, l) => l.indexOf(x) === i).slice(0, 3), opts = shuffle([ch, ...more]);
      const e = scr(box, '認字', `<p class="ask" style="text-align:center">哪一個念 <span class="g">${k.r}</span>？</p>`, `<div class="kr pick">${opts.map(o => `<button class="kc" data-a="${o}"><b lang="ja">${o}</b></button>`).join('')}</div>`, 'center');
      play(src(k.a), { rate: st().set.rate });
      for (;;) {
        const a = await choose(e);
        if (a === null) return null;
        const b = $(`.pick [data-a="${a}"]`, e);
        if (a === ch) break;
        b.classList.add('nope');
        b.insertAdjacentHTML('beforeend', `<i>${K[toH(a)]?.r || ''}</i>`);
        b.disabled = true;
      }
      const f = scr(box, '答對了', `<p class="one zi" lang="ja">${ch}</p><p class="mean">念 ${k.r}</p><p class="note">在「<span lang="ja">${s.word}</span>」${s.zh ? `（${esc(s.zh)}）` : ''}裡</p>`, next('下一個'));
      $('.tag', f).classList.add('g');
      play(src(k.a), { rate: st().set.rate });
      if (await choose(f) === null) return null;
      hush();
    }
    return 'ok';
  },

  // 來真的：跟對方一來一回。要講什麼用中文寫出來，日文、英文自己想；想不起來有提示。他每講完一句都停住，按了對方才接著講
  async talk(box, s, c) {
    const who = esc(c.who || '對方');
    const place = ill(s.pic || sceneOf(L(), c.no), 'pl'), lesson = c.no > 100 && !s.quick;      // quick：快問快答，對方直接問；s.pic：多練的情境有自己的現場圖
    let nth = 0;
    if (lesson) {                                                          // 先講清楚現在在哪裡、等一下要做什麼
      const e = scr(box, s.tag || '來真的，講一次', `${place}${para('say open', s.open)}<p class="note">要講什麼會用中文寫出來，${NAME()}自己想。<br>想不起來就按提示。</p>`, next('開始'));
      if (await choose(e) === null) return null;
    }
    const d = document.createElement('div');
    d.className = 'scr in talkbox';
    d.innerHTML = `<div class="tag">${s.tag || '來真的，講一次'}</div><div class="chat">${place}${para('scene', s.open)}</div><div class="foot"></div>`;
    box.replaceChildren(d);
    const chat = $('.chat', d), down = () => { chat.scrollTo({ top: chat.scrollHeight, behavior: 'smooth' }); };
    const add = (w, x, cs) => { const b = document.createElement('div'); b.className = `bub ${w} hl in`; b.innerHTML = `${chipsHtml(cs, { one: true })}${para('mean sm', x.zh)}`; chat.append(b); down(); return b; };
    if (!lesson && !s.quick) { setFoot(d, next('開始')); if (await choose(d) === null) return null; }
    if (s.quick) await wait(500);
    const win = esc(s.win || '講完了');
    let last = null, res = 'ok';
    for (const [i, x] of s.lines.entries()) {
      const nx = s.lines[i + 1];
      if (x.who === 'act') { const b = document.createElement('p'); b.className = 'scene act in'; b.innerHTML = `${s.pic ? '' : ill(eventOf(L(), c.no, nth++), 'ev')}${esc(x.zh)}`; chat.append(b); setFoot(d, nx.who === 'me' ? '' : next('繼續')); down(); setTimeout(down, 250); if (nx.who === 'me') await wait(700); else if (await choose(d) === null) return null; if (!d.isConnected) return null; continue; }      // 旁白：看完按了，對方才開口
      const cs = chips(L(), x, c.own, c.dict);
      if (x.who === 'npc') {
        setFoot(d, `<p class="wait">${who}在說話…</p>`);
        const b = add('npc', x, cs);
        last = [x, b];
        await speak(x, { v: 0, rate: c.slow ? .92 : 1, box: b });
        await wait(350);
        if (!d.isConnected) return null;
        continue;
      }
      let hint = 0, miss = 0, msg = '', show = new Set(), slow = 1, mine = null;
      const keep = r => { if (r?.n != null) P.set(x.t, Math.max(r.n, P.get(x.t) || 0)); return r; };      // 對話裡念得多準也記下來
      for (;;) {
        const full = hint >= 2, cue = x.cue && x.cue !== x.zh && (!x.zh || x.cue.length <= 12) ? x.cue : '';      // 長的就不重複寫，中文那句已經夠清楚
        setFoot(d, `<div class="turn${miss ? ' bad' : ''}"><small>${miss ? `${who}沒聽懂，再講一次` : `換你講${cue ? `：${esc(cue)}` : ''}`}</small>${para('', x.zh || cue)}</div>${hint ? `<div class="hintbox hl">${chipsHtml(cs, { mask: full ? null : y => !show.has(y.k), one: true })}</div>` : ''}${micFoot('按一下，開口講', { help: [last && ['re', '再聽對方說'], !full && ['hint', hint ? '看答案' : '提示']], said: '講好了', msg })}`);
        down();
        const ready = full ? (async () => { await wait(200); const h = $('.hintbox', d); if (h && $('.lamp', d)?.dataset.s !== 'live') await speak(x, { v: 0, rate: slow, box: h }); })() : null;
        const r = await say(d, x, cs, ready);
        if (r === null) return null;
        if (r.a === 'redo') continue;
        if (r.a === 're') { if (last) await speak(last[0], { v: 0, box: last[1] }); if (!d.isConnected) return null; continue; }
        if (r.a === 'hint') { hint++; msg = ''; if (hint >= 2) res = 'miss'; continue; }
        if (r.a === 'skip') { res = 'miss'; break; }
        mine = r;
        if (r.said || r.lv || ++miss > 3) break;
        const m = missing(cs, r), some = m.some(Boolean) && !m.every(Boolean);
        if (some) cs.forEach((y, i) => { if (!m[i]) show.add(y.k); });
        if (hint || miss > 1) { hint = 2; res = 'miss'; slow = .8; msg = near(r); } else { hint = 1; msg = some ? '問號的地方沒聽到' : near(r); }
      }
      const b = add('me', x, cs);
      if (!mine) { await wait(260); if (!d.isConnected) return null; continue; }      // 他按了跳過
      keep(mine);
      if (!nx) setTag(d, win, 'g');
      if (mine.said) speak(x, { v: 0, box: b });                           // 不出聲：念一次給他對
      const more = async () => {
        setFoot(d, `<div class="turn"><small>再念一次</small>${para('', x.zh || x.cue)}</div>${micFoot('按一下，開口講')}`);
        down();
        const m = await say(d, x, cs, null, true);
        return m === null ? null : m.a || m.said ? undefined : { x, cs, r: keep(m) };
      };
      if (await stay(d, b, { x, cs, r: mine }, more, nx ? '繼續' : '下一步') === null) return null;
      if (!nx) return res;                                                 // 最後一句是他講的：按這一次就好
    }
    setTag(d, win, 'g');
    setFoot(d, next());
    if (await choose(d) === null) return null;
    return res;
  },
};
const WAVE = `<button class="wave" data-re aria-label="再放一次">${ico('play')}</button><p class="note">點喇叭再聽一次</p>`;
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
  let again = false, proud = false, at = c.from || 0;
  c.proud = () => proud ? false : (proud = true);
  const arts = s => (s.k === 'talk' ? s.pic ? [s.pic] : [sceneOf(L(), s.no ?? c.no), eventOf(L(), s.no ?? c.no, 0), eventOf(L(), s.no ?? c.no, 1)] : (s.items || (s.t ? [s] : [])).flatMap(x => art(x, chips(L(), x, s.own || c.own, s.dict || c.dict), c))).filter(Boolean);
  load(q.flatMap(arts));                                                   // 這一課的圖一次抓好，斷網也看得到
  const sounds = s => (s.k === 'talk' ? s.lines.filter(x => x.a) : s.k === 'grid' ? s.items : s.a ? [s] : []).flatMap(x => x.a.map(src));
  for (let i = c.from || 0; i < q.length; i++) {
    bar.style.width = `${100 * i / q.length}%`;
    preload(q.slice(i, i + 3).flatMap(sounds));
    // 剛剛沒講出來的，在對話之前再練一次
    if (!again && miss.length && (q[i].k === 'talk' || i === q.length - 1)) { again = true; q.splice(i, 0, ...miss.sort((a, b) => !!a.old - !!b.old).slice(0, 4).map(s => ({ ...s, k: 'recall', tag: '剛剛不太順的，再一次', cue: '', hint: 0, show: null, swap: false, redo: true, go: '' }))); }
    const s = q[i], r = await DO[s.k](box, s, { ...c, no: s.no ?? c.no, own: s.own || c.own, dict: s.dict || c.dict, who: s.who || c.who });
    if (r === null || !root.isConnected) return null;
    if (s.k === 'block') c.first = false;
    if ((r === 'miss' || r === 'weak') && s.t && !again && s.k !== 'check') miss.push(s);
    c.done?.(s, r === 'weak' ? 'ok' : r);
    if (!s.redo) c.at?.(++at);
    if (c.stop?.()) break;
  }
  bar.style.width = '100%';
  return miss;
}
