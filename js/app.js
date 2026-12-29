// 開口：第一次打開、首頁、設定、分頁。
import { $, $$, C, course, ico, pic, sheet, closeSheet, toast, esc, setBody, canHear, state, lit, nextZero, kanaOn, earBar, lamp, hear, hush, ERR, setQuiet, later, tales, exams, nextMan, kindOf } from './ui.js';
import { warm, EAR, log } from './ear.js';
import { romaOf } from './match.js';
import { points } from './rate.js';
import { ill, sceneOf, groupOf } from './ill.js';
import { st, my, save, flush, today, backup, restore, saidToday } from './store.js';
import { view, go, back, cur, whenShown, redraw, TABS } from './nav.js';
import { dueItems, fetching } from './path.js';
import { route, warmup, todayText, doneToday } from './plan.js';
import { lessonRule } from './usage.js';
import './talk.js';
import './stage.js';
import './pocket.js';
import { nextEp, EP, sayOf } from './story.js';
import './show.js';
import { exRow } from './exam.js';
import { replyRow } from './reply.js';
import './kana.js';
import './words.js';
import { watch } from './fit.js';

// ---------- 第一次打開：只問一件事 ----------
const FIRST = { ja: ['不好意思，拉麵，麻煩你', 'ramen'], en: ['不好意思，可以給我一杯咖啡嗎', 'coffee'] };
view('hello', root => {
  root.classList.add('full', 'hello');
  root.innerHTML = `<div class="hi"><div class="kou"></div><h1>開口</h1><p>一句都不會也沒關係。<br>從第一句開始，學到能跟外國人講話。</p></div>
    <div class="pick2"><p class="q">先學哪一個？</p>
      ${[['ja', '日文'], ['en', '英文']].map(([k, t]) => `<button data-l="${k}">${ill(FIRST[k][1], 'tiny')}<span><b>${t}</b><small>第一課就會講「${FIRST[k][0]}」</small></span>${ico('next')}</button>`).join('')}
      <p class="fine">兩個都能學，之後隨時可以換。</p></div>`;
  root.onclick = async e => {
    const b = e.target.closest('[data-l]');
    if (!b) return;
    st().lang = b.dataset.l;
    st().seen.hi = 1;
    save();
    const d = await course();
    if (st().lang !== d.lang || !root.isConnected) return;
    idle(d);
    warm(st().lang);
    go('home');
    const z = nextZero();
    if (z && z.no === C().zero[0].no) go('lesson', { no: z.no });
  };
});

