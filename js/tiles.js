// 不出聲怎麼練：一句話拆成一塊一塊，他用點的照順序排出來，按「對答案」就知道對不對、哪一塊不對、為什麼。
// 句子照詞拆；日文的新詞照音拆，點一個念一個。
// 多出來用不到的塊、換個順序也對的排法，是 tools/tiles.py 先查好的（data/*.json 的 tiles）。
import { $, C, esc, shuffle, choose, onFlip } from './ui.js';
import { st } from './store.js';
import { play } from './voice.js';
import { chips, rubyHtml, roma, quo } from './text.js';

const L = () => st().lang, MAX = 8;                                       // 一次最多幾塊。再多就把教過的整塊併起來（Can I get）

// ---- 拆成一塊一塊 ----
// 這三個跟 tools/tiles.py 的 bits、norm 一樣，對不起來就找不到查好的那一筆
const EDGE = /[、。，．！？!?…「」『』・:：;；"“”]/g;
const cut = w => { w = w.replace(/[<>]/g, '').replace(EDGE, ''); return L() === 'en' ? w.replace(/[.,]+$/, '') : w.replace(/[.,]/g, ''); };
const norm = w => L() === 'en' ? w.toLowerCase().replace(/’/g, "'") : w, real = w => /[\p{L}\p{N}]/u.test(w);
const bits = t => t.split(/\s+/).map(cut).filter(real);

// 英文句首的大寫拿掉，不然看大寫就知道誰排第一個。I 和名字（Taiwan、Coke）本來就大寫的留著
let CAP = null, capN = 0;
function caps() {
  if (CAP && capN === C().levels.length) return CAP;                       // 進階的場合載進來之後再算一次
  capN = C().levels.length;
  CAP = new Set();
  const walk = o => {
    if (Array.isArray(o)) return o.forEach(walk);
    if (!o || typeof o !== 'object') return;
    if (typeof o.t === 'string') { let head = true; for (const w of o.t.split(/\s+/)) { if (!head && /^[<“"]*[A-Z]/.test(w)) CAP.add(norm(cut(w))); head = /[.!?…]["”>]*$/.test(w); } }
    Object.values(o).forEach(walk);
  };
  walk(Object.values(C().zby));
  walk(C().levels);
  return CAP;
}
const low = w => /^i(['’]|$)/i.test(w) || caps().has(norm(w)) ? w : w[0].toLowerCase() + w.slice(1);
const face = w => L() === 'ja' ? rubyHtml(w) : esc(low(w));
// 選錯的時候告訴他那一塊是什麼意思。（講到…）這種說明不是意思，不寫
const mean = (k, own, dict, z = dict[k] ?? own[k] ?? '') => { return /[（(…]/.test(z) ? '' : z.split(/[、；]/)[0]; };
const many = n => Math.max(1, (n < 2 ? 4 : n < 5 ? 3 : n < 7 ? 2 : 1) - (innerHeight < 520));      // 多放幾塊用不到的。很小的手機少放一塊

// 一句話 → { want 要用的塊（照順序）, more 用不到的塊, seqs 對的排法（第一種是課裡教的） }
export function pieces(x, { own = {}, dict = {} }) {
  const ws = bits(x.t), ks = ws.map(norm), rs = (x.r || '').split(/\s+/), [alt, more] = C().tiles?.[ks.join(' ')] || [[], []];
  let g = ws.map((_, i) => [i]);
  if (g.length > MAX) {
    const raw = x.t.replace(/[<>]/g, '').split(/\s+/).filter(Boolean), big = [];
    let i = 0, n = 0;
    for (const c of chips(L(), x, own, dict)) { const me = []; for (let j = 0; j < c.n; j++, i++) if (real(cut(raw[i] || ''))) me.push(n++); if (me.length > 1) big.push(me); }
    big.sort((a, b) => b.length - a.length);
    while (g.length > MAX && big.length) { const me = big.shift(); g = [...g.filter(y => !me.includes(y[0])), me].sort((a, b) => a[0] - b[0]); }
  }
  const want = g.map(me => ({ k: me.map(i => ks[i]), h: me.map(i => face(ws[i])).join(L() === 'ja' ? '' : ' '), r: me.map(i => rs[i] || '').join(' '), zh: me.length === 1 ? mean(ks[me[0]], own, dict, x.gl?.[x.g[me[0]]]?.[3] === 1 ? x.gl[x.g[me[0]]][2] : undefined) : '' }));
  return { want, more: shuffle(more).filter(([w]) => !ks.includes(norm(w))).slice(0, many(want.length)).map(([w, r]) => ({ k: [norm(w)], h: face(w), r: r || '', zh: mean(norm(w), own, dict), more: true })), seqs: [ks, ...alt.map(a => a.split(' '))] };
}

// 日文的新詞：一個音一塊。學過的詞整塊就好，音太多就兩個併一塊。s.m：每個詞的 [念法, 幾拍, 假名]
const SMALL = new Set('です か の は が を に も と で へ さん ね よ'.split(' '));
const hira = k => k.replace(/[ァ-ヶ]/g, c => String.fromCharCode(c.charCodeAt(0) - 0x60)), kata = k => k.replace(/[ぁ-ゖ]/g, c => String.fromCharCode(c.charCodeAt(0) + 0x60));
const beat = (r, k) => { const K = C().kana || {}, h = hira(k); return { k: [k], h: esc(k), r, a: (K[h.slice(0, 2)] || K[h[0]])?.a }; };
const two = (a, b) => ({ k: [...a.k, ...b.k], h: a.h + b.h, r: a.r + b.r, beats: [...a.beats, ...b.beats] });
export function sounds(s, no, o) {
  const ws = bits(s.t), old = new Set(), all = new Map();                 // old：這一塊之前教過的詞；all：念法 → 假名，之前教過的音
  for (const l of [...C().zero, ...C().man.filter(x => x.no === no)]) {
    if (l.no > no) break;
    for (const x of l.steps) {
      if (l.no === no && x.k === 'block' && x.t === s.t) break;
      for (const y of ['grid', 'change'].includes(x.k) ? x.items : x.k === 'block' ? [x] : []) bits(y.t).forEach(w => old.add(w));
      if (x.k === 'block') x.m.flat().forEach(([r, , k]) => all.set(r, hira(k)));
    }
  }
  const whole = w => ws.length > 1 && (old.has(w) || SMALL.has(w));
  if (ws.every(whole)) return pieces(s, o);
  const rs = s.r.split(/\s+/), one = ws.map((w, i) => whole(w) ? [{ k: [w], h: face(w), r: rs[i] }] : s.m[i].map(([r, , k]) => ({ ...beat(r, k), beats: [[r, k]] }))), n = one.flat().length;
  const want = one.flatMap(g => n > MAX + 1 && g.length > 2 ? g.reduce((l, t, i) => i % 2 ? [...l.slice(0, -1), two(l[l.length - 1], t)] : [...l, t], []) : g);
  // 用不到的音：挑跟裡面某一個音像的（同一個母音，或同一個子音開頭）。平假名、片假名要跟這個詞一樣，不然一看就知道是多的
  const flat = r => r.normalize('NFD').replace(/\u0304/g, ''), has = new Set(s.m.flat().map(m => flat(m[0]))), more = [];
  if (all.size < 9) for (const [k, v] of Object.entries(C().kana)) if (/^[ぁ-ん]$/.test(k)) all.set(v.r, k);
  const pool = shuffle([...all]).filter(([r]) => !has.has(flat(r))), like = (a, b) => flat(a).slice(-1) === flat(b).slice(-1) || a[0] === b[0];
  for (const t of shuffle(want.filter(t => t.beats))) {
    const [r0, k0] = t.beats[t.beats.length - 1], x = pool.find(([r]) => like(r, r0) && !more.some(m => m.id === r));
    if (!x || more.length > 1) continue;
    const b = { ...beat(x[0], /[ァ-ヶ]/.test(k0) ? kata(x[1]) : x[1]), beats: [] };
    more.push({ ...(t.beats.length > 1 ? two({ ...beat(...t.beats[0]), beats: [] }, b) : b), id: x[0], more: true });
  }
  return { want, more, seqs: [want.flatMap(t => t.k)], sound: true };
}

// ---- 畫面 ----
// 全部放在畫面下面，小手機也一直看得到：排好的那一格、說哪裡不對的那行字、可以點的一塊一塊、對答案。左邊是幫忙，右邊是跳過（跟按麥克風的時候一樣）
export const TRAY = '<div class="tray"></div>';
export const bankFoot = ({ help = [['hint', '提示']], skip = '跳過' } = {}) => `<p class="heard"></p><div class="bank"></div><div class="lrow"><span>${help.filter(Boolean).map(([a, t]) => `<button class="lk" data-a="${a}">${t}</button>`).join('')}</span><button class="cta" data-a="check" disabled>對答案</button><span><button class="lk dim" data-a="skip">${skip}</button></span></div>`;
const tile = (t, i, cls = '') => `<button class="tl ${cls}" data-t="${i}"><b class="fo" lang="${L()}">${t.h}</b>${t.r ? `<i class="ro">${roma(t.r)}</i>` : ''}</button>`;
const name = t => `<b lang="${L()}">${L() === 'ja' ? esc(t.r.replace(/[,.?!]/g, '')) : t.h}</b>`;

// 對答案。T：他排的塊。回傳 { ok, alt 換個順序也對 } 或 { bad 哪幾塊要改, text 為什麼 }；只是還沒排完：gap 是第一個空的在第幾塊前面
function judge(q, T) {
  const got = T.flatMap(t => t.k), at = q.seqs.findIndex(s => s.join(' ') === got.join(' '));
  if (at >= 0) return { ok: true, alt: at > 0 };
  const more = T.filter(t => t.more), left = q.want.filter(t => !T.includes(t)), mine = T.filter(t => !t.more);
  let keep = [], way = q.seqs[0];                                          // 順序對的那幾塊：跟哪一種對的排法最接近就照哪一種
  for (const s of q.seqs) {
    const n = mine.length, m = s.length, w = Array.from({ length: n + 1 }, () => Array(m + 1).fill(0)), hit = (i, j) => mine[i].k.every((k, a) => s[j + a] === k);
    for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--) w[i][j] = Math.max(w[i + 1][j], w[i][j + 1], hit(i, j) ? 1 + w[i + 1][Math.min(m, j + mine[i].k.length)] : 0);
    if (w[0][0] <= keep.length) continue;
    way = s;
    keep = [];
    for (let i = 0, j = 0; i < n && j < m;) if (hit(i, j) && w[i][j] === 1 + w[i + 1][Math.min(m, j + mine[i].k.length)]) { keep.push(mine[i]); j += mine[i].k.length; i++; } else if (w[i][j] === w[i + 1][j]) i++; else j++;
  }
  const off = mine.filter(t => !keep.includes(t)), u = q.sound ? '個音' : '塊', rest = left.length ? `，還差 ${left.length} ${u}` : '';
  if (more.length) {
    const [x] = more, y = more.length === 1 && left.length === 1 && left[0];
    return { bad: more, text: more.length > 1 ? `紅框的這裡用不到` : q.sound ? `這裡沒有 ${name(x)} 這個音` : quo(x) && y && quo(y) ? `${name(x)} 是「${esc(quo(x))}」，這裡要的是「${esc(quo(y))}」` : quo(x) ? `${name(x)} 是「${esc(quo(x))}」，這裡用不到` : `${name(x)} 這裡用不到` };
  }
  if (off.length) return { bad: off, text: left.length ? `紅框的放錯位置${rest}` : `${q.sound ? '音' : '詞'}都對了，紅框的換個位置` };
  let gap = 0;
  for (let j = 0; gap < mine.length && mine[gap].k.every((k, a) => way[j + a] === k); gap++) j += mine[gap].k.length;
  return { bad: [], gap, text: gap < mine.length ? `順序都對，中間${rest.slice(1)}` : `到這裡都對${rest}` };
}

// 排一次。d：畫面（裡面有 TRAY 和 bankFoot）；o.re：「再聽對方說」要做的事；o.once：只給一次機會
// 回傳排對了 { tries 第幾次對, help 用了幾次提示, alt }；once 沒排對 { no }；按了別的 { a }（換成出聲是 redo）；離開是 null
export async function arrange(d, q, o = {}) {
  const tray = $('.tray', d), bank = $('.bank', d), ok = $('[data-a=check]', d), key = t => t.k.join(' ');
  const turn = $('.turn', d), line = turn ? $('small', turn) : $('.heard', d), was0 = line.innerHTML, say = t => { line.innerHTML = t || was0; turn?.classList.toggle('bad', !!t); };      // 哪裡不對：對話裡寫在「換你」那一格，省一行
  let all = shuffle([...q.want, ...q.more]);
  for (let n = 0; n < 9 && q.want.length > 1 && all.filter(t => !t.more).every((t, i) => t === q.want[i]); n++) all = shuffle(all);      // 洗完剛好照順序就再洗
  let put = [], at = 0, tries = 0, help = 0, bad = [];                     // at：下一塊放在哪裡（拿掉中間一塊，下一塊就補在那裡）
  const lay = () => { bank.innerHTML = all.map((t, i) => tile(t, i)).join(''); }, wide = t => t.h.replace(/<[^>]+>/g, '').length + t.r.length;
  lay();
  // 塊都很長、手機又矮，排成五排會把上面的字擠掉：用不到的塊少放一個（至少留一個）
  for (let m; bank.offsetHeight > innerHeight * .47 && (m = all.filter(t => t.more).sort((a, b) => wide(b) - wide(a))).length > 1;) { all = all.filter(t => t !== m[0]); lay(); }
  tray.innerHTML = q.want.map((t, i) => tile(t, i)).join('');              // 先量整句要多高，排到第二行的時候畫面才不會跳（小手機沒有那麼多位子，app.css 只有夠高的才用）
  tray.style.setProperty('--th', Math.ceil(tray.getBoundingClientRect().height) + 'px');
  window.__put = q.want.map(t => all.indexOf(t));                          // 自動測試用
  const draw = () => {
    tray.innerHTML = put.length ? put.map((i, n) => (n === at && at < put.length ? '<i class="at"></i>' : '') + tile(all[i], i, bad.includes(all[i]) ? 'bad' : '')).join('') : `<p>${q.want.length < 2 ? '點對的那一個' : q.sound ? '點下面的音，照順序排' : '點下面的字，照順序排'}</p>`;
    [...bank.children].forEach((b, i) => { b.classList.toggle('gone', put.includes(i)); b.disabled = put.includes(i); });
    ok.disabled = !put.length;
  };
  // 從原來的地方滑過去。滑的是放在最上層的分身：直接移動真的那一塊，fit.js 會以為畫面裝不下、把字縮小
  const fly = (i, was) => {
    const e = $(`[data-t="${i}"]:not(.gone)`, d), r = e?.getBoundingClientRect();
    if (!r || matchMedia('(prefers-reduced-motion:reduce)').matches) return;
    const g = e.cloneNode(true), css = getComputedStyle(e);
    g.className = 'tl';
    g.removeAttribute('data-t');
    g.style.cssText = `position:fixed;left:${r.x}px;top:${r.y}px;width:${r.width}px;height:${r.height}px;margin:0;z-index:30;pointer-events:none;background:${css.backgroundColor};border-color:${css.borderColor}`;
    document.body.append(g);
    e.style.opacity = 0;
    const end = () => { g.remove(); e.style.opacity = ''; };
    g.animate([{ transform: `translate(${was.x - r.x}px,${was.y - r.y}px)` }, { transform: 'none' }], { duration: 170, easing: 'cubic-bezier(.2,.8,.2,1)' }).finished.then(end, end);
  };
  const add = i => { put.splice(at++, 0, i); if (all[i].a) play(`audio/${L()}/${all[i].a}.mp3`, { rate: st().set.rate }); };
  const stop = new AbortController(), end = r => { stop.abort(); return r; };
  d.addEventListener('click', e => {
    const b = e.target.closest('[data-t]');
    if (!b) return;
    const i = +b.dataset.t, was = b.getBoundingClientRect(), n = put.indexOf(i);
    if (n < 0) add(i); else { put.splice(n, 1); at = n; }
    bad = [];
    say();
    draw();
    fly(i, was);
  }, { signal: stop.signal });
  draw();
  for (;;) {
    const a = await Promise.race([choose(d), onFlip()]);
    if (a === null) return end(null);
    if (a === 'flip') return end({ a: 'redo' });
    if (a === 're') { await o.re?.(); if (!d.isConnected) return end(null); continue; }
    if (a === 'hint') {                                                    // 提示：前面排對的留著，幫他放下一塊
      let n = -1, seq = null;
      for (const s of q.seqs) {
        const free = [...q.want], way = [];
        for (let j = 0; j < s.length;) { const t = free.find(t => t.k.every((k, a) => s[j + a] === k)); if (!t) break; free.splice(free.indexOf(t), 1); way.push(t); j += t.k.length; }
        let i = 0;
        while (i < put.length && i < way.length && key(all[put[i]]) === key(way[i])) i++;
        if (!free.length && i > n) { n = i; seq = way; }
      }
      put = put.slice(0, n);
      at = put.length;
      bad = [];
      say();
      if (n < seq.length) { const i = all.findIndex((t, i) => !t.more && !put.includes(i) && key(t) === key(seq[n])), was = bank.children[i].getBoundingClientRect(); help++; add(i); draw(); fly(i, was); } else draw();
      continue;
    }
    if (a !== 'check') return end({ a });
    const r = judge(q, put.map(i => all[i]));
    if (r.ok) return end({ tries: tries + 1, help, alt: r.alt, mine: put.map(i => L() === 'ja' ? all[i].r.replace(/[,.?!]/g, '') : all[i].h.replace(/<[^>]+>/g, '')).join(' ') });
    if (r.gap === undefined) {
      tries++;
      if (o.once) return end({ no: true });
    } else at = r.gap;                                                     // 還沒排完不算錯，下一塊放在空的那裡
    bad = r.bad;
    draw();
    say(r.text);
  }
}
// 2 一次就排對、1 第二次對或只用一次提示、0 還不熟
export const grade = r => r.tries === 1 && !r.help ? 2 : r.tries + r.help < 3 ? 1 : 0;
export const praise = r => r.help ? `排對了，用了 ${r.help} 次提示` : r.tries === 1 ? '一次就排對' : `第 ${r.tries} 次排對`;
// 上完的結果頁：每一句後面的小字、上面那一行的總結。tl：lesson.js 記的，句子 → 0、1、2；S：只算列出來的這幾句
export const mark = g => g === undefined ? '' : `<small class="pt ${g === 2 ? 'g' : g ? '' : 'no'}">${g === 2 ? '一次就排對' : g ? '第二次才排對' : '還不熟'}</small>`;
export function sum(tl, S) {
  const g = S ? S.map(x => tl.get(x.t)).filter(v => v !== undefined) : [...tl.values()], n = g.filter(v => v === 2).length;
  return !g.length ? '' : n === g.length ? '每一句都一次就排對' : n ? `${n} 句一次就排對` : '';
}
