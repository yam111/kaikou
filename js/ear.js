// 聽他講話。自己收音、在手機裡自己聽（ear-work.js），不用手機內建的語音辨識：
// iPhone 內建的只要放過示範聲音就會聽不到，也不報錯（iOS 26：WebKit 321436，iOS 27：326069）。
import { mic, name } from './mic.js';
import { slots } from './match.js';
import { clip } from './voice.js';
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
const IOS = /iP(hone|ad|od)/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
const OWN = !!(window.Worker && window.WebAssembly && window.DecompressionStream && navigator.mediaDevices?.getUserMedia && (window.AudioContext || window.webkitAudioContext));
export const canHear = () => !!(window.__ear || OWN || SR);

// ---- 語音辨識準備好了沒 ----
// s：off 還沒開始、get 下載中（p 到哪裡、size 多大）、load 快好了、ok 可以聽、bad 沒弄好（why 原因、net 是不是網路）
export const EAR = { s: OWN ? 'off' : 'none', p: 0, size: 0, left: 0, lang: '', why: '', net: false };
const subs = new Set();
export const onEar = f => { subs.add(f); return () => subs.delete(f); };
const set = o => { Object.assign(EAR, o); subs.forEach(f => f(EAR)); };
let wk = null, hook = null, seq = 0;
export function warm(lang) {
  if (!OWN || window.__ear || (wk && EAR.lang === lang && EAR.s !== 'bad')) return;
  wk?.terminate();
  hook?.({ done: 1, err: 'broken', why: '換語言' });
  set({ s: 'get', p: 0, left: 0, lang, why: '', net: false });
  const me = wk = new Worker('js/ear-work.js', { type: 'module' });
  me.onmessage = ({ data: d }) => {
    if (wk !== me) return;
    if (d.id) { hook?.(d); return; }
    if (d.at === 'get') set({ s: 'get', p: d.p, size: d.size, left: d.left });
    else if (d.at === 'load') set({ s: 'load', p: 1 });
    else if (d.at === 'ok') { set({ s: 'ok', get: d.get, make: d.make }); navigator.storage?.persist?.().catch(() => {}); } else if (d.at === 'bad') { me.terminate(); wk = null; set({ s: 'bad', why: d.why, net: d.net || !navigator.onLine }); }
  };
  me.onerror = e => { if (wk !== me) return; me.terminate(); wk = null; hook?.({ done: 1, err: 'broken', why: e.message }); set({ s: 'bad', why: e.message || '背景程式打不開', net: !navigator.onLine }); };
  me.postMessage({ do: 'load', lang });
}
addEventListener('online', () => { if (EAR.s === 'bad' && EAR.lang) warm(EAR.lang); });

// ---- 最近幾次聽到什麼：設定裡的「麥克風檢查」看得到，只存在這支手機 ----
const LOG = 'KKEAR';
export const log = () => { try { return JSON.parse(localStorage.getItem(LOG)) || []; } catch (e) { return []; } };
const note = x => { try { localStorage.setItem(LOG, JSON.stringify([x, ...log()].slice(0, 12))); } catch (e) { /* 空間不夠就不記 */ } };

let cur = null, hidAt = 0;
document.addEventListener('visibilitychange', () => {
  if (document.hidden) { hidAt = Date.now(); return; }
  // iPhone 開麥克風時畫面會閃一下切出切回，不到一秒的不管；真的離開過就停掉，等他再點
  if (cur && IOS && Date.now() - hidAt >= 1000) cur.end({ err: 'away' });
});

