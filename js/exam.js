// 考試：這個考試考什麼 → 一種一種題目練 → 真的題數、真的時間考一次。日檢（tools/exam.py）和英檢（tools/gept.py）同一套，一級一包（data/ja_n5.json、data/en_g1.json）。
// 選項的順序打包的時候就打亂好了。寫作在 exwrite.js（中級的在 excompose.js），開口講的在 exsay.js，這裡是用選的。一題 x：
//   一句話的   { k, t, zh, g, o, a, why, au }　t 裡的 {…} 是劃線的詞、（　） 是空格。考一個詞怎麼用的，t 是那個詞、u 是用對的那一句。排句子是 { pre, o, post, seq, star }
//   一篇文章的 { k, x: [一句…], tb: 一張表, q: [{ t, zh, o, oz, a, why }…] }；有好幾篇的放在 ps: [{ x, title, tb }…]
//   聽力的     { k, sit, ask, say, o, oz, a, why, mix: { a: 聲音, tl: 第幾秒是哪一句 } }；選圖的 pics 是三張圖
// 做過的記在 my().ex：q 每一題（n 做過幾次、r 上次對不對、at 什麼時候），m 模擬考（a 選了什麼、left 每一段剩幾秒、end 交卷了沒）。
import { $, $$, C, ico, pic, head, esc, wait, choose, speak, stop, url, sheet, closeSheet, exams, modeBtn, showMode } from './ui.js';
import { st, my, save } from './store.js';
import { view, go, back } from './nav.js';
import { rubyHtml, bare, zh as zhHtml } from './text.js';
import { play, preload } from './voice.js';
import { scr, setTag, setFoot, next, expect } from './lesson.js';
import { ill } from './ill.js';
import { fetching } from './path.js';
import { exCard } from './excard.js';
import { WRITE, writeMarks } from './exwrite.js';
import { COMPOSE, composeMarks } from './excompose.js';
import { SAY, sayMock, sayMarks } from './exsay.js';

// ---------- 每一級不一樣的地方 ----------
// parts：模擬考分幾份考（真的考試不是同一天考的就分開）；key：記錄用的名字；goal：我們抓的目標，不是官方的
const PLAN = {
  n5: {
    row: '考日檢 N5', name: '日檢 N5', intro: '五級裡最基本的一級，看得懂、聽得懂簡單的日文就能考。全部用選的，不考開口講。', kana: true,
    parts: [{ secs: [0, 1, 2] }], key: no => `${no}`, goal: .6, rows: [['文字、文法和閱讀', [0, 1]], ['聽力', [2]]],
    pass: '真的分數會另外換算，對幾題算過，主辦單位沒有公布。及格要總分 80（滿分 180），而且文字、文法和閱讀至少 38（滿分 120），聽力至少 19（滿分 60）。六成是我們抓的目標。',
    src: '題數和時間照<a href="https://jlpt.jp/e/topics/202009091599642827.html" target="_blank" rel="noopener">官網 2020 年 12 月起的公告</a>，真的考試每次可能差一兩題。題目是自己出的，不是考古題。',
  },
  n4: {
    row: '考日檢 N4', name: '日檢 N4', intro: '比 N5 高一級。平常生活的短文看得懂，對方慢慢講聽得懂，就能考。全部用選的，不考開口講。',
    parts: [{ secs: [0, 1, 2] }], key: (no, p) => `n4-${no}-${p}`, goal: .6, rows: [['文字、文法和閱讀', [0, 1]], ['聽力', [2]]],
    pass: '真的分數會另外換算，對幾題算過，主辦單位沒有公布。及格要總分 90（滿分 180），而且文字、文法和閱讀至少 38（滿分 120），聽力至少 19（滿分 60）。六成是我們抓的目標。',
    src: '題數和時間照<a href="https://jlpt.jp/e/topics/202009091599642827.html" target="_blank" rel="noopener">官網 2020 年 12 月起的公告</a>，真的考試每次可能差一兩題。題目是自己出的，不是考古題。',
  },
  n3: {
    row: '考日檢 N3', name: '日檢 N3', intro: '練接近平常速度的日常對話，讀懂通知、說明和長一點的文章。比 N4 多了讀長文、聽整段話抓主旨。日檢沒有口說題。',
    parts: [{ secs: [0, 1, 2] }], key: (no, p) => 'n3-' + no + '-' + p, goal: .6,
    rows: [['文字、單字和文法', [0], ['bunpo', 'narabe', 'tanbun']], ['閱讀', [], ['yomu1', 'yomu2', 'yomu3', 'joho']], ['聽力', [2]]],
    pass: '正式考試總分要到 95（滿分 180），文字單字和文法、閱讀、聽力各要到 19（各滿分 60）。分數會另外換算。這裡列出答對題數，六成是練習目標。',
    src: '題型和時間參考<a href="https://www.jlpt.jp/guideline/pdf/n3.pdf" target="_blank" rel="noopener">日檢官方出題說明</a>。每回練 101 題，正式考試題數可能略有不同。題目都是另外寫的。',
  },
  g1: {
    row: '考英檢 初級', name: '全民英檢 初級', intro: '全民英檢最基本的一級，聽得懂、看得懂、會用簡單的日常英文就能考。先考聽力和閱讀，過了才能考寫作和口說。',
    parts: [{ name: '聽力和閱讀', secs: [0, 1] }, { name: '寫作', secs: [2] }, { name: '口說', secs: [3] }], key: (no, p) => `g1-${no}-${p}`, goal: .7, rows: [['聽力', [0]], ['閱讀', [1]]],
    pass: '真的分數會另外換算，對幾題算過，主辦單位沒有公布。通過要兩項加起來 160 分（各 120 分滿分），而且每一項至少 72 分。七成是我們抓的目標。',
    src: '題數、時間、給分的方式照<a href="https://www.gept.org.tw/Exam_Intro/t01_introduction.asp" target="_blank" rel="noopener">全民英檢官網</a>。題目是自己出的，不是考古題。',
  },
  g2: {
    row: '考英檢 中級', name: '全民英檢 中級', intro: '比初級高一級。平常生活和上班會用到的英文，聽得懂、看得懂，也講得出自己的看法。先考聽力和閱讀，過了才能考寫作和口說。',
    parts: [{ name: '聽力和閱讀', secs: [0, 1] }, { name: '寫作', secs: [2] }, { name: '口說', secs: [3] }], key: (no, p) => `g2-${no}-${p}`, goal: .7, rows: [['聽力', [0]], ['閱讀', [1]]],
    pass: '真的分數會另外換算，對幾題算過，主辦單位沒有公布。通過要兩項加起來 160 分（各 120 分滿分），而且每一項至少 72 分。七成是我們抓的目標。',
    src: '題數、時間、給分的方式照<a href="https://www.gept.org.tw/Exam_Intro/t02_introduction.asp" target="_blank" rel="noopener">全民英檢官網</a>。題目是自己出的，不是考古題。',
  },
};
let LV = '';
export const X = () => C().xs?.[LV], plan = () => PLAN[LV], lvOf = () => LV;
export const use = lv => { LV = lv || C().exams?.[0]?.id || ''; return X(); };      // 每一頁一開始先說是哪一級，還沒下載就是空的
export const load = root => fetching(root, () => exams(LV), '正在下載考題');
export const rowOf = id => PLAN[id].row;
const lg = () => ` lang="${st().lang}"`, ja = () => st().lang === 'ja';

