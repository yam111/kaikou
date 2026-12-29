// 首頁、課末共用同一個安排。這是建議路線，其他課隨時可以打開。
import { C, isZero, nextZero, nextNo, nextMan, state, kindOf, esc } from './ui.js';
import { my, save, today } from './store.js';
import { lessonRule, idFor, ruleStep } from './usage.js';
import { oldZero, oldSay, reviewStep } from './steps.js';

// 跟句子複習一樣，凌晨四點換日。
const date = () => today(new Date(Date.now() - 4 * 3600000));
export const doneToday = () => my().study?.day === date() ? my().study.done : [];
export function recordStudy(no) {
  const done = doneToday();
  if (!done.includes(no)) done.push(no);
  my().study = { day: date(), done };
  save();
}

export function route() {
  const d = C(), lv = my().lv;
  // 有幾課都只上了一部分時，從最後操作的那一課接續。
  const mid = Object.keys(lv).map(Number).filter(no => !lv[no].end &&
    (d.zby[no] ? lv[no].at : !isZero(no) && state(no) === 'half' && (d.by[no] || d.more.some(m => m.groups.some(g => g.nos.includes(no))))));
  const time = n => Math.max(lv[n].touched || 0, ...Object.values(lv[n].p || {}));
  if (mid.length) return mid.sort((a, b) => time(b) - time(a))[0];
  const z = nextZero();
  if (z) return z.no;
  const scene = nextNo(), grammar = nextMan('文法'), manners = nextMan('怎麼講才禮貌');
  // 入門後，每一個場合穿插一課文法，每兩個場合補一課禮貌。舊生已有的進度保留。
  const count = d.first.filter(l => lv[l.no]?.end).length;
  const learnt = k => d.man.filter(l => kindOf(l.no) === k && lv[l.no]?.end).length;
  if (grammar && (!scene || learnt('文法') <= count)) return grammar.no;
  if (manners && (!scene || learnt('怎麼講才禮貌') < Math.floor(count / 2))) return manners.no;
  return scene;
}

export function warmup(no, ids) {
  const d = C(), v = my().lv[no] || {}, onPath = isZero(no);
  if (!no || (onPath ? v.at && !v.end : !d.by[no] || v.p?.s0)) return [];
  // 前一回卡住的先。最多一道用法和三句舊句子，避免積太多時永遠上不到新課。
  const weak = id => my().item[id]?.n && !my().item[id].s ? 1 : 0;
  const due = [...ids].sort((a, b) => weak(b) - weak(a));
  const id = due.find(k => k.startsWith('u:') && k !== idFor(no));
  const saved = id && reviewStep(id);
  // 舊版上完或程度測試跳過的課沒有用法紀錄。只補那一小節，不要求整課重上。
  const prior = !saved && d.zero.find(l => l.no !== no && my().lv[l.no]?.end && !my().item[idFor(l.no)] && lessonRule(l.no));
  const use = saved || (prior && { ...ruleStep(prior), rid: idFor(prior.no), catchup: true });
  const old = onPath ? oldZero(no, due) : oldSay(no, due);
  const list = use ? [{ ...use, old: true }, ...old.slice(0, 3)] : old;
  return list.map((s, i) => ({ ...s, tag: `先複習　${i + 1}／${list.length}`, go: i + 1 === list.length ? '開始上新的' : '' }));
}

export function warmLabel(steps) {
  const first = steps[0], n = steps.length;
  if (!first) return '';
  if (!first.q) return `先複習 ${n} 句`;
  return `${first.catchup ? '先補學過的用法' : '先換情境複習'}${n > 1 ? `，再練 ${n - 1} 句` : ''}`;
}

export function todayText(no, warm, mid) {
  const n = doneToday().length, rule = lessonRule(no);
  const first = mid ? '接續上次進度' : warm.length ? (warm[0].catchup ? '補用法' : warm[0].review ? '換情境複習' : `複習 ${warm.length} 句`) : rule ? '認識新詞' : '看懂例句';
  const last = rule ? '造句、對話' : isZero(no) ? '自己造句、對話' : '聽懂對方、實際對話';
  const steps = [first, rule && !mid && '比較用法', last].filter(Boolean);
  return `<div class="todaySteps"><b>${n ? `今天已完成 ${n} 個單元` : '今天這樣學'}</b>${steps.map((s, i) => `<span>${i ? ' → ' : ''}${esc(s)}</span>`).join('')}</div>`;
}
