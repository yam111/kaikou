// 中級的寫作：把一段中文翻成英文（trans）、照提示寫一篇作文或 email（comp），和這一份的成績。
// 翻譯：練習的時候一句一句寫，跟幾種對的寫法比，不一樣的地方標紅；模擬考一次寫整段。作文：App 只看得出字數、大小寫、標點、常寫錯的，內容寫得好不好要自己跟範文比。
// 兩題都是自己照官方的說明打級分。他寫的：A[0] = { t 整段, s: [翻譯的每一句 2 對了／1 差一點／0 不一樣／-1 跳過], lv 幾級分 }
import { $, $$, ico, esc, choose, speak, stop } from './ui.js';
import { st, save } from './store.js';
import { zh as zhHtml } from './text.js';
import { scr, setTag, setFoot, lay } from './lesson.js';
import { X, K, NO, jp, tx, lit, sound } from './exam.js';
import { lk, tapping, judge, red, off, check, levels, grow, nw, words, sentences } from './exwrite.js';
import { GL, BAG, face } from './exsay.js';

const LEVEL = {
  trans: ['沒有寫，或等於沒有寫', '幾乎看不出原來的意思，用字、文法都錯得很嚴重', '只翻出一部分；句子的結構不對，大多看不懂', '意思沒有完全翻出來，前後接得不順；用字、文法常常錯，有些地方看不懂', '意思大致都翻到了，句子大致正確；偶爾有錯，不影響看懂', '意思都翻到了，前後接得很順；用字、文法、拼字、標點幾乎沒有錯'],
  comp: ['沒有寫，或等於沒有寫', '沒有照題目寫，看不懂；會的字很少，錯太多', '只有一部分照題目寫，大多看不懂；很多地方都錯', '大致照題目寫，可是沒有講完整；錯偏多，影響看懂', '照題目寫，大致清楚完整；用字、句型大致正確，有錯但不影響看懂', '照題目寫，清楚有條理；用字、句型有變化，只有偶爾的小錯'],
};
const WANT = { trans: [0, 0], comp: [100, 145] };                          // 作文幾個字算剛好；翻譯不看字數
const box1 = (rows, t, ph) => `<div class="wrp"><textarea rows="${rows}" lang="en" autocapitalize="off" autocorrect="off" autocomplete="off" spellcheck="false" aria-label="在這裡寫" placeholder="${ph}">${esc(t)}</textarea><div class="wcr"><p class="wc"></p>`;
const count = (m, x, t) => { const e = $('.wc', m), n = nw(t); if (!e) return; e.innerHTML = x.k === 'comp' ? `寫了 <b>${n}</b> 個字，大約 120 個` : `寫了 <b>${n}</b> 個字`; e.classList.toggle('g', x.k === 'comp' && n >= WANT.comp[0] && n <= WANT.comp[1]); };
const fit = e => { if (e.scrollHeight > e.clientHeight) grow(e); };
const picker = (x, lv) => `<h3 class="sec3">照官方的說明，自己打個級分</h3><p class="secp">${x.k === 'trans' ? '跟範例比一比' : '內容和文法好不好，App 看不出來。跟範文比一比'}，挑最像的那一個。</p>${levels(lv, LEVEL[x.k])}`;
const whole = t => `<div class="mine2"><small>你寫的</small><p class="fo" lang="en">${esc(t).replace(/\n/g, '<br>')}</p></div>`;

// ---------- 把一段中文翻成英文 ----------
const para = (x, i = -1) => `<p class="how sit tz">${x.x.map((s, j) => j === i ? `<mark>${esc(s.zh)}</mark>` : esc(s.zh)).join('')}</p>`;
const more = (s, same = '') => { const l = [same, ...s.ans.slice(1).filter(y => y !== same)].filter(y => y && y !== s.ans[0]).slice(0, 4); return l.length ? `<p class="note">這樣寫也對：<br>${l.map(y => `<b lang="en">${esc(y)}</b>`).join('<br>')}</p>` : ''; };
const model1 = s => `<div class="paper"><p class="fo exq" lang="en">${tx(s, { tap: true })}</p>${lit(s.zh, true)}<button class="lk snd" data-au>${ico('play')}念給我聽</button></div><p class="why2">${zhHtml(s.why)}</p>`;
const SAID = ['跟範例不一樣', '差一點點', '對了'];

