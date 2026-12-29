// 進度和設定，都存在這支手機裡。
const KEY = 'KK1';
const blank = () => ({ lv: {}, item: {}, mine: [], did: {}, qa: [] });      // did：多練的情境各練過幾次；qa：最近問過的快問快答
const DEF = { v: 1, lang: 'ja', set: { kana: 'auto', roma: true, rate: 1, quiet: false, hands: false, manual: false, zi: true, sub: true }, ja: blank(), en: blank(), talk: {}, said: {}, seen: { ka: 1 } };
let S = load();

function load() {
  try {
    const d = JSON.parse(localStorage.getItem(KEY));
    if (d?.set?.kana === true && !d.seen?.ka) d.set.kana = 'auto';         // 舊存檔：沒動過的改成自動
    const { auto, ...set } = d?.set || {};                                 // auto：第一版的「自動往下走」，預設是開的，會一直留在手機裡。現在每一步都等他按，不要再讀它
    if (d && d.v === 1) return { ...DEF, ...d, set: { ...DEF.set, ...set }, ja: { ...blank(), ...d.ja }, en: { ...blank(), ...d.en }, talk: d.talk || {}, said: d.said || {}, seen: { ...d.seen, ka: 1 } };
  } catch (e) { /* 壞掉就從頭 */ }
  return structuredClone(DEF);
}
let t = 0;
export function save() { clearTimeout(t); t = setTimeout(flush, 120); }
export function flush() { clearTimeout(t); try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) { /* 空間不夠：這次不存 */ } }
addEventListener('pagehide', flush);
document.addEventListener('visibilitychange', () => { if (document.hidden) flush(); });

export const st = () => S;
export const my = () => S[S.lang];
export const today = (d = new Date()) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
export function addTalk(ms) { if (ms > 0) { const k = today(); S.talk[k] = (S.talk[k] || 0) + Math.min(ms, 30000); save(); } }
export function addSaid() { const k = today(); S.said[k] = (S.said[k] || 0) + 1; save(); }      // 今天開口幾次
export const saidToday = () => S.said[today()] || 0;
export const level = no => (my().lv[no] ||= {});

export function backup() { flush(); return JSON.stringify(S); }
export function restore(txt) {
  const d = JSON.parse(txt);
  if (!d || d.v !== 1 || !d.ja || !d.en) throw new Error('格式不對');
  localStorage.setItem(KEY, txt);
  S = load();
}

// ---- 複習：隔天、三天、一週、三週、兩個月 ----
const STEP = [1, 3, 7, 21, 60], DAY = 86400000;
const dayStart = ts => { const d = new Date(ts); d.setHours(4, 0, 0, 0); return +d > ts ? +d - DAY : +d; };   // 凌晨四點換日
export function plant(id) { const m = my().item; if (!m[id]) { m[id] = { s: 0, due: dayStart(Date.now()) + DAY, n: 0 }; save(); } }
// good：2 順、1 聽得懂、0 不會
export function grade(id, good) {
  const m = my().item, it = (m[id] ||= { s: 0, due: 0, n: 0 });
  it.n++; it.at = Date.now();
  if (good === 0) { it.s = 0; it.due = dayStart(Date.now()) + DAY; } else {
    const early = it.due > Date.now() + DAY / 2;                       // 還沒到期就練的，不往後推
    if (!early) { it.s = Math.min(it.s + 1, STEP.length); }
    it.due = dayStart(Date.now()) + DAY * STEP[Math.min(Math.max(it.s - (good === 1 ? 1 : 0), 0), STEP.length - 1)];
  }
  save();
}
export const due = () => { const now = Date.now(); return Object.entries(my().item).filter(([, v]) => v.due <= now).sort((a, b) => a[1].due - b[1].due).map(x => x[0]); };
export function star(id) { const a = my().mine, i = a.indexOf(id); if (i < 0) a.unshift(id); else a.splice(i, 1); save(); return i < 0; }
