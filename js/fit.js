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
function fit(d) {
  const m = $('.mid', d), g = m && $('.gd.im', m);
  if (!m || $('.stick', d)) return;
  const y = m.scrollTop;
  d.classList.remove('tight');
  g?.style.removeProperty('--im');
  shrink(m);
  if (over(m) > 1) { g?.style.removeProperty('--im'); d.classList.add('tight'); shrink(m); }
  m.scrollTop = y;
  more(d);
}
// 換頁、底下的按鈕換了、網址列收起來、手機轉向：都重新量一次
export function watch(view) {
  const all = () => $$('.scr', view).forEach(fit);
  new MutationObserver(all).observe(view, { childList: true, subtree: true });
  view.addEventListener('scroll', e => { const d = e.target.closest?.('.scr'); if (d && e.target.classList.contains('mid')) more(d); }, { capture: true, passive: true });
  addEventListener('resize', all);
  document.fonts?.ready.then(all);
}