async function sentence(box, x, i, last) {
  const s = x.x[i], S = { ...GL(s), a: [s.au], go: last ? '看整段' : '下一句' }, tag = `第 ${i + 1} 句，共 ${x.x.length} 句`;
  let text = '', a;
  for (;;) {
    if (tapping()) {
      const r = await lay(box, S, BAG(), { tag, top: para(x, i), view: `${face(S)}<p class="why2">${zhHtml(s.why)}</p>${more(s)}`, help: [['hint', '提示'], ['type', '改用打字']], skip: '跳過' });
      if (r === null || r === 'skip') return r;
      if (r === 'type') { st().set.tap = false; save(); continue; }
      if (r === 'redo') continue;
      return { t: s.t, s: r === 'ok' ? 2 : r === 'weak' ? 1 : 0 };
    }
    const d = scr(box, tag, `<div class="exb" data-no="${NO()}">${para(x, i)}${box1(3, text, '把亮的這一句寫成英文')}</div></div></div>`, `<div class="stack"><button class="cta" data-a="ok" disabled>對答案</button><div class="two">${lk('tap', '不打字，用點的')}${lk('skip', '跳過這句')}</div></div>`, 'exam'), e = $('textarea', d), b = $('[data-a=ok]', d);
    const sync = () => { fit(e); b.disabled = !words(e.value).length; };
    e.oninput = sync;
    e.onkeydown = k => { if (k.key === 'Enter') { k.preventDefault(); if (!b.disabled) b.click(); } };
    sync();
    const r = await choose(d);
    if (r === null) return null;
    text = e.value;
    if (r === 'tap') { st().set.tap = true; save(); continue; }
    if (r === 'skip') return 'skip';
    const j = judge(s, text);
    a = { t: text.trim(), s: j.s };
    for (;;) {
      const f = scr(box, '', `<div class="exb" data-no="${NO()}" data-done="1">${j.s < 2 ? red(j) + off(j) : ''}${model1(s)}${more(s, j.s === 2 ? j.ans : '')}</div>`, '', 'exam'), ok = a.s === 2;
      setTag(f, ok && a.own ? '照你說的，算對' : SAID[a.s], ok ? 'g' : '');
      setFoot(f, `<div class="stack">${ok ? '' : '<p class="note ctr">別的寫法也可能對，App 看不出來。跟範例比一比。</p>'}<div class="two"><button class="sub" data-a="again">再寫一次</button><button class="cta" data-a="next">${S.go}</button></div>${ok ? '' : lk('mine', '我寫的也對，算我對')}</div>`);
      const hear = () => speak(S, { v: 0, box: $('.paper', f) });
      $('[data-au]', f).onclick = hear;
      hear();
      const q = await choose(f);
      if (q === null) return null;
      stop();
      if (q === 'mine') { a = { ...a, s: 2, own: 1 }; continue; }
      if (q === 'next') return a;
      break;                                                               // 再寫一次：剛剛寫的還在，改一改就好
    }
  }
}
async function translate(box, x, last) {
  const got = [];
  for (let i = 0; i < x.x.length; i++) {
    const r = await sentence(box, x, i, i + 1 === x.x.length);
    if (r === null) return null;
    got.push(r === 'skip' ? null : r);
  }
  if (!got.some(Boolean)) return 0;
  const a = { t: got.map(y => y?.t).filter(Boolean).join(' '), s: got.map(y => y ? y.s : -1) };
  if (a.s.every(s => s === 2)) a.lv = 5;                                   // 每一句都對：先幫他選好，他可以改
  return finish(box, x, a, last);
}
// 整段的範例：每一句點得開，按一下從頭念到尾
const model = x => `<div class="paper"><p class="fo rdp" lang="en">${x.x.map((s, i) => `<span data-l="1-${i}">${tx(s, { tap: true })}</span>`).join(' ')}</p>${lit(x.x.map(s => s.zh).join(''), true)}<button class="lk snd" data-all>${ico('play')}念給我聽</button></div>`;
// 模擬考一次寫整段：句數剛好一樣，就一句一句對
function transDone(x, a) {
  const mine = a?.t && !a.s ? sentences(a.t) : [], one = mine.length === x.x.length;
  return `${a?.t ? whole(a.t) : ''}${a?.s ? `<p class="note">${a.s.map((s, i) => `第 ${i + 1} 句${s < 0 ? '沒有寫' : SAID[s]}`).join('、')}。</p>` : ''}<h3 class="sec3">可以這樣寫</h3>${model(x)}
    ${one ? `<h3 class="sec3">一句一句比</h3>${x.x.map((s, i) => { const j = judge(s, mine[i]); return `<div class="cmp1"><p class="secp"><i class="no">${i + 1}</i>${esc(s.zh)}</p>${j.s === 2 ? `<div class="mine2"><small>你寫的，對了</small><p class="fo" lang="en">${esc(mine[i])}</p></div>` : `${red(j)}<p class="fo" lang="en">${esc(j.ans)}</p>`}<p class="note">${zhHtml(s.why)}</p></div>`; }).join('')}` : `<h3 class="sec3">容易寫錯的地方</h3>${x.x.map((s, i) => `<p class="note"><i class="no">${i + 1}</i>${zhHtml(s.why)}</p>`).join('')}`}
    ${a?.t ? picker(x, a.lv) : ''}`;
}

