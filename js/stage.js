// 場合的最後一段：跟對方真的講一次。對話怎麼走在 sim.js，這裡是畫面。他每講完一句都停住，按了對方才接著講。
import { $, $$, C, ico, lamp, hear, heardText, speak, btns, quiet, hush, esc, urls, board, nextNo, choose, wait, taught, lineOf, noMic, micErr, modeBtn, showMode, onFlip, tail, replayLine } from './ui.js';
import { st, my, level, save, plant, grade } from './store.js';
import { preload, play } from './voice.js';
import { view, go } from './nav.js';
import { chips, chipsHtml, para } from './text.js';
import { plan, run, three } from './sim.js';
import { whoOf } from './steps.js';
import { recordStudy, route } from './plan.js';
import { plain, hasName, pick, verdict, NEAR } from './match.js';
import { points, whole } from './rate.js';
import { stay } from './lesson.js';
import { fetching } from './path.js';
import { ill, sceneOf } from './ill.js';

view('sim', (root, { no }) => {
  if (!C().by[no]) return fetching(root);
  const l = C().by[no], lang = st().lang, lv = level(no), who = whoOf(l), own = taught(999, l.word), dict = C().common;
  const cs = x => chips(lang, x, own, dict);
  const steps = plan(l.sim, lv.sup);
  lv.sup = steps.map(s => s.t).find(t => t.flag.includes('!'))?.id;
  preload(urls(l));
  root.classList.add('full', 'ls');
  const hidden = !st().set.sub;                                            // 挑戰：看不到對方說的字
  root.innerHTML = `<div class="hd"><button class="ic" data-back aria-label="離開">${ico('x')}</button><div class="bar"><i></i></div>${modeBtn()}<button class="eye" aria-pressed="${hidden}">${hidden ? '顯示字' : '藏起字'}</button></div>
    <div class="box"><div class="scr in talkbox"><div class="tag">跟${esc(who)}真的講一次</div><div class="chat">${ill(sceneOf(lang, no), 'pl')}${para('scene', l.sim.open)}</div><div class="foot"></div></div></div>`;
  const d = $('.talkbox', root), chat = $('.chat', d), foot = $('.foot', d), bar = $('.bar i', root), eye = $('.eye', root);
  root.classList.toggle('hide', hidden);
  eye.onclick = () => { st().set.sub = !st().set.sub; save(); const h = !st().set.sub; root.classList.toggle('hide', h); eye.setAttribute('aria-pressed', h); eye.textContent = h ? '顯示字' : '藏起字'; if (!h) peeked = true; };
  let last = null, words = 0, taps = 0, turnN = 0, peeked = !hidden, cur = null;      // taps：用點的回了幾次
  const alive = () => root.isConnected, down = tail(chat);
  const setFoot = h => { foot.innerHTML = h; down(); };
  const txt = x => chipsHtml(cs(x), { one: true }) + para('mean sm', x.zh);
  const add = (w, x) => {
    const b = document.createElement('div');
    b.className = `bub ${w} hl in`;
    b.innerHTML = `${w === 'npc' ? `<button class="cover" data-un><span>點這裡看字</span></button>` : ''}<div class="txt">${txt(x)}</div>`;
    replayLine(b, x);
    chat.append(b);
    down();
    return b;
  };
  chat.addEventListener('click', e => { const b = e.target.closest('[data-un]'); if (b) { b.parentElement.classList.add('un'); peeked = true; } });
  // 聽他講一次：這一回合可能會講的每一句一起比，該講的那句放第一個。回傳 { alts }；按了旁邊的按鈕是 { a }，換成出聲／不出聲是 flip；離開是 null。now：直接開始聽
  const ear = async (ready, now) => {
    const { step } = cur, may = [...step.t.ans].sort((a, b) => (b.k === step.want?.k) - (a.k === step.want?.k));
    for (;;) {
      const tap = Promise.race([choose(d), onFlip()]), q = await Promise.race([hear(d, ready, may, now, { retry: cur.retry }).then(v => ({ v })), tap.then(a => ({ a }))]);
      ready = null;
      now = false;
      if (!alive()) return null;
      if ('a' in q) { hush(); if (q.a === 'nomic') noMic(); return q.a === null ? null : { a: q.a === 'nomic' ? 'flip' : q.a }; }
      if (q.v.gone) return null;
      const fit = q.v.fit || [], i = fit.indexOf(Math.min(...fit)), near = fit[i] <= NEAR[lang] ? hasName(lang, may[i].t) ? q.v.as[i] : plain(lang, may[i].t) : '', alts = !near ? q.v.alts : fit[i] <= 3 ? [near] : [...q.v.alts, near];      // 聲音就是某一句回答：用那一句
      if (q.v.silent || !alts?.length) { $('.heard', d).innerHTML = micErr(q.v); continue; }
      words++;
      cur.r = { ...q.v, may };
      return { alts };
    }
  };
  // 他講的對到 x 這一句，念得怎樣（跟上課同一種分數）。ok：對方聽懂了
  const rate = (x, ok) => {
    const { alts = [], fit, as, pro, clip, may } = cur.r, c = cs(x), i = may.indexOf(x), v = verdict(lang, x, c, alts, fit && { fit: fit[i], as: as[i] }), me = pro && may[pro.i] === x ? pro : null, n = points(me), lv = v.level || +(n >= 80 && whole(x, c, me));
    const wrong = cur.step.want && x.k !== cur.step.want.k && ok;
    if (wrong) return { ...v, raw: alts[0], lv: 0, n: null, clip, wrong: told(cur.step, x).q };
    return ok && !lv ? { ...v, raw: alts[0], lv: 1, n: null, clip } : { ...v, raw: alts[0], lv, n, pro: me, clip };      // 對方聽懂了，可是他講得比這一句短：不拿整句來扣他分
  };
  // 不方便出聲：用點的選一句。回傳 { k 選了哪一種回答 }、{ a } 換成出聲；離開是 null
  const choice = async (step, title) => {
    setFoot(`<div class="turn"><small>${title}</small>${para('', step.want?.zh || step.t.cue || '回一句')}</div><div class="opts">${[...step.t.ans].sort(() => Math.random() - .5).map(a => `<button data-o data-a="k:${esc(a.k)}">${lineOf(a, { zh: false })}</button>`).join('')}</div>`);
    const a = await Promise.race([choose(d), onFlip()]);
    return a === null ? null : a === 'flip' ? { a } : { k: a.slice(2) };
  };
  // 選完馬上告訴他：這一句是不是他要講的
  const told = (step, x) => {
    const ok = !step.want || x.k === step.want.k, zh = s => esc(s.replace(/[。.]$/, ''));
    return { q: { ok, good: ok, title: !step.want ? '這樣回可以' : ok ? '對，就是這個意思' : '意思不一樣', text: ok ? '' : `這句是「${zh(x.zh)}」，<br>要講的是「${zh(step.want.zh)}」`, again: '重選' } };
  };
  const re = () => last ? '<button class="lk" data-a="re">再聽對方說</button>' : '', again = async () => { if (last) await speak(last[0], { v: 0, box: last[1] }); };
  let npcLast = false;
  const ui = {
    turn(step) { window.__turn = { id: step.t.id, want: step.want?.k }; cur = { step, hint: 0 }; bar.style.width = `${100 * turnN++ / (steps.length + 1)}%`; if (!step.line) last = null; },
    async npc(x, o) {
      if (!alive()) return false;
      if (npcLast) {
        setFoot('<div class="stack"><button class="cta" data-a="next">聽下一句</button></div>');
        if (await choose(d) === null) return false;
        hush();
      }
      npcLast = true;
      setFoot(`<p class="wait">${esc(who)}在說話…</p>`);
      const b = last?.[0] === x ? last[1] : add('npc', x);
      if (x.o) b.classList.add('cov');                                     // 等一下要考他聽懂沒，字先蓋起來
      last = [x, b];
      await speak(x, { v: 0, rate: o.rate || 1, box: b });
      await wait(o.end ? 500 : 200);
      return alive();
    },
    // 換他講
    async listen(step) {
      if (!alive()) return { type: 'quit' };
      npcLast = false;
      showMode();
      const model = cur.ans || (step.want ? step.t.ans.find(x => x.k === step.want.k) : step.t.ans.length === 1 ? step.t.ans[0] : null);
      const task = step.want?.zh || step.t.cue || '回一句', heard = cur.heard ? heardText(cur.r?.alts?.[0], model, cur.hint >= 2) : '';
      const turn = `<div class="turn${cur.heard ? ' bad' : ''}"><small>${cur.heard ? '這次沒聽清楚，想好再試' : cur.think ? '慢慢想，想好了再講' : '換你講'}</small>${para('', task)}</div>`;
      if (quiet()) {
        const z = await choice(step, '換你，選一句');
        if (!z) return { type: 'quit' };
        if (z.a) return ui.listen(step);
        cur.r = null;
        taps++;
        return { type: 'key', k: z.k };
      }
      const help = cur.hint ? `<div class="hintbox hl">${chipsHtml(cs(cur.ans), { mask: cur.hint >= 2 ? null : 'all' })}</div>` : '';
      setFoot(`${turn}${help}<p class="heard">${heard}</p><div class="lrow"><span>${re()}</span>${lamp('按一下，開口講')}<span>${cur.hint < 2 ? `<button class="lk" data-a="stuck">${cur.hint ? '看答案' : '提示'}</button>` : '<button class="lk dim" data-a="skip">跳過</button>'}</span></div>`);
      let ready = cur.fresh ? speak(cur.ans, { v: 0, box: $('.hintbox', d) }) : null;
      cur.fresh = false;
      for (;;) {
        const q = await ear(ready);
        if (!q) return { type: 'quit' };
        if (q.alts) return { type: 'say', alts: q.alts };
        if (q.a === 'stuck' || q.a === 'skip') return { type: q.a };
        if (q.a === 'flip') return ui.listen(step);
        ready = null;
        await again();
        if (!alive()) return { type: 'quit' };
      }
    },
    heard(t, k) { cur.heard = k === 'no' ? t : ''; cur.think = k === 'think'; cur.retry = (cur.think || k === 'no') ? cur.r : null; },
    async help(step, n, ans) { cur.hint = n; cur.ans = ans; cur.fresh = n >= 2; },
    // 他講完：停在他那一句。再講一次（用點的就是重選），講成別的回答就換成那一句
    async result(step, rec) {
      const b = add('me', rec.a), o = r => ({ x: rec.a, cs: cs(rec.a), r }), take = a => { if (a !== rec.a) { rec.a = a; $('.txt', b).innerHTML = txt(a); replayLine(b, a); } };
      if (!cur.r) speak(rec.a, { v: 0, box: b });                          // 用點的：念一次給他聽
      const more = async () => {
        for (;;) {
          if (quiet()) {
            const z = await choice(step, '重選一次');
            if (!z) return null;
            if (z.a) continue;
            take(step.t.ans.find(a => a.k === z.k));
            speak(rec.a, { v: 0, box: b });
            return o(told(step, rec.a));
          }
          setFoot(`<div class="turn"><small>再念一次</small>${para('', step.want?.zh || step.t.cue || rec.a.zh)}</div><p class="heard"></p><div class="lrow"><span>${re()}</span>${lamp('按一下，開口講')}<span><button class="lk dim" data-a="skip">跳過</button></span></div>`);
          const q = await ear(null, true);
          if (!q) return null;
          if (q.a === 're') { await again(); if (!alive()) return null; continue; }
          if (q.a) return undefined;
          const m = pick(lang, step.t, q.alts);
          if (m) take(m.a);
          return o(rate(rec.a, !!m));
        }
      };
      return await stay(d, b, o(cur.r ? rate(rec.a, true) : told(step, rec.a)), more) !== null && alive();
    },
    async quiz(q, opts, info) {
      npcLast = false;
      window.__info = info.o;
      setFoot(`<div class="turn"><small>聽懂了嗎？</small>${para('', q)}</div><div class="opts">${opts.map((o, i) => `<button data-a="${i}">${esc(o)}</button>`).join('')}</div><button class="lk" data-a="re">再聽對方說</button>`);
      let first;
      for (;;) {
        const a = await choose(d);
        if (a === null) return null;
        if (a === 're') { await speak(info, { v: 0, box: last?.[1] }); if (!alive()) return null; continue; }
        first ??= opts[a];
        const label = $('.turn small', foot);
        label.setAttribute('role', 'status');
        if (a !== 'show' && opts[a] !== info.o) {
          const b = $(`.opts [data-a="${a}"]`, foot);
          b.classList.add('nope');
          b.disabled = true;
          $('.turn', foot).classList.add('bad');
          label.innerHTML = ico('x') + ' 選錯了，可以再聽一次';
          if (!$('[data-a=show]', foot)) $('[data-a=re]', foot).insertAdjacentHTML('afterend', '<button class="lk" data-a="show">看答案</button>');
          continue;
        }
        last?.[1].classList.remove('cov');
        $('.turn', foot).classList.remove('bad');
        label.innerHTML = a === 'show' ? '對照答案' : ico('ok') + ' 答對了';
        $$('.opts button', foot).forEach((b, i) => { b.disabled = true; if (opts[i] === info.o) b.classList.add('yes'); });
        $$('.lk', foot).forEach(b => b.remove());
        foot.insertAdjacentHTML('beforeend', '<div class="stack"><button class="cta" data-a="go">繼續</button></div>');
        if (await choose(foot) === null) return null;
        return first;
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
    recordStudy(no);
    (lv.p ||= {}).sim = Date.now();
    const clean = out.pass && !peeked && !taps, newly = clean && !lv.pass;           // 沒看字、沒看答案、自己開口就辦成：招牌亮
    if (clean) lv.pass = Date.now();
    l.say.forEach((_, i) => plant(`s:${no}:${i}`));
    out.log.forEach(r => { if (r.npc) { plant(`t:${no}:${r.id}`); if (!r.ok || r.help >= 2) grade(`t:${no}:${r.id}`, 0); } });
    save();
    bar.style.width = '100%';
    setFoot('<div class="stack"><button class="cta" data-a="end">講完了，看結果</button></div>');
    if (await choose(d) === null) return;
    go('result', { no, out, words, taps, newly, clean }, { replace: true });
  })();
});

view('result', (root, { no, out, words, taps, newly, clean }) => {
  const l = C().by[no], bad = out.log.filter(r => !r.ok), t3 = three(out.log), nx = C().zero.some(z => !my().lv[z.no]?.end) ? nextNo(no) : route(), lesson = C().zby[nx], who = whoOf(l), own = taught(999, l.word), dict = C().common;
  const row = x => `<div class="it hl">${chipsHtml(chips(st().lang, x, own, dict))}<div class="itb"><p>${esc(x.zh)}</p>${btns(x)}</div></div>`;
  root.innerHTML = `<div class="hd"><button class="ic" data-back aria-label="回去">${ico('x')}</button><span></span><span class="ic"></span></div>
    <div class="res">${board(l, clean ? `lit${newly ? ' turn' : ''}` : 'half')}<h1>${clean ? '招牌亮了' : bad.length ? '講完了，有地方弄錯' : '事情辦成了'}</h1>
    <p>${clean ? '不看字、不看答案，整件事自己講完。' : bad.length ? `有 ${bad.length} 件跟任務不一樣，看一下下面。` : taps ? '這次是用點的。開口講、不看對方的字，招牌才會亮。' : words ? `你開口講了 ${words} 次。` : ''}</p></div>
    ${bad.length ? `<div class="card">${bad.map(r => `<p class="badl"><small>${esc(r.want || r.cue || '')}</small>${r.quiz && r.info && r.quiz !== r.info.o ? `${esc(who)}說的是「${esc(r.info.o)}」，你選了「${esc(r.quiz)}」。` : `${esc(who)}聽成「${esc(r.a?.zh?.replace(/。$/, '') || '')}」。`}</p>`).join('')}</div>` : ''}
    ${t3.length ? `<h2 class="sec">剛剛比較卡的</h2><div class="mine">${t3.map(r => row(r.right)).join('')}</div>` : ''}
    <div class="stack" style="margin-top:24px">${clean || bad.length || taps ? '' : `<button class="cta" data-a="hard">挑戰：把字藏起來再講一次</button>`}${bad.length ? '<button class="cta" data-a="more">再講一次</button>' : ''}${nx ? `<button class="${clean || (taps && !bad.length) ? 'cta' : 'sub'}" data-a="next">${lesson ? `下一課　${esc(lesson.title)}` : `下一個場合　${esc(C().by[nx]?.title || '')}`}</button>` : ''}<button class="lk" data-a="home">今天先到這裡</button></div>
    <details style="margin-top:14px"><summary>剛剛講了什麼</summary><div class="chat flat">${out.log.map(r => [r.npc && ['npc', r.npc], ['me', r.a], r.reply && ['npc', r.reply], r.info && ['npc', r.info]].filter(Boolean).map(([w, x]) => `<div class="bub ${w} hl">${chipsHtml(chips(st().lang, x, own, dict))}${para('mean sm', x.zh)}${btns(x)}</div>`).join('')).join('')}</div></details>`;
  if (newly) play('sfx/on.mp3').catch(() => {});
  (async () => {
    const a = await choose(root);
    if (a === 'more') go('sim', { no }, { replace: true });
    else if (a === 'hard') { st().set.sub = false; save(); go('sim', { no }, { replace: true }); } else if (a === 'home') go('home');
    else if (a === 'next') go(lesson ? 'lesson' : 'level', { no: nx }, { replace: true });
  })();
});