export const K = k => X().kinds.find(y => y.k === k), subs = x => x.q || [x], NO = () => `x${LV}`;
export const rec = () => { const e = (my().ex ||= {}); e.q ||= {}; e.m ||= {}; return e; };
const HAND = { ...WRITE, ...COMPOSE, ...SAY }, MUTE = new Set(['gaiyo', 'hatsuwa', 'sokuji', 'pic']);      // HAND：不是用選的那幾種；MUTE：選項只念出來，考卷上沒有寫
const gaps = x => !!x.q && !x.q[0].t;                                       // 文章裡挖空格的（短文填空）
const plain = t => bare(st().lang, t).replace(/[{}]/g, ''), rate = () => st().set.rate;
const X0 = (right, mode) => `<div class="hd"><button class="ic" data-back aria-label="離開">${ico('x')}</button>${right || '<span class="sp"></span>'}${mode ? modeBtn() : '<span class="ic"></span>'}</div>`;
const lk = (a, t) => `<button class="lk" data-a="${a}">${t}</button>`;

// ---------- 一題怎麼畫 ----------
// 考卷的寫法：詞和詞中間空一格。N4 起簡單的漢字不標假名（題型的 kj）、閱讀的詞中間不空格（ns）；對完答案再照平常標、照平常空，才看得出一個一個詞
let hid = '', sep = ' ';
const ODD = new Set(['上手', '下手', '大人', '昨日', '明日', '今朝', '田舎']);      // 念法特別的，考卷上也會標
const rb = w => ja() ? rubyHtml(hid ? w.replace(/([一-鿿々]+)\[[^\]]+\]/g, (m, k) => !ODD.has(k) && [...k].every(c => hid.includes(c)) ? k : m) : w) : esc(w);
export const jp = t => t.split(' ').filter(Boolean).map(w => w.split(/(\{[^}]*\})/).map(p => p[0] === '{' ? `<u>${rb(p.slice(1, -1))}</u>` : rb(p)).join('')).join(sep);
const asPaper = (x, done, f) => { const k = K(x.k); hid = done ? '' : k?.kj || ''; sep = !done && k?.ns ? '<wbr>' : ' '; try { return f(); } finally { hid = ''; sep = ' '; } };
// 一句話。hide：劃線的詞先不標假名；fill：空格放進去的字；tap：每個字點得開；key：第幾塊要亮起來
export function tx(s, { hide = false, fill = [], tap = false, key = -1 } = {}) {
  let z = 0;
  return s.t.split(' ').filter(Boolean).map((w, i) => {
    const g = /[\p{L}\p{N}]|（/u.test(w) ? s.g?.[z++] : undefined, put = m => fill[m[1].trim() ? '１２３４５'.indexOf(m[1].trim()) : 0];
    const h = w.split(/(\{[^}]*\}|（[１-５　]*）)/).map(p => {
      if (p[0] === '{') return `<u>${hide ? esc(plain(p)) : jp(p.slice(1, -1))}</u>`;
      const m = /^（([１-５　]*)）$/.exec(p), f = m && put(m);
      return m ? `<span class="bl${f ? ' on' : ''}">${f ? jp(f) : m[1].trim() ? '１２３４５'.indexOf(m[1].trim()) + 1 : ''}</span>` : jp(p);
    }).join('');
    const word = w.replace(/[{}]/g, '').replace(/（([１-５　]*)）/g, (a, b) => (put([a, b]) || '').replace(/ /g, ja() ? '' : ' '));
    return `${i && /^[A-DＡ-Ｄ]「/.test(w) ? '<br>' : ''}<span class="${tap && g !== undefined ? `w${z - 1 === key ? ' key' : ''}" data-w="${esc(word)}" data-z="${g}` : 'wd'}">${h}</span>`;
  }).join(sep);
}
export const lit = (zh, on) => `<p class="lit"${on ? '' : ' hidden'}>${zhHtml(zh)}</p>`;
// 一段文章：換段落的那一句寫著 p
function paper(x, o, done, from = 0) {
  const ps = [], no = done && /第\s*\d/.test((x.q || []).map(q => q.why.join()).join());
  x.x.forEach((s, i) => { if (s.p || !ps.length) ps.push([]); ps[ps.length - 1].push([s, no ? `<sup>${i + 1}</sup>` : '', i]); });
  return `<div class="paper">${done && x.fz ? `<small class="fz">${esc(x.fz)}</small>` : ''}${x.title ? `<h4${lg()}>${jp(x.title)}</h4>${done ? lit(x.tz, true) : ''}` : ''}${ps.map(p => `<p class="fo"${lg()}>${p.map(([s, n, i]) => `<span data-l="1-${i + from}">${n}${tx(s, o)}</span>`).join(sep)}</p>${lit(p.map(([s]) => s.zh).join(''), false)}`).join('')}${x.tb && !x.q ? grid(x.tb, done) : ''}</div>`;
}
// 格子裡可以換行的地方：8:00〜／12:00、火曜日・／金曜日、大人／（13歳以上）。欄位多的字小一點（css 的 .c5），小手機也不會撐出去
const cell = c => jp(String(c)).replace(/[〜~・](?=[^<>]*(<|$))/g, '$&<wbr>').replace(/（(?=[^<>]*(<|$))/g, '<wbr>（');
export const grid = (tb, done) => `<div class="tw1 c${tb.head.length}"><table><tr>${tb.head.map((h, i) => `<th${lg()}>${cell(h)}${done ? `<small>${esc(tb.hz[i])}</small>` : ''}</th>`).join('')}</tr>${tb.rows.map(r => `<tr>${r.map(c => `<td${lg()}>${cell(c)}</td>`).join('')}</tr>`).join('')}</table></div>`;
const table = (tb, o, done) => `<div class="paper tb"><h4${lg()}>${jp(tb.title)}</h4>${done ? lit(tb.tz, true) : ''}${grid(tb, done)}${tb.note.map(s => `<p class="fo nt"${lg()}>${tx(s, o)}</p>${lit(s.zh, false)}`).join('')}</div>`;
// 三個、四個選項。對完答案：正確的亮起來，每一個都寫為什麼。選圖的（pics）三張排一排，對完答案一張一列
const mark = i => ja() ? i + 1 : 'ABCD'[i];
function opts(x, q, j, a, done) {
  const mute = MUTE.has(x.k) && !done, P = x.pics, list = P || q.o, one = q.why.length === 1, long = done || !P && list.some(o => ja() ? plain(o).length > 8 || o.split(' ').some(w => plain(w).length > 5) : o.length > 15);
  return `<div class="opts ex${mute ? ' num' : P ? done ? ' pcz' : ' pcs3' : long ? '' : ' two'}">${list.map((o, i) => {
    const right = i === q.a, why = done && (one ? right ? q.why[0] : '' : q.why[i]);
    return `<button data-o="${j}-${i}" class="${done ? right ? 'yes' : i === a ? 'nope' : 'off' : i === a ? 'sel' : ''}"${done ? ' disabled' : ''}><i>${mark(i)}</i>${P ? ill(o, 'op') : ''}${mute || P && !done ? '' : `<span>${P ? `<b>${esc(q.oz[i])}</b>` : `<b${lg()}>${jp(o)}</b>${done && q.oz ? `<em>${esc(q.oz[i])}</em>` : ''}`}${why ? `<em class="why">${esc(why)}</em>` : ''}</span>`}</button>`;
  }).join('')}</div>`;
}
// 一小題（文章後面的）：問題＋選項
const quiz = (x, q, j, a, done, n) => `<div class="qq" data-qq="${j}">${q.t ? `<p class="fo exq sm"${lg()}>${n ? `<i class="no">${n + j}</i>` : ''}${tx(q, { tap: done })}</p>${done ? lit(q.zh, true) : ''}` : `<p class="fo exq sm gap"${lg()}><i class="no">${n ? n + j : j + 1}</i>${tx(x.x.find(s => s.t.includes(`（${'１２３４５'[j]}）`)), { fill: x.q.map((y, i) => done || i < j && x.at?.[i] !== undefined ? y.o[done ? y.a : x.at[i]] : '') })}</p>`}${opts(x, q, j, a, done)}</div>`;
// 排句子：四格，點一塊放進去，再點一次拿出來。a：每一格放了第幾塊
function slots(x, a = [], done) {
  const s = done ? x.seq : a, cell = i => { const v = s[i]; return `<button class="ns${i + 1 === x.star ? ' st' : ''}${v === undefined || v === null ? '' : ' on'}" data-s="${i}"${done ? ' disabled' : ''}><b lang="ja">${v === undefined || v === null ? '' : jp(x.o[v])}</b>${i + 1 === x.star ? '<i>★</i>' : ''}</button>`; };
  return `<div class="nara"><p class="fo exq" lang="ja">${x.pre ? jp(x.pre) : ''} <span class="nss">${[0, 1, 2].map(cell).join('')}${/^[。？！]$/.test(x.post) ? `<span class="nse">${cell(3)}${x.post}</span></span>` : `${cell(3)}</span> ${x.post ? jp(x.post) : ''}`}</p></div>
    ${done ? `<p class="fo exq all" lang="ja">${tx({ t: x.t, g: x.g }, { tap: true })}</p>${lit(x.zh, true)}<div class="opts ex"><button class="${a[x.star - 1] === x.a ? 'yes' : 'nope'}" disabled><i>★</i><span><b lang="ja">${jp(x.o[a[x.star - 1]] || '')}</b><em>${a[x.star - 1] === x.a ? a.join() === x.seq.join() ? '★ 這一格對了，順序也全對' : '★ 這一格對了，不過整句的順序是上面那樣' : `★ 這一格要放「${esc(plain(x.o[x.a]))}」`}</em><em class="why">${esc(x.why[0])}</em></span></button></div>`
    : `<div class="pcs">${x.o.map((o, i) => `<button data-p="${i}" class="${a.includes(i) ? 'gone' : ''}"><i>${i + 1}</i><b lang="ja">${jp(o)}</b></button>`).join('')}</div>`}`;
}
const who = v => `<i class="mf ${v}">${v === 'f' ? '女' : '男'}</i>`;
// 聽力的稿子：對完答案才看得到
const script = x => {
  const top = (s, j) => s ? `<p class="fo"${lg()} data-l="0-${j}">${tx(s, { tap: true })}</p>${lit(s.zh, true)}` : '', last = x.k === 'gaiyo' || x.k === 'conv' || x.k === 'mono';      // 對話、一段話：放完才問
  return `<div class="paper scp">${top(x.sit, 0)}${last ? '' : top(x.ask, 1)}${[x.say].flat().filter(Boolean).map((s, j) => `<p class="fo"${lg()} data-l="1-${j}">${s.v ? who(s.v) : ''}${tx(s, { tap: true })}</p>${lit(s.zh, true)}`).join('')}${last ? top(x.ask, 1) : ''}</div>`;
};
// 整題：A 是他選的（一小題一個），done 對完答案了，n 是考卷上的題號
const body = (x, A, done, n = 0) => asPaper(x, done, () => bodyOf(x, A, done, n));
function bodyOf(x, A, done, n) {
  if (HAND[x.k]) return HAND[x.k].body(x, A, done, n);
  const k = x.k, fill = done ? subs(x).map(q => q.o[q.a]) : A.map((a, j) => subs(x)[j].o[a]), o = { tap: done, fill, hide: k === 'yomi' && !done };
  if (k === 'narabe') return slots(x, A[0], done);
  if (x.mix) return `<div class="ear">${k === 'hatsuwa' ? `<div class="arw" style="--x:${x.pa?.[0] ?? 50}%;--y:${x.pa?.[1] ?? 20}%;--m:${Math.max(0, 34 - 2 * (x.pa?.[1] ?? 20))}px">${ill(x.pic, 'pl')}${x.pa ? '<svg viewBox="0 0 24 30" aria-hidden="true"><path d="M8 2h8v13h6L12 28 2 15h6z"/></svg>' : ''}</div>` : x.card ? exCard(x.card, done) : x.pic ? ill(x.pic, 'pl') : ''}<button class="wave" data-re aria-label="${done ? '再聽一次' : '放聲音'}">${ico('play')}</button><p class="note exs"></p></div>${opts(x, x, 0, A[0], done)}${done ? `<h3 class="sec3">剛剛講的話</h3>${script(x)}` : ''}`;
  if (x.q) return `${x.ps ? x.ps.map((p, i) => paper(p, o, done, x.ps.slice(0, i).reduce((a, y) => a + y.x.length, 0))).join('') : paper(x, o, done)}${x.tb ? table(x.tb, o, done) : ''}${done ? `<div class="rz">${x.rd ? `<button class="lk snd" data-rd>${ico('play')}<b>念給我聽</b></button>` : ''}<button class="lk" data-zh>看整篇中文</button></div>` : ''}${x.q.map((q, j) => quiz(x, q, j, A[j], done, n)).join('')}`;
  return `<p class="fo exq${k === 'onaji' ? ' ul' : ''}"${lg()}>${tx(x, o)}</p>${done ? lit(x.zh, true) : ''}${done && x.u ? `<p class="fo exq sm"${lg()}>${tx(x.u, { tap: true })}</p>${lit(x.u.zh, true)}` : ''}${opts(x, x, 0, A[0], done)}`;
}
const ok1 = (x, q, a) => HAND[x.k] ? HAND[x.k].ok(x, a) : x.k === 'narabe' ? a?.[x.star - 1] === x.a : a === q.a;
export const hits = (x, A) => subs(x).filter((q, j) => ok1(x, q, A?.[j])).length;
const answered = (x, A) => subs(x).every((q, j) => HAND[x.k] ? HAND[x.k].has(x, A?.[0]) : x.k === 'narabe' ? A?.[0]?.filter(v => v !== null && v !== undefined).length === 4 : A?.[j] !== undefined);
const tell = x => { expect(HAND[x.k] ? HAND[x.k].tell(x) : x.k === 'narabe' ? { seq: x.seq } : { a: subs(x).map(q => q.a) }); };      // 自動測試用

