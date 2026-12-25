// 上課：一個畫面只做一件事，照順序一步一步走。沒教過的不會考。
// 從零開始的課、每個場合的句子、複習，全部都是同一種走法，只是步驟不同（步驟從 steps.js 或課文來）。
import { $, $$, C, ico, pic, lamp, hear, hearBtns, speak, quiet, hush, esc, wait, shuffle, choose, kkOf, ERR } from './ui.js';
import { st, save } from './store.js';
import { judge, hit, plain, kanaOf } from './match.js';
import { preload, play } from './voice.js';
import { chips, chipsHtml, chipHtml, bigHtml, rubyHtml } from './text.js';

const L = () => st().lang;
const src = h => `audio/${L()}/${h}.mp3`;

// ---- 判斷有沒有講到：每一塊實在的字都要出現（すみません、please 這種客氣話漏掉沒關係）----
const SOFT = new Set(['すみません', 'はい', 'いいえ', 'あの', 'じゃあ', 'please', 'excuse me', 'sorry', 'thanks', 'thank you', 'yes', 'no', 'and', 'so', 'oh', 'hi', 'hello']);
const NAMES = new Set(['リン', 'alex', 'lin']);                                 // 課文裡的姓名：講自己的也算對
function core(x, cs) {
  const hard = cs.filter(c => !SOFT.has(c.k)), use = hard.length ? hard : cs;
  if (L() === 'en') return use.map(c => [c.k.split(' ').filter(w => !NAMES.has(w)).join(' ')]).filter(g => g[0]);
  return use.flatMap(c => NAMES.has(c.k) ? c.keys.slice(1).map(k => [k]) : [[plain('ja', c.k), kanaOf(c.k)]]);
}
function verdict(x, cs, alts) {
  const need = core(x, cs), r = judge(L(), x.t, need, alts);
  if (r.level === 2 || !cs.some(c => c.k.split(' ').some(w => NAMES.has(w)))) return r;
  const h = alts.find(a => hit(L(), need, a));
  return h ? { ...r, level: 2, heard: h } : r;
}
const tell = v => { window.__ok = v; };                                    // 自動測試用：現在的正確答案

// ---- 畫面：上面進度，中間一件事，下面一顆最該按的按鈕 ----
function scr(box, tag, mid, foot, cls = '') {
  const d = document.createElement('div');
  d.className = 'scr in ' + cls;
  d.innerHTML = `<div class="tag">${tag}</div><div class="mid hl">${mid}</div><div class="foot">${foot}</div>`;
  box.replaceChildren(d);
  return d;
}
const NAME = () => L() === 'ja' ? '日文' : '英文';
// 先放一次示範，放完才換他：上面那行字會跟著變，麥克風亮起來
async function demo(d, s, then) {
  await wait(260);
  if (!d.isConnected) return;
  $('.lamp', d)?.classList.add('rest');
  await speak(s, { v: 0, box: $('.hl', d) });
  $('.lamp', d)?.classList.remove('rest');
  if (d.isConnected && $('.tag', d).textContent === '先聽') setTag(d, then, 'now');
}
const setTag = (d, t, cls = '') => { const e = $('.tag', d); e.innerHTML = t; e.className = 'tag ' + cls; };
const setFoot = (d, h) => { const f = $('.foot', d); f.innerHTML = h; f.classList.remove('up'); void f.offsetWidth; f.classList.add('up'); };
const next = (t = '下一步', a = 'next') => `<div class="stack"><button class="cta" data-a="${a}">${t}</button></div>`;
// 下面的麥克風。left、right：[代號, 字]；不出聲模式換成一顆大按鈕
const micFoot = (label, { left, right, said = '念好了' } = {}) => {
  const lk = b => b ? `<button class="lk" data-a="${b[0]}">${b[1]}</button>` : '';
  return quiet()
    ? `<div class="stack"><button class="cta" data-a="said">${said}</button></div>${left || right ? `<div class="lrow q"><span>${lk(left)}</span><span></span><span>${lk(right)}</span></div>` : ''}`
    : `<p class="heard"></p><div class="lrow"><span>${lk(left)}</span>${lamp(label)}<span>${lk(right)}</span></div>`;
};

