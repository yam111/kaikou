// 聽短劇：一齣十二集，一集不到一分半，用平常講話的速度演。
// 走法：先認幾個字 → 不看字聽一次 → 猜兩題 → 「講快會變成這樣」一個一個拆 → 看著字聽 → 不看字再聽一次 → 答四題 → 記住一個講法 →（想的話）挑一個人跟著演。
// 整集是一個聲音檔（人聲、背景、音效都混好了，tools/mix.py）；s.mix.tl 記著第幾秒是哪一句，靠它知道現在誰在講話。
// 每一步都停住等他按。沒聽出來也可以一直往下，後面每一句都會拆開來看。
import { $, $$, C, ico, head, esc, wait, shuffle, choose, speak, stop, url, btns, tales, WHOM } from './ui.js';
import { st, my, level, save, plant } from './store.js';
import { view, go, back } from './nav.js';
import { para, rubyHtml, zh as zhHtml } from './text.js';
import { play, preload } from './voice.js';
import { runSteps, scr, setTag, setFoot, next, expect, plainLine, DO, wave, see } from './lesson.js';
import { ill, load } from './ill.js';
import { fetching, total } from './path.js';
import { line, EP, epOf, after, known, words, keep, page, ask } from './story.js';

const L = () => st().lang, FO = t => (L() === 'ja' ? rubyHtml(t) : esc(t));
const face = (s, w) => ill(s.face[w], 'av');
// 教的是哪一種講法：[標題, 完整的那句叫什麼, 這種講法叫什麼]
const KIND = { '': ['講快會變成這樣', '分開講', '講快'], 口語: ['朋友之間常這樣講', '一般講法', '口語'], 熟人: ['跟熟人會這樣講', '客氣一點', '對熟人'], 客氣: ['廣播、店員會換成客氣的字', '平常講', '廣播'], 新聞: ['新聞常用的話', '', '新聞'] };
// 說明裡的日文，上面標念法：{見てる|miteru}（打包的時候就標好了。前後的引號、標點跟它綁在一起，不會掉到下一行）
const noted = t => `<p class="say nt">${t.split(/([「『（]*\{[^}]+\}[，。？！、：；」』）…]*)/).map(p => { const m = /^([^{]*)\{(.+)\|(.+)\}(.*)$/.exec(p); return m ? `<span class="nb">${m[1]}<ruby class="jr" lang="ja">${esc(m[2])}<rt>${esc(m[3])}</rt></ruby>${m[4]}</span>${m[4] ? '<wbr>' : ''}` : zhHtml(p); }).join('')}</p>`;

