// 拿骨架、換著講、聽懂對方、複習。
import { $, C, ico, lamp, hear, speak, btns, lineOf, quiet, hush, esc, board } from './ui.js';
import { st, my, level, save, plant, grade, due } from './store.js';
import { judge, pick, repair } from './match.js';
import { preload } from './voice.js';
import { view, go, back } from './nav.js';
import { best } from './sim.js';

const wait = ms => new Promise(r => setTimeout(r, ms));
const shuffle = a => { a = [...a]; for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
export const sid = (l, k, i) => `${l.no}:${k}:${i}`;                      // 收藏用的代號
export const head = (title, right = '') => `<div class="hd"><button class="ic" data-back aria-label="回去">${ico('back')}</button><h1>${esc(title)}</h1>${right || '<span class="ic"></span>'}</div>`;
document.addEventListener('click', e => { if (e.target.closest('[data-back]')) back(); });
const top = (l, bar, cls = '') => `<div class="hd"><button class="ic" data-back aria-label="離開">${ico('x')}</button><div class="bar"><i style="width:${bar}%"></i></div></div>${l ? `<div class="hang">${board(l, cls)}</div>` : ''}`;
// 等他按其中一顆：回傳 data-a 的值；離開這一頁就回傳 null
export function choose(root) {
  return new Promise(res => {
    const f = e => { const b = e.target.closest('[data-a]'); if (b) { root.removeEventListener('click', f); clearInterval(t); res(b.dataset.a); } };
    root.addEventListener('click', f);
    const t = setInterval(() => { if (!root.isConnected) { clearInterval(t); res(null); } }, 300);
  });
}

// ---------- 拿骨架 ----------
view('learn', (root, { no }) => {
  const l = C().by[no], at = l.say.map(() => 0), ja = st().lang === 'ja';
  preload(l.say.flatMap(k => k.s.slice(0, 2).map(s => `audio/${st().lang}/${s.a[0]}.mp3`)));
  const chip = (k, t) => `<button class="chip" data-set="${k}" aria-pressed="${st().set[k]}">${t}</button>`;
  root.innerHTML = head(l.title) + (ja ? `<div class="chips" style="margin-top:8px">${chip('kana', '假名')}${chip('roma', '羅馬拼音')}</div>` : '') +
    l.say.map((k, i) => `<section class="sk" data-k="${i}"><h3>${esc(k.use)}</h3><div class="roll"></div><div class="row"><span class="tools"></span><span class="sw"><span class="n"></span><button data-prev aria-label="上一個">${ico('back')}</button><button data-next aria-label="換一個">${ico('next')}</button></span></div></section>`).join('') +
    `<h2 class="sec">對方會這樣講</h2>` + l.hear.map(h => `<div class="it">${lineOf(h, { key: h.key })}${btns(h)}</div>`).join('') +
    `<h2 class="sec">小心</h2>` + l.trap.map(t => `<div class="trap"><div class="it" style="border:0;padding:0">${lineOf({ ...t, zh: '' }, { zh: false })}${btns(t)}</div><p class="why">${esc(t.why)}</p></div>`).join('') +
    `<div class="stack" style="margin-top:26px"><button class="cta" data-go="drill">換著講</button></div>`;
  const draw = (i, play) => {
    const sec = $(`[data-k="${i}"]`, root), k = l.say[i], s = k.s[at[i]];
    $('.roll', sec).innerHTML = lineOf(s, { big: true });
    $('.tools', sec).innerHTML = btns(s, sid(l, i, at[i]));
    $('.n', sec).textContent = `${at[i] + 1}/${k.s.length}`;
    if (play) speak(s);
  };
  l.say.forEach((_, i) => draw(i));
  root.onclick = e => {
    const n = e.target.closest('[data-next],[data-prev]');
    if (n) { const i = +n.closest('[data-k]').dataset.k, m = l.say[i].s.length; at[i] = (at[i] + (n.hasAttribute('data-next') ? 1 : m - 1)) % m; draw(i, true); return; }
    const c = e.target.closest('[data-set]');
    if (c) { const k = c.dataset.set, s = st().set; s[k] = !s[k]; save(); c.setAttribute('aria-pressed', s[k]); document.body.classList.toggle('no' + k, !s[k]); return; }
    if (e.target.closest('[data-go]')) go('drill', { no }, { replace: true });
  };
  level(no).seen ||= Date.now();
  save();
});

// ---------- 問一句：看情境開口 → 對答案 → 蓋起來再講一次 ----------
// 回傳 2 順、1 聽得懂、0 不會；離開回傳 null
export async function askSay(root, x, core, { l = null, id = '', bar = 0, once = false } = {}) {
  let first = null;
  for (let round = 0; round < 4; round++) {
    const again = round > 0;
    root.innerHTML = `${top(l, bar)}
      <div class="mid"><p class="cue">${esc(again ? x.zh : x.cue || x.zh)}</p></div>
      <div class="foot"><p class="heard"></p>${quiet() ? `<div class="stack"><button class="cta" data-a="show">想好了，看答案</button></div>` : `<div class="lrow"><button class="lk" data-a="dont">不會講</button>${lamp()}<button class="lk" data-a="skip">${again ? '不用了' : ''}</button></div>`}</div>`;
    root.classList.add('full');
    let got = null, r = null;
    const tap = choose(root);
    if (quiet()) { if (await tap === null) return null; } else {
      for (;;) {
        const q = await Promise.race([hear(root).then(v => ({ v })), tap.then(a => ({ a }))]);
        if ('a' in q) { if (q.a === null) return null; hush(); if (q.a === 'skip' && again) return first; got = 'dont'; break; }
        if (q.v.gone) return null;
        if (q.v.alts?.length) { r = judge(st().lang, x.t, core, q.v.alts); break; }
        $('.heard', root).textContent = q.v.err ? '' : '沒聽到聲音，靠近一點再講';
        await wait(250);
        if (!root.isConnected) return null;
      }
    }
    const lv = r ? r.level : 0;
    if (first === null && !quiet()) first = lv;
    const word = quiet() ? '' : got === 'dont' ? '答案是這句' : ['手機聽不出來', '對方聽得懂', '講得很清楚'][lv];
    root.innerHTML = `${top(l, bar, lv ? 'lit turn' : '')}
      <div class="mid"><div>${word ? `<p class="verdict${lv ? ' g' : ''}">${word}</p>` : ''}${lineOf(x, { big: true, miss: lv < 2 ? r?.miss : null })}<div style="margin-top:14px">${btns(x, id)}</div></div>
      ${r && lv < 2 ? `<p class="heard" style="text-align:left;padding:0">手機聽成：<b lang="${st().lang}">${esc(r.heard)}</b></p>` : ''}</div>
      <div class="foot"><div class="stack">${quiet() ? `<div class="two"><button class="sub" data-a="bad">沒講對</button><button class="cta" data-a="good">講對了</button></div>`
        : lv === 2 ? `<button class="cta" data-a="next">下一句</button>`
          : `<button class="cta" data-a="again">蓋起來再講一次</button><div class="two"><button class="lk" style="text-align:center" data-a="ok">我有講對</button><button class="lk" style="text-align:center" data-a="next">下一句</button></div>`}</div></div>`;
    const c = choose(root), played = speak(x);
    let hold = false;                                                    // 講得很清楚：示範念完自動下一句；他有碰畫面就停住等他
    root.addEventListener('pointerdown', () => { hold = true; }, { once: true });
    const a = await (lv === 2 && st().set.auto ? Promise.race([c, played.then(() => wait(900)).then(() => hold || !root.isConnected ? c : 'next')]) : c);
    if (a === null) return null;
    hush();
    if (a === 'good') return 2;
    if (a === 'bad') { if (once) return 0; first = 0; continue; }
    if (a === 'ok') return Math.max(first, 1);
    if (a === 'next') return first;
  }
  return first;
}

// ---------- 換著講 ----------
view('drill', (root, { no, only }) => {
  const l = C().by[no], lv = level(no), done = new Set(lv.done || []);
  (async () => {
    let q = l.say.flatMap((k, i) => k.s.map((s, j) => ({ s, k, i, j, id: sid(l, i, j) })));
    q = [...l.say.map((_, i) => q.find(x => x.i === i && !done.has(x.id))).filter(Boolean), ...shuffle(q)];
    q = [...new Map(q.map(x => [x.id, x])).values()];
    q = only ? q.filter(x => only.includes(x.id)) : [...q.filter(x => !done.has(x.id)), ...q.filter(x => done.has(x.id))].slice(0, Math.max(9, q.filter(x => !done.has(x.id)).length));
    const total = q.length, back2 = new Map(); let n = 0, good = 0;
    preload(q.slice(0, 6).map(x => `audio/${st().lang}/${x.s.a[0]}.mp3`));
    while (q.length) {
      const x = q.shift(), g = await askSay(root, x.s, x.k.corep, { l, id: x.id, bar: 100 * n / total });
      if (g === null) return;
      if (g > 0) { n++; if (!back2.has(x.id)) good++; done.add(x.id); lv.done = [...done]; save(); } else if ((back2.get(x.id) || 0) < 2) { back2.set(x.id, (back2.get(x.id) || 0) + 1); q.splice(Math.min(3, q.length), 0, x); } else n++;
      preload(q.slice(0, 3).map(y => `audio/${st().lang}/${y.s.a[0]}.mp3`));
    }
    l.say.forEach((_, i) => plant(`s:${no}:${i}`));
    root.innerHTML = head(l.title) + `<div class="mid"><div class="res"><h1>${total} 句都開口講過了</h1><p>${good === total ? '每一句都是第一次就講出來。' : `第一次就講出來的有 ${good} 句。`}接著去現場用。</p></div></div><div class="foot"><div class="stack"><button class="cta" data-a="sim">上場</button><button class="sub" data-a="hear">先練聽懂對方</button></div></div>`;
    const a = await choose(root);
    if (a === 'sim') go('sim', { no }, { replace: true });
    else if (a === 'hear') go('hear', { no }, { replace: true });
  })();
});

// ---------- 聽懂對方 ----------
async function askHear(root, l, h, pool, bar) {
  const opts = shuffle([h, ...shuffle(pool.filter(x => x !== h && x.zh !== h.zh)).slice(0, 2)]);
  root.classList.add('full');
  root.innerHTML = `${top(null, bar)}
    <div class="mid" style="align-items:center"><button class="talk" data-re aria-label="再放一次">${board(l, 'live')}</button><button class="lk" data-re>再聽一次</button></div>
    <div class="foot"><div class="opts">${opts.map((o, i) => `<button data-a="${i}">${esc(o.zh)}</button>`).join('')}</div></div>`;
  const glow = v => $('.board', root)?.style.setProperty('--lv', v.toFixed(2)), say = () => speak(h, { onLevel: glow });
  root.onclick = e => { if (e.target.closest('[data-re]')) say(); };
  const c = choose(root);
  await wait(250);
  if (!root.isConnected) return null;
  say();
  const a = await c;
  if (a === null) return null;
  hush();
  const ok = opts[a] === h;
  root.onclick = null;
  root.innerHTML = `${top(l, bar, ok ? 'lit turn' : '')}
    <div class="mid"><div><p class="verdict${ok ? ' g' : ''}">${ok ? '聽懂了' : `不是「${esc(opts[a].zh)}」`}</p>${lineOf(h, { big: true, key: h.key })}<div style="margin-top:14px">${btns(h)}</div></div></div>
    <div class="foot"><div class="stack"><button class="cta" data-a="next">下一句</button></div></div>`;
  const d = choose(root);
  if (!ok) speak(h, { rate: .8 });
  if (await d === null) return null;
  hush();
  return ok;
}
view('hear', (root, { no }) => {
  const l = C().by[no];
  preload(l.hear.map(h => `audio/${st().lang}/${h.a[0]}.mp3`));
  (async () => {
    let q = shuffle(l.hear), n = 0, miss = 0;
    const total = q.length;
    while (q.length) {
      const h = q.shift(), ok = await askHear(root, l, h, l.hear, 100 * n / total);
      if (ok === null) return;
      if (ok) n++; else { miss++; q.push(h); }
    }
    level(no).hear = Date.now();
    save();
    root.innerHTML = head(l.title) + `<div class="mid"><div class="res"><h1>${total} 句都聽懂了</h1><p>${miss ? '剛剛聽錯的，上場時還會再遇到。' : '一次都沒聽錯。'}</p></div></div><div class="foot"><div class="stack"><button class="cta" data-a="sim">上場</button></div></div>`;
    if (await choose(root) === 'sim') go('sim', { no }, { replace: true });
  })();
});

// ---------- 複習：同一個骨架換別句考；對方的話單獨拿出來回一次 ----------
async function askTurn(root, l, t, bar) {
  const want = t.want.length ? t.want[Math.floor(Math.random() * t.want.length)] : null, line = t.npc[Math.floor(Math.random() * t.npc.length)], b = best(t, want);
  root.classList.add('full');
  let tries = 0, g = 2;
  root.innerHTML = `${top(l, bar, 'live')}
    <div class="mid"><p class="cue"><small>${esc(l.scene)}</small>${esc(want ? want.zh : t.cue || '回他一句')}</p></div>
    <div class="foot"><p class="heard"></p>${quiet() ? `<div class="stack"><button class="cta" data-a="show">想好了，看答案</button></div>` : `<div class="lrow"><button class="lk" data-a="dont">不會講</button>${lamp()}<button class="lk" data-a="re">再聽一次</button></div>`}</div>`;
  const say = x => speak(x, { onLevel: v => $('.board', root)?.style.setProperty('--lv', v.toFixed(2)) });
  let tap = choose(root), got = null;
  await say(line);
  if (!root.isConnected) return null;
  if (quiet()) { if (await tap === null) return null; } else {
    for (;;) {
      const q = await Promise.race([hear(root).then(v => ({ v })), tap.then(a => ({ a }))]);
      if ('a' in q) { if (q.a === null) return null; hush(); if (q.a === 're') { tap = choose(root); g = Math.min(g, 1); await say(line); if (!root.isConnected) return null; continue; } g = 0; break; }
      if (q.v.gone) return null;
      if (!q.v.alts?.length) { await wait(250); if (!root.isConnected) return null; continue; }
      const m = pick(st().lang, t, q.v.alts);
      if (m && (!want || m.a.k === want.k)) { got = q.v.alts[0]; break; }
      if (!m && q.v.alts.some(a => repair(st().lang, a, true))) { g = Math.min(g, 1); await say(t.easy || line); if (!root.isConnected) return null; continue; }
      g = Math.min(g, 1);
      if (++tries >= 2) { g = 0; got = q.v.alts[0]; break; }
      $('.heard', root).textContent = m ? '對方聽成別的意思了，再講一次' : '對方沒聽懂，再講一次';
      await wait(500);
      if (!root.isConnected) return null;
    }
  }
  root.innerHTML = `${top(l, bar, g ? 'lit turn' : '')}
    <div class="mid"><div class="talkline"><small>對方</small>${lineOf(line)}${btns(line)}</div><div class="talkline me"><small>${quiet() ? '可以這樣回' : g ? '你講到了，也可以照這句' : '可以這樣回'}</small>${lineOf(b)}${btns(b)}</div>
    ${got && !quiet() ? `<p class="heard" style="text-align:left;padding:0">手機聽成：<b>${esc(got)}</b></p>` : ''}</div>
    <div class="foot"><div class="stack">${quiet() ? `<div class="two"><button class="sub" data-a="bad">沒講對</button><button class="cta" data-a="good">講對了</button></div>` : `<button class="cta" data-a="next">下一題</button>`}</div></div>`;
  const c = choose(root);
  if (g < 2) speak(b);
  const a = await c;
  if (a === null) return null;
  hush();
  return a === 'good' ? 2 : a === 'bad' ? 0 : g;
}

export function dueItems() { const by = C()?.by || {}; return due().filter(id => by[id.split(':')[1]]); }
view('review', root => {
  const ids = dueItems(), name = st().lang === 'ja' ? '日文' : '英文';
  if (!ids.length) {
    const next = Object.values(my().item).map(x => x.due).sort((a, b) => a - b)[0];
    const d = next ? Math.max(1, Math.ceil((next - Date.now()) / 86400000)) : 0;
    root.innerHTML = `<div class="hd"><h1 class="logo" style="font-size:22px">複習</h1></div><p class="empty">${next ? `${name}今天沒有要考的。<br>下一批${d <= 1 ? '明天' : ` ${d} 天後`}出來。` : `${name}還沒有東西可以考。<br>練過的句型隔天會換別句出現在這裡。`}</p>`;
    return;
  }
  root.innerHTML = `<div class="hd"><h1 class="logo" style="font-size:22px">複習</h1></div><div class="res" style="padding-top:60px"><h1>${ids.length} 個句型該再考了</h1><p>會換成沒考過的句子，還有對方突然問你的話。</p></div><div class="stack" style="margin-top:30px"><button class="cta" data-start>開始</button></div>`;
  $('[data-start]', root).onclick = () => go('exam');
});
view('exam', root => {
  (async () => {
    const ids = dueItems().slice(0, 15), total = ids.length; let n = 0, good = 0;
    for (const id of ids) {
      const [type, no, key] = id.split(':'), l = C().by[no];
      let g;
      if (type === 's') {
        const k = l.say[key];
        if (!k) { delete my().item[id]; continue; }
        const it = my().item[id], used = it.u || [], fresh = k.s.map((_, i) => i).filter(i => !used.includes(i)), i = (fresh.length ? fresh : k.s.map((_, x) => x))[Math.floor(Math.random() * (fresh.length || k.s.length))];
        it.u = fresh.length > 1 ? [...used, i] : [i];
        g = await askSay(root, k.s[i], k.corep, { l, id: sid(l, +key, i), bar: 100 * n / total, once: true });
      } else {
        const t = l.sim.turns.find(x => x.id === key);
        if (!t || !t.npc.length) { delete my().item[id]; continue; }
        g = await askTurn(root, l, t, 100 * n / total);
      }
      if (g === null) return;
      grade(id, g);
      n++;
      if (g) good++;
    }
    root.innerHTML = head('複習') + `<div class="mid"><div class="res"><h1>${good === n ? '全部講得出來' : `${n} 題講出 ${good} 題`}</h1><p>${good === n ? '這幾個句型會隔更久才再出現。' : '沒講出來的，明天換別句再考一次。'}</p></div></div><div class="foot"><div class="stack"><button class="cta" data-a="ok">好</button></div></div>`;
    if (await choose(root)) back();
  })();
});
