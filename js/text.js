// 把課程裡的句子畫出來：日文有假名、羅馬拼音，每個詞都能點開看中文。
export const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
// 一段中文：標點黏著前一個字，不會自己掉到下一行，要換行就在標點後面換（iPhone 要 <wbr> 才知道這裡可以換，不然會把一個詞拆兩半）
// --n 是最長一截有幾個字，太長的字縮小一點剛好一行
export const zh = s => esc(s).replace(/([^<>&;，。？！、：；」』）…])([，。？！、：；」』）…]+)/g, '<span class="nb">$1$2</span><wbr>');
const longest = s => Math.max(1, ...(String(s ?? '').match(/[^，。？！、：；]+[，。？！、：；」』）]*/g) || []).map(x => [...x].reduce((n, c) => n + (/[ -~]/.test(c) ? .56 : 1), 0)));
export const para = (cls, s) => `<p${cls ? ` class="${cls}"` : ''} style="--n:${Math.ceil(longest(s) * 10) / 10}">${zh(s)}</p>`;
const RUBY = /([一-鿿々〆ヶ〇0-9０-９A-Za-zＡ-Ｚａ-ｚ\-]+)\[([ぁ-んァ-ヶー]+)\]/g;
export const rubyHtml = w => w.split(/((?:[一-鿿々〆ヶ〇0-9０-９A-Za-zＡ-Ｚａ-ｚ\-]+)\[(?:[ぁ-んァ-ヶー]+)\])/).map(p => { const m = /^(.+)\[(.+)\]$/.exec(p); return m ? `<ruby>${esc(m[1])}<rt>${esc(m[2])}</rt></ruby>` : esc(p); }).join('');

// 日文沒有空格，換行會斷在一個字中間：小字黏著前一個詞、一起查的那幾個詞綁在一起，換行只在中間換（讀故事用，opts.nb）
const NB = new Set('は が を に の で と も へ や か ね よ な し から まで より など だけ しか ずつ ぶり くらい ぐらい ばっかり ので のに けど でも なら には では とは にも とも です でした でしょ でしょう でしょうか だ だった だったんだ だろ だろう じゃ ん ます らしい ように'.split(' '));
// opts.miss：哪幾塊手機沒聽到；opts.key：要聽出來的詞；opts.cover：把換字的格子蓋起來；opts.g：故事的每個字點下去是哪一塊（打包時就查好了）
export function words(lang, t, opts = {}) {
  let slot = false, z = 0;
  const parts = t.split(/\s+/).filter(Boolean).map((w, i) => {
    if (w.includes('<')) slot = true;
    const c = ['w']; if (slot) c.push('sl'); if (opts.miss?.[i]) c.push('miss');
    const raw = w.replace(/[<>]/g, '');
    if (w.includes('>')) slot = false;
    if (!/[\p{L}\p{N}]/u.test(raw)) return { raw, html: `<span>${esc(raw)}</span>` };      // 只有「…」這種標點，不用點
    const g = opts.g?.[z++];
    return { raw, g, html: `<span class="${c.join(' ')}" data-w="${esc(raw)}"${g === undefined ? '' : ` data-z="${g}"`}>${lang === 'ja' ? rubyHtml(raw) : esc(raw)}</span>` };
  });
  if (opts.key) {
    const strip = s => s.replace(/[、。？！.,?!]/g, '');
    const ks = opts.key.replace(/[<>]/g, '').split(/\s+/).map(strip), n = ks.length;
    for (let i = 0; i + n <= parts.length; i++) if (ks.every((k, j) => strip(parts[i + j].raw).toLowerCase() === k.toLowerCase())) { for (let j = 0; j < n; j++) parts[i + j].html = parts[i + j].html.replace('class="w', 'class="w key'); break; }
  }
  if (opts.nb && lang === 'ja') {
    const out = [];
    parts.forEach((p, i) => {
      const q = parts[i - 1], on = q && !/[、。？！…」』]$/.test(q.raw) && (NB.has(clean(p.raw)) || (p.g !== undefined && p.g === q.g) || (/[てで]$/.test(q.raw) && /^[ぁ-ん]+$/.test(clean(p.raw))));      // 降りて きました
      if (on || (q && p.g === undefined && !/^[「『]/.test(p.raw))) out[out.length - 1] += p.html; else out.push(p.html);
    });
    return out.map(h => `<span class="ph">${h}</span>`).join('');
  }
  return parts.map(p => p.html).join(lang === 'ja' ? '' : ' ');
}
export const czAt = x => x.cz ? ` data-cz="${esc(JSON.stringify(x.cz))}"` : '';
// 一句話的完整顯示
export function line(lang, x, opts = {}) {
  return `<div class="ln${opts.big ? ' big' : ''}" data-lang="${lang}"${x.no ? ` data-no="${x.no}"` : ''}${czAt(x)}><p class="fo" lang="${lang}">${words(lang, x.t, { g: x.g, ...opts })}</p>${lang === 'ja' && x.r ? `<p class="ro">${esc(x.r)}</p>` : ''}${opts.zh === false ? '' : `<p class="zh">${esc(x.zh)}</p>`}</div>`;
}
export const bare = (lang, t) => lang === 'ja' ? t.replace(RUBY, '$1').replace(/[<>\s]/g, '') : t.replace(/[<>]/g, '');

