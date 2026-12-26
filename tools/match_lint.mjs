// 課程檢查：用 App 的比對程式跑每一句示範句。從 stdin 收一關的 JSON，輸出錯誤清單。
import { judge, pick, hit, plain, kanaOf, repair, setLexicon } from '../js/match.js';
let raw = '';
for await (const c of process.stdin) raw += c;
const d = JSON.parse(raw), L = d.lang, err = [];
const strip = p => p.replace(/^\^/, '');
setLexicon({});
for (const sk of d.say) {
  for (const s of sk.s) {
    const text = plain(L, s.t);
    if (!hit(L, sk.corep, text)) err.push(`第 ${s.ln} 行：核心詞「${sk.core}」對不到這句：${text}`);
    if (judge(L, s.t, sk.corep, text).level !== 2) err.push(`第 ${s.ln} 行：照著念也比不過：${text}`);
    if (!s.t.includes('<')) err.push(`第 ${s.ln} 行：沒有用 <> 標出可以換的那一塊：${text}`);
    for (const o of sk.s) if (o.ln > s.ln && judge(L, s.t, sk.corep, plain(L, o.t)).level > 0 && judge(L, o.t, sk.corep, text).level > 0) err.push(`第 ${s.ln}、${o.ln} 行：「${text}」和「${plain(L, o.t)}」互相分不出來，換字的 <> 要標在真正不同的地方`);
  }
}
// 講清楚：每一點只能對到自己，不然講了這一點，別點也跟著打勾
for (const x of d.tell?.pts || []) {
  for (const text of L === 'ja' ? [plain(L, x.t), kanaOf(x.t)] : [plain(L, x.t)]) {
    if (!hit(L, x.p, text)) err.push(`第 ${x.ln} 行：判斷「${x.pat}」對不到自己這句：${text}`);
    for (const o of d.tell.pts) if (o !== x && hit(L, o.p, text)) err.push(`第 ${x.ln} 行：講「${text}」會把「${o.o}」也打勾，把第 ${o.ln} 行的判斷寫得更清楚`);
  }
}
for (const t of d.sim.turns) {
  for (const a of t.ans) {
    const text = plain(L, a.t), r = pick(L, t, text);
    if (!r) err.push(`第 ${a.ln} 行：回合 ${t.id} 的判斷「${a.pat}」對不到自己的示範句：${text}`);
    else if (r.a !== a) err.push(`第 ${a.ln} 行：回合 ${t.id} 講「${text}」會先被「${r.a.k}」攔走，把判斷寫得更清楚或把 ${a.k} 排到前面`);
    if (L === 'ja' && r && r.a === a) { const q = pick(L, t, kanaOf(a.t)); if (!q || q.a !== a) err.push(`第 ${a.ln} 行：手機只給假名時「${kanaOf(a.t)}」${q ? `會被「${q.a.k}」攔走` : '對不到'}，判斷裡的漢字補上讀音，例：三十分[さんじゅっぷん]`); }
    if (!(d.no > 200) && !t.flag.includes('r') && repair(L, text)) err.push(`第 ${a.ln} 行：「${text}」會被當成聽不懂的求救句；這一回合就是要練求救句的話，在 # 那行加 r`);
    if (L === 'ja') for (const g of a.p) for (const p of g) if (['はい', 'いえ', 'うん', 'ええ', 'いや', 'の', 'に', 'は'].includes(p)) err.push(`第 ${a.ln} 行：「${p}」太短會誤判，寫成 ^${p}（句首才算）`);
  }
}
// s 回合：這件事他前面自己講過就跳過不問。前面隨便一句就對得到的話，沒講也會被跳過。⚠ 開頭的只是提醒
// 只提醒順序上真的會先發生的：o 有沒有可能排在 t 前面
const main = d.sim.turns.filter(t => !/[!?]/.test(t.flag)), at = t => main.indexOf(t);
const early = (o, t) => {
  if (o.after?.includes(t.id) || t.before?.includes(o.id)) return false;
  const i = at(o), j = at(t), free = (a, b) => main.slice(a, b + 1).every(x => x.flag.includes('*'));      // 連續的 * 會打亂順序
  if (i >= 0 && j >= 0) return i < j || free(j, i);
  if (j >= 0 && o.after?.some(id => { const k = main.findIndex(x => x.id === id); return k >= j && !free(j, k); })) return false;
  return true;
};
for (const t of d.sim.turns.filter(t => t.flag.includes('s'))) {
  for (const a of t.ans) {
    if (/(^|[/+\s])[\^*]/.test(a.pat)) err.push(`第 ${a.ln} 行：回合 ${t.id} 有 s 旗標，判斷「${a.pat}」不能用 ^ 和 *，前面隨便講一句就會被跳過`);
    for (const o of d.sim.turns) if (o !== t && early(o, t)) for (const b of o.ans) if (hit(L, a.p, plain(L, b.t))) err.push(`⚠第 ${b.ln} 行：回合 ${o.id} 講「${plain(L, b.t)}」之後，回合 ${t.id} 會當作講過了、跳過不問。真的已經講到才對`);
  }
  if (d.tell && !d.tell.pts.some(x => t.ans.some(a => hit(L, a.p, plain(L, x.t))))) err.push(`⚠第 ${t.ln} 行：回合 ${t.id} 有 s 旗標，可是「講清楚」裡沒有一點對得到它，永遠不會跳過`);
}
process.stdout.write(JSON.stringify([...new Set(err)]));
