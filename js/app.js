// 開口：招牌街（首頁）、一關的首頁、設定、分頁。
import { $, $$, C, course, ico, sheet, closeSheet, toast, esc, setBody, urls, canHear, board, state, nextNo } from './ui.js';
import { st, my, save, level, today, backup, restore } from './store.js';
import { preload } from './voice.js';
import { view, go, back, whenShown, redraw, TABS } from './nav.js';
import { dueItems, head } from './practice.js';
import './stage.js';
import './pocket.js';

// ---------- 招牌街 ----------
view('street', root => {
  const d = C(), nos = d.levels.map(l => l.no), lit = nos.filter(n => state(n) === 'on').length, ms = st().talk[today()] || 0, nx = nextNo(), nl = d.by[nx], rv = dueItems().length;
  const min = ms / 60000, talk = ms < 60000 ? [Math.round(ms / 1000), '秒'] : [min < 10 ? Math.round(min * 10) / 10 : Math.round(min), '分鐘'], fresh = !Object.keys(my().lv).length;
  root.innerHTML = `<header class="hd"><h1 class="logo">開<i class="kou" role="img" aria-label="口"></i></h1>
      <div class="seg"><button data-lang="ja" aria-pressed="${st().lang === 'ja'}">日文</button><button data-lang="en" aria-pressed="${st().lang === 'en'}">英文</button></div>
      <button class="ic" data-set-open aria-label="設定">${ico('gear')}</button></header>
    <div class="now"><span><b>${lit}</b>/ ${nos.length} 塊招牌亮了</span><span>今天開口 <b>${talk[0]}</b>${talk[1]}</span></div>
    ${rv ? `<button class="next" data-tab="review"><span><b>複習 ${rv} 個句型</b>換沒考過的句子</span>${ico('next')}</button>` : ''}
    ${nl ? `<button class="next" data-no="${nx}"><span><b>${esc(nl.title)}</b>${fresh ? '從這裡開始，也可以挑你想去的' : state(nx) === 'half' ? '還差一次辦成' : '下一塊'}</span>${ico('next')}</button>` : ''}
    ${d.groups.map(g => { const ls = g.nos.map(n => d.by[n]).filter(Boolean); if (!ls.length) return ''; return `<section class="blk"><h2>${esc(g.name)}<i>${ls.filter(l => state(l.no) === 'on').length}/${ls.length}</i></h2><div class="wall">${ls.map(l => `<button class="sg ${state(l.no)}${l.sg?.v ? ' v' : ''}${l.no === nx ? ' nx' : ''}" data-no="${l.no}" style="--sc:${l.sg?.c || '#1b1812'}"><span class="bd"><b class="${l.sg?.f || ''}" lang="${st().lang}"${l.sg?.s ? ` style="font-size:${l.sg.s}px"` : ''}>${esc(l.sign)}</b></span><span class="cap"><i>${l.no}</i>${esc(l.title)}</span></button>`).join('')}</div></section>`; }).join('')}`;
  root.onclick = async e => {
    const b = e.target.closest('button');
    if (!b) return;
    if (b.dataset.no) go('level', { no: +b.dataset.no });
    else if (b.dataset.tab) go(b.dataset.tab);
    else if (b.dataset.lang && b.dataset.lang !== st().lang) { st().lang = b.dataset.lang; save(); await course(); redraw(); $('#view').scrollTop = 0; } else if (b.hasAttribute('data-set-open')) settings();
  };
});

// ---------- 一關的首頁 ----------
view('level', (root, { no }) => {
  const l = C().by[no], v = my().lv[no] || {}, s = state(no), n = l.say.reduce((a, k) => a + k.s.length, 0), done = v.done?.length || 0;
  const row = (go_, t, sub, em, ok) => `<button data-to="${go_}" class="${ok ? 'ok' : ''}"><span><b>${t}</b><small>${sub}</small></span><em>${em}</em></button>`;
  const first = !v.seen && !v.tries;
  root.innerHTML = head('') + `<div class="top">${board(l, s === 'on' ? 'lit' : s)}<h1 class="ttl">${esc(l.title)}</h1><p class="scn">${esc(l.scene)}</p></div>
    <p class="goal">${esc(l.goal)}</p>
    <div class="stack"><button class="cta" data-to="${first || done ? 'sim' : 'drill'}">${first ? '直接上場試試' : done ? '上場' : '換著講'}</button>${first ? '<button class="sub" data-to="learn">先看這關的句子</button>' : ''}</div>
    <div class="steps">
      ${row('learn', '拿骨架', l.say.map(k => esc(k.title)).join('、'), v.seen ? '看過' : `${l.say.length} 個`, v.seen)}
      ${row('drill', '換著講', '看情境馬上開口，講完才對答案', done ? `${done}/${n}` : `${n} 句`, done >= n)}
      ${row('hear', '聽懂對方', '對方用真的速度講，聽懂他要什麼', v.hear ? '聽過' : `${l.hear.length} 句`, v.hear)}
      ${row('sim', '上場', '順序和任務每次都不一樣', v.pass ? '辦成了' : v.last ? `${v.last.ok}/${v.last.n}` : '', v.pass)}
    </div>`;
  root.onclick = e => { const b = e.target.closest('[data-to]'); if (b) go(b.dataset.to, { no }); };
  if ('caches' in window) setTimeout(() => { if (root.isConnected) preload(urls(l).slice(0, 40)); }, 400);
});

