// 在背景聽：下載模型、收麥克風的聲音、邊聽邊寫、看他講完了沒。畫面那邊只管把聲音丟過來（ear.js）。
import * as ort from '../ear/ort.js';
import { Ear, understand, level, voiced, stream, RATE } from './hear.js';
import { Say, tap } from './say.js';

const BOX = 'ear-1';                                                      // 模型存在手機裡的格子。名字不能是 kk- 開頭，換新版時那些會被清掉
const say = (o, t) => postMessage(o, t || []), len = t => t.replace(/ /g, '').length;
const rest = () => new Promise(r => setTimeout(r));                       // 算的時候聲音會排隊，先讓它們進來
const UM = /^(え|えっ|えー|えっと|えと|あ|あっ|あー|あの|あのー|う|うー|うん|ん|んー|は|はっ|ふ|お|おっ|おー|uh|um|oh|ah|hm+|mm+|a|the|i|and)$/i;      // 打鍵盤、清喉嚨、還在想的「呃」：不算開口
let ear = null, job = null;

// ---- 下載：一塊一塊抓，抓過的留著，中斷了下次接著抓 ----
async function part(box, f, n, tick) {
  const hit = await box?.match(f);
  if (hit) { const b = new Uint8Array(await hit.arrayBuffer()); if (b.length === n) { tick(n); return b; } }
  for (let k = 0; ; k++) {
    let got = 0;
    try {
      const r = await fetch(f, { cache: 'no-store' });
      if (!r.ok || !r.body) throw new Error('抓不到 ' + r.status);
      const b = new Uint8Array(n), rd = r.body.getReader();
      for (;;) { const { done, value } = await rd.read(); if (done) break; if (got + value.length > n) throw new Error('大小不對'); b.set(value, got); got += value.length; tick(value.length); }
      if (got !== n) throw new Error('沒抓完');
      await box?.put(f, new Response(b, { headers: { 'content-type': 'application/octet-stream' } })).catch(() => {});      // 空間不夠就不存，這次照樣能用
      return b;
    } catch (e) {
      tick(-got);
      if (k >= 3) throw e;
      await new Promise(r => setTimeout(r, 800 * 2 ** k));
    }
  }
}
async function open(box, parts, raw, tick) {                              // 幾塊接起來、解壓縮
  const wait = parts.map(() => null), out = new Uint8Array(raw);
  let next = 0, at = 0;
  const pull = async () => { while (next < parts.length) { const i = next++; wait[i] = part(box, ...parts[i], tick); await wait[i]; } };
  const all = Promise.all([pull(), pull()]);                              // 同時抓兩塊
  all.catch(() => {});
  const src = new ReadableStream({ async pull(c) { while (at < parts.length && !wait[at]) await new Promise(r => setTimeout(r, 30)); if (at >= parts.length) return c.close(); const b = await wait[at]; wait[at++] = null; c.enqueue(b); } });
  const rd = src.pipeThrough(new DecompressionStream('gzip')).getReader();
  let n = 0;
  for (;;) { const { done, value } = await rd.read(); if (done) break; out.set(value, n); n += value.length; }
  if (n !== raw) throw new Error('解壓縮的大小不對');
  return out;
}
async function load(lang) {
  const t0 = performance.now(), m = await (await fetch(`../ear/${lang}.json`)).json(), fix = l => l.map(([f, n]) => ['../' + f, n]), box = await self.caches?.open(BOX).catch(() => null);
  const mine = [...m.run.parts, ...m.parts, m.say.part], have = box ? (await box.keys()).map(r => new URL(r.url).pathname) : [], left = mine.filter(([f]) => !have.some(p => p.endsWith(f))).length;
  let got = 0, sent = 0;
  const tick = n => { got += n; const p = got / m.size; if (p - sent > .004 || p >= 1) { sent = p; say({ at: 'get', p, size: m.size, left }); } };
  const get = async (parts, raw) => { try { return await open(box, fix(parts), raw, tick); } catch (e) { if (!/大小|decompress|incorrect|format|zlib|gzip/i.test(String(e))) throw e; for (const [f] of parts) await box?.delete('../' + f); got = 0; return open(box, fix(parts), raw, tick); } };      // 存壞了就丟掉重抓一次
  const wasm = await get(m.run.parts, m.run.raw), url = URL.createObjectURL(new Blob([wasm], { type: 'application/wasm' }));
  Object.assign(ort.env.wasm, { numThreads: 1, simd: true, proxy: false, wasmPaths: { 'ort-wasm-simd.wasm': url } });
  const raw = await get(m.parts, m.raw), head = await part(box, ...fix([m.say.part])[0], tick), t1 = performance.now();
  say({ at: 'load' });
  const S = {}, make = b => ort.InferenceSession.create(b, { executionProviders: ['wasm'], graphOptimizationLevel: 'all', enableMemPattern: false }), cut = (k, n = m.at[k][1]) => raw.subarray(m.at[k][0], m.at[k][0] + n);
  S.dec = await make(cut('dec'));
  S.joi = await make(cut('joi'));
  S.enc = await make(cut('enc', tap(raw, ...m.at.enc, m.say.tap)));        // 打分數要用到中間一層，多登記一個輸出；會蓋到後面兩個模型的位置，所以最後才做
  URL.revokeObjectURL(url);
  const e = new Ear(ort, S, m.tok, m.lead ? Float32Array.from(new Int16Array(Uint8Array.from(atob(m.lead), c => c.charCodeAt(0)).buffer), v => v / 32768) : null);
  e.say = new Say(ort, S.enc, await make(head), m.say);
  const hum = Float32Array.from({ length: RATE }, (_, i) => i > 4000 && i < 12000 ? Math.sin(i / 9) * .1 : 0);
  await understand(e, hum);                                               // 先空跑一次，第一句才不會慢
  await e.say.rate(hum, [[0, m.say.set[1]]]);
  for (const r of box ? await box.keys() : []) { const p = new URL(r.url).pathname, f = p.slice(p.lastIndexOf('/') + 1); if ((f.startsWith(lang + '-') || f.startsWith('ort-')) && !mine.some(([x]) => x.endsWith(f))) await box.delete(r); }      // 舊版的模型不用留
  return { ear: e, get: Math.round(t1 - t0), make: Math.round(performance.now() - t1) };
}

