// 每一課的句子拆成格子以後，格子下面寫什麼中文：node tools/gloss.mjs ja|en → 印 JSON（tools/gloss.py 拿去問）
//   一行一句：no 哪一課、k 外語｜中文、t 外語、zh 中文、tl [[格子的字, 字典給的中文, 這一格的名字]…]
import fs from 'fs';
import path from 'path';
import { fileURLToPath, pathToFileURL } from 'url';
const lang = process.argv[2], R = process.env.KK_ROOT || path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const { chips, tileKeys } = await import(pathToFileURL(path.join(R, 'js/text.js')).href);
const rd = f => JSON.parse(fs.readFileSync(path.join(R, `data/${f}.json`), 'utf8'));
const d = rd(lang), later = [...rd(lang + '2').levels, ...rd(lang + '3').levels], out = [], seen = new Map();
const all = { ...d.common };
for (const l of d.levels) for (const k in l.word) all[k] ??= l.word[k];                              // 跟 js/ui.js 的 put 一樣：前面的場合先算
const taught = (no, more) => Object.assign({}, ...d.zero.filter(l => l.no <= no).map(l => l.word), more);
const strip = s => s.replace(/\[[^\]]+\]/g, '');
const go = (no, x, own, dict) => {
  const cs = chips(lang, { ...x, cz: undefined }, own, dict);
  if (cs.length < 2) return;                                                                     // 只有一格的，中文就是整句的中文
  const ks = tileKeys(cs), tl = cs.map((c, i) => [c.h.replace(/<rt>.*?<\/rt>/g, '').replace(/<[^>]+>/g, '').replace(/&#?\w+;/g, "'"), c.zh, ks[i]]), t = strip(x.t).replace(/[<>]/g, '');
  const k = x.t + '｜' + x.zh, was = seen.get(k), s = JSON.stringify(tl);
  if (was) { if (!was.has(s)) { was.add(s); out.push({ no, k, t, zh: x.zh, tl }); } return; }
  seen.set(k, new Set([s])); out.push({ no, k, t, zh: x.zh, tl });
};
// 故事、短劇（gl）的格子一句一句標過、check.py 查過了；bad 是故意寫錯的選項
const deep = (no, o, ...how) => {
  if (Array.isArray(o)) return o.forEach(v => deep(no, v, ...how));
  if (!o || typeof o !== 'object') return;
  if (typeof o.t === 'string' && o.zh && !o.gl) for (const [own, dict] of how) go(no, o, own, dict);
  for (const [k, v] of Object.entries(o)) if (v && typeof v === 'object' && !['bad', 'word', 'wx'].includes(k)) deep(no, v, ...how);
};
const full = taught(999);
for (const l of d.zero) {
  deep(l.no, l.steps, [taught(l.no), all], [full, all]);                                        // 後面複習的時候，學過的字比較多，可能拆得不一樣
  deep(l.no, l.more, [Object.assign({}, ...d.zero.filter(x => x.no < l.no).map(x => x.wx), taught(l.no), l.wx), all]);
}
for (const l of d.man || []) { deep(l.no, l.steps, [taught(l.no, l.word), all]); deep(l.no, l.more, [Object.assign({}, ...d.zero.map(x => x.wx), taught(l.no, l.word), l.wx), all]); }
for (const l of [...d.levels, ...later]) deep(l.no, l, [taught(999, l.word), d.common]);
process.stdout.write(JSON.stringify(out));
