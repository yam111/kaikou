// 考日檢：這個考試考什麼 → 十四種題目一種一種練 → 真的題數、真的時間考一次。
// 題目由 tools/exam.py 打包（data/ja_x.json，選項的順序在那邊就打亂好了）。一題 x：
//   一句話的   { k, t, zh, g, o, a, why, au }　t 裡的 {…} 是劃線的詞、（　） 是空格。排句子是 { pre, o, post, seq, star }
//   一篇文章的 { k, x: [一句…], tb: 一張表, q: [{ t, zh, o, oz, a, why }…] }
//   聽力的     { k, sit, ask, say, o, oz, a, why, mix: { a: 聲音, tl: 第幾秒是哪一句 } }
// 做過的記在 my().ex：q 每一題（n 做過幾次、r 上次對不對、at 什麼時候），m 模擬考（a 選了什麼、left 每一段剩幾秒、end 交卷了沒）。
import { $, $$, C, ico, pic, head, esc, wait, choose, speak, stop, url, sheet, closeSheet, exams } from './ui.js';
import { st, my, save } from './store.js';
import { view, go, back } from './nav.js';
import { rubyHtml, bare, zh as zhHtml } from './text.js';
import { play, preload } from './voice.js';
import { scr, setTag, setFoot, next, expect } from './lesson.js';
import { ill } from './ill.js';
import { fetching } from './path.js';

const X = () => C().x, K = k => X().kinds.find(y => y.k === k), subs = x => x.q || [x], NO = 'x5';
export const rec = () => { const e = (my().ex ||= {}); e.q ||= {}; e.m ||= {}; return e; };
const spoken = k => k === 'hatsuwa' || k === 'sokuji', plain = t => bare('ja', t).replace(/[{}]/g, '');
const rate = () => st().set.rate, load = root => fetching(root, exams, '正在下載考題');
const X0 = right => `<div class="hd"><button class="ic" data-back aria-label="離開">${ico('x')}</button>${right || '<span class="sp"></span><span class="ic"></span>'}</div>`;
const lk = (a, t) => `<button class="lk" data-a="${a}">${t}</button>`;

