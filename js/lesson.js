// 上課：一個畫面只做一件事，照順序一步一步走。沒教過的不會考。
// 從零開始的課、每個場合的句子、複習，全部都是同一種走法，只是步驟不同（步驟從 steps.js 或課文來）。
import { $, $$, C, ico, pic, lamp, hear, hearBtns, speak, quiet, hush, esc, wait, shuffle, choose, kkOf, ERR } from './ui.js';
import { st, save } from './store.js';
import { verdict, missing, romaOf, plain } from './match.js';
import { preload, play } from './voice.js';
import { chips, chipsHtml, chipHtml, bigHtml, rubyHtml, roma } from './text.js';

const L = () => st().lang;
const src = h => `audio/${L()}/${h}.mp3`;
const NAME = () => L() === 'ja' ? '日文' : '英文';

const tell = v => { window.__ok = v; };                                    // 自動測試用：現在的正確答案

// ---- 畫面：上面進度，中間一件事，下面一顆最該按的按鈕 ----
function scr(box, tag, mid, foot, cls = '') {
  const d = document.createElement('div');
  d.className = 'scr in ' + cls;
  d.innerHTML = `<div class="tag">${tag}</div><div class="mid hl">${mid}</div><div class="foot">${foot}</div>`;
  box.replaceChildren(d);
  return d;
}
const setTag = (d, t, cls = '') => { const e = $('.tag', d); e.innerHTML = t; e.className = 'tag ' + cls; };
const setFoot = (d, h) => { const f = $('.foot', d); f.innerHTML = h; f.classList.remove('up'); void f.offsetWidth; f.classList.add('up'); };
const next = (t = '下一步', a = 'next') => `<div class="stack"><button class="cta" data-a="${a}">${t}</button></div>`;
// 下面的麥克風：左邊是幫忙（提示、再聽一次），右邊永遠是跳過。不出聲模式換成一顆大按鈕
const micFoot = (label, { help = [], said = '念好了', rest = false, msg = '' } = {}) => {
  const left = `<span>${help.filter(Boolean).map(([a, t]) => `<button class="lk" data-a="${a}">${t}</button>`).join('')}</span>`, right = '<span><button class="lk dim" data-a="skip">跳過</button></span>';
  return quiet()
    ? `<div class="stack"><button class="cta" data-a="said">${said}</button></div><div class="lrow q">${left}<span></span>${right}</div>`
    : `<p class="heard">${msg || (st().seen.mic ? '' : '手機會問能不能用麥克風，<br>按「允許」。可能會問兩次。')}</p><div class="lrow">${left}${lamp(label, rest)}${right}</div>`;
};

// 先放一次示範，放完才換他：上面那行字會跟著變，麥克風亮起來
async function demo(d, s, then, rate = 1) {
  const b = $('.lamp', d), on = () => d.isConnected && (!b || (b.isConnected && b.dataset.s === 'idle'));
  await wait(260);
  if (on()) await speak(s, { v: 0, rate, box: $('.hl', d) });
  if (!d.isConnected || (b && !b.isConnected)) return;                     // 示範還沒放完他就講了：畫面已經往下，不要再動
  if (b) { b.classList.remove('rest'); if (b.dataset.s === 'idle') $('.lamphint', d).textContent = $('.lamphint', d).dataset.t; }
  if ($('.tag', d).classList.contains('pre')) setTag(d, then, 'now');
}

// 等他講一次。回傳 { lv, heard, … }；按了旁邊的按鈕回傳 { a }；離開回傳 null。ready：示範放完沒
async function say(d, x, cs, ready) {
  tell(plain(L(), x.t));
  for (;;) {
    const tap = choose(d);
    if (quiet()) { const a = await tap; return a === null ? null : a === 'said' ? { lv: 2, said: true } : { a }; }
    const q = await Promise.race([hear(d, ready).then(v => ({ v })), tap.then(a => ({ a }))]);
    ready = null;
    if ('a' in q) { if (q.a === null) return null; hush(); return { a: q.a }; }
    if (q.v.gone) { if (!d.isConnected) return null; const a = await tap; if (a === null) return null; hush(); return { a }; }
    if (!q.v.err && !st().seen.mic) { st().seen.mic = 1; save(); }
    if (q.v.alts?.length) { const r = verdict(L(), x, cs, q.v.alts); return { ...r, lv: r.level }; }
    const h = $('.heard', d);
    if (q.v.err && ERR[q.v.err]) {                                         // 麥克風不能用：讓他先不出聲也能上課
      if (h) h.innerHTML = `${esc(ERR[q.v.err])}<br><button class="lk in" data-a="nomic">先不用麥克風，繼續上課</button>`;
    } else if (h) h.textContent = '沒聽到聲音，靠近一點再講一次';
  }
}
// 按了「先不用麥克風」：改成不出聲，同一步重來
function noMic() { st().set.quiet = true; save(); }