view('play', (root, { no }) => {
  const e = epOf(no);
  if (!C().sby[no]) return fetching(root, () => tales('t'), '正在下載短劇');
  const s = C().sby[no], lv = level(no), first = s.asks.filter(q => q.first);
  const steps = [{ k: 'words' }, { k: 'watch', n: 1 }, ...first.map((q, i) => ({ k: 'guess', q, i })),
    ...s.fast.flatMap((f, i) => [{ k: 'fast', f, i }, ...f.ex.slice(1).map((x, j, all) => ({ k: 'catch', f, x, last: j === all.length - 1 && i === s.fast.length - 1 }))]),
    ...s.pages.map((p, i) => ({ k: 'page', p, i })), { k: 'watch', n: 2 }, ...s.asks.map((q, i) => ({ k: 'ask', q, i })), { k: 'keep' }];
  let right = 0, same = 0;                                                 // 最後那四題，一次就答對幾題；其中先猜過的那幾題對幾題
  const tried = new Set(), pics = s.pages.reduce((a, p) => [...a, p.pic || a[a.length - 1] || ''], []);      // 沒寫圖的那一頁：跟前一頁同一個地方
  root.classList.add('full', 'ls');
  (async () => {
    const mid = lv.at && !lv.end, [n, all] = known(s), lk = (a, t) => `<button class="lk" data-a="${a}">${t}</button>`;
    root.innerHTML = `<div class="hd"><button class="ic" data-back aria-label="離開">${ico('x')}</button><span class="sp"></span><span class="ic"></span></div>
      <div class="scr in cov"><div class="tag">第 ${EP(no)} 集</div><div class="mid">${ill(e.pic, 'pl')}<h1 class="big">${esc(s.title.zh)}</h1>${line(L(), s.title, { zh: false })}<p class="say">${zhHtml(s.sum)}</p>
        <p class="note">照平常講話的速度演，第一次聽不懂很正常，聽完會一句一句拆給你看。${n / all < .35 && !my().lv[110]?.end ? '想輕鬆一點，先上「從零開始」再來，會順很多。' : `這一集有 ${all} 個不同的字，你學過 ${n} 個。`}</p></div>
      <div class="foot"><div class="stack"><button class="cta" data-a="go">${mid ? '接著上次' : lv.end ? '再聽一次' : '開始'}</button>${mid ? lk('top', '從頭開始') : lv.end ? lk('act', '跟著演') : ''}</div></div></div>`;
    load([...pics, ...Object.values(s.face)].filter(Boolean));
    preload([s.title, ...s.new].map(x => url(x.a[0])).concat(url(s.mix.a)));
    wait(450).then(() => { const b = $('.cov .ln', root); if (b) speak(s.title, { v: 0, box: b }); });
    const a = await choose(root);
    if (a === null) return;
    stop();
    if (a === 'act') return act();
    root.innerHTML = `<div class="hd"><button class="ic" data-back aria-label="離開">${ico('x')}</button><div class="bar"><i></i></div><span class="ic"></span></div><div class="box"></div>`;
    const box = $('.box', root), bar = $('.bar i', root);
    if (a === 'top' || !mid) delete lv.g;
    for (let i = a === 'top' || lv.end ? 0 : Math.min(lv.at || 0, steps.length - 1); i < steps.length;) {
      bar.style.width = `${100 * i / steps.length}%`;
      if (!lv.end) { lv.at = i; save(); }
      const r = await STEP[steps[i].k](box, steps[i]);
      if (r === null || !root.isConnected) return;
      stop();
      i = r === 'prev' ? Math.max(0, i - 1) : i + 1;
    }
    done();
  })();

  const STEP = {
    words: box => words(box, s, '認完了，開始聽'),
    watch: (box, x) => watch(box, s, pics, x.n),
    guess: (box, x) => guess(box, x.q, x.i, first.length, r => { (lv.g ||= [])[x.i] = r; save(); }),
    fast: (box, x) => fast(box, x.f, x.i, s.fast.length),
    catch: async (box, x) => (await DO.catch(box, { ...x.x, f: x.f, go: x.last ? '看著字聽' : '下一步' }, {})) && 'next',
    page: (box, x) => page(box, s, x.p, x.i, x.i, '不看字，再聽一次'),
    ask: (box, x) => ask(box, s, x.q, x.i, (one, ok) => { if (one && !tried.has(x.i)) { tried.add(x.i); if (ok) { right++; if (x.q.first) same++; } } }),
    keep: box => keep(box, s),
  };

  // 聽完了：猜的時候對幾題、現在對幾題，這一集的講法列一遍
  function done() {
    lv.end ||= Date.now();
    delete lv.at;
    s.fast.forEach((f, i) => plant(`f:${no}:${i}`));                       // 隔天回來聽一次、選意思
    save();
    const nx = after(no), q = s.asks.length, g = lv.g || [], ok = g.filter(x => x === 1).length;
    const all = right === q ? `${q} 題全部一次答對。` : '', was = tried.size < q ? '隔幾天再不看字聽一次，會發現聽懂更多。' : g.length === first.length ? `同樣這 ${first.length} 題：第一次聽，猜對 ${ok} 題；現在答對 ${same} 題。${all}` : all || `${q} 題，一次就答對 ${right} 題。`;
    root.innerHTML = `<div class="hd"><button class="ic" data-back aria-label="離開">${ico('x')}</button><span class="sp"></span><span class="ic"></span></div>
      <div class="scr in"><div class="res"><div class="kou on"></div><h1>第 ${EP(no)} 集聽完了</h1><p>${zhHtml(was)}</p></div>
      <h2 class="sec">這一集的講法<i>明天會回來考你</i></h2><div class="mine">${s.fast.map(f => `<div class="it fx1"><div class="vs1">${f.full ? `<span lang="${L()}">${FO(f.full)}</span>${ico('next')}` : ''}<b lang="${L()}">${FO(f.t)}</b>${f.r ? `<i class="ro">${esc(f.r)}</i>` : ''}</div><p>${esc(f.zh)}</p><p class="whom${f.u > 1 ? ' hot' : ''}">${WHOM[f.u]}</p></div>`).join('')}</div>
      <div class="keep"><small>記住這件事</small><b>${esc(s.tip.title)}</b><p>${esc(s.tip.text)}</p></div>
      <div class="foot stick"><div class="stack">${nx ? `<button class="cta" data-a="next">下一集：${esc(nx.zh)}</button>` : ''}<button class="${nx ? 'sub' : 'cta'}" data-a="act">${lv.told ? '再跟著演一次' : '挑一個人，跟著演'}</button><button class="lk" data-a="up">先到這裡</button></div></div></div>`;
    choose(root).then(a => { if (a === 'act') act(); else if (a === 'next') go('play', { no: nx.no }, { replace: true }); else if (a) back(); });
  }

  // 跟著演：挑一個人，輪到他的時候換他講，別人的都由 App 念。一頁一段
  async function act() {
    const of = w => s.pages.flatMap(p => p.x).filter(x => x.who === w);
    root.innerHTML = `${head('跟著演')}<div class="scr in"><div class="tag">你要演誰？</div><div class="mid"><div class="opts who">${s.me.map((w, i) => `<button data-a="${i}">${face(s, w)}<span><b>${esc(s.cast[w])}</b><small>要講 ${of(w).length} 句</small></span></button>`).join('')}</div>
      <p class="note">要講什麼會寫中文，想不起來就按提示。這是演戲，他們都很熟：你講完的每一句，下面會寫能對誰講，點開看對別人要換哪一句。</p></div><div class="foot"></div></div>`;
    const a = await choose(root);
    if (a === null) return;
    const w = s.me[+a], S = s.pages.map((p, i) => ({ k: 'talk', whom: true, pic: pics[i], open: i ? '' : s.sum, on: i > 0, tag: `你是${esc(s.cast[w])}　${i + 1}／${s.pages.length}`, win: i < s.pages.length - 1 ? '接得很順' : '演完了',
      lines: p.x.map(x => (x.paper ? { who: 'act', zh: x.zh } : { ...x, gl: s.gl, who: x.who === w ? 'me' : 'npc', ...(x.who === w ? {} : { by: s.cast[x.who], pic: s.face[x.who] }) })) }));
    const c = { own: s.word, dict: C().dict, no, noun: true, who: '對方' };
    if (await runSteps(root, S, c) === null) return;
    lv.told = Date.now();
    save();
    const nx = after(no), t = total(c, of(w));
    root.innerHTML = `<div class="hd"><button class="ic" data-back aria-label="離開">${ico('x')}</button><span class="sp"></span><span class="ic"></span></div>
      <div class="scr in"><div class="mid">${face(s, w)}<h1 class="big">第 ${EP(no)} 集，你演完${esc(s.cast[w])}了</h1><p class="note">${t ? `${t}。` : ''}</p></div>
      <div class="foot"><div class="stack">${nx ? `<button class="cta" data-a="next">下一集：${esc(nx.zh)}</button>` : ''}<button class="${nx ? 'sub' : 'cta'}" data-a="act">${s.me.length > 1 ? '換一個人演' : '再演一次'}</button><button class="lk" data-a="up">先到這裡</button></div></div></div>`;
    const b = await choose(root);
    if (b === 'act') act(); else if (b === 'next') go('play', { no: nx.no }, { replace: true }); else if (b) back();
  }
});

