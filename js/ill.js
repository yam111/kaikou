// 插圖：這一句配哪張圖、畫面怎麼排、聲音一放就動。圖和對照表由 tools/ills.py 產生（ills.js）。
import { ILL, WORD, SCENE, EVENT, GROUP } from './ills.js';
import { bare } from './text.js';

const src = k => `img/${ILL[k][0]}.webp`, GONE = 'onerror="this.closest(\'.ill\').remove()"';      // 沒網路又沒抓過的：整塊拿掉，不要留破圖
const X = '<svg class="no" viewBox="0 0 100 100" aria-hidden="true"><path d="M14 17c22 20 46 44 71 68M84 13C62 34 38 60 15 87"/></svg>';
// 圖名後面 *3＝三個、!＝打叉（不要這個）
const parse = n => { const m = /^(\w+?)(?:\*(\d))?(!)?$/.exec(n); return m && ILL[m[1]] ? { k: m[1], n: +(m[2] || 1), no: !!m[3] } : null; };
function one({ k, n, no }) {
  const [, w, h, f] = ILL[k], p = f ? `<i class="fr" style="aspect-ratio:${w}/${h};background-image:url(${src(k)})"></i>` : `<img src="${src(k)}" width="${w}" height="${h}" alt="" ${GONE}>`;
  return no ? `<span class="x">${p}${X}</span>` : p.repeat(n);
}
export function ill(names, cls = '') {
  const L = [].concat(names || []).map(parse).filter(Boolean), n = L.reduce((s, x) => s + x.n, 0);
  return n ? `<div class="ill ${cls}" style="--c:${n};--r:${ILL[L[0].k][1]}/${ILL[L[0].k][2]}">${L.map(one).join('')}</div>` : '';
}
export const load = names => names.forEach(n => { const p = parse(n); if (p) new Image().src = src(p.k); });      // 先抓好，換頁不用等

// 這一句配哪張圖。cs：拆好的一塊一塊；t：整句（整句有自己的圖就用那張）；no：第幾課；fresh：這次換的那塊；noun：只配看得到的東西（場合的句子長，情境圖容易配錯）
const N = { 一つ: 1, 二つ: 2, 三つ: 3, 四つ: 4, 五つ: 5 };
const key = (lang, s) => lang === 'ja' ? bare('ja', s).replace(/[、。，．？！…]/g, '') : s.toLowerCase().replace(/’/g, "'").replace(/[^a-z0-9' -]/g, '').replace(/^(?:a|an|the) /, '').trim();      // 跟 tools/ills.py 的 key 一樣
export function illOf(lang, cs, { t = '', no = 0, fresh = null, noun = false } = {}) {
  const W = WORD[lang], got = [], of = k => W[`${no}:${k}`] || W[k], all = of(key(lang, t));
  if (all && !(noun && all[1] < 3)) return [all[0]];
  let not = false;
  for (const c of cs) {
    const j = key(lang, c.j), k = key(lang, c.k), n = N[k], was = got[got.length - 1];
    if (n && was?.w >= 3 && !was.n && !/^(?:ppl|t|y)\d/.test(was.k)) { was.n = n; continue; }              // 啤酒 兩杯 → 兩個啤酒；兩個人、三件行李 → 人不要變三倍
    if (k === 'no' || k === "i don't") not = true;
    const q = of(j) || of(k);
    if (!q || (noun && q[1] < 3)) continue;
    got.push({ k: q[0], w: q[1] + (q[1] >= 2 && fresh?.includes(c.k) ? .9 : 0), not: not && q[1] >= 3 });
  }
  const top = Math.max(...got.map(g => g.w)), best = got.filter((g, i) => g.w === top && got.findIndex(o => o.k === g.k && o.w === top) === i);      // 同一張不放兩次
  return (top >= 3 ? best.slice(0, 2) : best.slice(-1)).map(g => g.k + (g.n > 1 ? `*${g.n}` : '') + (g.not ? '!' : ''));
}
export const sceneOf = (lang, no) => SCENE[lang + no];
export const eventOf = (lang, no, i) => (EVENT[lang + no] || '').split(' ')[i];
export const groupOf = name => GROUP[name];

// 聲音開始放：同一個畫面的圖跟著動（動作的演一次、東西的晃一晃），放完停住。回傳「停」
export function move(box) {
  const el = box.querySelector('.ill') || (box.closest('.scr') || box).querySelector('.mid .ill');
  if (!el) return () => {};
  el.classList.remove('go');
  void el.offsetWidth;
  el.classList.add('go');
  return () => el.classList.remove('go');
}
