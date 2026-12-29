// 每一關的「上場」不開畫面跑很多遍：照任務回答一定要過；亂回答不會洩題、按跳過才能往下；求救句要有人理。
// 進階場合再加兩種：一開口就把整件事講完（後面不可以再問同一件事）、講清楚的每一點對得到自己那一點。
// 用法：node test/sim_all.mjs [次數] [201-245]
import { pack } from './pack.mjs';
import { plan, run, best } from '../js/sim.js';
import { setLexicon, plain, kanaOf, repair, pick } from '../js/match.js';
const N = +(process.argv[2] || 60), [lo, hi = lo] = (process.argv[3] || '0-999').split('-').map(Number);
let bad = 0, runs = 0;
const told = new Set();
const no = (l, m) => { bad++; const s = `✗ ${l.lang}${l.no} ${l.title}：${m}`; if (!told.has(s)) { told.add(s); console.log(s); } };
const why = r => JSON.stringify(r.log.filter(x => !x.ok || x.help >= 2).map(x => [x.id, x.want, '講了', x.last, '對到', x.a.k]));
for (const lang of ['ja', 'en']) {
  const d = pack(lang);
  if (d.lex) setLexicon(d.lex);
  for (const l of d.levels.filter(l => l.no >= lo && l.no <= hi)) {
    l.lang = lang;
    const seen = new Set();
    for (let i = 0; i < N; i++) {
      runs++;
      // 1. 照任務講；日文一半用漢字、一半用假名（手機兩種都可能給）
      const kana = lang === 'ja' && i % 2, says = a => kana ? kanaOf(a.t) : plain(lang, a.t);
      let step = 0, asked = false, fails = 0;
      const ui = (mode) => ({
        turn() { fails = 0; }, heard() {}, result() {}, npc: async () => true, help: async () => no(l, '沒點提示就給了提示或答案'),
        async listen(st) {
          if (++step > 200) throw new Error(`回合 ${st.t.id} 卡住`);
          seen.add(st.t.id);
          if (mode === 'ask' && st.line && !asked && !st.t.flag.includes('r')) { asked = true; return { type: 'say', alts: [lang === 'ja' ? 'すみません、もう一度お願いします' : 'Sorry, could you say that again?'] }; }
          asked = false;
          if (mode === 'junk' && ++fails > 5) return { type: 'skip' };
          if (mode === 'junk') return Math.random() < .4 ? { type: 'silent' } : { type: 'say', alts: [lang === 'ja' ? 'あのー天気がどうかな' : 'umm banana telephone'] };
          const a = st.want ? st.t.ans.find(x => x.k === st.want.k) : st.t.ans[Math.floor(Math.random() * st.t.ans.length)];
          return { type: 'say', alts: [says(a)] };
        },
        async quiz(q, opts, info) { if (new Set(opts).size !== opts.length) no(l, `「${q}」的選項重複：${opts}`); if (!opts.includes(info.o)) no(l, `「${q}」選項裡沒有答案`); return info.o; },
      });
      try {
        const r = await run(l, lang, ui('good'), plan(l.sim));
        if (!r.pass) no(l, `照任務講卻沒過：${why(r)}`);
        step = 0;
        const s = await run(l, lang, ui('ask'), plan(l.sim));
        if (!s.pass) no(l, `有開口求救之後沒過：${why(s)}`);
        if (l.sim.turns.some(t => t.npc.length && !t.flag.includes('r')) && !s.repairs) no(l, '求救句沒人理');
        step = 0;
        if (i < 6) { const j = await run(l, lang, ui('junk'), plan(l.sim)); if (j.pass) no(l, '亂講也過關'); }
        if (l.tell && i < 12) {                                              // 第一次開口就把整件事講完
          const all = l.tell.pts.map(says).join(lang === 'ja' ? '、' : '. '), left = [], u = ui('good'), said = [];
          let first = true;
          step = 0;
          u.turn = s => left.push(s);
          const real = u.listen;
          u.listen = async s => { if (first) { first = false; said.push(all); const m = pick(lang, s.t, [all]); return m && (!s.want || m.a.k === s.want.k) ? { type: 'say', alts: [all] } : real(s); } return real(s); };
          const t = await run(l, lang, u, plan(l.sim));
          if (!t.pass) no(l, `一次講完之後沒過：${why(t)}`);
          for (const s of left.slice(1)) if (s.t.flag.includes('s') && t.log[0].heard && pick(lang, s.t, [all])?.a.k === s.want?.k && t.log[0].heard.length >= all.length - 2) no(l, `已經一次講完了，還問 ${s.t.id}`);
        }
      } catch (e) { no(l, e.message); break; }
    }
    for (const t of l.sim.turns) for (const k in t.jump) if (!seen.has(t.jump[k])) {      // 講成別的才會跳過去的回合：故意講那一句，要跳得過去、也走得完
      const a = t.ans.find(x => x.k === k), u = { turn: s => seen.add(s.t.id), heard() {}, result() {}, nudge() {}, npc: async () => true, generic: async () => true, help: async () => {}, quiz: async (q, o, i) => i.o,
        listen: async s => ({ type: 'say', alts: [plain(lang, (s.t === t ? a : s.want ? s.t.ans.find(x => x.k === s.want.k) : s.t.ans[0]).t)] }) };
      if (!await run(l, lang, u, plan(l.sim))) no(l, `講「${plain(lang, a.t)}」之後走不完`);
    }
    const miss = l.sim.turns.filter(t => !seen.has(t.id)).map(t => t.id);
    if (miss.length) no(l, `跑了 ${N} 遍都沒出現過的回合：${miss}`);
    if (l.tell) l.tell.pts.forEach((p, i) => {                               // 講清楚：每一點只對得到自己
      for (const f of lang === 'ja' ? [plain(lang, p.t), kanaOf(p.t)] : [plain(lang, p.t)]) l.tell.pts.forEach((q, j) => { const hit = !!pick(lang, { ans: [q] }, [f]); if (hit !== (i === j)) no(l, `講清楚第 ${i + 1} 點${hit ? '會被當成' : '對不到自己，第'}${j + 1} 點：${f}`); });
    });
    // 每個骨架句子拿去當回答，不該被當成聽不懂（除了求救關）
    if (l.no > 3) for (const k of l.say) for (const s of k.s) if (repair(lang, plain(lang, s.t))) console.log(`⚠ ${lang}${l.no} 骨架句會被當成求救句：${plain(lang, s.t)}`);
  }
  console.log(`${lang}：${d.levels.filter(l => l.no >= lo && l.no <= hi).length} 關`);
}
console.log(`共跑 ${runs * 2} 場，${bad ? `有 ${bad} 個問題` : '全部過得了，沒有卡住'}`);
process.exit(bad ? 1 : 0);
