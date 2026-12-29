// 共用的小零件：圖示、提示、面板、放聲音、收音的燈。
import { st, my, save, star, addTalk, addSaid } from './store.js';
import { play, stop } from './voice.js';
import { listen, canHear, warm, EAR, onEar } from './ear.js';
import { esc, line, gloss, fitAt, words, chips, chipsHtml, bare, kkAt, beat } from './text.js';
import { setLexicon, setWords, musing } from './match.js';
import { jaDiff } from './ja-diff.js';
import { phones } from './phones.js';
import { PIC } from './pics.js';
import { move } from './ill.js';

export const $ = (q, r = document) => r.querySelector(q);
export const $$ = (q, r = document) => [...r.querySelectorAll(q)];
const I = {
  back: '<path d="m15 5-7 7 7 7"/>',
  x: '<path d="M6 6l12 12M18 6 6 18"/>',
  gear: '<path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2.2"/><circle cx="9" cy="17" r="2.2"/>',
  play: '<path d="M4 9.500v5h3.600L12.500 19V5L7.600 9.500z"/><path d="M16 9a4.200 4.200 0 0 1 0 6M18.600 6.400a8 8 0 0 1 0 11.200"/>',
  slow: '<circle cx="12" cy="12.500" r="7.500"/><path d="M12 8.500v4l2.500 1.800"/>',
  star: '<path d="m12 4 2.400 5 5.600.700-4.100 3.800 1.100 5.500L12 16.300 7 19l1.100-5.500L4 9.700 9.600 9z"/>',
  next: '<path d="m9 5 7 7-7 7"/>',
  rew: '<path d="m11.500 6.500-6.500 5.500 6.500 5.500zM19 6.500 12.500 12l6.500 5.500z"/>',
  ok: '<path d="m5 12.500 4.500 4.500L19 7.500"/>',
  home: '<path d="M4 5.500c3-1 5.500-.700 8 1 2.500-1.700 5-2 8-1V18c-3-1-5.500-.700-8 1-2.500-1.700-5-2-8-1z"/><path d="M12 6.500V19"/>',
  again: '<path d="M5 12a7.500 7.500 0 1 0 2.400-5.500"/><path d="M5 4v4.500h4.500"/>',
  talk: '<path d="M6.500 4.500h11a2.500 2.500 0 0 1 2.500 2.500v6.500a2.500 2.500 0 0 1-2.500 2.500H12l-4.500 4v-4h-1A2.500 2.500 0 0 1 4 13.500V7a2.500 2.500 0 0 1 2.500-2.500z"/><path d="M8.500 8.800h7M8.500 12h4.500"/>',
  pocket: '<circle cx="11" cy="11" r="6.200"/><path d="m15.700 15.700 4.300 4.300"/>',
  mic: '<rect x="9" y="3.500" width="6" height="11" rx="3"/><path d="M5.500 11.500a6.500 6.500 0 0 0 13 0M12 18v3"/>',
  mute: '<path d="M15 10.500v-4a3 3 0 0 0-5.800-1.100M9 9.500v2a3 3 0 0 0 4.700 2.500M5.500 11.500a6.500 6.500 0 0 0 10.900 4.800M18.500 11.500c0 .800-.100 1.500-.400 2.200M12 18v3M4.500 4.500l15 15"/>',
  del:'<path d="M9 5h11v14H9l-6-7z"/><path d="m12 9.500 5 5M17 9.500l-5 5"/>',
  big: '<path d="M9 4H4v5M15 4h5v5M9 20H4v-5M15 20h5v-5"/>',
  pause: '<path d="M8.500 5.500v13M15.500 5.500v13"/>',
  hush: '<path d="M4 9.500v5h3.600L12.500 19V5L7.600 9.500z"/><path d="m16.500 9.500 5 5M21.500 9.500l-5 5"/>',
  zh: '<path d="M12 3.500v17M5.500 7.500h13v7h-13z"/>',
};
// 試過幾次仍然看得到這一答的結果，不只靠顏色提示。
export function answer(root, ok, text) {
  const tag = $('.tag', root);
  tag.className = 'tag marked ' + (ok ? 'g' : 'missed');
  tag.setAttribute('role', 'status');
  tag.innerHTML = ico(ok ? 'ok' : 'x') + esc(text || tag.textContent);
}
export const ico = k => `<svg viewBox="0 0 24 24" aria-hidden="true">${I[k]}</svg>`;
export const pic = k => PIC[k] ? `<svg class="pi" viewBox="0 0 256 256" aria-hidden="true">${PIC[k]}</svg>` : '';

