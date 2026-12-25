// 比對他講的話。App 和 tools/match_lint.mjs（課程檢查）共用這一支。
// 日文：手機聽到的字先整理（全形、數字、標點），再用詞典轉成假名，漢字和假名兩種都拿來比。
// 英文：縮寫展開、數字轉單字、同音字併在一起，用單字比。

const PUNC_JA = /[\s、。，．,.!?！？…・「」『』（）()〜～:：;；"“”'’\-—]/g;
const NUM = '〇一二三四五六七八九';

function kanjiNum(n) {
  n = +n;
  if (!Number.isFinite(n)) return '';
  if (n === 0) return 'ゼロ';
  let out = '';
  for (const [u, k] of [[100000000, '億'], [10000, '万']]) {
    if (n >= u) { out += kanjiNum(Math.floor(n / u)) + k; n %= u; }
  }
  for (const [u, k] of [[1000, '千'], [100, '百'], [10, '十']]) {
    const d = Math.floor(n / u);
    if (d) { out += (d > 1 ? NUM[d] : '') + k; n %= u; }
  }
  return out + (n ? NUM[n] : '');
}

const hira = s => s.replace(/[ァ-ヶ]/g, c => String.fromCharCode(c.charCodeAt(0) - 0x60));

export function normJa(s) {
  s = s.normalize('NFKC').replace(/(\d+):(\d+)/g, '$1時$2分').replace(/(\d),(\d)/g, '$1$2').replace(/時0+分/g, '時').replace(/時30分/g, '時半');
  return hira(s.replace(/\d+/g, kanjiNum).replace(PUNC_JA, '')).toLowerCase();
}

let LEX = new Map(), LEXMAX = 1;
export function setLexicon(obj) {
  LEX = new Map(Object.entries(obj).map(([k, v]) => [k.toLowerCase(), v.split('|')]));
  LEXMAX = 1;
  seen = new Map();
  for (const k of LEX.keys()) if (k.length > LEXMAX) LEXMAX = k.length;
}

// 漢字換成假名：從長的詞開始換，換不到的字留著。同一個漢字有兩種念法（方＝かた／ほう）就每種都給。
let seen = new Map();
export function kanas(s) {
  if (seen.has(s)) return seen.get(s);
  let outs = [''];
  for (let i = 0; i < s.length;) {
    let opts = null, n = 0;
    if (/[一-鿿々〆〇ヶ]/.test(s[i]) || LEX.has(s[i])) for (n = Math.min(LEXMAX, s.length - i); n > 0; n--) if ((opts = LEX.get(s.substr(i, n)))) break;
    if (!opts) { opts = [s[i]]; n = 1; }
    outs = outs.length * opts.length <= 24 ? outs.flatMap(o => opts.map(x => o + x)) : outs.map(o => o + opts[0]);
    i += n;
  }
  if (seen.size > 200) seen = new Map();
  seen.set(s, outs);
  return outs;
}

const CONTR = {
  "i'm": 'i am', "you're": 'you are', "we're": 'we are', "they're": 'they are', "he's": 'he is', "she's": 'she is', "it's": 'it is', "that's": 'that is',
  "what's": 'what is', "where's": 'where is', "how's": 'how is', "who's": 'who is', "when's": 'when is', "there's": 'there is', "here's": 'here is', "let's": 'let us',
  "i'd": 'i would', "you'd": 'you would', "we'd": 'we would', "i'll": 'i will', "you'll": 'you will', "we'll": 'we will', "it'll": 'it will', "i've": 'i have', "we've": 'we have', "you've": 'you have',
  "don't": 'do not', "doesn't": 'does not', "didn't": 'did not', "isn't": 'is not', "aren't": 'are not', "wasn't": 'was not', "weren't": 'were not', "can't": 'can not', "couldn't": 'could not',
  "won't": 'will not', "wouldn't": 'would not', "shouldn't": 'should not', "haven't": 'have not', "hasn't": 'has not', "cannot": 'can not', "ain't": 'is not',
  'gonna': 'going to', 'wanna': 'want to', 'gotta': 'got to', 'ok': 'okay', 'o.k.': 'okay', 'wi-fi': 'wifi', 'takeout': 'take out', 'takeaway': 'take away', 'check-in': 'check in', 'check-out': 'check out',
  'checkout': 'check out', 'checkin': 'check in', 'tshirt': 't shirt', 't-shirt': 't shirt', 'keycard': 'key card', 'paperback': 'paper bag', 'nonsmoking': 'non smoking', 'colour': 'color', 'favourite': 'favorite', 'centre': 'center', 'grey': 'gray', 'thank': 'thank',
};
const SAME = { two: 'to', too: 'to', four: 'for', won: 'one', ate: 'eight', hear: 'here', their: 'there', by: 'by', bye: 'by', buy: 'by', no: 'no', know: 'no', right: 'right', write: 'right', whole: 'hole', wait: 'wait', weight: 'wait', way: 'wait', aisle: 'aisle', isle: 'aisle', meat: 'meet', sea: 'see', son: 'sun', weak: 'week', hi: 'hi', high: 'hi', whether: 'weather', mail: 'mail', male: 'mail', fair: 'fair', fare: 'fair', plane: 'plane', plain: 'plane' };
const ONES = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(' ');
const TENS = ' ten twenty thirty forty fifty sixty seventy eighty ninety'.split(' ');
function enNum(n) {
  n = +n;
  if (n < 20) return ONES[n];
  if (n < 100) return TENS[Math.floor(n / 10)] + (n % 10 ? ' ' + ONES[n % 10] : '');
  if (n < 1000) return ONES[Math.floor(n / 100)] + ' hundred' + (n % 100 ? ' ' + enNum(n % 100) : '');
  if (n < 1000000) return enNum(Math.floor(n / 1000)) + ' thousand' + (n % 1000 ? ' ' + enNum(n % 1000) : '');
  return String(n);
}

export function normEn(s) {
  s = s.toLowerCase().replace(/[’‘`]/g, "'").replace(/(\d),(\d{3})/g, '$1$2').replace(/\$(\d+)(?:\.(\d\d))?/g, (_, a, b) => a + ' dollars' + (b && +b ? ' ' + b : ''));
  s = s.replace(/(\d+):00/g, '$1').replace(/(\d+):(\d\d)/g, '$1 $2').replace(/\b(a|p)\.m\.?/g, '$1m').replace(/(\d)(am|pm)\b/g, '$1 $2');
  s = s.replace(/(\d+)(st|nd|rd|th)\b/g, (m, d) => ({ 1: 'first', 2: 'second', 3: 'third', 4: 'fourth', 5: 'fifth' }[d] || enNum(d) + 'th'));
  s = s.replace(/\d+/g, d => ' ' + enNum(d) + ' ');
  const out = [];
  for (let w of s.split(/\s+/)) {
    w = w.replace(/^[^a-z0-9']+|[^a-z0-9']+$/g, '').replace(/^'+|'+$/g, '');
    if (!w) continue;
    if (CONTR[w]) w = CONTR[w];
    else w = w.replace(/'s$/, 's').replace(/'/g, '');
    for (const x of w.split(/[\s\-–—,.!?/]+/)) if (x) out.push(SAME[x] || x);
  }
  return out;
}

// ---- 句子裡的標記 ----
const RUBY = /([一-鿿々〆ヶ〇0-9０-９A-Za-zＡ-Ｚａ-ｚ\-]+)\[([ぁ-んァ-ヶー]+)\]/g;
export const plain = (lang, t) => lang === 'ja' ? t.replace(RUBY, '$1').replace(/[<>\s]/g, '') : t.replace(/[<>]/g, '');
export const kanaOf = t => t.replace(RUBY, '$2').replace(/[<>\s]/g, '');

// ---- 判斷式 ----
// groups：[[寫法,寫法],[寫法]]，每一組都要對到一個。^ 開頭＝要出現在句首，* ＝講什麼都算。
export function hit(lang, groups, text) {
  if (lang === 'ja') {
    const a = normJa(text), bs = kanas(a);
    if (!a) return false;
    return groups.every(g => g.some(p => {
      if (p === '*') return true;
      const start = p[0] === '^', q = normJa(start ? p.slice(1) : p);
      if (!q) return false;
      return start ? a.startsWith(q) || bs.some(b => b.startsWith(q)) : a.includes(q) || bs.some(b => b.includes(q));
    }));
  }
  const s = ' ' + normEn(text).join(' ') + ' ', tight = s.replace(/ /g, '');
  if (!tight) return false;
  return groups.every(g => g.some(p => {
    if (p === '*') return true;
    const start = p[0] === '^', q = normEn(start ? p.slice(1) : p).join(' ');
    if (!q) return false;
    if (!start && q.length > 6 && q.includes(' ') && tight.includes(q.replace(/ /g, ''))) return true;      // key card／keycard
    const i = start ? (s.startsWith(' ' + q) ? 0 : -1) : s.indexOf(' ' + q);
    for (let k = i; k >= 0; k = start ? -1 : s.indexOf(' ' + q, k + 1)) if (/^(s|es)? /.test(s.slice(k + 1 + q.length))) return true;
    return false;
  }));
}

// ---- 聽不懂時的救命句 ----
const REPAIR = {
  ja: [
    ['slow', /ゆっくり|遅く/],
    ['again', /もう一度|もういちど|もう一回|もういっかい|もう１回|なんて言|何て言|何と言い|なんと言い|聞こえません|きこえません|^(え何|えっ何|何ですか|なんですか|なに|何|なんて)$/],
    ['again', /^(え|えっ|はい|すみません|すいません|ごめんなさい)$/, 'soft'],
    ['lost', /わかりません|分かりません|わからない|分からない|わかんない|分かんない|聞き取れ|ききとれ|どういう意味|どうゆう意味|簡単な日本語|かんたんなにほんご|日本語が(少し|あまり|わか|分か)/],
  ],
  en: [
    ['slow', /\b(slow|slowly|slower|slow down)\b/],
    ['again', /\b(say|saying|said|tell|repeat|explain|hear)\b.*\bagain\b|\b(one more time|once more|repeat|pardon|come again|what was that|what did you say)\b|^(sorry )?(again|what|huh)( please| sorry)?$/],
    ['again', /^(sorry|excuse me|i am sorry|hm|hmm)$/, 'soft'],
    ['lost', /\b(understand|did not (get|catch)|do not get|what do you mean|what does that mean|my english)\b/],
  ],
};
// soft：只講「はい」「Sorry」這種，可能是回答也可能是沒聽懂，對不到任何回答時才當求救
export function repair(lang, text, soft = false) {
  const s = lang === 'ja' ? text.normalize('NFKC').replace(PUNC_JA, '') : normEn(text).join(' ');
  for (const [k, re, only] of REPAIR[lang]) if ((!only || soft) && re.test(s)) return k;
  return null;
}

// ---- 他講的跟目標句差多少 ----
function lcs(a, b) {
  const n = a.length, m = b.length, w = m + 1, t = new Uint16Array((n + 1) * w);
  for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--) t[i * w + j] = a[i] === b[j] ? t[(i + 1) * w + j + 1] + 1 : Math.max(t[(i + 1) * w + j], t[i * w + j + 1]);
  const on = new Uint8Array(n);
  for (let i = 0, j = 0; i < n && j < m;) {
    if (a[i] === b[j]) { on[i] = 1; i++; j++; } else if (t[(i + 1) * w + j] >= t[i * w + j + 1]) i++; else j++;
  }
  return { len: t[0], on };
}

// 目標句拆成一塊一塊（日文一個詞、英文一個單字），記下哪幾塊在換字的格子裡。
export function chunks(lang, t) {
  const out = [];
  let slot = false;
  for (const w of t.split(/\s+/)) {
    if (!w) continue;
    if (w.includes('<')) slot = true;
    out.push({ raw: w.replace(/[<>]/g, ''), slot });
    if (w.includes('>')) slot = false;
  }
  return out;
}

const SMALL = new Set('a an the is are was were am be it i do does did will would'.split(' '));
function close(a, b) {      // a 是該講的，b 是手機聽到的
  if (b === 'the' && /^th(is|at|ese|ose)$/.test(a)) return true;
  const [s, l] = a.length < b.length ? [a, b] : [b, a];
  if (s.length >= 4 && l.startsWith(s) && /^(s|es|d|ed)$/.test(l.slice(s.length))) return true;      // 只差字尾
  if (s.length < 4 || l.length - s.length > 1) return false;
  let i = 0; while (i < s.length && s[i] === l[i]) i++;
  return s.length === l.length ? s.slice(i + 1) === l.slice(i + 1) : s.slice(i) === l.slice(i + 1);      // 只差一個字母
}

function one(lang, t, core, heard) {
  const cs = chunks(lang, t);
  let best = null;
  const tries = lang === 'ja'
    ? [[c => [...normJa(plain('ja', c.raw))], [...normJa(heard)]], ...kanas(normJa(heard)).map(k => [c => [...normJa(kanaOf(c.raw))], [...k]])]
    : [[c => normEn(c.raw), normEn(heard)]];
  for (const [f, b] of tries) {
    const parts = cs.map(f), a = parts.flat();
    if (!a.length || !b.length) continue;
    const { len, on } = lcs(a, b), sim = 2 * len / (a.length + b.length);
    let i = 0;
    const cov = parts.map(p => { let k = 0; for (let j = 0; j < p.length; j++) k += on[i++]; return p.length ? k / p.length : 1; });
    if (!best || sim > best.sim) best = { sim, cov };
  }
  if (!best) return { level: 0, sim: 0, heard, miss: cs.map(() => true), chunks: cs };
  const inSlot = cov => cs.map((c, i) => [c, cov[i]]).filter(x => x[0].slot && (lang === 'en' || normJa(kanaOf(x[0].raw)).length));
  const slotOk = (cov, all) => { const k = inSlot(cov); return k.length ? k.reduce((s, x) => s + x[1], 0) / k.length >= .7 : all; };
  let ok = slotOk(best.cov, best.sim >= .6) && ((core && hit(lang, core, heard)) || best.sim >= .82);
  if (!ok && lang === 'en') {
    // 手機常把很像的字聽混（checked → check、Chen → Chin），a／the／is 這種小字也常聽錯：這樣最多給「聽得懂」，錯的字畫面上照樣標出來
    const parts = cs.map(c => normEn(c.raw)), a = parts.flat(), b = normEn(heard).map(w => a.includes(w) ? w : a.find(x => close(x, w)) || w);
    const { on } = lcs(a, b), wt = w => SMALL.has(w) ? .5 : 1, sum = l => l.reduce((s, w) => s + wt(w), 0);
    let i = 0, got = 0;
    const cov = parts.map(p => { let k = 0; for (const w of p) { k += on[i]; got += on[i++] * wt(w); } return p.length ? k / p.length : 1; });
    ok = 2 * got / (sum(a) + sum(b)) >= .8 && inSlot(cov).every((x, _, k) => x[1] === 1 || (k.length > 1 && normEn(x[0].raw).every(w => SMALL.has(w))));      // 換字的那一塊，實在的字一個都不能少
  }
  return { level: best.sim >= .95 ? 2 : ok ? 1 : 0, sim: best.sim, heard, miss: best.cov.map(c => c < .6), chunks: cs };
}

// heard 可以是好幾個候選（手機會給幾種聽法），取最好的一個。
export function judge(lang, t, core, heard) {
  const list = (Array.isArray(heard) ? heard : [heard]).filter(Boolean);
  let best = null;
  for (const h of list) {
    const r = one(lang, t, core, h);
    if (!best || r.level > best.level || (r.level === best.level && r.sim > best.sim)) best = r;
  }
  return best || { level: 0, sim: 0, heard: '', miss: [], chunks: chunks(lang, t) };
}

// 上場：他講的話對到哪一個回答。照順序比，先對到先算。
export function pick(lang, turn, heard) {
  const list = (Array.isArray(heard) ? heard : [heard]).filter(Boolean);
  for (const h of list) for (const a of turn.ans) if (hit(lang, a.p, h)) return { a, heard: h };
  return null;
}

// ---- 上課：有沒有講到 ----
// 每一塊實在的字都要出現（すみません、please 這種客氣話漏掉沒關係）。cs：這一句拆成的格子（text.js 的 chips）
const SOFT = new Set(['すみません', 'はい', 'いいえ', 'あの', 'じゃあ', 'please', 'excuse me', 'sorry', 'thanks', 'thank you', 'yes', 'no', 'and', 'so', 'oh', 'hi', 'hello']);
const NAMES = new Set(['リン', 'alex', 'lin']);                                 // 課文裡的姓名：講自己的也算對
function need(lang, cs) {
  const hard = cs.filter(c => !SOFT.has(c.k)), use = hard.length ? hard : cs;
  if (lang === 'en') return use.map(c => [c.k.split(' ').filter(w => !NAMES.has(w)).join(' ')]).filter(g => g[0]);
  return use.flatMap(c => NAMES.has(c.k) ? c.keys.slice(1).map(k => [k]) : [[plain('ja', c.k), kanaOf(c.k)]]);
}
export function verdict(lang, x, cs, alts) {
  const g = need(lang, cs), r = judge(lang, x.t, g, alts);
  if (r.level === 2 || !cs.some(c => c.k.split(' ').some(w => NAMES.has(w)))) return r;
  const h = alts.find(a => hit(lang, g, a));
  return h ? { ...r, level: 2, heard: h } : r;
}