// ---------- 照提示寫一篇 ----------
const topic = x => `<div class="how sit"><p>${x.form === 'email' ? '寫一封 email。' : ''}${zhHtml(x.sit)}</p><ol class="pts">${x.pts.map(p => `<li>${zhHtml(p)}</li>`).join('')}</ol></div>`;
const helps = x => `${x.hint.map((l, i) => `<p><i class="no">${i + 1}</i>${l.map(([e, z]) => `<span><b lang="en">${esc(e)}</b>${esc(z)}</span>`).join('')}</p>`).join('')}<p><i class="no">句型</i>${x.use.map(([e, z]) => `<span><b lang="en">${esc(e)}</b>${esc(z)}</span>`).join('')}</p>`;
const sheetOf = (x, t = '') => x.k === 'trans' ? `${para(x)}${box1(7, t, '把整段寫成英文')}</div></div>` : `${topic(x)}${box1(9, t, '用英文寫，兩件事都要寫到')}<button class="lk" data-hp>給我一些字</button></div></div><div class="hps" hidden></div>`;
const helpOf = (m, x) => { const b = $('[data-hp]', m), h = $('.hps', m); if (b) b.onclick = () => { h.hidden = !h.hidden; b.textContent = h.hidden ? '給我一些字' : '收起來'; h.innerHTML = helps(x); }; };
const compDone = (x, a) => {
  const ps = [];
  x.x.forEach((s, i) => { if (s.p || !ps.length) ps.push([]); ps[ps.length - 1].push([s, i]); });
  const n = a?.t ? sentences(a.t).length : 0;
  return `${a?.t ? `${whole(a.t)}${check(a.t, [...WANT.comp, 120], [[n >= 7 && n <= 14, `寫了 ${n} 句`, n < 7 ? `寫了 ${n} 句，題目要 8 到 12 句` : `寫了 ${n} 句，比 8 到 12 句多，挑重點就好`]])}<p class="note">兩件事都寫到了嗎？${x.pts.map((p, i) => `${i + 1}. ${zhHtml(p)}`).join('　')}</p>` : ''}
    <h3 class="sec3">範文</h3><div class="paper"><h4 lang="en">${x.form === 'email' ? 'Subject: ' : ''}${jp(x.title)}</h4>${lit(x.tz, true)}${ps.map(l => `<p class="fo" lang="en">${l.map(([s, i]) => `<span data-l="1-${i}">${s.n ? `<sup>${s.n}</sup>` : ''}${tx(s, { tap: true })}</span>`).join(' ')}</p>${lit(l.map(([s]) => s.zh).join(''), true)}`).join('')}<button class="lk snd" data-rd>${ico('play')}念給我聽</button></div><p class="note">小小的 1、2 是那一句在寫哪一件事。</p>
    <h3 class="sec3">搬去別篇也能用的句型</h3><div class="hps">${x.use.map(([e, z]) => `<p><span><b lang="en">${esc(e)}</b>${esc(z)}</span></p>`).join('')}</div>${a?.t ? picker(x, a.lv) : ''}`;
};
async function compose(box, x, last) {
  const g = await choose(scr(box, '先看題目', `<div class="exb">${topic(x)}<p class="note tipl"><span>${zhHtml(x.tip)}</span></p></div>`, `<div class="stack"><button class="cta" data-a="go">開始寫</button>${lk('skip', '跳過這題')}</div>`, 'exam'));
  if (g !== 'go') return g === null ? null : 0;
  for (let a = null, text = ''; ;) {
    const d = scr(box, '寫大約 120 個字', `<div class="exb">${sheetOf(x, text)}</div>`, '<div class="stack"><button class="cta" data-a="ok" disabled>寫好了，看看哪裡要改</button></div>', 'exam'), m = $('.exb', d), e = $('textarea', d), b = $('[data-a=ok]', d);
    const sync = () => { count(m, x, e.value); b.disabled = nw(e.value) < 5; fit(e); };
    e.oninput = sync;
    helpOf(m, x);
    sync();
    if (await choose(d) === null) return null;
    text = e.value;
    a = { t: text.trim(), ...(a?.lv !== undefined ? { lv: a.lv } : {}) };
    const r = await finish(box, x, a, last, '再改一改');
    if (r !== 'again') return r;
  }
}
// 寫完停在這裡：跟範例比、自己打級分
async function finish(box, x, a, last, again) {
  const d = scr(box, again ? '看看哪裡要改' : '整段看一次', `<div class="exb" data-no="${NO()}" data-done="1">${done(x, a)}</div>`, `<div class="${again ? 'two' : 'stack'}">${again ? `<button class="sub" data-a="again">${again}</button>` : ''}<button class="cta" data-a="next">${last ? '看這一輪的結果' : '下一題'}</button></div>`, 'exam');
  wire(d, x, a);
  const r = await choose(d);
  if (r === null) return null;
  stop();
  return r === 'again' ? r : [a];
}