// 放聲音：念到選項第幾個，那顆就亮；稿子念到哪一句，那句就亮。m：聽力的整題，或是把文章整篇念出來
export async function sound(d, x, r = rate(), m = x.mix) {
  const tl = m.tl || [], s = $('.exs', d), w = $('.wave', d), word = x.k === 'gaiyo' ? { 0: '先聽情況', 1: '現在在講話', 2: '現在問問題', 3: '聽四個選項' } : ja() ? { 0: x.ask ? '先聽問題' : '先聽情況', 1: x.say ? '現在在講話' : '', 2: '問題再講一次', 3: '選哪一個講法' } : { 0: '先聽問題', 1: x.k === 'qa' ? '聽這一句' : x.say ? '現在在講話' : '', 2: '現在問問題', 3: '哪一句跟圖一樣' };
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
  const draw = () => { $('.nara', m).parentElement.replaceChildren(...new DOMParser().parseFromString(asPaper(x, false, () => slots(x, a)), 'text/html').body.childNodes); };
  m.addEventListener('click', e => {
    const p = e.target.closest('[data-p]'), s = e.target.closest('[data-s]');
    if (!p && !s || m.dataset.done) return;
    if (s) { if (a[+s.dataset.s] === null) return; a[+s.dataset.s] = null; } else { const i = +p.dataset.p, had = a.indexOf(i), at = had < 0 ? a.indexOf(null) : had; if (at < 0) return; a[at] = had < 0 ? i : null; }
    draw();
    after();
  });
}

