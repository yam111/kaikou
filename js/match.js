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
  'gonna': 'going to', 'wanna': 'want to', 'gotta': 'got to', 'ok': 'okay', 'o.k.': 'okay', 'wi-fi': 'wifi', 'takeout': 'take out', 'takeaway': 'take away', 'check-in': 'check in', 'check-out': 'check out', 'co-worker': 'coworker', 'co-workers': 'coworkers', 'low-key': 'lowkey', 'hangout': 'hang out',
  'checkout': 'check out', 'checkin': 'check in', 'tshirt': 't shirt', 't-shirt': 't shirt', 'keycard': 'key card', 'paperback': 'paper bag', 'nonsmoking': 'non smoking', 'colour': 'color', 'favourite': 'favorite', 'centre': 'center', 'grey': 'gray', 'thank': 'thank',
};
const SAME = { n: 'and', end: 'and', u: 'you', two: 'to', too: 'to', four: 'for', won: 'one', ate: 'eight', hear: 'here', their: 'there', by: 'by', bye: 'by', buy: 'by', no: 'no', know: 'no', right: 'right', write: 'right', whole: 'hole', wait: 'wait', weight: 'wait', way: 'wait', aisle: 'aisle', isle: 'aisle', meat: 'meet', sea: 'see', son: 'sun', weak: 'week', czech: 'check', cheque: 'check', hi: 'hi', high: 'hi', whether: 'weather', mail: 'mail', male: 'mail', fair: 'fair', fare: 'fair', plane: 'plane', plain: 'plane' };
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

export function normEn(s, raw) {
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
    for (const x of w.split(/[\s\-–—,.!?/]+/)) if (x) out.push(raw ? x : SAME[x] || x);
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
    ['slow', /(ゆっくり|遅く).{0,6}(話|はな|言|いって|いっても|お願|おねが|しゃべ|喋|説明|ください|下さい|もらえ|いただけ)|^(すみません|もっと|もう少し|もうすこし|ちょっと)*ゆっくりで?$/],
    ['again', /もう(一度|いちど|1度|一回|いっかい|1回)(だけ|すみません)?($|.{0,12}(お願|おねが|教え|おしえ|言っ|いって|言い|説明|話し|はなし|聞かせ|きかせ|ゆっくり|ください|下さい|もらえ|いただけ|いいですか|いい$|よろし))|なんて言|何て言|何と言い|なんと言い|聞こえません|きこえません|^(え何|えっ何|何ですか|なんですか|なに|何|なんて)$/],
    ['again', /^(え|えっ|はい|すみません|すいません|ごめんなさい)$/, 'soft'],
    ['lost', /わかりません|分かりません|わからない|分からない|わかんない|分かんない|聞き取れ|ききとれ|どういう意味|どうゆう意味|簡単な日本語|かんたんなにほんご|日本語が(少し|あまり|わか|分か)(?!.*ようにな)/],
  ],
  en: [
    ['slow', /^(?!.*\bwalk slowly\b).*\b(speak|talk|say|saying|repeat|go|read)\b.*\b(slow|slowly|slower)\b|\b(slow down|more slowly|(little|bit) slower)\b|^((sorry|please|can you|could you|more|say it|it) )*(slow|slowly|slower)( please| sorry)*$/],
    ['again', /\b(say|saying|said|tell|repeat|explain|hear)\b.*\bagain\b|^(?!.*\b(check(ed)?|try|tried|tap(ped)?|scan(ned)?|swiped?|look(ed)?|count(ed)?|call(ed)?)\b).*\b(one more time|once more)\b|\b(repeat|pardon|come again|what was that|what did you say)\b|^(sorry )?(again|what|huh)( please| sorry)?$/],
    ['again', /^(sorry|excuse me|i am sorry|hm|hmm)$/, 'soft'],
    ['lost', /^(?!.*\bable to\b).*\b(understand|did not (get|catch)( that| it| what.*| the last.*)?$|did not catch|do not get (it|that|what.*)|what do you mean|what does that mean|my english)\b/],
  ],
};
// soft：只講「はい」「Sorry」這種，可能是回答也可能是沒聽懂，對不到任何回答時才當求救
export function repair(lang, text, soft = false) {
  const s = lang === 'ja' ? text.normalize('NFKC').replace(PUNC_JA, '') : normEn(text).join(' ');
  for (const [k, re, only] of REPAIR[lang]) if ((!only || soft) && re.test(s)) return k;
  return null;
}

