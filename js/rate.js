// 念完的結果：準不準、哪個音要改、聽自己的錄音跟示範比。畫面停在這裡，等他自己按。
import { $, $$, ico, esc, speak } from './ui.js';
import { st } from './store.js';
import { play } from './voice.js';
import { phones, tip } from './phones.js';

const L = () => st().lang, BAD = .3, SOSO = .6;
// 準確度 0～100。日文看每一拍裡最不像的那個音（一個音錯，那一拍就不對了），英文看每一個音的平均。沒有打分數是 null
export function points(pro) {
  if (!pro) return null;
  const u = pro.u.filter(Boolean);
  return Math.round(100 * (L() === 'ja' ? u.reduce((s, o) => s + o[0], 0) / u.length : pro.all));
}
// 每一塊大致都念到了嗎：分數高、可是中間有一個詞講成別的，不能算對
export function whole(x, cs, pro) {
  const p = phones(L(), x, cs), sum = [];
  p?.of.forEach((c, k) => { if (pro.u[k]) (sum[c] ||= []).push(pro.u[k][3]); });
  return !!p && sum.every(l => l.reduce((a, b) => a + b, 0) / l.length >= .5);
}
export const word = n => n >= 90 ? '很準' : n >= 75 ? '不錯' : n >= 60 ? '還可以更準' : '還不太準';
export const tone = n => n >= 75 ? 'g' : n >= 60 ? '' : 'no';

// 畫面上的每一拍（英文是每個單字）
const cells = box => box ? $$(L() === 'ja' ? (box.querySelector('.bt') ? '.bt i' : '.ro u') : box.querySelector('.one') ? '.one u' : '.cp .fo u', box) : [];
export const wipe = box => { cells(box).forEach(e => e.classList.remove('ok', 'so', 'no')); $$('.ms', box).forEach(e => e.classList.remove('ms')); };
// 念準的亮起來，沒念準的變紅
export function paint(box, pro) {
  const el = cells(box);
  wipe(box);
  if (!pro || el.length !== pro.u.length) return null;
  let bad = null;
  pro.u.forEach((o, k) => { if (!o) return; el[k].classList.add(o[0] < BAD ? 'no' : o[0] < SOSO ? 'so' : 'ok'); if (o[0] < SOSO && (!bad || o[0] < bad.o[0])) bad = { o, txt: el[k].textContent.replace(/[、。，．,.?!？！"]/g, '') }; });
  return bad;
}
export const advice = bad => bad ? tip(L(), bad.o[1], bad.o[2], bad.txt) : '';

// 左邊一圈是準確度，右邊一句話：好在哪、哪裡要改
export function card(n, ok, title, text) {
  const ring = n === null ? `<div class="ring ${ok ? 'done' : 'no'}">${ico(ok ? 'ok' : 'again')}</div>` : `<div class="ring ${tone(n)}" role="img" aria-label="準確度 ${n}%"><svg viewBox="0 0 84 84"><circle cx="42" cy="42" r="37"/><circle class="v" cx="42" cy="42" r="37" pathLength="100" stroke-dasharray="${n} 100"/></svg><b>${n}<i>%</i></b></div>`;
  return `<div class="sc">${ring}<div><b>${title}</b>${text ? `<p>${text}</p>` : ''}</div></div>`;
}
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
// 對話裡的小格：這一句幾分、聽自己的、聽示範
export function mini(b, x, r) {
  if (!r?.clip && !r?.pro) return;
  const n = points(r.pro);
  paint(b, r.pro);
  b.classList.add('rated');
  b.insertAdjacentHTML('beforeend', `<div class="mn">${n === null ? '' : `<b class="${tone(n)}">${n}%</b>`}${r.clip ? `<button data-h="me">${ico('play')}我念的</button>` : ''}<button data-h="ex">${ico('play')}示範</button></div>`);
  wire(b, x, r.clip);
}
export { esc };