// ---------- 一種一種練 ----------
const partOf = k => plan().parts.findIndex(p => p.secs.includes(K(k).sec));
const lost = k => X().mock.flatMap((m, no) => { const p = partOf(k), r = rec().m[plan().key(no, p)]; return over(r, p) ? m[k].filter(id => hits(X().items[id], r.a[id]) < subs(X().items[id]).length) : []; });      // 模擬考錯的，練的時候也會再出現
const pool = k => [...new Set([...X().drill[k], ...lost(k)])];
// 挑一輪：上次錯的先來（最多一半），再來沒做過的，都做過了就挑最久沒碰的
function round(k) {
  const q = rec().q, n = K(k).r, all = pool(k), old = i => q[i]?.at || 0, bad = all.filter(i => q[i] && !q[i].r).sort((a, b) => old(a) - old(b)), h = Math.ceil(n / 2);
  return [...bad.slice(0, h), ...all.filter(i => !q[i]), ...bad.slice(h), ...all.filter(i => q[i]?.r).sort((a, b) => old(a) - old(b))].slice(0, n);
}
export const did = k => { const q = rec().q, all = pool(k); return [all.filter(i => q[i]).length, all.filter(i => q[i]?.r).length, all.length]; };
const note = (id, x, A) => { const q = rec().q, o = (q[id] ||= { n: 0 }); if (HAND[x.k]?.keep) o.a = HAND[x.k].keep(A); o.n++; o.r = hits(x, A) === subs(x).length ? 1 : 0; o.at = Date.now(); save(); };

