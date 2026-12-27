// 查句子：查一句、聽不懂時講的、聽數字、五十音、身邊的東西、收藏。
import { $, C, ico, btns, lineOf, whom, speak, esc, url, hush, head, sid, choose } from './ui.js';
import { st, my } from './store.js';
import { play, preload } from './voice.js';
import { bare, rubyHtml } from './text.js';
import { kanaOf, plain } from './match.js';
import { view, go } from './nav.js';

const showBtn = `<button data-show aria-label="放大給對方看">${ico('big')}</button>`;
const SHOW = new Map(); let n = 0;
const item = (x, id) => { const k = 's' + (++n % 3000); SHOW.set(k, x); return `<div class="it" data-x="${k}">${lineOf(x)}${whom(x)}${btns(x, id, showBtn)}</div>`; };
document.addEventListener('click', e => {                                    // 放大：整個畫面一句話，拿給對方看
  const b = e.target.closest('[data-x] [data-show]');                   // 首頁「聽短劇」那一列也有 data-show，不是這個
  if (!b) return;
  const x = SHOW.get(b.closest('[data-x]').dataset.x), d = document.createElement('div');
  d.className = 'show';
  d.innerHTML = lineOf(x);
  d.onclick = ev => { ev.stopPropagation(); d.remove(); };
  document.body.append(d);
});

// 全部他可以講的句子（骨架＋上場的示範回答），拿來查
let IDX = {};
function index() {
  const L = st().lang, all = C().levels.length;
  if (IDX[L]?.all === all) return IDX[L];                                  // 進階的場合載進來之後重算一次
  const seen = new Set(), out = [];
  const add = (x, id, l, more = '') => { const k = bare(L, x.t); if (seen.has(k)) return; seen.add(k); out.push({ x, id, s: `${x.zh} ${x.cue || ''} ${l.title} ${more} ${k} ${L === 'ja' ? kanaOf(x.t) + ' ' + (x.r || '') : ''}`.toLowerCase() }); };
  Object.values(C().zby).forEach(l => l.steps.filter(x => ['join', 'swap', 'recall', 'versus', 'pick'].includes(x.k)).forEach(x => add(x, '', l)));
  C().levels.forEach(l => l.say.forEach((k, i) => k.s.forEach((s, j) => add(s, sid(l, i, j), l, k.use))));
  C().levels.forEach(l => l.tell?.pts.forEach(p => add(p, '', l, p.o)));
  C().levels.forEach(l => l.sim.turns.forEach(t => t.ans.forEach(a => add(a, '', l))));
  out.all = all;
  return IDX[L] = out;
}
function search(q) {
  const ws = q.toLowerCase().split(/\s+/).filter(Boolean), hit = [];
  for (const o of index()) {
    let sc = 0;
    for (const w of ws) { if (o.s.includes(w)) sc += o.x.zh.includes(w) ? 3 : 1; else { const cs = [...w].filter(c => /[一-鿿]/.test(c)); const m = cs.filter(c => o.x.zh.includes(c)).length; if (cs.length > 1 && m / cs.length >= .6) sc += m / cs.length; else { sc = 0; break; } } }
    if (sc) hit.push([sc - o.x.zh.length / 200, o]);
  }
  return hit.sort((a, b) => b[0] - a[0]).slice(0, 40).map(x => x[1]);
}

// 身邊的東西：581 個看得到、摸得到的字（從「看見日文」搬來）。點一下念給你聽，也打開常用的講法
const CAT = [['home', '家裡'], ['kitchen', '廚房浴室'], ['things', '隨身'], ['outside', '外面'], ['food', '吃的']];
let TH = null;
const things = () => TH ||= (C().things || []).map(x => ({ x, s: `${x.zh} ${x.al.join(' ')} ${bare('ja', x.t)} ${kanaOf(x.t)} ${x.r}`.toLowerCase() }));
const thing = x => { const k = 's' + (++n % 3000); SHOW.set(k, x); return `<div class="th" data-x="${k}"><button class="thw"><span lang="ja">${rubyHtml(x.t)}</span><i class="ro">${esc(x.r)}</i><em>${esc(x.zh)}</em></button></div>`; };
document.addEventListener('click', e => {
  const b = e.target.closest('.thw');
  if (!b) return;
  const d = b.parentElement, x = SHOW.get(d.dataset.x), open = $('.thv', d);
  speak(x);
  if (open) { open.remove(); return; }
  d.insertAdjacentHTML('beforeend', `<div class="thv">${x.v.map(v => `<div class="it">${lineOf(v)}${btns(v)}</div>`).join('')}</div>`);
});
view('things', root => {
  let cat = 'home';
  const draw = () => { root.innerHTML = head('身邊的東西怎麼說') + `<div class="chips" style="margin:6px 0 10px">${CAT.map(([k, t]) => `<button class="chip" data-c="${k}" aria-pressed="${k === cat}">${t}</button>`).join('')}</div>${(C().things || []).filter(x => x.cat === cat).map(thing).join('')}`; };
  draw();
  root.onclick = e => { const b = e.target.closest('[data-c]'); if (b) { cat = b.dataset.c; draw(); $('#view').scrollTop = 0; } };
});

