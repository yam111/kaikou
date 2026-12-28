// 讀故事、讀文章：一本書十二話（文章叫篇），一話五、六頁。先認幾個新的字 → 一頁一頁聽著讀 → 回答幾題 → 記住一個講法 →（想的話）把故事講一遍。
// 跟上課不一樣的地方：不用開口，可以往前翻；不懂的字點一下，中文就跳出來（每一句的每個字，打包的時候就查好了，tools/story.py）。
// 一頁念完就停在那裡，按了才翻頁。目錄、認新字、一頁、一題，聽短劇（show.js）也用這裡的。
import { $, $$, C, ico, pic, head, esc, wait, shuffle, choose, speak, stop, url, follow, hearBtns, btns, item, tales } from './ui.js';
import { st, my, level, save, plant } from './store.js';
import { view, go, back } from './nav.js';
import { chips, para, line as line0, rubyHtml, zh as zhHtml } from './text.js';
import { play, preload } from './voice.js';
import { runSteps, scr, setTag, setFoot, next, expect, plainLine } from './lesson.js';
import { ill, load } from './ill.js';
import { fetching, pt, total } from './path.js';
import { learnt } from './steps.js';
import { hold } from './fit.js';

export const line = (lang, x, o) => line0(lang, x, { nb: true, ...o });     // 日文照一段一段換行
const L = () => st().lang;
// 第幾話：在那一本裡排第幾個（故事 601～612，文章 613～624）
export const EP = no => { const b = bookOf(no); return b ? b.list.findIndex(e => e.no === no) + 1 : no % 100; };
export const bookOf = no => [...C().story, ...C().show].find(b => b.list.some(e => e.no === no));
export const epOf = no => bookOf(no)?.list.find(e => e.no === no), after = no => { const l = bookOf(no).list; return l[l.findIndex(x => x.no === no) + 1]; };      // 下一話
const endOf = no => !!my().lv[no]?.end;
// 故事一個叫「話」，文章一個叫「篇」；其他講法也跟著換
const SAY = { 話: { it: '故事', tell: '把故事講一遍', again: '再把故事講一遍', open: '讀故事' }, 篇: { it: '文章', tell: '講給別人聽', again: '再講給別人聽一次', open: '讀文章' } };
export const U = no => bookOf(no)?.u || '話';
export const sayOf = u => SAY[u || '話'];
// 這本書現在該讀哪一話：讀到一半的、還沒讀的第一話；全部讀完是空的
export const nextEp = b => b.list.find(e => my().lv[e.no]?.at && !endOf(e.no)) || b.list.find(e => !endOf(e.no));

// ---------- 目錄 ----------
// 讀故事、聽短劇長得一樣：封面、接著讀哪一話、（短劇）這些人是誰、每一話。to：點了去哪一頁
function shelf(root, b, { title, u, v, to }) {
  const nx = nextEp(b), mid = nx && my().lv[nx.no]?.at;
  root.innerHTML = `${head(title)}
    <section class="bk">${ill(b.pic, 'pl')}<h1>${esc(b.zh)}</h1>${line(L(), b, { zh: false })}<p>${zhHtml(b.sub)}</p>
      <button class="cta" data-no="${(nx || b.list[0]).no}">${nx ? `${mid ? `接著${v}` : endOf(b.list[0].no) ? v : '從'}第 ${EP(nx.no)} ${u}${mid || endOf(b.list[0].no) ? `：${esc(nx.zh)}` : `開始${v}`}` : `從頭再${v}一次`}</button></section>
    ${b.who ? `<h3 class="sec3">這些人是誰</h3><div class="whos">${b.who.map(w => `<div>${ill(w.pic, 'av')}<b>${esc(w.zh)}</b><small>${esc(w.sub)}</small></div>`).join('')}</div>` : ''}
    ${b.lvs.map(([n, t]) => `<h3 class="sec3">${esc(t)}</h3><div class="path scn2 eps">${b.list.filter(e => e.lv === n).map(e => { const ok = endOf(e.no); return `<button data-no="${e.no}" class="${ok ? 'ok' : e === nx ? 'now' : ''}"><i>${ok ? ico('ok') : ''}</i><span><b>${EP(e.no)}　${esc(e.zh)}</b><small>${zhHtml(e.sum)}</small></span>${ill(e.pic, 'tiny')}</button>`; }).join('')}</div>`).join('')}`;
  root.onclick = e => { const x = e.target.closest('[data-no]'); if (x) go(to, { no: +x.dataset.no }); };
}
view('book', (root, { i = 0 }) => { const b = C().story[i], u = b.u || '話'; shelf(root, b, { title: sayOf(u).open, u, v: '讀', to: 'tale' }); });
view('show', (root, { i = 0 }) => shelf(root, C().show[i], { title: '聽短劇', u: '集', v: '聽', to: 'play' }));