view('jdrill', (root, { k, lv }) => {
  if (!use(lv)) return load(root);
  const kd = K(k), S = X().secs[kd.sec], H = HAND[k], talk = !!SAY[k];      // talk：要開口講的，右上角可以換成不出聲
  root.classList.add('full', 'ls');
  (async () => {
    const ex = X().items[kd.ex], [n, good, all] = did(k), wait1 = round(k);
    root.innerHTML = X0('', talk) + `<div class="scr in excov"><div class="tag">${esc(S.name)}</div><div class="mid"><h1 class="big">${esc(kd.name)}</h1><p class="say">${zhHtml(kd.sub)}</p><ol class="exhow">${kd.how.map(h => `<li>${zhHtml(h)}</li>`).join('')}</ol>${n ? `<p class="note">做過 ${n}／${all} 題，現在會的 ${good} 題。上次${H ? '還不熟' : '錯'}的會先出來。</p>` : ''}</div>
      <div class="foot"><div class="stack"><button class="cta" data-a="go">${n ? '再練' : '練'} ${wait1.reduce((a, i) => a + subs(X().items[i]).length, 0)} ${kd.unit || '題'}</button>${ex ? lk('ex', '先看一題怎麼答') : ''}</div></div></div>`;
    pre(wait1[0]);
    for (;;) {
      const a = await choose(root);
      if (a === null) return;
      if (a !== 'ex') break;
      sheet(`<h2>像這一題</h2><div class="exs1" data-no="${NO()}">${body(ex, H ? [] : [k === 'narabe' ? ex.seq : ex.a], true)}</div><button class="cta" data-close>知道了</button>`, stop);
      wire($('#sheet .exs1'), ex);
    }
    run(wait1);
  })();
  async function run(ids) {
    let right = 0, total = 0;
    const miss = [];
    for (let i = 0; i < ids.length; i++) {
      root.innerHTML = X0(`<div class="bar"><i style="width:${100 * i / ids.length}%"></i></div>`, talk) + '<div class="box"></div>';
      showMode();
      pre(ids[i + 1]);
      const x = X().items[ids[i]];
      if (H) tell(x);
      const A = await (H ? H.one : one)($('.box', root), x, i + 1 === ids.length);
      if (A && H) note(x.id, x, A);
      if (A === null) return;
      if (!A) continue;                                                    // 跳過的不算
      const h = hits(x, A), m = subs(x).length;
      right += h;
      total += m;
      if (h < m) miss.push(ids[i]);
    }
    const [n, good, all] = did(k), later = X().kinds[X().kinds.indexOf(kd) + 1];
    const u = kd.unit || '題', big = !total ? '這一輪都跳過了' : H?.sum ? H.sum(total, right) : right === total ? `${total} 題全對` : `${total} 題，對了 ${right} 題`;
    root.innerHTML = X0() + `<div class="scr in"><div class="res"><div class="kou on"></div><h1>${big}</h1><p>「${esc(kd.name)}」做過 ${n}／${all} ${u}，現在會的 ${good} ${u}。${miss.length ? `${H ? '還不熟' : '錯'}的下次會先出來。` : ''}</p></div>
      ${miss.length ? `<h2 class="sec">${H ? '這幾個再看一眼' : '這次錯的'}</h2><div class="path exl">${miss.map(id => `<button data-look="${id}"><span><b${lg()}>${sum(X().items[id])}</b></span>${ico('next')}</button>`).join('')}</div>` : ''}
      <div class="foot stick"><div class="stack"><button class="cta" data-a="more">再練一輪</button>${later ? `<button class="sub" data-a="next">下一種：${esc(later.name)}</button>` : ''}${lk('up', '先到這裡')}</div></div></div>`;
    root.onclick = e => { const b = e.target.closest('[data-look]'); if (b) go('look', { ids: miss, i: miss.indexOf(b.dataset.look), lv: LV }); };
    const a = await choose(root);
    if (a === 'more') go('jdrill', { k, lv: LV }, { replace: true }); else if (a === 'next') go('jdrill', { k: later.k, lv: LV }, { replace: true }); else if (a) back();
  }
});
const pre = id => { const x = id && X().items[id]; if (x) preload([x.mix?.a, x.au, ...HAND[x.k]?.sounds?.(x) || []].filter(Boolean).map(url)); };
// 一題的樣子，列在清單裡
const sum = x => jp((HAND[x.k]?.name?.(x) || (x.k === 'narabe' ? x.t : x.ps ? x.ps[0].title || x.ps[0].x[0].t : x.x ? x.title || x.x[0].t : x.ask?.t || x.say?.t || x.sit?.t || x.t)).replace(/[{}]/g, '').replace(/（　）/g, '＿＿'));