// 等他講一次。回傳 { lv, heard }；按了旁邊的按鈕回傳 { a }；離開回傳 null
async function say(d, x, cs) {
  tell(plain(L(), x.t));
  for (;;) {
    const tap = choose(d);
    if (quiet()) { const a = await tap; return a === null ? null : a === 'said' ? { lv: 2, said: true } : { a }; }
    const q = await Promise.race([hear(d).then(v => ({ v })), tap.then(a => ({ a }))]);
    if ('a' in q) { if (q.a === null) return null; hush(); return { a: q.a }; }
    if (q.v.gone) { if (!d.isConnected) return null; const a = await tap; if (a === null) return null; hush(); return { a }; }
    if (q.v.alts?.length) { const r = verdict(x, cs, q.v.alts); return { lv: r.level, heard: r.heard }; }
    const h = $('.heard', d);
    if (q.v.err && ERR[q.v.err]) {                                         // 麥克風不能用：讓他先不出聲也能上課
      if (h) h.innerHTML = `${esc(ERR[q.v.err])}<br><button class="lk in" data-a="nomic">先不用麥克風，繼續上課</button>`;
    } else if (h) h.textContent = '沒聽到聲音，靠近一點再講一次';
  }
}
// 按了「先不用麥克風」：改成不出聲，同一步重來
function noMic() { st().set.quiet = true; save(); }

