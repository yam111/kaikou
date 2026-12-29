// 耳朵的核心：聲音 → 文字，還有「這段聲音跟該講的那句有多像」。全部在手機裡算，聲音不會傳出去。
// 為什麼不用手機內建的語音辨識：iPhone 只要放過聲音，內建的就會聽不到，也不報錯（WebKit 321436、326069）。
// 這一支只管算，不碰畫面和麥克風。js/ear-work.js 在背景跑它，test/hear.py 用真的聲音考它。
export const RATE = 16000;

// ---- 聲音圖：每 0.01 秒 80 格，算法要跟模型訓練時一模一樣（kaldi fbank） ----
const WIN = 400, HOP = 160, N = 512, MEL = 80;
const POVEY = Float64Array.from({ length: WIN }, (_, i) => (.5 - .5 * Math.cos(2 * Math.PI * i / (WIN - 1))) ** .85);
const COS = Float64Array.from({ length: N / 2 }, (_, i) => Math.cos(2 * Math.PI * i / N)), SIN = Float64Array.from({ length: N / 2 }, (_, i) => -Math.sin(2 * Math.PI * i / N));
const REV = Uint16Array.from({ length: N }, (_, i) => { let r = 0; for (let b = 0; b < 9; b++) r |= (i >> b & 1) << (8 - b); return r; });
const BANK = (() => {
  const mel = f => 1127 * Math.log(1 + f / 700), lo = mel(20), d = (mel(RATE / 2 - 400) - lo) / (MEL + 1), out = [];
  for (let b = 0; b < MEL; b++) {
    const l = lo + b * d, c = l + d, r = c + d, w = [];
    let at = -1;
    for (let i = 0; i < N / 2; i++) { const m = mel(i * RATE / N); if (m > l && m < r) { if (at < 0) at = i; w.push(m <= c ? (m - l) / d : (r - m) / d); } }
    out.push([at, w]);
  }
  return out;
})();
export function fbank(x) {
  const n = Math.floor((x.length + HOP / 2) / HOP), out = new Float32Array(n * MEL), a = new Float64Array(WIN), re = new Float64Array(N), im = new Float64Array(N);
  for (let f = 0; f < n; f++) {
    let mean = 0;
    for (let i = 0; i < WIN; i++) { let s = f * HOP - 120 + i; while (s < 0 || s >= x.length) s = s < 0 ? -s - 1 : 2 * x.length - 1 - s; mean += a[i] = x[s]; }
    mean /= WIN;
    for (let i = 0; i < WIN; i++) a[i] -= mean;
    for (let i = WIN - 1; i > 0; i--) a[i] -= .97 * a[i - 1];
    a[0] -= .97 * a[0];
    re.fill(0); im.fill(0);
    for (let i = 0; i < WIN; i++) re[REV[i]] = a[i] * POVEY[i];
    for (let h = 1; h < N; h <<= 1) for (let i = 0, st = N / h >> 1; i < N; i += 2 * h) for (let j = 0; j < h; j++) {
      const p = i + j, q = p + h, c = COS[j * st], s = SIN[j * st], r = re[q] * c - im[q] * s, m = re[q] * s + im[q] * c;
      re[q] = re[p] - r; im[q] = im[p] - m; re[p] += r; im[p] += m;
    }
    for (let b = 0; b < MEL; b++) { const [at, w] = BANK[b]; let e = 0; for (let i = 0; i < w.length; i++) e += w[i] * (re[at + i] ** 2 + im[at + i] ** 2); out[f * MEL + b] = Math.log(Math.max(e, 1.1920929e-7)); }
  }
  return out;
}

// 手機的麥克風多半是 48000，換成 16000。聲音一小塊一小塊進來：push 進去，換好的在 out 的前 n 個
export function stream(from, sec = 32) {
  const k = from / RATE, cut = .5 * .96 / Math.max(1, k), half = Math.ceil(6 / cut), raw = new Float32Array(Math.ceil(from * sec)), out = new Float32Array(RATE * sec);
  let m = 0;
  const w = new Map();                                                    // 48000→16000 每一格的係數都一樣，算一次就好
  const taps = f => { const key = Math.round(f * 1e6); let t = w.get(key); if (!t) { t = new Float32Array(2 * half + 1); for (let j = -half; j <= half; j++) { const d = j - f, u = 2 * Math.PI * cut * d; t[j + half] = Math.abs(d) >= half ? 0 : 2 * cut * (Math.abs(u) < 1e-9 ? 1 : Math.sin(u) / u) * (.5 + .5 * Math.cos(Math.PI * d / half)); } if (w.size < 2000) w.set(key, t); } return t; };
  return {
    out, n: 0,
    push(x) {
      if (from === RATE) { const c = Math.min(x.length, out.length - this.n); out.set(x.subarray(0, c), this.n); this.n += c; return; }
      const c = Math.min(x.length, raw.length - m);
      raw.set(x.subarray(0, c), m);
      m += c;
      for (; this.n < out.length; this.n++) {
        const p = this.n * k, i = Math.floor(p);
        if (i + half >= m) break;
        const t = taps(p - i);
        let s = 0;
        for (let j = Math.max(-half, -i); j <= half; j++) s += raw[i + j] * t[j + half];
        out[this.n] = s;
      }
    },
  };
}