// ---------- 一話 ----------
// 這一話有幾個不同的字、他學過幾個（上過的課、走過的場合、讀過的故事）。s.toks 一個字一組，裡面是那個字的各種樣子
export function known(s) {
  const K = learnt();
  return [s.toks.filter(t => t.some(w => K.has(w))).length, s.toks.length];
}
let zhOn = false;                                                          // 「看中文」開著沒：翻頁還是一樣，換一話就關掉

view('tale', (root, { no }) => {
  const d = C(), e = epOf(no), u = U(no), W = sayOf(u);
  if (!d.sby[no]) return fetching(root, () => tales('s'), `正在下載${W.it}`);
  const s = d.sby[no], lv = level(no), own = s.word, c0 = { own, dict: d.dict, no, noun: true };
  const steps = [{ k: 'words' }, ...s.pages.map((p, i) => ({ k: 'page', p, i })), ...s.asks.map((q, i) => ({ k: 'ask', q, i })), { k: 'keep' }];
  let right = 0;                                                           // 第一次就選對的有幾題
  const tried = new Set();
  root.classList.add('full', 'ls');
  zhOn = false;
  (async () => {
    const mid = lv.at && !lv.end, [n, all] = known(s), few = n / all < .35, lk = (a, t) => `<button class="lk" data-a="${a}">${t}</button>`;
    root.innerHTML = `<div class="hd"><button class="ic" data-back aria-label="離開">${ico('x')}</button><span class="sp"></span><span class="ic"></span></div>
      <div class="scr in cov"><div class="tag">第 ${EP(no)} ${u}</div><div class="mid">${ill(e.pic, 'pl')}<h1 class="big">${esc(s.title.zh)}</h1>${line(L(), s.title, { zh: false })}<p class="say">${zhHtml(s.sum)}</p>${s.src ? `<p class="note src">${zhHtml(s.src)}</p>` : ''}
        <p class="note">這一${u}有 ${all} 個不同的字，你學過 ${n} 個。${few ? '還不熟沒關係，' : ''}不會的點一下，中文就跳出來。</p>${few && !my().lv[110]?.end ? '<p class="note">想輕鬆一點，先上「從零開始」再來讀，會順很多。</p>' : ''}</div>
      <div class="foot"><div class="stack"><button class="cta" data-a="go">${mid ? '接著上次讀' : lv.end ? '再讀一次' : '開始讀'}</button>${mid ? lk('top', '從頭讀') : lv.end ? lk('tell', W.tell) : ''}</div></div></div>`;
    load(s.pages.map(p => p.pic).filter(Boolean));                         // 這一話的圖一次抓好
    preload([s.title, ...s.new].map(x => url(x.a[0])));
    if (!st().set.hush) wait(450).then(() => { const b = $('.cov .ln', root); if (b) speak(s.title, { v: 0, box: b }); });
    const a = await choose(root);
    if (a === null) return;
    stop();
    if (a === 'tell') return tell();
    root.innerHTML = `<div class="hd"><button class="ic" data-back aria-label="離開">${ico('x')}</button><div class="bar"><i></i></div>${loud()}</div><div class="box"></div>`;
    root.querySelector('.hd').onclick = ev => { if (ev.target.closest('[data-loud]')) flip(root); };
    const box = $('.box', root), bar = $('.bar i', root);
    for (let i = a === 'top' || lv.end ? 0 : Math.min(lv.at || 0, steps.length - 1); i < steps.length;) {
      bar.style.width = `${100 * i / steps.length}%`;
      if (!lv.end) { lv.at = i; save(); }
      const r = await STEP[steps[i].k](box, steps[i], i);
      if (r === null || !root.isConnected) return;
      stop();
      i = r === 'prev' ? Math.max(0, i - 1) : i + 1;
    }
    done();
  })();

  const STEP = {
    words(box) { preload(s.pages[0].x.filter(x => x.a).map(x => url(x.a[0]))); return words(box, s, '開始讀'); },
    page: (box, x, at) => page(box, s, x.p, x.i, at),
    ask: (box, x) => ask(box, s, x.q, x.i, (first, ok) => { if (first && !tried.has(x.i)) { tried.add(x.i); if (ok) right++; } }),
    keep: box => keep(box, s),
  };

  // 讀完了：答對幾題、這一話的新字，再來可以把故事講一遍
  function done() {
    lv.end ||= Date.now();
    delete lv.at;
    save();
    const nx = after(no), told = lv.told, q = s.asks.length;
    root.innerHTML = `<div class="hd"><button class="ic" data-back aria-label="離開">${ico('x')}</button><span class="sp"></span><span class="ic"></span></div>
      <div class="scr in"><div class="res"><div class="kou on"></div><h1>第 ${EP(no)} ${u}讀完了</h1><p>${tried.size < q ? '' : right === q ? `${q} 題都一次就答對` : right ? `${q} 題，一次就答對 ${right} 題` : '題目都看過了，再讀一次會更清楚'}</p></div>
      <div class="keep"><small>記住這件事</small><b>${esc(s.tip.title)}</b><p>${esc(s.tip.text)}</p></div>
      <h2 class="sec">這一${u}的新字</h2><div class="mine">${s.new.map(x => `<div class="it tw">${plainLine(x)}<b>${esc(x.zh)}</b>${btns(x)}</div>`).join('')}</div>
      <div class="foot stick"><div class="stack">${told && nx ? '' : `<button class="cta" data-a="tell">${W.tell}（${s.say.length} 句）</button>`}${nx ? `<button class="${told ? 'cta' : 'sub'}" data-a="next">下一${u}：${esc(nx.zh)}</button>` : ''}${told && nx ? `<button class="sub" data-a="tell">${W.again}</button>` : ''}<button class="lk" data-a="up">先到這裡</button></div></div></div>`;
    choose(root).then(a => { if (a === 'tell') tell(); else if (a === 'next') go('tale', { no: nx.no }, { replace: true }); else if (a) back(); });
  }

  // 把故事講一遍：五句話，一句一句念熟、蓋起來再講。講過的會回到「複習」
  async function tell() {
    const S = s.say.map((x, i, all) => ({ ...x, k: 'join', cue: '', art: x.pic, note: `第 ${i + 1} 句，共 ${all.length} 句` })), c = { ...c0 };
    if (await runSteps(root, S, c) === null) return;
    lv.told = Date.now();
    s.say.forEach((x, i) => {
      const id = `r:${no}:${i}`, p = c.pts?.get(x.t);
      plant(id);
      if (p !== undefined) my().item[id].p = p;
    });
    save();
    const nx = after(no), t = total(c, s.say);
    root.innerHTML = `<div class="hd"><button class="ic" data-back aria-label="離開">${ico('x')}</button><span class="sp"></span><span class="ic"></span></div>
      <div class="scr in"><div class="res"><div class="kou on"></div><h1>第 ${EP(no)} ${u}，你${c.tl?.size && !c.pts?.size ? '排得出來' : '講得出來'}了</h1><p>${t ? `${t}。` : ''}這幾句明天會回來考你。</p></div>
      <div class="mine">${s.say.map(x => { const cs = chips(L(), x, own, C().dict); return item(x, cs, ill(x.pic, 'tiny'), pt(c, x)); }).join('')}</div>
      <div class="foot stick"><div class="stack">${nx ? `<button class="cta" data-a="next">下一${u}：${esc(nx.zh)}</button>` : '<button class="cta" data-a="up">回目錄</button>'}<button class="lk" data-a="up">先到這裡</button></div></div></div>`;
    const a = await choose(root);
    if (a === 'next') go('tale', { no: nx.no }, { replace: true }); else if (a) back();
  }
});

