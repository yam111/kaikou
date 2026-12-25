// 共用的小零件：圖示、提示、面板、放聲音、收音的燈。
import { st, my, star, addTalk } from './store.js';
import { play, stop } from './voice.js';
import { listen, canHear } from './ear.js';
import { esc, line, gloss, words } from './text.js';
import { setLexicon } from './match.js';

export const $ = (q, r = document) => r.querySelector(q);
export const $$ = (q, r = document) => [...r.querySelectorAll(q)];
const I = {
  back: '<path d="m15 5-7 7 7 7"/>',
  x: '<path d="M6 6l12 12M18 6 6 18"/>',
  gear: '<path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2.2"/><circle cx="9" cy="17" r="2.2"/>',
  play: '<path d="M4 9.500v5h3.600L12.500 19V5L7.600 9.500z"/><path d="M16 9a4.200 4.200 0 0 1 0 6M18.600 6.400a8 8 0 0 1 0 11.200"/>',
  star: '<path d="m12 4 2.400 5 5.600.700-4.100 3.800 1.100 5.500L12 16.300 7 19l1.100-5.500L4 9.700 9.600 9z"/>',
  next: '<path d="m9 5 7 7-7 7"/>',
  street: '<rect x="4" y="4" width="6" height="10" rx="1.500"/><rect x="14" y="4" width="6" height="6" rx="1.500"/><path d="M7 14v6M17 10v10"/>',
  again: '<path d="M5 12a7.500 7.500 0 1 0 2.400-5.500"/><path d="M5 4v4.500h4.500"/>',
  pocket: '<rect x="5" y="4" width="14" height="16" rx="3"/><path d="M9 9h6M9 13h4"/>',
  mic: '<rect x="9" y="3.500" width="6" height="11" rx="3"/><path d="M5.500 11.500a6.500 6.500 0 0 0 13 0M12 18v3"/>',
  del: '<path d="M9 5h11v14H9l-6-7z"/><path d="m12 9.500 5 5M17 9.500l-5 5"/>',
  big: '<path d="M9 4H4v5M15 4h5v5M9 20H4v-5M15 20h5v-5"/>',
};
export const ico = k => `<svg viewBox="0 0 24 24" aria-hidden="true">${I[k]}</svg>`;

let tt = 0;
export function toast(m) {
  const t = $('#toast');
  t.textContent = m;
  t.classList.add('on');
  clearTimeout(tt);
  tt = setTimeout(() => t.classList.remove('on'), 2800);
}

let onClose = null;
export function sheet(html, after) {
  const s = $('#sheet');
  s.innerHTML = html;
  s.scrollTop = 0;
  s.classList.add('on');
  $('#shade').classList.add('on');
  onClose = after || null;
}
export function closeSheet() {
  if (!$('#sheet').classList.contains('on')) return false;
  $('#sheet').classList.remove('on');
  $('#shade').classList.remove('on');
  const f = onClose;
  onClose = null;
  f?.();
  return true;
}

// ---- 課程資料 ----
const DATA = {};
// 一關裡所有的句子
const linesOf = l => [l.say.map(k => k.s), l.hear, l.trap, l.generic, l.sim.end, l.sim.turns.map(t => [t.npc, t.ans, t.info, Object.values(t.react).flat(), t.easy || []].flat())].flat(2);
export async function course(lang = st().lang) {
  if (!DATA[lang]) {
    const r = await fetch(`data/${lang}.json`);
    if (!r.ok) throw new Error('課程讀不到');
    const d = await r.json();
    d.by = Object.fromEntries(d.levels.map(l => [l.no, l]));
    d.dict = { ...d.common };
    for (const l of d.levels) {
      for (const k in l.word) d.dict[k] ??= l.word[k];
      for (const x of linesOf(l)) x.no = l.no;                           // 點字時先查這一關自己的意思（free 在這關是「有空」還是「免費」）
    }
    if (d.lex) setLexicon(d.lex);
    DATA[lang] = d;
  }
  return DATA[lang];
}
export const C = () => DATA[st().lang];
export const url = h => `audio/${st().lang}/${h}.mp3`;
export const pickA = x => url(x.a[Math.floor(Math.random() * x.a.length)]);
export const urls = l => [...new Set(linesOf(l).flatMap(x => x.a.map(url)))];

// ---- 放聲音 ----
export const speak = (x, o = {}) => play(o.url || pickA(x), { rate: (o.rate || 1) * st().set.rate, onLevel: o.onLevel });
export { stop };

// 句子旁邊的按鈕：放、慢放、收藏
const REG = new Map();
let rid = 0;
export function reg(x) { const id = 'r' + (++rid % 4000); REG.set(id, x); return id; }
export function btns(x, id, more = '') {
  const r = reg(x), on = id && my().mine.includes(id);
  return `<span class="pb"><button data-play="${r}" aria-label="放聲音">${ico('play')}</button><button class="slow" data-slow="${r}" aria-label="放慢">慢</button>${id ? `<button class="st" data-star="${id}" aria-pressed="${on}" aria-label="收藏">${ico('star')}</button>` : ''}${more}</span>`;
}
export const lineOf = (x, o) => line(st().lang, x, o);
export const hideTip = () => { $('#tip').classList.remove('on'); $$('.w.at').forEach(x => x.classList.remove('at')); };

