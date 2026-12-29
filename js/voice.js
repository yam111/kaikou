import { kind } from './mic.js';
// 播聲音。整個 App 只用一個播放器：iPhone 要手指點過一次才准播，點過之後同一個播放器就能自動播。
const el = new Audio();
el.preload = 'auto';
el.preservesPitch = true;
el.webkitPreservesPitch = true;
const SILENT = 'data:audio/mpeg;base64,//NExAAAAANIAAAAAExBTUUzLjEwMFVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVTEFNRTMu//NExFMAAANIAAAAADEwMFVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVTEFNRTMu//NExKYAAANIAAAAADEwMFVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVTEFNRTMu//NExKwAAANIAAAAADEwMFVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVV//NExKwAAANIAAAAAFVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVV//NExKwAAANIAAAAAFVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVVV';
let unlocked = false, token = 0, finish = null;
export function unlock() {
  if (unlocked || !el.paused) return;                                     // 正在放聲音：不要換掉它，不然那一句會被切斷
  unlocked = true;
  el.src = SILENT;
  el.play().catch(e => { if (e.name !== 'AbortError') unlocked = false; });      // AbortError：馬上接著放別的，不是不准播
}
addEventListener('pointerup', unlock, { capture: true });

const cache = new Map();                                                // 網址 → { blob 網址, 音量起伏 }
// 他自己的錄音：剪掉前後的空白，調到跟示範差不多大聲。只放在記憶體裡，不存、不傳，留最近 24 段。
// parts：一塊一塊的聲音；span：有講話的那一段（從第幾格到第幾格，一格 0.01 秒）
const mine = [];
export function clip(parts, rate, span) {
  const n = parts.reduce((s, p) => s + p.length, 0), a = Math.max(0, Math.round((span[0] - 15) * rate / 100)), b = Math.min(n, Math.round((span[1] + 25) * rate / 100)), m = b - a;
  if (m < rate / 10) return '';
  const x = new Float32Array(m);
  let at = 0;
  for (const p of parts) { for (let i = Math.max(0, a - at); i < p.length && at + i < b; i++) x[at + i - a] = p[i]; at += p.length; }
  const h = Math.round(rate / 50), e = [];
  for (let i = 0; i + h <= m; i += h) { let s = 0; for (let j = i; j < i + h; j++) s += x[j] * x[j]; e.push(s / h); }
  const top = Math.max(...e), on = e.filter(v => v > top * .01), g = Math.min(40, .15 / Math.sqrt(on.reduce((s, v) => s + v, 0) / on.length + 1e-9)), f = rate / 100;
  const w = new DataView(new ArrayBuffer(44 + m * 2)), str = (o, s) => [...s].forEach((c, i) => w.setUint8(o + i, c.charCodeAt(0)));
  str(0, 'RIFF'); w.setUint32(4, 36 + m * 2, true); str(8, 'WAVEfmt '); w.setUint32(16, 16, true); w.setUint16(20, 1, true); w.setUint16(22, 1, true); w.setUint32(24, rate, true); w.setUint32(28, rate * 2, true); w.setUint16(32, 2, true); w.setUint16(34, 16, true); str(36, 'data'); w.setUint32(40, m * 2, true);
  for (let i = 0; i < m; i++) { let v = x[i] * g * Math.min(1, i / f, (m - 1 - i) / f); const q = Math.abs(v); if (q > .7) v = Math.sign(v) * (.7 + .28 * Math.tanh((q - .7) / .28)); w.setInt16(44 + i * 2, Math.round(v * 32767), true); }
  const u = URL.createObjectURL(new Blob([w], { type: 'audio/wav' }));
  cache.set(u, Promise.resolve({ src: u, env: null }));
  mine.push(u);
  if (mine.length > 24) { const old = mine.shift(); cache.delete(old); URL.revokeObjectURL(old); }
  return u;
}
let ac;
async function get(url) {
  if (cache.has(url)) return cache.get(url);
  const p = (async () => {
    let r = await fetch(url).catch(() => null);
    if (!r || r.status >= 500) { await new Promise(f => setTimeout(f, 400)); r = await fetch(url); }      // 伺服器剛好在忙、訊號閃一下：自己再抓一次，不用他多按
    if (!r.ok) throw new Error('沒有聲音檔 ' + url);
    const buf = await r.arrayBuffer();
    const o = { src: URL.createObjectURL(new Blob([buf], { type: 'audio/mpeg' })), env: null };
    try {                                                                // 算出音量起伏，招牌跟著聲音亮
      ac ||= new (window.OfflineAudioContext || window.webkitOfflineAudioContext)(1, 1, 24000);
      const a = await ac.decodeAudioData(buf.slice(0)), d = a.getChannelData(0), n = Math.floor(a.sampleRate / 30), e = [];
      let mx = .01;
      for (let i = 0; i < d.length; i += n) { let s = 0; for (let j = i; j < Math.min(i + n, d.length); j += 4) s += d[j] * d[j]; const v = Math.sqrt(s / (n / 4)); e.push(v); if (v > mx) mx = v; }
      o.env = e.map(v => Math.min(1, v / mx));
      const on = o.env.map((v, i) => v > .07 ? i : -1).filter(i => i >= 0);
      if (on.length) o.on = [on[0] / 30, (on[on.length - 1] + 1) / 30];     // 真的有聲音的那一段（秒）
    } catch (e) { /* 沒有起伏就不閃 */ }
    return o;
  })();
  cache.set(url, p);
  p.catch(() => cache.delete(url));
  if (cache.size > 160) { const k = cache.keys().next().value; const old = cache.get(k); cache.delete(k); old.then(o => URL.revokeObjectURL(o.src)).catch(() => {}); }
  return p;
}
export const preload = urls => urls.forEach(u => get(u).catch(() => {}));