// ---------- 一題怎麼畫 ----------
const jp = t => t.split(' ').filter(Boolean).map(rubyHtml).join(' ');      // 考卷的寫法：詞和詞中間空一格
// 一句話。hide：劃線的詞先不標假名；fill：空格放進去的字；tap：每個字點得開；key：第幾塊要亮起來
export function tx(s, { hide = false, fill = [], tap = false, key = -1 } = {}) {
  let z = 0;
  return s.t.split(' ').filter(Boolean).map((w, i) => {
    const g = /[\p{L}\p{N}]|（/u.test(w) ? s.g?.[z++] : undefined, put = m => fill[m[1].trim() ? '１２３４'.indexOf(m[1].trim()) : 0];
    const h = w.split(/(\{[^}]*\}|（[１-４　]*）)/).map(p => {
      if (p[0] === '{') return `<u>${hide ? esc(plain(p)) : rubyHtml(p.slice(1, -1))}</u>`;
      const m = /^（([１-４　]*)）$/.exec(p), f = m && put(m);
      return m ? `<span class="bl${f ? ' on' : ''}">${f ? jp(f) : m[1].trim() ? '１２３４'.indexOf(m[1].trim()) + 1 : ''}</span>` : rubyHtml(p);
    }).join('');
    const word = w.replace(/[{}]/g, '').replace(/（([１-４　]*)）/g, (a, b) => (put([a, b]) || '').replace(/ /g, ''));
    return `${i && /^[A-DＡ-Ｄ]「/.test(w) ? '<br>' : ''}<span class="${tap && g !== undefined ? `w${z - 1 === key ? ' key' : ''}" data-w="${esc(word)}" data-z="${g}` : 'wd'}">${h}</span>`;
  }).join(' ');
}
const lit = (zh, on) => `<p class="lit"${on ? '' : ' hidden'}>${zhHtml(zh)}</p>`;
// 一段文章：換段落的那一句寫著 p
function paper(x, o, done) {
  const ps = [], no = done && /第\s*\d/.test(x.q.map(q => q.why.join()).join());
  x.x.forEach((s, i) => { if (s.p || !ps.length) ps.push([]); ps[ps.length - 1].push([s, no ? `<sup>${i + 1}</sup>` : '', i]); });
  return `<div class="paper">${x.title ? `<h4 lang="ja">${jp(x.title)}</h4>${done ? lit(x.tz, true) : ''}` : ''}${ps.map(p => `<p class="fo" lang="ja">${p.map(([s, n, i]) => `<span data-l="1-${i}">${n}${tx(s, o)}</span>`).join(' ')}</p>${lit(p.map(([s]) => s.zh).join(''), false)}`).join('')}</div>`;
}
const table = (tb, o, done) => `<div class="paper tb"><h4 lang="ja">${jp(tb.title)}</h4>${done ? lit(tb.tz, true) : ''}<div class="tw1"><table><tr>${tb.head.map((h, i) => `<th lang="ja">${jp(h)}${done ? `<small>${esc(tb.hz[i])}</small>` : ''}</th>`).join('')}</tr>${tb.rows.map(r => `<tr>${r.map(c => `<td lang="ja">${jp(String(c))}</td>`).join('')}</tr>`).join('')}</table></div>${tb.note.map(s => `<p class="fo nt" lang="ja">${tx(s, o)}</p>${lit(s.zh, false)}`).join('')}</div>`;
// 四個選項。對完答案：正確的亮起來，每一個都寫為什麼
function opts(x, q, j, a, done) {
  const mute = spoken(x.k) && !done, long = done || q.o.some(o => plain(o).length > 8 || o.split(' ').some(w => plain(w).length > 5)), one = q.why.length === 1;
  return `<div class="opts ex${mute ? ' num' : long ? '' : ' two'}">${q.o.map((o, i) => {
    const right = i === q.a, why = done && (one ? right ? q.why[0] : '' : q.why[i]);
    return `<button data-o="${j}-${i}" class="${done ? right ? 'yes' : i === a ? 'nope' : 'off' : i === a ? 'sel' : ''}"${done ? ' disabled' : ''}><i>${i + 1}</i>${mute ? '' : `<span><b lang="ja">${jp(o)}</b>${done && q.oz ? `<em>${esc(q.oz[i])}</em>` : ''}${why ? `<em class="why">${esc(why)}</em>` : ''}</span>`}</button>`;
  }).join('')}</div>`;
}
// 一小題（文章後面的）：問題＋選項
const quiz = (x, q, j, a, done, n) => `<div class="qq" data-qq="${j}">${q.t ? `<p class="fo exq sm" lang="ja">${n ? `<i class="no">${n + j}</i>` : ''}${tx(q, { tap: done })}</p>${done ? lit(q.zh, true) : ''}` : `<p class="fo exq sm gap" lang="ja"><i class="no">${n ? n + j : j + 1}</i>${tx(x.x.find(s => s.t.includes(`（${'１２３４'[j]}）`)), { fill: x.q.map((y, i) => done || i < j && x.at?.[i] !== undefined ? y.o[done ? y.a : x.at[i]] : '') })}</p>`}${opts(x, q, j, a, done)}</div>`;
// 排句子：四格，點一塊放進去，再點一次拿出來。a：每一格放了第幾塊
function slots(x, a = [], done) {
  const s = done ? x.seq : a, cell = i => { const v = s[i]; return `<button class="ns${i + 1 === x.star ? ' st' : ''}${v === undefined || v === null ? '' : ' on'}" data-s="${i}"${done ? ' disabled' : ''}><b lang="ja">${v === undefined || v === null ? '' : jp(x.o[v])}</b>${i + 1 === x.star ? '<i>★</i>' : ''}</button>`; };
  return `<div class="nara"><p class="fo exq" lang="ja">${x.pre ? jp(x.pre) : ''} <span class="nss">${[0, 1, 2].map(cell).join('')}${/^[。？！]$/.test(x.post) ? `<span class="nse">${cell(3)}${x.post}</span></span>` : `${cell(3)}</span> ${x.post ? jp(x.post) : ''}`}</p></div>
    ${done ? `<p class="fo exq all" lang="ja">${tx({ t: x.t, g: x.g }, { tap: true })}</p>${lit(x.zh, true)}<div class="opts ex"><button class="${a[x.star - 1] === x.a ? 'yes' : 'nope'}" disabled><i>★</i><span><b lang="ja">${jp(x.o[a[x.star - 1]] || '')}</b><em>${a[x.star - 1] === x.a ? a.join() === x.seq.join() ? '★ 這一格對了，順序也全對' : '★ 這一格對了，不過整句的順序是上面那樣' : `★ 這一格要放「${esc(plain(x.o[x.a]))}」`}</em><em class="why">${esc(x.why[0])}</em></span></button></div>`
    : `<div class="pcs">${x.o.map((o, i) => `<button data-p="${i}" class="${a.includes(i) ? 'gone' : ''}"><i>${i + 1}</i><b lang="ja">${jp(o)}</b></button>`).join('')}</div>`}`;
}
const who = v => `<i class="mf ${v}">${v === 'f' ? '女' : '男'}</i>`;
// 聽力的稿子：對完答案才看得到
const script = x => `<div class="paper scp">${[x.sit, x.ask].filter(Boolean).map((s, j) => `<p class="fo" lang="ja" data-l="0-${j}">${tx(s, { tap: true })}</p>${lit(s.zh, true)}`).join('')}${[x.say].flat().filter(Boolean).map((s, j) => `<p class="fo" lang="ja" data-l="1-${j}">${who(s.v)}${tx(s, { tap: true })}</p>${lit(s.zh, true)}`).join('')}</div>`;
// 整題：A 是他選的（一小題一個），done 對完答案了，n 是考卷上的題號
function body(x, A, done, n = 0) {
  const k = x.k, fill = done ? subs(x).map(q => q.o[q.a]) : A.map((a, j) => subs(x)[j].o[a]), o = { tap: done, fill, hide: k === 'yomi' && !done };
  if (k === 'narabe') return slots(x, A[0], done);
  if (x.mix) return `<div class="ear">${k === 'hatsuwa' ? `<div class="arw" style="--x:${x.pa?.[0] ?? 50}%;--y:${x.pa?.[1] ?? 20}%;--m:${Math.max(0, 34 - 2 * (x.pa?.[1] ?? 20))}px">${ill(x.pic, 'pl')}${x.pa ? '<svg viewBox="0 0 24 30" aria-hidden="true"><path d="M8 2h8v13h6L12 28 2 15h6z"/></svg>' : ''}</div>` : ''}<button class="wave" data-re aria-label="${done ? '再聽一次' : '放聲音'}">${ico('play')}</button><p class="note exs"></p></div>${opts(x, x, 0, A[0], done)}${done ? `<h3 class="sec3">剛剛講的話</h3>${script(x)}` : ''}`;
  if (x.q) return `${paper(x, o, done)}${x.tb ? table(x.tb, o, done) : ''}${done ? `<div class="rz">${x.rd ? `<button class="lk snd" data-rd>${ico('play')}<b>念給我聽</b></button>` : ''}<button class="lk" data-zh>看整篇中文</button></div>` : ''}${x.q.map((q, j) => quiz(x, q, j, A[j], done, n)).join('')}`;
  return `<p class="fo exq${k === 'onaji' ? ' ul' : ''}" lang="ja">${tx(x, o)}</p>${done ? lit(x.zh, true) : ''}${opts(x, x, 0, A[0], done)}`;
}
const ok1 = (x, q, a) => x.k === 'narabe' ? a?.[x.star - 1] === x.a : a === q.a;
export const hits = (x, A) => subs(x).filter((q, j) => ok1(x, q, A?.[j])).length;
const answered = (x, A) => subs(x).every((q, j) => x.k === 'narabe' ? A?.[0]?.filter(v => v !== null && v !== undefined).length === 4 : A?.[j] !== undefined);
const tell = x => { expect(x.k === 'narabe' ? { seq: x.seq } : { a: subs(x).map(q => q.a) }); };      // 自動測試用