document.addEventListener('click', e => {
  const b = e.target.closest('[data-play],[data-slow],[data-star]');
  if (b) {
    if (b.dataset.star) {
      const on = star(b.dataset.star);
      b.setAttribute('aria-pressed', on);
      toast(on ? '收進「我的句子」' : '從「我的句子」拿掉了');
      return;
    }
    const x = REG.get(b.dataset.play || b.dataset.slow);
    if (x) speak(x, { rate: b.dataset.slow ? .68 : 1 });
    return;
  }
  const w = e.target.closest('.w'), was = w?.classList.contains('at');
  hideTip();
  if (!w || was || w.closest('[data-o]')) return;                        // 選項裡的字不查，免得選答案時跳出來
  const ln = w.closest('[data-lang]')?.dataset.lang || st().lang, d = C(), own = d?.by[w.closest('[data-no]')?.dataset.no];
  let g = own ? gloss(ln, w, { ...d.common, ...own.word }) : {};
  if (!g.zh) g = gloss(ln, w, d?.dict || {});
  if (!g.zh) return;
  const tip = $('#tip'), kk = ln === 'en' ? g.w.split(' ').map(x => C().kk?.[x] || x.split('-').map(y => C().kk?.[y] || '').join('-')).join(' ').replace(/^[\s-]+$/, '') : g.k !== g.w ? g.k : '';
  w.classList.add('at');
  tip.innerHTML = `<b lang="${ln}">${esc(g.w)}${kk ? ` <i>${ln === 'en' ? `[${esc(kk)}]` : esc(kk)}</i>` : ''}</b>${esc(g.zh)}`;
  tip.style.left = tip.style.top = '0px';
  tip.classList.add('on');
  const r = w.getBoundingClientRect(), tw = tip.offsetWidth, th = tip.offsetHeight;
  tip.style.left = Math.max(10, Math.min(innerWidth - tw - 10, r.left + r.width / 2 - tw / 2)) + 'px';
  tip.style.top = (r.top - th - 8 > 6 ? r.top - th - 8 : r.bottom + 8) + 'px';
});

// 招牌亮了沒：on 辦成了、half 練過、空的還沒碰
export const state = no => { const v = my().lv[no]; return v?.pass ? 'on' : v && (v.done?.length || v.tries) ? 'half' : ''; };
export function nextNo(skip) {
  const nos = C().groups.flatMap(g => g.nos).filter(n => C().by[n] && n !== skip);
  return nos.find(n => state(n) === 'half') || nos.find(n => !state(n)) || 0;
}
// 這一關的招牌。live：跟著對方的聲音亮
export const board = (l, cls = '') => `<div class="board ${cls}" style="--sc:${l.sg?.c || '#1b1812'};--w:${l.sg?.w || 4}"><b class="${l.sg?.f || ''}" lang="${st().lang}">${esc(l.sign)}</b></div>`;

// ---- 收音的燈 ----
export const lamp = () => `<button class="lamp" data-s="idle" aria-label="開始講、講完了">${ico('mic')}</button>`;
const ERR = {
  'not-allowed': '麥克風還沒允許。到「設定 › App › Safari › 麥克風」打開',
  'service-not-allowed': '聽寫沒有打開。到「設定 › 一般 › 鍵盤」打開「啟用聽寫」',
  'audio-capture': '收不到麥克風的聲音，再點一次燈',
  'language-not-supported': '這支手機聽不懂這個語言',
  network: '現在連不上語音辨識，等一下再試',
  none: '這個瀏覽器不能聽你講話，改用 iPhone 的 Safari 或電腦的 Chrome',
  busy: '麥克風正在被別的 App 用',
};
let L = null, waiting = null;
// 開始聽。回傳 { alts, ms }；沒聲音是 { silent:true }；中途離開是 { gone:true }
export async function hear(root) {
  const b = $('.lamp', root), h = $('.heard', root);
  if (!b) return { gone: true };
  if (!st().set.auto || b.dataset.hold) {                                // 要他自己點燈才開始
    delete b.dataset.hold;
    b.dataset.s = 'idle';
    const go = await new Promise(r => { waiting = r; b._tap = () => r(true); });
    waiting = null;
    if (!go) return { gone: true };
  }
  b._tap = null;
  stop();
  b.dataset.s = 'busy';
  let me = null;
  L = null;
  me = L = listen({
    lang: st().lang,
    onLive: on => { if (b.isConnected && L === me) b.dataset.s = on ? 'live' : 'idle'; },
    onText: t => { if (h) h.textContent = t; },
  });
  b._tap = () => me.finish();
  const r = await me.result;
  if (L === me) L = null;
  b._tap = null;
  if (!b.isConnected || r.err === 'cancel' || r.err === 'replaced') return { gone: true };
  b.dataset.s = 'idle';
  addTalk(r.ms);
  if (r.err) { b.dataset.hold = 1; if (ERR[r.err]) toast(ERR[r.err]); }  // 有狀況就改成等他自己點，不要一直重試
  return r;
}
export function hush() { waiting?.(false); waiting = null; L?.cancel(); L = null; stop(); hideTip(); }
document.addEventListener('click', e => { const b = e.target.closest('.lamp'); if (b) b._tap?.(); });
export { canHear, words, esc };
export const quiet = () => st().set.quiet || !canHear();
export function setBody() {
  const s = st().set;
  document.body.classList.toggle('nokana', !s.kana);
  document.body.classList.toggle('noroma', !s.roma);
}
