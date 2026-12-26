// 語音辨識聽寫出來的字，拿去過骨架和上場的判斷。用法：node test/asr_match.mjs ja 聽寫.json
import fs from 'node:fs';
import { pack } from './pack.mjs';
import { judge, pick, plain, setLexicon } from '../js/match.js';
const [lang, f] = process.argv.slice(2);
const d = pack(lang), got = JSON.parse(fs.readFileSync(f));
if (d.lex) setLexicon(d.lex);
const n = [0, 0, 0], bad = [];
let sim = 0, wrong = 0, tell = 0, miss = 0;
for (const l of d.levels) {
  for (const k of l.say) for (const s of k.s) for (const h of s.a) if (got[h]) {
    const v = judge(lang, s.t, k.corep, got[h]).level;
    n[v]++;
    if (!v) bad.push(`第 ${l.no} 關 骨架　該：${plain(lang, s.t)}　聽寫：${got[h]}`);
  }
  if (l.tell) for (const p of l.tell.pts) for (const h of p.a) if (got[h]) {
    tell++;
    const hit = l.tell.pts.filter(q => pick(lang, { ans: [q] }, [got[h]]));
    if (hit.length !== 1 || hit[0] !== p) { miss++; bad.push(`第 ${l.no} 關 講清楚　該：${plain(lang, p.t)}　聽寫：${got[h]}　→ ${hit.length ? '當成 ' + hit.map(q => q.o || plain(lang, q.t)).join('＋') : '對不到'}`); }
  }
  for (const t of l.sim.turns) for (const a of t.ans) for (const h of a.a) if (got[h]) {
    sim++;
    const r = pick(lang, t, [got[h]]);
    if (r?.a !== a) { wrong++; bad.push(`第 ${l.no} 關 上場 ${t.id}　該：${plain(lang, a.t)}　聽寫：${got[h]}　→ ${r ? '當成 ' + r.a.k : '對不到'}`); }
  }
}
console.log(`骨架句：講得很清楚 ${n[2]}、聽得懂 ${n[1]}、聽不出來 ${n[0]}；上場回答 ${sim} 個，判錯 ${wrong} 個；講清楚 ${tell} 點，判錯 ${miss} 點`);
console.log(bad.join('\n'));
