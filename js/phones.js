// 這一句要念哪些音、每一格（日文一拍、英文一個單字）是哪幾個音；哪個音沒念準要怎麼改。
import { chips, syl, kkAt } from './text.js';
import { C } from './ui.js';

// ---- 日文：從羅馬拼音拆 ----
const ONE = ['ky', 'gy', 'hy', 'by', 'py', 'my', 'ny', 'ry', 'sh', 'ch', 'ts', 'k', 'g', 's', 'z', 't', 'd', 'n', 'h', 'b', 'p', 'm', 'y', 'r', 'w', 'f', 'j'], LONG = { ā: 'a', ī: 'i', ū: 'u', ē: 'e', ō: 'o' };
// 一拍 → 音。last：前一個音的母音（接同一個母音就是拉長）
function beat(s, last) {
  s = s.replace(/[^a-zāīūēō]/g, '');
  if (s === 'n') return ['N'];
  if (/^([^aiueon])\1/.test(s)) return ['cl', ...beat(s.slice(1), '')];   // 一開頭就是小っ（って）
  const o = [], c = ONE.find(k => s.startsWith(k));
  let r = c ? s.slice(c.length) : s;
  if (c) o.push(c);
  const v = LONG[r[0]] || r[0];
  if (!v || !'aiueo'.includes(v)) return o;
  if (!c && last && (v === last || (last === 'e' && v === 'i') || (last === 'o' && v === 'u'))) o.push(`:|${v}`); else o.push(v);
  if (LONG[r[0]]) o.push(':');
  r = r.slice(1);
  if (r) o.push('cl');                                                    // 後面多一個子音＝小っ
  return o;
}
// ---- 英文：從音標拆 ----
const KK = { tʃ: 'CH', dʒ: 'JH', aɪ: 'AY', aʊ: 'AW', ɔɪ: 'OY', ɑ: 'AA', æ: 'AE', ə: 'AH', ʌ: 'AH', ɔ: 'AO', ɛ: 'EH', ɚ: 'ER', ɝ: 'ER', e: 'EY', ɪ: 'IH', i: 'IY', o: 'OW', ʊ: 'UH', u: 'UW', b: 'B', d: 'D', ð: 'DH', f: 'F', g: 'G', h: 'HH', k: 'K', l: 'L', m: 'M', n: 'N', ŋ: 'NG', p: 'P', r: 'R', s: 'S', ʃ: 'SH', t: 'T', θ: 'TH', v: 'V', w: 'W', j: 'Y', z: 'Z', ʒ: 'ZH' };
const WEAK = new Set("a an the to and can of for at or as from that some could should would have has had do does you your are was were i'm it's there them her his but so than in on it is if my we be he she me".split(' ')), VOW = new Set(['AA', 'AE', 'AH', 'AO', 'EH', 'ER', 'IH', 'IY', 'OW', 'UH', 'UW', 'EY', 'AY']);
const SOFTEN = { T: 'T|D', AO: 'AO|AA', AA: 'AA|AO', ER: 'ER|R' };           // 美國人兩種都會講的
// 連著講的時候本來就會變的音。用示範聲音自己考自己找出來的：示範念的一定是對的，不能標成紅的。'-'＝不念也對
const ONES = { exit: { K: 'G', S: 'Z' }, about: { AH: '-|UW' }, yeah: { AE: 'EH|AH' }, do: { UW: '-' }, to: { UW: '-' }, you: { UW: '-', Y: '-' }, your: { Y: '-' }, where: { R: '-' }, "where's": { R: '-' }, "we're": { R: '-', IH: 'ER|IY|EH' }, are: { R: '-' }, "i've": { V: '-' }, "she'll": { IY: 'IH' }, "he'll": { IY: 'IH' }, "we'll": { IY: 'IH' }, "i'll": { AY: 'AO|AA' }, up: { P: 'B' }, upstairs: { P: 'B' }, anime: { IH: 'AH' }, tonight: { AH: 'UW' }, tomorrow: { AH: 'UW' }, today: { AH: 'UW' }, music: { Y: 'IY|-' }, menu: { Y: 'IY|-' }, cilantro: { IH: 'AH' }, toothbrush: { B: 'P' } };
const NEAR = ['T D', 'S Z SH', 'N', 'M', 'K G', 'P B'].map(x => new Set(x.split(' ')));
function flow(ph, ws) {
  const base = i => ph[i]?.[1].split('|')[0];
  return ph.map(([k, p], i) => {
    const a = base(i), b = base(i - 1), first = i && ph[i - 1][0] !== k, more = [ONES[ws[k]]?.[a]];
    if (i === ph.length - 1) more.push({ Z: 'S', D: 'T', G: 'K' }[a]);    // 最後一個音自然會變輕：please、good、bag
    if (first && NEAR.some(s => s.has(a) && s.has(b))) more.push('-');    // 前一個字尾跟這個字頭是同一種音，只念一次：what do、this size
    return [k, [p, ...more.filter(Boolean)].join('|')];
  });
}
function word(w, K, prev, next) {
  const k = kkAt(K, w, prev, next) || w.split('-').map(y => K[y] || '').join('');
  if (!k) return null;
  const o = [];
  for (let i = 0; i < k.length; i++) { const two = KK[k.slice(i, i + 2)], one = KK[k[i]]; if (two) { o.push(two); i++; } else if (one) o.push(one); }
  return o.map(p => WEAK.has(w) && VOW.has(p) ? `${p}|AH|IH${p === 'AO' || p === 'UH' ? '|ER' : ''}` : SOFTEN[p] || p);
}

