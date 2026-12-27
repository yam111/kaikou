// 示範聲音自己打自己的分數：示範念的一定是對的，還被當成念錯，就是打分數太嚴的地方。
// 用法：先跑 phones.py（產生 ph_map.json）和 demo.py en 名稱（把示範聲音準備好），再 node tools/say/self.mjs en 名稱，最後 python tools/say/self.py en 名稱 看整理好的結果
import fs from 'node:fs'; import { createRequire } from 'node:module';
const KK = new URL('../../', import.meta.url), A = 'C:/tmp/kaikou/asr/', lang = process.argv[2] || 'ja', name = process.argv[3] || 'demo';
const { tap, Say } = await import(new URL('js/say.js', KK));
const ort = createRequire('C:/tmp/kaikou/nodeort/')('onnxruntime-node'), o = { intraOpNumThreads: 2, logSeverityLevel: 3 };
const f = fs.readFileSync(A + (lang === 'ja' ? 'rz/encoder-epoch-35-avg-1' : 'gs/encoder-epoch-30-avg-1') + '.int8.onnx'), raw = new Uint8Array(f.length + 4096); raw.set(f);
const TAP = '/encoder/2/out_combiner/Add_output_0', n = tap(raw, 0, f.length, TAP); console.log('多登記一個輸出', f.length, '→', n);
const enc = await ort.InferenceSession.create(raw.subarray(0, n), o), head = await ort.InferenceSession.create(fs.readFileSync(new URL(`tools/say/${lang}.onnx`, KK)), o); console.log(enc.outputNames, head.inputNames);
const say = new Say(ort, enc, head, { set: JSON.parse(fs.readFileSync(new URL(`ear/${lang}.json`, KK))).say.set, tap: TAP, c: lang === 'ja' ? -3 : -4, w: lang === 'ja' ? 1.5 : 2 });
const O = 'C:/tmp/kaikou/ear/', M = JSON.parse(fs.readFileSync('C:/tmp/kaikou/pron/ph_map.json'))[lang], ix = JSON.parse(fs.readFileSync(`${O}${lang}_${name}.json`)), fd = fs.openSync(`${O}${lang}_${name}.f32`), out = [];
for (const [h, t, at, len] of ix) { const ph = M[t]; if (!ph) continue; const b = Buffer.alloc(len * 4); fs.readSync(fd, b, 0, len * 4, at * 4); const r = await say.rate(new Float32Array(b.buffer, b.byteOffset, len), ph); if (!r) { out.push([h, t, null]); continue; } out.push([h, t, ph, r.each.map(q => [+q.s.toFixed(2), say.m.set[q.h]]), r.all, r.u]); }
fs.writeFileSync(`C:/tmp/kaikou/pron/cal_${lang}${name === 'demo' ? '' : '_' + name}.json`, JSON.stringify(out)); console.log(lang, out.length, '算不出來', out.filter(o => !o[2]).length);
