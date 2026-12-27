// 會考的字：日檢 N5 常用的七百多個字，一組一組。一次八個：先看一遍 → 一個字考兩次（看字、聽聲音、看中文輪流）→ 每答一題，就看它在句子裡怎麼用。
// 記在 my().wd：{ 字的代號: [連續對幾次, 什麼時候再考] }。連續對兩次算認得，之後隔 3、10、30、60 天再考；錯了歸零。
// 課裡學過的字（w.l：第一次在哪一課），那一課上完了，先算對過一次，再對一次就好。
import { $, $$, C, ico, head, esc, choose, shuffle, wait, url, stop, exams } from './ui.js';
import { st, my, save } from './store.js';
import { view, go, back } from './nav.js';
import { bare, rubyHtml, zh as zhHtml } from './text.js';
import { kanaOf } from './match.js';
import { play, preload } from './voice.js';
import { scr, setTag, setFoot, expect } from './lesson.js';
import { fetching } from './path.js';
import { tx, setWordRow } from './exam.js';

const SETS = () => C().x.words, WD = () => (my().wd ||= {}), DAY = 86400000, GAP = [3, 10, 30, 60], ONE = 8, REV = 12;
const learnt = w => w.l && my().lv[w.l]?.end ? 1 : 0;
const times = w => WD()[w.i]?.[0] ?? learnt(w), knows = w => times(w) > 1, known = s => s.ws.filter(knows).length;
const dueIds = () => { const t = Date.now(); return Object.entries(my().wd || {}).filter(([, v]) => v[0] > 1 && v[1] <= t).sort((a, b) => a[1][1] - b[1][1]).map(x => x[0]); };
const mark = (w, ok) => { const k = ok ? times(w) + 1 : 0; WD()[w.i] = [k, k > 1 ? Date.now() + GAP[Math.min(k - 2, 3)] * DAY : 0]; save(); };
const load = root => fetching(root, exams, '正在下載考題');
const say = w => play(url(w.a), { rate: st().set.rate }), long = t => [...bare('ja', t)].length;
const ja = (t, cls = '') => `<b lang="ja"${cls ? ` class="${cls}"` : ''}>${rubyHtml(t)}</b>`;
// 下一輪認哪幾個：還不認得的，照順序拿八個（剩十個以內就一次認完）；都認得了就挑最久沒碰的
const batch = s => { const L = s.ws.filter(w => !knows(w)); return L.length ? L.slice(0, L.length > ONE + 2 ? ONE : L.length) : [...s.ws].sort((a, b) => (WD()[a.i]?.[1] || 0) - (WD()[b.i]?.[1] || 0)).slice(0, ONE); };
const place = l => l > 100 ? `從零開始第 ${l - 100} 課學過` : `場合「${esc(C().by[l]?.title || '')}」學過`;

setWordRow(() => {
  const all = SETS().flatMap(s => s.ws), n = all.filter(knows).length, d = dueIds().length;
  return n ? `${all.length} 個，會了 ${n} 個${d ? `，有 ${d} 個快忘了` : ''}` : `${all.length} 個字，一次認八個`;
});

// ---------- 一個字的說明：念法、平常的寫法、提醒、在句子裡怎麼用 ----------
const about = (w, open) => `${w.j ? `<p class="note">平常寫 ${ja(w.j)}</p>` : ''}${w.n ? `<p class="note">${zhHtml(w.n)}</p>` : ''}${w.x ? `<div class="wx"><button class="lk" data-x aria-label="念這一句">${ico('play')}</button><div><p class="fo exq sm" lang="ja">${tx(w.x, { tap: true, key: w.x.at })}</p><p class="lit">${zhHtml(w.x.zh)}</p></div></div>` : ''}${open && learnt(w) ? `<p class="note dim">${place(w.l)}</p>` : ''}`;
// 一列一個字，點一下就念，下面打開說明
const rows = ws => `<div class="wl exb" data-no="x5">${ws.map((w, i) => `<div class="wi"><button class="wr${knows(w) ? ' ok' : ''}" data-i="${i}"><span>${ja(w.t)}<small>${esc(w.r)}</small></span><em>${zhHtml(w.zh)}</em>${ico(knows(w) ? 'ok' : 'play')}</button><div class="wm" hidden></div></div>`).join('')}</div>`;
function wire(root, ws) {
  root.addEventListener('click', e => {
    const x = e.target.closest('[data-x]'), b = e.target.closest('.wr'), w = ws[(b || x)?.closest('.wi')?.querySelector('.wr')?.dataset.i];
    if (x && w) return play(url(w.x.a), { rate: st().set.rate });
    if (!b) return;
    const m = b.nextElementSibling, was = m.hidden;
    $$('.wm', root).forEach(y => { y.hidden = true; });
    if (was && !m.innerHTML) m.innerHTML = about(w, true);
    m.hidden = !m.innerHTML;
    lightUp(b);
    say(w);
  });
}
const lightUp = b => { b.classList.add('at'); wait(500).then(() => b.classList.remove('at')); };

