// 考試的看圖題，有一半是表格、牌子、時鐘、地圖、長條圖：程式直接畫，看起來像貼在牆上的紙。內容從題目來（tools/gept.py）。
// c：table { title, head, rows }、sign { lines }、clock { at, cap }、map { street, top, bottom }、bars { title, rows }。
// done：對完答案，下面多一行中文（tz、hz、lz、cz）
import { esc } from './text.js';

const zh = t => t ? `<p class="lit">${esc(t)}</p>` : '';
const hand = (deg, len, w) => `<line x1="60" y1="60" x2="${(60 + len * Math.sin(deg * Math.PI / 180)).toFixed(1)}" y2="${(60 - len * Math.cos(deg * Math.PI / 180)).toFixed(1)}" stroke-width="${w}"/>`;
const DRAW = {
  table: (c, done) => `<h5>${esc(c.title)}</h5><table><tr>${c.head.map((h, i) => `<th>${esc(h)}${done ? `<small>${esc(c.hz?.[i])}</small>` : ''}</th>`).join('')}</tr>${c.rows.map(r => `<tr>${r.map(x => `<td>${esc(x)}</td>`).join('')}</tr>`).join('')}</table>`,
  sign: c => c.lines.map((t, i) => (i ? `<p>${esc(t)}</p>` : `<h5>${esc(t)}</h5>`)).join(''),
  clock: c => {
    const [h, m] = c.at.split(':').map(Number), num = i => { const a = i * Math.PI / 6; return `<text x="${(60 + 40 * Math.sin(a)).toFixed(1)}" y="${(60 - 40 * Math.cos(a)).toFixed(1)}">${i}</text>`; };
    return `<svg class="ck" viewBox="0 0 120 120" role="img" aria-label="時鐘"><circle cx="60" cy="60" r="55"/>${Array.from({ length: 60 }, (_, i) => `<path d="M60 ${i % 5 ? 8 : 7}v${i % 5 ? 2 : 5}" transform="rotate(${i * 6} 60 60)"/>`).join('')}${Array.from({ length: 12 }, (_, i) => num(i + 1)).join('')}${hand((h % 12 + m / 60) * 30, 25, 5)}${hand(m * 6, 41, 3.2)}<circle class="dot" cx="60" cy="60" r="3.6"/></svg>${c.cap ? `<p>${esc(c.cap)}</p>` : ''}`;
  },
  map: c => { const row = l => `<div class="bs">${l.map(t => t ? `<b>${esc(t)}</b>` : '<b class="no"></b>').join('')}</div>`; return `${row(c.top)}<div class="st">${esc(c.street)}</div>${row(c.bottom)}`; },
  bars: c => { const top = Math.max(...c.rows.map(r => r[1])); return `<h5>${esc(c.title)}</h5><div class="br">${c.rows.map(([t, n]) => `<span>${esc(t)}</span><i><i style="width:${100 * n / top}%"></i></i><b>${n}</b>`).join('')}</div>`; },
};
export const exCard = (c, done) => `<div class="xc ${c.c}" lang="en">${DRAW[c.c](c, done)}</div>${done ? zh(c.c === 'sign' ? c.lz.join('　') : c.tz || c.cz) : ''}`;
