// 場合的最後一段：跟對方真的講一次。對話怎麼走在 sim.js，這裡是畫面。
import { $, $$, C, ico, lamp, hear, speak, btns, quiet, hush, esc, urls, board, nextNo, choose, wait, taught, lineOf, noMic, micErr } from './ui.js';
import { st, level, save, plant, grade } from './store.js';
import { preload, play } from './voice.js';
import { view, go } from './nav.js';
import { chips, chipsHtml, para } from './text.js';
import { plan, run, three } from './sim.js';
import { whoOf } from './steps.js';
import { romaOf, plain, hasName, NEAR } from './match.js';
import { mini } from './rate.js';
import { ill, sceneOf } from './ill.js';

view('sim', (root, { no }) => {
  const l = C().by[no], lang = st().lang, lv = level(no), who = whoOf(l), own = taught(999, l.word), dict = C().common;
  const cs = x => chips(lang, x, own, dict);
  const steps = plan(l.sim, lv.sup);
  lv.sup = steps.map(s => s.t).find(t => t.flag.includes('!'))?.id;
  preload(urls(l));
  root.classList.add('full', 'ls');
  const hidden = !st().set.sub;                                            // 挑戰：看不到對方說的字
  root.innerHTML = `<div class="hd"><button class="ic" data-back aria-label="離開">${ico('x')}</button><div class="bar"><i></i></div><button class="eye" aria-pressed="${hidden}">${hidden ? '顯示字' : '藏起字'}</button></div>
    <div class="box"><div class="scr in talkbox"><div class="tag">跟${esc(who)}真的講一次</div><div class="chat">${ill(sceneOf(lang, no), 'pl')}${para('scene', l.sim.open)}</div><div class="foot"></div></div></div>`;
  const d = $('.talkbox', root), chat = $('.chat', d), foot = $('.foot', d), bar = $('.bar i', root), eye = $('.eye', root);
  root.classList.toggle('hide', hidden);
  eye.onclick = () => { st().set.sub = !st().set.sub; save(); const h = !st().set.sub; root.classList.toggle('hide', h); eye.setAttribute('aria-pressed', h); eye.textContent = h ? '顯示字' : '藏起字'; if (!h) peeked = true; };
  let last = null, words = 0, turnN = 0, peeked = !hidden, cur = null;
  const alive = () => root.isConnected, down = () => chat.scrollTo({ top: chat.scrollHeight, behavior: 'smooth' });
  const setFoot = h => { foot.innerHTML = h; down(); };
  const add = (w, x, r) => {
    const b = document.createElement('div');
    b.className = `bub ${w} hl in`;
    b.innerHTML = `${w === 'npc' ? `<button class="cover" data-un>${ico('play')}<span>聽聽看對方說什麼<small>點這裡看字</small></span></button>` : ''}<div class="txt">${chipsHtml(cs(x), { one: true })}${para('mean sm', x.zh)}</div>`;
    mini(b, x, r);
    chat.append(b);
    down();
    return b;
  };
  chat.addEventListener('click', e => { const b = e.target.closest('[data-un]'); if (b) { b.parentElement.classList.add('un'); peeked = true; } });
  const ui = {
    turn(step) { window.__turn = { id: step.t.id, want: step.want?.k }; cur = { step, hint: 0, me: null }; bar.style.width = `${100 * turnN++ / (steps.length + 1)}%`; if (!step.line) last = null; },
    async npc(x, o) {
      if (!alive()) return false;
      if (cur?.hold) { setFoot(''); await wait(cur.hold); cur.hold = 0; if (!alive()) return false; }      // 他剛講完：留一點時間看自己念得怎樣
      setFoot(`<p class="wait">${esc(who)}在說話…</p>`);
      const b = last?.[0] === x ? last[1] : add('npc', x);
      if (x.o) b.classList.add('cov');                                     // 等一下要考他聽懂沒，字先蓋起來
      last = [x, b];
      await speak(x, { v: 0, rate: o.rate || 1, box: b });
      await wait(o.end ? 500 : 200);
      return alive();
    },
    async generic() { const g = l.generic, x = g[Math.floor(Math.random() * g.length)], keep = last; if (await ui.npc(x, {}) === false) return false; if (keep) last = keep; return true; },
    // 換他講
    async listen(step, { tries } = {}) {
      if (!alive()) return { type: 'quit' };
      const task = step.want?.zh || step.t.cue || '回一句', got = !cur.heard ? '' : lang === 'ja' ? romaOf(cur.heard, C().kana) : cur.heard, heard = got ? `手機聽到的是 <b>${esc(got)}</b>` : '';
      const turn = `<div class="turn${cur.heard ? ' bad' : ''}"><small>${cur.heard ? `${esc(who)}沒聽懂，再講一次` : '換你講'}</small>${para('', task)}</div>`;
      if (quiet()) {                                                       // 不方便出聲：用點的
        const opts = [...step.t.ans].sort(() => Math.random() - .5);
        setFoot(`${turn}<div class="opts">${opts.map(a => `<button data-o data-a="k:${esc(a.k)}">${lineOf(a, { zh: false })}</button>`).join('')}</div>`);
        const a = await choose(d);
        if (a === null) return { type: 'quit' };
        words++;
        const x = step.t.ans.find(y => y.k === a.slice(2));
        await speak(x);
        return alive() ? { type: 'key', k: x.k } : { type: 'quit' };
      }
      const help = cur.hint ? `<div class="hintbox hl">${chipsHtml(cs(cur.ans), { mask: cur.hint >= 2 ? null : 'all' })}</div>` : '';
      setFoot(`${turn}${help}<p class="heard">${heard}</p><div class="lrow"><span>${last ? '<button class="lk" data-a="re">再聽對方說</button>' : ''}</span>${lamp('按一下，開口講')}<span>${cur.hint < 2 ? `<button class="lk" data-a="stuck">${cur.hint ? '看答案' : '提示'}</button>` : ''}</span></div>`);
      let ready = cur.fresh ? speak(cur.ans, { v: 0, box: $('.hintbox', d) }) : null;
      cur.fresh = false;
      const may = [...step.t.ans].sort((a, b) => (b.k === step.want?.k) - (a.k === step.want?.k));      // 他可能會講的，該講的那句放第一個
      for (;;) {
        const tap = choose(d), q = await Promise.race([hear(d, ready, may).then(v => ({ v })), tap.then(a => ({ a }))]);
        ready = null;
        if (!alive()) return { type: 'quit' };
        if ('a' in q) {
          hush();
          if (q.a === null) return { type: 'quit' };
          if (q.a === 'stuck') return { type: 'stuck' };
          if (q.a === 'nomic') { noMic(); return ui.listen(step); }
          if (q.a === 're' && last) { await speak(last[0], { v: 0, box: last[1] }); if (!alive()) return { type: 'quit' }; }
          continue;
        }
        if (q.v.gone) return { type: 'quit' };
        const fit = q.v.fit || [], i = fit.indexOf(Math.min(...fit)), near = fit[i] <= NEAR[lang] ? hasName(lang, may[i].t) ? q.v.as[i] : plain(lang, may[i].t) : '', alts = !near ? q.v.alts : fit[i] <= 3 ? [near] : [...q.v.alts, near];      // 聲音就是某一句回答：用那一句
        if (!alts?.length) { $('.heard', d).innerHTML = micErr(q.v); continue; }
        words++;
        cur.r = { pro: q.v.pro, clip: q.v.clip, t: may[q.v.pro?.i]?.t };
        return { type: 'say', alts };
      }
    },
    heard(t, k) { cur.heard = k === 'no' ? t : ''; },
    async help(step, n, ans) { cur.hint = n; cur.ans = ans; cur.fresh = n >= 2; },
    nudge() {},
    result(step, rec) { if (cur.me) return; const r = cur.r; cur.me = add('me', rec.a, r && (r.t === rec.a.t ? r : { clip: r.clip })); if (r?.pro) cur.hold = 900; },      // 分數是照他講的那一句算的，對到別的回答就只放錄音
    async quiz(q, opts, info) {
      window.__info = info.o;
      for (;;) {
        setFoot(`<div class="turn"><small>聽懂了嗎？</small>${para('', q)}</div><div class="opts">${opts.map((o, i) => `<button data-a="${i}">${esc(o)}</button>`).join('')}</div><button class="lk" data-a="re">再聽對方說</button>`);
        const a = await choose(d);
        if (a === null) return null;
        if (a === 're') { await speak(info, { v: 0, box: last?.[1] }); if (!alive()) return null; continue; }
        const ok = opts[a] === info.o;
        last?.[1].classList.remove('cov');
        $$('.opts button', foot).forEach((b, i) => { if (opts[i] === info.o) b.classList.add('yes'); else if (+a === i) b.classList.add('nope'); });
        $('.lk', foot).remove();
        foot.insertAdjacentHTML('beforeend', '<div class="stack"><button class="cta" data-a="go">繼續</button></div>');
        if (st().set.auto ? (await wait(ok ? 800 : 2000), !alive()) : await choose(foot) === null) return null;
        return opts[a];
      }
    },
  };
  (async () => {
    setFoot('<div class="stack"><button class="cta" data-a="start">開始</button></div>');
    if (await choose(d) === null) return;
    const out = await run(l, lang, ui, steps);
    if (!out || !alive()) return;
    lv.tries = (lv.tries || 0) + 1;
    lv.end ||= Date.now();
    (lv.p ||= {}).sim = Date.now();
    const clean = out.pass && !peeked, newly = clean && !lv.pass;           // 沒看字、沒看答案就辦成：招牌亮
    if (clean) lv.pass = Date.now();
    l.say.forEach((_, i) => plant(`s:${no}:${i}`));
    out.log.forEach(r => { if (r.npc) { plant(`t:${no}:${r.id}`); if (!r.ok || r.help >= 2) grade(`t:${no}:${r.id}`, 0); } });
    save();
    bar.style.width = '100%';
    setFoot('<div class="stack"><button class="cta" data-a="end">講完了，看結果</button></div>');
    if (await choose(d) === null) return;
    go('result', { no, out, words, newly, clean }, { replace: true });
  })();
});

