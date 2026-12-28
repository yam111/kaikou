// 「常寫錯的」（js/slips.js）有沒有把對的句子說成錯：拿全部課文、故事、短劇、考題的英文跑一遍，應該一條都沒有；再試一批真的寫錯的，每一句都要抓到
//   node test/slips.mjs [-v]
import fs from 'node:fs';
const kk = {}, all = new Set(), D = f => JSON.parse(fs.readFileSync(`data/${f}`, 'utf8'));
for (const f of fs.readdirSync('data').filter(f => /^en.*\.json$/.test(f))) {
  const d = D(f);
  Object.assign(kk, d.kk);
  const walk = o => { if (Array.isArray(o)) return o.forEach(walk); if (!o || typeof o !== 'object') return; if (typeof o.t === 'string' && /[a-z]/i.test(o.t) && !/[（_]/.test(o.t) && (o.g || o.zh)) all.add(o.t.replace(/[<>{}]/g, '')); Object.values(o).forEach(walk); };
  walk(d);
}
globalThis.KK = kk;
const src = fs.readFileSync('js/slips.js', 'utf8').replace(/^import .*$/m, 'const C = () => ({ kk: globalThis.KK });'), { slips } = await import('data:text/javascript;base64,' + Buffer.from(src).toString('base64'));
// 文法課故意寫錯、要他選出來的那幾句，本來就要抓到
const MEANT = new Set("I'm agree.|She live in Japan.|She don't eat spicy food.|Do you have a umbrella?|Can I get some informations, please?|How to say this in English?|There have a lot of people.|I didn't bought anything.|I enjoy to read.|The train is more faster.".split('|'));
let bad = 0;
for (const t of all) if (!MEANT.has(t) && /\s/.test(t)) for (const [w, why] of slips(t, 9)) { bad++; if (bad < 60 || process.argv.includes('-v')) console.log('誤報', w, '｜', t.slice(0, 110), '｜', why.replace(/<[^>]+>/g, '')); }
const WRONG = `Although it was raining, but we went out.|Because I was tired, so I went to bed.|I very like this song.|There have many people in the park.|This one is more better.|We discussed about the plan.|I like to listen music.|She went to abroad last year.|I didn't went to school.|You must to finish it.|I I like it.|I exercise everyday.|I am agree with you.|In the other hand, it is cheap.|I look forward to see you.|I enjoy to cook.|Can you borrow me a pen?|My mom let me to go.|It made me to cry.|He don't know.|She like dogs.|My father work in a bank.|I am want to go home.|I have many homework.|He gave me many informations.|I spent two hours to clean my room.|I play computer every night.|Please close the light.|I went there in last week.|How to go to the station?|I was born in taiwan.|People is kind.|I ate a apple.|It took an year.`.split('|');
const miss = [...WRONG, ...MEANT].filter(t => !slips(t).length);
console.log(`對的句子 ${all.size} 句，誤報 ${bad} 個；寫錯的 ${WRONG.length + MEANT.size} 句，沒抓到 ${miss.length} 句`, miss.join(' ／ '));
process.exit(bad || miss.length ? 1 : 0);
