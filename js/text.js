// 把課程裡的句子畫出來：日文有假名、羅馬拼音，每個詞都能點開看中文。
export const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const RUBY = /([一-鿿々〆ヶ〇0-9０-９A-Za-zＡ-Ｚａ-ｚ\-]+)\[([ぁ-んァ-ヶー]+)\]/g;
export const rubyHtml = w => w.split(/((?:[一-鿿々〆ヶ〇0-9０-９A-Za-zＡ-Ｚａ-ｚ\-]+)\[(?:[ぁ-んァ-ヶー]+)\])/).map(p => { const m = /^(.+)\[(.+)\]$/.exec(p); return m ? `<ruby>${esc(m[1])}<rt>${esc(m[2])}</rt></ruby>` : esc(p); }).join('');

// opts.miss：哪幾塊手機沒聽到；opts.key：要聽出來的詞；opts.cover：把換字的格子蓋起來
export function words(lang, t, opts = {}) {
  let slot = false;
  const parts = t.split(/\s+/).filter(Boolean).map((w, i) => {
    if (w.includes('<')) slot = true;
    const c = ['w']; if (slot) c.push('sl'); if (opts.miss?.[i]) c.push('miss');
    const raw = w.replace(/[<>]/g, '');
    if (w.includes('>')) slot = false;
    if (!/[\p{L}\p{N}]/u.test(raw)) return { raw, html: `<span>${esc(raw)}</span>` };      // 只有「…」這種標點，不用點
    return { raw, html: `<span class="${c.join(' ')}" data-w="${esc(raw)}">${lang === 'ja' ? rubyHtml(raw) : esc(raw)}</span>` };
  });
  if (opts.key) {
    const strip = s => s.replace(/[、。？！.,?!]/g, '');
    const ks = opts.key.replace(/[<>]/g, '').split(/\s+/).map(strip), n = ks.length;
    for (let i = 0; i + n <= parts.length; i++) if (ks.every((k, j) => strip(parts[i + j].raw).toLowerCase() === k.toLowerCase())) { for (let j = 0; j < n; j++) parts[i + j].html = parts[i + j].html.replace('class="w', 'class="w key'); break; }
  }
  return parts.map(p => p.html).join(lang === 'ja' ? '' : ' ');
}
// 一句話的完整顯示
export function line(lang, x, opts = {}) {
  return `<div class="ln${opts.big ? ' big' : ''}" data-lang="${lang}"${x.no ? ` data-no="${x.no}"` : ''}><p class="fo" lang="${lang}">${words(lang, x.t, opts)}</p>${lang === 'ja' && x.r ? `<p class="ro">${esc(x.r)}</p>` : ''}${opts.zh === false ? '' : `<p class="zh">${esc(x.zh)}</p>`}</div>`;
}
export const bare = (lang, t) => lang === 'ja' ? t.replace(RUBY, '$1').replace(/[<>\s]/g, '') : t.replace(/[<>]/g, '');

// 點一個詞 → 中文。英文先找包含這個字的片語（to go＝外帶）。
const clean = w => w.replace(/[<>]/g, '').replace(/[、。，．！？!?…「」『』・:：;；"“”]/g, '');
export function gloss(lang, el, dict) {
  const w = clean(el.dataset.w);
  if (lang === 'ja') return { w: w.replace(RUBY, '$1'), k: w.replace(RUBY, '$2'), zh: dict[w] ?? dict[w.replace(/[-’']/g, '')] };
  const sibs = [...el.parentElement.querySelectorAll('.w')], at = sibs.indexOf(el), norm = s => clean(s).toLowerCase().replace(/’/g, "'").replace(/^[^a-z0-9]+|[^a-z0-9']+$/g, '').replace(/\.$/, '').replace(/s'$/, 's');
  const ws = sibs.map(s => norm(s.dataset.w));
  for (let n = 5; n > 1; n--) for (let i = Math.max(0, at - n + 1); i <= at && i + n <= ws.length; i++) { const k = ws.slice(i, i + n).join(' '); if (dict[k]) return { w: k, zh: dict[k] }; }
  return { w: ws[at], zh: dict[ws[at]] };
}