// wants：可能要講的句子（課文的寫法），第一句是最該講的。onWait：還在下載；onVol：音量 0～1
// phs：每一句要念哪些音（phones.js），有給就會打分數
// 回傳 { result: Promise<{ alts, fit, as, ms, err, silent, some, pro 每個音準不準, clip 他的錄音 }>, finish, cancel }
export function listen(o) {
  cur?.end({ err: 'replaced' });
  const own = OWN && !window.__ear && (EAR.s === 'ok' || IOS || !SR);
  let done = false, resolve;
  const result = new Promise(r => { resolve = r; });
  const self = {
    off: () => {}, finish: () => self.end({}),
    end(x) {
      if (done) return;
      done = true;
      if (cur === self) cur = null;
      const more = self.off() || {};
      o.onLive?.(false);
      resolve({ alts: [], ms: 0, silent: !(x.alts || more.alts)?.length, ...more, ...x });
    },
    get done() { return done; },
  };
  cur = self;
  if (window.__ear) {                                                    // 自動測試用：直接給文字
    const t0 = Date.now();
    o.onLive?.(true);
    Promise.resolve(window.__ear(o.lang)).then(t => { if (done) return; const alts = (Array.isArray(t) ? t : [t]).filter(Boolean); o.onText?.(alts[0] || ''); const x = { alts, ms: Date.now() - t0 + 1200, ...window.__rate?.(o, alts) }; if (!o.many || !alts.length) return self.end(x); o.many.after(x, async ph => window.__rate?.({ ...o, phs: [ph] }, alts)?.pro || null).then(y => self.end({ ...x, ...y })); });
  } else if (own) mine(self, o);
  else if (SR) phone(self, o);
  else setTimeout(() => self.end({ err: 'none' }));
  return { result, finish: () => self.finish(), cancel: () => self.end({ err: 'cancel' }) };
}

// ---- 自己聽 ----
// many：一次講好幾件事。wants 是各種接法（長的在前面），他可能只講其中一件；太短的算不算開口，要拿最短的那句來比。
//   near：每一種接法差多少以內算講到；after(聽到的, 打分數)：先看講到哪幾句，再照那幾句打分數，回傳加上去的東西
function mine(self, { lang, wants = [], phs = [], onText, onLive, onVol, onWait, many = null, manual = false, sil = 1300, wait = 9000, max = 25000 }) {
  const id = ++seq, at = Date.now();
  let m = null, sent = 0, live = false, dog = 0, rate = 0, peak = 0, un = null, asked = false, tape = [];
  const mem = { t: at, lang, want: wants[0] || '' };
  const send = (d, t) => wk?.postMessage({ id, ...d }, t || []);
  self.off = () => { clearTimeout(dog); un?.(); m?.close(); if (hook === got) hook = null; if (sent) send({ do: 'drop' }); return {}; };
  const rated = ph => new Promise(r => { const t = setTimeout(() => r(null), 8000); hook = d => { if (!('rated' in d)) return; clearTimeout(t); hook = got; r(d.rated); }; send({ do: 'rate', ph }); });
  const over = async ({ span, ...x }) => {
    if (many && !x.err && !x.silent) { x = { ...x, ...await many.after(x, rated) }; if (self.done) return; }
    note({ ...mem, ...x, got: x.got?.length, pro: x.pro ? Math.round(x.pro.all * 100) : undefined, rate, peak: +peak.toFixed(3), n: sent, sec: +((Date.now() - at) / 1000).toFixed(1), alts: x.alts?.slice(0, 3), fit: x.fit?.map(v => Number.isFinite(v) ? +v.toFixed(1) : 99), as: x.as?.slice(0, 1) });
    self.end({ ...x, clip: span ? clip(tape, rate, span) : '' });
  };
  const got = d => {
    if (self.done) return;
    if (d.text !== undefined) { onText?.(d.text); return; }
    if (d.shut) { m?.close(); onLive?.(false, true); return; }             // 他講完了，先關麥克風，正在好好聽一次
    if (d.done) over({ alts: d.alts, fit: d.fit, as: d.as, ms: d.ms, silent: d.silent, some: d.some, pro: d.pro, span: d.span, info: d.info, ...(d.err ? { err: d.err, why: d.why } : {}) });
  };
  const open = () => {
    hook = got;
    m = mic((x, r) => {
      if (self.done || asked) return;
      if (!sent) { rate = r; const W = wants.map(w => slots(lang, w)); send({ do: 'start', rate, wants: W, ph: phs, manual, sil: sil / 10, wait: wait / 10, max: max / 10, ...(many ? { near: many.near, long: Math.max(1, Math.min(...W.map(w => w.reduce((n, l) => n + (l[0] || '').replace(/ /g, '').length, 0)))) } : {}) }); }
      if (manual && sent / rate >= max / 1000) return self.end({ silent: true, timeout: true });
      sent += x.length;
      let s = 0;
      for (let i = 0; i < x.length; i += 4) s += x[i] * x[i];
      const v = Math.sqrt(s / (x.length / 4));
      if (v > peak) peak = v;
      onVol?.(Math.min(1, Math.max(0, (20 * Math.log10(v + 1e-6) + 52) / 36)));
      if (!live && (v > 0 || sent > rate * .5)) { live = true; onLive?.(true); }
      tape.push(x.slice());                                               // 留一份，等一下放給他自己聽
      send({ do: 'pcm', d: x }, [x.buffer]);
    }, why => over({ err: why }));
    m.open.catch(e => over({ err: name(e), why: `${e?.name || ''} ${e?.message || ''}`.trim() }));
    dog = setTimeout(() => { const w = EAR.lang; wk?.terminate(); wk = null; over({ err: 'broken', why: '太久沒回應' }); warm(w); }, max + 20000);
  };
  self.finish = () => {
    if (!m || asked) return;
    if (!sent) return self.end({});
    asked = true;
    m.close();
    onLive?.(false, true);
    send({ do: 'finish' });
  };
  // 還在下載：等它好了自動開始聽
  const step = () => {
    if (self.done) return;
    if (EAR.lang === lang && (EAR.s === 'ok' || EAR.s === 'load')) { un?.(); un = null; onWait?.(null); if (!m) open(); } else if (EAR.s === 'bad') over({ err: EAR.net ? 'nonet' : 'noear', why: EAR.why }); else onWait?.(EAR);
  };
  warm(lang);
  un = onEar(step);
  step();
}