view('pocket', root => {
  root.classList.add('pk');
  const ja = st().lang === 'ja', mine = my().mine.length;
  root.innerHTML = `<div class="hd"><h1 class="logo sm">查句子</h1></div>
    <input class="find" type="search" placeholder="想講什麼？例：洗手間、刷卡" enterkeyhint="search" autocomplete="off" style="margin-top:12px">
    <div class="tiles"><button data-to="rescue"><b>聽不懂時講這幾句</b><small>請對方再說一次、慢一點</small></button><button data-to="nums"><b>練習聽數字</b><small>價錢、時間、幾號</small></button>${ja ? '<button data-to="kana"><b>五十音表</b><small>點一個就念給你聽</small></button><button data-to="things"><b>身邊的東西怎麼說</b><small>看得到、摸得到的 581 樣</small></button>' : ''}<button data-to="mine"><b>收藏的句子</b><small>${mine ? `收了 ${mine} 句` : '在句子旁邊點星星就會收進來'}</small></button></div>
    <div class="out"></div>`;
  const f = $('.find', root), out = $('.out', root);
  f.oninput = () => {
    const q = f.value.trim(), r = q ? search(q) : [];
    $('.tiles', root).hidden = !!q;
    const w = q && ja ? things().filter(o => o.s.includes(q.toLowerCase())).sort((a, b) => a.x.zh.length - b.x.zh.length).slice(0, 12) : [];
    out.innerHTML = !q ? '' : r.length || w.length ? (w.length ? `<div class="ths">${w.map(o => thing(o.x)).join('')}</div>` : '') + r.map(o => item(o.x, o.id)).join('') : `<p class="empty">課程裡還沒有這句。<br>換短一點的詞再找，例如「多少錢」。</p>`;
  };
  root.onclick = e => { const b = e.target.closest('[data-to]'); if (b) go(b.dataset.to); };
});
view('rescue', root => {
  root.classList.add('pk');
  const by = C().by;
  root.innerHTML = head('聽不懂時講這幾句') + [1, 2, 3].filter(no => by[no]).map(no => by[no].say.map((k, i) => `<h2 class="sec">${esc(k.use)}</h2>${k.s.slice(0, 4).map((s, j) => item(s, sid(by[no], i, j))).join('')}`).join('')).join('');
});
view('mine', root => {
  root.classList.add('pk');
  const ls = my().mine.map(id => { const [no, k, i] = id.split(':'); return [id, C().by[no]?.say[k]?.s[i]]; }).filter(x => x[1]);
  root.innerHTML = head('收藏的句子') + (ls.length ? ls.map(([id, s]) => item(s, id)).join('') : `<p class="empty">還沒有收藏的句子。<br>上課時點句子旁邊的星星，就會收在這裡。</p>`);
});