// ---- 哪幾段有人在講話 ----
// db：每 0.01 秒的音量。回傳 [[從第幾格, 到第幾格], …]
export function level(x, from = 0) { const n = Math.floor((x.length - from) / HOP), o = []; for (let f = 0; f < n; f++) { let s = 0; for (let i = 0; i < HOP; i++) s += x[from + f * HOP + i] ** 2; o.push(10 * Math.log10(s / HOP + 1e-10)); } return o; }
export function voiced(db, gap = 24) {
  if (db.length < 12) return [];
  const m = db.map((_, i) => { let s = 0, k = 0; for (let j = Math.max(0, i - 2); j <= Math.min(db.length - 1, i + 2); j++) { s += db[j]; k++; } return s / k; }), q = [...m].sort((a, b) => a - b);
  const low = Math.max(q[Math.floor(q.length * .1)], -72), top = q[Math.floor(q.length * .985)], th = low + Math.min(14, Math.max(5, (top - low) * .35)), out = [];
  if (top - low < 7 || top < -62) return [];
  for (let i = 0, a = -1; i <= m.length; i++) {
    if (i < m.length && m[i] > th) { if (a < 0) a = i; } else if (a >= 0) { const l = out[out.length - 1]; if (l && a - l[1] < gap) { l[1] = i; l[2] = Math.max(l[2], i - a); } else out.push([a, i, i - a]); a = -1; }
  }
  return out.filter(r => r[2] >= 10).map(r => [r[0], r[1]]);             // 人講話，一個音至少響 0.1 秒；打鍵盤、碰到桌子都比這短
}

// ---- 解碼 ----
const add = (a, b) => a > b ? a + Math.log1p(Math.exp(b - a)) : b + Math.log1p(Math.exp(a - b));
const CTX = 4096, last = c => c % CTX;                                    // 前面兩個字的代號併成一個數
const slide = (c, t) => last(c) * CTX + t;
const top = (m, n) => [...m].sort((a, b) => b[1].v - a[1].v).slice(0, n);

