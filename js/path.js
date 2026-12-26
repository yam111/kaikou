// 上課的頁面：從零開始的一課、一個場合、複習。
import { $, C, ico, pic, board, btns, esc, choose, head, state, lit, nextZero, taught, setBody } from './ui.js';
import { st, my, level, save, plant, grade, due } from './store.js';
import { view, go, back } from './nav.js';
import { chips, chipsHtml, zh } from './text.js';
import { runSteps } from './lesson.js';
import { tone } from './rate.js';
import { ill, illOf, sceneOf } from './ill.js';
import { zeroSteps, zeroSents, frameSteps, hearSteps, reviewStep, partsOf, whoOf, hearOf } from './steps.js';

const L = () => st().lang, NAME = () => L() === 'ja' ? '日文' : '英文';
const page = (tag, mid, foot) => `<div class="scr in"><div class="tag">${tag}</div><div class="mid">${mid}</div><div class="foot">${foot}</div></div>`;
const X = `<div class="hd"><button class="ic" data-back aria-label="離開">${ico('x')}</button><span></span><span class="ic"></span></div>`;
// 每一句念得多準、平均多準
const pt = n => n === undefined ? '' : `<small class="pt ${tone(n)}">準確度 ${n}%</small>`, mean = m => m.size ? `，平均準確度 ${Math.round([...m.values()].reduce((a, b) => a + b, 0) / m.size)}%` : '';
// 到期該複習的（課文改過、找不到的跳過）
export function dueItems() { return due().filter(id => { const [t, no] = id.split(':'), d = C(); return t === 'z' ? d.zby[no] : d.by[no]; }); }

// ---------- 從零開始：一課 ----------
view('lesson', (root, { no }) => {
  const l = C().zby[no], lv = level(no), n = no - 100, own = taught(no);
  let pts = new Map();                                                   // 這次每一句念得多準
  const sayBtn = x => { const cs = chips(L(), x, own, C().dict); return `<div class="it hl">${chipsHtml(cs)}<div class="itb">${ill(illOf(L(), cs, { t: x.t, no }), 'tiny')}<p>${esc(x.zh)}${pt(pts.get(x.t))}</p>${btns(x)}</div></div>`; };
  (async () => {
    root.classList.add('full', 'ls');
    const mid = lv.at > 1 && !lv.end;
    root.innerHTML = X + page(`第 ${n} 課`, `${ill(sceneOf(L(), no), 'pl')}<h1 class="big">${esc(l.title)}</h1><p class="can"><small>上完這課，你會用${NAME()}講</small>${zh(`「${l.can}」`)}</p>`,
      `<div class="stack"><button class="cta" data-a="go">${mid ? '接著上次上' : lv.end ? '再上一次' : '開始'}</button>${mid ? '<button class="lk" data-a="top">從頭上</button>' : lv.end ? '' : '<button class="lk" data-a="test">這課我會了，考考我就好</button>'}</div>`);
    const a = await choose(root);
    if (a === null) return;
    const steps = zeroSteps(l);
    if (a === 'test') return test();
    if (!st().seen.how) {                                                  // 第一次：先講清楚怎麼上課
      root.innerHTML = X + page('怎麼上課', `<ul class="how"><li>${pic('ear')}<span><b>先聽</b>一次只教一個詞，聲音開大一點</span></li><li>${pic('microphone')}<span><b>按麥克風，跟著念</b>念完馬上看到準不準、哪個音要改</span></li><li>${pic('puzzle-piece')}<span><b>拼起來，就是一句話</b>換掉一個詞，又是新的一句</span></li></ul><p class="note">每一步都會停著等你，按了才往下。</p>`,
        `<div class="stack"><button class="cta" data-a="ok">知道了</button><button class="lk" data-a="quiet">現在不方便出聲</button></div>`);
      const b = await choose(root);
      if (b === null) return;
      if (b === 'quiet') st().set.quiet = true;
      st().seen.how = 1;
      save();
    }
    const from = a === 'top' || lv.end ? 0 : lv.at || 0;
    // 開頭先複習之前的：到期的挑三句
    const warm = from ? [] : dueItems().filter(id => id[0] === 'z').slice(0, 3).map(reviewStep).filter(Boolean).map(s => ({ ...s, tag: '先複習一下' }));
    const c = { own, dict: C().dict, who: l.who, no, slow: true, first: no === 101 && !lv.end, from,
      at: i => { if (!lv.end && i > warm.length) { lv.at = i - warm.length; save(); } },
      done: (s, r) => { if (s.rid && !s.redo && s.k === 'recall' && my().item[s.rid]) grade(s.rid, r === 'ok' ? 2 : 0); } };
    if (await runSteps(root, [...warm, ...steps], c) === null) return;
    pts = c.pts;
    finish();
  })();

  function finish(skip) {
    lv.end ||= Date.now();
    delete lv.at;
    zeroSents(l).forEach((x, i) => { const id = `z:${no}:${i}`; plant(id); if (pts.has(x.t)) my().item[id].p = pts.get(x.t); });
    save();
    setBody();
    const nx = nextZero(), S0 = [...new Map(zeroSents(l).map(s => [s.t, s])).values()], top = S0.reduce((a, b) => b.t.length > a.t.length ? b : a), S = [top, ...S0.filter(s => s !== top)];      // 最完整的那句放最上面
    root.innerHTML = X + `<div class="scr in"><div class="res"><div class="kou on"></div><h1>${skip ? '這課過關' : `第 ${n} 課上完了`}</h1><p>你現在會講這 ${S.length} 句${NAME()}${mean(pts)}</p></div><div class="mine">${S.map(sayBtn).join('')}</div>
      <div class="foot stick"><div class="stack"><button class="cta" data-a="next">${nx ? `下一課：${esc(nx.title)}` : '去看真的會遇到的場合'}</button><button class="lk" data-a="home">今天先到這裡</button></div></div></div>`;
    choose(root).then(a => { if (a === 'next' && nx) go('lesson', { no: nx.no }, { replace: true }); else if (a) go('home'); });
  }
  // 會了就跳過：挑三句最長的直接講，不給提示
  async function test() {
    const S = zeroSents(l).slice().sort((a, b) => b.t.length - a.t.length).slice(0, 3).map(s => ({ ...s, k: 'recall', tag: '不看提示，直接講', cue: '' }));
    let bad = 0;
    const c = { own, dict: C().dict, no, done: (s, r) => { if (r === 'miss') bad++; } };
    if (await runSteps(root, S, c) === null) return;
    pts = c.pts;
    if (!bad) return finish(true);
    root.innerHTML = X + page('考完了', `<h1 class="big">有 ${Math.min(bad, 3)} 句還不熟</h1><p class="say">從頭上一次，大概五分鐘就熟了。</p>`, `<div class="stack"><button class="cta" data-a="go">從頭上這課</button><button class="lk" data-a="skip">還是要跳過</button></div>`);
    const a = await choose(root);
    if (a === 'go') go('lesson', { no }, { replace: true });
    else if (a === 'skip') finish(true);
  }
});