export const wait = ms => new Promise(r => setTimeout(r, ms));
export const shuffle = a => {
  a = [...a];
  for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; }
  return a;
};
export const head = (title, right = '') => `<div class="hd"><button class="ic" data-back aria-label="回去">${ico('back')}</button><h1>${esc(title)}</h1>${right || '<span class="ic"></span>'}</div>`;
export const sid = (l, k, i) => `${l.no}:${k}:${i}`;                      // 收藏用的代號
// 等他按其中一顆：回傳 data-a 的值；離開這一頁就回傳 null。
// 剛換上來的前 0.35 秒不算：上一頁的那一下會傳到這裡，連點兩下、或結果剛好這時候跳出來也一樣，整頁就跳過去了
export function choose(root) {
  const t0 = performance.now();
  return new Promise(res => {
    const f = e => { const b = e.target.closest('[data-a]'); if (b && root.contains(b) && performance.now() - t0 > 350) { root.removeEventListener('click', f); clearInterval(t); res(b.dataset.a); } };
    root.addEventListener('click', f);
    const t = setInterval(() => { if (!root.isConnected) { clearInterval(t); root.removeEventListener('click', f); res(null); } }, 200);
  });
}

let tt = 0;
export function toast(m, top = false) {                                     // top：放在上面，不擋到下面的按鈕
  const t = $('#toast');
  t.textContent = m;
  t.classList.toggle('top', top);
  t.classList.add('on');
  clearTimeout(tt);
  tt = setTimeout(() => t.classList.remove('on'), 2800);
}

let onClose = null;
export function sheet(html, after) {
  const s = $('#sheet');
  s.innerHTML = html;
  s.scrollTop = 0;
  s.classList.add('on');
  $('#shade').classList.add('on');
  onClose = after || null;
}
export function closeSheet() {
  if (!$('#sheet').classList.contains('on')) return false;
  $('#sheet').classList.remove('on');
  $('#shade').classList.remove('on');
  const f = onClose;
  onClose = null;
  f?.();
  return true;
}

