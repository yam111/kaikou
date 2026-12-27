// 從零開始的課：語音辨識聽寫出來的字，照上課的標準判，列出「明明講對卻沒過」的。用法：node test/asr_zero.mjs ja 聽寫.json
import fs from 'node:fs';
import { verdict, plain, setLexicon, setWords } from '../js/match.js';
import { chips } from '../js/text.js';
const [lang, f] = process.argv.slice(2);
const d = JSON.parse(fs.readFileSync(new URL(`../data/${lang}.json`, import.meta.url))), got = JSON.parse(fs.readFileSync(f));
if (d.lex) setLexicon(d.lex);
setWords(lang, [...d.zero, ...d.man].flatMap(l => Object.keys(l.word)), [...Object.keys(d.common), ...d.levels.flatMap(l => Object.keys(l.word))]);
const own = {}, n = [0, 0, 0], bad = new Map();
for (const l of [...d.zero, ...d.man]) {
  Object.assign(own, l.word, l.wx);
  for (const s of [...l.steps, ...(l.more || []).map(m => ({ ...m, k: 'talk' }))]) for (const x of s.k === 'talk' ? s.lines.filter(y => y.who === 'me') : ['block', 'join', 'swap', 'recall'].includes(s.k) ? [s] : []) for (const h of x.a) if (got[h] !== undefined) {
    const v = verdict(lang, x, chips(lang, x, own, d.dict || d.common), [got[h] || '（沒聽到）']).level;
    n[v]++;
    if (!v) { const k = plain(lang, x.t); bad.set(k, [...(bad.get(k) || [l.no - 100, s.k]), got[h]]); }
  }
}
console.log(`${lang} 從零開始：講對了 ${n[2]}、聽得懂 ${n[1]}、沒過 ${n[0]}`);
for (const [k, v] of bad) console.log(`  第 ${v[0]} 課 ${v[1]}「${k}」 聽成：${v.slice(2).join('｜')}`);
