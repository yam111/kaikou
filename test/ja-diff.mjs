import assert from 'node:assert/strict';
import { pack } from './pack.mjs';
import { jaDiff } from '../js/ja-diff.js';
import { setLexicon } from '../js/match.js';

const d = pack('ja');
setLexicon(d.lex);
const t = 'ラーメン、 お願[ねが]いします。';
for (const s of ['ラーメン、お願いします。', 'らーめんおねがいします', 'ﾗｰﾒﾝ お願いします', '', null]) assert.equal(jaDiff(t, s), null);
assert.equal(jaDiff('リン です。', '山田です'), null);
assert.equal(jaDiff('二[ふた]つ ください。', '２つ下さい'), null);
for (const [raw, heard, want, where] of [
  ['ビールお願いします', 'ビール', 'ラーメン', '開頭'],
  ['ﾋﾞｰﾙ、 おねがいします！', 'ﾋﾞｰﾙ', 'ラーメン', '開頭'],
  ['ラーメン', '', 'お願いします', '句尾'],
  ['お願いします', '', 'ラーメン', '開頭'],
  ['ラメンお願いします', '', 'ー', '中間'],
  ['ラーメンをお願いします', 'を', '', '中間'],
  ['すみません、ラーメンお願いします', 'すみません', '', '開頭'],
  ['ラーメンお願いしますね', 'ね', '', '句尾'],
  ['𠮷野家お願いします', '𠮷野家', 'ラーメン', '開頭']
]) {
  const v = jaDiff(t, raw);
  assert.deepEqual([raw.slice(v.start, v.end), v.want, v.where], [heard, want, where], raw);
}
const sample = d.zero.flatMap(l => l.steps.filter(x => x.t));
for (const x of sample) assert.equal(jaDiff(x.t, x.t.replace(/\[.*?\]|[<>\s]/g, '')), null, x.t);
console.log('✓ 日文對照不誤標原句，能分出開頭、中間、句尾、缺字、多字及不同寫法');