// ---- 課程資料 ----
// 編號：1～30 初階的場合、101～120 從零開始的課、201～ 和 301～ 進階的場合、401～ 怎麼講才禮貌的課、501～ 文法的課、601～ 讀故事、701～ 聽短劇
const DATA = {}, LATER = {}, TALE = {};
// 可以跳著上的課是哪一組（不是的話是空的）
const KIND = { 4: '怎麼講才禮貌', 5: '文法' };
export const kindOf = no => KIND[Math.floor(no / 100)] || '';
export const isMan = no => !!kindOf(no), isZero = no => (no > 100 && no < 200) || isMan(no), stageOf = no => no > 200 && no < 400 ? Math.floor(no / 100) : 0;
// 一個場合裡所有的句子
const linesOf = l => [l.say.map(k => k.s), l.hear, l.trap, l.generic, l.sim.end, l.tell ? [l.tell.ask, l.tell.end, ...l.tell.pts, ...l.tell.pts.map(p => p.q)] : [], l.sim.turns.map(t => [t.npc, t.ans, t.info, Object.values(t.react).flat(), t.easy || []].flat())].flat(2);
function put(d, levels) {
  for (const l of levels) {
    d.by[l.no] = l;
    for (const k in l.word) d.dict[k] ??= l.word[k];
    for (const x of linesOf(l)) x.no = l.no;                             // 點字時先查這個場合自己的意思（free 在這裡是「有空」還是「免費」）
  }
}
const read = async f => { const r = await fetch(`data/${f}.json`); if (!r.ok) throw new Error('課程讀不到'); return r.json(); };
// 另外打包的那幾份，不出聲排句子、音標、比對用的詞典都併進同一份課程
function join(d, p) {
  Object.assign(d.tiles, p.tiles);
  Object.assign(d.kk ||= {}, p.kk);
  for (const k in p.lex) d.lex[k] = d.lex[k] ? `${d.lex[k]}|${p.lex[k]}` : p.lex[k];
}
// 進階的場合另外打包（data/ja2.json、ja3.json），一打開不用等它，用到或閒著的時候才抓，抓來併進同一份課程。抓不到（沒網路）會丟錯誤，下次再試
export function later(lang = st().lang) {
  const d = DATA[lang];
  if (d.more.length && !$('#signs2')) document.head.insertAdjacentHTML('beforeend', '<link id="signs2" rel="stylesheet" href="css/signs2.css">');      // 招牌的字型也是用到才抓
  return LATER[lang] ||= Promise.all(d.more.map(s => read(lang + s.id))).then(ps => {
    for (const p of ps) {
      put(d, p.levels);
      d.levels.push(...p.levels);
      Object.assign(d.boss, p.boss);
      join(d, p);
    }
    d.all = true;
    if (st().lang === lang) learn(lang);
  }).catch(e => { LATER[lang] = null; throw e; });
}
// 讀故事（data/ja_s.json）、聽短劇（ja_t.json）也是另外一包，用到或閒著的時候才抓，都放進 d.sby（編號 → 那一話、那一集）
export function tales(kind = 's', lang = st().lang) {
  const d = DATA[lang], k = `${lang}_${kind}`;
  return TALE[k] ||= read(k).then(p => {
    for (const s of p.story) {
      for (const x of [s.title, s.tip, ...s.new, ...s.say || [], ...s.pages.flatMap(g => g.x), ...s.asks.flatMap(q => [q, ...q.opts]), ...(s.fast || []).flatMap(f => f.ex)]) x.no = s.no;
      d.sby[s.no] = s;
    }
    Object.assign(d.boss, p.boss);
    join(d, p);
    if (st().lang === lang) learn(lang);
  }).catch(e => { TALE[k] = null; throw e; });
}
// 考試的題目：一級一包（data/ja_n5.json、data/en_g1.json），跟課文分開，放進 d.xs（級別 → 題目）。點一個字查得到中文，是因為那張對照表也放進 d.sby
export function exams(id, lang = st().lang) {
  const d = DATA[lang], k = `${lang}_${id}`;
  return TALE[k] ||= read(k).then(p => { d.xs[id] = p; d.sby['x' + id] = { gl: p.gl }; join(d, p); }).catch(e => { TALE[k] = null; throw e; });
}
const learn = lang => { const d = DATA[lang]; if (d.lex) setLexicon(d.lex); setWords(lang, Object.values(d.zby).flatMap(l => Object.keys(l.word)), Object.keys(d.dict)); };      // 比對用的詞典
const usedLater = lang => Object.keys(st()[lang].lv).some(n => stageOf(+n));
export async function course(lang = st().lang) {
  if (!DATA[lang]) {
    const d = await read(lang);
    d.by = {};
    d.dict = { ...d.common };
    put(d, d.levels);
    d.first = [...d.levels];                                             // 初階那 30 個
    d.more ||= [];
    d.all = !d.more.length;
    d.zero ||= [];                                                       // 從零開始的課
    d.story ||= [];                                                      // 讀故事的目錄，一本一本
    d.show ||= [];                                                       // 聽短劇的目錄，一齣一齣
    d.exams ||= [];                                                      // 有哪幾級的考試
    d.xs = {};
    d.sby = {};
    d.man ||= [];                                                        // 怎麼講才禮貌、文法的課：走法跟從零開始一樣，只是可以跳著上
    d.zby = Object.fromEntries([...d.zero, ...d.man].map(l => [l.no, l]));
    d.snd = {};                                                          // 教過的每一塊 → 聲音，點那一塊就念給他聽
    for (const l of Object.values(d.zby)) for (const s of l.steps) for (const x of ['grid', 'change'].includes(s.k) ? s.items : s.k === 'block' ? [s] : []) d.snd[chips(lang, x, l.word)[0]?.j] ??= x.a;
    DATA[lang] = d;
  }
  if (st().lang === lang) learn(lang);
  if (!DATA[lang].all && usedLater(lang)) await later(lang).catch(() => {});      // 上過進階的：複習、查句子都用得到，先抓好
  for (const [t, k] of [['r', 's'], ['f', 't']]) if (Object.keys(st()[lang].item).some(id => id[0] === t)) await tales(k, lang).catch(() => {});      // 故事講過一遍的句子、短劇裡講快的講法，也會回來複習
  return DATA[lang];
}
export const C = () => DATA[st().lang];
// 上到第 no 課為止教過的字典
export function taught(no = 999, more) { const o = {}; for (const l of C().zero) if (l.no <= no) Object.assign(o, l.word); return Object.assign(o, isMan(no) ? C().zby[no]?.word : null, more); }
export const url = h => `audio/${st().lang}/${h}.mp3`;
export const pickA = x => url(x.a[Math.floor(Math.random() * x.a.length)]);
export const urls = l => [...new Set(linesOf(l).flatMap(x => x.a.map(url)))];