// 放聲音：念到選項第幾個，那顆就亮；稿子念到哪一句，那句就亮。m：聽力的整題，或是把文章整篇念出來
async function sound(d, x, r = rate(), m = x.mix) {
  const tl = m.tl || [], s = $('.exs', d), w = $('.wave', d), word = { 0: x.ask ? '先聽問題' : '先聽情況', 1: x.say ? '現在在講話' : '', 2: '問題再講一次', 3: '選哪一個講法' };
  let at = '';
  w?.classList.add('on');
  const ok = await play(url(m.a), { rate: r, len: tl.length ? tl[tl.length - 1][1] + 1 : 0, onTime: t => {
    const p = tl.find(y => t >= y[0] - .1 && t < y[1] + .15), id = p ? `${p[2]}-${p[3]}` : '';
    if (!id || id === at || !d.isConnected) return;
    at = id;
    if (s) s.textContent = word[p[2]] || '';
    $$('[data-l]', d).forEach(e => e.classList.toggle('on', e.dataset.l === (p[2] === 2 ? '0-1' : id)));
    $$('.opts.ex button', d).forEach((e, i) => e.classList.toggle('say', p[2] === 3 && i === p[3]));
  } });
  if (!d.isConnected) return ok;
  w?.classList.remove('on');
  $$('.on[data-l],.opts .say', d).forEach(e => e.classList.remove('on', 'say'));
  if (s && ok) s.textContent = '';
  return ok;
}
// 排句子：點一塊、點一格
function arrange(m, x, A, after) {
  const a = (A[0] ||= [null, null, null, null]);
  const draw = () => { $('.nara', m).parentElement.replaceChildren(...new DOMParser().parseFromString(slots(x, a), 'text/html').body.childNodes); };
  m.addEventListener('click', e => {
    const p = e.target.closest('[data-p]'), s = e.target.closest('[data-s]');
    if (!p && !s || m.dataset.done) return;
    if (s) { if (a[+s.dataset.s] === null) return; a[+s.dataset.s] = null; } else { const i = +p.dataset.p, had = a.indexOf(i), at = had < 0 ? a.indexOf(null) : had; if (at < 0) return; a[at] = had < 0 ? i : null; }
    draw();
    after();
  });
}