// ---------- 首頁：現在該上的那一課，再來是全部的課 ----------
const GPIC = { 遇到麻煩: 'lifebuoy', 住宿: 'bed', 工作: 'users-three', 全部用上: 'flag-checkered', 聽不懂怎麼辦: 'lifebuoy', 認識新朋友: 'hand-waving', 吃東西: 'bowl-food', 買東西: 'shopping-bag', '坐車、問路': 'train', 交通: 'train', 住宿和機場: 'bed', '看醫生、買藥': 'first-aid', 約朋友: 'phone', 聊天: 'chats-circle' };
// 整個課程有幾段、現在在哪一段：一打開就看得到，不用滑到最下面才知道後面還有什麼
function road(ends) {
  const d = C(), on = nos => nos.filter(x => state(x) === 'on').length, n = on(d.first.map(l => l.no)), a = ends >= d.zero.length, b = n >= d.first.length, more = moreNos(), m = on(more);
  const stop = (k, i, t, sub, cls) => `<button data-to="${k}" class="${cls}"><i>${cls === 'ok' ? ico('ok') : i}</i><b>${t}</b><small>${sub}</small></button>`;
  return `<div class="road">${stop('zero', 1, '從零開始', `${ends}／${d.zero.length} 課`, a ? 'ok' : 'now')}${stop('scene', 2, `${d.first.length} 個場合`, n ? `初階，上完 ${n} 個` : '初階', b ? 'ok' : a ? 'now' : '')}${more.length ? stop('more', 3, '進階場合', m ? `上完 ${m}／${more.length} 個` : `${more.length} 個`, m >= more.length ? 'ok' : a && b ? 'now' : '') : ''}</div>`;
}
// 可以跳著上的課，一組一列：上過第一課就放在上面，還沒上過課的放在「從零開始」下面，不跟第一課搶
const KINDS = {
  怎麼講才禮貌: ['chats-circle', '哪句太直接，換成哪一句', '話沒講錯，對方聽了還是可能不舒服。每一課講一種情況：哪一句先不要講，換成哪一句。照順序上，或挑最常遇到的都可以。'],
  文法: ['puzzle-piece', '學過的句子，為什麼這樣講', '你已經會講的句子，為什麼是這樣排、別的字怎麼換進去。一課只講一件事，照順序上最順。'],
};
const manRows = () => Object.entries(KINDS).map(([k, [p, sub]]) => {
  const S = C().man.filter(l => kindOf(l.no) === k), n = S.filter(l => my().lv[l.no]?.end).length;
  return S.length ? `<button class="row1" data-kind="${k}">${pic(p)}<span><b>${k}</b><small>${n ? `上完 ${n}／${S.length} 課` : `${sub}。${S.length} 課`}</small></span>${ico('next')}</button>` : '';
}).join('');
// 讀故事、讀文章：一本一列
const bookRows = () => C().story.map((b, i) => {
  const n = b.list.filter(e => my().lv[e.no]?.end).length, e = nextEp(b), mid = e && my().lv[e.no]?.at;
  const u = b.u || '話';
  return `<button class="row1" data-book="${i}">${pic(b.u ? 'newspaper' : 'book-open-text')}<span><b>${sayOf(u).open}</b><small>${mid ? `接著讀第 ${EP(e.no)} ${u}：${esc(e.zh)}` : n ? `讀完 ${n}／${b.list.length} ${u}` : `${b.row ? esc(b.row) : `《${esc(b.zh)}》一頁一頁聽著讀，不懂的字點一下就有中文。`}${b.list.length} ${u}`}</small></span>${ico('next')}</button>`;
}).join('');
// 聽短劇：一齣一列
const showRows = () => C().show.map((b, i) => {
  const n = b.list.filter(e => my().lv[e.no]?.end).length, e = nextEp(b), mid = e && my().lv[e.no]?.at;
  return `<button class="row1" data-show="${i}">${pic('television-simple')}<span><b>聽短劇</b><small>${mid ? `接著聽第 ${EP(e.no)} 集：${esc(e.zh)}` : n ? `聽完 ${n}／${b.list.length} 集` : `《${esc(b.zh)}》練聽平常講話的速度。講快黏在一起的，一句一句拆給你看。${b.list.length} 集`}</small></span>${ico('next')}</button>`;
}).join('');
// 考試：一級一列
const examRow = () => C().exams.map(exRow).join('');
const moreNos = () => C().more.flatMap(s => s.groups.flatMap(g => g.nos));
// 一段場合照主題分組，一組一格。s：第幾段（0 初階）
const tiles = (gs, s) => `<div class="grp">${gs.map((g, i) => { const n = g.nos.filter(x => state(x) === 'on').length; return `<button data-g="${i}" data-s="${s}">${ill(groupOf(g.name)) || pic(GPIC[g.name])}<b>${esc(g.name)}</b><small>${n ? `${n}／${g.nos.length}` : `${g.nos.length} 個場合`}</small></button>`; }).join('')}</div>`;
view('home', (root, { to }) => {
  const d = C(), zs = d.zero, ends = zs.filter(l => my().lv[l.no]?.end).length, next = route(), z = d.zby[next], no = z ? 0 : next, nx = d.by[no], due = dueItems(), rv = Math.min(due.length, 12), can = Object.keys(my().item).filter(i => i[0] === 'z').length;
  if (no && !nx) later().then(() => { if (root.isConnected) redraw(); }, () => {});
  const mid = !!(z ? my().lv[next]?.at : no && state(no) === 'half'), dark = next ? null : d.levels.find(l => !lit(l.no));
  const prep = warmup(next, due), label = mid ? '接著上次上' : doneToday().length ? '再學一個單元' : '開始上課';
  const plan = todayText(next, prep, mid), rule = lessonRule(next);
  const hero = z ? `<section class="hero today">${ill(sceneOf(st().lang, z.no), 'pl')}<small>${kindOf(z.no) || (ends ? '從零開始' : '從這裡開始')}　第 ${z.no % 100} 課</small><h2>${esc(z.title)}</h2><p>${rule ? esc(rule[0]) : `學會講「${esc(z.can)}」`}</p>${plan}<button class="cta" data-z="${z.no}">${label}</button></section>`
    : nx ? `<section class="hero today">${ill(sceneOf(st().lang, nx.no), 'pl')}<small>${mid ? '繼續練習' : '下一個場合'}</small><h2>${esc(nx.title)}</h2><p>${esc(nx.goal)}</p>${plan}<button class="cta" data-no="${nx.no}">${label}</button></section>` : no ? '<section class="hero"><small>前面的都上完了</small><h2>接下來是進階場合</h2><p>正在下載，連著網路等一下就好。</p></section>' : dark ? `<section class="hero">${ill(sceneOf(st().lang, dark.no), 'pl')}<small>${d.levels.length} 個場合都走過了，招牌亮了 ${d.levels.filter(l => lit(l.no)).length} 塊</small><h2>${esc(dark.title)}</h2><p>再來一次，這次不看字。講得完，招牌就亮。</p><button class="cta" data-no="${dark.no}">挑戰</button></section>` : `<section class="hero"><h2>招牌全亮了</h2><p>現在有的都學完了。快忘的句子會出現在「複習」，記得回來看看。</p></section>`;
  root.innerHTML = `<header class="hd"><h1 class="logo">開<i class="kou" role="img" aria-label="口"></i></h1>
      <div class="seg"><button data-lang="ja" aria-pressed="${st().lang === 'ja'}">日文</button><button data-lang="en" aria-pressed="${st().lang === 'en'}">英文</button></div>
      <button class="ic" data-set-open aria-label="設定">${ico('gear')}</button></header>
    <div class="earbar"${earBar() ? '' : ' hidden'}>${earBar()}</div>
    ${hero}
    <button class="row1" data-rules>${pic('lightbulb')}<span><b>為什麼這樣說</b><small>${st().lang === 'ja' ? '助詞和過去式，換情境練習' : '問句、單複數和過去式'}</small></span>${ico('next')}</button>
    ${ends ? `<button class="row1" data-tab="talk">${ill('chat', 'tiny')}<span><b>練口說</b><small>${saidToday() ? `今天開口 ${saidToday()} 次，再練一輪` : '對方問你馬上回，再演兩段情境'}</small></span>${ico('next')}</button>` : ''}
    ${rv ? `<button class="row1" data-tab="review">${pic('calendar-dots')}<span><b>複習 ${rv} 題</b><small>學過的用法和句子，現在再試一次</small></span>${ico('next')}</button>` : ''}
    ${ends ? manRows() + bookRows() + showRows() + examRow() : ''}
    ${road(ends)}
    <p class="secp studyRoad">入門先練用法和對話。接著穿插文法、禮貌說法和初階場合，再到進階場合。每一課都可以自己選。</p>
    <h2 class="sec" id="zero">從零開始<i>${can ? `會講 ${can} 句` : `${zs.length} 課`}</i>${zs.length - ends > 2 ? '<button class="lk" data-check>先考一考</button>' : ''}</h2>
    <div class="path">${zs.map(l => { const ok = my().lv[l.no]?.end; return `<button data-z="${l.no}" class="${ok ? 'ok' : l === z ? 'now' : ''}"><i>${ok ? ico('ok') : l.no - 100}</i><span><b>${esc(l.title)}</b><small>${esc(l.can)}</small></span></button>`; }).join('')}</div>
    ${ends ? '' : manRows() + bookRows() + showRows() + examRow()}
    <h2 class="sec" id="scene">真的會遇到的場合<i>${d.first.length} 個，初階</i></h2>
    <p class="secp">上完「從零開始」再來最順。急著用也可以直接挑。</p>
    ${tiles(d.groups, 0)}
    ${d.more.length ? `<h2 class="sec" id="more">進階場合<i>${moreNos().length} 個</i></h2>
    <p class="secp">比前面長。每個場合多一段練習：把一件事從頭講清楚，漏掉的對方會問你。</p>
    ${replyRow()}
    ${d.more.map(x => `<h3 class="sec3">${esc(x.title)}</h3><p class="secp">${esc(x.sub)}</p>${tiles(x.groups, x.id)}`).join('')}
    ${d.more.length < 2 ? '<p class="secp end">再難一點的 45 個（把事情講清楚、講理由，像退換貨、改班機、聊電影心得）還在做。</p>' : ''}` : ''}`;
  if (to) setTimeout(() => $('#' + to, root)?.scrollIntoView());               // 從「練口說」過來：直接停在那一段
  root.onclick = async e => {
    const b = e.target.closest('button');
    if (!b) return;
    if (b.hasAttribute('data-rules')) go('rules');
    else if (b.dataset.z) go('lesson', { no: +b.dataset.z });
    else if (b.dataset.to) $('#' + b.dataset.to, root).scrollIntoView({ behavior: 'smooth' });
    else if (b.hasAttribute('data-check')) go('check');
    else if (b.dataset.no) go('level', { no: +b.dataset.no });
    else if (b.dataset.g) go('group', { i: +b.dataset.g, s: +b.dataset.s });
    else if (b.dataset.kind) go('manners', { k: b.dataset.kind });
    else if (b.dataset.book) go('book', { i: +b.dataset.book });
    else if (b.dataset.show) go('show', { i: +b.dataset.show });
    else if (b.dataset.ex) go('exhome', { lv: b.dataset.ex });
    else if (b.dataset.tab) go(b.dataset.tab);
    else if (b.dataset.lang && b.dataset.lang !== st().lang) {
      st().lang = b.dataset.lang;
      save();
      const d = await course();
      if (st().lang !== d.lang || !root.isConnected) return;
      if (!st().set.quiet) warm(d.lang);
      redraw();
      $('#view').scrollTop = 0;
      idle(d);
    } else if (b.hasAttribute('data-set-open')) settings();
  };
});
view('group', (root, { i, s }) => {
  const d = C(), g = (s ? d.more.find(x => x.id === s).groups : d.groups)[i];
  if (s && !d.all) return fetching(root);
  root.innerHTML = `<div class="hd"><button class="ic" data-back aria-label="回去">${ico('back')}</button><h1>${esc(g.name)}</h1><span class="ic"></span></div>
    <div class="path scn2">${g.nos.map(n => C().by[n]).filter(Boolean).map(l => `<button data-no="${l.no}" class="${state(l.no) === 'on' ? 'ok' : state(l.no) === 'half' ? 'now' : ''}"><i>${state(l.no) === 'on' ? ico('ok') : ''}</i><span><b>${esc(l.title)}</b><small>${esc(l.goal)}</small></span>${ill(sceneOf(st().lang, l.no), 'tiny')}${lit(l.no) ? '<em class="kou on"></em>' : ''}</button>`).join('')}</div>`;
  root.onclick = e => { const b = e.target.closest('[data-no]'); if (b) go('level', { no: +b.dataset.no }); };
});