// ---------- 整集從頭放到尾 ----------
// 上面是現場的圖，下面一排人，誰在講話誰就亮。中文字幕預設關著，想看再打開；倒回去是回到上一句
async function watch(box, s, pics, n) {
  const { a, tl } = s.mix, src = url(a), end = tl[tl.length - 1][1], X = tl.map(([, , p, k]) => s.pages[p].x[k]), who = Object.keys(s.cast);
  const d = scr(box, n > 1 ? '再聽一次，不看字' : '先聽一次，不看字', `<div class="tv">${ill(pics[0], 'pl')}</div>${para('say', n > 1 ? '字都看過了。這次不看字，看看多聽懂多少。' : '聽不懂很正常。先注意是誰在講話、語氣怎麼樣，猜猜看發生什麼事。')}`, next('開始聽', 'on'), 'tvs');
  const i0 = await choose(d);
  if (i0 === null) return null;
  $('.say', d).outerHTML = `<p class="cap"></p><div class="faces" style="--n:${who.length}">${who.map(w => `<span class="fc" data-w="${esc(w)}">${face(s, w)}<small>${esc(s.cast[w])}</small></span>`).join('')}</div>`;
  setFoot(d, `<div class="seek"><i></i></div><div class="ctl"><button data-c="back">${ico('rew')}倒回去</button><button data-c="play"></button><button data-c="slow" aria-pressed="false">${ico('slow')}慢一點</button></div>
    <div class="two"><button class="sub" data-c="zh" aria-pressed="false">${ico('zh')}中文字幕</button><button class="cta" data-a="next">${n > 1 ? '考考我' : '猜猜看'}</button></div>`);
  const pl = $('[data-c=play]', d), cap = $('.cap', d), bar = $('.seek i', d), tv = $('.tv', d);
  let run = 0, on = false, live = false, t = 0, cur = -1, slow = false, zh = false, pic = pics[0], over = false;      // live：真的有聲音出來了（一開始要先下載）
  const btn = () => { pl.innerHTML = on ? (live ? `${ico('pause')}先停` : '下載中…') : `${ico('play')}${over ? '再聽一次' : t ? '接著聽' : '播放'}`; };
  const paint = talking => {
    const x = X[cur], p = pics[tl[Math.max(cur, 0)][2]];
    if (p !== pic) { pic = p; tv.innerHTML = ill(p, 'pl'); }
    $$('.fc', d).forEach(f => f.classList.toggle('on', talking && f.dataset.w === x?.who));
    cap.className = `cap${x?.paper && !over ? ' fx' : ''}`;
    cap.innerHTML = over ? '聽完了' : x && (x.paper || zh) ? zhHtml(x.zh) : '';
  };
  let was = '';
  const tick = now => {
    if (!live) { live = true; btn(); }
    t = now;
    let k = -1;
    while (k + 1 < tl.length && tl[k + 1][0] <= now + .06) k++;
    const talking = k >= 0 && now < tl[k][1] + .2, key = `${k}${talking}${zh}`;
    cur = k;
    if (key !== was) { was = key; paint(talking); }
    bar.style.transform = `scaleX(${Math.min(1, now / end)})`;
  };
  async function start(from) {
    const me = ++run;
    on = true;
    live = over = false;
    t = from;
    was = '';
    btn();
    const ok = await play(src, { rate: (slow ? .75 : 1) * st().set.rate, from, len: end + 1.5, onTime: x => { if (me === run) tick(x); }, onLevel: v => d.style.setProperty('--v', v.toFixed(2)) });
    if (me !== run || !d.isConnected) return;
    on = false;
    if (ok) { t = 0; over = true; }
    was = '';
    paint(false);
    btn();
  }
  const halt = () => { run++; on = false; stop(); paint(false); btn(); };
  d.addEventListener('click', ev => {
    const b = ev.target.closest('[data-c]'), k = b?.dataset.c;
    if (!b) return;
    if (k === 'play') { if (on) halt(); else start(over ? 0 : t); } else if (k === 'back') {
      let q = Math.max(cur, 0);
      if (t - tl[q][0] < 1.3) q--;                                         // 剛開始講：回到前一句
      while (q > 0 && X[q].paper) q--;
      start(q > 0 ? tl[q][0] - .12 : 0);
    } else if (k === 'slow') { slow = !slow; b.setAttribute('aria-pressed', slow); if (on) start(t); } else { zh = !zh; b.setAttribute('aria-pressed', zh); was = ''; if (!on) paint(false); }
  });
  start(0);
  const r = await choose(d);
  run++;
  return r;
}