// ---- 放聲音 ----
// 聲音念到哪，字就亮到哪：box 裡有 data-w（幾拍）、data-g（後面停多久）的東西照順序亮；整句寫在一起的（.w），拍數自己算
export function follow(box) {
  const at = [], lang = st().lang;
  let els = $$('[data-w]:not(.w)', box), t = 0;
  if (!els.length) els = $$('.w', box);
  for (const e of els) { const [w, g] = e.classList.contains('w') ? beat(lang, e.dataset.w) : [+e.dataset.w, +e.dataset.g || 0]; at.push([t, t + w]); t += w + g; }
  const end = at.length ? at[at.length - 1][1] : 1;
  const long = box.scrollHeight > box.clientHeight + 4 && box.classList.contains('hintbox');      // 答案太長要捲的，念到哪捲到哪
  return p => els.forEach((e, i) => { const on = p >= 0 && p <= 1.02 && p * end >= at[i][0] - .1 && p * end < at[i][1] + .1; if (on && long && !e.classList.contains('on')) e.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); e.classList.toggle('on', on); });
}
// o.v：用第幾個人的聲音（沒寫就隨機）；o.box：字要跟著亮的那一塊
export function speak(x, o = {}) {
  const p = play(o.url || (o.v === undefined ? pickA(x) : url(x.a[o.v] || x.a[0])), { rate: (o.rate || 1) * st().set.rate, onLevel: o.onLevel, onProg: o.box ? follow(o.box) : null });
  if (o.box) { const end = move(o.box); p.then(end, end); }                // 圖跟著聲音動
  return p;
}
export { stop };
// 點譯文或泡泡空白處聽整句，詞塊仍能單獨聽。對話重選答案時一起換掉聲音。
export function replayLine(b, x) {
  b._line = x;
  if ($('.linebtns', b)) return;
  b.insertAdjacentHTML('beforeend', `<div class="linebtns"><button data-line="all" aria-label="重聽這一整句">${ico('play')}整句</button><button data-line="slow" aria-label="放慢聽這一句">${ico('slow')}慢聽</button></div>`);
  b.addEventListener('click', async e => {
    const key = e.target.closest('[data-line]');
    if (!key && e.target.closest('button,.cp,.w,.mn,.by')) return;
    const slow = key?.dataset.line === 'slow', target = key || $('[data-line=all]', b);
    const p = b._reading = speak(b._line, { v: 0, rate: slow ? .68 : 1, box: b });
    b.classList.add('reading');
    target.classList.add('on');
    await p;
    if (b._reading === p) {
      b.classList.remove('reading');
      $$('.linebtns .on', b).forEach(t => t.classList.remove('on'));
    }
  });
}
addEventListener('kk-silent', () => toast('這句的聲音抓不下來，看看有沒有網路', true));

// 句子旁邊的按鈕：放、慢放、收藏
const REG = new Map();
let rid = 0;
export function reg(x) { const id = 'r' + (++rid % 4000); REG.set(id, x); return id; }
export function btns(x, id, more = '') {
  const r = reg(x), on = id && my().mine.includes(id);
  return `<span class="pb"><button data-play="${r}" aria-label="放聲音">${ico('play')}</button><button class="slow" data-slow="${r}" aria-label="放慢">慢</button>${id ? `<button class="st" data-star="${id}" aria-pressed="${on}" aria-label="收藏">${ico('star')}</button>` : ''}${more}</span>`;
}
// 一句一列：外語、圖、中文、放聲音
export const item = (x, cs, art, more = '', id) => `<div class="it hl">${chipsHtml(cs)}<div class="itb">${art}<p>${esc(x.zh)}${more}</p>${btns(x, id)}</div>${whom(x)}</div>`;
// 這一句能對誰講（tools/build.py 標的 u）：1 對誰都可以、2 對長輩主管客戶要換一句、3 先不要對他們講、4 只對熟的朋友講。後面三種點開看怎麼換、為什麼
export const WHOM = { 1: '對誰講都可以', 2: '對長輩、主管、客戶要換一句', 3: '對長輩、主管、客戶先不要講', 4: '只對熟的朋友講', 5: '看你在講什麼，上面有寫' };
export const whom = x => !x.u ? '' : x.u === 1 ? `<p class="whom">${WHOM[1]}</p>` : `<button class="whom" data-whom="${reg(x)}">${WHOM[x.u]}${ico('next')}</button>`;
function whomSheet(x) {
  const L = st().lang, b = C().boss[bare(L, x.t)], pal = x.u === 4;
  if (!b) return;
  sheet(`<h2>${b.t ? pal ? '對其他人，這樣講' : '對長輩、主管、客戶，這樣講' : pal ? '這一句，只對熟的朋友講' : '這一句，先不要對長輩、主管、客戶講'}</h2>
    <div class="it">${line(L, b.t ? b : x)}${btns(b.t ? b : x)}</div>
    <p class="note">${esc(b.why)}${/[。！？]$/.test(b.why) ? '' : '。'}</p>
    <p class="was">${b.t ? pal ? '你學的這句，只對熟的朋友、家人講。跟店員、剛認識的人，也用上面那句。' : '你學的這句不用改，對店員、朋友、剛認識的人講剛剛好。' : pal ? '對店員、剛認識的人、長輩、主管，都先不要這樣講。' : '對店員、朋友、剛認識的人講沒關係。'}</p>
    <button class="cta" data-close>知道了</button>`);
}
// 上課用的大按鈕：有寫字，看得懂是做什麼的
export function hearBtns(x) { const r = reg(x); return `<div class="hb"><button data-play="${r}">${ico('play')}再聽一次</button><button data-slow="${r}">${ico('slow')}放慢聽</button></div>`; }
export const lineOf = (x, o) => line(st().lang, x, o);
export const hideTip = () => { $('#tip').classList.remove('on'); $$('.w.at').forEach(x => x.classList.remove('at')); };
// 故事裡的字：打包的時候就查好了，照著顯示。好幾個字才是一個意思的（いっしょ に、pick up），整塊一起亮
function tale(w, ln, gl) {
  const [t, k, zh, n] = gl[+w.dataset.z], all = $$('.w', w.closest('.fo')), z = x => x?.dataset.z === w.dataset.z;
  let a = all.indexOf(w), b;
  const at = a;
  while (z(all[a - 1])) a--;
  a = at - (at - a) % n;                                                   // 同一塊連著出現兩次：只亮他點的那一次
  b = a + n;
  const near = x => x ? x.dataset.w.toLowerCase().replace(/’/g, "'").replace(/^[^a-z0-9]+|[^a-z0-9]+$/g, '') : undefined;
  return { w: t, k: k || t, zh, p: near(all[a - 1]), n: near(all[b]), els: all.slice(a, b) };
}