// ---------- 全部的組 ----------
view('words', root => {
  if (!C().x) return load(root);
  const L = SETS(), all = L.flatMap(s => s.ws), n = all.filter(knows).length, m = all.filter(w => !WD()[w.i] && learnt(w)).length, d = dueIds().length, nx = L.find(s => known(s) < s.ws.length);
  root.innerHTML = head('會考的字') + `<p class="secp mn">日檢 N5 沒有公布要考哪些字，這裡是大家常用的整理。一次認八個：先看一遍，再考你。</p>
    <div class="exm wdp"><span><b>會了 ${n} 個</b><small>一共 ${all.length} 個</small></span><i><i class="ok" style="width:${100 * n / all.length}%"></i></i></div>
    ${m ? `<p class="secp">另外有 ${m} 個在課裡學過，再答對一次就算會。</p>` : ''}
    <div class="stack">${d ? `<button class="cta" data-rev>先複習 ${Math.min(d, REV)} 個快忘的</button>` : ''}${nx ? `<button class="${d ? 'sub' : 'cta'}" data-one="${nx.id}">${known(nx) ? '接著認' : '認'} ${batch(nx).length} 個：${esc(nx.t)}</button>` : ''}</div>
    <h2 class="sec">一組一組<i>${L.filter(s => known(s) === s.ws.length).length}／${L.length} 組都會了</i></h2>
    <div class="path">${L.map((s, i) => { const k = known(s), ok = k === s.ws.length; return `<button data-set="${s.id}" class="${ok ? 'ok' : s === nx ? 'now' : ''}"><i>${ok ? ico('ok') : i + 1}</i><span><b>${esc(s.t)}</b><small>${k ? `會了 ${k}／${s.ws.length} 個` : `${s.ws.length} 個`}</small></span>${ico('next')}</button>`; }).join('')}</div>
    <p class="src">單字表整理自 <a href="https://github.com/jamsinclair/open-anki-jlpt-decks" target="_blank" rel="noopener">open-anki-jlpt-decks</a>，中文、提醒、例句是這裡另外寫的。</p>`;
  root.onclick = e => { const b = e.target.closest('button'); if (!b) return; if (b.hasAttribute('data-rev')) go('wquiz', { rev: 1 }); else if (b.dataset.one !== undefined) go('wquiz', { id: b.dataset.one }); else if (b.dataset.set !== undefined) go('wset', { id: b.dataset.set }); };
});

// ---------- 一組：全部的字，點了就念 ----------
view('wset', (root, { id }) => {
  if (!C().x) return load(root);
  const s = SETS().find(x => x.id === id), k = known(s), full = k === s.ws.length;
  root.innerHTML = head(s.t) + `<p class="secp mn">會了 ${k}／${s.ws.length} 個。點一個字就念給你聽，下面有例句。</p><div class="stack"><button class="cta" data-one>${full ? `再考 ${batch(s).length} 個` : `${k ? '接著認' : '先認'} ${batch(s).length} 個`}</button></div>${rows(s.ws)}`;
  $('[data-one]', root).onclick = () => go('wquiz', { id });
  wire(root, s.ws);
});

