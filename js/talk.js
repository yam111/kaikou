// 練口說：練一輪（快問快答＋情境）、自己挑情境、補念（不出聲的時候排過、還沒開口的）。講的都是上過的課教過的，對話是寫好的，怎麼走在 lesson.js。
import { $, C, ico, pic, item, esc, choose, nextZero, state, quiet, setQuiet, canHear } from './ui.js';
import { st, my, save, saidToday } from './store.js';
import { view, go, back } from './nav.js';
import { chips } from './text.js';
import { runSteps } from './lesson.js';
import { tone } from './rate.js';
import { mark, sum } from './tiles.js';
import { ill, illOf, sceneOf } from './ill.js';
import { moreStep, moreList, drillSteps, reviewStep, nth } from './steps.js';

const L = () => st().lang, NAME = () => L() === 'ja' ? '日文' : '英文';
const X = `<div class="hd"><button class="ic" data-back aria-label="離開">${ico('x')}</button><span class="sp"></span><span class="ic"></span></div>`;
const row = ({ l, i, s, n }) => `<button data-m="${l.no}:${i}" class="${n ? 'ok' : ''}"><i>${n ? ico('ok') : ''}</i><span><b>${esc(s.title)}</b><small>${esc(s.open)}</small></span>${ill(s.pic, 'tiny')}</button>`;

// 不出聲的時候排過、還沒開口念過的句子
const unsaid = () => canHear() ? Object.keys(my().item).filter(id => my().item[id].q && id[0] === 'z' && reviewStep(id)) : [];

// ---------- 分頁：一顆按鈕就開始 ----------
view('talk', root => {
  const all = moreList(), n = saidToday(), un = unsaid().length, rest = C().zero.find(l => !my().lv[l.no]?.end && l.more?.length), hd = '<div class="hd"><h1 class="logo sm">練口說</h1></div>';
  root.onclick = e => {
    const b = e.target.closest('button');
    if (!b) return;
    if (b.dataset.m) { const [no, i] = b.dataset.m.split(':').map(Number); go('more', { no, i }); } else if (b.dataset.z) go('lesson', { no: +b.dataset.z }); else if (b.hasAttribute('data-go')) go('drill'); else if (b.hasAttribute('data-read')) go('read'); else if (b.hasAttribute('data-scene')) go('home', { to: 'scene' });
  };
  if (!all.length) {
    const z = nextZero() || C().zero[0];
    root.innerHTML = `${hd}<div class="none">${ill(sceneOf(L(), z.no), 'pl')}<b>上完第 1 課就能練</b><p>這裡會拿你學過的句子，<br>跟你演店員、演路人，一句一句來。</p><button class="cta" data-z="${z.no}">去上第 ${z.no - 100} 課</button></div>`;
    return;
  }
  const nu = all.filter(x => !x.n).reverse(), old = all.filter(x => x.n).reverse(), on = C().levels.filter(l => state(l.no) === 'on').length;
  root.innerHTML = `${hd}
    <section class="hero">${ill('howabout', 'pl')}${n ? `<small>今天開口 ${n} 次</small>` : '<small>大約五分鐘</small>'}<h2>練一輪</h2><p>先快問快答：對方問，你馬上回。<br>再演兩段情境，都是你上過的課。</p><button class="cta" data-go>開始</button></section>
    ${un ? `<button class="row1" data-read>${pic('microphone')}<span><b>補念 ${un} 句</b><small>不出聲的時候排過，還沒念出來。念了才知道準不準</small></span>${ico('next')}</button>` : ''}
    <h2 class="sec">自己挑情境<i>${old.length ? `練過 ${old.length}／${all.length} 段` : `${all.length} 段`}</i></h2>
    ${rest ? `<p class="secp">上完第 ${rest.no - 100} 課，會再多 ${rest.more.length} 段。</p>` : ''}
    <div class="path scn2">${[...nu, ...old].map(row).join('')}</div>
    <button class="row1" data-scene>${ill(sceneOf(L(), C().levels[0].no), 'tiny')}<span><b>想要更長的：${C().levels.length} 個場合</b><small>${on ? `上完 ${on} 個。` : ''}每次順序不一樣，還會突然出狀況</small></span>${ico('next')}</button>`;
});