export class Ear {
  // ort：onnxruntime；s：{ enc, dec, joi } 三個模型；tok：字表，每個字寫成一串位元組，空白是一個字的開頭
  // lead：一小段「はい」的錄音。單獨一個很短的詞（ラーメン）模型會以為在講英文，前面墊一句日文就聽得懂了
  constructor(ort, s, tok, lead = null) {
    Object.assign(this, { ort, s, tok, lead, V: tok.length, D: new Map(), id: new Map(tok.map((t, i) => [t, i])) });
    this.long = Math.max(...tok.slice(3).map(t => t.length));
    this.abc = Uint8Array.from(tok, t => /^ ?[A-Z'\-]+$/.test(t) ? 1 : 0);      // 英文字母的字
  }
  T(type, d, dims) { return new this.ort.Tensor(type, d, dims); }
  // 聲音 → 每 0.04 秒一格的特徵
  async encode(x) {
    const f = fbank(x), n = f.length / MEL, r = await this.s.enc.run({ x: this.T('float32', f, [1, n, MEL]), x_lens: this.T('int64', BigInt64Array.of(BigInt(n)), [1]) });
    const e = r.encoder_out, w = e.dims[2];
    return { T: Number(r.encoder_out_lens.data[0]), W: w, e: e.data, p: [] };
  }
  // 第 t 格、前面兩個字是 c 的時候，下一個字是每個字的機率（log）
  async probs(g, t, cs) {
    const P = g.p[t] ||= new Map(), need = cs.filter(c => !P.has(c)), W = g.W, V = this.V;
    if (!need.length) return P;
    if (this.D.size > 3000) this.D.clear();
    const nd = need.filter(c => !this.D.has(c));
    if (nd.length) {
      const y = new BigInt64Array(nd.length * 2);
      nd.forEach((c, i) => { y[2 * i] = BigInt(Math.floor(c / CTX)); y[2 * i + 1] = BigInt(last(c)); });
      const o = (await this.s.dec.run({ y: this.T('int64', y, [nd.length, 2]) })).decoder_out;
      nd.forEach((c, i) => this.D.set(c, o.data.slice(i * W, i * W + W)));
    }
    const n = need.length, a = new Float32Array(n * W), b = new Float32Array(n * W), f = g.e.subarray(t * W, t * W + W);
    need.forEach((c, i) => { a.set(f, i * W); b.set(this.D.get(c), i * W); });
    const z = (await this.s.joi.run({ encoder_out: this.T('float32', a, [n, W]), decoder_out: this.T('float32', b, [n, W]) })).logit.data;
    need.forEach((c, i) => {
      const p = z.slice(i * V, i * V + V);
      if (this.ja) for (let k = 0; k < V; k++) if (this.abc[k]) p[k] = -1e4;      // 上日文課：不准聽成英文字母，機率分給其他字
      let m = -1e9, s = 0;
      for (let k = 0; k < V; k++) if (p[k] > m) m = p[k];
      for (let k = 0; k < V; k++) s += Math.exp(p[k] - m);
      m += Math.log(s);
      for (let k = 0; k < V; k++) p[k] -= m;
      P.set(c, p);
    });
    return P;
  }
  // 沒有預設答案，聽到什麼寫什麼。回傳最像的幾種 [{ v, ids, at }]，at 是最後一個字在第幾格
  async free(g, B = 8) {
    let H = [{ v: 0, c: 0, up: null, t: -1, kids: null }];
    for (let t = 0; t < g.T; t++) {
      const P = await this.probs(g, t, [...new Set(H.map(h => h.c))]), N = new Map(), best = H[0].v;
      for (const h of H) { const p = P.get(h.c); N.set(h, { h, v: h.v + add(p[0], p[2]) }); }
      const more = [];
      for (const h of H) {
        const p = P.get(h.c);
        for (let k = 3; k < this.V; k++) {
          const v = h.v + p[k];
          if (v < best - 14) continue;
          const kid = h.kids?.get(k), was = kid && N.get(kid);
          if (was) was.v = add(was.v, v); else more.push({ h, k, kid, v });
        }
      }
      H = [...N.values(), ...more].sort((a, b) => b.v - a.v).slice(0, B).map(x => {
        if (x.k === undefined) { x.h.v = x.v; return x.h; }
        const n = x.kid || { c: slide(x.h.c, x.k), up: x.h, k: x.k, kids: null };
        n.t = t; n.v = x.v;
        (x.h.kids ||= new Map()).set(x.k, n);
        return n;
      });
    }
    return H.map(h => { const ids = []; for (let n = h; n.up; n = n.up) ids.unshift(n.k); return { v: h.v, ids, at: h.t }; });
  }
  // 該講的那句可以怎麼寫 → 一張路線圖。slots：[[寫法, 寫法], …]，每一格挑一種寫法；'' 是可以不講；'*' 是講什麼都算（他自己的名字）
  graph(slots) {
    const G = [{ e: [], z: [] }], node = () => G.push({ e: [], z: [] }) - 1, end = [0];
    slots.forEach((ws, i) => {
      const a = end[i], b = node();
      end.push(b);
      for (const w of ws) {
        if (!w) { G[a].z.push(b); continue; }
        if (w === '*') { const m = node(); G[a].any = G[m].any = m; G[m].z.push(b); continue; }
        const u = units(w), at = new Map([[0, a], [u.length, b]]);
        for (let p = 0; p < u.length; p++) {
          if (!at.has(p)) continue;
          for (let q = p + 1; q <= Math.min(u.length, p + this.long); q++) {
            const k = this.id.get(u.slice(p, q));
            if (k === undefined || k < 3) continue;
            if (!at.has(q)) at.set(q, node());
            G[at.get(p)].e.push([k, at.get(q)]);
          }
        }
      }
    });
    const all = (n, o = []) => { o.push(n); G[n].z.forEach(m => all(m, o)); return o; };
    G.forEach((_, i) => { G[i].to = all(i); });
    return { G, end: end[slots.length], any: slots.some(s => s.includes('*')) };
  }
  // 照著路線圖聽：回傳這段聲音講的就是這句的機率（log），和走的是哪一條。gs：切成幾段的聲音，照順序接起來
  async along(gs, { G, end, any }, B = any ? 16 : 10) {
    const key = (n, c) => n * CTX * CTX + c;
    let H = new Map(G[0].to.map(n => [key(n, 0), { v: 0, n, c: 0, h: null }]));
    for (const g of gs) {
      const R = new Map();                                                 // 換一段：前面的字重算，走到哪裡留著
      for (const x of H.values()) { const k = key(x.n, 0), o = R.get(k); if (!o) R.set(k, { ...x, c: 0 }); else { if (x.v > o.v) o.h = x.h; o.v = add(o.v, x.v); } }
      H = R;
      for (let t = 0; t < g.T; t++) {
        const P = await this.probs(g, t, [...new Set([...H.values()].map(x => x.c))]), M = new Map();
        const put = (n, c, v, h) => { const k = key(n, c), o = M.get(k); if (!o) M.set(k, { v, w: v, n, c, h }); else { if (v > o.w) { o.w = v; o.h = h; } o.v = add(o.v, v); } };
        for (const x of H.values()) {
          const p = P.get(x.c), s = G[x.n], go = (k, m) => { const c = slide(x.c, k), h = { k, up: x.h }; for (const r of G[m].to) put(r, c, x.v + p[k], h); };
          put(x.n, x.c, x.v + add(p[0], p[2]), x.h);
          for (const [k, m] of s.e) go(k, m);
          if (s.any !== undefined) { const b = []; for (let k = 3; k < this.V; k++) if (p[k] > -7 && (x.n === s.any || this.tok[k][0] === ' ')) b.push(k); b.sort((i, j) => p[j] - p[i]).slice(0, 6).forEach(k => go(k, s.any)); }
        }
        H = new Map(top(M, B));
      }
    }
    let v = -Infinity, w = -Infinity, h = null;
    for (const x of H.values()) if (x.n === end) { if (x.v > w) { w = x.v; h = x.h; } v = v === -Infinity ? x.v : add(v, x.v); }
    const ids = [];
    for (; h; h = h.up) ids.unshift(h.k);
    return { v, ids };
  }
  text(ids) { return tidy(utf8(ids.map(i => this.tok[i]).join(''))); }
}

// 一個字（日文）或一個單字（英文）前面加一個空白，內容寫成位元組：跟字表同一種寫法
const bytes = s => String.fromCharCode(...new TextEncoder().encode(s)), utf8 = s => new TextDecoder().decode(Uint8Array.from(s, c => c.charCodeAt(0)));
const LATIN = /[A-Za-z0-9'\-−‐]/;
export function units(w) {
  let o = '', was = false;
  for (const c of w) { if (c === ' ') { was = false; continue; } const l = LATIN.test(c); if (!(l && was)) o += ' '; o += bytes(l ? c.toUpperCase() : c); was = l; }
  return o;
}
export const tidy = s => s.replace(/�/g, '').replace(/([^\x00-\x7f])\s+(?=[^\x00-\x7f])/g, '$1').replace(/[》《〉〈］［・⁇]/g, '').replace(/\s+/g, ' ').trim();

// ---- 給答案 ----
// 同一段聲音換幾種音量、底噪各聽一次。有些人的聲音模型會整句當作沒聽到，換一種就聽得到（真人錄音試出來的）。
// [講話調到多大聲, 沙沙聲多大]。沙沙聲不能沒有：完全安靜的地方模型會自己編字
const WAYS = [[.075, .00046], [.03, .003], [.003, .0003]], PAD = 3200;
// x：16000 的聲音；wants：可能要講的句子 [slots, …]。
// live：他還在講，先快快聽一下，用第 way 種聽法；memo：前面講完的那幾段不用每次重聽，記在這裡。
// 回傳 { alts: 聽到的字（最像的在前面）, fit: [跟每一句差多少，越小越像], as: [照那一句聽到的字] }
// deep：一次講好幾件事，中間停過好幾次。哪一段一個字都聽不出來，就那一段換個方式再聽
export async function understand(ear, x, wants = [], { B = 8, live = false, way = 0, memo = [], deep = false } = {}) {
  const db = level(x), rs = voiced(db), n = rs.length, fit = wants.map(() => Infinity), as = wants.map(() => ''), heard = [];
  if (!n) return { alts: [], fit, as, sec: 0 };
  let e = 0, k = 0;
  for (const [a, b] of rs) for (let f = a; f < b; f++) { e += 10 ** (db[f] / 10); k++; }
  const rms = Math.sqrt(e / k + 1e-12);
  ear.ja = ear.tok.length > 1000 && !wants.some(w => w.some(s => s.some(t => /[A-Z]/.test(t))));      // 只有日文的字表這麼大；要講 Wi-Fi 的句子例外
  const best = () => Math.min(...fit, 99);
  const once = async (loud, sand, lead) => {
    const gain = Math.min(loud / rms, 40), hiss = sand * Math.sqrt(12);
    const piece = (a, b, g = gain, h = hiss) => { const s = Math.max(0, a * HOP - PAD), y = x.slice(s, Math.min(x.length, b * HOP + PAD)); for (let i = 0; i < y.length; i++) y[i] = Math.max(-1, Math.min(1, y[i] * g)) + (Math.random() - .5) * h; return y; };
    const part = async ([a, b], i) => {
      let m = memo.find(m => m.loud === loud && Math.abs(m.a - a) < 5 && Math.abs(m.b - b) < 5);
      if (!m) {
        const g = await ear.encode(piece(a, b));
        m = { loud, a, b, B, g, f: await ear.free(g, B) };
        if (deep && b - a > 60) for (const [l2, s2] of WAYS) { if (m.f[0].ids.length) break; if (l2 === loud) continue; const g = await ear.encode(piece(a, b, Math.min(l2 / rms, 40), s2 * Math.sqrt(12))), f = await ear.free(g, B); if (f[0].ids.length) Object.assign(m, { g, f }); }
        if (i < n - 1) memo.push(m);
      } else if (m.B < B) Object.assign(m, { B, f: await ear.free(m.g, B) });      // 剛剛是隨便聽一下，這次好好聽
      return m;
    };
    const alts = [], put = (ids, d) => { const t = ear.text(ids); if (t && d < 3.5) alts.push({ t, d }); }, was = best();
    const match = (d, i, t) => { if (d < fit[i]) { fit[i] = Math.max(0, d); as[i] = t; } };
    if (lead) {                                                            // 很短的詞：前面墊一句「はい」再聽
      const y = piece(rs[0][0], rs[n - 1][1]), z = new Float32Array(lead.length + y.length);
      z.set(lead); z.set(y, lead.length);
      const g = await ear.encode(z), f = await ear.free(g, B);
      // 加過引導音的錄音只能輔助比對，不能進逐字稿，也不能靠它認定使用者說了「はい」。
      for (let i = 0; i < wants.length; i++) {
        if (wants[i][0]?.some(t => /^(はい|ハイ)/.test(t))) continue;
        const a = await ear.along([g], ear.graph([['はい', ''], ...wants[i]])), t = ear.text(a.ids).replace(/^(はい|ハイ)[、。\s]*/, '');
        if (t) match(f[0].v - a.v, i, t);
      }
      return;
    } else {                                                               // 整段一起聽；中間有停頓，再一段一段分開聽一次
      const whole = live && n > 1 ? null : [await ear.encode(piece(rs[0][0], rs[n - 1][1]))], parts = n > 1 ? [] : null;
      let v1 = 0, v2 = 0, one = 0;
      if (whole) { const f = await ear.free(whole[0], B); v1 = f[0].v; one = f[0].ids.length; f.forEach(h => put(h.ids, v1 - h.v)); }
      if (parts) { const l = []; for (let i = 0; i < n; i++) { const { g, f } = await part(rs[i], i); parts.push(g); v2 += f[0].v; l.push(...f[0].ids); } put(l, l.length > one ? -.1 : .1); }
      for (let i = 0; i < wants.length; i++) {
        const G = ear.graph(wants[i]);
        let d = Infinity;
        for (const [gs, v] of [[whole, v1], [parts, v2]]) if (gs && d > .5) { const a = await ear.along(gs, G); if (v - a.v < d) { d = v - a.v; match(d, i, ear.text(a.ids)); } }
      }
    }
    alts.sort((a, b) => a.d - b.d);
    heard.push({ l: alts.map(a => a.t), s: best() < was && best() <= 6 ? best() - 100 : -(alts[0]?.t.length || 0) });
  };
  if (live) await once(...WAYS[way]);
  else for (let i = 0; i < WAYS.length && !(best() <= 3) && !(i && k > 600 && heard.some(h => h.l.length)); i++) {      // 講超過六秒、已經聽到字了：不用再換一種聽，不然要等很久
    await once(...WAYS[i]);
    if (!i && ear.lead && ear.ja && k < 260 && fit.length && !(fit[0] <= 1)) await once(...WAYS[0], ear.lead);
  }
  heard.sort((a, b) => a.s - b.s);                                         // 對得上的那次放前面；都對不上就放聽到最多字的
  return { alts: [...new Set(heard.flatMap(h => h.l))], fit, as, sec: k * HOP / RATE };
}