// ---------- 一種一種練 ----------
const lost = k => Object.entries(rec().m).flatMap(([no, r]) => r.end?.length === 3 && r.end.every(Boolean) && X().mock[no] ? X().mock[no][k].filter(id => hits(X().items[id], r.a[id]) < subs(X().items[id]).length) : []);      // 模擬考錯的，練的時候也會再出現
const pool = k => [...new Set([...X().drill[k], ...lost(k)])];
// 挑一輪：上次錯的先來（最多一半），再來沒做過的，都做過了就挑最久沒碰的
function round(k) {
  const q = rec().q, n = K(k).r, all = pool(k), old = i => q[i]?.at || 0, bad = all.filter(i => q[i] && !q[i].r).sort((a, b) => old(a) - old(b)), h = Math.ceil(n / 2);
  return [...bad.slice(0, h), ...all.filter(i => !q[i]), ...bad.slice(h), ...all.filter(i => q[i]?.r).sort((a, b) => old(a) - old(b))].slice(0, n);
}
export const did = k => { const q = rec().q, all = pool(k); return [all.filter(i => q[i]).length, all.filter(i => q[i]?.r).length, all.length]; };
const note = (id, x, A) => { const q = rec().q, o = (q[id] ||= { n: 0 }); o.n++; o.r = hits(x, A) === subs(x).length ? 1 : 0; o.at = Date.now(); save(); };

view('jdrill', (root, { k }) => {
  if (!X()) return load(root);
  const kd = K(k), S = X().secs[kd.sec];
  root.classList.add('full', 'ls');
  (async () => {
    const ex = X().items[kd.ex], [n, good, all] = did(k), wait1 = round(k);
    root.innerHTML = X0() + `<div class="scr in excov"><div class="tag">${esc(S.name)}</div><div class="mid"><h1 class="big">${esc(kd.name)}</h1><p class="say">${zhHtml(kd.sub)}</p><ol class="exhow">${kd.how.map(h => `<li>${zhHtml(h)}</li>`).join('')}</ol>${n ? `<p class="note">做過 ${n}／${all} 題，現在會的 ${good} 題。上次錯的會先出來。</p>` : ''}</div>
      <div class="foot"><div class="stack"><button class="cta" data-a="go">${n ? '再練' : '練'} ${wait1.reduce((a, i) => a + subs(X().items[i]).length, 0)} 題</button>${ex ? lk('ex', '先看一題怎麼答') : ''}</div></div></div>`;
    pre(wait1[0]);
    for (;;) {
      const a = await choose(root);
      if (a === null) return;
      if (a !== 'ex') break;
      sheet(`<h2>像這一題</h2><div class="exs1" data-no="${NO}">${body(ex, [k === 'narabe' ? ex.seq : ex.a], true)}</div><button class="cta" data-close>知道了</button>`, stop);
      wire($('#sheet .exs1'), ex);
    }
    run(wait1);
  })();
  async function run(ids) {
    let right = 0, total = 0;
    const miss = [];
    for (let i = 0; i < ids.length; i++) {
      root.innerHTML = X0(`<div class="bar"><i style="width:${100 * i / ids.length}%"></i></div><span class="ic"></span>`) + '<div class="box"></div>';
      pre(ids[i + 1]);
      const x = X().items[ids[i]], A = await one($('.box', root), x, i + 1 === ids.length);
      if (A === null) return;
      if (!A) continue;                                                    // 跳過的不算
      const h = hits(x, A), m = subs(x).length;
      right += h;
      total += m;
      if (h < m) miss.push(ids[i]);
    }
    const [n, good, all] = did(k), later = X().kinds[X().kinds.indexOf(kd) + 1];
    root.innerHTML = X0() + `<div class="scr in"><div class="res"><div class="kou on"></div><h1>${total ? right === total ? `${total} 題全對` : `${total} 題，對了 ${right} 題` : '這一輪都跳過了'}</h1><p>「${esc(kd.name)}」做過 ${n}／${all} 題，現在會的 ${good} 題。${miss.length ? '錯的下次會先出來。' : ''}</p></div>
      ${miss.length ? `<h2 class="sec">這次錯的</h2><div class="path exl">${miss.map(id => `<button data-look="${id}"><span><b lang="ja">${sum(X().items[id])}</b></span>${ico('next')}</button>`).join('')}</div>` : ''}
      <div class="foot stick"><div class="stack"><button class="cta" data-a="more">再練一輪</button>${later ? `<button class="sub" data-a="next">下一種：${esc(later.name)}</button>` : ''}${lk('up', '先到這裡')}</div></div></div>`;
    root.onclick = e => { const b = e.target.closest('[data-look]'); if (b) go('look', { ids: miss, i: miss.indexOf(b.dataset.look) }); };
    const a = await choose(root);
    if (a === 'more') go('jdrill', { k }, { replace: true }); else if (a === 'next') go('jdrill', { k: later.k }, { replace: true }); else if (a) back();
  }
});
const pre = id => { const x = id && X().items[id]; if (x) preload([x.mix?.a, x.au].filter(Boolean).map(url)); };
// 一題的樣子，列在清單裡
const sum = x => jp((x.k === 'narabe' ? x.t : x.x ? x.title || x.x[0].t : x.ask?.t || x.say?.t || x.sit?.t || x.t).replace(/[{}]/g, '').replace(/（　）/g, '＿＿'));