// 練完：講了幾次、哪幾句最需要再練
function done(root, c, title, foot, from) {
  const S = [...c.pts].map(([t, n]) => ({ t, n })).sort((a, b) => a.n - b.n), all = c.said.filter((x, i, l) => l.findIndex(y => y.t === x.t) === i), of = x => c.pts.get(x.t);
  const how = x => of(x) ?? (c.tl.has(x.t) ? 200 + c.tl.get(x.t) : 101), list = all.sort((a, b) => how(a) - how(b)).slice(0, 8), avg = S.length ? Math.round(S.reduce((s, x) => s + x.n, 0) / S.length) : 0, n = saidToday() - from;
  root.innerHTML = X + `<div class="scr in"><div class="res"><div class="kou on"></div><h1>${title}</h1><p>${n > 0 ? `這次開口 ${n} 次，今天一共 ${saidToday()} 次${avg ? `<br>平均準確度 ${avg}%` : ''}` : c.tl.size ? `排了 ${c.tl.size} 句${NAME()}${sum(c.tl) && `，${sum(c.tl)}`}` : `練了 ${all.length} 句${NAME()}`}</p></div>
    <div class="mine">${(S.length || c.tl.size) && list.length > 2 ? '<p class="note">最需要再練的放最上面</p>' : ''}${list.map(x => { const cs = chips(L(), x, x.own, C().dict), p = of(x); return item(x, cs, ill(illOf(L(), cs, { t: x.t, no: x.no, noun: true }), 'tiny'), p === undefined ? mark(c.tl.get(x.t)) : `<small class="pt ${tone(p)}">準確度 ${p}%</small>`); }).join('')}</div>
    <div class="foot stick"><div class="stack">${foot}</div></div></div>`;
}
// 跑一串情境。回傳 c；中途離開是 null
async function run(root, steps) {
  const c = { own: {}, dict: C().dict, said: [], done: s => {
    for (const x of s.lines) if (x.who === 'me') c.said.push({ ...x, own: s.own, no: s.no });
    if (s.mid) { (my().did ||= {})[s.mid] = (my().did[s.mid] || 0) + 1; save(); }
    if (s.quick) { my().qa = [s.id, ...(my().qa || []).filter(x => x !== s.id)].slice(0, 60); save(); }
  } };
  return await runSteps(root, steps, c) === null ? null : c;
}

// ---------- 一課的情境：上完課接著練兩段，或自己挑一段 ----------
view('more', (root, { no, i }) => {
  const l = C().zby[no], one = i !== undefined, from = saidToday();
  (async () => {
    const steps = one ? [moreStep(l, i)] : l.more.map((s, k) => moreStep(l, k, { tag: nth(k, l.more.length, s.title) }));
    const c = await run(root, steps);
    if (!c) return;
    const nx = nextZero(), more = one ? moreList().filter(x => !(x.l === l && x.i === i)).sort((a, b) => a.n - b.n || b.l.no - a.l.no)[0] : null;
    done(root, c, one ? esc(l.more[i].win) : `${l.more.length} 個情境都講完了`, one
      ? `${more ? `<button class="cta" data-a="more">下一段：${esc(more.s.title)}</button>` : ''}<button class="sub" data-a="again">這段再講一次</button><button class="lk" data-a="up">先到這裡</button>`
      : `<button class="cta" data-a="next">${nx ? `下一課：${esc(nx.title)}` : '再練一輪'}</button><button class="lk" data-a="home">今天先到這裡</button>`, from);
    const a = await choose(root);
    if (a === 'more') go('more', { no: more.l.no, i: more.i }, { replace: true });
    else if (a === 'again') go('more', { no, i }, { replace: true });
    else if (a === 'next') nx ? go('lesson', { no: nx.no }, { replace: true }) : go('drill', {}, { replace: true });
    else if (a === 'home') go('home');
    else if (a === 'up') back();
  })();
});

// ---------- 練一輪 ----------
view('drill', root => {
  const from = saidToday();
  (async () => {
    const steps = drillSteps();
    if (!steps.length) { setTimeout(() => go('talk')); return; }
    const c = await run(root, steps);
    if (!c) return;
    done(root, c, '這一輪講完了', '<button class="cta" data-a="again">再來一輪</button><button class="lk" data-a="up">先到這裡</button>', from);
    const a = await choose(root);
    if (a === 'again') go('drill', {}, { replace: true });
    else if (a) go('talk');
  })();
});

// ---------- 補念：聽一次、念一次，看準不準。一次最多八句 ----------
view('read', root => {
  const from = saidToday(), steps = unsaid().slice(0, 8).map(id => ({ ...reviewStep(id), k: 'join', read: true, note: '', no: +id.split(':')[1] }));
  (async () => {
    if (!steps.length) { setTimeout(() => go('talk')); return; }
    if (quiet()) setQuiet(false);                                          // 他按的是「補念」：麥克風打開
    const c = { own: {}, dict: C().dict, said: steps, done: s => { const p = c.pts.get(s.t), it = my().item[s.rid]; if (p !== undefined && it) { it.p = p; delete it.q; save(); } } };
    if (await runSteps(root, steps, c) === null) return;
    const left = unsaid().length;
    done(root, c, '念完了', `<button class="cta" data-a="${left ? 'again' : 'up'}">${left ? `還有 ${left} 句，接著念` : '好'}</button>${left ? '<button class="lk" data-a="up">先到這裡</button>' : ''}`, from);
    const a = await choose(root);
    if (a === 'again') go('read', {}, { replace: true }); else if (a) go('talk');
  })();
});