// ---- 每一種步驟 ----
const DO = {
  // 新的一塊：聽 → 跟著念
  async block(box, s, c) {
    const cs = chips(L(), s, c.own, c.dict), kk = L() === 'en' ? kkOf(s.t) : '';
    for (let miss = 0; ;) {
      const d = scr(box, miss ? '跟著念' : '先聽', `
        ${s.pic ? `<div class="pic">${pic(s.pic)}</div>` : ''}
        ${bigHtml(L(), s)}${kk ? `<p class="kk">${esc(kk)}</p>` : ''}
        <p class="mean">${esc(s.zh)}</p>
        ${s.note ? `<p class="note">${esc(s.note)}</p>` : ''}${c.first ? `<p class="note first">${L() === 'ja' ? '大字下面的英文字母是念法，照著念就好。' : '大字下面那排是音標，看不懂沒關係，跟著聲音念就好。'}</p>` : ''}
        ${hearBtns(s)}`, micFoot('按一下，跟著念', { right: ['skip', '跳過'] }));
      if (!miss) demo(d, s, '換你，跟著念');
      const r = await say(d, s, cs);
      if (r === null) return null;
      if (r.a === 'nomic') { noMic(); continue; }
      if (r.a === 'skip' || r.said) return 'ok';
      if (r.lv) return good(d, r, true);
      if (++miss >= 2) return pass(d, r);
      const a = await retry(d, r);
      if (a !== 'again') return a;
    }
  },

  // 拼起來：看著念一次 → 把字蓋起來，看中文再講一次
  async join(box, s, c) {
    const cs = chips(L(), s, c.own, c.dict);
    for (let miss = 0; ;) {
      const d = scr(box, miss ? '念一整句' : '先聽', `${chipsHtml(cs, { big: true, one: true })}<p class="mean">${esc(s.zh)}</p>${s.note ? `<p class="note">${esc(s.note)}</p>` : ''}${hearBtns(s)}`,
        micFoot('按一下，念整句', { right: ['skip', '跳過'] }));
      if (!miss) demo(d, s, '換你，念一整句');
      const r = await say(d, s, cs);
      if (r === null) return null;
      if (r.a === 'nomic') { noMic(); continue; }
      if (r.a === 'skip' || r.said) break;
      if (r.lv) { if (await good(d, r, true) === null) return null; break; }
      if (++miss >= 2) { if (await pass(d, r) === null) return null; break; }
      const a = await retry(d, r);
      if (a === null) return null;
      if (a !== 'again') break;
    }
    return DO.recall(box, { ...s, k: 'recall', tag: '字蓋起來，再講一次', cue: '', note: '', shown: true }, c);
  },

  // 換一塊：新的那塊看得到，其他的自己想
  async swap(box, s, c) {
    // 新的那塊看得到（s.show），其他的蓋起來只留中文，自己拼
    return DO.recall(box, { ...s, tag: `換一塊，用${NAME()}講講看`, hint: 1, swap: true }, c);
  },

  // 看中文，自己講
  async recall(box, s, c) {
    const cs = chips(L(), s, c.own, c.dict), show = new Set(s.show || []);
    let hint = s.hint || 0, got = null, peek = false;                      // hint：0 只有中文、1 看得到順序、2 看答案
    for (let miss = 0; ;) {
      const d = scr(box, s.tag || `用${NAME()}講講看`, `
        ${s.cue ? `<p class="scene">${esc(s.cue)}</p>` : ''}<p class="ask">${esc(s.zh)}</p>
        ${hint ? chipsHtml(cs, { mask: hint >= 2 ? null : x => !show.has(x.k) }) : ''}${hint === 1 ? '<p class="note">想不起來，就點問號看。</p>' : hint >= 2 ? hearBtns(s) : ''}`,
      micFoot('按一下，講講看', { right: hint >= 2 ? ['skip', '跳過'] : hint ? ['show', '看答案'] : ['hint', '提示'], said: hint >= 2 ? '念好了' : '想好了，看答案' }), hint ? '' : 'solo');
      d.addEventListener('click', e => {                                   // 點問號：只掀開那一塊
        const b = e.target.closest('.cp.off'), i = b ? $$('.cp', d).indexOf(b) : -1;
        if (i < 0) return;
        show.add(cs[i].k);
        peek = true;
        b.outerHTML = chipHtml(cs[i], false);
        const h = C().snd[cs[i].j];
        if (h) play(src(h[0]), { rate: st().set.rate });
      });
      const r = await say(d, s, cs);
      if (r === null) return null;
      if (r.a === 'nomic') { noMic(); continue; }
      if (r.a === 'hint') { hint = 1; continue; }
      if (r.a === 'show') { hint = 2; peek = true; await wait(60); speak(s, { v: 0, box: $('.hl', box) }); continue; }
      if (r.a === 'skip') { got = 0; break; }
      if (r.said && hint < 2) {                                            // 不出聲：看答案，自己說有沒有講對
        const e = scr(box, '答案', `<p class="ask sm">${esc(s.zh)}</p>${chipsHtml(cs, { big: true })}${hearBtns(s)}`, `<div class="two"><button class="sub" data-a="bad">沒講對</button><button class="cta" data-a="good">有講對</button></div>`);
        speak(s, { v: 0, box: $('.hl', e) });
        const a = await choose(e);
        if (a === null) return null;
        hush();
        return a === 'good' ? 'ok' : 'miss';
      }
      if (r.said) { got = 0; break; }
      if (r.lv) {
        got = peek ? 0 : 1;
        const e = scr(box, r.lv === 2 ? '講對了' : '對方聽得懂', `${chipsHtml(cs, { big: true, one: true })}<p class="mean">${esc(s.zh)}</p>${s.swap && !peek && c.proud?.() ? '<p class="note g">這一句沒有人教你，是你自己拼出來的。</p>' : ''}${hearBtns(s)}${r.lv < 2 && r.heard ? `<p class="heard">手機聽成「${esc(r.heard)}」，聽一次示範比比看</p>` : ''}`, next());
        $('.tag', e).classList.add('g');
        speak(s, { v: 1, box: $('.hl', e) });
        if (await choose(e) === null) return null;
        hush();
        break;
      }
      miss++;
      if (hint >= 2 && miss >= 2) { got = 0; if (await pass(d, r) === null) return null; break; }
      if (hint < 2 && miss >= 2) { hint = 2; peek = true; const h = setTimeout(() => speak(s, { v: 0, box: $('.hl', box) }), 400); if (!box.isConnected) clearTimeout(h); continue; }
      const a = await retry(d, r, '再講一次', hint >= 2 ? '先往下走' : hint ? '看答案' : '看提示');
      if (a === null) return null;
      if (a === 'ok') { if (hint >= 2) { got = 0; break; } hint++; if (hint === 2) { peek = true; setTimeout(() => speak(s, { v: 0, box: $('.hl', box) }), 300); } }
    }
    return got ? 'ok' : 'miss';
  },

  // 說明：一次講一件事
  async tip(box, s, c) {
    const cs = s.t ? chips(L(), s, c.own, c.dict) : null;
    const d = scr(box, '', `<div class="pic sm">${pic('lightbulb')}</div><p class="ask">${esc(s.title)}</p><p class="say">${esc(s.text)}</p>${cs ? chipsHtml(cs) + `<p class="mean sm">${esc(s.zh)}</p>` + hearBtns(s) : ''}`, next('知道了'));
    if (cs) speak(s, { v: 0, box: $('.hl', d) });
    if (await choose(d) === null) return null;
    hush();
    return 'ok';
  },

  // 對方會這樣說：聽，不用講
  async listen(box, s, c) {
    const cs = chips(L(), s, c.own, c.dict);
    const d = scr(box, `${esc(c.who || '對方')}會這樣說，聽得懂就好`, `${chipsHtml(cs, { big: true, one: true })}<p class="mean">${esc(s.zh)}</p>${s.note ? `<p class="note">${esc(s.note)}</p>` : ''}${hearBtns(s)}`, next('聽懂了'));
    await wait(260);
    if (!d.isConnected) return null;
    speak(s, { v: 0, box: $('.hl', d) });
    if (await choose(d) === null) return null;
    hush();
    return 'ok';
  },

  // 聽聽看：聽聲音選意思
  async quiz(box, s, c) {
    const cs = chips(L(), s, c.own, c.dict), opts = shuffle(s.opts);
    let bad = 0;
    tell(s.zh);
    const d = scr(box, `${esc(c.who || '對方')}在說什麼？`, `<button class="wave" data-re aria-label="再放一次">${ico('play')}</button><p class="note" style="text-align:center">點圖再聽一次</p>`, `<div class="opts">${opts.map((o, i) => `<button data-a="${i}">${esc(o)}</button>`).join('')}</div>`, 'center');
    $('.wave', d).onclick = () => speak(s, { v: 0 });
    await wait(300);
    if (!d.isConnected) return null;
    speak(s, { v: 0 });
    for (;;) {
      const a = await choose(d);
      if (a === null) return null;
      const b = $(`.opts [data-a="${a}"]`, d);
      if (opts[a] === s.zh) { b.classList.add('yes'); break; }
      bad++;
      b.classList.add('nope');
      b.disabled = true;
      speak(s, { v: 0, rate: .8 });
    }
    hush();
    const e = scr(box, bad ? '是這個意思' : '聽對了', `${chipsHtml(cs, { big: true, one: true })}<p class="mean">${esc(s.zh)}</p>${hearBtns(s)}`, next());
    $('.tag', e).classList.toggle('g', !bad);
    if (bad) speak(s, { v: 0, rate: .85, box: $('.hl', e) });
    if (await choose(e) === null) return null;
    hush();
    return 'ok';
  },

  // 一組小東西（數字、幾個、幾點）：點點看 → 聽聲音選哪一個
  async grid(box, s, c) {
    const ja = L() === 'ja', it = s.items, cell = (x, i) => `<button class="gc" data-i="${i}">${ico('play')}<b lang="${L()}">${ja ? rubyHtml(x.t) : esc(x.t)}</b>${x.r ? `<i>${esc(x.r)}</i>` : ''}<em>${esc(x.zh)}</em></button>`;
    const d = scr(box, s.title, `<p class="say">${esc(s.text)}</p><div class="gd n${it.length > 6 ? 3 : 2}">${it.map(cell).join('')}</div>`, next(s.free ? '下一步' : '記得了，考考我'));
    const tap = e => { const b = e.target.closest('.gc'); if (!b) return; $$('.gc.on', d).forEach(x => x.classList.remove('on')); b.classList.add('on', 'seen'); speak(it[b.dataset.i], { v: 0 }).then(() => b.classList.remove('on')); };
    d.addEventListener('click', tap);
    if (await choose(d) === null) return null;
    hush();
    if (s.free) return 'ok';
    const q = shuffle(it).slice(0, Math.min(it.length, 5));
    for (let n = 0; n < q.length; n++) {
      const x = q[n];
      tell(x.zh);
      const opts = shuffle([x, ...shuffle(it.filter(y => y !== x)).slice(0, 3)]);
      const e = scr(box, `聽聽看，是哪一個？　${n + 1}／${q.length}`, `<button class="wave" data-re aria-label="再放一次">${ico('play')}</button><p class="note" style="text-align:center">點圖再聽一次</p>`, `<div class="gd n2 pick">${opts.map((o, i) => `<button class="gc" data-a="${i}"><em>${esc(o.zh)}</em></button>`).join('')}</div>`, 'center');
      $('.wave', e).onclick = () => speak(x, { v: 0 });
      await wait(240);
      if (!e.isConnected) return null;
      speak(x, { v: 0 });
      for (;;) {
        const a = await choose(e);
        if (a === null) return null;
        const b = $(`.pick [data-a="${a}"]`, e);
        if (opts[a] === x) { b.classList.add('yes'); $('em', b).insertAdjacentHTML('beforebegin', `<b lang="${L()}">${ja ? rubyHtml(x.t) : esc(x.t)}</b>${x.r ? `<i>${esc(x.r)}</i>` : ''}`); break; }
        b.classList.add('nope');
        b.disabled = true;
        speak(x, { v: 0, rate: .8 });
      }
      await wait(900);
      if (!e.isConnected) return null;
    }
    return 'ok';
  },

  // 認字：剛剛講過的詞，日文長什麼樣子
  async kana(box, s, c) {
    if (!st().set.zi || L() !== 'ja') return 'ok';
    const K = C().kana || {}, new_ = s.cs.map(x => x[0]), hold = c.kana;
    const cell = ch => { const o = s.cs.find(x => x[0] === ch); return `<button class="kc${o ? ' nu' : ''}" data-c="${ch}"><b lang="ja">${ch}</b><i>${K[toH(ch)]?.r || ''}</i></button>`; };
    const d = scr(box, '認字', `<p class="say">${s.zh ? `「${esc(s.zh)}」` : '這個詞'}你會講了，日文是這樣寫的。每個字點點看。</p><div class="kr">${[...s.word].map(cell).join('')}</div><p class="note ori">亮的是這次新的字</p>${s.note ? `<p class="note">${esc(s.note)}</p>` : ''}`,
      `<div class="stack"><button class="cta" data-a="next">認得了，考考我</button><button class="lk" data-a="off">先不學認字</button></div>`);
    const tap = e => {
      const b = e.target.closest('.kc');
      if (!b) return;
      const ch = b.dataset.c, o = s.cs.find(x => x[0] === ch), k = K[toH(ch)];
      $$('.kc.on', d).forEach(x => x.classList.remove('on'));
      b.classList.add('on');
      if (k) play(src(k.a), { rate: st().set.rate });
      $('.ori', d).innerHTML = `<b lang="ja">${ch}</b> 念 ${k?.r || ''}${o?.[1] ? `，是從漢字「<b lang="ja">${o[1]}</b>」變來的` : o?.[3] ? `，「<b lang="ja">${o[2]}</b>」右上角加${o[3] === '゛' ? '兩點' : '圈圈'}` : ''}`;
    };
    d.addEventListener('click', tap);
    const a0 = await choose(d);
    if (a0 === null) return null;
    hush();
    if (a0 === 'off') { st().set.zi = false; save(); return 'ok'; }
    new_.forEach(x => hold.add(x));
    const pool = [...hold].filter(x => K[toH(x)] && kata(x) === kata(new_[0]));
    for (const ch of shuffle(new_).slice(0, 5)) {
      const k = K[toH(ch)];
      if (!k) continue;
      tell(ch);
      const more = shuffle([...pool, ...(kata(ch) ? 'アイウエオカキク' : 'あいうえおかきく')].filter(x => x !== ch && K[toH(x)]?.r !== k.r)).filter((x, i, l) => l.indexOf(x) === i).slice(0, 3), opts = shuffle([ch, ...more]);
      const e = scr(box, '認字', `<p class="ask" style="text-align:center">哪一個念 <span class="g">${k.r}</span>？</p>`, `<div class="kr pick">${opts.map(o => `<button class="kc" data-a="${o}"><b lang="ja">${o}</b></button>`).join('')}</div>`, 'center');
      play(src(k.a), { rate: st().set.rate });
      for (;;) {
        const a = await choose(e);
        if (a === null) return null;
        const b = $(`.pick [data-a="${a}"]`, e);
        if (a === ch) { b.classList.add('yes'); break; }
        b.classList.add('nope');
        b.insertAdjacentHTML('beforeend', `<i>${K[toH(a)]?.r || ''}</i>`);
        b.disabled = true;
      }
      await wait(650);
      if (!e.isConnected) return null;
    }
    return 'ok';
  },

  // 真的用一次：跟對方一來一回
  async talk(box, s, c) {
    const d = document.createElement('div');
    d.className = 'scr in talkbox';
    d.innerHTML = `<div class="tag">${s.tag || '真的用一次'}</div><div class="chat"><p class="scene">${esc(s.open)}</p></div><div class="foot"></div>`;
    box.replaceChildren(d);
    const chat = $('.chat', d), down = () => { chat.scrollTo({ top: chat.scrollHeight, behavior: 'smooth' }); };
    const add = (who, x, cs, more = '') => { const b = document.createElement('div'); b.className = `bub ${who} hl in`; b.innerHTML = `${chipsHtml(cs, { one: true })}<p class="mean sm">${esc(x.zh)}</p>${more}`; chat.append(b); down(); return b; };
    setFoot(d, next('開始'));
    if (await choose(d) === null) return null;
    let last = null, res = 'ok';
    for (const x of s.lines) {
      if (x.who === 'act') { const b = document.createElement('p'); b.className = 'scene act in'; b.textContent = x.zh; setFoot(d, ''); chat.append(b); down(); await wait(1500); if (!d.isConnected) return null; continue; }
      const cs = chips(L(), x, c.own, c.dict);
      if (x.who === 'npc') {
        setFoot(d, `<p class="wait">${esc(c.who || '對方')}在說話…</p>`);
        const b = add('npc', x, cs);
        last = [x, b];
        await speak(x, { v: 0, rate: c.slow ? .92 : 1, box: b });
        await wait(350);
        if (!d.isConnected) return null;
        continue;
      }
      let hint = 0, miss = 0;
      for (;;) {
        setFoot(d, `<div class="turn"><small>換你講</small><p>${esc(x.cue)}</p></div>${hint ? `<div class="hintbox hl">${chipsHtml(cs, { mask: hint >= 2 ? null : 'all' })}</div>` : ''}${micFoot('按一下，開口講', { left: last && ['re', '再聽一次'], right: hint >= 2 ? ['skip', '跳過'] : ['hint', hint ? '看答案' : '提示'], said: '講好了' })}`);
        down();
        const r = await say(d, x, cs);
        if (r === null) return null;
        if (r.a === 'nomic') { noMic(); continue; }
        if (r.a === 're') { if (last) await speak(last[0], { v: 0, box: last[1] }); if (!d.isConnected) return null; continue; }
        if (r.a === 'hint') { hint++; if (hint >= 2) { res = 'miss'; setTimeout(() => { const h = $('.hintbox', d); if (h) speak(x, { v: 0, box: h }); }, 200); } continue; }
        if (r.a === 'skip' || r.said || r.lv) break;
        miss++;
        if (miss >= 2) { if (hint >= 2 && miss >= 4) break; hint = 2; res = 'miss'; }
        const h = $('.heard', d);
        if (h) h.textContent = `對方聽成「${r.heard}」，再講一次`;
        await wait(1500);
        if (!d.isConnected) return null;
      }
      add('me', x, cs);
      await wait(260);
      if (!d.isConnected) return null;
    }
    setTag(d, '講完了，事情辦成了', 'g');
    setFoot(d, next());
    if (await choose(d) === null) return null;
    return res;
  },
};
const toH = c => c.replace(/[ァ-ヶ]/g, x => String.fromCharCode(x.charCodeAt(0) - 0x60)), kata = c => /[ァ-ヶ]/.test(c);