// ---------- 一個場合 ----------
view('level', (root, { no }) => {
  const l = C().by[no], v = my().lv[no] || {}, ps = partsOf(l), done = v.p || {}, nx = ps.find(p => !done[p.id]);
  const green = !C().zero.slice(0, 5).every(z => my().lv[z.no]?.end);
  root.innerHTML = head('') + `<div class="top">${ill(sceneOf(L(), no), 'pl')}${board(l, lit(no) ? 'lit' : state(no) ? 'half' : '')}<h1 class="ttl">${esc(l.title)}</h1><p class="scn">${zh(l.scene)}</p></div>
    ${green ? '<p class="warn">這裡的句子比較長。第一次學的話，先上「從零開始」會順很多。</p>' : ''}
    <button class="cta" data-p="${(nx || ps[ps.length - 1]).id}">${nx ? `${Object.keys(done).length ? '接著上' : '開始'}：${esc(nx.title)}` : '再講一次'}</button>
    <div class="path">${ps.map((p, i) => `<button data-p="${p.id}" class="${done[p.id] ? 'ok' : p === nx ? 'now' : ''}"><i>${done[p.id] ? ico('ok') : i + 1}</i><span><b>${esc(p.title)}</b><small>${esc(p.sub)}</small></span></button>`).join('')}</div>
    ${v.end && !lit(no) ? `<button class="sub" data-hard style="margin-top:18px">挑戰：把字藏起來，再跟${esc(whoOf(l))}講一次</button>` : ''}`;
  root.onclick = e => {
    if (e.target.closest('[data-hard]')) { st().set.sub = false; save(); return go('sim', { no }); }
    const b = e.target.closest('[data-p]');
    if (b) go(b.dataset.p === 'sim' ? 'sim' : 'part', { no, p: b.dataset.p });
  };
});