view('result', (root, { no, out, words, newly, clean }) => {
  const l = C().by[no], bad = out.log.filter(r => !r.ok), t3 = three(out.log), nx = nextNo(no), who = whoOf(l), own = taught(999, l.word), dict = C().common;
  const row = x => `<div class="it hl">${chipsHtml(chips(st().lang, x, own, dict))}<div class="itb"><p>${esc(x.zh)}</p>${btns(x)}</div></div>`;
  root.innerHTML = `<div class="hd"><button class="ic" data-back aria-label="回去">${ico('x')}</button><span></span><span class="ic"></span></div>
    <div class="res">${board(l, clean ? `lit${newly ? ' turn' : ''}` : 'half')}<h1>${clean ? '招牌亮了' : bad.length ? '講完了，有地方弄錯' : '事情辦成了'}</h1>
    <p>${clean ? '不看字、不看答案，整件事自己講完。' : bad.length ? `有 ${bad.length} 件跟任務不一樣，看一下下面。` : words ? `你開口講了 ${words} 次。` : ''}</p></div>
    ${bad.length ? `<div class="card">${bad.map(r => `<p class="badl"><small>${esc(r.want || r.cue || '')}</small>${r.quiz && r.info && r.quiz !== r.info.o ? `${esc(who)}說的是「${esc(r.info.o)}」，你選了「${esc(r.quiz)}」。` : `${esc(who)}聽成「${esc(r.a?.zh?.replace(/。$/, '') || '')}」。`}</p>`).join('')}</div>` : ''}
    ${t3.length ? `<h2 class="sec">剛剛比較卡的</h2><div class="mine">${t3.map(r => row(r.right)).join('')}</div>` : ''}
    <div class="stack" style="margin-top:24px">${clean || bad.length ? '' : `<button class="cta" data-a="hard">挑戰：把字藏起來再講一次</button>`}${bad.length ? '<button class="cta" data-a="more">再講一次</button>' : ''}${nx ? `<button class="${clean ? 'cta' : 'sub'}" data-a="next">下一個場合：${esc(C().by[nx].title)}</button>` : ''}<button class="lk" data-a="home">今天先到這裡</button></div>
    <details style="margin-top:14px"><summary>剛剛講了什麼</summary><div class="chat flat">${out.log.map(r => [r.npc && ['npc', r.npc], ['me', r.a], r.reply && ['npc', r.reply], r.info && ['npc', r.info]].filter(Boolean).map(([w, x]) => `<div class="bub ${w} hl">${chipsHtml(chips(st().lang, x, own, dict))}${para('mean sm', x.zh)}${btns(x)}</div>`).join('')).join('')}</div></details>`;
  if (newly) play('sfx/on.mp3').catch(() => {});
  (async () => {
    const a = await choose(root);
    if (a === 'more') go('sim', { no }, { replace: true });
    else if (a === 'hard') { st().set.sub = false; save(); go('sim', { no }, { replace: true }); } else if (a === 'home') go('home');
    else if (a === 'next') go('level', { no: nx }, { replace: true });
  })();
});
