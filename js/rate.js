// 念完的結果：準不準、哪個音要改、聽自己的錄音跟示範比。畫面停在這裡，等他自己按。
import { $, $$, ico, esc, speak, sheet } from './ui.js';
import { st } from './store.js';
import { play } from './voice.js';
import { phones, tip } from './phones.js';
import { kanaOf, plain } from './match.js';

const L = () => st().lang, BAD = .3, SOSO = .6;
// 準確度 0～100。日文看每一拍裡最不像的那個音（一個音錯，那一拍就不對了），英文看每一個音的平均。沒有打分數是 null
export function points(pro) {
  if (!pro) return null;
  const u = pro.u.filter(Boolean);
  if (!u.length || (L() === 'en' && !Number.isFinite(pro.all))) return null;
  return Math.round(100 * (L() === 'ja' ? u.reduce((s, o) => s + o[0], 0) / u.length : pro.all));
}
// 每一塊大致都念到了嗎：分數高、可是中間有一個詞講成別的，不能算對
export function whole(x, cs, pro) {
  const p = phones(L(), x, cs), sum = [];
  p?.of.forEach((c, k) => { if (pro.u[k]) (sum[c] ||= []).push(pro.u[k][3]); });
  return !!p && sum.every(l => l.reduce((a, b) => a + b, 0) / l.length >= .5);
}
export const word = n => n >= 90 ? '很準' : n >= 75 ? '不錯' : n >= 60 ? '還可以更準' : '還不太準';
export const tone = n => n >= 75 ? 'g' : n >= 60 ? '' : 'unclear';

// 畫面上的每一拍（英文是每個單字）
const cells = box => box ? $$(L() === 'ja' ? (box.querySelector('.bt') ? '.bt i' : '.ro u') : box.querySelector('.one') ? '.one u' : '.cp .fo u', box) : [];
export const wipe = box => { cells(box).forEach(e => e.classList.remove('ok', 'so', 'unclear')); $$('.ms', box).forEach(e => e.classList.remove('ms')); };
// 念準的亮起來，沒念準的變紅
export function paint(box, pro, x, cs) {
  const el = cells(box);
  wipe(box);
  if (!pro || el.length !== pro.u.length) return null;
  let bad = null;
  pro.u.forEach((o, k) => { if (!o) return; el[k].classList.add(o[0] < BAD ? 'unclear' : o[0] < SOSO ? 'so' : 'ok'); if (o[0] < SOSO && (!bad || o[0] < bad.o[0])) bad = { o, k, txt: el[k].textContent.replace(/[、。，．,.?!？！"]/g, '') }; });
  if (bad && L() === 'ja' && x && cs) {
    // 這一拍的字用教材本身的假名。拼音和假名切不齊時只定位到詞，不亂指其中一個音。
    const of = phones('ja', x, cs)?.of, i = of?.[bad.k], c = cs[i];
    if (!c) return null;
    const word = plain('ja', c.j), kana = kanaOf(c.j);
    const beats = kana.match(/[ぁ-んァ-ヶ][ぁぃぅぇぉゃゅょァィゥェォャュョ]?[ッっー]*/g) || [];
    const unit = x.m?.flat()[bad.k]?.[2] || (beats.join('') === kana && beats.length === of.filter(v => v === i).length ? beats[bad.k - of.indexOf(i)] : '');
    bad.txt = unit || word;
    bad.where = unit && unit !== word ? `「${word}」的「${unit}」` : `「${word}」`;
  }
  return bad;
}
export const advice = bad => bad ? tip(L(), bad.o[1], bad.o[2], bad.txt) : '';

// 判定放最前面。發音估計另外說明，不把辨識信心當作答題分數。
export function card(ok, title, text, detail = '') {
  const kind = ok ? 'pass' : 'retry', icon = ok ? 'ok' : 'again';
  return `<div class="sc ${kind}" role="status"><div class="ring ${ok ? 'done' : 'unclear'}" aria-hidden="true">${ico(icon)}</div><div class="verdict"><b>${title}</b>${text ? `<p>${text}</p>` : ''}${detail}</div></div>`;
}
export function pronunciation(n, was, note, heard) {
  if (n === null) return '';
  const how = L() === 'ja' ? '日文每一拍取辨識最沒把握的那個音，再算平均。' : '英文把整句裡各個音的比對結果取平均。';
  const last = was != null && was !== n ? `<p class="note">上次的發音參考是 ${was}%。</p>` : '';
  return `<button class="whyScore" data-score>看發音參考 ${ico('next')}</button><template>
    <h2 class="pronounce">發音參考 ${n}%</h2>
    <p class="note">答對與否看句子。這個數字只估計發音相似度，口音、背景聲和收音都可能影響結果。</p>
    <p class="note">${how}語調和說話流暢度沒有算進去。</p>${last}
    ${heard ? `<p class="note">${heard}</p>` : ''}<p class="note">${esc(note) || '沒有特別需要重練的音。'}</p>
    <div class="stack"><button class="cta" data-close>回到這一句</button></div></template>`;
}
document.addEventListener('click', e => {
  const b = e.target.closest('[data-score]');
  if (b) sheet(b.nextElementSibling.innerHTML);
});

// 我念的、示範、放慢：按了就放，不會往下跳
const now = new WeakMap();
export const compare = clip => `<div class="cmp">${clip ? `<button data-h="me">${ico('play')}我念的</button>` : ''}<button data-h="ex">${ico('play')}示範</button><button data-h="slow">${ico('slow')}放慢</button></div>`;
export function wire(box, x, clip) { now.set(box, { x, clip }); }
document.addEventListener('click', async e => {
  const b = e.target.closest('[data-h]'), box = b?.closest('.rated'), o = box && now.get(box);
  if (!o) return;
  $$('[data-h].on').forEach(y => y.classList.remove('on'));
  b.classList.add('on');
  await (b.dataset.h === 'me' ? play(o.clip) : speak(o.x, { v: 0, rate: b.dataset.h === 'slow' ? .68 : 1, box: box.querySelector('.hl') || box }));
  b.classList.remove('on');
});
// 對話裡留著判定和自己的錄音，再念一次就重畫
export function mini(b, x, r) {
  const ok = r.q ? r.q.ok : r.lv, label = r.q ? ok ? '答對了' : '意思不同' : r.wrong ? '意思不同' : !ok ? '沒聽清楚' : r.lv === 2 ? '講對了' : '有對上';
  $('.mn', b)?.remove();
  paint(b, r.pro);
  b.classList.add('rated');
  b.insertAdjacentHTML('beforeend', `<div class="mn"><b class="${ok ? 'g' : 'unclear'}">${label}</b>${r.clip ? `<button data-h="me">${ico('play')}我念的</button>` : ''}</div>`);
  wire(b, x, r.clip);
}
export { esc };
