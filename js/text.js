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

// ---- 拆成一塊一塊：每塊有外語、念法、中文 ----
// 小字（は、を、a、the）併到旁邊那塊，不另外佔一格。own：上課教過的字典，dict：其他字的中文
const STICK = new Set('は が を に で と も の へ や'.split(' ')), TAIL = new Set('です か ね よ よね な んです ます でしょうか ですが'.split(' ')), ART = new Set(['a', 'an', 'the']);
const enKey = s => clean(s).toLowerCase().replace(/’/g, "'").replace(/^[^a-z0-9]+|[^a-z0-9']+$/g, '');
const kanaLen = w => [...w.replace(RUBY, '$2')].filter(c => /[ぁ-んァ-ヶー]/.test(c) && !/[ゃゅょャュョぁぃぅぇぉァィゥェォ]/.test(c)).length;
const sylls = w => Math.max(1, (w.toLowerCase().replace(/e\b/, '').match(/[aeiouy]+/g) || []).length);
const gap = w => /[、。，．,.？！?!]$/.test(w) ? 1.6 : 0;
export function chips(lang, x, own = {}, dict = {}) {
  const ws = x.t.replace(/[<>]/g, '').split(/\s+/).filter(Boolean), out = [];
  if (lang === 'ja') {
    const rs = (x.r || '').split(' ');
    for (const w of ws) {
      const k = clean(w), last = out[out.length - 1];
      if (!k) { if (last) last.h += esc(w); continue; }
      const r = rs.shift() || '';
      if (last && (STICK.has(k) || (TAIL.has(k) && !own[k]))) {
        last.h += rubyHtml(w); last.r += ' ' + r; last.w += kanaLen(w); last.g = gap(w); last.keys.push(k);
        if (k === 'の' && last.zh && !/的$/.test(last.zh)) last.zh += '的';
        continue;
      }
      out.push({ keys: [k], h: rubyHtml(w), r, zh: own[k] ?? dict[k] ?? '', w: kanaLen(w) || 1, g: gap(w) });
    }
    return out.map(c => ({ ...c, k: c.keys[0] }));
  }
  const ks = ws.map(enKey);
  let art = null;
  for (let i = 0; i < ws.length;) {
    let n = Math.min(7, ws.length - i);
    for (; n > 1; n--) { const k = ks.slice(i, i + n).join(' '); if ((own[k] ?? dict[k]) !== undefined && !ws.slice(i, i + n - 1).some(w => gap(w))) break; }
    const part = ws.slice(i, i + n), k = ks.slice(i, i + n).join(' ');
    i += n;
    if (n === 1 && ART.has(k) && i < ws.length) { art = part[0]; continue; }
    const t = (art ? art + ' ' : '') + part.join(' ');
    out.push({ keys: art ? [enKey(art), k] : [k], k, h: esc(t), r: '', zh: own[k] ?? dict[k] ?? '', w: part.reduce((a, w) => a + sylls(w), art ? .6 : 0), g: gap(part[part.length - 1]) });
    art = null;
  }
  return out;
}
// mask：'all' 全部蓋起來（只留中文，看得出順序）、函式 → 回傳 true 的那塊才蓋。one：只有一塊時不另外寫那塊的中文（整句的中文已經寫了）
export const chipHtml = (c, off, zh = true) => `<span class="cp${off ? ' off' : ''}" data-w="${c.w}" data-g="${c.g}" data-k="${esc(c.k)}">${off ? '<b class="fo">？</b>' : `<b class="fo">${c.h}</b>${c.r ? `<i class="ro">${esc(c.r.replace(/[,.?!]/g, ''))}</i>` : ''}`}${zh && c.zh ? `<em>${esc(c.zh)}</em>` : ''}</span>`;
export function chipsHtml(cs, { mask = null, big = false, one = false } = {}) {
  return `<div class="cps${big ? ' big' : ''}">${cs.map((c, i) => chipHtml(c, mask === 'all' || (typeof mask === 'function' && mask(c, i)), !(one && cs.length === 1))).join('')}</div>`;
}
// 一塊日文一拍一拍寫：su mi ma se n
export const beatsHtml = m => `<p class="bt">${m.map(([r, w]) => `<i data-w="${w}">${esc(r)}</i>`).join('')}</p>`;
