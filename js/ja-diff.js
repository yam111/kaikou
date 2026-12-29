// 只用來對照原文，不改判分。先跳過前後相同的完整詞，再縮小到詞內有差的地方。
import { slots, plain, normJa, kanaOf, kanas } from './match.js';

// 保留辨識原文的位置。半形濁音、數字等正規化後長度會變，一律整組標示。
function source(s) {
  let text = '';
  const at = new Map([[0, 0]]), end = new Map([[0, 0]]);
  for (const m of s.matchAll(/[0-9０-９]+(?:[,:，：][0-9０-９]+)*|.[\u3099\u309a\uff9e\uff9f]?/gsu)) {
    const part = normJa(m[0]);
    if (!part) continue;
    at.set(text.length, m.index);
    text += part;
    end.set(text.length, m.index + m[0].length);
  }
  at.set(text.length, end.get(text.length));
  return { text, at, end };
}

export function jaDiff(t, raw) {
  if (!t || !raw || raw.length > 256 || t.length > 512) return null;
  const src = source(raw), s = src.text, groups = slots('ja', t);
  if (!s || !groups.length || groups.some(g => g[0] === '*')) return null;
  const normal = normJa(raw);
  if (normal === normJa(plain('ja', t)) || kanas(normal).includes(normJa(kanaOf(t)))) return null;
  const forms = groups.map(g => g.map(normJa).filter(Boolean).sort((a, b) => b.length - a.length));
  let i = 0, j = groups.length, a = 0, b = s.length;
  while (i < j) {
    const word = forms[i].find(w => s.startsWith(w, a) && src.end.has(a + w.length));
    if (!word) break;
    i++; a += word.length;
  }
  while (j > i) {
    const word = forms[j - 1].find(w => b - w.length >= a && s.endsWith(w, b) && src.at.has(b - w.length));
    if (!word) break;
    j--; b -= word.length;
  }
  if (a === b && i === j) return null;
  const word = groups.slice(i, j).map(g => g[0]).join(''), target = source(word);
  let l = 0, r = target.text.length;
  if (j === i + 1) {
    while (a < b && l < r && s[a] === target.text[l] && src.end.has(a + 1) && target.end.has(l + 1)) { a++; l++; }
    while (a < b && l < r && s[b - 1] === target.text[r - 1] && src.at.has(b - 1) && target.at.has(r - 1)) { b--; r--; }
  }
  if (a === b && l === r) return null;
  const start = src.at.get(a), end = a === b ? start : src.end.get(b);
  const want = word.slice(target.at.get(l), target.end.get(r));
  const where = !a && b === s.length ? '這段' : !a ? '開頭' : b === s.length ? '句尾' : '中間';
  const what = a === b ? '有一段沒聽到' : !want ? '多聽到一段' : '跟示範不同';
  return { start, end, where, what, want, word, index: i, single: j === i + 1 };
}
