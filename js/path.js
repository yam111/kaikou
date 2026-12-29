// 上課的頁面：從零開始的一課、一個場合、複習。
import { $, C, ico, pic, board, item, esc, choose, head, state, lit, nextZero, nextMan, isMan, kindOf, taught, setBody, setQuiet, modeBtn, canHear, later, stageOf } from './ui.js';
import { st, my, level, save, plant, grade, due } from './store.js';
import { view, go, back, redraw } from './nav.js';
import { chips, zh } from './text.js';
import { runSteps } from './lesson.js';
import { lessonRule, idFor, resumeAt, ruleStep, challenge } from './usage.js';
import { route, warmup, warmLabel, recordStudy } from './plan.js';
import { sets, gapStep } from './particles.js';
import { tone } from './rate.js';
import { mark, sum } from './tiles.js';
import { ill, illOf, sceneOf } from './ill.js';
import { zeroSteps, zeroSents, frameSteps, hearSteps, tellSteps, reviewStep, checkSteps, partsOf, whoOf, hearOf, tellOf } from './steps.js';

const L = () => st().lang, NAME = () => L() === 'ja' ? '日文' : '英文';
const page = (tag, mid, foot) => `<div class="scr in"><div class="tag">${tag}</div><div class="mid">${mid}</div><div class="foot">${foot}</div></div>`;
const top = right => `<div class="hd"><button class="ic" data-back aria-label="離開">${ico('x')}</button><span class="sp"></span>${right}</div>`;
const X = top('<span class="ic"></span>'), X0 = () => top(modeBtn());      // X0：還沒開始上的封面，先選要不要出聲
// 每一句念得多準（不出聲的：排得怎樣）、整課的總結。c：runSteps 記的 pts、tl
export const pt = (c, x) => { const n = c.pts?.get(x.t); return n === undefined ? mark(c.tl?.get(x.t)) : `<small class="pt ${tone(n)}">發音參考 ${n}%</small>`; };
export const total = (c, S) => c.pts?.size ? `平均發音參考 ${Math.round([...c.pts.values()].reduce((a, b) => a + b, 0) / c.pts.size)}%` : c.tl ? sum(c.tl, S) : '', mean = (c, S) => total(c, S) && `，${total(c, S)}`;
// 進階的場合、故事還沒抓下來：先抓，抓好重畫這一頁。抓不到就說要連網路，可以再試
export function fetching(root, get = later, title = '正在下載進階場合') {
  const say = (t, p, b = '') => { root.innerHTML = head('') + `<div class="none"><b>${t}</b><p>${p}</p>${b}</div>`; };
  say(title, '只要下載這一次，很快就好。');
  get().then(() => { if (root.isConnected) redraw(); }, () => {
    if (!root.isConnected) return;
    say('還沒下載下來', '連上網路，再按一次。', '<button class="cta" data-again>再試一次</button>');
    $('[data-again]', root).onclick = () => fetching(root, get, title);
  });
}
// 這個場合對他來說會不會太早。不擋，只說一聲
function early(no) {
  const n = C().first.filter(l => my().lv[l.no]?.end).length;
  return !C().zero.slice(0, 5).every(z => my().lv[z.no]?.end) ? '這裡的句子比較長。第一次學的話，先上「從零開始」會順很多。' : stageOf(no) && n < 5 ? `這裡比前面的 ${C().first.length} 個場合難。前面先上過幾個，會順很多。` : '';
}
// 怎麼講才禮貌：上完再看一次，這課最該記住的那件事（第一個說明）
const keepIt = l => { const t = l.steps.find(s => s.k === 'tip'); return t ? `<div class="keep"><small>記住這件事</small><b>${esc(t.title)}</b><p>${esc(t.text)}</p>${l.term ? `<p class="tm">課本上叫：${esc(l.term)}</p>` : ''}</div>` : ''; };
// 到期該複習的（課文改過、找不到的跳過）
export function dueItems() { return due().filter(id => { const [t, no] = id.split(':'), d = C(); return t === 'u' ? d.zby[no] && lessonRule(+no) : t === 'z' ? d.zby[no] : t === 'r' || t === 'f' ? d.sby[no] : d.by[no]; }); }