// 練一題：選了馬上說對不對、為什麼。回傳他選的；跳過是 0；離開是 null
async function one(box, x, last) {
  const A = [], S = subs(x), kd = K(x.k), zh = !x.mix && !x.q;
  const d = scr(box, `${esc(kd.name)}`, `<div class="exb" data-no="${NO}">${body(x, A, false)}</div>`, '', 'exam'), m = $('.exb', d);
  const foot = () => setFoot(d, `<div class="stack">${x.k === 'narabe' ? `<button class="cta" data-a="ok"${answered(x, A) ? '' : ' disabled'}>對答案</button>` : ''}<div class="two">${x.mix ? lk('slow', '放慢聽') : zh ? lk('zh', '看中文') : '<span></span>'}${lk('skip', '跳過這題')}</div></div>`);
  tell(x);
  foot();
  if (x.mix) { $('.wave', d).onclick = () => sound(d, x); wait(450).then(() => { if (d.isConnected && !m.dataset.done) sound(d, x); }); }
  const picked = new Promise(res => {
    if (x.k === 'narabe') return arrange(m, x, A, foot);
    m.addEventListener('click', e => {
      const b = e.target.closest('[data-o]');
      if (!b || b.disabled) return;
      const [j, i] = b.dataset.o.split('-').map(Number);
      if (A[j] !== undefined) return;
      A[j] = i;
      if (S.length === 1) return res('ok');
      const q = $(`[data-qq="${j}"]`, m);                                  // 一篇好幾題：選了哪一題，就先說哪一題對不對
      q.outerHTML = quiz(x, S[j], j, i, true, 0);
      if (x.k === 'tanbun') $$('.paper .bl', m)[j].outerHTML = `<span class="bl on">${jp(S[j].o[S[j].a])}</span>`;
      if (answered(x, A)) res('ok');
    });
  });
  for (;;) {
    const a = await Promise.race([choose(d), picked]);
    if (a === null) return null;
    if (a === 'skip') { stop(); return 0; }
    if (a === 'slow') { sound(d, x, .75 * rate()); continue; }
    if (a === 'zh') { $('.exq', m).insertAdjacentHTML('afterend', lit(x.zh, true)); $('[data-a=zh]', d).style.visibility = 'hidden'; continue; }
    break;
  }
  stop();
  const h = hits(x, A), mid = $('.mid', d), y = mid.scrollTop;
  note(x.id, x, A);
  m.dataset.done = 1;
  m.innerHTML = body(x, A, true);
  mid.scrollTop = x.q ? y : 0;                                             // 文章後面的題目：停在剛剛選的地方
  setTag(d, h === S.length ? S.length > 1 ? `${h} 題都對` : '答對了' : S.length > 1 ? `${S.length} 題，對了 ${h} 題` : '不是這個', h === S.length ? 'g' : '');
  setFoot(d, `<div class="stack"><button class="cta" data-a="next">${last ? '看這一輪的結果' : '下一題'}</button></div>`);
  wire(d, x);
  if (!x.mix && x.au) read(d, x);
  return await choose(d) === null ? null : A;
}
const read = (d, x) => speak({ a: [x.au] }, { v: 0, box: $('.exb', d) });
// 對完答案以後：再聽一次、看中文
function wire(d, x) {
  if (x.mix) $('.wave', d).onclick = () => sound(d, x);
  else if (x.au) { $('.exq', d).insertAdjacentHTML('beforebegin', `<button class="lk snd" data-au>${ico('play')}念給我聽</button>`); $('[data-au]', d).onclick = () => read(d, x); }
  const rd = $('[data-rd]', d), z = $('[data-zh]', d);
  if (rd) rd.onclick = async () => {                                       // 再按一下就停
    const say = t => { $('b', rd).textContent = t; }, on = $('b', rd).textContent === '停';
    if (on) return stop();
    say('停');
    await sound(d, x, rate(), x.rd);
    if (rd.isConnected) say('再念一次');
  };
  if (z) z.onclick = () => { const on = z.textContent === '看整篇中文'; $$('.paper .lit', d).forEach(e => { e.hidden = !on; }); z.textContent = on ? '收起中文' : '看整篇中文'; };
}

// 看一題的答案和說明：這一輪錯的、模擬考的每一題
view('look', (root, { ids, i, no }) => {
  if (!X()) return load(root);
  root.classList.add('full', 'ls');
  (async () => {
    for (let n = i; ;) {
      const x = X().items[ids[n]], A = no === undefined ? [] : rec().m[no]?.a[ids[n]] || [];
      root.innerHTML = X0(`<div class="bar"><i style="width:${100 * (n + 1) / ids.length}%"></i></div><span class="ic"></span>`) + '<div class="box"></div>';
      const d = scr($('.box', root), `${esc(K(x.k).name)}`, `<div class="exb" data-no="${NO}" data-done="1">${body(x, x.k === 'narabe' && !A[0] ? [x.seq] : A, true)}</div>`, `<div class="stack"><button class="cta" data-a="next">${n + 1 < ids.length ? '下一題' : '看完了'}</button>${n ? lk('prev', '上一題') : ''}</div>`, 'exam');
      wire(d, x);
      const a = await choose(d);
      if (a === null) return;
      stop();
      if (a === 'next' && n + 1 === ids.length) return back();
      n += a === 'next' ? 1 : -1;
    }
  })();
});