// ---------- 一輪 ----------
const home = w => SETS().find(s => s.ws.includes(w));
// 錯的選項：先拿這一輪別的字，再拿同一組的。中文一樣、念法一樣、意思太近的（w.no）不能放在一起
export function others(w, ws) {
  const s = home(w), k = kanaOf(w.t), no = new Set((w.no || []).map(i => s.ws[i])), zs = z => z.split(/[、（）]/).filter(Boolean), mine = zs(w.zh), out = [];
  for (const x of [...shuffle(ws), ...shuffle(s.ws), ...shuffle(SETS().flatMap(y => y.ws))]) {
    if (x === w || no.has(x) || kanaOf(x.t) === k || zs(x.zh).some(z => mine.includes(z)) || out.some(y => y.zh === x.zh || y.t === x.t || kanaOf(y.t) === kanaOf(x.t))) continue;
    out.push(x);
    if (out.length === 3) break;
  }
  return out;
}
view('wquiz', (root, { id, rev }) => {
  if (!C().x) return load(root);
  const at = new Map(SETS().flatMap(s => s.ws).map(w => [w.i, w])), s = SETS().find(x => x.id === id), ws = rev ? dueIds().map(i => at.get(i)).filter(Boolean).slice(0, REV) : batch(s);
  const bar = n => `<div class="hd"><button class="ic" data-back aria-label="離開">${ico('x')}</button><div class="bar"><i style="width:${n}%"></i></div><span class="ic"></span></div>`;
  root.classList.add('full', 'ls');
  (async () => {
    root.innerHTML = bar(0) + '<div class="box"></div>';
    preload(ws.map(w => url(w.a)));
    if (!rev) {                                                            // 先看一遍，看幾次都可以
      const d = scr($('.box', root), `先看一遍，點一個就念給你聽`, rows(ws), `<div class="stack"><button class="cta" data-a="go">看好了，考考我</button><button class="lk" data-all>從頭念一次給我聽</button></div>`, 'exam');
      wire(d, ws);
      const all = $('[data-all]', d);
      let on = false;
      all.onclick = async () => {
        if (on) { on = false; return stop(); }                             // 剛好在兩個字中間按，也要停
        on = true;
        all.textContent = '停';
        for (const [i, w] of ws.entries()) {
          const b = $$('.wr', d)[i];
          b.classList.add('at');
          b.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
          const ok = await say(w);
          b.classList.remove('at');
          if (!ok || !on) break;
          await wait(420);
          if (!on || !d.isConnected) break;
        }
        on = false;
        all.textContent = '從頭念一次給我聽';
      };
      if (await choose(d) === null) return;
      stop();
    }
    // 出題：第一次看字選中文；第二次聽聲音選中文、看中文選字輪流。上過課的、快忘的只考一次
    const ear = w => !/～/.test(w.t) && long(kanaOf(w.t)) > 1, first = shuffle(ws).map((w, i) => ({ w, k: times(w) && i % 2 && ear(w) ? 'ear' : 'see' })), second = shuffle(ws.filter(w => !rev && times(w) < 1)).map((w, i) => ({ w, k: i % 2 && ear(w) ? 'ear' : 'pick' }));
    const Q = [...first, ...second], miss = new Set();
    let right = 0, total = 0;
    for (let n = 0; n < Q.length; n++) {
      const q = Q[n], r = await ask($('.box', root), q, ws, Q[n + 1]);
      if (r === null) return;
      $('.bar i', root).style.width = `${100 * (n + 1) / Q.length}%`;
      if (!q.again) { total++; if (r) right++; }
      if (!r) { miss.add(q.w); Q.splice(Math.min(Q.length, n + 4), 0, { w: q.w, k: 'see', again: true }); }      // 錯的隔幾題再考一次
    }
    stop();
    const got = ws.filter(knows).length, d = dueIds().length, nx = rev ? SETS().find(x => known(x) < x.ws.length) : known(s) < s.ws.length ? s : SETS()[SETS().indexOf(s) + 1] || SETS().find(x => known(x) < x.ws.length);
    root.innerHTML = bar(100) + `<div class="scr in"><div class="res"><div class="kou on"></div><h1>${right === total ? `${total} 題全對` : `${total} 題，對了 ${right} 題`}</h1><p>${rev ? `${ws.length} 個裡，${got} 個還記得。${got < ws.length ? '忘掉的會回到還沒會的那邊，再認一次。' : '會隔久一點才再考你。'}` : `這 ${ws.length} 個，會了 ${got} 個。「${esc(s.t)}」一共會 ${known(s)}／${s.ws.length} 個。${got < ws.length ? '還沒會的，下一輪先出來。' : ''}`}</p></div>
      ${miss.size ? `<h2 class="sec">這幾個再看一眼</h2>${rows([...miss])}` : ''}
      <div class="foot stick"><div class="stack">${rev && d ? `<button class="cta" data-a="rev">再複習 ${Math.min(d, REV)} 個</button>` : nx ? `<button class="cta" data-a="one">${nx === s ? '接著認' : '認'} ${batch(nx).length} 個${nx === s ? '' : `：${esc(nx.t)}`}</button>` : ''}<button class="${nx || d ? 'lk' : 'cta'}" data-a="up">先到這裡</button></div></div></div>`;
    wire(root, [...miss]);
    const a = await choose(root);
    if (a === 'rev') go('wquiz', { rev: 1 }, { replace: true }); else if (a === 'one') go('wquiz', { id: nx.id }, { replace: true }); else if (a) back();
  })();
});
// 考一題。回傳對不對；離開是 null
async function ask(box, { w, k }, ws, nxt) {
  const o = shuffle([w, ...others(w, ws)]), pick = k === 'pick', wide = o.some(x => pick ? long(x.t) > 5 : x.zh.length > 7);
  expect(String(o.indexOf(w)));
  const d = scr(box, { see: '這是什麼意思？', ear: '聽到的是什麼意思？', pick: '日文是哪一個？' }[k], `<div class="exb wq" data-no="x5">${k === 'ear' ? `<button class="wave" data-re aria-label="再放一次">${ico('play')}</button>` : pick ? `<p class="kbig zi" style="--n:${w.zh.length}">${zhHtml(w.zh)}</p>` : `<p class="kbig w" lang="ja" style="--n:${long(w.t)}">${rubyHtml(w.t)}</p>`}<div class="opts ka wo${wide ? '' : ' two'}">${o.map((x, j) => `<button data-a="${j}">${pick ? ja(x.t) : esc(x.zh)}</button>`).join('')}</div><div class="wa"></div></div>`, '<div class="stack"><button class="lk" data-a="skip">不知道，看答案</button></div>', 'exam');
  if (k === 'ear') { $('.wave', d).onclick = () => say(w); wait(300).then(() => { if (d.isConnected && !$('.wa', d).innerHTML) say(w); }); }
  if (nxt) preload([url(nxt.w.a)]);
  const a = await choose(d);
  if (a === null) return null;
  const x = o[+a], ok = x === w;
  mark(w, ok);
  $$('.wo button', d).forEach((b, j) => { b.disabled = true; b.className = o[j] === w ? 'yes' : j === +a ? 'nope' : 'gone'; });
  $('.wo', d).classList.remove('two');
  setTag(d, ok ? '對了' : a === 'skip' ? '是這個' : '不是這個', ok ? 'g' : '');
  $('.wa', d).innerHTML = `<div class="wt"><button data-w aria-label="念這個字">${ico('play')}<span>${ja(w.t)}<small>${esc(w.r)}</small></span><em>${zhHtml(w.zh)}</em></button></div>${x && !ok ? `<p class="note">你選的 ${ja(x.t)} 是「${esc(x.zh)}」</p>` : ''}${about(w)}`;
  $('.kbig,.wave', d).remove();
  $('.mid', d).scrollTop = 0;
  if (w.x) { preload([url(w.x.a)]); $('[data-x]', d).onclick = () => play(url(w.x.a), { rate: st().set.rate }); }
  $('[data-w]', d).onclick = () => say(w);
  setFoot(d, '<div class="stack"><button class="cta" data-a="next">下一個</button></div>');
  say(w);
  return await choose(d) === null ? null : ok;
}