// ---------- 怎麼講才禮貌、文法：可以從頭上，也可以挑著上 ----------
view('manners', (root, { k = '怎麼講才禮貌' }) => {
  const S = C().man.filter(l => kindOf(l.no) === k), z = nextMan(k), early = S[0]?.after && !my().lv[100 + S[0].after]?.end;
  root.innerHTML = `<div class="hd"><button class="ic" data-back aria-label="回去">${ico('back')}</button><h1>${k}</h1><span class="ic"></span></div>
    <p class="secp mn">${KINDS[k][2]}</p>${early ? `
    <p class="secp">例句都是從「從零開始」那 ${S[0].after} 課來的，先上完那邊再來最順。</p>` : ''}
    <div class="path">${S.map(l => { const ok = my().lv[l.no]?.end; return `<button data-z="${l.no}" class="${ok ? 'ok' : l === z ? 'now' : ''}"><i>${ok ? ico('ok') : l.no % 100}</i><span><b>${esc(l.title)}</b><small>${esc(l.can)}</small></span></button>`; }).join('')}</div>`;
  root.onclick = e => { const b = e.target.closest('[data-z]'); if (b) go('lesson', { no: +b.dataset.z }); };
});

// ---------- 設定 ----------
function settings() {
  const s = st().set, ja = st().lang === 'ja';
  const row = (k, t, sub) => `<button class="set" role="switch" aria-checked="${k === 'kana' ? kanaOn() : !!s[k]}" data-k="${k}"><span>${t}<small>${sub}</small></span><i class="tg"></i></button>`;
  sheet(`<h2>設定</h2>
    ${row('quiet', '現在不方便出聲', canHear() ? '用點的把句子排出來，馬上知道對不對。上課的時候按右上角就能換' :'這個瀏覽器不能聽你講話，只能用這個方式')}
    ${row('hands', '麥克風自動打開', '不用每次都按，示範念完就換你講')}
    ${row('manual', '講完自己送出', '練習時可以停下來想，講完再按一下麥克風。每次最多錄 45 秒，超時留在原題')}
    ${ja ? row('zi', '上課順便認字', '每課認幾個剛剛講過的字') + row('roma', '顯示羅馬拼音', '日文下面的英文字母。會看假名之後可以關掉') + row('kana', '漢字上面標假名', s.kana === 'auto' ? '上完第 10 課會自己打開' : '關掉可以逼自己認漢字的念法') : ''}
    ${row('sub', '對話時顯示文字', '在各個場合練習時，把對方說的話寫出來')}
    <div class="set"><span>說話速度<small>示範和對方都會變</small></span><span class="seg">${[[.85, '慢'], [1, '正常'], [1.15, '快']].map(([v, t]) => `<button data-rate="${v}" aria-pressed="${s.rate === v}">${t}</button>`).join('')}</span></div>
    ${canHear() ? `<button class="set" data-mic><span>麥克風檢查<small>講了沒反應的時候，來這裡看看是哪裡的問題</small></span>${ico('next')}</button>` : ''}
    <div class="two" style="margin-top:18px"><button class="sub" data-bk>備份進度</button><button class="sub" data-rs>還原進度</button></div>
    <input type="file" accept=".json,application/json" hidden>
    <p class="src">你講的話在這支手機裡直接辨識，不會傳出去，錄音也不會存下來。進度只存在這支手機。<br>口說結果先看句子。點「看發音參考」可以看各個音的比對說明，語調高低沒有算進去。<br>例句選自 <a href="https://tatoeba.org" target="_blank" rel="noopener">Tatoeba</a>（CC BY 2.0 FR），<a href="credits.html" target="_blank">作者名單</a>。語音辨識用 ReazonSpeech、GigaSpeech 訓練的開放模型。招牌字型是 Google Fonts 的開放授權字型，圖示是 Phosphor Icons。</p>
    <div class="stack" style="margin-top:14px"><button class="lk" style="text-align:center" data-close>關閉</button></div>`, () => { setBody(); redraw(); });
  const sh = $('#sheet'), f = $('input[type=file]', sh);
  sh.onclick = async e => {
    const b = e.target.closest('button');
    if (!b) return;
    if (b.hasAttribute('data-mic')) { closeSheet(); micCheck(); return; }
    if (b.dataset.k === 'quiet') { setQuiet(!s.quiet); b.setAttribute('aria-checked', s.quiet); } else if (b.dataset.k) { s[b.dataset.k] = b.dataset.k === 'kana' ? !kanaOn() : !s[b.dataset.k]; b.setAttribute('aria-checked', s[b.dataset.k]); save(); setBody(); } else if (b.dataset.rate) { s.rate = +b.dataset.rate; $$('[data-rate]', sh).forEach(x => x.setAttribute('aria-pressed', x === b)); save(); } else if (b.hasAttribute('data-bk')) {
      const file = new File([backup()], `開口進度_${today()}.json`, { type: 'application/json' });
      if (navigator.canShare?.({ files: [file] })) { try { await navigator.share({ files: [file] }); } catch (x) { /* 他取消了 */ } } else { const a = document.createElement('a'); a.href = URL.createObjectURL(file); a.download = file.name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 4000); }
    } else if (b.hasAttribute('data-rs')) f.click();
  };
  f.onchange = async () => { try { restore(await f.files[0].text()); idle(await course()); closeSheet(); toast('進度還原好了'); } catch (x) { toast('這個檔案不是開口的備份'); } };
}
// 麥克風檢查：講一句看看，白話告訴他哪裡好、哪裡不好。詳細的可以複製給幫忙修的人看
function micCheck() {
  const ja = st().lang === 'ja';
  sheet(`<h2>麥克風檢查</h2><p class="mc1">按一下，念這一句：<br><b lang="${st().lang}">${ja ? 'すみません' : 'Excuse me'}</b>${ja ? '（sumimasen，不好意思）' : '（不好意思）'}</p>
    ${lamp('按一下，開始念')}<p class="heard"></p><div class="chk"></div>
    <div class="two"><button class="sub" data-copy>複製檢查結果</button><button class="cta" data-close>好了</button></div>`, hush);
  const sh = $('#sheet'), out = $('.chk', sh);
  let on = true;
  sh.onclick = async e => {
    if (!e.target.closest('[data-copy]')) return;
    const t = JSON.stringify({ 手機: navigator.userAgent, 主畫面打開: matchMedia('(display-mode:standalone)').matches || !!navigator.standalone, 語音辨識: EAR, 最近: log() });
    try { await navigator.clipboard.writeText(t); toast('複製好了'); } catch (x) { toast('複製不了，截圖也可以'); }
  };
  (async () => {
    while (on && out.isConnected) {
      const r = await hear(sh, null, [ja ? { t: 'すみません', r: 'sumimasen' } : { t: 'Excuse me' }]);
      if (!out.isConnected || r.gone) return;
      const g = log()[0] || {}, li = (ok, t) => `<p class="${ok ? 'y' : 'n'}">${ico(ok ? 'ok' : 'x')}<span>${t}</span></p>`, txt = r.alts?.[0] || '';
      out.innerHTML = r.err ? li(0, esc(ERR[r.err] || '剛剛沒聽成功，再按一次')) : [
        li(1, '麥克風打得開'),
        g.peak > .004 ? li(1, `有收到聲音${g.peak < .02 ? '，有點小聲，靠近一點會更準' : ''}`) : li(0, '收到的聲音幾乎是空的。看看有沒有戴著藍牙耳機、或手指擋住下面的麥克風'),
        txt ? li(1, `聽到的是「<b lang="${st().lang}">${esc(txt)}</b>」${ja && st().set.roma && romaOf(txt, C().kana) ? `（${esc(romaOf(txt, C().kana))}）` : ''}`) : li(0, r.some ? '有聲音，可是聽不出來在講什麼' : '沒有聽到人講話'),
        r.fit?.[0] <= 3 ? li(1, `跟要念的這句一樣，可以上課了${r.pro ? `。發音參考 ${points(r.pro)}%` : ''}`) : txt ? li(0, '跟要念的這句不太一樣，再念一次看看') : ''].join('');
    }
  })();
}
$('#shade').onclick = closeSheet;
document.addEventListener('click', e => { if (e.target.closest('[data-back]')) back(); });