// ---------- 模擬考 ----------
const clock = s => `${s < 0 ? '超過 ' : ''}${Math.floor(Math.abs(s) / 60)}:${String(Math.abs(s) % 60).padStart(2, '0')}`;
const pages = (no, sec) => { let n = 1; return X().kinds.filter(k => k.sec === sec).flatMap(k => X().mock[no][k.k]).map(id => { const x = X().items[id], p = { id, x, n }; n += subs(x).length; return p; }); };
const fresh = () => ({ a: {}, left: X().secs.map(s => s.min * 60), end: [], at: [0, 0, 0], ears: {} });
const paperOf = no => (rec().m[no] ||= fresh());
const over = r => r?.end?.length === 3 && r.end.every(Boolean);

view('mock', (root, { no }) => {
  if (!X()) return load(root);
  const R = paperOf(no);
  let tick = 0;
  root.classList.add('full', 'ls');
  (async () => {
    if (over(R)) return go('marks', { no }, { replace: true });
    for (let sec = X().secs.findIndex((s, i) => !R.end[i]), hot = false; sec < 3 && sec >= 0; sec++, hot = true) {
      const P = pages(no, sec), S = X().secs[sec], some = P.some(p => R.a[p.id]), qn = P.reduce((a, p) => a + subs(p.x).length, 0);
      root.innerHTML = X0() + `<div class="scr in excov"><div class="tag">第 ${+no + 1} 回模擬考　${sec + 1}／3</div><div class="mid"><h1 class="big">${esc(S.name)}</h1><p class="say">${qn} 題，${S.min} 分鐘</p><ul class="exhow">${[sec === 2 ? '一題先放一次，放完再選，選好按「下一題」。' : '不會的先跳過，最後再回來。沒寫的那幾題，交卷前會告訴你。', '寫的時候不會說對不對，三段都交卷才看成績。', some ? '' : '中間可以離開，下次從同一題接著寫，時間也停在那裡。'].filter(Boolean).map(h => `<li>${zhHtml(h)}</li>`).join('')}</ul></div>
        <div class="foot"><div class="stack"><button class="cta" data-a="go">${some ? `接著寫（剩 ${clock(R.left[sec])}）` : '開始'}</button>${hot ? lk('rest', '先休息，下次接著考') : ''}</div></div></div>`;
      if (sec === 2) P.slice(0, 2).forEach(p => pre(p.id));
      const a = await choose(root);
      if (a === null) return;
      if (a === 'rest') return back();
      if (await write(P, sec, S) === null) return;
      R.end[sec] = Date.now();
      save();
    }
    go('marks', { no }, { replace: true });
  })();
  return () => clearInterval(tick);

  async function write(P, sec, S) {
    let i = Math.min(R.at[sec] || 0, P.length - 1), warned = R.left[sec] <= 0;
    const done = p => answered(p.x, R.a[p.id]), left = () => P.filter(p => !done(p)).length;
    root.innerHTML = X0(`<button class="tm" data-sheet aria-label="看哪幾題還沒寫"><b></b><small></small></button><span class="ic"></span>`) + '<div class="box"></div>';
    const box = $('.box', root), show = () => { const t = $('.tm b', root), s = $('.tm small', root); if (t) { t.textContent = clock(R.left[sec]); t.classList.toggle('hot', R.left[sec] < 120); s.textContent = `第 ${P[i].n} 題`; } };
    clearInterval(tick);
    tick = setInterval(() => {                                             // 只有開著這一頁的時候才算時間
      if (!root.isConnected) return clearInterval(tick);
      if (document.hidden) return;
      R.left[sec]--;
      if (R.left[sec] % 5 === 0) save();
      show();
      if (R.left[sec] <= 0 && !warned) { warned = true; sheet(`<h2>時間到了</h2><p class="note">真的考試到這裡就要停筆。想先看現在的成績就交卷，想把剩下的寫完也可以，成績會照你寫完的算。</p><div class="stack"><button class="cta" data-close>繼續寫完</button></div>`); }
    }, 1000);
    let turn = null;                                                       // 從「還沒寫的」那張表跳過去
    const jump = () => new Promise(r => { turn = r; });
    const list = () => {
      sheet(`<h2>${esc(S.name)}　剩 ${clock(R.left[sec])}</h2><p class="note">${left() ? `還有 ${left()} 題沒寫，點一下就過去。` : '全部都寫了。'}</p><div class="exgrid">${P.map((p, j) => `<button data-j="${j}" class="${done(p) ? 'ok' : ''}${j === i ? ' now' : ''}">${p.n}${subs(p.x).length > 1 ? `～${p.n + subs(p.x).length - 1}` : ''}</button>`).join('')}</div><button class="cta" data-j="end">交卷</button>`);
      $('#sheet').onclick = e => { const b = e.target.closest('[data-j]'); if (!b) return; $('#sheet').onclick = null; closeSheet(); turn?.(b.dataset.j === 'end' ? 'end' : +b.dataset.j); };
    };
    root.querySelector('.hd').onclick = e => { if (e.target.closest('[data-sheet]')) list(); };
    for (;;) {
      const p = P[i], x = p.x, A = (R.a[p.id] ||= []), lastOne = i + 1 === P.length;
      R.at[sec] = i;
      save();
      show();
      const d = scr(box, esc(K(x.k).name), `<div class="exb" data-no="${NO}">${body(x, A, false, p.n)}</div>`, `<div class="stack"><button class="cta" data-a="next">${lastOne ? '寫完了' : '下一題'}</button>${i ? lk('prev', '上一題') : ''}</div>`, 'exam'), m = $('.exb', d);
      tell(x);
      pre(P[i + 1]?.id);
      if (x.k === 'narabe') arrange(m, x, A, save);
      else m.addEventListener('click', e => {
        const b = e.target.closest('[data-o]');
        if (!b) return;
        const [j, v] = b.dataset.o.split('-').map(Number);
        A[j] = v;
        $$('button', b.parentElement).forEach(y => y.classList.toggle('sel', y === b));
        if (x.k === 'tanbun') { const s = $$('.paper .bl', m)[j]; s.className = 'bl on'; s.innerHTML = jp(x.q[j].o[v]); }
        save();
      });
      if (x.mix) {
        const w = $('.wave', d), s = $('.exs', d), once = async () => { (R.ears ||= {})[p.id] = 1; save(); w.hidden = true; await sound(d, x, 1); if (d.isConnected) { s.innerHTML = '放完了，選一個。<button class="lk in" data-again>還是想再聽一次</button>'; $('[data-again]', s).onclick = once; } };
        w.onclick = once;
        if (R.ears?.[p.id]) { w.hidden = true; s.innerHTML = '這一題放過了。<button class="lk in" data-again>還是想再聽一次</button>'; $('[data-again]', s).onclick = once; } else wait(500).then(() => { if (d.isConnected && !w.hidden) once(); });
      }
      const a = await Promise.race([choose(d), jump()]);
      if (a === null) return null;
      stop();
      if (a === 'prev') i--;
      else if (typeof a === 'number') i = a;
      else if (a === 'next' && !lastOne) i++;
      else {
        if (left() && a === 'next') { list(); const b = await jump1(d); if (b === null) return null; if (typeof b === 'number') { i = b; continue; } }
        clearInterval(tick);
        return true;
      }
    }
    // 最後一題按了「寫完了」，還有沒寫的：跳出那張表，等他選
    function jump1(d) { return new Promise(r => { turn = r; const t = setInterval(() => { if (!d.isConnected) { clearInterval(t); r(null); } else if (!$('#sheet').classList.contains('on')) { clearInterval(t); setTimeout(() => r(i), 60); } }, 200); }); }
  }
});

