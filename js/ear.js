// 聽他講話：手機內建的語音辨識。做法照「食光」在 iPhone 主畫面實際用過的那套。
const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
export const canHear = () => !!(window.__ear || SR);
const IOS = /iP(hone|ad|od)/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
let cur = null, hidAt = 0;
document.addEventListener('visibilitychange', () => {
  if (document.hidden) { hidAt = Date.now(); return; }
  // iPhone 開麥克風時畫面會閃一下切出切回，不到一秒的不管；真的離開過就停掉，等他再點
  if (cur && IOS && Date.now() - hidAt >= 1000) cur.end({ err: 'away' });
});

// 回傳 { result: Promise<{alts,ms,err,silent}>, finish, cancel }
export function listen({ lang, onText, onLive, sil = 1300, wait = 9000, max = 25000 }) {
  cur?.end({ err: 'replaced' });
  let done = false, rec = null, acc = [''], now = [''], t0 = Date.now(), first = 0, last = 0, quick = 0, timer = 0, fatal = null, resolve;
  const result = new Promise(r => { resolve = r; });
  const sep = lang === 'ja' ? '' : ' ';
  const all = () => { const n = Math.max(acc.length, now.length), out = []; for (let i = 0; i < n; i++) { const s = [acc[i] ?? acc[0], now[i] ?? now[0]].filter(Boolean).join(sep).trim(); if (s && !out.includes(s)) out.push(s); } return out; };
  const self = {
    end(x) {
      if (done) return;
      done = true; clearInterval(timer);
      if (cur === self) cur = null;
      const alts = all();
      if (rec) { const r = rec; rec = null; r.onresult = r.onerror = r.onend = null; try { r.abort(); } catch (e) { /* 已經停了 */ } }
      onLive?.(false);
      resolve({ alts, ms: first ? last - first + 500 : 0, silent: !alts.length, ...x });
    },
  };
  cur = self;
  if (window.__ear) {                                                    // 自動測試用：直接給文字
    onLive?.(true);
    Promise.resolve(window.__ear(lang)).then(t => { if (done) return; first = Date.now() - 1200; last = Date.now(); acc = Array.isArray(t) ? t : [t || '']; onText?.(acc[0]); self.end(); });
    return { result, finish: () => self.end(), cancel: () => self.end({ err: 'cancel' }) };
  }
  if (!SR) { setTimeout(() => self.end({ err: 'none' })); return { result, finish() {}, cancel() {} }; }
  try { if (navigator.audioSession) navigator.audioSession.type = 'play-and-record'; } catch (e) { /* 舊機型沒有 */ }
  const start = () => {
    if (done) return;
    const r = rec = new SR(), t1 = Date.now();
    r.lang = lang === 'ja' ? 'ja-JP' : 'en-US'; r.interimResults = true; r.continuous = true; r.maxAlternatives = 5;
    r.onaudiostart = () => { if (rec === r) onLive?.(true); };
    r.onresult = ev => {
      if (done || rec !== r) return;
      const rs = [...ev.results], n = Math.max(...rs.map(x => x.length)), out = [];
      for (let k = 0; k < n; k++) out.push(rs.map(x => (x[k] || x[0]).transcript.trim()).join(sep).trim());
      if (out[0] !== now[0]) { last = Date.now(); first ||= last; }
      now = out; onText?.(all()[0] || '');
    };
    r.onerror = ev => { if (/not-allowed|audio-capture|service-not-allowed|language-not-supported/.test(ev.error)) fatal = ev.error; };
    r.onend = () => {
      if (done || rec !== r) return;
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
    if (first ? n - last > sil : n - t0 > wait) self.end(); else if (n - t0 > max) self.end();
  }, 200);
  start();
  return { result, finish: () => self.end(), cancel: () => self.end({ err: 'cancel' }) };
}