// ---------- 換新版 ----------
// 背景程式（sw.js）換好新版會來問一聲：在外面的頁就馬上換，正在上課就等回到首頁再換。
let fresh = false;
const swap = n => { if (!fresh || !(n === 'hello' || TABS.includes(n)) || $('#sheet').classList.contains('on')) return; fresh = false; flush(); location.reload(); };
navigator.serviceWorker?.addEventListener('message', e => { if (e.data !== 'kk-new') return; e.ports[0]?.postMessage('ok'); fresh = true; swap(cur().n); });

// ---------- 分頁 ----------
whenShown(n => {
  swap(n);
  const nav = $('#nav'), on = TABS.includes(n), rv = on ? dueItems().length : 0;
  nav.hidden = !on;
  if (on) nav.innerHTML = [['home', '上課', 'home'], ['talk', '練口說', 'talk'], ['review', '複習', 'again'], ['pocket', '查句子', 'pocket']].map(([k, t, i]) => `<button data-n="${k}"${k === n ? ' aria-current="page"' : ''}>${ico(i)}${t}${k === 'review' && rv ? `<em>${rv}</em>` : ''}</button>`).join('');
});
$('#nav').onclick = e => { const b = e.target.closest('[data-n]'); if (b) go(b.dataset.n); };

// ---------- 開機 ----------
// 進階的場合、故事、短劇：畫面都好了、閒著的時候先抓下來，之後沒網路也能上
function idle({ lang, exams: levels }) {
  // 下載途中可以切換語言。整批都用排入時那門課的語言，避免拿英檢級別去抓日文題庫。
  setTimeout(async () => {
    await later(lang).catch(() => {});
    for (const kind of ['s', 't']) await tales(kind, lang).catch(() => {});
    for (const e of levels) await exams(e.id, lang).catch(() => {});
  }, 3000);
}
(async () => {
  setBody();
  watch($('#view'));
  try { await course(); } catch (e) { $('#view').innerHTML = `<div class="pg"><p class="empty">課程沒有下載下來。<br>連上網路再打開一次。</p></div>`; return; }
  go(st().seen.hi ? 'home' : 'hello', {}, { replace: true });
  if (st().seen.hi && !st().set.quiet) setTimeout(() => warm(st().lang), 500);      // 語音辨識先準備好，等一下按了就能講
  if (st().seen.hi) idle(C());
  if ('serviceWorker' in navigator && !/[?&]nosw/.test(location.search)) navigator.serviceWorker.register('sw.js').then(r => document.addEventListener('visibilitychange', () => { if (!document.hidden) r.update().catch(() => {}); })).catch(() => {});
})();
window.kk = { go, back, st, my, C };                                       // 自動測試用