// 成績：兩邊各對幾題、哪幾種要補、每一題
const PASS = .6;                                                          // 我們抓的目標，不是官方的
export const marks = no => { const r = rec().m[no]; return X().kinds.map(k => { const ids = X().mock[no][k.k]; return { k, ids, ok: ids.reduce((a, id) => a + hits(X().items[id], r.a[id]), 0), n: ids.reduce((a, id) => a + subs(X().items[id]).length, 0) }; }); };
view('marks', (root, { no }) => {
  if (!X()) return load(root);
  const r = rec().m[no];
  if (!over(r)) return go('mock', { no }, { replace: true });
  const M = marks(no), add = f => M.filter(f).reduce((a, m) => [a[0] + m.ok, a[1] + m.n], [0, 0]), A = add(m => m.k.sec < 2), B = add(m => m.k.sec === 2), good = x => x[0] / x[1] >= PASS;
  const weak = M.filter(m => m.ok / m.n < .7).sort((a, b) => a.ok / a.n - b.ok / b.n).slice(0, 3), ids = M.flatMap(m => m.ids), late = r.left.some(s => s < 0);
  const row = (t, x) => `<div class="exm"><span><b>${t}</b><small>${x[1]} 題對 ${x[0]} 題</small></span><i><i class="${good(x) ? 'ok' : ''}" style="width:${100 * x[0] / x[1]}%"></i></i><em>${Math.round(100 * x[0] / x[1])}%</em></div>`;
  root.innerHTML = head(`第 ${+no + 1} 回模擬考`) + `<div class="res"><h1>${A[1] + B[1]} 題，對了 ${A[0] + B[0]} 題</h1><p>${good(A) && good(B) ? '兩邊都有六成以上，照這樣去考，有機會過。' : `${[good(A) ? '' : '文字、文法和閱讀', good(B) ? '' : '聽力'].filter(Boolean).join('和')}還不到六成，先補下面這幾種。`}${late ? '有一段超過時間才寫完，真的考試要再快一點。' : ''}</p></div>
    ${row('文字、文法和閱讀', A)}${row('聽力', B)}
    <p class="secp">真的分數會另外換算，對幾題算過，主辦單位沒有公布。及格要總分 80（滿分 180），而且文字、文法和閱讀至少 38（滿分 120），聽力至少 19（滿分 60）。六成是我們抓的目標。</p>
    ${weak.length ? `<h2 class="sec">先補這幾種</h2><div class="path">${weak.map(m => `<button data-k="${m.k.k}"><span><b>${esc(m.k.name)}</b><small>${m.n} 題對 ${m.ok} 題</small></span>${ico('next')}</button>`).join('')}</div>` : ''}
    <h2 class="sec">每一題</h2>${M.map(m => `<h3 class="sec3">${esc(m.k.name)}<i>${m.ok}／${m.n}</i></h3><div class="exgrid">${m.ids.map(id => { const x = X().items[id], h = hits(x, r.a[id]), n = subs(x).length; return `<button data-id="${id}" class="${h === n ? 'ok' : 'bad'}">${ico(h === n ? 'ok' : 'x')}${n > 1 ? `${h}／${n}` : ''}</button>`; }).join('')}</div>`).join('')}
    <div class="stack" style="margin-top:26px"><button class="sub" data-again>清掉，重考這一回</button></div>`;
  root.onclick = e => {
    const b = e.target.closest('button');
    if (!b) return;
    if (b.dataset.k) go('jdrill', { k: b.dataset.k });
    else if (b.dataset.id) go('look', { ids, i: ids.indexOf(b.dataset.id), no });
    else if (b.hasAttribute('data-again')) { rec().m[no] = { ...fresh(), was: [...(r.was || []), [Date.now(), A, B]] }; save(); go('mock', { no }, { replace: true }); }
  };
});