// ---------- 先猜猜看 ----------
// 不說對錯：看過字以後同一題會再問一次，那時候才對答案。沒聽出來也可以往下
async function guess(box, q, i, n, mark) {
  const opts = shuffle(q.opts.map((o, j) => ({ ...o, ok: !j })));
  expect(opts.findIndex(o => o.ok));
  const d = scr(box, `先猜猜看　${i + 1}／${n}`, `${para('ask', q.zh)}<div class="opts pick">${opts.map((o, j) => `<button data-a="${j}">${esc(o.zh)}</button>`).join('')}<button class="dk" data-a="no">沒聽出來</button></div>`, `<div class="stack"><button class="lk" data-a="prev">${i ? '回上一題' : '回去再聽一次'}</button></div>`, 'askp');
  const a = await choose(d);
  if (a === null || a === 'prev') return a;
  mark(a === 'no' ? -1 : opts[a].ok ? 1 : 0);
  $$('.pick button', d).forEach(b => { b.disabled = true; b.classList.toggle('my', b.dataset.a === a); });
  setTag(d, a === 'no' ? '沒關係，等一下就知道' : '先記著，等一下就知道');
  setFoot(d, next(i + 1 < n ? '下一題' : '看看他們怎麼講'));
  return choose(d);
}

// ---------- 講快會變成這樣 ----------
// 上面：完整的 → 講快的。中間說明、能對誰講。下面一句例子，兩種各放一次，點喇叭可以一直比
async function fast(box, f, i, n) {
  const [title, a, b] = KIND[f.k || ''], x = f.ex[0], w = (t, r, lit) => `<span class="cw"><b lang="${L()}">${lit ? `<mark>${FO(t)}</mark>` : FO(t)}</b>${r ? `<i class="ro">${esc(r)}</i>` : ''}</span>`;
  const ys = [...x.full ? [[a, x.full]] : [], [b, x]];
  const d = scr(box, `${title}　${i + 1}／${n}`, `<div class="cgq">${f.full ? w(f.full, f.fr) + ico('next') : ''}${w(f.t, f.r, 1)}</div>${para('mean', f.zh)}${noted(f.note)}<p class="whom${f.u > 1 ? ' hot' : ''}">${WHOM[f.u]}</p>
    <div class="vs">${ys.map(([t, y], j) => `<div class="vr${j === ys.length - 1 ? ' q' : ''}"><div><small>${t}</small>${plainLine(y)}</div>${btns(y)}</div>`).join('')}<p class="mean sm">${esc(x.zh)}</p>${L() === 'en' && !f.k ? para('note', '拼成這樣是要讓你看到聲音，寫信、寫功課還是寫完整的。') : ''}</div>`, next('聽聽看，考考我'), 'fst1'), all = $$('.vr', d);
  (async () => {
    await wait(550);
    for (let j = 0; j < ys.length && d.isConnected; j++) {
      all[j].classList.add('on');
      const ok = await speak(ys[j][1], { v: 0 });
      all[j].classList.remove('on');
      if (!ok) return;                                                     // 他自己點了別的：不要再搶著放
      await wait(420);
    }
  })();
  return choose(d);
}