// 可以單獨補以前學過的用法，只記用法的複習時間，不改整課的進度。
view('rules', root => {
  const row = (l, extra = false) => {
    const s = ruleStep(l, false, extra);
    return `<button data-rule="${l.no}"${extra ? ' data-place' : ''}><i>${extra ? ico('star') : l.no - 100}</i><span><b>${esc(s.q[0])}</b><small>${extra ? '人在教室、在教室看書' : esc(l.title)}</small></span></button>`;
  };
  root.innerHTML = head('為什麼這樣說') + `<p class="secp">選一個問題，先看兩種用法，再換情境試試。原本的上課進度會留著。</p>
    ${L() === 'ja' ? `<h2 class="sec">助詞和動詞怎麼選</h2><div class="path">${row(C().zby[115], true)}
      ${sets.map(([title, cases], i) => `<button data-set="${i}"><i>${i + 1}</i><span><b>${esc(title)}</b><small>${cases.length} 個情境，試著填進句子</small></span></button>`).join('')}</div>` : ''}
    <h2 class="sec">入門每一課</h2><div class="path">${C().zero.map(l => row(l)).join('')}</div>
    <button class="sub" data-grammar>看完整的文法課</button>`;
  root.onclick = e => {
    const b = e.target.closest('[data-rule]');
    if (b) go('rule', { no: +b.dataset.rule, extra: b.hasAttribute('data-place') });
    else if (e.target.closest('[data-set]')) go('fill', { i: +e.target.closest('[data-set]').dataset.set });
    else if (e.target.closest('[data-grammar]')) go('manners', { k: '文法' });
  };
});
view('fill', (root, { i }) => {
  const [title, cases] = sets[i], tasks = cases.map(gapStep).filter(Boolean);
  (async () => {
    const missed = [];
    const c = { own: taught(), dict: C().dict, done: (s, r) => { if (r !== 'ok') missed.push(s); } };
    let queue = tasks;
    for (;;) {
      missed.length = 0;
      if (await runSteps(root, queue, c) === null) return;
      const n = missed.length;
      root.innerHTML = X + page(esc(title), `<div class="res"><div class="kou on"></div><h1>${n ? `還有 ${n} 句可以再練` : '這次都自己填對了'}</h1><p>每一句都能回到原來的課程再學。</p></div>`,
        `<div class="stack">${n ? '<button class="cta" data-a="again">只練剛才卡住的</button>' : ''}<button class="${n ? 'sub' : 'cta'}" data-a="back">看其他用法</button></div>`);
      const a = await choose(root);
      if (a === 'back') return back();
      if (!a) return;
      queue = [...missed];
    }
  })();
});
view('rule', (root, { no, extra }) => {
  const l = C().zby[no], rule = ruleStep(l, false, extra), trial = !extra && challenge(l);
  (async () => {
    const c = { no, own: taught(no), dict: C().dict, done: (s, r) => {
      if (s === rule && !extra && r !== 'skip') plant(idFor(no));
    } };
    if (await runSteps(root, [rule, trial].filter(Boolean), c) === null) return;
    root.innerHTML = X + page('用法練習', `<h1 class="big">${esc(rule.q[0])}</h1><p class="note">剛才只練這個用法，原本的課可以接著上。</p>`,
      `<div class="stack"><button class="cta" data-a="back">看其他用法</button><button class="lk" data-a="lesson">上第 ${no - 100} 課</button></div>`);
    const a = await choose(root);
    if (a === 'lesson') go('lesson', { no }, { replace: true }); else if (a) back();
  })();
});