// 講對了：停一下自動往下，急的人可以自己按
async function good(d, r, auto) {
  setTag(d, r.lv === 2 ? '講對了' : '聽得懂，很好', 'g');
  setFoot(d, next());
  const c = choose(d), a = await (auto ? Promise.race([c, wait(1300).then(() => d.isConnected ? 'next' : null)]) : c);
  return a === null ? null : 'ok';
}
// 沒聽出來：再一次，或先往下走
async function retry(d, r, t = '再念一次', other = '先往下走') {
  setTag(d, '再一次');
  setFoot(d, `<p class="heard">手機聽成「${esc(r.heard || '')}」</p><div class="stack"><button class="cta" data-a="again">${t}</button><button class="lk" data-a="ok">${other}</button></div>`);
  return choose(d);
}
// 試了兩次還是沒聽出來：不卡住他
async function pass(d, r) {
  setTag(d, '先往下走');
  setFoot(d, `<p class="heard">手機還是沒聽出來。沒關係，等一下還會再練到。</p>${next()}`);
  return await choose(d) === null ? null : 'miss';
}

// ---- 照順序走完 ----
// c：own 教過的字典、dict 其他字、who 對方是誰、from 從第幾步開始、at(第幾步) 記進度、done(步, 結果)
// 回傳沒講出來的句子；中途離開回傳 null
export async function runSteps(root, steps, c) {
  root.classList.add('full', 'ls');
  root.innerHTML = `<div class="hd"><button class="ic" data-back aria-label="離開">${ico('x')}</button><div class="bar"><i></i></div><span class="ic"></span></div><div class="box"></div>`;
  const box = $('.box', root), bar = $('.bar i', root), q = [...steps], miss = [];
  c.kana ||= new Set();
  let again = false, proud = false, at = c.from || 0;
  c.proud = () => proud ? false : (proud = true);
  const sounds = s => (s.k === 'talk' ? s.lines.filter(x => x.a) : s.k === 'grid' ? s.items : s.a ? [s] : []).flatMap(x => x.a.map(src));
  for (let i = c.from || 0; i < q.length; i++) {
    bar.style.width = `${100 * i / q.length}%`;
    preload(q.slice(i, i + 3).flatMap(sounds));
    // 剛剛沒講出來的，在對話之前再練一次
    if (!again && miss.length && (q[i].k === 'talk' || i === q.length - 1)) { again = true; q.splice(i, 0, ...miss.slice(0, 3).map(s => ({ ...s, k: 'recall', tag: '剛剛沒講出來的，再一次', cue: '', hint: 0, show: null, swap: false, redo: true }))); }
    const s = q[i], r = await DO[s.k](box, s, { ...c, own: s.own || c.own, dict: s.dict || c.dict, who: s.who || c.who });
    if (r === null || !root.isConnected) return null;
    if (s.k === 'block') c.first = false;
    if (r === 'miss' && s.t && !again) miss.push(s);
    c.done?.(s, r);
    if (!s.redo) c.at?.(++at);
  }
  bar.style.width = '100%';
  return miss;
}