view('part', (root, { no, p, more }) => {
  const l = C().by[no], lv = level(no), k = p === 'hear' ? -1 : +p.slice(1), sk = l.say[k], ps = partsOf(l), i = ps.findIndex(x => x.id === p), me = ps[i], nx = ps[i + 1];
  (async () => {
    root.classList.add('full', 'ls');
    const c = { own: taught(999, l.word), dict: C().common, no, noun: true, who: k < 0 ? hearOf(l) : whoOf(l) };
    if (!more) {
      const x = sk?.s[0], im = x && ill(illOf(L(), chips(L(), x, c.own, c.dict), { t: x.t, noun: true }));
      root.innerHTML = X + page(`${esc(l.title)}　${i + 1}／${ps.length}`, `${im || ill(sceneOf(L(), no), 'pl')}<h1 class="big">${esc(me.title)}</h1><p class="say">${k < 0 ? `先看懂每一句，再聽聲音選意思。不用背，抓到關鍵的那個詞就好。` : `先學一句，再換掉裡面的一個詞，就會講好幾句。`}</p>`, `<div class="stack"><button class="cta" data-a="go">開始</button></div>`);
      if (await choose(root) === null) return;
    }
    const steps = k < 0 ? hearSteps(l) : frameSteps(l, k, more);
    if (await runSteps(root, steps, c) === null) return;
    (lv.p ||= {})[p] = Date.now();
    if (k >= 0) plant(`s:${no}:${k}`);
    save();
    const S = k < 0 ? [] : [...new Map(steps.filter(s => s.rid).map(s => [s.t, s])).values()], left = k < 0 || more ? 0 : Math.max(0, sk.s.length - 5);
    root.innerHTML = X + `<div class="scr in"><div class="res"><div class="kou on"></div><h1>${k < 0 ? `${hearOf(l)}說的話聽得懂了` : '這幾句會講了'}</h1>${c.pts.size ? `<p>${mean(c.pts).slice(1)}</p>` : ''}</div>
      <div class="mine">${S.map(x => { const cs = chips(L(), x, c.own, c.dict); return `<div class="it hl">${chipsHtml(cs)}<div class="itb">${ill(illOf(L(), cs, { t: x.t, noun: true }), 'tiny')}<p>${esc(x.zh)}${pt(c.pts.get(x.t))}</p>${btns(x, x.id)}</div></div>`; }).join('')}</div>
      <div class="foot stick"><div class="stack">${nx ? `<button class="cta" data-a="next">接著上：${esc(nx.title)}</button>` : ''}${left ? `<button class="sub" data-a="more">再多學 ${left} 句</button>` : ''}<button class="lk" data-a="up">先到這裡</button></div></div></div>`;
    const a = await choose(root);
    if (a === 'next') go(nx.id === 'sim' ? 'sim' : 'part', { no, p: nx.id }, { replace: true });
    else if (a === 'more') go('part', { no, p, more: true }, { replace: true });
    else if (a === 'up') back();
  })();
});

// ---------- 複習 ----------
view('review', root => {
  const ids = dueItems(), n = Math.min(ids.length, 12);
  if (!ids.length) {
    const next = Object.values(my().item).map(x => x.due).sort((a, b) => a - b)[0], d = next ? Math.max(1, Math.ceil((next - Date.now()) / 86400000)) : 0;
    root.innerHTML = `<div class="hd"><h1 class="logo sm">複習</h1></div><div class="none">${ill('cal_tomorrow')}<b>${next ? '今天沒有要複習的' : '還沒有東西可以複習'}</b><p>${next ? `上過的句子，${d <= 1 ? '明天' : `${d} 天後`}會回來考你。` : `上完第 1 課，隔天這裡就會考你${NAME()}怎麼講。`}</p><button class="sub" data-go>去上課</button></div>`;
    $('[data-go]', root).onclick = () => go('home');
    return;
  }
  root.innerHTML = `<div class="hd"><h1 class="logo sm">複習</h1></div><div class="none">${ill('cal_today')}<b>有 ${ids.length} 句快忘了</b><p>看中文，用${NAME()}講出來。講不出來可以看提示。</p><button class="cta" data-go>${ids.length > n ? `先複習 ${n} 句` : '開始複習'}</button></div>`;
  $('[data-go]', root).onclick = () => go('exam');
});
view('exam', root => {
  (async () => {
    const steps = dueItems().slice(0, 12).map(id => { const s = reviewStep(id); if (!s) delete my().item[id]; return s; }).filter(Boolean);
    let good = 0, n = 0;
    const c = { own: taught(), dict: C().dict, done: (s, r) => {
      if (!s.rid || s.redo) return;
      n++;
      if (r === 'ok') good++;
      grade(s.rid, r === 'ok' ? 2 : 0);
      if (s.use !== undefined) { const it = my().item[s.rid]; it.u = s.left > 1 ? [...(it.u || []), s.use] : [s.use]; save(); }
    } };
    if (await runSteps(root, steps, c) === null) return;
    root.innerHTML = X + page('複習完了', `<div class="res"><div class="kou on"></div><h1>${good === n ? '全部講得出來' : `${n} 句講出 ${good} 句`}</h1><p>${good === n ? '會隔久一點才再考你。' : '沒講出來的，明天再考一次。'}</p></div>`, `<div class="stack"><button class="cta" data-a="ok">好</button></div>`);
    if (await choose(root)) go('home');
  })();
});