// ---------- 設定 ----------
function settings() {
  const s = st().set, ja = st().lang === 'ja';
  const row = (k, t, sub) => `<button class="set" role="switch" aria-checked="${!!s[k]}" data-k="${k}"><span>${t}<small>${sub}</small></span><i class="tg"></i></button>`;
  sheet(`<h2>設定</h2>
    ${ja ? row('kana', '漢字上面標假名', '關掉可以逼自己認漢字的念法') + row('roma', '羅馬拼音', '會看假名之後就關掉') : ''}
    ${row('auto', '自動往下走', '對方講完就開始聽你講；講得清楚就自動下一句')}
    ${row('quiet', '不方便出聲', canHear() ? '在外面不能講話時，改用點的' : '這個瀏覽器不能聽你講話，只能用點的')}
    <div class="set"><span>說話速度<small>對方和示範句都會變</small></span><span class="seg">${[[.85, '慢'], [1, '正常'], [1.15, '快']].map(([v, t]) => `<button data-rate="${v}" aria-pressed="${s.rate === v}">${t}</button>`).join('')}</span></div>
    <div class="two" style="margin-top:18px"><button class="sub" data-bk>備份進度</button><button class="sub" data-rs>還原進度</button></div>
    <input type="file" accept=".json,application/json" hidden>
    <p class="src">你講的話由手機內建的聽寫轉成文字，錄音不會存下來。進度只存在這支手機。<br>例句選自 <a href="https://tatoeba.org" target="_blank" rel="noopener">Tatoeba</a>（CC BY 2.0 FR），<a href="credits.html" target="_blank">作者名單</a>。招牌字型是 Google Fonts 的開放授權字型。</p>
    <div class="stack" style="margin-top:14px"><button class="lk" style="text-align:center" data-close>關閉</button></div>`, () => { setBody(); redraw(); });
  const sh = $('#sheet'), f = $('input[type=file]', sh);
  sh.onclick = async e => {
    const b = e.target.closest('button');
    if (!b) return;
    if (b.dataset.k) { s[b.dataset.k] = !s[b.dataset.k]; b.setAttribute('aria-checked', s[b.dataset.k]); save(); setBody(); } else if (b.dataset.rate) { s.rate = +b.dataset.rate; $$('[data-rate]', sh).forEach(x => x.setAttribute('aria-pressed', x === b)); save(); } else if (b.hasAttribute('data-bk')) {
      const file = new File([backup()], `開口進度_${today()}.json`, { type: 'application/json' });
      if (navigator.canShare?.({ files: [file] })) { try { await navigator.share({ files: [file] }); } catch (x) { /* 他取消了 */ } } else { const a = document.createElement('a'); a.href = URL.createObjectURL(file); a.download = file.name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 4000); }
    } else if (b.hasAttribute('data-rs')) f.click();
  };
  f.onchange = async () => { try { restore(await f.files[0].text()); await course(); closeSheet(); toast('進度還原好了'); } catch (x) { toast('這個檔案不是開口的備份'); } };
}
$('#shade').onclick = closeSheet;
document.addEventListener('click', e => { if (e.target.closest('#sheet [data-close]')) closeSheet(); });

// ---------- 分頁 ----------
whenShown(n => {
  const nav = $('#nav'), on = TABS.includes(n), rv = on ? dueItems().length : 0;
  nav.hidden = !on;
  if (on) nav.innerHTML = [['street', '街上', 'street'], ['review', '複習', 'again'], ['pocket', '隨身', 'pocket']].map(([k, t, i]) => `<button data-n="${k}"${k === n ? ' aria-current="page"' : ''}>${ico(i)}${t}${k === 'review' && rv ? `<em>${rv}</em>` : ''}</button>`).join('');
});
$('#nav').onclick = e => { const b = e.target.closest('[data-n]'); if (b) go(b.dataset.n); };

// ---------- 開機 ----------
(async () => {
  setBody();
  try { await course(); } catch (e) { $('#view').innerHTML = `<div class="pg"><p class="empty">課程沒有下載下來。<br>連上網路再打開一次。</p></div>`; return; }
  go('street');
  if ('serviceWorker' in navigator && !/[?&]nosw/.test(location.search)) navigator.serviceWorker.register('sw.js').catch(() => {});
  if (window.__ready) window.__ready();
})();
window.kk = { go, back, st, my, C };                                       // 自動測試用
