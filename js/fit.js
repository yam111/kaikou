// 每一個畫面都要裝得下：手機高度不一樣（Safari 開的還會被網址列吃掉一截），底下的按鈕不能把字擋掉。
// 裝不下就一步一步縮：底下留的空白先讓出來（app.css 的 .foot）→ 格子裡的圖縮小 → 字和間距縮小。
// 還是裝不下（很小的手機、很長的句子）才用捲的，下緣淡掉，寫「往下滑，還有」。
import { $, $$ } from './ui.js';

const MIN = 40;                                                            // 格子裡的圖最小到這麼高，再小就看不出是什麼
const over = m => m.scrollHeight - m.clientHeight;
// 圖縮小：超出多少，平均分給每一排
function shrink(m) {
  const g = $('.gd.im', m), ex = over(m);
  if (!g || ex < 2) return;
  const rows = new Set($$('.gc', g).map(e => e.offsetTop)).size;
  g.style.setProperty('--im', Math.max(MIN, Math.floor($('.ill', g).offsetHeight - ex / rows)) + 'px');
}
const more = d => { const m = $('.mid', d); d.classList.toggle('more', over(m) - m.scrollTop > 6); };
// 對話裡用點的排很長的句子、螢幕又矮：對方說的話快被擠掉了，用掉的塊就不留位子（排完這一句之前都這樣，不然會跳來跳去）
function slim(d, c, keep) {
  const was = d.classList.contains('slim');
  d.classList.toggle('slim', false);
  if ($('.bank', d) && (keep && was || c.clientHeight < 76)) d.classList.add('slim');
}
function fit(d, keep) {
  const m = $('.mid', d), g = m && $('.gd.im', m), c = $('.chat', d);
  if (c) slim(d, c, keep);
  if (!m || $('.stick', d)) return;
  if (d.classList.contains('held')) {                                      // 讀故事點了一個字、打開中文：下面多一排，圖和字都不要跟著變（下面的 hold）
    if (keep) return more(d);
    d.classList.remove('held');                                            // 手機轉向：重新排
    $('.ill', m)?.style.removeProperty('flex');
  }
  const y = m.scrollTop;
  d.classList.remove('tight');
  g?.style.removeProperty('--im');
  shrink(m);
  if (over(m) > 1) { g?.style.removeProperty('--im'); d.classList.add('tight'); shrink(m); }
  m.scrollTop = y;
  more(d);
}
// 把現在的大小定住
export function hold(d) {
  const g = $('.mid .ill', d);
  if (g && !d.classList.contains('held')) g.style.flex = `0 0 ${g.offsetHeight}px`;
  d.classList.add('held');
}
// 換頁、底下的按鈕換了、網址列收起來、手機轉向：都重新量一次
export function watch(view) {
  const all = keep => $$('.scr', view).forEach(d => fit(d, keep));
  new MutationObserver(() => all(true)).observe(view, { childList: true, subtree: true });
  view.addEventListener('scroll', e => { const d = e.target.closest?.('.scr'); if (d && e.target.classList.contains('mid')) more(d); }, { capture: true, passive: true });
  addEventListener('resize', () => all());
  document.fonts?.ready.then(() => all(true));
}
