// 「為什麼這樣說」與隔天的換情境練習。例句和聲音都來自該課。
import { usage, place, transfer } from './usage-data.js';
import { st, my } from './store.js';
import { C, esc, reg, ico, taught, sheet } from './ui.js';
import { plain } from './match.js';
import { lessonGap, gapStep } from './particles.js';

export const lessonRule = no => usage[st().lang][no - 101];
export const idFor = no => 'u:' + no;

// 入門課先在句子第一次出現的地方說明。每一題的索引跟舊版的句子編號分開。
export function ruleStep(l, review = false, extra = false) {
  const no = l.no, q = extra ? place : lessonRule(no);
  if (!q) return null;
  const example = l.steps.filter(s => s.k === 'join')[q[1] - 1];
  const progress = my().item[idFor(no)];
  const answer = (no + (review ? (progress?.n || 0) + 1 : 0)) % 2;
  return { k: 'usage', no, q, example: extra ? null : example, answer, review, extra };
}

export function challenge(l, review = false) {
  const q = lessonRule(l.no);
  if (!q) return null;
  const x = transfer(st().lang, l, q);
  if (!x) return null;
  const trial = { ...x, k: 'recall', cue: q[5], tag: '換個情境，自己講', no: l.no, own: taught(l.no), trial: true };
  if (!review) return trial;
  // 隔天把情境換成另一題。優先挑含有同一用法、在該課練過的句子。
  const pool = l.steps.filter(s => ['join', 'swap', 'recall'].includes(s.k) && s.t !== x.t);
  const fits = pool.filter(s => q.slice(2, 4).some(([form]) => plain(st().lang, s.t).toLowerCase().includes(form.toLowerCase().replace(/[.?!]$/, ''))));
  const choices = fits.length ? fits : pool;
  const n = my().item[idFor(l.no)]?.n || 0;
  const pick = choices[n % choices.length];
  return pick ? { ...trial, ...pick, k: 'recall', cue: pick.cue || '換你用這個說法', tag: '換句話，自己講' } : trial;
}

export function guided(l, steps) {
  const rule = ruleStep(l), gap = lessonGap(l.no);
  if (!rule && !gap) return steps;
  const out = [], trial = challenge(l);
  let join = 0, added = false;
  for (const s of steps) {
    if (s.k === 'join') {
      join++;
      if (l.no === 115 && st().lang === 'ja' && join === 1) out.push(ruleStep(l, false, true));
      if (rule && join === rule.q[1]) out.push(rule);
    }
    if (!added && s.k === 'talk') {
      const task = gap && gapStep(gap);
      if (task) out.push(task);
      if (trial) out.push(trial);
      added = true;
    }
    out.push(s);
  }
  return out;
}

// 舊版記的是已上完幾步。只在接續舊的半堂課時換算，不能讓新插入的小節把人送回已上過的地方。
export function resumeAt(lv, steps) {
  const n = lv.at || 0;
  if (lv.guided || !n) return n;
  let i = 0, count = 0;
  while (i < steps.length && count < n) {
    const s = steps[i++];
    if (s.k !== 'usage' && s.k !== 'gapJa' && !s.trial) count++;
  }
  return i;
}

export const formHtml = ([t, r]) => `<b lang="${st().lang}">${esc(t)}</b>${r && st().set.roma ? `<small>${esc(r)}</small>` : ''}`;
export const explanation = s => st().lang === 'ja' && !st().set.roma ? s.replace(/（[a-zāīūēō ]+）/gi, '') : s;
export function ruleHtml(q, example = null) {
  const row = a => `<div class="useRow">${formHtml(a)}<p>${esc(explanation(a[2]))}</p></div>`;
  return `<div class="useNote"><h2>${esc(q[0])}</h2>${row(q[2])}${row(q[3])}
    ${example?.a ? `<button class="useHear" data-play="${reg(example)}">${ico('play')}<span>聽課文　${esc(example.zh)}</span></button>` : ''}</div>`;
}
export function seeRule(s) {
  sheet(ruleHtml(s.q, s.example) + '<button class="cta" data-close>回到練習</button>');
}