// ---------- 給 exam.js 用的 ----------
const done = (x, a) => x.k === 'trans' ? transDone(x, a) : compDone(x, a);
const body = (x, A, fin, n = 0) => fin ? done(x, A?.[0]) : `${n ? `<i class="no">${n}</i>` : ''}${sheetOf(x, A?.[0]?.t || '')}`;
function wire(d, x, a, after) {
  const rd = $('[data-rd]', d), all = $('[data-all]', d);
  if (rd) rd.onclick = () => sound(rd.closest('.paper'), x, st().set.rate, x.rd);
  if (all) all.onclick = async () => {                                     // 一句一句接著放
    const p = all.closest('.paper'), es = $$('[data-l]', p), my = (all.dataset.run = String(Date.now()));
    for (let i = 0; i < x.x.length && p.isConnected && all.dataset.run === my; i++) if (!await speak({ a: [x.x[i].au] }, { v: 0, box: es[i] })) break;
  };
  $$('[data-lv]', d).forEach(e => { e.onclick = () => { if (!a) return; a.lv = +e.dataset.lv; $$('[data-lv]', e.parentElement).forEach(y => y.setAttribute('aria-pressed', y === e)); save(); after?.(); }; });
}
function fill(d, x, A, keep) {
  const m = $('.exb', d), e = $('textarea', m), sync = () => { count(m, x, e.value); fit(e); };
  e.oninput = () => { if (nw(e.value)) A[0] = { ...A[0], t: e.value }; else A.length = 0; sync(); keep(); };
  helpOf(m, x);
  sync();
}
const kind = { body, fill, wire: (d, x) => wire(d, x), has: (x, a) => !!a?.t, keep: A => A, ok: (x, a) => a?.lv >= 4 };
export const COMPOSE = {
  trans: { ...kind, one: translate, tell: x => ({ ans: x.x.map(s => s.t) }), name: x => x.title, sounds: x => x.x.map(s => s.au), sum: () => '翻完了一段' },
  comp: { ...kind, one: compose, tell: x => ({ ans: x.x.map(s => s.t).join(' ') }), name: x => x.title, sounds: x => [x.rd.a], sum: () => '寫完了一篇' },
};
// 成績：官方的算法，翻譯級分 × 20 × 40%、作文級分 × 20 × 60%
const two = (M, r) => ['trans', 'comp'].map(k => { const m = M.find(y => y.k.k === k), id = m.ids[0], a = r.a[id]?.[0]; return { m, id, x: X().items[id], a, lv: a?.t ? a.lv : 0 }; });
export const composeMarks = {
  html(M, r, late) {
    return `<div class="res"><h1 class="tot"></h1><p class="tos"></p></div>
      ${two(M, r).map(({ m, id, x, a }) => `<h2 class="sec">${esc(m.k.name)}</h2><div class="exb es" data-w="${id}" data-no="${NO()}" data-done="1">${x.k === 'trans' ? para(x) : topic(x)}${done(x, a)}${a?.t ? '' : '<p class="note">這一題沒有寫，算 0 級分。</p>'}</div>`).join('')}
      <p class="secp">${late ? '超過時間才寫完，真的考試要再快一點。' : ''}總分照官網的算法：翻譯的級分 × 8，加上作文的級分 × 12，80 分通過。級分是你自己打的，跟真的老師改的會有一點差。</p>`;
  },
  wire(root, M, r) {
    const show = () => { const [t, c] = two(M, r), n = t.lv === undefined || c.lv === undefined ? null : t.lv * 8 + c.lv * 12; $('.tot', root).textContent = n === null ? '寫完了' : `大約 ${n} 分`; $('.tos', root).textContent = n === null ? '往下滑，幫自己寫的兩題各打一個級分，總分就算得出來。' : n >= 80 ? '80 分通過，照這樣有機會過。' : `80 分通過，還差 ${80 - n} 分。`; };
    two(M, r).forEach(({ id, x, a }) => wire($(`.es[data-w="${id}"]`, root), x, a, show));
    show();
  },
  was: (M, r) => two(M, r).map(y => y.lv ?? null),
};