// ---------- 聽數字 ----------
// 他打的跟答案一不一樣：價錢 14.5＝14.50、8 點可以只打 8、冒號可以不打；日期一定要分清楚月和日
const same = (x, v) => x.f === 'd' ? v === x.v : x.f === 't' ? [x.v, x.v.replace(':00', '')].some(y => y.replace(/\D/g, '') === v.replace(/\D/g, '')) : +v === +x.v;
const showNum = (x, v) => x.f === 'd' ? v.replace('/', ' / ') : x.f || !v ? v : (+v).toLocaleString('en-US');
view('nums', root => {
  const all = C().num || [], kinds = [...new Set(all.map(x => x.k))];
  const menu = async () => {
    root.innerHTML = head('練習聽數字') + `<div class="stack" style="margin-top:20px">${kinds.map(k => `<button class="sub" style="min-height:64px" data-a="${esc(k)}">${esc(k)}</button>`).join('')}<button class="sub" style="min-height:64px" data-a="*">全部混著來</button></div>`;
    const a = await choose(root);
    if (a) round(a);
  };
  const round = async kind => {
    const q = [...all.filter(x => kind === '*' || x.k === kind)].sort(() => Math.random() - .5).slice(0, 10), total = q.length;
    let ok = 0, i = 0;
    preload(q.slice(0, 4).map(x => url(x.a[0])));
    for (const x of q) {
      let v = '', miss = 0;
      const sep = { d: '月', t: ':', c: '.' }[x.f] || '00', put = { d: '/', t: ':', c: '.' }[x.f] || '00';
      root.classList.add('full');
      root.innerHTML = `<div class="hd"><button class="ic" data-back aria-label="離開">${ico('x')}</button><div class="bar"><i style="width:${100 * i / total}%"></i></div></div>
        <div class="mid" style="align-items:center"><button class="wave" data-a="re" aria-label="再放一次">${ico('play')}</button><p class="num"></p><p class="verdict">${esc(x.k)}</p></div>
        <div class="foot"><div class="pad">${[1, 2, 3, 4, 5, 6, 7, 8, 9].map(d => `<button data-a="${d}">${d}</button>`).join('')}<button data-a="sep">${sep}</button><button data-a="0">0</button><button data-a="del" aria-label="刪掉一個" class="del">${ico('del')}</button></div><button class="cta" data-a="ok">聽到的是這個</button></div>`;
      const num = $('.num', root), say = $('.verdict', root);
      speak(x);
      for (;;) {
        const a = await choose(root);
        if (a === null) return;
        if (a === 're') { speak(x); continue; }
        if (a === 'del') v = v.slice(0, -1);
        else if (a === 'sep') { if (v && (put === '00' ? v.length < 6 : !v.includes(put))) v += put; } else if (a === 'ok') {
          if (!v) { speak(x); continue; }
          if (same(x, v)) { if (!miss) ok++; break; }
          if (++miss >= 2) break;
          say.textContent = '不是這個，再聽一次';
          v = ''; num.textContent = '';
          speak(x, { rate: .8 });
          continue;
        } else if (v.length < 7) v += a;
        num.textContent = showNum(x, v);
      }
      hush();
      const right = same(x, v);
      $('.foot', root).innerHTML = `<div class="stack"><button class="cta" data-a="next">下一個</button></div>`;
      num.textContent = showNum(x, x.v);
      num.style.color = right ? 'var(--lamp)' : '';
      say.outerHTML = `<p class="numsay"><b lang="${st().lang}">${esc(plain(st().lang, x.t))}</b>${st().lang === 'ja' ? `<span class="kn">${esc(/\[(.+?)\]/.exec(x.t)?.[1] || '')}</span><span class="ro">${esc(x.r)}</span>` : ''}<span>${esc(x.zh)}</span></p>`;
      if (!right) speak(x, { rate: .8 });
      for (;;) { const a = await choose(root); if (a === null) return; if (a === 're') speak(x); else break; }
      i++;
      preload(q.slice(i, i + 3).map(y => url(y.a[0])));
    }
    root.classList.remove('full');
    root.innerHTML = head('練習聽數字') + `<div class="res" style="padding-top:60px"><h1>${ok === total ? `${total} 個全聽對` : `${total} 個聽對 ${ok} 個`}</h1><p>${ok === total ? '第一次就全對。' : '沒聽對的，等一下還會再混進來。'}</p></div><div class="stack" style="margin-top:30px"><button class="cta" data-a="1">再來一輪</button><button class="lk" style="text-align:center" data-a="0">換一種</button></div>`;
    const a = await choose(root);
    if (a === '1') round(kind); else if (a === '0') menu();
  };
  menu();
});

// ---------- 五十音 ----------
const KANA = [['', 'あいうえお かきくけこ さしすせそ たちつてと なにぬねの はひふへほ まみむめも や　ゆ　よ らりるれろ わ　　　を ん　　　　'], ['濁音', 'がぎぐげご ざじずぜぞ だぢづでど ばびぶべぼ ぱぴぷぺぽ'], ['拗音', 'きゃ きゅ きょ しゃ しゅ しょ ちゃ ちゅ ちょ にゃ にゅ にょ ひゃ ひゅ ひょ みゃ みゅ みょ りゃ りゅ りょ ぎゃ ぎゅ ぎょ じゃ じゅ じょ びゃ びゅ びょ ぴゃ ぴゅ ぴょ']];
view('kana', root => {
  let kata = false;
  const K = C().kana || {}, toK = s => s.replace(/[ぁ-ゖ]/g, c => String.fromCharCode(c.charCodeAt(0) + 0x60));
  const cell = k => !k || k === '　' ? '<span></span>' : `<button data-k="${k}"><span lang="ja">${kata ? toK(k) : k}</span><small>${K[k]?.r || ''}</small></button>`;
  const draw = () => {
    root.innerHTML = head('五十音') + `<div class="seg" style="margin:6px 0 16px"><button style="flex:1;text-align:center" data-t="0" aria-pressed="${!kata}">平假名</button><button style="flex:1;text-align:center" data-t="1" aria-pressed="${kata}">片假名</button></div>` +
      KANA.map(([t, s], i) => `${t ? `<h2 class="sec" style="margin-bottom:12px">${t}</h2>` : ''}<div class="kg${i === 2 ? ' y' : ''}">${(i === 2 ? s.split(' ') : [...s.replace(/ /g, '')]).map(cell).join('')}</div>`).join('');
  };
  draw();
  root.onclick = e => {
    const b = e.target.closest('[data-k],[data-t]');
    if (!b) return;
    if (b.dataset.t) { kata = b.dataset.t === '1'; const v = $('#view'), y = v.scrollTop; draw(); v.scrollTop = y; } else if (K[b.dataset.k]) play(url(K[b.dataset.k].a));
  };
});