// 沒聽清楚：哪一格沒聽到就框起來，並且說是哪個詞。只有一格就寫手機聽到什麼（日文寫成羅馬拼音）
const near = r => { const t = r.sim >= .34 ? L() === 'ja' ? romaOf(r.heard, C().kana) : r.heard : ''; return t ? `手機聽到的是 <b>${esc(t)}</b>` : ''; };
function lost(d, cs, r) {
  const m = missing(cs, r), n = m.filter(Boolean).length, el = $$('.hl .cp', d);
  if (cs.length < 2 || !n || n === cs.length) return near(r) || '跟著聲音慢慢念就好';
  if (el.length === cs.length) el.forEach((e, i) => e.classList.toggle('ms', m[i]));
  const zh = cs.filter((c, i) => m[i] && c.zh).map(c => `「${esc(c.zh)}」`);
  return zh.length === n && n < 3 ? `${zh.join('')}這裡沒聽清楚` : '框起來的地方沒聽清楚';
}

// 跟著念：聽示範 → 換他 → 沒聽清楚就放慢再播一次，麥克風一直都在，不用多按
async function follow(d, s, cs, label, now) {
  let ready = demo(d, s, now);
  for (let miss = 0; ;) {
    const r = await say(d, s, cs, ready);
    if (r === null) return null;
    if (r.a === 'nomic') { noMic(); return 'redo'; }
    if (r.a) return 'skip';
    if (r.said) return 'ok';
    if (r.lv) return good(d, r);
    if (++miss > 2) return pass(d);
    setTag(d, '沒聽清楚，再聽一次', 'pre');
    setFoot(d, micFoot(label, { rest: true, msg: lost(d, cs, r) }));
    ready = demo(d, s, '換你，再念一次', .72);
  }
}

