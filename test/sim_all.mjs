// 每一關的「上場」不開畫面跑很多遍：照任務回答一定要過；亂回答不能卡死；求救句要有人理。
// 用法：node test/sim_all.mjs [次數]
import fs from 'node:fs';
import { plan, run, best } from '../js/sim.js';
import { setLexicon, plain, kanaOf, repair, pick } from '../js/match.js';
const N = +(process.argv[2] || 60);
let bad = 0, runs = 0;
const told = new Set();
const no = (l, m) => { bad++; const s = `✗ ${l.lang}${l.no} ${l.title}：${m}`; if (!told.has(s)) { told.add(s); console.log(s); } };
const why = r => JSON.stringify(r.log.filter(x => !x.ok || x.help >= 2).map(x => [x.id, x.want, '講了', x.last, '對到', x.a.k]));
for (const lang of ['ja', 'en']) {
  const d = JSON.parse(fs.readFileSync(new URL(`../data/${lang}.json`, import.meta.url)));
  if (d.lex) setLexicon(d.lex);
  for (const l of d.levels) {
    l.lang = lang;
    const seen = new Set();
    for (let i = 0; i < N; i++) {
      runs++;
      // 1. 照任務講；日文一半用漢字、一半用假名（手機兩種都可能給）
      const kana = lang === 'ja' && i % 2, says = a => kana ? kanaOf(a.t) : plain(lang, a.t);
      let step = 0, asked = false;
      const ui = (mode) => ({
        turn() {}, heard() {}, result() {}, nudge() {}, npc: async () => true, generic: async () => true, help: async () => {},
        async listen(st) {
          if (++step > 200) throw new Error(`回合 ${st.t.id} 卡住`);
          seen.add(st.t.id);
          if (mode === 'ask' && st.line && !asked && !st.t.flag.includes('r')) { asked = true; return { type: 'say', alts: [lang === 'ja' ? 'すみません、もう一度お願いします' : 'Sorry, could you say that again?'] }; }
          asked = false;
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
      } catch (e) { no(l, e.message); break; }
    }
    const miss = l.sim.turns.filter(t => !seen.has(t.id)).map(t => t.id);
    if (miss.length) no(l, `跑了 ${N} 遍都沒出現過的回合：${miss}`);
    // 每個骨架句子拿去當回答，不該被當成聽不懂（除了求救關）
    if (l.no > 3) for (const k of l.say) for (const s of k.s) if (repair(lang, plain(lang, s.t))) console.log(`⚠ ${lang}${l.no} 骨架句會被當成求救句：${plain(lang, s.t)}`);
  }
  console.log(`${lang}：${d.levels.length} 關`);
}
console.log(`共跑 ${runs * 2} 場，${bad ? `有 ${bad} 個問題` : '全部過得了，沒有卡住'}`);
process.exit(bad ? 1 : 0);