// ---------- 從零開始、怎麼講才禮貌：一課 ----------
view('lesson', (root, { no }) => {
  const l = C().zby[no], lv = level(no), n = no % 100, own = taught(no), man = isMan(no), tag = man ? `${kindOf(no)}　第 ${n} 課` : `第 ${n} 課`;
  let res = {};                                                          // 這次每一句念得多準、排得怎樣
  const sayBtn = x => { const cs = chips(L(), x, own, C().dict); return item(x, cs, ill(illOf(L(), cs, { t: x.t, no }), 'tiny'), pt(res, x)); };
  (async () => {
    root.classList.add('full', 'ls');
    const mid = lv.at > 0 && !lv.end, newbie = !Object.keys(my().item).length, lk = (a, t) => `<button class="lk" data-a="${a}">${t}</button>`;
    let warm = warmup(no, dueItems());                         // 開頭先講幾句之前學的
    root.innerHTML = X0() + page(tag, `${ill(sceneOf(L(), no), 'pl') || pic(l.pic)}<h1 class="big">${esc(l.title)}</h1><p class="can"><small>上完這課，你會用${NAME()}講</small>${zh(`「${l.can}」`)}</p>${lessonRule(no) ? `<p class="note">${esc(lessonRule(no)[0])}</p>` : ''}${warm.length ? `<p class="note">${esc(warmLabel(warm))}，再學這一課。</p>` : ''}`,
      `<div class="stack"><button class="cta" data-a="go">${mid ? '接著上次上' : lv.end ? '再上一次' : '開始'}</button>${mid ? lk('top', '從頭上') : (warm.length ? lk('new', '不複習，直接上新的') : '') + (lv.end || man ? '' : newbie ? lk('check', '會一些了？先考一考') : lk('test', '這課我會了，考考我就好'))}</div>`);
    const a = await choose(root);
    if (a === null) return;
    const steps = zeroSteps(l);
    if (a === 'test') return test();
    if (a === 'check') return go('check', {}, { replace: true });
    if (a === 'new') warm = [];
    if (!st().seen.how) {                                                  // 第一次：先講清楚怎麼上課
      root.innerHTML = X0() + page('怎麼上課', `<ul class="how"><li>${pic('ear')}<span><b>先聽</b>一次只教一個詞，聲音開大一點</span></li><li>${pic('microphone')}<span><b>按麥克風，跟著念</b>聽聽自己念的，跟示範比一比</span></li><li>${pic('puzzle-piece')}<span><b>先懂為什麼，再自己說</b>比較兩種說法，換個情境試試</span></li></ul><p class="note">每一步都會停著等你，按了才往下。<br>不方便出聲，按右上角就換成用點的。</p>`,
        `<div class="stack"><button class="cta" data-a="ok">知道了</button><button class="lk" data-a="quiet">現在不方便出聲</button></div>`);
      const b = await choose(root);
      if (b === null) return;
      if (b === 'quiet') setQuiet(true);
      st().seen.how = 1;
      save();
    }
    const from = a === 'top' || lv.end ? 0 : resumeAt(lv, steps);
    const c = { own, dict: C().dict, who: l.who, no, slow: true, first: no === 101 && !lv.end, from, rest: () => go('home'),
      at: i => { if (!lv.end && i > warm.length) { lv.at = i - warm.length; lv.guided = true; lv.touched = Date.now(); save(); } },
      done: (s, r) => {
        if (!s.rid || s.redo) return;
        if (s.old) used(s, r);
        else if (s.k === 'recall' && my().item[s.rid]) grade(s.rid, r === 'ok' ? 2 : 0);
      } };
    if (await runSteps(root, [...warm, ...steps], c) === null) return;
    res = c;
    finish();
  })();

  function finish(skip) {
    lv.end ||= Date.now();
    delete lv.at;
    delete lv.guided;
    if (lessonRule(no)) plant(idFor(no));
    recordStudy(no);
    zeroSents(l).forEach((x, i) => {
      const id = `z:${no}:${i}`;
      plant(id);
      const it = my().item[id];
      if (res.pts?.has(x.t)) { it.p = res.pts.get(x.t); delete it.q; } else if (res.tl?.has(x.t) && it.p === undefined) it.q = 1;      // q：排過、還沒開口念過，「練口說」那邊會叫他補念
    });
    save();
    setBody();
    const next = man && nextZero() ? nextMan(kindOf(no))?.no : route(), nx = C().zby[next], S0 = [...new Map(zeroSents(l).map(s => [s.t, s])).values()], top = S0.reduce((a, b) => b.t.length > a.t.length ? b : a), S = [top, ...S0.filter(s => s !== top)];      // 最完整的那句放最上面
    root.innerHTML = X + `<div class="scr in"><div class="res"><div class="kou on"></div><h1>${skip ? '這課過關' : `${man ? '這一課' : `第 ${n} 課`}上完了`}</h1><p>${res.tl?.size && !res.pts.size ? `這 ${S.length} 句${NAME()}排得出來了${mean(res, S)}${canHear() ? '<br>能出聲的時候，到「練口說」補念，看準不準' : ''}` : `你現在會講這 ${S.length} 句${NAME()}${mean(res)}`}</p></div>${man ? keepIt(l) : ''}<div class="mine">${S.map(sayBtn).join('')}</div>${l.src ? `<p class="src">這一課的根據：<a href="${esc(l.src[1])}" target="_blank" rel="noopener">${esc(l.src[0])}</a></p>` : ''}
      <div class="foot stick"><div class="stack">${l.more?.length ? `<button class="cta" data-a="more">再練 ${l.more.length} 個情境，多開口幾次</button>` : ''}<button class="${l.more?.length ? 'sub' : 'cta'}" data-a="next">${nx ? `下一課　${esc(nx.title)}` : next ? `練下一個場合　${esc(C().by[next]?.title || '')}` : '回首頁'}</button><button class="lk" data-a="home">今天先到這裡</button></div></div></div>`;
    choose(root).then(a => { if (a === 'more') go('more', { no }, { replace: true }); else if (a === 'next' && next) go(nx ? 'lesson' : 'level', { no: next }, { replace: true }); else if (a) go('home'); });
  }
  // 會了就跳過：挑三句最長的直接講，不給提示
  async function test() {
    const S = zeroSents(l).slice().sort((a, b) => b.t.length - a.t.length).slice(0, 3).map(s => ({ ...s, k: 'recall', tag: '不看提示，直接講', cue: '' }));
    let bad = 0;
    const c = { own, dict: C().dict, no, done: (s, r) => { if (r === 'miss') bad++; } };
    if (await runSteps(root, S, c) === null) return;
    res = c;
    if (!bad) return finish(true);
    root.innerHTML = X + page('考完了', `<h1 class="big">有 ${Math.min(bad, 3)} 句還不熟</h1><p class="say">從頭上一次，大概五分鐘就熟了。</p>`, `<div class="stack"><button class="cta" data-a="go">從頭上這課</button><button class="lk" data-a="skip">還是要跳過</button></div>`);
    const a = await choose(root);
    if (a === 'go') go('lesson', { no }, { replace: true });
    else if (a === 'skip') finish(true);
  }
});