// ---------- 先認新字、記住一個講法 ----------
const auto = s => !!s.mix || !st().set.hush;                               // 短劇（有 mix 的）本來就是用聽的，不管那顆「自己讀」
// 先認這一話的新字：一次列出來，從頭念一遍，點哪個念哪個
export async function words(box, s, go) {
  const it = s.new, d = scr(box, '先認這幾個字', `<div class="rows">${it.map((x, i) => `<button class="nw" data-i="${i}">${plainLine(x)}<span class="mz"><b>${esc(x.zh)}</b>${x.note ? `<small>${esc(x.note)}</small>` : ''}</span>${ico('play')}</button>`).join('')}</div>`, next(go), 'list tnew'), all = $$('.nw', d);
  const one = async i => { all.forEach((b, j) => b.classList.toggle('on', i === j)); const ok = await speak(it[i], { v: 0 }); all[i].classList.remove('on'); return ok; };
  let on = auto(s);
  d.addEventListener('click', ev => { const b = ev.target.closest('.nw'); if (b) { on = false; one(+b.dataset.i); } });
  (async () => { await wait(450); for (let i = 0; i < it.length && on && d.isConnected; i++) { if (!await one(i)) return; await wait(300); } })();
  const a = await choose(d);
  on = false;
  return a;
}
export function keep(box, s) {
  const t = s.tip, d = scr(box, '記住這件事', `<div class="pic sm">${pic('lightbulb')}</div>${para('ask', t.title)}${para('say', t.text)}<div class="hl big1">${line(L(), t)}</div>${hearBtns(t)}`, next('知道了'));
  if (auto(s)) speak(t, { v: 0 });
  return choose(d);
}

