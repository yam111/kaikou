// 換頁。每一頁是一個函式 (root, 參數) → 離開時要收拾的函式（可不回傳）。
import { hush, closeSheet, hideTip } from './ui.js';
const V = {};
export const view = (n, f) => { V[n] = f; };
export const TABS = ['home', 'talk', 'review', 'pocket'];
let stack = [{ n: 'home', p: {} }], leave = null, onShow = null;
export const cur = () => stack[stack.length - 1];
export const whenShown = f => { onShow = f; };

function draw(keep) {
  const { n, p, y } = cur(), box = document.getElementById('view');
  leave?.();
  leave = null;
  hush();
  hideTip();
  const root = document.createElement('div');
  root.className = 'pg in';
  box.replaceChildren(root);
  leave = V[n](root, p) || null;
  box.scrollTop = keep ? y || 0 : 0;
  document.body.dataset.v = n;
  onShow?.(n);
}
const mark = () => { cur().y = document.getElementById('view').scrollTop; };
export function go(n, p = {}, o = {}) {
  closeSheet();
  if (TABS.includes(n)) {                                                // 切分頁：回到最外層
    const d = stack.length - 1;
    stack = [{ n, p }];
    if (d > 0) { skip = true; history.go(-d); }
    return draw();
  }
  if (o.replace) stack[stack.length - 1] = { n, p };
  else { mark(); stack.push({ n, p }); history.pushState({ i: stack.length }, ''); }
  draw();
}
let skip = false;
export function back() { if (stack.length > 1) history.back(); else go('home'); }
addEventListener('popstate', () => {
  if (skip) { skip = false; return; }
  if (closeSheet()) { history.pushState({ i: stack.length }, ''); return; }
  if (stack.length > 1) { stack.pop(); draw(true); }
});
export const redraw = () => { mark(); draw(true); };
