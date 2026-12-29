// 只取課文中已有的句子。每一格分別問「前面這個詞跟動作是什麼關係」或「做了沒有」。
import { C, esc, choose, answer, hearBtns, hush, shuffle } from './ui.js';
import { st } from './store.js';
import { rubyHtml } from './text.js';
import { plain } from './match.js';

const to = ['に', '這裡要說去哪裡。目的地接「に」。', '這個地方是移動的目的地，還是做事的場所？'];
const at = ['で', '說明動作發生在哪裡，場所接「で」。', '先找出做了什麼，再想動作發生在哪裡。'];
const object = ['を', '動作的對象後面用「を」，這個字念 o。', '這裡問的是看什麼、喝什麼或買什麼。'];
const past = ['ました', '這件事已經發生，用「ました」表示禮貌的過去肯定。', '這件事已經做了，留意時間和肯定、否定。'];
const habit = ['ます', '這裡說平常會做的事，禮貌的肯定說法用「ます」。', '這裡是在說平常的習慣。'];
export const sets = [
  ['去某地、人在某地、在某地做事', [
    [114, '温泉に行きたいです。', '你還沒出發，在說想去的地方。', [to]],
    [508, '家に猫がいます。', '你在介紹家裡養的寵物。', [['に', '貓在家裡。「に」標出貓所在的地方。', '這裡只說貓在哪裡，沒有說牠做了什麼。']]],
    [507, '家で映画を見ます。', '朋友問你平常在家做什麼。', [at, object]],
    [516, 'ホテルで働いています。', '你在介紹自己的工作地點。', [at]]
  ]],
  ['平常做、不做、已經做了', [
    [505, '毎日コーヒーを飲みます。', '說說你每天的習慣。', [object, habit]],
    [116, 'お肉は食べません。', '你要說自己平常不吃肉。', [['ません', '這裡是平常不吃，用「ません」表示禮貌的否定。', '你要表達不吃這件事，沒有在回顧昨天。']]],
    [115, '昨日、京都に行きました。', '朋友問你昨天去了哪裡。', [to, past]],
    [115, 'お土産を買いました。', '你從旅行回來，告訴家人已經買了什麼。', [object, past]]
  ]],
  ['時間、交通方式、總價和購物', [
    [119, '七時に会いましょう。', '你們要約一個確切的時刻見面。', [['に', '「に」標出約好的時間點，這裡是七點。', '看看前面說的是幾點，還是做了什麼。']]],
    [507, '電車で行きます。', '對方問你打算搭什麼去。', [['で', '「で」放在交通工具後面，說明怎麼去。', '電車是用來移動的工具，目的地另有其處。']]],
    [105, '全部でいくらですか。', '你要結帳，想知道合計金額。', [['で', '「全部で」（zenbu de）把幾樣東西合在一起算。', '你要問的是全部加起來的價格。']]],
    [507, 'コンビニで買いました。', '朋友想知道你上次在哪裡買的。', [at, past]]
  ]]
];

const sound = { に: 'ni', で: 'de', を: 'o', ます: 'masu', ました: 'mashita', ません: 'masen' };
const ends = ['ます', 'ました', 'ません'];
const wrong = {
  に: '「に」常指去向、所在位置或時間點。', で: '「で」常說做事的場所或使用的工具。', を: '「を」常接動作的對象。',
  ます: '「ます」可說習慣或接下來要做的事。', ました: '「ました」說過去做了。', ません: '「ません」表示不做。'
};

export function gapStep([no, text, cue, slots]) {
  const x = C().zby[no]?.steps.find(s => s.t && s.a && ['join', 'swap'].includes(s.k) && plain('ja', s.t) === text);
  if (!x) return null;
  return { k: 'gapJa', no, cue, slots, items: [x] };
}
export const lessonGap = no => st().lang === 'ja' && sets.flatMap(a => a[1]).find(t => t[0] === no);

// 逐詞遮住日文和對應的讀音，避免靠拼音看到答案。複合動詞只遮要練的尾巴。
export function gaps(x, slots, i) {
  const ws = x.t.split(' '), rs = x.r.split(' ');
  let n = 0;
  ws.forEach((w, j) => {
    const key = slots[n]?.[0];
    if (!key || !w.replace(/[、。？！]/g, '').endsWith(key)) return;
    if (n >= i) {
      ws[j] = w.replace(key, n === i ? '＿' : '…');
      rs[j] = rs[j].replace(new RegExp(sound[key] + '(?=[.,?]?$)'), n === i ? '＿' : '…');
    }
    n++;
  });
  return [ws.map(rubyHtml).join(''), rs.join(' '), n];
}

export async function fill(box, s, scr) {
  const x = s.items[0];
  let clean = true;
  for (let i = 0; i < s.slots.length; i++) {
    const [key, why, clue] = s.slots[i], [ja, ro] = gaps(x, s.slots, i);
    const choices = shuffle(ends.includes(key) ? ends : ['に', 'で', 'を']);
    const head = `<p class="note">${esc(s.cue)}</p><h2>${esc(x.zh)}</h2>`;
    const line = (t, r) => `<div class="gapLine"><b lang="ja">${t}</b>${st().set.roma ? `<small>${esc(r)}</small>` : ''}</div>`;
    const pick = choices.map(a => `<button lang="ja" data-a="${a === key ? 'ok' : a}">${a}${st().set.roma ? `<small>${sound[a]}</small>` : ''}</button>`);
    const d = scr(box, `填入畫線處　${i + 1}／${s.slots.length}`, `${head}${line(ja, ro)}<div class="pick gapPick">${pick.join('')}</div><p class="useReply" role="status"></p>`,
      '<div class="useLinks"><button class="lk" data-a="show">看這一格</button><button class="lk" data-a="skip">先跳過</button></div>', 'useStep');
    window.__ok = 'ok';
    let showed = false;
    for (;;) {
      const a = await choose(d);
      if (a === null) return null;
      if (a === 'skip') return 'skip';
      if (a === 'ok') break;
      clean = false;
      if (a === 'show') { showed = true; break; }
      answer(d, false, '這裡再想一下');
      d.querySelector(`[data-a="${a}"]`).classList.add('nope');
      d.querySelector('.useReply').textContent = wrong[a] + clue;
    }
    const last = i + 1 === s.slots.length, [filled, reading] = gaps(x, s.slots, i + 1);
    const e = scr(box, '', `${head}${line(filled, reading)}<p class="frameNote">${esc(why)}</p>${last ? hearBtns(x) : ''}`,
      `<div class="stack"><button class="cta" data-a="next">${last ? '繼續' : '填下一格'}</button></div>`, 'useStep');
    if (showed) e.querySelector('.tag').textContent = '這一格的用法';
    else answer(e, true, '填對了');
    if (await choose(e) === null) return null;
    hush();
  }
  return clean ? 'ok' : 'miss';
}
