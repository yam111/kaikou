// 考試的寫作：改寫句子、兩句合成一句、把字排成一句、看三張圖寫一段。
// 前三種照參考答案比，哪個字不一樣標出來；一樣的才說全對，不一樣的不說一定錯（別的寫法也可能對）。
// 整段的，App 看不出文法對不對：只看字數、大小寫、標點、三張圖有沒有都寫到，級分自己照官方的說明打。
// 他寫的：A[0] = { t 整句, s 0～2 分, p 用點的時候放了哪幾塊, lv 整段打幾級分 }
import { $, $$, C, ico, esc, choose, speak, stop, url, shuffle, sheet } from './ui.js';
import { st, save } from './store.js';
import { zh as zhHtml } from './text.js';
import { scr, setTag, setFoot } from './lesson.js';
import { TRAY, bankFoot, arrange, grade } from './tiles.js';
import { ill } from './ill.js';
import { X, jp, tx, lit, NO, K, sound } from './exam.js';
import { slips } from './slips.js';

export const lk = (a, t) => `<button class="lk" data-a="${a}">${t}</button>`, tapping = () => !!st().set.tap;      // tap：不打字，用點的排

// ---------- 跟參考答案比 ----------
const FULL = { "can't": 'can not', cannot: 'can not', "won't": 'will not', "shan't": 'shall not', "let's": 'let us',
  two: '2', three: '3', four: '4', five: '5', six: '6', seven: '7', eight: '8', nine: '9', ten: '10', fifteen: '15', twenty: '20', thirty: '30', forty: '40', fifty: '50' }, IS = /^(it|he|she|that|this|there|here|what|who|where|when|how|everything|everyone|somebody|nobody)'s$/;
