// 上場：畫面和結果。對話怎麼走在 sim.js。
import { $, $$, C, ico, lamp, hear, speak, btns, lineOf, quiet, hush, esc, urls, sheet, board, nextNo } from './ui.js';
import { st, level, save, plant, grade } from './store.js';
import { preload, play } from './voice.js';
import { view, go } from './nav.js';
import { plan, run, three } from './sim.js';
import { askSay, choose } from './practice.js';

const wait = ms => new Promise(r => setTimeout(r, ms));
// 求救句：第 1、2 關的骨架第一句
const RESCUE = () => { const by = C().by, out = []; for (const [no, k] of [[1, 0], [1, 1], [1, 2]]) { const s = by[no]?.say[k]?.s[0]; if (s) out.push({ s, use: by[no].say[k].use }); } return out; };

view('sim', (root, { no }) => {
  const l = C().by[no], lang = st().lang, lv = level(no);
  const steps = plan(l.sim, lv.sup);
  lv.sup = steps.map(s => s.t).find(t => t.flag.includes('!'))?.id;
  preload(urls(l));
  root.classList.add('full', 'sim');
  const todo = steps.filter(s => !s.t.flag.includes('!')).map(s => ({ id: s.t.id, zh: s.want?.zh || (s.t.info.length ? s.t.q : '') })).filter(x => x.zh);
  root.innerHTML = `<div class="hd"><button class="ic" data-back aria-label="離開">${ico('x')}</button><h1>${esc(l.title)}</h1><span class="ic"></span></div>
    ${board(l, 'live')}<p class="who">${esc(l.npc)}</p>
    <div class="sub1"></div>
    <ul class="todo"${todo.length ? '' : ' hidden'}>${todo.map(x => `<li data-t="${x.id}"><span>${esc(x.zh)}</span></li>`).join('')}</ul>
    <p class="say1"></p><div class="help" hidden></div><div class="sp"></div>
    <div class="foot"><p class="heard"></p><div class="ctl" style="width:100%"></div></div>`;
  const bd = $('.board', root), sub = $('.sub1', root), hd = $('.heard', root), hp = $('.help', root), ctl = $('.ctl', root), say1 = $('.say1', root);
  let last = null, words = 0;
  const alive = () => root.isConnected;
  const glow = v => bd.style.setProperty('--lv', v.toFixed(2));
  // 對方講的字先不給看，要看自己點
  const showSub = x => { last = x; sub.innerHTML = `<button class="lk" data-see>看對方說的字</button>`; };
  root.addEventListener('click', e => {
    if (e.target.closest('[data-see]') && last) sub.innerHTML = lineOf(last, { zh: false });
  });
  const ui = {
    turn(step) {
      window.__turn = { id: step.t.id, want: step.want?.k };
      hp.hidden = true;
      say1.textContent = step.t.cue || '';
      hd.textContent = '';
      if (step.want && !$(`[data-t="${step.t.id}"]`, root)) {              // 突發的：這時候才知道
        $('.todo', root).hidden = false;
        $('.todo', root).insertAdjacentHTML('beforeend', `<li data-t="${step.t.id}" class="in"><span>${esc(step.want.zh)}</span></li>`);
      }
      if (!step.line) { sub.innerHTML = ''; last = null; }
    },
    async npc(x, o) {
      if (!alive()) return false;
      ctl.innerHTML = '';
      hd.textContent = o.end ? '' : hd.textContent;
      showSub(x);
      await speak(x, { rate: o.rate || 1, onLevel: glow });
      glow(0);
      await wait(o.end ? 500 : 160);
      return alive();
    },
    async generic() { const g = l.generic; return ui.npc(g[Math.floor(Math.random() * g.length)], {}); },
    async listen(step) {
      if (!alive()) return { type: 'quit' };
      if (quiet()) {                                                       // 不方便出聲：用點的
        const opts = [...step.t.ans].sort(() => Math.random() - .5), res = step.line ? RESCUE().slice(0, 2) : [];
        ctl.innerHTML = `<div class="opts">${opts.map(a => `<button data-o data-a="k:${esc(a.k)}">${lineOf(a, { zh: false })}</button>`).join('')}${res.map((r, i) => `<button data-o data-a="r:${i}" style="background:none;border:1px solid var(--edge)">${lineOf(r.s, { zh: false })}</button>`).join('')}<button class="lk" style="background:none;min-height:40px" data-a="stuck">看不懂</button></div>`;
        const a = await choose(root);
        if (a === null) return { type: 'quit' };
        if (a === 'stuck') return { type: 'stuck' };
        words++;
        if (a[0] === 'r') return { type: 'say', alts: [lang === 'ja' ? (a[2] === '1' ? 'ゆっくり' : 'もう一度') : (a[2] === '1' ? 'slowly' : 'again')] };
        const x = step.t.ans.find(y => y.k === a.slice(2));
        await speak(x);
        return alive() ? { type: 'key', k: x.k } : { type: 'quit' };
      }
      ctl.innerHTML = `<div class="lrow">${step.line ? '<button class="lk" data-a="lost">聽不懂</button>' : '<span></span>'}${lamp()}<button class="lk" data-a="stuck">不會講</button></div>`;
      hd.dataset.k = '';
      for (;;) {
        const tap = choose(root);
        const q = await Promise.race([hear(root).then(v => ({ v })), tap.then(a => ({ a }))]);
        if (!alive()) return { type: 'quit' };
        if ('a' in q) {
          hush();
          if (q.a === null) return { type: 'quit' };
          if (q.a === 'stuck') return { type: 'stuck' };
          if (q.a === 'lost') {                                            // 教他開口求救，不直接幫他重放
            await new Promise(res => sheet(`<h2>跟對方這樣講</h2><p style="color:var(--dim);font-size:14.500px">講出來，對方就會再說一次、放慢，或換簡單的講法。</p>${RESCUE().map(r => `<div class="it">${lineOf(r.s)}${btns(r.s)}</div>`).join('')}<div class="stack" style="margin-top:16px"><button class="cta" data-close>我來講</button></div>`, res));
            if (!alive()) return { type: 'quit' };
            continue;
          }
          continue;
        }
        if (q.v.gone) return { type: 'quit' };
        if (!q.v.alts?.length) { if (q.v.err) continue; hd.textContent = '沒聽到聲音'; return { type: 'silent' }; }
        words++;
        return { type: 'say', alts: q.v.alts };
      }
    },
    heard(t, k) { hd.innerHTML = t ? `<b lang="${lang}">${esc(t)}</b>${k === 'no' ? '　對方沒聽懂' : ''}` : ''; ctl.innerHTML = ''; },
    async help(step, n, ans) {
      hp.hidden = false;
      const x = last && step.line ? last : null;
      hp.innerHTML = n === 1 && x ? `<small>對方說</small>${lineOf(x)}` : `<small>可以這樣講</small>${lineOf(ans)}<div style="margin-top:8px">${btns(ans)}</div>`;
      if (n === 1 && !x) { hp.innerHTML = `<small>可以這樣講</small>${lineOf(ans)}<div style="margin-top:8px">${btns(ans)}</div>`; }
      if (n >= 2 || !x) await speak(ans);
      else await wait(700);
    },
    nudge() { hd.textContent = '換你先開口'; },
    result(step, rec) {
      hp.hidden = true;
      const li = $(`[data-t="${step.t.id}"]`, root);
      if (li) { li.classList.toggle('ok', rec.ok); li.classList.toggle('no', !rec.ok); }
      say1.textContent = '';
    },
    async quiz(q, opts, info) {
      window.__info = info.o;
      for (;;) {
        ctl.innerHTML = `<p class="say1" style="margin:0 0 12px">${esc(q)}</p><div class="opts">${opts.map((o, i) => `<button data-a="${i}">${esc(o)}</button>`).join('')}<button class="lk" style="background:none;min-height:44px" data-a="re">請他再說一次</button></div>`;
        const a = await choose(root);
        if (a === null) return null;
        if (a === 're') {
          if (!quiet()) {                                                  // 要自己開口請對方再說一次
            const r = RESCUE()[0]?.s;
            ctl.innerHTML = `${r ? `<div class="help" style="margin:0 0 14px">${lineOf(r)}</div>` : ''}<div class="lrow"><span></span>${lamp()}<span></span></div>`;
            const v = await hear(root);
            if (!alive() || v.gone) return null;
            if (v.alts?.length) { words++; hd.innerHTML = `<b>${esc(v.alts[0])}</b>`; }
          }
          if (await ui.npc(info, {}) === false) return null;
          continue;
        }
        const ok = opts[a] === info.o;
        $$('.opts button', ctl).forEach((b, i) => { if (opts[i] === info.o) b.classList.add('yes'); else if (+a === i) b.classList.add('nope'); });
        if (!ok) sub.innerHTML = lineOf(info);
        await wait(ok ? 650 : 2200);
        ctl.innerHTML = '';
        return alive() ? opts[a] : null;
      }
    },
  };
  (async () => {
    sub.innerHTML = `<p class="say1">${esc(l.sim.open)}</p>`;
    ctl.innerHTML = `<div class="stack"><button class="cta" data-a="start">開始</button></div>`;
    if (await choose(root) === null) return;
    sub.innerHTML = '';
    const out = await run(l, lang, ui, steps);
    if (!out || !alive()) return;
    lv.tries = (lv.tries || 0) + 1;
    const newly = out.pass && !lv.pass;
    if (out.pass) lv.pass = Date.now();
    lv.last = { ok: out.log.filter(r => r.ok).length, n: out.log.length };
    if (out.pass) l.say.forEach((_, i) => plant(`s:${no}:${i}`));
    out.log.forEach(r => { if (r.npc) { plant(`t:${no}:${r.id}`); if (!r.ok || r.help >= 2) grade(`t:${no}:${r.id}`, 0); } });
    save();
    go('result', { no, out, words, newly }, { replace: true });
  })();
  return () => { glow(0); };
});