// 日文「見て います」：接在「て」後面的 います 不是「在、有」，是正在做、一直是這個樣子。ください 也不是「給我」，是「請」
const TE = { います: '（正在…、…著）', いる: '（正在…、…著）', いるんです: '（正在…、…著）', いて: '（正在…、…著）', いました: '（那時候在…、…著）', いた: '（那時候在…、…著）', いません: '（沒在…、還沒…）', いない: '（沒在…、還沒…）', いないんです: '（沒在…、還沒…）', いませんでした: '（那時候沒在…）', あります: '（已經…好了、…著）', ある: '（已經…好了、…著）', ください: '請…' };
const te = (z, k, was = '') => {
  const on = /[てで]$/.test(was) && was !== 'で', two = /^([^（].*?)[，、]?(（〜て[^）]*）)$/.exec(z || '');      // 兩種意思都寫了的（在，（〜ている＝正在…））：看前面是不是「て」，只留這一句用的那個
  if (two && /^い|^あ/.test(k)) return on ? two[2] : two[1];
  return on && TE[k] && /^(在|有|不在|沒有|請給我|請、請給我)/.test(z || '') ? TE[k] : z;
};

// 點一個詞 → 中文。英文先找包含這個字的片語（to go＝外帶）。
// 前一個詞；中間有標點就不算接在一起。「しない で」連著看
const before = (ws, i) => { const w = ws[i - 1]; return !w || /[、。，！？!?…」]$/.test(w) ? '' : (clean(w) === 'で' && /ない$/.test(ws[i - 2] || '') ? 'ない' : '') + clean(w).replace(RUBY, '$1'); };
const clean = w => w.replace(/[<>]/g, '').replace(/[、。，．！？!?…「」『』・:：;；"“”]/g, '');
export function gloss(lang, el, dict) {
  const w = clean(el.dataset.w);
  const sibs = [...el.parentElement.querySelectorAll('.w')], at = sibs.indexOf(el);
  if (lang === 'ja') return { w: w.replace(RUBY, '$1'), k: w.replace(RUBY, '$2'), zh: te(dict[w] ?? dict[w.replace(/[-’']/g, '')], w, before(sibs.map(s => s.dataset.w), at)) };
  const norm = s => clean(s).toLowerCase().replace(/’/g, "'").replace(/^[^a-z0-9]+|[^a-z0-9']+$/g, '').replace(/\.$/, '').replace(/s'$/, 's');
  const ws = sibs.map(s => norm(s.dataset.w));
  for (let n = 5; n > 1; n--) for (let i = Math.max(0, at - n + 1); i <= at && i + n <= ws.length; i++) { const k = ws.slice(i, i + n).join(' '); if (dict[k]) return { w: k, zh: dict[k], p: ws[i - 1], n: ws[i + n] }; }
  return { w: ws[at], zh: dict[ws[at]], p: ws[at - 1], n: ws[at + 1] };
}

// 英文一個字的音標。同一個字換個地方念法不同的，表裡另外有一格：'live music'＝後面接 music 的 live、'so+close'＝前面是 so 的 close
export const kkAt = (K, w, prev, next) => K[`${w} ${next}`] || K[`${prev}+${w}`] || K[w];

// ---- 拆成一塊一塊：每塊有外語、念法、中文 ----
// 小字（は、を、a、the）併到旁邊那塊，不另外佔一格。own：上課教過的字典，dict：其他字的中文
const STICK = new Set('は が を に で と も の へ や から まで さん 様[さま]'.split(' ')), TAIL = new Set('です か ね よ よね な んです ます でしょうか ですが'.split(' ')), ART = new Set(['a', 'an', 'the']);
// 小字併進來以後，中文跟著變：台湾から＝從台灣、私も＝我也、いいですか＝好？
const ask = z => /[？嗎呢]$/.test(z) ? z : z + '？', isnt = (z, was) => /吧$/.test(z) || !/です$/.test(was) ? z : z + '，對吧';
// 短劇的小字在那一句是什麼意思已經標好了，照那個意思接：の 是「的」才加「的」，只是語氣就不加
const put = (z, s) => z.endsWith(s) ? z : z.replace(/(（[^）]*）)?$/, s + '$1');      // 我（男生隨便講）→ 我的（男生隨便講）
const JOIN = (z, k, m) => k === 'の' ? /^的/.test(m) ? put(z, '的') : z : k === 'から' ? /^因為/.test(m) ? '因為' + z : m === '從……' ? '從' + z : z : k === 'も' ? /^(竟|居)然有/.test(m) ? '竟然有' + z : m === '也' ? put(z, '也') : z : k === 'と' ? /^和/.test(m) ? put(z, '和') : z : ADD[k](z, '');
// 格子裡只放得下短的：是、好、（接電話）喂 → 是、好；不好意思（叫人、借過）→ 不好意思。長的說明，點那個字才看得到
const brief = z => { if (z[0] === '（') return z; const s = z.replace(/、（[^）]*）[^、]*$/, ''); return s.length > 9 ? s.replace(/(.)（[^）]+）$/, '$1') : s; };
const ADD = { まで: z => '到' + z, か: ask, でしょうか: ask, ね: isnt, よね: isnt };
// 沒有一句一句標的課：看前面那個詞是東西、地方、時間（n），還是動詞、だ、ない（v）、形容詞（a）、て（t）。結尾的假名就分得出來，會認錯的寫在 NOUN。例子在 test/join.mjs
const NOUN = /(近く|多く|遠く|早く|遅く|向こう|[くぐ]らい|[一二三四五六七八九]つ|いくつ|違い|匂い|手伝い|向かい|扱い|思い|払い|祝い|使い|見舞い|願い|占い|沿い|付き添い|付き合い|誘い|酔い|いつ|ほう|あなた|きれい|おととい|^ただ|ふつう|きのう|ありがとう|おはよう|あさって|焼きたて)$/;
const kind = k => { const s = k.replace(RUBY, '$1'); return NOUN.test(s) || !/[ぁ-ん]$/.test(s) ? 'n' : /[てで]$/.test(s) ? 't' : /い$/.test(s) ? /(た|[^く]な|たくな)い$|^ない$/.test(s) ? 'v' : 'a' : /([うくぐすつぬぶむるただ]|ません)$/.test(s) ? 'v' : 'n'; };
const SAID = /^(思|言|伝|呼|考|頼|答|書|感|申|分かっ|聞(?!こ)|いう|いい[またん]|いっ[てた]|いえ[なばる]|な[るっり]|する|し[てたま]|され|させ)/;      // と 後面接這些：前面是說的、想的內容
const SOME = { 何か: '什麼、某個', 誰か: '某個人', どこか: '某個地方', どちらか: '其中一個', どっちか: '其中一個', いつか: '有一天', どうか: '（是不是、有沒有）', どっちも: '兩個都', どちらも: '兩個都', どれも: '每個都' };
const ALONE = { で: '那、然後', は: '（結巴，話還沒講出來）' };      // 自己一格、後面停一下的小字：で、何 食べる？
const plus = (z, s) => /^（[^）]*）$/.test(z) || z.endsWith(s) ? z : /＝[^）]*）$/.test(z) ? put(z, s) : z + s;      // 媽媽（母の日＝母親節）→ 媽媽的（母の日＝母親節）
const HOW = /^[一二三四五六七八九十百何0-9０-９]+(回|枚|個|本|人|つ|時間|週間|年|か月|ヶ月|日間|分間)$/;      // 多少：二回まで＝最多兩次、三年も＝三年這麼久
// c：前面那一塊，k：小字（raw 連標點），next：下一個詞，x：整句
const bit = (c, k, raw, next, x) => {
  const z = c.zh, a = c.keys[0].replace(RUBY, '$1'), one = c.keys.length === 1, was = c.keys[c.keys.length - 1], t = kind(a), end = !next || /[。？！?!…]/.test(raw), n = next.replace(RUBY, '$1');
  if (!z) return z;
  if (one && !end && SOME[a + k]) return SOME[a + k];
  if (k === 'か' || k === 'でしょうか') return one && k === 'か' && !end && /^どう/.test(n) ? z : one && t === 'n' && !end && kind(n) === 'n' && !/^(ど|な$)/.test(n) ? plus(z, '或') : ask(z);
  if (k === 'ね' || k === 'よね') return /對|是吧|是嗎/.test(x.zh || '') ? isnt(z, c.keys.join('')) : z;
  if (k === 'に') return was === 'まで' && c.keys.length === 2 ? HOW.test(a) ? z : plus(z.replace(/^到/, ''), '以前') : z;      // 明日までに＝明天以前
  if (k === 'から') return one ? t === 'n' ? '從' + z : t === 't' ? plus(z, '之後') : '因為' + z : /(です|でした|ます)$/.test(was) ? '因為' + z : z;
  if (!one) return z;
  if (k === 'まで') return (HOW.test(a) ? '最多' : '到') + z;
  if (k === 'も') return /^何[^か]/.test(a) ? z.replace(/^幾/, '好幾') : HOW.test(a) && !/人$/.test(a) && !(a[0] === '一' && /ない|ません/.test(x.t)) ? z + (/[年間月日分]$/.test(a) ? '這麼久' : '這麼多') : plus(z, '也');
  if (k === 'の') return t === 'v' || (t === 'a' && end) ? /[？?]/.test(raw) ? ask(z) : z : plus(z, '的');
  if (k === 'と') {
    if (SAID.test(n)) return z;
    if (t !== 'n') return t === 't' ? z : plus(z, '的話');      // 押すと痛い＝按的話會痛
    const h = z.split(/[、，（]/)[0], w = (x.zh || '').replace(/[與跟]/g, '和');
    return w.includes('和' + h) || (!w.includes(h + '和') && (kind(n) !== 'n' || /^(同じ|一緒|別|違|似|[二三]人)/.test(n))) ? '和' + z : plus(z, '和');      // 友達と 行く＝和朋友、お茶と コーヒー＝茶和
  }
  return z;
};
// 這一格的中文可不可以拿來講（「你的」這裡沒聽清楚）：括號裡寫的是它在做什麼，不是意思，就不拿來講
export const quo = c => /^（/.test(c.zh || '') ? '' : c.zh || '';
const enKey = s => clean(s).toLowerCase().replace(/’/g, "'").replace(/^[^a-z0-9]+|[^a-z0-9']+$/g, '');
const kanaLen = w => [...w.replace(RUBY, '$2')].filter(c => /[ぁ-んァ-ヶー]/.test(c) && !/[ゃゅょャュョぁぃぅぇぉァィゥェォ]/.test(c)).length;
const sylls = w => Math.max(1, (w.toLowerCase().replace(/e\b/, '').match(/[aeiouy]+/g) || []).length);
const gap = w => /[、。，．,.？！?!]$/.test(w) ? 1.6 : 0;
export const beat = (lang, w) => [lang === 'ja' ? kanaLen(w) || 1 : sylls(w), /[、。，．,.？！?!…—:;][」』”’"]*$/.test(w) ? 1.6 : 0];      // 一個字念幾拍、後面停多久
// 一格的名字，存「這一句的這一格是什麼意思」用的：日文拿掉假名注音，同一句裡第二次出現的加 #2
export const tileKeys = cs => { const n = {}; return cs.map(c => { const k = c.j.replace(RUBY, '$1'); return (n[k] = (n[k] || 0) + 1) > 1 ? `${k}#${n[k]}` : k; }); };
// x.cz：字典給的中文在這一句不對的，那幾格換成什麼（tools/gloss.py 一句一句問過的）
const fit = (cs, m) => { if (m) tileKeys(cs).forEach((k, i) => { if (m[k] !== undefined) { cs[i].zh = m[k]; cs[i].cz = true; } }); return cs; };
// x.gl：短劇的句子，哪幾個詞是一塊、那一塊在這一句是什麼意思，打包的時候就一句一句標好了，直接照那個拆
export function chips(lang, x, own = {}, dict = {}) {
  const ws = x.t.replace(/[<>]/g, '').split(/\s+/).filter(Boolean), out = [];      // n：這一格是句子裡的幾個詞
  let z = 0;
  const at = x.gl && ws.map(w => (/[\p{L}\p{N}]/u.test(w) ? x.gl[x.g[z++]].map((v, i) => (i === 2 ? brief(v) : v)) : null));      // at：[外語, 念法, 中文, 幾個詞]
  if (lang === 'ja') {
    const bare_ = k => k.replace(/[-’']/g, ''), look = k => own[k] ?? own[bare_(k)] ?? dict[k] ?? dict[bare_(k)] ?? '';      // 字典裡的 Wi-Fi 沒有那一槓
    const rs = (x.r || '').split(' '), ks = ws.map(clean);
    for (let i = 0; i < ws.length;) {
      const last = out[out.length - 1];
      if (!ks[i]) { if (last) { last.h += esc(ws[i]); last.n++; } i++; continue; }
      let n = Math.min(at ? at[i][3] : 5, ws.length - i);      // 教過的一整塊（もう 一度、予約 して います）先比長的
      for (; n > 1 && !at; n--) if (own[ks.slice(i, i + n).join('')] !== undefined && !ws.slice(i, i + n - 1).some(gap) && ks.slice(i, i + n).every(Boolean)) break;
      const m = at?.[i][2], was = before(ws, i), part = ws.slice(i, i + n), k = ks.slice(i, i + n).join(''), r = part.map(() => rs.shift() || '').join(' '), h = part.map(rubyHtml).join(''), w = part.reduce((a, y) => a + kanaLen(y), 0), g = gap(part[n - 1]);
      i += n;
      if (n === 1 && last && !last.g && (STICK.has(k) || TAIL.has(k))) {
        if (!at) last.zh = bit(last, k, part[0], ks.slice(i).find(y => y && !STICK.has(y)) || '', x);
        last.h += h; last.r += ' ' + r; last.w += w; last.g = g; last.n++; last.keys.push(k);
        if (at && (ADD[k] || /^(の|から|も|と)$/.test(k)) && last.zh && (last.keys.length === 2 || TAIL.has(k))) last.zh = JOIN(last.zh, k, m);
        continue;
      }
      out.push({ keys: [k], h, r, zh: m ?? ((g && ALONE[k]) || te(look(k), k, was)), w: w || 1, g, n });
    }
    return fit(out.map(c => { const j = c.keys.join(''); return { ...c, k: c.keys[0], j, zh: at || c.keys.length === 1 ? c.zh : own[j] ?? c.zh }; }), x.cz);
  }
  const ks = ws.map(enKey);
  let art = null;
  for (let i = 0; i < ws.length;) {
    let n = Math.min(at ? at[i]?.[3] || 1 : 7, ws.length - i);
    for (; n > 1 && !at; n--) { const k = ks.slice(i, i + n).join(' '); if ((own[k] ?? dict[k]) !== undefined && !ws.slice(i, i + n - 1).some(w => gap(w))) break; }
    const m = at?.[i]?.[2], part = ws.slice(i, i + n), k = ks.slice(i, i + n).join(' ');
    i += n;
    if (n === 1 && ART.has(k) && i < ws.length) { art = part[0]; continue; }
    const t = (art ? art + ' ' : '') + part.join(' ');
    out.push({ n: art ? n + 1 : n, keys: art ? [enKey(art), k] : [k], k, j: (art ? enKey(art) + ' ' : '') + k, h: each(t), r: '', zh: m ?? own[k] ?? dict[k] ?? '', w: part.reduce((a, w) => a + sylls(w), art ? .6 : 0), g: gap(part[part.length - 1]) });
    art = null;
  }
  return fit(out, x.cz);
}
// 點一個字，這個字在這一句的那一格換過中文：用那一句的。後面幾格寫「跟前面一起」的，整組一起講：Is there → 有…嗎。was：這一格平常的意思
export const WITH = '（跟前面一起）';
export function fitAt(lang, el, cz, own, dict) {
  const ws = [...el.closest('.fo').querySelectorAll('.w')], x = { t: ws.map(e => e.dataset.w.replace(/[<>]/g, '')).join(' '), zh: '' };
  const cs = chips(lang, { ...x, cz }, own, dict), at = ws.indexOf(el), i = cs.findIndex((c, j) => at < cs.slice(0, j + 1).reduce((n, y) => n + y.n, 0));
  if (i < 0) return {};
  let a = i, b = i;
  while (a > 0 && cs[a].zh === WITH) a--;
  if (a < i && !cs[a].cz && lang !== 'ja') a = i;                        // pick you up 的 up：前面那格是 you，不是一組的（日文一定是接著的）
  if (cs[a].zh !== WITH) while (cs[b + 1]?.zh === WITH) b++;
  if (!cs.slice(a, b + 1).some(c => c.cz)) return {};
  const n = cs.slice(0, a).reduce((s, c) => s + c.n, 0), els = ws.slice(n, n + cs.slice(a, b + 1).reduce((s, c) => s + c.n, 0)), raw = els.map(e => clean(e.dataset.w)), t = raw.join(lang === 'ja' ? '' : ' ');
  const was = a === b ? chips(lang, x, own, dict)[a] : null;
  return { w: t.replace(RUBY, '$1'), k: t.replace(RUBY, '$2'), zh: cs[a].zh, was: was && quo(was) !== cs[a].zh ? quo(was) : '', els, p: clean(ws[n - 1]?.dataset.w || ''), n: clean(ws[n + els.length]?.dataset.w || '') };
}
// 羅馬拼音照音節分開：onegaishimasu → o ne ga i shi ma su，詞和詞中間隔大一點
const V = 'aiueoāīūēō', SYL = new RegExp(`[^${V}']*[${V}]|[^${V}']+'?`, 'g');
export const syl = w => (w.match(SYL) || [w]).reduce((o, s) => {
  if (/^n('|[^yaiueoāīūēō']|$)/.test(s) && (s.length > 1 || o.length)) { o.push('n'); s = s.slice(s[1] === "'" ? 2 : 1); }      // ん
  if (/^([^n])\1|^tch/.test(s) && o.length) { o[o.length - 1] += s[0]; s = s.slice(1); }                                      // っ：mat te
  if (s) o.push(s);
  return o;
}, []);
export const roma = r => r.replace(/[,.?!]/g, '').split(' ').filter(Boolean).map(w => `<span>${syl(w).map(x => `<u>${esc(x)}</u>`).join(' ')}</span>`).join(' ');
const each = t => t.split(/\s+/).filter(Boolean).map(w => `<u>${esc(w)}</u>`).join(' ');      // 英文一個單字一格
// mask：'all' 全部蓋起來（只留中文，看得出順序）、函式 → 回傳 true 的那塊才蓋。one：只有一塊時不另外寫那塊的中文（整句的中文已經寫了）
export const chipHtml = (c, off, zh = true) => `<span class="cp${off ? ' off' : ''}" data-w="${c.w}" data-g="${c.g}" data-k="${esc(c.j)}" data-b="${esc(c.k)}">${off ? '<b class="fo">？</b>' : `<b class="fo">${c.h}</b>${c.r ? `<i class="ro">${roma(c.r)}</i>` : ''}`}${zh && c.zh ? `<em>${esc(c.zh)}</em>` : ''}</span>`;
export function chipsHtml(cs, { mask = null, big = false, one = false } = {}) {
  return `<div class="cps${big ? ' big' : ''}">${cs.map((c, i) => chipHtml(c, mask === 'all' || (typeof mask === 'function' && mask(c, i)), !(one && cs.length === 1))).join('')}</div>`;
}
// 教一塊的大字：只在詞和詞中間換行，小字黏在前一個詞後面，字多就自動縮小。下面一拍一拍寫念法：su mi ma se n
export function bigHtml(lang, s) {
  if (lang !== 'ja') return `<p class="one" lang="${lang}">${each(s.t.replace(/[<>]/g, ''))}</p>`;
  const ws = s.t.split(/\s+/).filter(Boolean), g = [];
  ws.forEach((w, i) => { const k = clean(w); if (i && (STICK.has(k) || TAIL.has(k))) g[g.length - 1].push(i); else g.push([i]); });
  const n = Math.max(7, ...g.map(a => a.reduce((x, i) => x + [...bare('ja', ws[i])].length, 0)));
  return `<p class="one" lang="ja" style="--n:${n}">${g.map(a => `<span>${a.map(i => rubyHtml(ws[i])).join('')}</span>`).join(' ')}</p>
    <p class="bt">${g.map(a => `<span>${a.flatMap(i => s.m[i]).map(([r, w]) => `<i data-w="${w}">${esc(r)}</i>`).join('')}</span>`).join('')}</p>`;
}