// ---------- 念給我聽／自己讀 ----------
// 右上角那顆：關掉就不會一翻頁就念出來（旁邊有人、沒戴耳機的時候），要聽還是可以按
const face = () => (st().set.hush ? `${ico('hush')}自己讀` : `${ico('play')}念給我聽`);
const loud = () => `<button class="mode" data-loud aria-pressed="${!st().set.hush}">${face()}</button>`;
function flip(root) {
  st().set.hush = !st().set.hush;
  save();
  const b = $('[data-loud]', root);
  b.innerHTML = face();
  b.setAttribute('aria-pressed', !st().set.hush);
  $('.scr', root)?.dispatchEvent(new CustomEvent('kk-loud'));
}

// ---------- 故事的一頁 ----------
// 打開就從第一句念起，念到哪一句、哪個字就亮到哪；點一個字：聲音停住，字的中文跳出來，整句的中文在下面。
// 回傳 next、prev；離開是 null。at：前面有沒有得翻回去；go：最後一頁那顆按鈕寫什麼
export async function page(box, s, p, i, at, go = '讀完了，考考我') {
  const X = p.x, says = X.map((x, k) => k).filter(k => X[k].a), art = U(s.no) === '篇', who = s.mix || s.lv < 3 || art;
  // 紙上寫的、只給看的：「　」隔開的一截一截，「／」是換行
  const slip = x => { const cut = (t, f) => t.split('／').map(r => `<span class="lr">${r.split('　').map(y => `<span class="ph">${f(y)}</span>`).join(' ')}</span>`).join(''); return `<div class="ln" data-lang="${L()}"><p class="fo" lang="${L()}">${cut(x.t, L() === 'ja' ? rubyHtml : esc)}</p><p class="zh">${cut(x.zh, esc)}</p></div>`; };
  // 文章裡同一個人連著講好幾句，名字寫一次就好
  const one = (x, k) => `<div class="sn${x.sfx ? ' sfx' : x.paper && !(p.on && x.paper === 1) ? ' slip' : x.who ? ' said' : ''}${x.h ? ' h' : ''}${x.n ? ' st' : ''}${p.on && x.paper === 1 ? ' only' : ''}" data-k="${k}"${x.n ? ` data-n="${x.n}"` : ''}>${x.who && who && !(art && X[k - 1]?.who === x.who) ? `<small class="by">${s.face ? ill(s.face[x.who], 'av') : ''}${esc(s.cast[x.who] || x.who)}</small>` : ''}${x.a ? line(L(), x) : slip(x)}${x.f ? `<p class="fst">聽起來像 <b lang="${L()}">${esc(x.f)}</b></p>` : ''}</div>`;
  const d = scr(box, '', `${p.on ? '' : ill(p.pic, 'pl')}<div class="tx${art ? ' art' : ''}${zhOn ? ' zh1' : ''}${p.on ? ` sheet ${p.on}` : ''}">${X.map(one).join('')}</div>`,
    `<div class="pick1" hidden></div><div class="ctl"><button data-c="play"></button><button data-c="slow" aria-pressed="${!!st().set.slowly}">${ico('slow')}慢一點</button><button data-c="zh" aria-pressed="${zhOn}">${ico('zh')}看中文</button></div><div class="two">${at ? '<button class="sub" data-a="prev">上一頁</button>' : ''}<button class="cta" data-a="next">${i + 1 < s.pages.length ? '下一頁' : go}</button></div>`, 'tale'), m = $('.mid', d), tx = $('.tx', d), els = $$('.sn', d), pl = $('[data-c=play]', d), pick = $('.pick1', d);
  $('.tag', d).remove();
  let run = 0, on = false, now = 0, hand = false;                          // now：念到 says 的第幾個；hand：他自己捲過，就不要再把畫面拉走
  for (const n of ['touchmove', 'wheel']) m.addEventListener(n, () => { hand = true; }, { passive: true });
  const btn = () => { pl.innerHTML = on ? `${ico('pause')}先停` : `${ico('play')}${now && now < says.length ? '接著聽' : now ? '再聽一次' : '聽這一頁'}`; tx.classList.toggle('run', on); if (!on) els.forEach(e => e.classList.remove('now')); };
  const halt = () => { run++; on = false; stop(); btn(); };
  const say = (k, rate) => play(url(X[k].a[0]), { rate: rate * st().set.rate, onProg: follow(els[k]) });      // 念一句，字跟著亮
  const speed = () => (st().set.slowly ? .75 : 1), tip = () => $('.tipin', pick);
  async function read() {
    const me = ++run;
    if (now >= says.length) { now = 0; if (!hand) m.scrollTo({ top: 0, behavior: 'smooth' }); }
    on = true;
    hand = false;
    if (!tip()) pick.hidden = true;
    btn();
    for (; now < says.length; now++) {
      const k = says[now];
      els.forEach((e, j) => e.classList.toggle('now', j === k));
      if (!hand) els[k].scrollIntoView({ block: 'nearest', behavior: 'smooth' });
      const ok = await say(k, speed());
      if (me !== run) return;
      if (!ok || !d.isConnected) { on = false; btn(); return; }
      await wait(X[k].who || X[k + 1]?.who ? 420 : 300);
      if (me !== run) return;
    }
    on = false;
    btn();
  }
  // 點到的那一句：整句中文、再聽、慢
  function look(k) {
    const x = X[k];
    if (!x.a) return;
    halt();
    now = says.indexOf(k);
    btn();
    hold(d);                                                               // 下面多一排，圖不要縮、字不要跳
    const y = els[k].getBoundingClientRect().top;
    pick.hidden = false;
    pick.innerHTML = `<p>${zhHtml(x.zh)}</p><button data-c="one" data-k="${k}">${ico('play')}這句</button><button data-c="low" data-k="${k}">慢</button>`;
    els.forEach((e, j) => e.classList.toggle('sel', j === k));
    m.scrollTop += els[k].getBoundingClientRect().top - y;                 // 下面多了一排，字不要跳走
    els[k].scrollIntoView({ block: 'nearest' });
    if (!st().seen.dot) { st().seen.dot = 1; save(); }
  }
  d.addEventListener('click', ev => {
    const b = ev.target.closest('[data-c]'), w = ev.target.closest('.sn');
    if (b) {
      const k = b.dataset.c;
      if (k === 'play') { if (on) halt(); else read(); } else if (k === 'slow') {
        st().set.slowly = !st().set.slowly;
        save();
        b.setAttribute('aria-pressed', st().set.slowly);
        if (on) { stop(); read(); }                                        // 正在念的那句，用新的速度重念
      } else if (k === 'zh') { hold(d); zhOn = !zhOn; b.setAttribute('aria-pressed', zhOn); tx.classList.toggle('zh1', zhOn); m.dispatchEvent(new Event('scroll')); } else { const j = +b.dataset.k; run++; on = false; btn(); els.forEach((e, q) => e.classList.toggle('now', q === j)); say(j, k === 'low' ? .68 : speed()).then(() => els[j]?.classList.remove('now')); }
      return;
    }
    if (w && !ev.target.closest('.w.at')) look(+w.dataset.k);
  });
  d.addEventListener('kk-loud', () => { if (!auto(s)) halt(); else if (!on) read(); });
  btn();
  if (!i && !st().seen.dot) { pick.hidden = false; pick.innerHTML = '<p class="tipin">不懂的字，點一下看中文</p>'; }
  const nx = s.pages[i + 1];
  preload([...X, ...(nx?.x || s.asks)].filter(x => x.a).map(x => url(x.a[0])));
  if (auto(s)) wait(500).then(() => { if (d.isConnected && !run) read(); });
  const a = await choose(d);
  run++;
  return a;
}