const NAMES = new Set(['リン', 'alex', 'lin']);
const enWords = c => c.h.replace(/&(quot|lt|gt);/g, '').replace(/&amp;/g, '&').replace(/<[^>]+>/g, '').toLowerCase().replace(/’/g, "'").split(/\s+/).map(w => w.replace(/^[^a-z0-9$]+|[^a-z0-9']+$/g, '').replace(/s'$/, 's'));
// 回傳 { ph: [[第幾格, 音], …], of: [每一格屬於第幾塊] }；有名字（講自己的）或查不到的字就回傳 null
export function phones(lang, x, cs) {
  const ph = [], of = [], ws = [], all = lang === 'ja' ? [] : cs.flatMap(enWords).filter(Boolean);
  let last = '', at = 0;
  if (cs.some(c => c.k.split(' ').some(w => NAMES.has(w)))) return null;
  for (let c = 0; c < cs.length; c++) {
    if (lang === 'ja') {
      for (const w of cs[c].r.replace(/[,.?!…]/g, '').split(' ').filter(Boolean)) for (const [i, s] of syl(w).entries()) {
        const b = beat(s, last);
        if (!b.length) return null;
        if (/^nihon/.test(w) && i === 1) b[0] = 'h|p|cl';                 // 日本：nihon、nippon 都對
        if (/iu$/.test(w) && b[0].endsWith('i')) b[0] += '|y';            // いう 平常念 yū
        if (w === 'nani' && i === 1) b.splice(0, 2, 'n|N', 'i|N');        // 何を：連著講，ni 會變得像 n
        if (b[0] === 'i' && ph[ph.length - 1]?.[1][0] === 'e') b[0] = 'i|:';   // って言います：te 拉長也對
        if (b[0] === 'cl' && ph[ph.length - 1]?.[1] === 'N') b[0] = 'cl|-';   // ん 後面的小っ 聽不出來
        b.forEach(p => ph.push([of.length, p]));
        const v = b.map(p => p.split('|')[0]).filter(p => 'aiueo'.includes(p)).pop();
        if (v) last = v; else if (b[0] === 'N') last = '';
        if (b.some(p => p.startsWith('cl'))) last = '';
        of.push(c);
      }
      if (cs[c].g) last = '';                                             // 有逗號，中間會停
    } else {
      for (const k of enWords(cs[c])) {
        if (!k) { of.push(c); continue; }
        const i = at++, b = word(k, C().kk || {}, all[i - 1], all[i + 1]);
        if (!b?.length) return null;
        b.forEach(p => ph.push([of.length, p]));
        ws[of.length] = k;
        of.push(c);
      }
    }
  }
  return ph.length ? { ph: lang === 'en' ? flow(ph, ws) : ph, of } : null;
}

// ---- 哪裡要改：一句話講清楚 ----
const JA = {
  ':': t => `「${t}」的長音要多留一拍`, cl: () => '遇到小「っ」或「ッ」，先留一拍，再接下一個音', N: t => `「${t}」裡的鼻音要留一拍`,
  r: t => `念「${t}」時，舌尖輕輕彈一下，不要捲舌`, f: t => `念「${t}」時，雙唇輕輕吹氣，牙齒不要碰到嘴唇`, ts: t => `念「${t}」時，開頭像注音的「ㄘ」`,
  z: t => `「${t}」喉嚨要震動，像蜜蜂嗡嗡的聲音`, u: t => `「${t}」嘴巴不用嘟起來，放鬆就好`,
};
const BUZZ = { g: 'k', d: 't', b: 'p', z: 's', j: 'sh' }, QUIET = { k: 'g', t: 'd', p: 'b', s: 'z', ch: 'j' };
const EN = {
  TH: '「th」舌尖輕輕碰上排牙齒，吹氣，不是 s', DH: '「th」舌尖輕輕碰上排牙齒，喉嚨要震動，不是 l 或 d', V: '「v」上排牙齒輕碰下嘴唇，喉嚨要震動', F: '「f」上排牙齒輕碰下嘴唇，吹氣',
  R: '「r」舌頭往後縮，不要碰到上面', L: '「l」舌尖要頂住上排牙齒後面', ER: '「er」舌頭往後捲', IH: '這個「i」短短的，嘴巴放鬆，不是長長的「一」', IY: '這個「ee」要拉長，嘴角往兩邊', AE: '這個「a」嘴巴要張大', EH: '這個「e」短短的，嘴巴半開',
  Z: '這個「z」喉嚨要震動，像蜜蜂，不是 s', NG: '「ng」舌頭後面頂住，用鼻子出聲', SH: '「sh」嘴巴嘟起來吹氣', ZH: '「zh」嘴巴嘟起來，喉嚨要震動', W: '「w」嘴巴先嘟起來再打開', UH: '這個「oo」短短的，嘴巴放鬆', OW: '這個「o」嘴巴要慢慢收圓', EY: '這個「a」念「ㄟ」，尾巴往上收', AW: '這個「ou」先張大再收圓', AO: '這個「o」嘴巴張開一點', AA: '這個「o」嘴巴要張大', AH: '這個音短短的，嘴巴放鬆',
};
// want 該念的音、got 聽起來像什麼（'-' 沒聽到、'' 沒有特別像別的）、txt 那一格怎麼寫
export function tip(lang, want, got, txt) {
  if (lang === 'ja') {
    if (got === '-' && ![':', 'cl', 'N'].includes(want)) return `「${txt}」這裡沒聽清楚，可以放慢示範再對照`;
    if (BUZZ[want] && got === BUZZ[want]) return `「${txt}」喉嚨要震動，聽起來太輕了`;
    if (QUIET[want] && got === QUIET[want]) return `「${txt}」聽起來太重了，輕一點、不要震動喉嚨`;
    return JA[want]?.(txt) || `「${txt}」不太清楚，聽一次示範比比看`;
  }
  if (got === '-') return `「${txt}」有一個音沒念出來，字尾也要輕輕帶到`;
  return `${txt}：${EN[want] || '不太清楚，聽一次示範比比看'}`;
}