export const words = t => t.replace(/[’‘]/g, "'").replace(/[^A-Za-z0-9' -]/g, ' ').split(/[\s-]+/).filter(w => /[A-Za-z0-9]/.test(w));
// 縮寫拆開、數字換成阿拉伯數字再比：doesn't 跟 does not、I'm 跟 I am、thirty 跟 30 都對
const open = w => { const l = w.toLowerCase(); return FULL[l] || (IS.test(l) ? l.replace("'s", ' is') : l.replace(/n't$/, ' not').replace(/'re$/, ' are').replace(/'m$/, ' am').replace(/'ll$/, ' will').replace(/'ve$/, ' have')); };
const canon = t => words(t).flatMap((w, i) => open(w).split(' ').map(k => ({ k, w, i })));
// 兩排字對起來：回傳我多寫或寫錯的（第幾個）、少寫的（第幾個）
function diff(a, b) {
  const n = a.length, m = b.length, L = Array.from({ length: n + 1 }, () => Array(m + 1).fill(0));
  for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--) L[i][j] = a[i].k === b[j].k ? 1 + L[i + 1][j + 1] : Math.max(L[i + 1][j], L[i][j + 1]);
  const more = [], less = [];
  let i = 0, j = 0;
  while (i < n && j < m) if (a[i].k === b[j].k) { i++; j++; } else if (L[i + 1][j] >= L[i][j + 1]) more.push(i++); else less.push(j++);
  while (i < n) more.push(i++);
  while (j < m) less.push(j++);
  return { more, less, off: Math.max(more.length, less.length) };
}
// 照官方的給分：2 正確無誤、1 有錯可是重點結構對（差一兩個字）、0 差很多。cap：該大寫沒大寫的
export function judge(x, text) {
  const me = canon(text || '');
  if (!me.length) return { s: 0, me, ans: x.ans[0], more: [], less: [], cap: [], off: 99 };
  const [d, ans] = [...x.ans, ...x.ok || []].map(a => [diff(me, canon(a)), a]).sort((p, q) => p[0].off - q[0].off)[0], you = canon(ans);
  const cap = d.off ? [] : me.filter((o, i) => o.w !== o.w.toLowerCase() !== (you[i].w !== you[i].w.toLowerCase()) && o.w.toLowerCase() === you[i].w.toLowerCase()).map((o, i, l) => you[me.indexOf(o)].w);
  return { ...d, s: d.off ? +(d.off <= Math.max(1, Math.round(you.length * .2))) : cap.length ? 1 : 2, me, you, ans, cap };
}
const whole = (x, mid) => [x.cue[0], mid.trim(), x.cue[1]].filter(Boolean).join(' ').replace(/ +(?=[.,?!])/g, '');
const score = (x, a) => a?.s ?? (a?.t ? judge(x, a.t).s : 0);

// ---------- 題目、寫字的地方 ----------
const ask = (x, tap) => `${(x.two || [x]).map((s, i) => `<p class="fo exq${x.two ? ' sm' : ''}" lang="en">${x.two ? `<i class="no">${i + 1}</i>` : ''}${tx(s, { tap })}</p>`).join('')}<p class="how">${zhHtml(x.how)}</p>`;
const line = (x, t = '') => `<div class="wrt"><b lang="en">${esc(x.cue[0])}</b><textarea rows="1" lang="en" autocapitalize="off" autocorrect="off" autocomplete="off" spellcheck="false" enterkeyhint="done" aria-label="把中間寫出來" placeholder="接著寫">${esc(t)}</textarea><b lang="en">${esc(x.cue[1])}</b></div>`;
const hole = x => `<p class="fo exq cue" lang="en">${esc(x.cue ? x.cue[0] : x.pre)} <u class="ho"></u> ${esc(x.cue ? x.cue[1] : x.post)}</p>`;
export const grow = e => { e.style.height = 'auto'; e.style.height = e.scrollHeight + 2 + 'px'; };
// 中間那一段，寫的時候只寫這裡：存整句，再打開要拿得回來
const midOf = (x, t = '') => { const [a, b] = x.cue; let s = t; if (s.startsWith(a)) s = s.slice(a.length); if (b && s.endsWith(b)) s = s.slice(0, -b.length); return s.trim(); };
// 用點的：一塊一塊。more 是原句裡有、答案用不到的
const bit = (h, more) => ({ k: words(h).map(w => w.toLowerCase()), h: esc(h), r: '', zh: '', ...(more ? { more: true } : {}) });
const bricks = x => x.k === 'order'
  ? { want: x.o.map(h => bit(h)), more: [], seqs: x.seqs.map(s => s.flatMap(i => bit(x.o[i]).k)) }
  : { want: x.bits.map(h => bit(h)), more: x.more.map(h => bit(h, true)), seqs: x.ans.map(a => words(midOf(x, a)).map(w => w.toLowerCase())) };
const paste = (x, t) => x.k === 'order' ? [x.pre, t, x.post].filter(Boolean).join(' ').replace(/ +(?=[.,?!])/g, '') : whole(x, t);

// ---------- 對完答案 ----------
// 他寫的，跟答案不一樣的字標紅；底下說差了哪幾個字
export const red = r => `<div class="mine2 diff"><small>你寫的</small><p class="fo" lang="en">${r.me.filter((y, i, l) => !i || l[i - 1].i !== y.i).map(y => `<span class="${r.more.some(i => r.me[i].i === y.i) ? 'bad' : ''}">${esc(y.w)}</span>`).join(' ')}</p></div>`;
export const off = r => r.you && r.less.length ? `<p class="note">${r.more.length ? '紅的不一樣，' : ''}答案有這幾個字：<b lang="en">${esc([...new Set(r.less.map(i => r.you[i].w))].join('、'))}</b></p>` : r.more.length ? '<p class="note">紅的是多出來的。</p>' : r.cap.length ? `<p class="note">字都對，<b lang="en">${esc(r.cap.join('、'))}</b> 要大寫。</p>` : '';
const POINT = ['這一題大概 0 分', '這一題大概 1 分：有錯，可是句型對', '這一題 2 分'];
function result(x, a) {
  const o = x.k === 'order', s = score(x, a), r = !o && a?.t ? judge(x, a.t) : null, no = r && r.s < 2;
  const mine = no ? red(r) : o && a?.t && s < 2 && a.no ? `<div class="mine2 diff"><small>你排的</small><p class="fo" lang="en">${esc(a.t)}</p></div>` : '';
  const miss = no ? off(r) : '';
  const same = !o && r && r.ans !== x.ans[0] && r.s === 2 ? r.ans : '', rest = (x.ans || []).slice(1).filter(y => y !== same);
  return `${mine}${miss}<div class="paper"><p class="fo exq" lang="en">${tx(x.s, { tap: true })}</p>${lit(x.s.zh, true)}<button class="lk snd" data-au>${ico('play')}念給我聽</button></div>
    <p class="why2">${zhHtml(x.why[0])}</p>${rest.length || same ? `<p class="note">這樣寫也對：<br>${[same, ...rest].filter(Boolean).slice(0, 3).map(y => `<b lang="en">${esc(y)}</b>`).join('<br>')}</p>` : ''}`;
}

// ---------- 練一題：改寫、合併、重組 ----------
async function short(box, x, last) {
  const go = last ? '看這一輪的結果' : '下一題', o = x.k === 'order';
  let text = '', a = null;
  for (;;) {
    if (o || tapping()) {
      const d = scr(box, esc(K(x.k).name), `<div class="exb" data-no="${NO()}">${o ? `<p class="how">${zhHtml('把下面的字全部用上，排成一句')}</p>` : ask(x, true)}${hole(x)}</div>`, TRAY + bankFoot({ help: [['hint', '提示'], !o && ['type', '改用打字']], skip: '跳過' }), 'lay exam');
      const r = await arrange(d, bricks(x));
      if (r === null) return null;
      if (r.a === 'type') { st().set.tap = false; save(); continue; }
      if (r.a === 'skip') return 0;
      if (r.a) continue;
      a = { t: paste(x, r.mine), s: grade(r) === 2 ? 2 : 1 };
    } else {
      const d = scr(box, esc(K(x.k).name), `<div class="exb" data-no="${NO()}">${ask(x, true)}${line(x, text)}</div>`, `<div class="stack"><button class="cta" data-a="ok" disabled>對答案</button><div class="two">${lk('tap', '不打字，用點的')}${lk('skip', '跳過這題')}</div></div>`, 'exam'), e = $('textarea', d), b = $('[data-a=ok]', d);
      const sync = () => { grow(e); b.disabled = !words(e.value).length; };
      e.oninput = sync;
      e.onkeydown = k => { if (k.key === 'Enter') { k.preventDefault(); if (!b.disabled) b.click(); } };
      sync();
      const r = await choose(d);
      if (r === null) return null;
      text = e.value;
      if (r === 'tap') { st().set.tap = true; save(); continue; }
      if (r === 'skip') return 0;
      a = { t: whole(x, text) };
      a.s = judge(x, a.t).s;
    }
    for (;;) {
      const d = scr(box, '', `<div class="exb" data-no="${NO()}" data-done="1">${result(x, a)}</div>`, '', 'exam'), ok = a.s === 2;
      setTag(d, ok ? a.own ? '照你說的，算對' : '對了' : o ? '排對了，不是第一次就對' : a.s ? '差一點點' : '跟答案不一樣', ok ? 'g' : '');
      setFoot(d, `<div class="stack">${ok ? '' : `<p class="note ctr">${POINT[a.s]}${o ? '' : '。別的寫法也可能對，App 看不出來'}</p>`}<div class="two"><button class="sub" data-a="again">${o || tapping() ? '再排一次' : '再寫一次'}</button><button class="cta" data-a="next">${go}</button></div>${ok || o ? '' : lk('mine', '我寫的也對，算我對')}</div>`);
      wire(d, x);
      speak({ a: [x.au] }, { v: 0, box: $('.paper', d) });
      const r = await choose(d);
      if (r === null) return null;
      stop();
      if (r === 'mine') { a = { ...a, s: 2, own: 1 }; continue; }
      if (r === 'next') return [a];
      break;                                                               // 再寫一次：剛剛寫的還在，改一改就好
    }
  }
}
function wire(d, x) {
  const b = $('[data-au]', d);
  if (b) b.onclick = () => speak({ a: [x.au] }, { v: 0, box: b.closest('.paper') });
}

// ---------- 模擬考裡寫：不說對不對 ----------
// 排的跟答案差多少：一樣 2 分，只有一塊放錯位置 1 分
const near = (s, p) => { if (s.join() === p.join()) return 2; for (let i = 0; i < s.length; i++) for (let j = 0; j < s.length; j++) { const t = s.filter((_, k) => k !== i); t.splice(j, 0, s[i]); if (t.join() === p.join()) return 1; } return 0; };
const pieceList = x => { const q = bricks(x), all = [...q.want, ...q.more]; return all.map((t, i) => [t, i]).sort((p, r) => (p[0].h < r[0].h ? -1 : 1)); };      // 照字母排，看不出順序
const tray = (x, p = []) => `<div class="tray">${p.length ? p.map(i => `<button class="tl" data-b="${i}"><b class="fo" lang="en">${pieceOf(x, i)}</b></button>`).join('') : '<p>點下面的字，照順序排</p>'}</div><div class="bank">${pieceList(x).map(([t, i]) => `<button class="tl${p.includes(i) ? ' gone' : ''}" data-b="${i}"${p.includes(i) ? ' disabled' : ''}><b class="fo" lang="en">${t.h}</b></button>`).join('')}</div>`;
const pieceOf = (x, i) => { const q = bricks(x); return [...q.want, ...q.more][i].h; };
function inner(x, a) {
  if (x.k === 'order') return `${hole(x)}<div class="tr2">${tray(x, a?.p)}</div>`;
  return tapping() ? `${ask(x)}${hole(x)}<div class="tr2">${tray(x, a?.p)}</div><button class="lk" data-sw>改用打字</button>` : `${ask(x)}${line(x, midOf(x, a?.t))}<button class="lk" data-sw>不打字，用點的</button>`;
}
function fill(d, x, A, keep) {
  const m = $('.exb', d), a = () => (A[0] ||= {}), draw = () => { m.innerHTML = body(x, A, false, +m.dataset.n); on(); };
  function on() {
    const e = $('textarea', m), w = $('[data-sw]', m);
    if (e) { grow(e); e.oninput = () => { grow(e); if (words(e.value).length) { a().t = x.k === 'essay' ? e.value : whole(x, e.value); delete a().p; } else A.length = 0; if (x.k === 'essay') count(m, e.value); keep(); }; if (x.k !== 'essay') e.onkeydown = k => { if (k.key === 'Enter') { k.preventDefault(); e.blur(); } }; }
    if (w) w.onclick = () => { st().set.tap = !st().set.tap; if (st().set.tap && A[0] && !A[0].p) A.length = 0; draw(); keep(); };
    if (x.k === 'essay') { count(m, a0(A)); helpOf(m, x); }
  }
  m.dataset.n = $('.no', m)?.textContent || 0;
  m.addEventListener('click', e => {
    const b = e.target.closest('.tr2 [data-b]');
    if (!b) return;
    const i = +b.dataset.b, p = (a().p ||= []), at = p.indexOf(i);
    if (at < 0) p.push(i); else p.splice(at, 1);
    if (p.length) A[0] = { p, t: paste(x, p.map(j => new DOMParser().parseFromString(pieceOf(x, j), 'text/html').body.textContent).join(' ')) }; else A.length = 0;
    if (x.k === 'order' && A[0]) { A[0].s = p.length < x.o.length ? 0 : Math.max(...x.seqs.map(s => near(s, p))); A[0].no = 1; }      // 沒有全部用上就不給分，官方這樣寫的
    $('.tr2', m).innerHTML = tray(x, p);
    keep();
  });
  on();
}
const a0 = A => A?.[0]?.t || '';

// ---------- 看三張圖寫一段 ----------
const LEVEL = ['沒有寫，或等於沒有寫', '只寫到一件事；文法、用字錯太多，很難看懂', '只寫到一部分，有讓人看不懂或誤會的地方；文法、用字都有錯，要很有耐心才看得懂', '大致寫到了，可是意思沒有講完整；文法、用字有錯，有一點影響看懂', '大致都寫到了；文法、用字有錯，不影響看懂', '三張圖都寫對了；文法、用字幾乎沒有錯'];
export const nw = t => words(t).length, sentences = t => (t.match(/[^.!?\n]+[.!?]*["”]?/g) || []).map(s => s.trim()).filter(s => /[A-Za-z]/.test(s));      // 一句一句拆開
const count = (m, t) => { const e = $('.wc', m); if (e) { const n = nw(t); e.innerHTML = `寫了 <b>${n}</b> 個字，大約 50 個`; e.classList.toggle('g', n >= 40 && n <= 65); } };
const three = (x, cap) => `<div class="ps3${cap ? ' col' : ''}">${x.pics.map((p, i) => `<figure>${ill(p, 'op')}<figcaption>${cap ? esc(x.pz[i]) : i + 1}</figcaption></figure>`).join('')}</div>`;
const sheetOf = (x, t = '') => `<p class="how sit">${zhHtml(x.sit)}</p>${three(x)}<div class="wrp"><textarea rows="6" lang="en" autocapitalize="off" autocorrect="off" autocomplete="off" spellcheck="false" aria-label="在這裡寫" placeholder="用英文寫，三張圖都要寫到">${esc(t)}</textarea><div class="wcr"><p class="wc"></p><button class="lk" data-hp>給我一些字</button></div></div><div class="hps" hidden></div>`;
// 寫的時候三張圖很小：點一下放大看
const zoom = (m, x) => $$('.ps3 figure', m).forEach((f, i) => { f.onclick = () => sheet(`<div class="zoom">${ill(x.pics[i], 'pl')}</div><p class="note ctr">第 ${i + 1} 張圖</p><div class="stack"><button class="cta" data-close>回去寫</button></div>`); });
const helpOf = (m, x) => { zoom(m, x); const b = $('[data-hp]', m), h = $('.hps', m); if (b) b.onclick = () => { h.hidden = !h.hidden; b.textContent = h.hidden ? '給我一些字' : '收起來'; h.innerHTML = x.hint.map((l, i) => `<p><i class="no">${i + 1}</i>${l.map(([e, z]) => `<span><b lang="en">${esc(e)}</b>${esc(z)}</span>`).join('')}</p>`).join(''); }; };
// App 看得出來的：一條一條，做到打勾，沒做到說哪裡。len：[最少幾個字, 最多, 題目要幾個字]；more：這種題目另外要看的
const li = (ok, a, b) => `<p class="${ok ? 'y' : 'n'}">${ico(ok ? 'ok' : 'x')}<span>${ok ? a : b}</span></p>`;
export function check(t, [lo, hi, want], more = []) {
  const n = nw(t), low = sentences(t).filter(s => /^[^A-Za-z]*[a-z]/.test(s)), end = !/[.!?]["”]?\s*$/.test(t.trim()), i = (t.match(/(^|[\s"“])i(?=[\s'’,.!?]|$)/g) || []).length;
  const kk = C().kk || {}, odd = [...new Set(words(t).filter(w => /^[a-z]/.test(w) && !kk[w.toLowerCase()] && !/\d/.test(w)))].slice(0, 6), wide = /[，。！？]/.test(t);
  return `<div class="chk">${[
    li(n >= lo && n <= hi, `寫了 ${n} 個字，長度剛好`, n < lo ? `寫了 ${n} 個字，要大約 ${want} 個，再多寫${n < lo * .7 ? '一些' : '一兩句'}` : `寫了 ${n} 個字，比 ${want} 個多不少，挑重點就好`),
    ...more.map(m => li(...m)),
    li(!low.length, '每一句開頭都有大寫', `這幾句開頭要大寫：<b lang="en">${low.slice(0, 3).map(s => esc(s.split(/\s+/).slice(0, 3).join(' '))).join('…、')}…</b>`),
    li(!end && !wide, '句尾都有標點', wide ? '用到中文的標點了，換成英文的 . , ! ?' : '最後一句少了句點'),
    i ? li(false, '', '單獨的 i（我）不管在哪裡都要大寫 I') : '',
    odd.length ? li(false, '', `這幾個字 App 不認得，看一下有沒有拼錯：<b lang="en">${esc(odd.join('、'))}</b>`) : '',
    ...slips(t).map(([w, why]) => li(false, '', `<u lang="en">${esc(w)}</u>　${why}`))].join('')}</div>`;
}
const check3 = (x, t) => { const has = x.kw.map(l => l.some(k => new RegExp(`\\b${k}\\b`, 'i').test(t))); return check(t, [40, 65, 50], [[has.every(Boolean), '三張圖都寫到了', `第 ${has.map((v, j) => (v ? 0 : j + 1)).filter(Boolean).join('、')} 張圖好像沒有寫到`]]); };
const model = x => `<div class="paper"><h4 lang="en">${jp(x.title)}</h4>${lit(x.tz, true)}<p class="fo" lang="en">${x.x.map((s, i) => `<span data-l="1-${i}">${tx(s, { tap: true })}</span>`).join(' ')}</p>${lit(x.x.map(s => s.zh).join(''), true)}<button class="lk snd" data-rd>${ico('play')}念給我聽</button></div>`;
export const levels = (lv, L = LEVEL) => `<div class="lvs">${L.map((t, i) => `<button data-lv="${i}" aria-pressed="${lv === i}"><b>${i}</b><span>${t}</span></button>`).reverse().join('')}</div>`;
const essayDone = (x, a) => `${a?.t ? `<div class="mine2"><small>你寫的</small><p class="fo" lang="en">${esc(a.t).replace(/\n/g, '<br>')}</p></div>${check3(x, a.t)}` : ''}<h3 class="sec3">範文</h3>${three(x, true)}${model(x)}${a?.t ? `<h3 class="sec3">照官方的說明，自己打個級分</h3><p class="secp">文法對不對 App 看不出來。跟範文比一比，挑最像的那一個。</p>${levels(a.lv)}` : ''}`;
function wireEssay(d, x, a, after) {
  const b = $('[data-rd]', d);
  if (b) b.onclick = () => sound(b.closest('.paper'), x, st().set.rate, x.rd);
  $$('[data-lv]', d).forEach(e => { e.onclick = () => { if (!a) return; a.lv = +e.dataset.lv; $$('[data-lv]', d).forEach(y => y.setAttribute('aria-pressed', y === e)); save(); after?.(); }; });
}
async function essay(box, x, last) {
  let a = null, text = '';
  const d0 = scr(box, '先看題目', `<div class="exb"><p class="how sit">${zhHtml(x.sit)}</p>${three(x, true)}</div>`, `<div class="stack"><button class="cta" data-a="go">開始寫</button>${lk('skip', '跳過這題')}</div>`, 'exam');
  const g = await choose(d0);
  if (g !== 'go') return g === null ? null : 0;
  for (;;) {
    const d = scr(box, '寫大約 50 個字', `<div class="exb">${sheetOf(x, text)}</div>`, '<div class="stack"><button class="cta" data-a="ok" disabled>寫好了，看看哪裡要改</button></div>', 'exam'), m = $('.exb', d), e = $('textarea', d), b = $('[data-a=ok]', d);
    const sync = () => { count(m, e.value); b.disabled = nw(e.value) < 5; if (e.scrollHeight > e.clientHeight) grow(e); };
    e.oninput = sync;
    helpOf(m, x);
    sync();
    if (await choose(d) === null) return null;
    text = e.value;
    a = { t: text.trim(), ...(a?.lv !== undefined ? { lv: a.lv } : {}) };
    const f = scr(box, '看看哪裡要改', `<div class="exb" data-no="${NO()}" data-done="1">${essayDone(x, a)}</div>`, `<div class="two"><button class="sub" data-a="again">再改一改</button><button class="cta" data-a="next">${last ? '看這一輪的結果' : '下一題'}</button></div>`, 'exam');
    wireEssay(f, x, a);
    const r = await choose(f);
    if (r === null) return null;
    stop();
    if (r === 'next') return [a];
  }
}

// ---------- 給 exam.js 用的 ----------
function body(x, A, done, n = 0) {
  if (x.k === 'essay') return done ? essayDone(x, A?.[0]) : `${n ? `<i class="no">${n}</i>` : ''}${sheetOf(x, a0(A))}`;
  if (!done) return `${n ? `<i class="no">${n}</i>` : ''}${inner(x, A?.[0])}`;
  return `${x.k === 'order' ? hole(x) : ask(x)}${A?.[0]?.t ? `<p class="note">${POINT[score(x, A[0])]}</p>` : ''}${result(x, A?.[0])}`;
}
const both = { body, fill, wire, has: (x, a) => !!a?.t, keep: A => A, sounds: x => [x.au], sum: (n, ok) => ok === n ? `${n} 題都一次就寫對` : `${n} 題，${ok} 題一次就寫對` };
const row = { ...both, ok: (x, a) => score(x, a) === 2, tell: x => ({ ans: x.k === 'order' ? x.s.t : x.ans[0], mid: x.k === 'order' ? '' : midOf(x, x.ans[0]) }), one: short, name: x => x.k === 'order' ? x.s.t : (x.two || [x])[0].t };
export const WRITE = {
  rewrite: row, combine: row, order: row,
  essay: { ...both, ok: (x, a) => a?.lv >= 4, tell: x => ({ ans: x.x.map(s => s.t).join(' ') }), one: essay, wire: (d, x) => wireEssay(d, x), name: x => x.title, sounds: x => [x.rd.a], sum: () => '寫完了一段' },
};
// 寫作的成績：第一部分一題 2 分，第二部分 5 級分，照官網的公式加起來
const parts = (M, r) => { const it = M.filter(m => m.k.k !== 'essay'), p = it.map(m => [m.k.name, m.ids.reduce((s, id) => s + score(X().items[id], r.a[id]?.[0]), 0), m.ids.length * 2]), e = M.find(m => m.k.k === 'essay').ids[0]; return { p, one: p.reduce((s, y) => s + y[1], 0), e, a: r.a[e]?.[0] }; };
const total = (one, lv) => Math.round((one / 30 + lv / 5) * 50);
export const writeMarks = {
  html(M, r, late) {
    const { p, one, e, a } = parts(M, r), lv = a?.t ? a.lv : 0;
    return `<div class="res"><h1 class="tot"></h1><p class="tos"></p></div>
      ${p.map(([t, n, m]) => `<div class="exm"><span><b>${esc(t)}</b><small>${m} 分拿 ${n} 分</small></span><i><i class="${n / m >= .7 ? 'ok' : ''}" style="width:${100 * n / m}%"></i></i><em>${n}</em></div>`).join('')}
      <h2 class="sec">看圖寫一段</h2><div class="exb es" data-no="${NO()}" data-done="1">${essayDone(X().items[e], a)}${a?.t ? '' : '<p class="note">這一篇沒有寫，算 0 級分。</p>'}</div>
      <p class="secp">${late ? '超過時間才寫完，真的考試要再快一點。' : ''}總分照官網的算法：（第一部分得分 ÷ 30 ＋ 第二部分級分 ÷ 5）× 50，70 分通過。改寫、合併的給分是 App 照參考答案比的，級分是你自己打的，都跟真的老師改的會有一點差。</p>`;
  },
  wire(root, M, r) {
    const { one, e, a } = parts(M, r), show = () => { const lv = a?.t ? a.lv : 0, n = lv === undefined ? null : total(one, lv); $('.tot', root).textContent = n === null ? `第一部分 30 分拿 ${one} 分` : `大約 ${n} 分`; $('.tos', root).textContent = n === null ? '往下滑，幫自己寫的那一段打個級分，總分就算得出來。' : n >= 70 ? '70 分通過，照這樣有機會過。' : `70 分通過，還差 ${70 - n} 分。`; };
    wireEssay($('.es', root), X().items[e], a, show);
    show();
  },
  was: (M, r) => { const { one, a } = parts(M, r); return [one, a?.lv ?? null]; },
};
