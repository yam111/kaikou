// 進階場合的聽力和應答。單獨記錄每種情況，不替原課打勾或改動複習日期。
import { $, C, answer as mark, choose, esc, head, hearBtns, hush, ico, item, lineOf, modeBtn, pic, reg, shuffle, taught, url } from './ui.js';
import { my, save, st } from './store.js';
import { view, go, back } from './nav.js';
import { chips, para } from './text.js';
import { ill, sceneOf } from './ill.js';
import { preload } from './voice.js';
import { runSteps, scr } from './lesson.js';
import { fetching, pt } from './path.js';
import { sets, lines } from './reply-sets.js';

const questions = sets.flatMap(s => s.turns.map(t => ({ no: s.no, id: t[0] })));
const key = q => `${q.no}/${q.id}`;
const record = q => my().replies?.[key(q)];
const progress = list => `${list.filter(record).length}／${list.length}`;
const needs = q => record(q) && !record(q).ok;

// 換一題時先出還沒練過的，再練需要加強的。同一句有兩種問法時，複習換一種。
function pick(list, prev) {
  const rank = q => !record(q) ? 0 : needs(q) ? 1 : 2;
  const choices = shuffle(list.filter(q => !prev || key(q) !== key(prev)));
  return choices.sort((a, b) => rank(a) - rank(b) || (record(a)?.at || 0) - (record(b)?.at || 0))[0];
}

export function replyRow() {
  const text = questions.some(record) ? `練過 ${progress(questions)} 題` : `${sets.length} 個場合，共 ${questions.length} 題`;
  return `<button class="row1" data-tab="replies">${pic('ear')}<span><b>聽完怎麼回</b><small>${text}。聽一句，選好回法，再自己回一句。</small></span>${ico('next')}</button>`;
}

view('replies', root => {
  const review = questions.filter(needs);
  root.innerHTML = head('聽完怎麼回') +
    `<section class="hero">${ill('chat', 'pl')}<small>進階場合　練過 ${progress(questions)} 題</small>
    <h2>聽懂了，怎麼接話？</h2><p>先看你的情況，再聽對方說什麼。選好怎麼回，就換你講或排出一句話。</p>
    <button class="cta" data-mix>練一題</button></section>
    ${review.length ? `<button class="row1" data-retry>${pic('calendar-dots')}<span><b>還有 ${review.length} 題可以加強</b><small>從剛才選錯、需要幫忙或跳過的題目裡挑一題</small></span>${ico('next')}</button>` : ''}
    <h2 class="sec">自己挑場合</h2><p class="secp">每個場合都有三種狀況，可以從任何一個開始。</p>
    <div class="path">${sets.map((s, i) => {
      const list = questions.filter(q => q.no === s.no), done = list.every(q => record(q)?.ok);
      return `<button data-case="${s.no}" class="${done ? 'ok' : ''}"><i>${done ? ico('ok') : i + 1}</i><span><b>${esc(s.title)}</b><small>${esc(s.who)}　練過 ${progress(list)} 題</small></span></button>`;
    }).join('')}</div>`;
  root.onclick = e => {
    const b = e.target.closest('[data-case],[data-mix],[data-retry]');
    if (!b) return;
    const pool = b.dataset.case ? questions.filter(q => q.no === +b.dataset.case) : b.hasAttribute('data-retry') ? review : questions;
    go('reply', pick(pool));
  };
});