// ---- 還在想，自言自語（えっと、なんだっけ、let me think）：不是回答，也不算講錯 ----
// like：對到的那句回答。那句本來就是這種話（もうちょっと待ってもらえますか、Let me think about it）就是回答
const MUSE = {
  ja: /^(?:(?:え+っ?と|ええと|えー+と?|あの+う?|その|うー+ん*と?|んー+と?|(?:なん|何)だ?っけ|(?:なん|何|どう)て?(?:言|い)(?:う|え).{0,6}(?:っけ|だろう|かな)|ちょっと待って(?:ください|下さい|ね)?|待って)ー*)+$/,
  en: /^(?!so so$)(?:(?:um+|uh+|er+|hm+|well|so|like|oh|you (?:know|no)|let me (?:think|see)|hold on|wait|(?:just )?(?:a|one) (?:second|sec|moment|minute)|what was it|what is the word|how do (?:i|you) say (?:this|it|that))(?: |$))+$/,
};
export function musing(lang, text, like = '') {
  const f = t => lang === 'ja' ? t.normalize('NFKC').replace(PUNC_JA, '') : normEn(t).join(' '), s = f(text || '');
  if (!s || !MUSE[lang].test(s)) return false;
  const core = lang === 'ja' ? ['待'] : ['think', 'see', 'hold', 'wait', 'second', 'moment', 'minute'];
  return !like || !core.some(w => s.includes(w) && f(like).includes(w));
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
  const ks = lang === 'ja' ? kanas(normJa(heard)) : [], kana = ks.filter(k => !/[^ぁ-んー]/.test(k));
  const tries = lang === 'ja'
    ? [...(kana.length ? [] : [[c => [...normJa(plain('ja', c.raw))], [...normJa(heard)]]]), ...(kana.length ? kana : ks).map(k => [c => [...normJa(kanaOf(c.raw))], [...k]])]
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
// ear：耳朵直接拿聲音跟這一句比（hear.js）。fit：差多少，3 以內講對了、NEAR 以內聽得懂；as：照這一句聽到的字
export const NEAR = { ja: 6, en: 8 };                                     // 日文很多句子只差一兩個音（ます／ました），要嚴一點
export function verdict(lang, x, cs, alts, ear) {
  const v = byText(lang, x, cs, ear ? alts.slice(0, 2) : alts, !ear);
  if (ear && v.level === 1 && !(ear.fit <= 8)) v.level = 0;                 // 字有點像，可是聲音差很多：是別句
  if (v.level === 2 || !ear || !(ear.fit <= NEAR[lang])) return v;
  const named_ = cs.some(c => c.k.split(' ').some(w => NAMES.has(w)));      // 名字那一格講什麼都算，要另外確認他沒有講成課裡別的字
  const w = named_ ? byText(lang, x, cs, [ear.as]) : judge(lang, x.t, null, ear.as);
  if (named_ && !w.level) return v;
  const h = alts[0] || '', off = other(lang, x.t, h) || (lang === 'en' && stray(x.t, h)), level = ear.fit <= (off ? 1 : 3) ? 2 : ear.fit <= (off ? 3 : NEAR[lang]) ? 1 : 0;      // 聽起來也很像課裡的另一句（want／went）：嚴一點
  return level > v.level ? { ...w, level, heard: level === 2 ? ear.as : h || ear.as } : v;
}
// 只看字。guess：聽成沒看過的怪字就照聲音猜是不是口音（手機內建的辨識才需要，自己的耳朵已經直接比過聲音了）
function byText(lang, x, cs, alts, guess) {
  const g = need(lang, cs), r = judge(lang, x.t, g, alts), up = (level, heard) => ({ ...r, level, heard });
  if (r.level === 2) return r;
  let h = lang === 'en' && alts.find(a => glued(a) === glued(plain('en', x.t)));      // railcard／rail card：分開寫、合起來寫都是同一句
  if (h) return up(2, h);
  if (cs.some(c => c.k.split(' ').some(w => NAMES.has(w)))) {
    const l = alts.filter(a => named(lang, x.t, a));
    if (!l.length) return { ...r, level: 0 };
    if ((h = l.find(a => hit(lang, g, a)))) return up(2, h);
  }
  if ((h = alts.find(a => inside(lang, x.t, a)))) return up(2, h);
  if (r.level && (missing(cs, r).some((m, i) => m && !SOFT.has(cs[i].k)) || other(lang, x.t, r.heard))) r.level = 0;      // 少講一個詞（漏了「一個」）、講成課裡的另一句：不算
  return guess && !r.level && lang === 'en' && (h = alts.find(a => sounds(x.t, g, a))) ? up(1, h) : r;
}
// 課裡教過的詞（TAUGHT）和這個語言所有查得到的字（WORDS）：聽成這些就是真的講成別的，不是口音
let WORDS = new Set(), TAUGHT = new Set();
export function setWords(lang, taught, all = []) {
  const f = lang === 'en' ? k => normEn(k) : k => [normJa(kanaOf(k))];
  TAUGHT = new Set(taught.flatMap(f));
  WORDS = new Set([...TAUGHT, ...all.flatMap(f)]);
}
const other = (lang, t, heard) => lang === 'ja' && kanas(normJa(heard)).some(k => TAUGHT.has(k) && !normJa(kanaOf(t)).includes(k) && !/ました$/.test(k));      // ございます／ございました 差一點點沒關係
const stray = (t, heard) => { const tw = normEn(t); return normEn(heard).some(w => TAUGHT.has(w) && !TINY.has(w) && !tw.includes(w)); };      // 英文：聽到的字裡有課裡教過、這句沒有的
// 報名字：該講的之外還要多出一段沒教過的字，那就是他的名字
function named(lang, t, heard) {
  if (lang === 'en') { const tw = normEn(t), more = normEn(heard).filter(w => !tw.includes(w) && !SOFT.has(w)); return more.length > 0 && more.some(w => !TAUGHT.has(w)); }
  if (/か$/.test(normJa(heard)) && !/か$/.test(normJa(kanaOf(t)))) return false;
  let ks = kanas(normJa(heard));
  for (const w of t.split(/\s+/)) { const k = normJa(kanaOf(w)); if (k && !NAMES.has(plain('ja', w))) ks = ks.map(x => x.replace(k, '')); }
  return ks.some(Boolean) && !ks.some(k => TAUGHT.has(k) || TAUGHT.has(k + 'です'));
}
const glued = s => normEn(s).join('');
// 整句都講了，前後又多講一點（すみません、ラーメン お願いします）：算對
function inside(lang, t, heard) {
  if (lang === 'en') return ` ${normEn(heard).join(' ')} `.includes(` ${normEn(t).join(' ')} `);
  const p = normJa(kanaOf(t));                                             // 很短的詞（と、はい）常常剛好夾在別句裡，前後不能多太多
  return kanas(normJa(heard)).some(b => b.includes(p) && (p.length > 4 || b.length <= p.length + 3));
}
// 手機漏聽哪幾格（照每格裡最長的那個詞算）
export function missing(cs, r) {
  let i = 0;
  return cs.map(c => { const l = r.chunks.slice(i, i += c.n).map((x, j) => [kanaOf(x.raw).length, r.miss[i - c.n + j]]).sort((a, b) => b[0] - a[0]); return !!l[0]?.[1]; });
}

// ---- 英文口音 ----
// 手機會把口音聽成別的字：burger → booger、I want → I won。照聲音比，夠像就算聽得懂。
// 聽成課裡有的別的字（went、night）、數字不同、多一個 not，都是真的會弄錯意思的，不放過。
const TINY = new Set('a an the to it in on at of and me'.split(' ')), NUMW = new Set([...ONES, ...TENS, 'hundred', 'thousand', 'first', 'second', 'third'].filter(Boolean));
const snd = ws => ws.map(w => w.replace(/^kn/, 'n').replace(/^wr/, 'r').replace(/igh/g, 'i').replace(/ph/g, 'f').replace(/tch|ch|sh/g, 'j').replace(/th/g, 't').replace(/ng\b/, 'n').replace(/c(?=[eiy])/g, 's').replace(/[ckqg]+/g, 'k').replace(/x/g, 'ks').replace(/z/g, 's').replace(/d/g, 't').replace(/b/g, 'p').replace(/v/g, 'f').replace(/(?<=..)e$/, '').replace(/(?<=.)[aeiouy]+/g, 'a').replace(/^[aeiou]+/, 'a').replace(/(.)\1+/g, '$1')).join('').replace(/(.)\1+/g, '$1');
function sounds(t, groups, heard) {
  const hw = normEn(heard), tw = normEn(t), num = x => normEn(x, true).filter(w => NUMW.has(w)), hn = num(heard), tn = num(t), nots = l => l.filter(w => w === 'not' || w === 'no').length;
  if (!hw.length || nots(hw) !== nots(tw) || hn.some(w => !tn.includes(w)) || tn.some(w => !hw.includes(SAME[w] || w)) || hw.some(w => WORDS.has(w) && !TINY.has(w) && !tw.includes(w))) return false;
  const H = snd(hw);
  return groups.every(g => g.some(p => {
    const q = snd(normEn(p)), n = q.length;
    if (!n) return true;
    for (let i = 0; i < H.length; i++) for (let m = Math.max(1, n - 2); m <= n + 2 && i + m <= H.length; m++) if (2 * lcs(q, H.slice(i, i + m)).len / (n + m) >= (n < 4 ? 1 : .8)) return true;
    return false;
  }));
}
// 手機聽到的日文寫成羅馬拼音給他看（有轉不出來的漢字就不寫）。K：假名 → 念法
export function romaOf(text, K) {
  const k = kanas(normJa(text)).find(s => s && !/[^ぁ-んー]/.test(s));
  if (!k) return '';
  const out = [];
  for (let i = 0; i < k.length; i++) {
    if (k[i] === 'っ') { const n = K[k.slice(i + 1, i + 3)]?.r || K[k[i + 1]]?.r; if (out.length && n) out[out.length - 1] += n[0] === 'c' ? 't' : n[0]; continue; }
    if (k[i] === 'ー') { if (out.length) out[out.length - 1] = out[out.length - 1].replace(/[aiueo]$/, v => 'āīūēō'['aiueo'.indexOf(v)]); continue; }
    const two = K[k.slice(i, i + 2)];
    if (two) { out.push(two.r); i++; } else if (K[k[i]]) out.push(K[k[i]].r); else return '';
  }
  return out.join(' ');
}

// ---- 給耳朵（hear.js）的：這一句可以怎麼寫 ----
// 一格一個詞，每格列出同一個音的各種寫法（分かりました／わかりました），聽成哪一種都算。'*'：名字，講什麼都行。
const ALIKE = [['分か', 'わか'], ['初め', 'はじめ'], ['下さい', 'ください'], ['美味し', 'おいし'], ['良', 'よ'], ['出来', 'でき'], ['頂', 'いただ'], ['有難う', 'ありがと'], ['有り難う', 'ありがとう'], ['宜しく', 'よろしく'], ['御', 'ご'], ['何処', 'どこ'], ['致し', 'いたし'], ['欲し', 'ほし'], ['居', 'い'], ['事', 'こと'], ['時', 'とき'], ['物', 'もの'], ['所', 'ところ'], ['方', 'ほう'], ['一人', 'ひとり'], ['二人', 'ふたり'], ['一つ', 'ひとつ'], ['二つ', 'ふたつ'], ['三つ', 'みっつ'], ['四つ', 'よっつ'], ['五つ', 'いつつ'], ['ひと口', 'ひとくち'], ['大丈夫', 'だいじょうぶ'], ['綺麗', 'きれい'], ['沢山', 'たくさん'], ['本当', 'ほんと'], ['辛', 'から'], ['一寸', 'ちょっと'], ['済みません', 'すみません'], ['すいません', 'すみません'], ['ラーメン', 'らーめん'], ['ございます', '御座います'], ['オッケー', 'オーケー'], ['チェックイン', 'チェック・イン'], ['玉子', '卵'], ['珈琲', 'コーヒー'], ['煙草', 'タバコ'], ['タバコ', 'たばこ'], ['トイレ', 'といれ']];
const SPELL = { ワイファイ: ['WI−FI', 'WI‐FI', 'WIFI'], ok: ['OKAY'], okay: ['OK'], 'wi-fi': ['WIFI', 'WI FI', 'WIFI', 'WHY FI'], 't-shirt': ['T SHIRT', 'TEE SHIRT', 'TSHIRT'], atm: ['A T M'], 'mr': ['MISTER'], 'mrs': ['MISSUS'], 'u.s': ['U S'], check: ['CHEQUE'], takeout: ['TAKE OUT'], takeaway: ['TAKE AWAY'], checkout: ['CHECK OUT'], iced: ['ICE'], decaf: ['DECALF', 'DECAFF', 'DECAPH'], 'non-smoking': ['NONSMOKING', 'NON-MOKING'], knee: ['NEE', 'NE'], hurts: ['HERTZ'], checked: ['CHECK'], restroom: ['REST ROOM'], 'half-price': ['HALF PRICE'] };
// 房號一個字一個字念（七〇五＝ななまるご），手機會聽成「七百五」或「705」：這幾種寫法都算
function roomNo(w) {
  const m = /[〇一二三四五六七八九]*〇[〇一二三四五六七八九]*/.exec(w)?.[0];
  if (!m || m.length < 2) return [];
  const D = '〇一二三四五六七八九', n = [...m].map(c => D.indexOf(c)), big = n.map((x, i) => x ? (x === 1 && i < n.length - 1 ? '' : D[x]) + ['', '十', '百', '千'][n.length - 1 - i] : '').join('');
  return [big, n.join(''), m.replace(/〇/g, '零')].map(x => w.replace(m, x));
}
export const hasName = (lang, t) => slots(lang, t).some(s => s[0] === '*');
export function slots(lang, t) {
  const out = [];
  for (const raw of t.replace(/[<>]/g, '').split(/\s+/)) {
    if (lang === 'ja') {
      const w = raw.replace(/[、。，．,.!?！？…・「」『』（）()〜～:：;；"“”]/g, '');
      if (!w) continue;
      const a = w.replace(RUBY, '$1'), b = w.replace(RUBY, '$2'), all = new Set([a, b]);
      if (NAMES.has(a)) { out.push(['*']); continue; }
      for (const x of [...all]) for (const [p, q] of ALIKE) { if (x.includes(p)) all.add(x.replace(p, q)); if (x.includes(q)) all.add(x.replace(q, p)); }
      for (const x of [...SPELL[b] || [], ...roomNo(a)]) all.add(x);
      out.push([...all].slice(0, 10));
    } else {
      const w = raw.replace(/[’‘`]/g, "'").replace(/^[^A-Za-z0-9$]+|[^A-Za-z0-9]+$/g, '');
      if (!w) continue;
      const k = w.toLowerCase();
      if (NAMES.has(k)) { out.push(['*']); continue; }
      const all = new Set(/\d/.test(w) ? [normEn(w, true).join(' ')] : [w]);
      if (CONTR[k]) all.add(CONTR[k]);
      if (/-/.test(w)) all.add(w.replace(/-/g, ' '));
      for (const x of SPELL[k] || []) all.add(x);
      out.push([...all].map(x => x.toUpperCase()));
    }
  }
  return out;
}