view('result', (root, { no, out, words, newly, fixed }) => {
  const l = C().by[no], bad = out.log.filter(r => !r.ok), t3 = three(out.log);
  const msg = out.pass ? `事情都辦成了，<span class="nb">你開口講了 ${words} 次</span>${out.repairs ? `，<span class="nb">還用求救句問了 ${out.repairs} 次</span>` : ''}。`
    : bad.length ? `有 ${bad.length} 件沒辦成。` : '事情辦成了，不過中間看了答案。不看答案再辦成一次，招牌就亮。';
  // 第一顆是最該做的：有講不順的先練熟；辦成了就去下一塊
  const nx = nextNo(no), acts = [];
  if (t3.length && !fixed) acts.push(['fix', `把${t3.length === 1 ? '這句' : `這 ${t3.length} 句`}講熟`]);
  if (out.pass && nx) acts.push(['next', `下一塊：${C().by[nx].title}`]);
  acts.push(['more', '再上場一次']);
  acts.push(out.pass ? ['home', '回街上'] : ['learn', '看這關的句子']);
  root.innerHTML = `<div class="hd"><button class="ic" data-back aria-label="回去">${ico('x')}</button><h1></h1><span class="ic"></span></div>
    <div class="res">${board(l, out.pass ? `lit${newly ? ' turn' : ''}` : 'half')}<h1>${out.pass ? (newly ? '招牌亮了' : '又辦成一次') : bad.length ? '差一點' : '快亮了'}</h1><p>${msg}</p></div>
    ${bad.length ? `<div class="card">${bad.map(r => `<div class="talkline"><small>${esc(r.want || r.cue || '')}</small><p>${r.quiz && r.info && r.quiz !== r.info.o ? `對方說的是「${esc(r.info.o)}」，你選了「${esc(r.quiz)}」。` : `對方聽成「${esc(r.a?.zh?.replace(/。$/, '') || '')}」。`}</p></div>`).join('')}</div>` : ''}
    ${t3.length ? `<h2 class="sec">${t3.length === 1 ? '這句' : `這 ${t3.length} 句`}再講一次</h2>${t3.map(r => `<div class="it">${lineOf(r.right)}${btns(r.right)}</div>`).join('')}` : ''}
    <div class="stack" style="margin-top:24px">${acts.map(([k, t], i) => `<button class="${i ? i > 1 ? 'lk' : 'sub' : 'cta'}" style="text-align:center" data-a="${k}">${esc(t)}</button>`).join('')}</div>
    <details style="margin-top:14px"><summary>剛剛的對話</summary>${out.log.map(r => `${r.npc ? `<div class="talkline">${lineOf(r.npc)}${btns(r.npc)}</div>` : ''}<div class="talkline me"><small>${r.heard ? `你說的，手機聽成「${esc(r.heard)}」` : '你'}</small>${lineOf(r.a)}</div>${r.reply ? `<div class="talkline">${lineOf(r.reply)}</div>` : ''}${r.info ? `<div class="talkline">${lineOf(r.info)}${btns(r.info)}</div>` : ''}`).join('')}</details>`;
  if (newly) play('sfx/on.mp3').catch(() => {});
  (async () => {
    const a = await choose(root);
    if (a === 'more') go('sim', { no }, { replace: true });
    else if (a === 'learn') go('learn', { no }, { replace: true });
    else if (a === 'home') go('street');
    else if (a === 'next') go('level', { no: nx }, { replace: true });
    else if (a === 'fix') go('fix', { no, out, words, items: t3.map(r => ({ x: { ...r.right, cue: r.want || r.cue || r.right.zh }, p: r.right.p })) }, { replace: true });
  })();
});
view('fix', (root, { no, out, words, items }) => {
  (async () => {
    for (let i = 0; i < items.length; i++) if (await askSay(root, items[i].x, items[i].p, { l: C().by[no], bar: 100 * i / items.length }) === null) return;
    go('result', { no, out, words, fixed: true }, { replace: true });
  })();
});