// 聽一句，選意思。答完才看到寫法：講快的、完整的上下排，都可以點來聽。複習也用這個（steps.js 的 f:）
DO.catch = async (box, s) => {
  const [, a, b] = KIND[s.f.k || ''], opts = shuffle([s.zh, ...s.opts]);
  let bad = 0;
  expect(s.zh);
  const d = scr(box, s.rid ? '短劇裡的講法，聽聽看' : '聽聽看，是什麼意思？', wave(s), `<div class="opts">${opts.map((o, i) => `<button data-a="${i}">${esc(o)}</button>`).join('')}</div>`, 'center');
  $('.wave', d).onclick = () => speak(s, { v: 0 });
  await wait(300);
  if (!d.isConnected) return null;
  speak(s, { v: 0 });
  for (;;) {
    const q = await choose(d);
    if (q === null) return null;
    if (q === 'see') { see(d, s); continue; }
    if (opts[q] === s.zh) break;
    bad++;
    const e = $(`.opts [data-a="${q}"]`, d);
    e.classList.add('nope');
    e.disabled = true;
    speak(s, { v: 0, rate: .8 });
  }
  stop();
  const e = scr(box, bad ? '是這個意思' : '聽對了', `${para('mean', s.zh)}<div class="vs"><div class="vr q hl"><div><small>${b}</small>${line(L(), s, { zh: false })}</div>${btns(s)}</div>${s.full ? `<div class="vr"><div><small>${a}</small>${plainLine(s.full)}</div>${btns(s.full)}</div>` : ''}</div><p class="whom${s.f.u > 1 ? ' hot' : ''}">${WHOM[s.f.u]}</p>`, next(s.go));
  $('.tag', e).classList.toggle('g', !bad);
  speak(s, { v: 0, rate: bad ? .85 : 1, box: $('.hl .ln', e) });
  if (await choose(e) === null) return null;
  stop();
  return bad ? 'miss' : 'ok';
};
