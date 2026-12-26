// 上場：照劇本演對方。他講什麼，對方就照那個意思做；順序、任務、講法每次隨機。
import { musing, pick, plain, repair } from './match.js';
const rnd = a => a[Math.floor(Math.random() * a.length)];
const shuffle = a => { a = [...a]; for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };

// 先後條件：t.after 的都要在前面、t.before 的都要在後面
const inOrder = o => o.every((t, i) => !t.after?.some(x => o.findIndex(y => y.id === x) > i) && !t.before?.some(x => { const k = o.findIndex(y => y.id === x); return k >= 0 && k < i; }));
// 排這一次的回合：* 的打亂、! 的抽一個插進去、? 的只有跳過來才發生
export function plan(sim, prev) {
  const main = sim.turns.filter(t => !/[!?]/.test(t.flag)), sup = shuffle(sim.turns.filter(t => t.flag.includes('!') && t.id !== prev));
  let out = main;
  for (let go = 0; go < 60; go++) {
    const o = [];
    for (let i = 0; i < main.length;) {
      let j = i;
      while (j < main.length && main[j].flag.includes('*')) j++;
      if (j > i) { o.push(...shuffle(main.slice(i, j))); i = j; } else o.push(main[i++]);
    }
    if (inOrder(o)) { out = o; break; }
  }
  for (const s of sup) {                                               // 突發：從放得進去的位置挑一個；第一個抽到的放不進去就換下一個
    const ok = [...out.keys()].map(i => [...out.slice(0, i + 1), s, ...out.slice(i + 1)]).filter(inOrder);
    if (ok.length) { out = rnd(ok); break; }
  }
  return out.map(t => ({ t, want: t.want.length ? rnd(t.want) : null, line: t.npc.length ? rnd(t.npc) : null }));
}

// ui：npc(句, {rate})、listen(這一回合)、result(這一回合, 紀錄)、quiz(問題, 選項, 句)、turn(…)、generic(種類)
// listen 回傳 {type:'say', alts} {type:'key', k} {type:'stuck'} {type:'silent'} {type:'quit'}
export async function run(level, lang, ui, steps) {
  const log = [], queue = [...steps], spoke = [];                         // spoke：這場他講過的話
  let helps = 0, repairs = 0;
  const end = level.sim.end.length ? rnd(level.sim.end) : null;
  while (queue.length) {
    const step = queue.shift(), { t, want } = step;
    if (t.flag.includes('s') && spoke.some(h => { const m = pick(lang, t, h); return m && (!want || m.a.k === want.k); })) continue;      // s：這一點他前面已經一起講了，對方就不再問
    let line = step.line, tries = 0, help = 0, think = 0, got = null, heard = '', said = [];
    const rec = { id: t.id, cue: t.cue, want: want?.zh || '', npc: line, tries: 0, help: 0, repair: 0, heard: '', a: null, ok: true };
    ui.turn(step);
    if (line && await ui.npc(line, {}) === false) return null;
    while (!got) {
      const r = await ui.listen(step, { tries, help });
      if (r.type === 'quit') return null;
      if (r.type === 'key') { got = t.ans.find(a => a.k === r.k); heard = ''; spoke.push([plain(lang, got.t)]); break; }
      if (r.type === 'stuck') {                                          // 「不會講」：先給對方那句的意思，再給答案
        help = Math.min(help + 1, 2); helps++;
        await ui.help(step, help, best(t, want));
        continue;
      }
      if (r.type === 'silent') { tries++; if (line && tries % 2 && await ui.npc(line, {}) === false) return null; if (!line) ui.nudge(step); continue; }
      said = r.alts; heard = rec.last = r.alts[0] || '';
      const hit = pick(lang, t, said), muse = musing(lang, said[0], hit && plain(lang, hit.a.t)), m = muse ? null : hit;
      if (muse && ++think % 3) { ui.heard(heard, 'think'); continue; }      // 還在想：等他，不算講錯。連三次都是這樣就當沒聽懂，該給提示了
      const ask = !t.flag.includes('r') && line && !(m && (!want || m.a.k === want.k) && repair(lang, plain(lang, m.a.t))), rep = ask && (r.alts.map(x => repair(lang, x)).find(Boolean) || (!m && repair(lang, said[0], true)));
      if (rep) {                                                         // 他開口說聽不懂：對方再講一次、放慢、或換簡單的講
        rec.repair++; repairs++;
        ui.heard(heard, 'repair');
        const next = rep === 'lost' || rec.repair > 1 ? t.easy || line : line;
        if (await ui.npc(next, { rate: rep === 'slow' ? .78 : 1 }) === false) return null;
        continue;
      }
      if (m) { got = m.a; heard = m.heard; spoke.push(said); break; }
      tries++; rec.tries++;
      ui.heard(heard, 'no');
      if (help >= 2) { got = best(t, want); rec.forced = true; break; }   // 看著答案念，手機還是聽不出來就放行，不卡住
      if (await ui.generic(tries) === false) return null;
      if (tries >= 2 && line && t.easy) { if (await ui.npc(t.easy, {}) === false) return null; }
      if (tries >= 3) { help = 2; helps++; await ui.help(step, 2, best(t, want)); }
    }
    ui.heard(heard, 'ok');
    rec.a = got; rec.heard = heard; rec.help = help;
    if (await ui.result(step, rec) === false) return null;                 // 停在他講的那句，按了對方才接著講。他重講成別的回答，rec.a 就換掉
    got = rec.a;
    rec.ok = !want || got.k === want.k;
    rec.right = want ? t.ans.find(a => a.k === want.k) : got;
    const re = t.react[got.k];
    if (re?.length) { rec.reply = rnd(re); if (await ui.npc(rec.reply, {}) === false) return null; }
    if (t.info.length) {                                                 // 對方給資訊，考他有沒有聽懂
      const info = rnd(t.info);
      rec.info = info;
      if (await ui.npc(info, {}) === false) return null;
      const opts = shuffle([info, ...shuffle(t.info.filter(x => x !== info)).slice(0, 3)]).map(x => x.o);
      const q = await ui.quiz(t.q, opts, info, rec);
      if (q === null) return null;
      rec.quiz = q; rec.ok = rec.ok && q === info.o;
    }
    log.push(rec);
    const j = t.jump[got.k];
    if (j) { const nt = level.sim.turns.find(x => x.id === j); if (nt) queue.unshift({ t: nt, want: nt.want.length ? rnd(nt.want) : null, line: nt.npc.length ? rnd(nt.npc) : null }); }
  }
  if (end) await ui.npc(end, { end: true });
  const pass = log.every(r => r.ok) && !log.some(r => r.help >= 2);
  return { log, pass, helps, repairs };
}
export const best = (t, want) => (want && t.ans.find(a => a.k === want.k)) || t.ans[t.ans.length > 1 && !want ? t.ans.length - 1 : 0];

// 抓三句：任務弄錯的、看答案的、講好幾次對方才懂的
export function three(log) {
  return log.map(r => ({ r, w: (r.ok ? 0 : 4) + (r.help >= 2 ? 3 : r.help) + r.tries })).filter(x => x.w > 0 && x.r.right).sort((a, b) => b.w - a.w).slice(0, 3).map(x => x.r);
}