// ---- 每一種步驟 ----
const DO = {
  // 新的詞：聽 → 跟著念
  async block(box, s, c) {
    const cs = chips(L(), s, c.own, c.dict), kk = L() === 'en' ? kkOf(s.t) : '';
    for (;;) {
      const d = scr(box, '先聽', `
        ${s.pic ? `<div class="pic">${pic(s.pic)}</div>` : ''}
        ${bigHtml(L(), s)}${kk ? `<p class="kk">${esc(kk)}</p>` : ''}
        <p class="mean">${esc(s.zh)}</p>
        ${s.note ? `<p class="note">${esc(s.note)}</p>` : ''}${c.first && kk ? '<p class="note first">大字下面那排是音標，看不懂沒關係，跟著聲音念就好。</p>' : ''}
        ${hearBtns(s)}`, micFoot('按一下，跟著念', { rest: true }));
      $('.tag', d).classList.add('pre');
      const r = await follow(d, s, cs, '按一下，跟著念', '換你，跟著念');
      if (r !== 'redo') return r === 'skip' ? 'ok' : r;
    }
  },

  // 拼起來：看著念一次 → 把外語蓋起來，看中文再講一次
  async join(box, s, c) {
    const cs = chips(L(), s, c.own, c.dict);
    for (;;) {
      const d = scr(box, '先聽', `${chipsHtml(cs, { big: true, one: true })}<p class="mean">${esc(s.zh)}</p>${s.note ? `<p class="note">${esc(s.note)}</p>` : ''}${hearBtns(s)}`, micFoot('按一下，念整句', { rest: true }));
      $('.tag', d).classList.add('pre');
      const r = await follow(d, s, cs, '按一下，念整句', '換你，念一整句');
      if (r === null) return null;
      if (r === 'skip') return 'ok';
      if (r !== 'redo') break;
    }
    return DO.recall(box, { ...s, k: 'recall', tag: `${NAME()}蓋起來，再講一次`, cue: '', note: '' }, c);
  },

  // 換一個詞：新的那個看得到，其他的只留中文，自己拼
  async swap(box, s, c) {
    const nu = chips(L(), s, c.own, c.dict).filter(x => s.show?.includes(x.k) && x.zh);
    return DO.recall(box, { ...s, tag: nu.length === 1 ? `換成「${esc(nu[0].zh)}」，用${NAME()}講講看` : `自己拼一句，用${NAME()}講講看`, hint: 1, swap: true }, c);
  },

  // 看中文，自己講。講對的詞會掀開，沒聽到的留著問號；再不行就給答案、放慢帶他念
  async recall(box, s, c) {
    const cs = chips(L(), s, c.own, c.dict), show = new Set(s.show || []);
    let hint = s.hint || 0, got = null, peek = false, msg = '', tag = s.tag || `用${NAME()}講講看`, slow = 1;      // hint：0 只有中文、1 看得到順序、2 看答案
    for (let miss = 0, tries = 0; ;) {
      const full = hint >= 2;
      const d = scr(box, full ? '先聽' : tag, `
        ${s.cue ? `<p class="scene">${esc(s.cue)}</p>` : ''}<p class="ask">${esc(s.zh)}</p>
        ${hint ? chipsHtml(cs, { mask: full ? null : x => !show.has(x.k) }) : ''}${hint === 1 && !msg ? '<p class="note">想不起來，就點問號看。</p>' : full ? hearBtns(s) : ''}`,
      micFoot(full ? '按一下，跟著念' : '按一下，講講看', { help: [!full && (hint ? ['show', '看答案'] : ['hint', '提示'])], said: full ? '念好了' : '想好了，看答案', rest: full, msg }), hint ? '' : 'solo');
      let ready = null;
      if (full) { $('.tag', d).classList.add('pre'); ready = demo(d, s, '換你，跟著念', slow); }
      d.addEventListener('click', e => {                                   // 點問號：只掀開那一格
        const b = e.target.closest('.cp.off'), i = b ? $$('.cp', d).indexOf(b) : -1;
        if (i < 0) return;
        show.add(cs[i].k);
        peek = true;
        b.outerHTML = chipHtml(cs[i], false);
        const h = C().snd[cs[i].j] || C().snd[cs[i].k];
        if (h) play(src(h[0]), { rate: st().set.rate });
      });
      const r = await say(d, s, cs, ready);
      if (r === null) return null;
      if (r.a === 'nomic') { noMic(); continue; }
      if (r.a === 'hint') { hint = 1; msg = ''; continue; }
      if (r.a === 'show') { hint = 2; peek = true; msg = ''; continue; }
      if (r.a === 'skip') { got = 0; break; }
      if (r.said && !full) {                                               // 不出聲：看答案，自己說有沒有講對
        const e = scr(box, '答案', `<p class="ask sm">${esc(s.zh)}</p>${chipsHtml(cs, { big: true })}${hearBtns(s)}`, '<div class="two"><button class="sub" data-a="bad">沒講對</button><button class="cta" data-a="good">有講對</button></div>');
        speak(s, { v: 0, box: $('.hl', e) });
        const a = await choose(e);
        if (a === null) return null;
        hush();
        return a === 'good' ? 'ok' : 'miss';
      }
      if (r.said) { got = 0; break; }
      if (r.lv) {
        got = peek ? 0 : 1;
        const proud = s.swap && !peek && c.proud?.(), far = r.lv < 2 && near(r);
        const e = scr(box, r.lv === 2 ? '講對了' : '對方聽得懂', `${chipsHtml(cs, { big: true, one: true })}<p class="mean">${esc(s.zh)}</p>${proud ? '<p class="note g">這一句沒有人教你，是你自己拼出來的。</p>' : ''}${far ? `<p class="heard">${far}，聽一次示範比比看</p>` : ''}${hearBtns(s)}`, next());
        $('.tag', e).classList.add('g');
        if (await roll(e, speak(s, { v: 1, box: $('.hl', e) }), proud || far ? 2600 : 1300) === null) return null;
        break;
      }
      if (full) {
        if (++tries > 1) { got = 0; if (await pass(d) === null) return null; break; }
        msg = lost(d, cs, r);
        slow = .72;
        continue;
      }
      miss++;
      const m = missing(cs, r), some = m.some(Boolean) && !m.every(Boolean);
      if (hint && !(some && miss < 2)) { hint = 2; peek = true; msg = lost(d, cs, r); slow = miss > 1 ? .72 : 1; continue; }      // 有提示還是沒講出來：給答案，帶他念
      if (some) cs.forEach((x, i) => { if (!m[i]) show.add(x.k); });       // 有聽到的掀開，剩下的再想想
      hint = 1;
      tag = '再講一次';
      msg = some ? '問號的地方沒聽到' : near(r) || '沒聽清楚，看著順序再講一次';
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
    const d = scr(box, `${esc(c.who || '對方')}在說什麼？`, WAVE, `<div class="opts">${opts.map((o, i) => `<button data-a="${i}">${esc(o)}</button>`).join('')}</div>`, 'center');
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
    const p = speak(s, { v: 0, rate: bad ? .85 : 1, box: $('.hl', e) });
    if (await (bad ? choose(e) : roll(e, p, 1300)) === null) return null;
    hush();
    return 'ok';
  },

  // 一組小東西（數字、幾個、幾點）：先從頭播一遍，點哪個念哪個 → 聽聲音選哪一個
  async grid(box, s) {
    const ja = L() === 'ja', it = s.items, word = x => `<b lang="${L()}">${ja ? rubyHtml(x.t) : esc(x.t)}</b>${x.r ? `<i class="ro">${roma(x.r)}</i>` : ''}`, cell = (x, i) => `<button class="gc" data-i="${i}">${ico('play')}${word(x)}<em>${esc(x.zh)}</em></button>`;
    const d = scr(box, s.title, `<p class="say">${esc(s.text)}</p><div class="gd n${it.length > 6 ? 3 : 2}">${it.map(cell).join('')}</div>`, next(s.free ? '下一步' : '記住了，考考我')), all = $$('.gc', d);
    const one = async i => { all.forEach((x, j) => x.classList.toggle('on', i === j)); const ok = await speak(it[i], { v: 0 }); all[i].classList.remove('on'); return ok; };
    let auto = true;
    d.addEventListener('click', e => { const b = e.target.closest('.gc'); if (b) { auto = false; one(+b.dataset.i); } });
    (async () => { await wait(450); for (let i = 0; i < it.length && auto && d.isConnected; i++) { if (!await one(i)) return; await wait(220); } })();
    if (await choose(d) === null) return null;
    auto = false;
    hush();
    if (s.free) return 'ok';
    const q = shuffle(it).slice(0, Math.min(it.length, 5));
    for (let n = 0; n < q.length; n++) {
      const x = q[n];
      tell(x.zh);
      const opts = shuffle([x, ...shuffle(it.filter(y => y !== x)).slice(0, 3)]);
      const e = scr(box, `聽聽看，是哪一個？　${n + 1}／${q.length}`, WAVE, `<div class="gd n2 pick">${opts.map((o, i) => `<button class="gc" data-a="${i}"><em>${esc(o.zh)}</em></button>`).join('')}</div>`, 'center');
      $('.wave', e).onclick = () => speak(x, { v: 0 });
      await wait(240);
      if (!e.isConnected) return null;
      speak(x, { v: 0 });
      for (;;) {
        const a = await choose(e);
        if (a === null) return null;
        const b = $(`.pick [data-a="${a}"]`, e);
        if (opts[a] === x) { b.classList.add('yes'); $('em', b).insertAdjacentHTML('beforebegin', word(x)); break; }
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
      '<div class="stack"><button class="cta" data-a="next">認得了，考考我</button><button class="lk" data-a="off">先不學認字</button></div>');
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

  // 來真的：跟對方一來一回。要講什麼用中文寫出來，日文、英文自己想；想不起來有提示
  async talk(box, s, c) {
    const who = esc(c.who || '對方');
    if (c.pic) {                                                             // 先講清楚現在在哪裡、等一下要做什麼
      const e = scr(box, '來真的，講一次', `<div class="pic big">${pic(c.pic)}</div><p class="say open">${esc(s.open)}</p><p class="note">要講什麼會用中文寫出來，${NAME()}自己想。<br>想不起來就按提示。</p>`, next('開始'));
      if (await choose(e) === null) return null;
    }
    const d = document.createElement('div');
    d.className = 'scr in talkbox';
    d.innerHTML = `<div class="tag">${s.tag || '來真的，講一次'}</div><div class="chat"><p class="scene">${esc(s.open)}</p></div><div class="foot"></div>`;
    box.replaceChildren(d);
    const chat = $('.chat', d), down = () => { chat.scrollTo({ top: chat.scrollHeight, behavior: 'smooth' }); };
    const add = (w, x, cs) => { const b = document.createElement('div'); b.className = `bub ${w} hl in`; b.innerHTML = `${chipsHtml(cs, { one: true })}<p class="mean sm">${esc(x.zh)}</p>`; chat.append(b); down(); return b; };
    if (!c.pic) { setFoot(d, next('開始')); if (await choose(d) === null) return null; }
    let last = null, res = 'ok';
    for (const x of s.lines) {
      if (x.who === 'act') { const b = document.createElement('p'); b.className = 'scene act in'; b.textContent = x.zh; setFoot(d, ''); chat.append(b); down(); await wait(1500); if (!d.isConnected) return null; continue; }
      const cs = chips(L(), x, c.own, c.dict);
      if (x.who === 'npc') {
        setFoot(d, `<p class="wait">${who}在說話…</p>`);
        const b = add('npc', x, cs);
        last = [x, b];
        await speak(x, { v: 0, rate: c.slow ? .92 : 1, box: b });
        await wait(350);
        if (!d.isConnected) return null;
        continue;
      }
      let hint = 0, miss = 0, msg = '', show = new Set(), slow = 1;
      for (;;) {
        const full = hint >= 2, cue = x.cue && x.cue !== x.zh && (!x.zh || x.cue.length <= 12) ? x.cue : '';      // 長的就不重複寫，中文那句已經夠清楚
        setFoot(d, `<div class="turn${miss ? ' bad' : ''}"><small>${miss ? `${who}沒聽懂，再講一次` : `換你講${cue ? `：${esc(cue)}` : ''}`}</small><p>${esc(x.zh || cue)}</p></div>${hint ? `<div class="hintbox hl">${chipsHtml(cs, { mask: full ? null : y => !show.has(y.k), one: true })}</div>` : ''}${micFoot('按一下，開口講', { help: [last && ['re', '再聽對方說'], !full && ['hint', hint ? '看答案' : '提示']], said: '講好了', msg })}`);
        down();
        const ready = full ? (async () => { await wait(200); const h = $('.hintbox', d); if (h && $('.lamp', d)?.dataset.s !== 'live') await speak(x, { v: 0, rate: slow, box: h }); })() : null;
        const r = await say(d, x, cs, ready);
        if (r === null) return null;
        if (r.a === 'nomic') { noMic(); continue; }
        if (r.a === 're') { if (last) await speak(last[0], { v: 0, box: last[1] }); if (!d.isConnected) return null; continue; }
        if (r.a === 'hint') { hint++; msg = ''; if (hint >= 2) res = 'miss'; continue; }
        if (r.a === 'skip') { res = 'miss'; break; }
        if (r.said || r.lv || ++miss > 3) break;
        const m = missing(cs, r), some = m.some(Boolean) && !m.every(Boolean);
        if (some) cs.forEach((y, i) => { if (!m[i]) show.add(y.k); });
        if (hint || miss > 1) { hint = 2; res = 'miss'; slow = .8; msg = near(r); } else { hint = 1; msg = some ? '問號的地方沒聽到' : near(r); }
      }
      add('me', x, cs);
      await wait(260);
      if (!d.isConnected) return null;
    }
    setTag(d, esc(s.win || '講完了'), 'g');
    setFoot(d, next());
    if (await choose(d) === null) return null;
    return res;
  },
};
const WAVE = `<button class="wave" data-re aria-label="再放一次">${ico('play')}</button><p class="note">點喇叭再聽一次</p>`;
const toH = c => c.replace(/[ァ-ヶ]/g, x => String.fromCharCode(x.charCodeAt(0) - 0x60)), kata = c => /[ァ-ヶ]/.test(c);

// 聲音放完自動往下，按鈕會慢慢填滿。他點了別的（再聽一次、某一格）就不自動，等他自己按
function roll(d, sound, ms) {
  let hold = false;
  const b = $('.cta', d), stay = () => { hold = true; b?.classList.remove('roll'); };
  d.addEventListener('click', e => { if (!e.target.closest('[data-a]')) stay(); });
  return Promise.race([choose(d).then(a => { if (a !== null) hush(); return a; }), (async () => {
    await sound;
    if (!hold) { b?.style.setProperty('--ms', ms + 'ms'); b?.classList.add('roll'); await wait(ms); }
    return hold ? new Promise(() => {}) : d.isConnected ? 'next' : null;
  })()]);
}
// 跟著念，念對了：停一下自動往下，急的人可以自己按
async function good(d, r) {
  setTag(d, r.lv === 2 ? '講對了' : '聽得懂，很好', 'g');
  $$('.ms', d).forEach(e => e.classList.remove('ms'));
  setFoot(d, next());
  return await roll(d, null, 1200) === null ? null : 'ok';
}
// 試了幾次還是沒聽出來：不卡住他
async function pass(d) {
  setTag(d, '沒關係，先往下');
  setFoot(d, `<p class="heard">手機一直沒聽出來，等一下會再練到這個。</p>${next()}`);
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