// ---------- 會一些了：一課考一句，會的那課就打勾 ----------
view('check', root => {
  const S = checkSteps(), got = [], all = C().zero.length;
  let row = 0;
  if (!S.length) { setTimeout(() => go('home')); return; }                // 全部都會了：這一頁還在畫，等畫完再換
  (async () => {
    root.classList.add('full', 'ls');
    root.innerHTML = X0() + page('先考一考', `${ill('point')}<h1 class="big">會的就不用再上</h1><p class="say">一課考一句。看中文，用${NAME()}講出來（不出聲就用排的）。<br>會的那課直接打勾，不會的留著慢慢上。</p><p class="note">連續三句不會就停，隨時可以按左上角離開。</p>`, `<div class="stack"><button class="cta" data-a="go">開始</button><button class="lk" data-a="no">不考了，從第 ${S[0].no - 100} 課開始上</button></div>`);
    const a = await choose(root);
    if (a === null) return;
    if (a === 'no') return go('lesson', { no: S[0].no }, { replace: true });
    const c = { dict: C().dict, stop: () => row > 2, done: (s, r) => {
      row = r === 'ok' ? 0 : row + 1;
      if (r !== 'ok') return;
      got.push(s.no);
      const v = level(s.no);
      v.end = Date.now();
      v.skip = 1;
      delete v.guided;
      delete v.at;
      grade(s.rid, 2);
    } };
    if (await runSteps(root, S, c) === null) return;
    setBody();
    const nx = nextZero(), done = C().zero.filter(l => my().lv[l.no]?.end).length;
    root.innerHTML = X + `<div class="scr in"><div class="res"><div class="kou on"></div><h1>${got.length ? `有 ${got.length} 課你已經會了` : '從頭開始最剛好'}</h1><p>${got.length ? nx ? `都打勾了。還沒打勾的 ${all - done} 課，從第 ${nx.no - 100} 課接著上。` : '入門課都通過了。接下來穿插文法和實際對話。' : '一課大約五到十分鐘，每一步都會停著等你。'}</p></div>
      ${got.length ? `<div class="path rd">${C().zero.map(l => { const ok = my().lv[l.no]?.end; return `<div class="${ok ? 'ok' : l === nx ? 'now' : ''}"><i>${ok ? ico('ok') : l.no - 100}</i><span><b>${esc(l.title)}</b></span></div>`; }).join('')}</div>` : ''}
      <div class="foot stick"><div class="stack"><button class="cta" data-a="next">${nx ? `上第 ${nx.no - 100} 課：${esc(nx.title)}` : '看接下來的安排'}</button><button class="lk" data-a="home">先到這裡</button></div></div></div>`;
    const b = await choose(root);
    if (b === 'next' && nx) go('lesson', { no: nx.no }, { replace: true }); else if (b) go('home');
  })();
});