// ---- 聽一次 ----
// 時間都用「收到幾格聲音」算（一格 0.01 秒），畫面卡住也不會算錯
class Job {
  constructor(m) { Object.assign(this, { sil: 130, wait: 900, max: 2500, ...m, in: stream(m.rate, (m.max || 2500) / 100 + 2), db: [], from: 0, live: null, busy: false, done: false, some: false, tried: 0, way: 0, memo: [] }); }
  pcm(d) {
    if (this.done) return;
    this.in.push(d);
    this.db.push(...level(this.in.out.subarray(0, this.in.n), this.db.length * 160));
    this.turn();
  }
  get full() { return this.long ||= Math.max(1, ...this.wants.map(w => w.reduce((s, l) => s + len(l[0] || ''), 0))); }
  // 講到的這句，後面還能接更長的說法嗎：0 沒有；1 有；2 他該講的正是比較長的那句（「兩個人。等一下還有一個會來。」只講了前面）
  more(i) { const n = this.names ||= this.wants.map(w => w.map(l => l[0] || '').join('').replace(/ /g, '')), on = n.map(x => x.length > n[i].length && x.startsWith(n[i])); return on[0] ? 2 : +(on.some(Boolean) || (!!this.near && i > 0)); }      // 好幾件事只講了其中一件：說不定還要講別件
  slight(text, fit) { return fit > 6 && (!text || UM.test(text) || len(text) * 4 <= this.full); }      // 只有「呃」一聲、或比該講的短很多：當作還沒開口
  get x() { return this.in.out.subarray(this.from * 160, this.in.n); }
  // 他講的是哪一句：最像的那句。near（好幾件事接起來講）：句子從長排到短，最長的那種夠像就是它，不然只會認到中間最清楚的一小段
  which(f) { const i = this.near ? f.findIndex((v, i) => v <= this.near[i]) : -1; return i >= 0 ? i : f.indexOf(Math.min(...f)); }
  // 該不該先聽一下、是不是講完了
  async turn() {
    if (this.busy || this.done || !ear) return;
    if (this.stop) return this.finish();
    if (this.manual) return;                                               // 想多久由他決定。收音端限制長度，按送出才辨識
    this.busy = true;
    try {
      for (;;) {
        await rest();
        if (this.done || this.stop) break;
        const now = this.db.length, rs = voiced(this.db.slice(this.from)).map(r => [r[0] + this.from, r[1] + this.from]);
        if (!rs.length) { if (now > this.wait) await this.end(); break; }
        const end = rs[rs.length - 1][1], still = now - end, v = this.live, fresh = v && v.end >= end - 6, talk = rs.reduce((s, r) => s + r[1] - r[0], 0);
        if (now > this.max) { await this.end(); break; }
        // 整句都講到了才在短暫停頓後收音。還能接著講、只講了前半就多等一下
        const need = fresh && v.fit <= 3 && v.more < 2 ? (v.more ? this.sil : 110) : fresh && (v.part || v.more) ? this.sil + 180 : this.sil;
        // 背景一直很吵、分不出他停了沒：比平常多等一段，從他重新開口那裡算起
        // 要連續兩次聽都沒變才算：手機很慢的時候聽一次要好幾秒，只看一次會切到還在講的人
        // 一次講好幾件事的等五秒：常常是他還在講、手機一時聽不出來。停超過一秒才算重新開口（吵的聲音忽大忽小，不算）
        const again = this.near ? rs.reduce((s, r, i) => i && r[0] - rs[i - 1][1] > 100 ? r[0] : s, 0) : rs[rs.length - 1][0];
        if (still >= need || (v?.text && v.same > 1 && v.at - Math.max(v.last, again) > (this.near ? 500 : this.sil + 120))) {
          if (await this.end(fresh ? v : null)) break;
          continue;                                                        // 剛剛那個只是雜音，繼續等
        }
        // 還在講的時候每 0.3 秒先聽一下（手機比較慢就隔久一點）；一停下來就好好聽一次，這次最後一個音才完整
        if (talk >= 16 && (still >= 22 ? !(fresh && v.calm) : !fresh && now - (v?.at || 0) >= Math.max(30, (v?.ms || 0) * .15))) { await this.peek(now, end, talk, still >= 22); continue; }
        break;
      }
    } catch (e) { this.fail(e); }
    this.busy = false;
  }
  // 先聽到目前為止的，寫給他看。calm：他停下來了，這次聽的可以直接當答案
  async peek(now, end, talk, calm) {
    if (this.live && !this.live.text && talk > 40) this.way = (this.way + 1) % 3;      // 講了好一會兒卻一個字都沒聽到：換一種聽法
    const t = performance.now(), r = await understand(ear, this.x.slice(), this.wants, { B: calm ? 8 : 5, live: !calm, way: this.way, memo: this.memo, deep: !!this.near }), k = this.which(r.fit), fit = Math.min(r.fit[k] ?? 99, 99), text = (fit <= 3 && r.as[k]) || r.alts[0] || '';
    if (this.done) return;
    // 還有沒有新的字。一次講好幾件事：像的那一段不會變，要看整串字有沒有變長（旁邊很吵的時候，尾巴會多一兩個亂猜的字，不算）
    const n = len(r.alts[0] || ''), news = this.near ? n > (this.far || 0) + 3 : text && text !== this.live?.text;
    if (news) this.far = n;
    this.live = { r, fit, text, end, calm, at: now, last: news ? now : this.live?.last ?? now, same: news ? 0 : (this.live?.same ?? 0) + 1, part: !!text && fit > 3 && len(text) < this.full * .9, more: fit <= 3 ? this.more(k) : 0, ms: performance.now() - t };
    if (calm && r.alts[0] && talk > 45 && !this.slight(text, fit)) say({ id: this.id, text: r.alts[0] });      // 不把拿題目比出來的候選答案當作逐字稿
  }
  // 講完了：好好聽一次。回傳 false＝只是雜音，還沒開口
  async end(v = null) {
    const rs = voiced(this.db.slice(this.from)), none = !rs.length, t = performance.now();
    const off = this.stop || (!!this.live && !this.slight(this.live.text, this.live.fit));
    if (off) say({ id: this.id, shut: 1 });                                 // 確定他講過話了：麥克風可以先關
    const r = v?.calm || (v?.fit <= 1 && !this.near) ? v.r : none ? this.was || null : await understand(ear, this.x.slice(), this.wants, { deep: !!this.near });
    if (this.done) return true;
    if (v && r && r !== v.r) v.r.fit.forEach((d, i) => { if (d < r.fit[i]) { r.fit[i] = d; r.as[i] = v.r.as[i]; } });      // 剛剛先聽的那次比較像，就用那次的
    const text = r?.alts[0] || '', best = r ? Math.min(...r.fit, 99) : 99, heard = !!r && (best <= 6 || (!!text && !UM.test(text)));
    if (r && this.slight(text, best)) {
      this.some = true;
      if (heard) { this.was = r; this.at0 = this.from; }                    // 後面要是都沒再講，就拿這個當答案
      if (!off && !none && rs.reduce((s, r) => s + r[1] - r[0], 0) < 100 && this.db.length < this.wait && this.tried++ < 6) { this.from = Math.min(this.db.length, Math.max(this.from + rs[rs.length - 1][1] + 10, this.db.length - 60)); this.live = null; this.memo = []; return false; }
    }
    this.done = true;
    // 念得多準：跟最像的那句比，一個音一個音打分數。span：有講話的那一段，放給他自己聽
    const from = none && r && r === this.was ? this.at0 : this.from, vs = none ? voiced(this.db.slice(from)) : rs, span = heard && vs.length ? [vs[0][0] + from, vs[vs.length - 1][1] + from] : null, i = best <= 6 ? Math.max(0, this.which(r.fit)) : 0;
    let pro = null;
    this.cut = from;
    if (span && !this.near && this.ph?.[i]) try { const q = await ear.say.rate(this.in.out.slice(from * 160, this.in.n), this.ph[i]); if (q) pro = { i, u: q.u, all: q.all }; } catch (e) { /* 打不出分數就不打，照樣上課 */ }
    const top = Math.max(-99, ...this.db);
    say({ id: this.id, done: 1, alts: r?.alts || [], fit: r?.fit || [], as: r?.as || [], silent: !heard, some: this.some, pro, span, ms: heard ? Math.round(r.sec * 1000) : 0, info: { sec: +(this.db.length / 100).toFixed(1), top: Math.round(top), low: Math.round([...this.db].sort((a, b) => a - b)[Math.floor(this.db.length * .1)] ?? -99), took: Math.round(performance.now() - t), peek: Math.round(this.live?.ms || 0) } });
    return true;
  }
  // 一次講好幾件事的：畫面那邊先看他講到了哪幾點、照什麼順序，再叫這裡照那幾點打分數
  async score(ph) { let q = null; try { q = await ear.say.rate(this.in.out.slice((this.cut || 0) * 160, this.in.n), ph); } catch (e) { /* 打不出分數就不打 */ } say({ id: this.id, rated: q && { u: q.u, all: q.all } }); }
  async finish() {
    this.stop = true;
    if (!ear) return;                                                      // 模型載完會呼叫 turn
    while (this.busy) await new Promise(r => setTimeout(r, 20));
    if (!this.done) try { await this.end(); } catch (e) { this.fail(e); }   // 手動送出要整段重聽，不能拿上一次停頓的半句評分
  }
  fail(e) { if (this.done) return; this.done = true; say({ id: this.id, done: 1, err: 'broken', why: String(e?.message || e).slice(0, 200), alts: [], fit: [], as: [] }); }
}

onmessage = async ({ data: m }) => {
  if (m.do === 'load') {
    try { const r = await load(m.lang); ear = r.ear; say({ at: 'ok', get: r.get, make: r.make }); job?.turn(); } catch (e) { say({ at: 'bad', why: String(e?.message || e).slice(0, 300), net: /抓不到|沒抓完|fetch|network|load failed/i.test(String(e)) }); }
  } else if (m.do === 'start') { if (job) job.done = true; job = new Job(m); }
  else if (!job || m.id !== job.id) { /* 上一次的聲音，不用理 */ }
  else if (m.do === 'pcm') job.pcm(m.d);
  else if (m.do === 'finish') job.finish();
  else if (m.do === 'rate') job.score(m.ph);
  else if (m.do === 'drop') { job.done = true; job = null; }
};
