// 課文資料：初階那包，加上進階另外打包的 data/ja2.json、ja3.json，合成一份給測試用
import fs from 'node:fs';
export function pack(lang) {
  const at = n => new URL(`../data/${lang}${n}.json`, import.meta.url), d = JSON.parse(fs.readFileSync(at('')));
  for (const n of [2, 3]) if (fs.existsSync(at(n))) {
    const p = JSON.parse(fs.readFileSync(at(n)));
    d.levels.push(...p.levels);
    for (const k in p.lex) d.lex[k] = d.lex[k] ? `${d.lex[k]}|${p.lex[k]}` : p.lex[k];
  }
  return d;
}