// ---- 手機、電腦內建的語音辨識：不是 iPhone、自己的還沒下載好的時候先頂著用 ----
function phone(self, { lang, onText, onLive, manual = false, sil = 1300, wait = 9000, max = 25000 }) {
  let rec = null, acc = [''], now = [''], t0 = Date.now(), first = 0, last = 0, quick = 0, timer = 0, fatal = null;
  const sep = lang === 'ja' ? '' : ' ';
  const all = () => { const n = Math.max(acc.length, now.length), out = []; for (let i = 0; i < n; i++) { const s = [acc[i] ?? acc[0], now[i] ?? now[0]].filter(Boolean).join(sep).trim(); if (s && !out.includes(s)) out.push(s); } return out; };
  self.off = () => {
    clearInterval(timer);
    const alts = all();
    if (rec) { const r = rec; rec = null; r.onresult = r.onerror = r.onend = null; try { r.abort(); } catch (e) { /* 已經停了 */ } }
    return { alts, ms: first ? last - first + 500 : 0 };
  };
  try { if (navigator.audioSession) navigator.audioSession.type = 'play-and-record'; } catch (e) { /* 舊機型沒有 */ }
  const start = () => {
    if (self.done) return;
    const r = rec = new SR(), t1 = Date.now();
    r.lang = lang === 'ja' ? 'ja-JP' : 'en-US'; r.interimResults = true; r.continuous = true; r.maxAlternatives = 5;
    r.onaudiostart = () => { if (rec === r) onLive?.(true); };
    r.onresult = ev => {
      if (self.done || rec !== r) return;
      const rs = [...ev.results], n = Math.max(...rs.map(x => x.length)), out = [];
      for (let k = 0; k < n; k++) out.push(rs.map(x => (x[k] || x[0]).transcript.trim()).join(sep).trim());
      if (out[0] !== now[0]) { last = Date.now(); first ||= last; }
      now = out; onText?.(all()[0] || '');
    };
    r.onerror = ev => { if (/not-allowed|audio-capture|service-not-allowed|language-not-supported/.test(ev.error)) fatal = ev.error; };
    r.onend = () => {
      if (self.done || rec !== r) return;
      rec = null; acc = all(); if (!acc.length) acc = ['']; now = [''];
      if (fatal) return self.end({ err: fatal });
      quick = Date.now() - t1 < 500 ? quick + 1 : 0;
      if (quick >= 4) return self.end({ err: 'network' });
      setTimeout(start, 40);
    };
    try { r.start(); } catch (e) { rec = null; quick++; if (quick >= 4) return self.end({ err: 'busy' }); setTimeout(start, 250); }
  };
  timer = setInterval(() => {
    const n = Date.now();
    if (document.hidden) { t0 += 200; last += first ? 200 : 0; return; }
    if (manual) { if (n - t0 > max) self.end({ silent: true, alts: [], timeout: true, ms: 0 }); }
    else if ((first ? n - last > sil : n - t0 > wait) || n - t0 > max) self.end({});
  }, 200);
  start();
}
