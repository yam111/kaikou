// 念得多準：每一個音，「就是該念的那個音」跟「念成別的音、或根本沒念」哪個比較像。
// 借聽力模型中間的一層（最後幾層會自己把錯的聽成對的，中間這層還留著真正的聲音），接一個很小的判斷器（tools/say/）。
// 這一支在背景跑（ear-work.js 叫它），不碰畫面。
import { level, voiced, fbank } from './hear.js';
const HOP = 160, PAD = 3200, NEG = -1e30;
const add = (a, b) => a > b ? (b < a - 40 ? a : a + Math.log1p(Math.exp(b - a))) : (a < b - 40 ? b : b + Math.log1p(Math.exp(a - b)));

// 模型檔本來只交出最後一層。在檔案尾巴多登記一個輸出，權重一個字都沒動，所以不用重新下載。
// raw 的 at～at+n 是模型，後面的東西會被蓋掉。回傳新的長度
export function tap(raw, at, n, name) {
  const end = at + n;
  let p = at;
  const vi = () => { let v = 0, s = 1, b; do { b = raw[p++]; v += (b & 127) * s; s *= 128; } while (b & 128); return v; };
  while (p < end) {
    const t = vi(), w = t & 7;
    if (w === 0) { vi(); continue; }
    if (w !== 2) { p += w === 1 ? 8 : 4; continue; }
    const la = p, len = vi();
    if (t >> 3 !== 7) { p += len; continue; }                             // 7 是整張圖
    const id = new TextEncoder().encode(name), info = [10, id.length, ...id, 18, 4, 10, 2, 8, 1], out = [98, info.length, ...info], ge = p + len, tail = raw.slice(ge, end), k = p - la;
    raw.set(out, ge);
    raw.set(tail, ge + out.length);
    for (let i = 0, L = len + out.length; i < k; i++, L = Math.floor(L / 128)) raw[la + i] = L % 128 | (i < k - 1 ? 128 : 0);
    return n + out.length;
  }
  throw new Error('模型檔看不懂');
}

// ---- 前後加總：前 i 個音剛好講完，停在那個音上（nb）或停在空白上（bl） ----
function sums(z, T, V, y, back) {
  const N = y.length, W = N + 1, nb = new Float64Array((T + 1) * W).fill(NEG), bl = new Float64Array((T + 1) * W).fill(NEG);
  bl[0] = 0;
  for (let t = 1; t <= T; t++) {
    const f = (back ? T - t : t - 1) * V, a = (t - 1) * W, b = t * W;
    for (let i = 0; i <= N; i++) {
      const s = add(nb[a + i], bl[a + i]);
      if (s > NEG / 2) bl[b + i] = s + z[f];
      if (!i) continue;
      const u = i > 1 && y[i - 1] === y[i - 2] ? bl[a + i - 1] : add(nb[a + i - 1], bl[a + i - 1]), v = add(nb[a + i], u);
      if (v > NEG / 2) nb[b + i] = v + z[f + y[i - 1]];
    }
  }
  return { nb, bl, W };
}
// z：T 格 × V 種音的機率（log）；want：[[可以算對的音, …], …]。回傳每個位置 { s：差多少（0 以上就是它最像）, h：聽起來最像哪個音，0＝沒聽到 }
export function gop(z, T, V, want) {
  const y = want.map(w => w[0]), N = y.length, F = sums(z, T, V, y, false), B = sums(z, T, V, [...y].reverse(), true), W = N + 1, out = [];
  const run = new Float64Array(V), tot = new Float64Array(V);
  for (let i = 0; i < N; i++) {
    const pv = i ? y[i - 1] : -1, nx = i + 1 < N ? y[i + 1] : -1, j = N - i - 1;
    run.fill(NEG); tot.fill(NEG);
    for (let t = 1; t <= T; t++) {
      const a = (t - 1) * W + i, A = add(F.nb[a], F.bl[a]), b = (T - t) * W + j, C = add(B.nb[b], B.bl[b]), f = (t - 1) * V;
      for (let v = 1; v < V; v++) {
        const r = add(run[v], v === pv ? F.bl[a] : A);
        if (r < NEG / 2) continue;
        run[v] = r + z[f + v];
        tot[v] = add(tot[v], run[v] + (v === nx ? B.bl[b] : C));
      }
    }
    const w = y.filter((_, k) => k !== i), G = w.length ? sums(z, T, V, w, false) : null;      // 沒念這個音
    tot[0] = G ? add(G.nb[T * G.W + w.length], G.bl[T * G.W + w.length]) : (() => { let s = 0; for (let t = 0; t < T; t++) s += z[t * V]; return s; })();
    let me = NEG, no = NEG, h = 0;
    for (let v = 0; v < V; v++) { if (want[i].includes(v)) me = add(me, tot[v]); else no = add(no, tot[v]); if (tot[v] > tot[h]) h = v; }
    out.push({ s: me - no, h });
  }
  return out;
}

export class Say {
  // enc：多交出一層的聽力模型；head：小判斷器；m：{ set 音的名單, tap 哪一層, c, w 分數怎麼換 }
  constructor(ort, enc, head, m) { Object.assign(this, { ort, enc, head, m, id: new Map(m.set.map((p, i) => [p, i])) }); }
  // x：16000 的聲音；ph：[[哪一格, '音' 或 '音|也算對的音'], …]
  // 回傳 { u: [[這一格最差的音幾分 0～1, 是哪個音, 聽起來像哪個音, 這一格平均], …], all 每個音的平均, each 每個音的原始分數 } 或 null
  async rate(x, ph) {
    const db = level(x), rs = voiced(db);
    if (!rs.length || !ph?.length) return null;
    let e = 0, k = 0;
    for (const [a, b] of rs) for (let f = a; f < b; f++) { e += 10 ** (db[f] / 10); k++; }
    const gain = Math.min(.075 / Math.sqrt(e / k + 1e-12), 40), y = x.slice(Math.max(0, rs[0][0] * HOP - PAD), Math.min(x.length, rs[rs.length - 1][1] * HOP + PAD));
    for (let i = 0; i < y.length; i++) y[i] = Math.max(-1, Math.min(1, y[i] * gain)) + (Math.random() - .5) * .0016;
    const f = fbank(y), n = f.length / 80, T_ = (t, d, s) => new this.ort.Tensor(t, d, s);
    const g = (await this.enc.run({ x: T_('float32', f, [1, n, 80]), x_lens: T_('int64', BigInt64Array.of(BigInt(n)), [1]) }))[this.m.tap], T = g.dims[0], z = (await this.head.run({ x: T_('float32', g.data, [1, T, g.dims[2]]) })).z.data, V = this.m.set.length;
    const want = ph.map(p => p[1].split('|').map(s => this.id.get(s)).filter(v => v !== undefined));
    if (want.some(w => !w.length) || T < want.length) return null;
    const r = gop(z, T, V, want), u = [];
    r.forEach((q, i) => { const v = 1 / (1 + Math.exp(-(q.s - this.m.c) / this.m.w)), at = ph[i][0], o = u[at] ||= [2, '', '', 0, 0]; o[3] += v; o[4]++; if (v < o[0]) { o[0] = v; o[1] = ph[i][1].split('|')[0]; o[2] = want[i].includes(q.h) ? '' : q.h ? this.m.set[q.h] : '-'; } });
    return { u: u.map(o => o ? [+o[0].toFixed(3), o[1], o[2], +(o[3] / o[4]).toFixed(3)] : null), all: r.reduce((s, q) => s + 1 / (1 + Math.exp(-(q.s - this.m.c) / this.m.w)), 0) / r.length, each: r };
  }
}