// ---------- 一個場合 ----------
view('level', (root, { no }) => {
  if (!C().by[no]) return fetching(root);
  const l = C().by[no], v = my().lv[no] || {}, ps = partsOf(l), done = v.p || {}, nx = ps.find(p => !done[p.id]);
  const green = early(no);
  root.innerHTML = head('') + `<div class="top">${ill(sceneOf(L(), no), 'pl')}${board(l, lit(no) ? 'lit' : state(no) ? 'half' : '')}<h1 class="ttl">${esc(l.title)}</h1><p class="scn">${zh(l.scene)}</p></div>
    ${green ? `<p class="warn">${green}</p>` : ''}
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
  if (!C().by[no]) return fetching(root);
  const l = C().by[no], lv = level(no), k = p[0] === 's' ? +p.slice(1) : -1, tell = p === 'tell', sk = l.say[k], ps = partsOf(l), i = ps.findIndex(x => x.id === p), me = ps[i], nx = ps[i + 1];
  (async () => {
    root.classList.add('full', 'ls');
    let full = true;                                                       // 講清楚那一段：每一點都是自己講到的
    const c = { own: taught(999, l.word), dict: C().common, no, noun: true, who: tell ? tellOf(l) : k < 0 ? hearOf(l) : whoOf(l), done: (s, r) => { if (s.old) used(s, r); if (s.k === 'tell') full = r === 'ok'; } };
    let warm = k === 0 && !more ? warmup(no, dueItems()) : [];
    if (!more) {
      const x = sk?.s[0], im = x && ill(illOf(L(), chips(L(), x, c.own, c.dict), { t: x.t, no, noun: true }));
      root.innerHTML = X0() + page(`${esc(l.title)}　${i + 1}／${ps.length}`, `${im || ill(sceneOf(L(), no), 'pl')}<h1 class="big">${esc(me.title)}</h1><p class="say">${tell ? zh(l.tell.open) : k < 0 ? `先看懂每一句，再聽聲音選意思。不用背，抓到關鍵的那個詞就好。` : `先看兩句怎麼換，再跟著念。最後留一個新情境，換你自己組句。`}</p>${tell ? `<p class="note">先一點一點練，再自己從頭講到完。<br>漏掉的，對方會再問你。</p>` : ''}${warm.length ? `<p class="note">${esc(warmLabel(warm))}，再學新的。</p>` : ''}`, `<div class="stack"><button class="cta" data-a="go">開始</button>${warm.length ? '<button class="lk" data-a="new">不複習，直接上新的</button>' : ''}</div>`);
      const a = await choose(root);
      if (a === null) return;
      if (a === 'new') warm = [];
    }
    const steps = tell ? tellSteps(l) : k < 0 ? hearSteps(l) : frameSteps(l, k, more);
    if (await runSteps(root, [...warm, ...steps], c) === null) return;
    (lv.p ||= {})[p] = Date.now();
    lv.touched = Date.now();
    if (k >= 0) plant(`s:${no}:${k}`); else if (tell) plant(`v:${no}`);
    save();
    const S = tell ? l.tell.pts : k < 0 ? [] : [...new Map(steps.filter(s => s.rid).map(s => [s.t, s])).values()], left = k < 0 || more ? 0 : Math.max(0, sk.s.length - 5);
    root.innerHTML = X + `<div class="scr in"><div class="res"><div class="kou on"></div><h1>${tell ? full ? `這件事你${c.tl?.size && !c.pts?.size ? '排得出來' : '講得清楚'}了` : '這件事從頭講過一遍了' : k < 0 ? `${hearOf(l)}說的話聽得懂了` : c.tl?.size && !c.pts?.size ? '這幾句排得出來了' : '這幾句會講了'}</h1>${total(c, S) ? `<p>${total(c, S)}</p>` : ''}</div>
      <div class="mine">${S.map(x => { const cs = chips(L(), x, c.own, c.dict); return item(x, cs, ill(illOf(L(), cs, { t: x.t, no, noun: true }), 'tiny'), pt(c, x), x.id); }).join('')}</div>
      <div class="foot stick"><div class="stack">${nx ? `<button class="cta" data-a="next">接著上：${esc(nx.title)}</button>` : ''}${left ? `<button class="sub" data-a="more">再多學 ${left} 句</button>` : ''}<button class="lk" data-a="up">先到這裡</button></div></div></div>`;
    const a = await choose(root);
    if (a === 'next') go(nx.id === 'sim' ? 'sim' : 'part', { no, p: nx.id }, { replace: true });
    else if (a === 'more') go('part', { no, p, more: true }, { replace: true });
    else if (a === 'up') back();
  })();
});

// ---------- 複習 ----------
// 講完一句舊的：排下次什麼時候再考。句型每次換一個詞，記下用過哪幾個
function used(s, r) {
  if (s.catchup) { if (r !== 'skip') plant(s.rid); return; }
  grade(s.rid, r === 'ok' ? 2 : 0);
  if (s.use !== undefined) { const it = my().item[s.rid]; it.u = s.left > 1 ? [...(it.u || []), s.use] : [s.use]; save(); }
}
view('review', root => {
  const ids = dueItems(), n = Math.min(ids.length, 12), wn = Object.values(my().wd || {}).filter(v => v[0] > 1 && v[1] <= Date.now()).length;      // wn：會考的字，有幾個快忘了
  const row = wn ? `<button class="row1" data-words>${pic('book-open-text')}<span><b>會考的字，${wn} 個快忘了</b><small>看字、聽聲音，選意思</small></span>${ico('next')}</button>` : '';
  root.onclick = e => { if (e.target.closest('[data-words]')) go('words'); };
  if (!ids.length) {
    const next = Object.values(my().item).map(x => x.due).sort((a, b) => a - b)[0], d = next ? Math.max(1, Math.ceil((next - Date.now()) / 86400000)) : 0;
    root.innerHTML = `<div class="hd"><h1 class="logo sm">複習</h1></div><div class="none">${ill('cal_tomorrow')}<b>${wn ? '句子今天沒有要複習的' : next ? '今天沒有要複習的' : '還沒有東西可以複習'}</b><p>${next ? `上過的句子，${d <= 1 ? '明天' : `${d} 天後`}會回來考你。` : `上完第 1 課，隔天這裡就會考你${NAME()}怎麼講。`}</p><button class="sub" data-go>去上課</button></div>${row}`;
    $('[data-go]', root).onclick = () => go('home');
    return;
  }
  root.innerHTML = `<div class="hd"><h1 class="logo sm">複習</h1></div><div class="none">${ill('cal_today')}<b>今天有 ${ids.length} 題可以複習</b><p>用法題先選，再自己組句。句子看中文，用${NAME()}講出來或排出來。${ids.slice(0, n).some(id => id[0] === 'f') ? '短劇裡的講法，聽一次、選意思就好。' : ''}</p><button class="cta" data-go>${ids.length > n ? `先複習 ${n} 題` : '開始複習'}</button></div>${row}`;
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
      used(s, r);
    } };
    if (await runSteps(root, steps, c) === null) return;
    root.innerHTML = X + page('複習完了', `<div class="res"><div class="kou on"></div><h1>${good === n ? '這次都答對了' : `${n} 題答對 ${good} 題`}</h1><p>${good === n ? '會隔久一點才再考你。' : '還不會的，明天再考一次。'}</p></div>`, `<div class="stack"><button class="cta" data-a="ok">好</button></div>`);
    if (await choose(root)) go('home');
  })();
});