// 練一題：選了馬上說對不對、為什麼。回傳他選的；跳過是 0；離開是 null
async function one(box, x, last) {
  const A = [], S = subs(x), kd = K(x.k), zh = !x.mix && !x.q;
  const d = scr(box, `${esc(kd.name)}`, `<div class="exb" data-no="${NO()}">${body(x, A, false)}</div>`, '', 'exam'), m = $('.exb', d);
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
      if (gaps(x)) $$('.paper .bl', m)[j].outerHTML = `<span class="bl on">${jp(S[j].o[S[j].a])}</span>`;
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
  if (HAND[x.k]) return HAND[x.k].wire?.(d, x);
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
view('look', (root, { ids, i, no, part = 0, lv }) => {
  if (!use(lv)) return load(root);
  root.classList.add('full', 'ls');
  (async () => {
    for (let n = i; ;) {
      const x = X().items[ids[n]], A = no === undefined ? rec().q[ids[n]]?.a || [] : rec().m[plan().key(no, part)]?.a[ids[n]] || [];
      root.innerHTML = X0(`<div class="bar"><i style="width:${100 * (n + 1) / ids.length}%"></i></div>`) + '<div class="box"></div>';
      const d = scr($('.box', root), `${esc(K(x.k).name)}`, `<div class="exb" data-no="${NO()}" data-done="1">${body(x, x.k === 'narabe' && !A[0] ? [x.seq] : A, true)}</div>`, `<div class="stack"><button class="cta" data-a="next">${n + 1 < ids.length ? '下一題' : '看完了'}</button>${n ? lk('prev', '上一題') : ''}</div>`, 'exam');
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
// 一回分幾份（plan().parts），一份裡一段一段考。記錄裡的 left、end、at 照這一份的第幾段排
const clock = s => `${s < 0 ? '超過 ' : ''}${Math.floor(Math.abs(s) / 60)}:${String(Math.abs(s) % 60).padStart(2, '0')}`;
const secsOf = part => plan().parts[part].secs, many = l => l.reduce((a, id) => a + subs(X().items[id]).length, 0);
const pages = (no, sec) => { let n = 1; return X().kinds.filter(k => k.sec === sec).flatMap(k => X().mock[no][k.k]).map(id => { const x = X().items[id], p = { id, x, n }; n += subs(x).length; return p; }); };
const fresh = part => ({ a: {}, left: secsOf(part).map(s => X().secs[s].min * 60), end: [], at: secsOf(part).map(() => 0), ears: {} });
const paperOf = (no, part) => (rec().m[plan().key(no, part)] ||= fresh(part));
const ended = (r, n) => r?.end?.length === n && r.end.every(Boolean), over = (r, part = 0) => ended(r, secsOf(part).length);
const title = (no, part) => `第 ${+no + 1} 回模擬考${plan().parts[part].name ? `　${plan().parts[part].name}` : ''}`;

view('mock', (root, { no, part = 0, lv }) => {
  if (!use(lv)) return load(root);
  const R = paperOf(no, part), SS = secsOf(part), all = '一兩三'[SS.length - 1];
  let tick = 0;
  root.classList.add('full', 'ls');
  (async () => {
    if (over(R, part)) return go('marks', { no, part, lv: LV }, { replace: true });
    for (let i = SS.findIndex((s, j) => !R.end[j]), hot = false; i < SS.length && i >= 0; i++, hot = true) {
      const P = pages(no, SS[i]), S = X().secs[SS[i]], some = P.some(p => R.a[p.id]), qn = P.reduce((a, p) => a + subs(p.x).length, 0);
      const tips = [...S.tips || [S.ear ? '一題先放一次，放完再選，選好按「下一題」。' : '不會的先跳過，最後再回來。沒寫的那幾題，交卷前會告訴你。'], S.say ? '考的時候不會說準不準，考完才看成績。' : `寫的時候不會說對不對，${SS.length > 1 ? `${all}段都` : ''}交卷才看成績。`, some ? '' : S.say ? '中間可以離開，下次從還沒錄的那一題接著考。' : '中間可以離開，下次從同一題接著寫，時間也停在那裡。'];
      root.innerHTML = X0('', S.say) + `<div class="scr in excov"><div class="tag">${title(no, part)}${SS.length > 1 ? `　${i + 1}／${SS.length}` : ''}</div><div class="mid"><h1 class="big">${esc(S.name)}</h1><p class="say">${qn} 題，${S.about || ''}${S.min} 分鐘</p><ul class="exhow">${tips.filter(Boolean).map(h => `<li>${zhHtml(h)}</li>`).join('')}</ul></div>
        <div class="foot"><div class="stack"><button class="cta" data-a="go">${some ? S.say ? '接著考' : `接著寫（剩 ${clock(R.left[i])}）` : '開始'}</button>${hot ? lk('rest', '先休息，下次接著考') : ''}</div></div></div>`;
      if (S.ear) P.slice(0, 2).forEach(p => pre(p.id));
      const a = await choose(root);
      if (a === null) return;
      if (a === 'rest') return back();
      if (await (S.say ? sayMock(root, P, R, X0) : write(P, i, S)) === null) return;
      R.end[i] = Date.now();
      save();
    }
    go('marks', { no, part, lv: LV }, { replace: true });
  })();
  return () => clearInterval(tick);

  async function write(P, sec, S) {
    let i = Math.min(R.at[sec] || 0, P.length - 1), warned = R.left[sec] <= 0;
    const done = p => answered(p.x, R.a[p.id]), left = () => P.filter(p => !done(p)).length;
    root.innerHTML = X0(`<button class="tm" data-sheet aria-label="看哪幾題還沒寫"><b></b><small></small></button>`) + '<div class="box"></div>';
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
      const p = P[i], x = p.x, A = (R.a[p.id] ||= []), lastOne = i + 1 === P.length, H = HAND[x.k];
      R.at[sec] = i;
      save();
      show();
      const d = scr(box, esc(K(x.k).name), `<div class="exb" data-no="${NO()}">${body(x, A, false, p.n)}</div>`, `<div class="stack"><button class="cta" data-a="next">${lastOne ? '寫完了' : '下一題'}</button>${i ? lk('prev', '上一題') : ''}</div>`, 'exam'), m = $('.exb', d);
      tell(x);
      pre(P[i + 1]?.id);
      if (H) H.fill(d, x, A, save);
      else if (x.k === 'narabe') arrange(m, x, A, save);
      else m.addEventListener('click', e => {
        const b = e.target.closest('[data-o]');
        if (!b) return;
        const [j, v] = b.dataset.o.split('-').map(Number);
        A[j] = v;
        $$('button', b.parentElement).forEach(y => y.classList.toggle('sel', y === b));
        if (gaps(x)) { const s = $$('.paper .bl', m)[j]; s.className = 'bl on'; s.innerHTML = jp(x.q[j].o[v]); }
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

// 成績：每一段對幾題、哪幾種要補、每一題。寫作和口說的上半頁不一樣（writeMarks、sayMarks）
export const marks = (no, part = 0) => { const r = rec().m[plan().key(no, part)]; return X().kinds.filter(k => secsOf(part).includes(k.sec)).map(k => { const ids = X().mock[no][k.k]; return { k, ids, ok: ids.reduce((a, id) => a + hits(X().items[id], r.a[id]), 0), n: many(ids) }; }); };
view('marks', (root, { no, part = 0, lv }) => {
  if (!use(lv)) return load(root);
  const r = rec().m[plan().key(no, part)];
  if (!over(r, part)) return go('mock', { no, part, lv: LV }, { replace: true });
  const M = marks(no, part), S = X().secs[secsOf(part)[0]], own = S.write ? M.some(m => m.k.k === 'trans') ? composeMarks : writeMarks : S.say ? sayMarks : null, late = r.left.some(s => s < 0), ids = M.flatMap(m => m.ids), G = plan().goal;
  const R = own ? [] : plan().rows.map(([t, ss, kinds]) => { const l = M.filter(m => ss.includes(m.k.sec) || kinds?.includes(m.k.k)); return [t, l.reduce((a, m) => a + m.ok, 0), l.reduce((a, m) => a + m.n, 0)]; }), low = R.filter(y => y[1] / y[2] < G), sums = [1, 2].map(i => R.reduce((a, y) => a + y[i], 0));
  const weak = own ? [] : M.filter(m => m.ok / m.n < .7).sort((a, b) => a.ok / a.n - b.ok / b.n).slice(0, 3), ten = '零一二三四五六七八九'[G * 10];
  root.innerHTML = head(title(no, part)) + `<div class="exmk" style="--goal:${G * 100}%">${own ? own.html(M, r, late) : `<div class="res"><h1>${sums[1]} 題，對了 ${sums[0]} 題</h1><p>${low.length ? `${low.map(y => y[0]).join('和')}還不到${ten}成，先補下面這幾種。` : LV === 'n3' ? `各項都達到${ten}成的練習目標。正式考試會另外換算分數。` : `各項都有${ten}成以上，照這樣去考，有機會過。`}${late ? '有一段超過時間才寫完，真的考試要再快一點。' : ''}</p></div>
    ${R.map(y => `<div class="exm"><span><b>${y[0]}</b><small>${y[2]} 題對 ${y[1]} 題</small></span><i><i class="${y[1] / y[2] >= G ? 'ok' : ''}" style="width:${100 * y[1] / y[2]}%"></i></i><em>${Math.round(100 * y[1] / y[2])}%</em></div>`).join('')}
    <p class="secp">${plan().pass}</p>`}
    ${weak.length ? `<h2 class="sec">先補這幾種</h2><div class="path">${weak.map(m => `<button data-k="${m.k.k}"><span><b>${esc(m.k.name)}</b><small>${m.n} 題對 ${m.ok} 題</small></span>${ico('next')}</button>`).join('')}</div>` : ''}
    <h2 class="sec">每一題</h2>${M.map(m => `<h3 class="sec3">${esc(m.k.name)}<i>${m.ok}／${m.n}</i></h3><div class="exgrid">${m.ids.map(id => { const x = X().items[id], h = hits(x, r.a[id]), n = subs(x).length; return `<button data-id="${id}" class="${h === n ? 'ok' : 'bad'}">${ico(h === n ? 'ok' : 'x')}${n > 1 ? `${h}／${n}` : ''}</button>`; }).join('')}</div>`).join('')}
    <div class="stack" style="margin-top:26px"><button class="sub" data-again>清掉，重考這一回</button></div></div>`;
  own?.wire(root, M, r);
  root.onclick = e => {
    const b = e.target.closest('button');
    if (!b) return;
    if (b.dataset.k) go('jdrill', { k: b.dataset.k, lv: LV });
    else if (b.dataset.id) go('look', { ids, i: ids.indexOf(b.dataset.id), no, part, lv: LV });
    else if (b.hasAttribute('data-again')) { rec().m[plan().key(no, part)] = { ...fresh(part), was: [...(r.was || []), [Date.now(), ...(own ? [own.was(M, r)] : R.map(y => [y[1], y[2]]))]] }; save(); go('mock', { no, part, lv: LV }, { replace: true }); }
  };
});

// ---------- 這個考試的首頁 ----------
// 首頁那一列：練過幾題、模擬考考了幾回。題目還沒下載也看得到，所以只看記錄（日檢 N5 的題目代號前面沒有寫級數）
export function exRow(e) {
  const P = PLAN[e.id], x = my().ex, mine = i => e.id === 'n5' ? !/^[a-z]\d-/.test(i) : i.startsWith(`${e.id}-`), n = Object.keys(x?.q || {}).filter(mine).length, no = [...Array(e.mock).keys()], m = no.filter(i => ended(x?.m?.[P.key(i, 0)], P.parts[0].secs.length)).length;
  const count = e.questions ? `${e.n} 組，共 ${e.questions} 題` : `${e.n} 題`;
  return `<button class="row1" data-ex="${e.id}">${pic('exam')}<span><b>${P.row}</b><small>${n || m ? `${n ? `練過 ${n} ${e.questions ? '組' : '題'}` : ''}${n && m ? '，' : ''}${m ? `模擬考考了 ${m} 回` : ''}` : `${e.kinds} 種題目一種一種練，再照真的時間考 ${e.mock} 回。${count}`}</small></span>${ico('next')}</button>`;
}
view('exhome', (root, { lv }) => {
  if (!use(lv)) return load(root);
  const x = X(), P = plan(), kn = k => { const [n, g, all] = did(k.k); return n ? `做過 ${n}／${all} ${k.unit || '題'}，會 ${g} ${k.unit || '題'}` : esc(k.sub); }, nx = x.kinds.find(k => !did(k.k)[0]), qn = ss => x.kinds.filter(k => ss.includes(k.sec)).reduce((a, k) => a + k.n, 0);
  const mk = (no, p) => { const r = rec().m[P.key(no, p)], S = secsOf(p), own = x.secs[S[0]].write || x.secs[S[0]].say; if (over(r, p)) { const M = marks(no, p); return [own ? '考過了，看成績' : `${M.reduce((a, m) => a + m.n, 0)} 題對了 ${M.reduce((a, m) => a + m.ok, 0)} 題`, 'ok']; } return r && Object.keys(r.a).length ? [S.length > 1 ? `考到第 ${r.end.filter(Boolean).length + 1} 段，接著考` : '考到一半，接著考', 'now'] : [`${qn(S)} 題，${S.reduce((a, i) => a + x.secs[i].min, 0)} 分鐘${S.length > 1 ? `。可以分${'一兩三'[S.length - 1]}次考` : ''}`, '']; };
  const cell = (no, p, b) => { const [t, c] = mk(no, p); return `<button data-m="${no}" data-p="${p}" class="${c}"><i>${c === 'ok' ? ico('ok') : P.parts.length > 1 ? p + 1 : no + 1}</i><span><b>${b}</b><small>${t}</small></span></button>`; };
  root.innerHTML = head(P.row) + `<section class="bk ex"><h1>${P.name}</h1><p>${zhHtml(P.intro)}</p><ul>${x.secs.map((s, i) => `<li><b>${s.min} 分</b>${esc(s.name)}<small>${qn([i])} 題</small></li>`).join('')}</ul>
      <button class="cta" data-k="${(nx || x.kinds[0]).k}">${nx === x.kinds[0] ? '從第一種題目開始' : nx ? `接著練：${esc(nx.name)}` : '再練一輪'}</button></section>
    <h2 class="sec">${P.kana ? '先會這兩樣' : '先會這些字'}</h2>
    ${P.kana ? `<button class="row1" data-kana>${pic('translate')}<span><b>看得懂假名</b><small>${kanaSum()}</small></span>${ico('next')}</button>` : ''}
    <button class="row1" data-words>${pic('book-open-text')}<span><b>會考的字</b><small>${wordRow()}</small></span>${ico('next')}</button>
    ${x.secs.map((s, i) => `<h2 class="sec">${esc(s.name)}<i>${s.min} 分鐘</i></h2><div class="path">${x.kinds.filter(k => k.sec === i).map((k, j) => { const [n, g, all] = did(k.k); return `<button data-k="${k.k}" class="${n && g >= Math.min(all, k.n * 2) ? 'ok' : k === nx ? 'now' : ''}"><i>${n && g >= Math.min(all, k.n * 2) ? ico('ok') : j + 1}</i><span><b>${esc(k.name)}</b><small>${kn(k)}</small></span></button>`; }).join('')}</div>`).join('')}
    <h2 class="sec" id="mocks">模擬考<i>${x.mock.length} 回</i></h2><p class="secp">題數、時間都照真的考試。${P.parts.length > 1 ? `一回分${'一兩三'[P.parts.length - 1]}份，一份一份考。` : ''}</p>
    ${P.parts.length > 1 ? x.mock.map((m, i) => `<h3 class="sec3">第 ${i + 1} 回</h3><div class="path">${P.parts.map((p, j) => cell(i, j, p.name)).join('')}</div>`).join('') : `<div class="path">${x.mock.map((m, i) => cell(i, 0, `第 ${i + 1} 回`)).join('')}</div>`}
    <p class="src">${P.src}</p>`;
  root.onclick = e => { const b = e.target.closest('button'); if (!b) return; if (b.dataset.k) go('jdrill', { k: b.dataset.k, lv: LV }); else if (b.dataset.m) go('mock', { no: +b.dataset.m, part: +b.dataset.p, lv: LV }); else if (b.hasAttribute('data-kana')) go('kanas'); else if (b.hasAttribute('data-words')) go('words', { lv: LV }); };
});
let kanaSum = () => '', wordRow = () => '';
export const setKana = f => { kanaSum = f; }, setWordRow = f => { wordRow = f; };