export function stop() { token++; finish?.(false); el.pause(); }
export const playing = () => !el.paused;

// 播完才回來；中途被別的聲音或 stop() 打斷回傳 false。
// 整集混在一起的長檔（聽短劇）：from 從第幾秒開始、len 全長幾秒、onTime 現在第幾秒。被電話、拔耳機停下來也算停
export async function play(url, { rate = 1, onLevel, onProg, from = 0, len = 0, onTime } = {}) {
  stop();
  const my = token;
  kind('playback');
  let o;
  try { o = await get(url); } catch (e) { if (my === token) dispatchEvent(new Event('kk-silent')); return false; }      // 沒網路、抓不到：說一聲，畫面照樣往下，不要卡在「對方在說話」
  if (my !== token) return false;
  el.src = o.src;
  el.playbackRate = rate;
  el.defaultPlaybackRate = rate;
  const jump = () => { if (from && Math.abs(el.currentTime - from) > .3) el.currentTime = from; };      // 還沒讀到長度就先跟它說從哪裡開始；讀到了再確認一次
  el.onloadedmetadata = from ? jump : null;
  el.onpause = null;                                                     // 上一段被停下來的通知可能現在才到，不要算到這一段頭上
  jump();
  return new Promise(res => {
    let raf = 0, guard = 0;
    const done = ok => {
      if (finish !== done) return;                                        // 前一句晚到的通知不能清掉新一句的事件
      finish = null;
      cancelAnimationFrame(raf); clearTimeout(guard);
      el.onended = el.onerror = el.onpause = el.onloadedmetadata = null;
      onLevel?.(0); onProg?.(-1); res(ok);
    };
    finish = done;
    el.onended = () => done(my === token);
    el.onerror = () => done(false);
    const tick = () => { if (my !== token) return done(false); onTime?.(el.currentTime); if (o.env) onLevel?.(o.env[Math.floor(el.currentTime * 30)] || 0); if (o.on && onProg) onProg((el.currentTime - o.on[0]) / (o.on[1] - o.on[0])); raf = requestAnimationFrame(tick); };
    el.play().then(() => {
      if (my !== token || finish !== done) return done(false);
      el.onpause = () => { if (my !== token || (onTime && !el.ended)) done(false); };
      if (onLevel || onProg || onTime) tick(); guard = setTimeout(() => done(my === token), (((len || el.duration || 8) - from) / rate + 2.5) * 1000); }, () => done(false));
  });
}