// ---------- 一題 ----------
// 選錯了：那一個劃掉，把故事裡寫的那一句找出來給他看、念給他聽，可以一直選到對。選對了停在結果
export async function ask(box, s, q, i, mark) {
  const [pg, sn] = q.at, src = s.pages[pg].x[sn], fo = !!q.t, opts = shuffle(q.opts.map((o, j) => ({ ...o, ok: !j })));
  const show = !!s.mix, proof = zh => `<div class="proof hl"><small>${show ? `${ill(s.face[src.who], 'av')}${esc(s.cast[src.who])}講的` : `第 ${pg + 1} 頁寫的`}</small>${line(L(), src, { zh })}${src.a ? hearBtns(src) : ''}</div>`;
  let first = true;
  expect('ok');
  const d = scr(box, `第 ${i + 1} 題，共 ${s.asks.length} 題`, `${fo ? `<div class="qf hl">${line(L(), q, { zh: false })}<p class="lit" hidden>${esc(q.zh)}</p></div>` : para('ask', q.zh)}<div class="opts pick say">${opts.map((o, j) => `<button data-a="${o.ok ? 'ok' : j}">${o.t ? `${plainLine(o)}<em class="lit" hidden>${esc(o.zh)}</em>` : esc(o.zh)}</button>`).join('')}</div><div class="hintp"></div>`,
    `<div class="stack">${fo ? '<button class="lk" data-a="zh">看不懂？顯示中文</button>' : ''}<button class="lk" data-a="prev">${i ? '回上一題' : show ? '回去再聽一次' : `翻回去看${sayOf(U(s.no)).it}`}</button></div>`, 'askp');
  preload([q, ...q.opts, src, ...(s.asks[i + 1] ? [s.asks[i + 1]] : [])].filter(x => x.a).map(x => url(x.a[0])));
  if (fo && !st().set.hush) wait(300).then(() => { if (d.isConnected) speak(q, { v: 0 }); });
  for (;;) {
    const a = await choose(d);
    if (a === null || a === 'prev') return a;
    if (a === 'zh') { $$('.lit', d).forEach(e => { e.hidden = false; }); $('[data-a=zh]', d).hidden = true; continue; }
    mark(first, a === 'ok');
    if (a === 'ok') break;
    first = false;
    const b = $(`.pick [data-a="${a}"]`, d);
    b.classList.add('nope');
    b.disabled = true;
    setTag(d, show ? '不是這個，剛剛是這樣講的' : `不是這個，${sayOf(U(s.no)).it}裡是這樣寫的`);
    $('.hintp', d).innerHTML = proof(false);
    $('.hintp', d).scrollIntoView({ block: 'nearest', behavior: 'smooth' });
    if (src.a) speak(src, { v: 0 });
  }
  stop();
  const o = q.opts[0], e = scr(box, first ? '答對了' : '是這個', `${fo ? `<div class="qf">${line(L(), q)}</div>` : para('ask', q.zh)}<div class="opts say"><button class="yes${o.t ? '' : ' c'}" disabled>${o.t ? `${plainLine(o)}<em class="lit">${esc(o.zh)}</em>` : esc(o.zh)}</button></div>${proof(true)}`, next(i + 1 < s.asks.length ? '下一題' : '下一步'), 'askp');
  if (first) $('.tag', e).classList.add('g');
  if (o.a || src.a) speak(o.a ? o : src, { v: 0 });
  return choose(e);
}