// ---------- 這個考試的首頁 ----------
view('jlpt', root => {
  if (!X()) return load(root);
  const x = X(), kn = k => { const [n, g, all] = did(k.k); return n ? `做過 ${n}／${all} 題，會 ${g} 題` : esc(k.sub); }, nx = x.kinds.find(k => !did(k.k)[0]);
  const mk = no => { const r = rec().m[no]; if (over(r)) { const M = marks(no), s = M.reduce((a, m) => a + m.ok, 0), n = M.reduce((a, m) => a + m.n, 0); return [`${n} 題對了 ${s} 題`, 'ok']; } return r && Object.keys(r.a).length ? [`考到第 ${r.end.filter(Boolean).length + 1} 段，接著考`, 'now'] : ['67 題，90 分鐘。可以分三次考', '']; };
  root.innerHTML = head('考日檢 N5') + `<section class="bk ex"><h1>日檢 N5</h1><p>${zhHtml('五級裡最基本的一級，看得懂、聽得懂簡單的日文就能考。全部用選的，不考開口講。')}</p><ul>${x.secs.map((s, i) => `<li><b>${s.min} 分</b>${esc(s.name)}<small>${x.kinds.filter(k => k.sec === i).reduce((a, k) => a + k.n, 0)} 題</small></li>`).join('')}</ul>
      <button class="cta" data-k="${(nx || x.kinds[0]).k}">${nx === x.kinds[0] ? '從第一種題目開始' : nx ? `接著練：${esc(nx.name)}` : '再練一輪'}</button></section>
    <h2 class="sec">先會這兩樣</h2>
    <button class="row1" data-kana>${pic('translate')}<span><b>看得懂假名</b><small>${kanaSum()}</small></span>${ico('next')}</button>
    <button class="row1" data-words>${pic('book-open-text')}<span><b>會考的字</b><small>${wordRow()}</small></span>${ico('next')}</button>
    ${x.secs.map((s, i) => `<h2 class="sec">${esc(s.name)}<i>${s.min} 分鐘</i></h2><div class="path">${x.kinds.filter(k => k.sec === i).map((k, j) => { const [n, g, all] = did(k.k); return `<button data-k="${k.k}" class="${n && g >= Math.min(all, k.n * 2) ? 'ok' : k === nx ? 'now' : ''}"><i>${n && g >= Math.min(all, k.n * 2) ? ico('ok') : j + 1}</i><span><b>${esc(k.name)}</b><small>${kn(k)}</small></span></button>`; }).join('')}</div>`).join('')}
    <h2 class="sec">模擬考<i>${x.mock.length} 回</i></h2><p class="secp">題數、時間都照真的考試。</p>
    <div class="path">${x.mock.map((m, i) => { const [t, c] = mk(i); return `<button data-m="${i}" class="${c}"><i>${c === 'ok' ? ico('ok') : i + 1}</i><span><b>第 ${i + 1} 回</b><small>${t}</small></span></button>`; }).join('')}</div>
    <p class="src">題數和時間照<a href="https://jlpt.jp/e/topics/202009091599642827.html" target="_blank" rel="noopener">官網 2020 年 12 月起的公告</a>，真的考試每次可能差一兩題。題目是自己出的，不是考古題。</p>`;
  root.onclick = e => { const b = e.target.closest('button'); if (!b) return; if (b.dataset.k) go('jdrill', { k: b.dataset.k }); else if (b.dataset.m) go('mock', { no: +b.dataset.m }); else if (b.hasAttribute('data-kana')) go('kanas'); else if (b.hasAttribute('data-words')) go('words'); };
});
let kanaSum = () => '', wordRow = () => '';
export const setKana = f => { kanaSum = f; }, setWordRow = f => { wordRow = f; };