view('reply', (root, q) => {
  if (!C().by[q.no]) return fetching(root);
  const l = C().by[q.no], topic = sets.find(s => s.no === q.no), turn = topic.turns.find(t => t[0] === q.id);
  const { prompts, answer } = lines(l, turn), last = record(q);
  const v = q.v ?? (last ? (last.v + 1) % prompts.length : Math.floor(Math.random() * prompts.length)), x = prompts[v];
  const lang = st().lang, own = taught(999, l.word), dict = C().common;
  const spell = a => chips(lang, a, own, dict);
  preload([...x.a, ...answer.a].map(url));
  root.classList.add('full', 'ls');
  root.innerHTML = head(topic.title, modeBtn()) + '<div class="box"></div>';
  const box = $('.box', root);

  (async () => {
    const opts = shuffle(topic.turns), voice = reg(x);
    const d = scr(box, `聽${esc(topic.who)}說完，你怎麼回？`,
      `${ill(sceneOf(lang, q.no), 'pl')}${para('scene', topic.scene)}
       <div class="hb"><button data-play="${voice}">${ico('play')}聽對方說</button><button data-slow="${voice}">${ico('slow')}放慢聽</button></div>
       <button class="lk" data-text aria-expanded="false">看原文</button><div data-transcript hidden>${lineOf(x, { zh: false })}</div>`,
      `<div class="opts">${opts.map((t, i) => `<button data-a="${i}">${esc(t[2])}</button>`).join('')}</div>`);
    const show = $('[data-text]', d), original = $('[data-transcript]', d);
    show.onclick = () => {
      original.hidden = !original.hidden;
      const picture = $('.ill', d);
      if (picture) picture.hidden = !original.hidden;
      show.textContent = original.hidden ? '看原文' : '藏起原文';
      show.setAttribute('aria-expanded', !original.hidden);
    };
    let a, prev = null;
    for (;;) {
      a = await choose(d);
      if (a === null) return;
      hush();
      if (a === 'show') { a = prev; break; }
      if (opts[a] === turn) break;
      prev = a;
      const b = $(`.opts [data-a="${a}"]`, d);
      b.classList.add('nope');
      b.disabled = true;
      mark(d, false, '這次選錯了，再聽或重選');
      if (!$('[data-a=show]', d)) $('.foot', d).insertAdjacentHTML('beforeend', '<button class="lk" data-a="show">看答案和原因</button>');
    }
    const right = opts[a] === turn;
    const f = scr(box, right ? '選對了' : '先聽懂對方的意思',
      `${lineOf(x, { zh: false, tap: true })}${para('mean sm', x.zh)}${hearBtns(x)}
       ${right ? '' : para('note', '你選了「' + opts[a][2] + '」。')}${para('ask', turn[2])}${para('scene', turn[3])}`,
      '<div class="stack"><button class="cta" data-a="say">練習回一句</button><button class="lk" data-a="again">這題再聽一次</button></div>');
    mark(f, right, right ? '選對了' : '這次選錯了');
    const action = await choose(f);
    if (action === null) return;
    hush();
    const again = () => go('reply', { ...q, v }, { replace: true });
    if (action === 'again') return again();

    const c = { no: q.no, own, dict, noun: true };
    const step = { ...answer, k: 'recall', tag: '換你自己講', cue: `對方說「${x.zh}」`, go: '看結果' };
    const miss = await runSteps(root, [step], c);
    if (miss === null) return;
    const said = c.pts.has(answer.t), laid = c.tl.has(answer.t), ok = right && !miss.length;
    (my().replies ||= {})[key(q)] = { at: Date.now(), ok, v };
    save();
    const group = questions.filter(y => y.no === q.no), same = group.some(y => !record(y));
    const summary = laid ? '練過排句子' : said || !miss.length ? '練過口說' : '可以再試著回一句';
    root.classList.remove('full', 'ls');
    root.innerHTML = head('聽完怎麼回') +
      `<div class="res"><h1>${esc(topic.title)}</h1><p>${right ? '選對回法' : '看過解析'}，${summary}。這個場合練過 ${progress(group)} 題。</p></div>
       <h2 class="sec3">可以這樣回</h2><div class="mine">${item(answer, spell(answer), '', pt(c, answer))}</div>
       <h2 class="sec3">${esc(topic.who)}說的話</h2><div class="mine">${item(x, spell(x), '')}</div>
       <div class="foot"><div class="stack">
         <button class="cta" data-a="next">${same ? '同個場合，換個狀況' : '換個場合'}</button>
         <button class="sub" data-a="again">再練這一題</button><button class="lk" data-a="up">回到清單</button>
       </div></div>`;
    const next = await choose(root);
    if (next === 'again') again();
    if (next === 'up') back();
    if (next === 'next') go('reply', pick(same ? group : questions.filter(y => y.no !== q.no), q), { replace: true });
  })();
});
