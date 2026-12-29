// 日文短詞有時會在錄音前補一聲，讓模型比較容易辨識。不能把那一聲當成使用者回答。
import assert from 'node:assert/strict';
import { understand } from '../js/hear.js';

const samples = new Float32Array(16000);
samples.fill(.18, 5000, 10600);
async function check(raw, prefix, want) {
  const ear = {
    tok: new Array(1500), lead: new Float32Array(12000).fill(.123),
    encode: async a => Math.abs(a[0] - .123) < .001,
    free: async padded => [{ ids: padded ? prefix : raw, v: 0 }],
    graph: words => words,
    along: async ([padded]) => ({ ids: padded ? prefix : raw, v: padded ? 0 : -20 }),
    text: ids => ids,
  };
  return understand(ear, samples, [[[want]]]);
}
const short = await check('これ', 'はいこれ', 'これ');
assert.deepEqual(short.alts, ['これ']);
assert.equal(short.as[0], 'これ');
assert.equal(short.fit[0], 0);
const falseYes = await check('いいえ', 'はい', 'はい');
assert.deepEqual(falseYes.alts, ['いいえ']);
assert.ok(falseYes.fit[0] > 6);
const yes = await check('はい', 'はいはい', 'はい');
assert.deepEqual(yes.alts, ['はい']);
console.log('通過，辨識的短詞不夾帶引導音，不靠引導音猜肯定回答，保留本人說的肯定詞。');