document.addEventListener('click', e => {
  if (e.target.closest('#sheet [data-close]')) { closeSheet(); return; }
  const wb = e.target.closest('[data-whom]');
  if (wb) { const x = REG.get(wb.dataset.whom); if (x) whomSheet(x); return; }
  const b = e.target.closest('[data-play],[data-slow],[data-star]');
  if (b) {
    if (b.dataset.star) {
      const on = star(b.dataset.star);
      b.setAttribute('aria-pressed', on);
      toast(on ? '收藏好了，在「查句子」裡找得到' : '從收藏拿掉了');
      return;
    }
    const x = REG.get(b.dataset.play || b.dataset.slow);
    if (x) speak(x, { rate: b.dataset.slow ? .68 : 1, v: 0, box: b.closest('.hl') });
    return;
  }
  const cp = e.target.closest('.cp:not(.off)'), au = cp && (C()?.snd[cp.dataset.k] || C()?.snd[cp.dataset.b]);   // 併了小字的（これを）沒有自己的聲音，念那個詞
  if (au) { cp.classList.add('on'); play(url(au[0]), { rate: st().set.rate }).then(() => cp.classList.remove('on')); return; }
  const w = e.target.closest('.w'), was = w?.classList.contains('at');
  hideTip();
  if (!w || was || w.closest('[data-o]')) return;                        // 選項裡的字不查，免得選答案時跳出來
  const ln = w.closest('[data-lang]')?.dataset.lang || st().lang, d = C(), own = d?.by[w.closest('[data-no]')?.dataset.no];
  const s = w.dataset.z && d?.sby?.[w.closest('[data-no]')?.dataset.no];
  const cz = !s && d && w.closest('.ln')?.dataset.cz, z = d?.zby?.[w.closest('[data-no]')?.dataset.no];
  let g = s ? tale(w, ln, s.gl) : cz ? fitAt(ln, w, JSON.parse(cz), own ? taught(999, own.word) : z ? taught(z.no, z.word) : taught(), own ? d.common : d.dict) : {};      // 這個字在這一句的意思；沒有另外寫的就查字典
  if (!g.zh && own) g = gloss(ln, w, { ...d.common, ...own.word });
  if (!g.zh) g = gloss(ln, w, d?.dict || {});
  if (!g.zh) return;
  const tip = $('#tip'), kk = ln === 'en' ? kkOf(g.w, g.p, g.n) : g.k !== g.w ? g.k : '';
  (g.els || [w]).forEach(x => x.classList.add('at'));
  tip.innerHTML = `<b lang="${ln}">${esc(g.w)}${kk ? ` <i>${ln === 'en' ? `[${esc(kk)}]` : esc(kk)}</i>` : ''}</b>${esc(g.zh)}${g.was ? `<small>平常是「${esc(g.was)}」</small>` : ''}`;
  tip.style.left = tip.style.top = '0px';
  tip.classList.add('on');
  const r = w.getBoundingClientRect(), tw = tip.offsetWidth, th = tip.offsetHeight;
  tip.style.left = Math.max(10, Math.min(innerWidth - tw - 10, r.left + r.width / 2 - tw / 2)) + 'px';
  tip.style.top = (r.top - th - 8 > 6 ? r.top - th - 8 : r.bottom + 8) + 'px';
});
// 英文的音標（KK）。prev、next：前後的字（live music 跟 I live 念法不同）
export function kkOf(t, prev, next) {
  const K = C().kk || {}, W = t.toLowerCase().replace(/’/g, "'").replace(/[^a-z0-9:$' -]/g, '').split(' ').filter(Boolean);
  return W.map((x, i) => kkAt(K, x, W[i - 1] || prev, W[i + 1] || next) || x.split('-').map(y => K[y] || '').join('-')).join(' ')
    .replace(/ɚ([ˋˏ]?)(?=[ɑæəʌɔɛeɪiouʊɝɚ])/g, 'ə$1r').replace(/^[\s-]+$/, '');      // 課本寫 around [əˋraʊnd]，不寫 [ɚˋaʊnd]
}

// 場合上到哪：on 整個上完、half 上到一半、空的還沒碰。lit：不看字也辦成過，招牌才亮
export const state = no => { const v = my().lv[no]; return v?.end ? 'on' : v && (v.p || v.done?.length || v.tries) ? 'half' : ''; };
export const lit = no => !!my().lv[no]?.pass;
// 下一個場合：先找同一段裡上到一半的、還沒上的，這一段都上完了就換後面那一段。skip：剛上完的這個
export function nextNo(skip = 0) {
  const d = C(), all = [[0, d.groups], ...d.more.map(s => [s.id, s.groups])], from = Math.max(0, all.findIndex(s => s[0] === stageOf(skip)));
  for (const [, gs] of [...all.slice(from), ...all.slice(0, from)]) {
    const nos = gs.flatMap(g => g.nos).filter(n => n !== skip), n = nos.find(n => state(n) === 'half') || nos.find(n => !state(n));
    if (n) return n;
  }
  return 0;
}
// 從零開始：下一課是哪一課（全部上完是 undefined）
export const nextZero = () => C().zero.find(l => !my().lv[l.no]?.end), nextMan = kind => C().man.find(l => kindOf(l.no) === kind && !my().lv[l.no]?.end);
// 這個場合的招牌。live：跟著對方的聲音亮
export const board = (l, cls = '') => `<div class="board ${cls}" style="--sc:${l.sg?.c || '#1b1812'};--w:${l.sg?.w || 4}"><b class="${l.sg?.f || ''}" lang="${st().lang}">${esc(l.sign)}</b></div>`;

// ---- 收音的燈 ----
// rest：示範還在放，先暗著
export const lamp = (t = '按一下，再開口講', rest = false) => `<div class="mc"><button class="lamp${rest ? ' rest' : ''}" data-s="idle" aria-label="${esc(t)}">${ico('mic')}</button><span class="lamphint" data-t="${esc(t)}">${rest ? '先聽完' : esc(t)}</span></div>`;
export const ERR = {
  'not-allowed': '麥克風沒有允許。把「開口」整個關掉再打開，會再問一次，按「允許」。還是不行，到手機「設定 › App › Safari › 麥克風」改成「詢問」',
  'audio-capture': '這台找不到麥克風',
  dead: '麥克風打開了，可是收不到聲音。把「開口」整個關掉再打開試試',
  busy: '麥克風正在被別的 App 用，關掉它再試一次',
  nonet: '語音辨識還沒下載好。連上網路，會自動接著下載',
  noear: '語音辨識打不開。把「開口」整個關掉再打開試試',
  broken: '剛剛沒聽成功，再按一次',
  'service-not-allowed': '瀏覽器不讓網頁用語音辨識',
  'language-not-supported': '這個瀏覽器聽不懂這個語言',
  network: '現在連不上語音辨識，等一下再試',
  none: '這個瀏覽器不能聽你講話，改用 iPhone 的 Safari 或電腦的 Chrome',
};
// 語音辨識下載到哪了：第一次要先下載，之後沒網路也能用
const mb = n => Math.round(n / 1e6);
export const earText = e => e.s === 'get' && e.left ? `語音辨識下載中　${Math.floor(e.p * 100)}%` : e.s === 'get' || e.s === 'load' ? '語音辨識準備中…' : '';
export function earBar() {
  const e = EAR, b = e.s === 'get' && e.left ? `<b>${earText(e)}</b><small>聽你講話要用的，共 ${mb(e.size)} MB，只要下載這一次</small><i><i style="width:${(e.p * 100).toFixed(1)}%"></i></i>` : e.s === 'bad' ? `<b>${e.net ? '語音辨識還沒下載好' : '語音辨識打不開'}</b><small>${e.net ? '連上網路，會自動接著下載' : '把「開口」整個關掉再打開試試'}</small>` : '';
  return b && !st().set.quiet ? b : '';
}
onEar(() => { const b = $('.earbar'); if (b) { const h = earBar(); b.hidden = !h; b.innerHTML = h; } });
// ---- 對話 ----
// 對話停在最後一句：底下的東西變高（排句子的塊、提示），對話就變矮，要再捲一次，不然對方說的話會被切掉一截。他自己往上滑去看前面的，就不拉他回來
export function tail(chat) {
  let hold = false;
  const down = () => { hold = false; chat.scrollTo({ top: chat.scrollHeight, behavior: 'smooth' }); };
  for (const e of ['touchmove', 'wheel']) chat.addEventListener(e, () => { hold = true; }, { passive: true });
  new ResizeObserver(() => hold || down()).observe(chat);
  return down;
}

// ---- 出聲／不出聲 ----
// 上課畫面右上角那顆：按一下就換，正在等他念的那一步馬上跟著換，不用跑去設定。換過就記住，下次打開還是一樣。
// 「先不用麥克風」（mute）只管這一次：語音辨識下載好了、他自己按回「出聲」、或下次打開「開口」，就會再用麥克風
let mute = false, flipped = null;
onEar(e => { if (e.s === 'ok') mute = false; });
export const noMic = () => { mute = true; };
export const quiet = () => st().set.quiet || mute || !canHear();
const face = () => quiet() ? `${ico('mute')}不出聲` : `${ico('mic')}出聲`;
export const modeBtn = () => canHear() ? `<button class="mode" data-mode aria-pressed="${quiet()}">${face()}</button>` : '<span class="ic"></span>';
export const showMode = () => $$('[data-mode]').forEach(b => { b.innerHTML = face(); b.setAttribute('aria-pressed', quiet()); });
export function setQuiet(q) { st().set.quiet = q; mute = false; save(); if (!q) warm(st().lang); showMode(); flipped?.('flip'); }
export const onFlip = () => new Promise(r => { flipped = r; });            // 等他按那一顆
document.addEventListener('click', e => { if (!e.target.closest('[data-mode]')) return; setQuiet(!quiet()); toast(quiet() ? '不出聲：改成用點的排句子。要出聲再按一次' : '出聲：按麥克風，開口講', true); });
const NOMIC = '<button class="lk in" data-a="nomic">先不用麥克風，繼續上課</button>';
export const micErr = r => ERR[r.err] ? `${esc(ERR[r.err])}<br>${NOMIC}` : r.timeout ? '錄到 45 秒了，這次沒送出。想好再按麥克風' : r.some ? '這次沒聽清楚，想好再按麥克風' : '沒聽到聲音，想好再按麥克風';
// 只引用辨識器的第一個逐字稿，不把照題目猜出的答案寫成他講的話。
export function heardText(raw, x, full = false, offer = false) {
  if (!raw) return '';
  if (st().lang !== 'ja') return `辨識成 <b>${esc(raw)}</b>`;
  const v = jaDiff(x?.t, raw);
  if (!v) return `手機聽成 <b lang="ja">${esc(raw)}</b>`;
  const { start, end, want, where, what } = v;
  const part = start === end ? '<i class="gap" aria-label="這裡沒聽到"></i>' : `<mark>${esc(raw.slice(start, end))}</mark>`;
  let info = where + what;
  if (full && want) {
    const key = v.single && x.t.replace(/[<>]/g, '').split(/\s+/).map(w => w.replace(/[、。，．,.!?！？…・「」『』（）()]/g, '')).filter(Boolean)[v.index];
    const a = key && C().snd[key], zh = a && C().dict[key];
    const why = want === 'ー' && start === end ? '示範的長音多一拍' : /^[っッ]$/.test(want) && start === end ? '示範在這裡停一拍' : `示範是「${esc(want)}」`;
    info = `${where}的${why}${zh && want === v.word ? `<span>（${esc(zh)}）</span>` : ''}`;
    if (a) info += `<button class="lk" data-play="${reg({ a })}">${ico('play')}聽這個詞</button>`;
  } else if (offer && !full) info += '<button class="lk" data-a="show">對照答案</button>';
  return `手機聽成 <b lang="ja" class="asrJa">${esc(raw.slice(0, start))}${part}${esc(raw.slice(end))}</b><span class="diffJa">${info}</span>`;
}
export const retryText = (raw, x, full, offer) => musing(st().lang, raw || '') ? '慢慢想，想好了再按麥克風' : heardText(raw, x, full, offer) || '沒聽清楚，想好再試';
let L = null, waiting = null;
// 先停收音，再放示範、詞塊或自己的錄音。保留原題和已排好的字，不把喇叭的聲音算成作答。
const replayed = new WeakSet();
document.addEventListener('click', e => {
  const d = e.target.closest('.scr');
  if (!d || e.target.closest('[data-a],[data-un],[data-whom]') || !e.target.closest('.bub,.cp,[data-play],[data-slow],[data-h]')) return;
  const b = $('.lamp', d);
  if (!b) { if ($('.wait', d)) replayed.add(d); return; }
  replayed.add(b);
  if (L?.button === b) { L.replay = true; L.cancel(); }
}, true);
// 開始聽。xs：可能要講的句子，最該講的放第一個。ready：示範放完沒（設成自動打開的，放完才開始聽）
// now：他剛剛按的就是「再念一次」，不用再按一次燈。o：{ sil, max, long } 一次講好幾句的時候，停多久才算講完、最長聽多久（ear.js）
// 回傳 { alts, fit, as, pro, clip, ms }；沒聲音是 { silent:true }；中途離開是 { gone:true }
export async function hear(root, ready, xs = [], now = false, o = {}) {
  const b = $('.lamp', root), h = $('.heard', root), t = $('.lamphint', root);
  const hint = x => { if (t) t.textContent = x || (b.classList.contains('rest') ? '先聽完' : t.dataset.t); };
  if (!b) return { gone: true };
  const practice = xs.length > 0 && !root.hasAttribute('data-timed') && root.id !== 'sheet';
  const manual = practice && st().set.manual;
  if (h) {
    h.setAttribute('role', 'status');
    if (o.retry?.clip && h.textContent) {
      const replay = document.createElement('button');
      replay.className = 'take';
      replay.innerHTML = ico('play') + '我念的';
      replay.onclick = () => play(o.retry.clip);
      h.append(replay);
    }
  }
  const reviewing = replayed.delete(root) || replayed.has(b);
  const auto = st().set.hands && !b.dataset.hold && !o.retry && !reviewing;
  if (!now && (!auto || ready)) {                                                  // 要他自己按才開始（設定裡可以改成自動）
    delete b.dataset.hold;
    b.dataset.s = 'idle';
    hint();
    const go = await new Promise(r => { waiting = r; b._tap = () => r(true); if (auto) ready.then(() => { if (!replayed.has(b)) r(b.isConnected); }); });
    waiting = null;
    if (!go) return { gone: true };
  }
  replayed.delete(b);
  b._tap = null;
  b.classList.remove('rest');
  b.dataset.s = 'busy';
  stop();
  hint('等一下…');
  let me = null;
  L = null;
  me = L = listen({
    ...(practice ? { wait: 15000, sil: 2200 } : {}), ...o, ...(manual ? { manual, max: 45000 } : {}),
    lang: st().lang, wants: xs.map(x => x.t), phs: o.many ? [] : xs.map(x => phones(st().lang, x, chips(st().lang, x, {}, C().common))?.ph || null),
    onLive: (on, think) => {
      if (!b.isConnected || L !== me) return;
      b.dataset.s = on ? 'live' : think ? 'busy' : 'idle';
      b.setAttribute('aria-label', on ? '講完了，送出' : t.dataset.t);
      if (on && h) h.textContent = '';
      hint(on ? manual ? '講完再按一下送出' : '在聽，講完也能按一下' : think ? '聽聽看…' : '');
    },
    onText: x => { if (h && !manual && x) h.innerHTML = practice ? heardText(x) : esc(x); },
    onVol: v => b.style.setProperty('--v', v.toFixed(2)),
    onWait: e => {                                                       // 還在下載：告訴他到哪裡了，不想等可以先不用麥克風
      if (!b.isConnected) return;
      hint(e ? earText(e) || '語音辨識準備中…' : '等一下…');
      if (h && e?.left && !$('[data-a=nomic]', h)) h.innerHTML = `下載好了會自己開始聽${root.id === 'sheet' ? '' : `<br>${NOMIC}`}`; else if (h && !e) h.textContent = '';
    },
  });
  me.button = b;
  b._tap = () => me.finish();
  const r = await me.result;
  if (L === me) L = null;
  b._tap = null;
  if (me.replay && b.isConnected) {
    b.style.removeProperty('--v');
    if (h) h.textContent = '已暫停收音，聽完再按麥克風';
    return hear(root, null, xs, false, { ...o, retry: null });
  }
  if (!b.isConnected || r.err === 'cancel' || r.err === 'replaced') return { gone: true };
  b.dataset.s = 'idle';
  b.style.removeProperty('--v');
  hint();
  addTalk(r.ms);
  if (r.alts?.length) addSaid();
  if (r.err || r.silent || !r.alts?.length) b.dataset.hold = 1;          // 有狀況、沒人講話就改成等他自己按，不要一直開著麥克風
  if (ERR[r.err]) toast(ERR[r.err]);
  return r;
}
export function hush() { waiting?.(false); waiting = null; L?.cancel(); L = null; stop(); hideTip(); }
document.addEventListener('click', e => { const b = e.target.closest('.lamp'); if (b) b._tap?.(); });
export { canHear, words, esc };
// 漢字上面的假名：一開始東西太多會看花，上完第 10 課才自動出現（設定裡可以自己開關）
export const kanaOn = () => st().set.kana === 'auto' ? !!st().ja.lv[110]?.end : !!st().set.kana;
export function setBody() {
  const s = st().set;
  document.body.classList.toggle('nokana', !kanaOn());
  document.body.classList.toggle('noroma', !s.roma);
}
