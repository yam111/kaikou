// 把一關的「上場」用最少的場數印成對話，讓每種任務、問法、資訊、突發都出現過，拿來念順不順。
// 用法：node test/talks.mjs ja 11（直接讀 content/ 的課文，不用先 build）
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { plan, run } from '../js/sim.js';
import { plain } from '../js/match.js';
const [lang, no] = [process.argv[2], +process.argv[3]];
const py = spawnSync('python', [fileURLToPath(new URL('../tools/course.py', import.meta.url)), 'pack', lang, String(no)], { encoding: 'utf8', maxBuffer: 1 << 26, windowsHide: true });
if (py.status) { console.error(py.stdout + py.stderr); process.exit(1); }
const l = JSON.parse(py.stdout), runs = [], P = x => `${plain(lang, x.t)}（${x.zh}）`;
for (let i = 0; i < 800; i++) {
  const cov = new Set(), out = [];
  const ui = {
    heard() {}, result() {}, nudge() {}, generic: async () => true, help: async () => {},
    turn(st) { cov.add('T' + st.t.id + (st.want?.k || '')); out.push(`  〔${st.t.id}${st.t.flag.includes('!') ? ' 突發' : ''}〕${[st.t.cue && '學習者的情境：' + st.t.cue, st.want && '學習者的任務：' + st.want.zh].filter(Boolean).join('　')}`); },
    npc: async x => { cov.add('N' + x.t); out.push('    對方：' + P(x)); return true; },
    async listen(st) { const a = st.want ? st.t.ans.find(x => x.k === st.want.k) : st.t.ans[Math.floor(Math.random() * st.t.ans.length)]; cov.add('A' + a.t); out.push('    學習者：' + P(a)); return { type: 'say', alts: [plain(lang, a.t)] }; },
    async quiz(q, opts, info) { return info.o; },
  };
  await run({ ...l, lang }, lang, ui, plan(l.sim));
  runs.push({ cov, out });
}
const need = new Set(runs.flatMap(r => [...r.cov]));
console.log(`場景：${l.scene || l.title}\n開場：${l.sim.open || ''}`);
for (let n = 1; need.size; n++) {
  let best = runs[0], score = -1;
  for (const r of runs) { let s = 0; for (const c of r.cov) if (need.has(c)) s++; if (s > score) { score = s; best = r; } }
  if (score <= 0) break;
  for (const c of best.cov) need.delete(c);
  console.log(`\n── 第 ${n} 場\n${best.out.join('\n')}`);
}
