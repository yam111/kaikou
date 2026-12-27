// 看得懂假名：不看羅馬拼音也念得出來。一組十個左右：先看一看（從哪個漢字變來的）→ 看字選念法、聽聲音選字、看一個詞選意思。
// 記在 my().kn：每個假名連續對幾次，兩次以上就算認得；錯了歸零，下次先出來。
import { $, C, ico, head, esc, choose, speak, shuffle, wait, url } from './ui.js';
import { st, my, save } from './store.js';
import { view, go, back } from './nav.js';
import { bare } from './text.js';
import { kanaOf } from './match.js';
import { play, preload } from './voice.js';
import { scr, setTag, setFoot, expect } from './lesson.js';
import { setKana } from './exam.js';

const kata = s => s.replace(/[ぁ-ゖ]/g, c => String.fromCharCode(c.charCodeAt(0) + 0x60)), hira = s => s.replace(/[ァ-ヶ]/g, c => String.fromCharCode(c.charCodeAt(0) - 0x60));
const cut = s => s.match(/.[ゃゅょャュョ]?/gu) || [];
// 從哪個漢字變來的
const ORI = Object.fromEntries('あ安い以う宇え衣お於か加き幾く久け計こ己さ左し之す寸せ世そ曽た太ち知つ川て天と止な奈に仁ぬ奴ね祢の乃は波ひ比ふ不へ部ほ保ま末み美む武め女も毛や也ゆ由よ与ら良り利る留れ礼ろ呂わ和を遠ん无ア阿イ伊ウ宇エ江オ於カ加キ幾ク久ケ介コ己サ散シ之ス須セ世ソ曽タ多チ千ツ川テ天ト止ナ奈ニ仁ヌ奴ネ祢ノ乃ハ八ヒ比フ不ヘ部ホ保マ末ミ三ム牟メ女モ毛ヤ也ユ由ヨ與ラ良リ利ル流レ礼ロ呂ワ和ヲ乎ン尓'.match(/../gu).map(x => [x[0], x[1]]));
// 長得像、容易看錯的
const LIKE = 'あお めぬ ねれわ るろ さきち はほ まも いり こに けは つし うら たな くへ そて すむ のめ ゆわ やか シツ ソンノリ クケタワ ウワフ アマ テチラ コユロ ルレ ヌスメ ナメ セヤ ニエ ミシ オホ ヒセ ヲフ ムマ サセ カヤ ハヘ トイ'.split(' ');
const ROWS = [
  ['あ、か 行', 'あいうえおかきくけこ'], ['さ、た 行', 'さしすせそたちつてと'], ['な、は 行', 'なにぬねのはひふへほ'], ['ま、や、ら、わ 行', 'まみむめもやゆよらりるれろわをん'],
  ['濁音：右上多兩點', 'がぎぐげござじずぜぞだぢづでど', '右上角多兩點，聲音就變重：か ka → が ga、さ sa → ざ za、た ta → だ da。'],
  ['兩點和一個圈', 'ばびぶべぼぱぴぷぺぽ', 'は 行有兩種：兩點是 b（ば ba），一個圈是 p（ぱ pa）。'],
  ['小的 ゃゅょ：兩個字念成一個音', 'きゃきゅきょしゃしゅしょちゃちゅちょにゃにゅにょひゃひゅひょみゃみゅみょりゃりゅりょぎゃぎゅぎょじゃじゅじょびゃびゅびょぴゃぴゅぴょ', '後面的 ゃゅょ 寫得比較小，跟前面那個字黏在一起念成一個音：き＋ゃ＝きゃ kya。'],
];
export const SETS = [0, 1].flatMap(k => ROWS.map(([t, s, tip], i) => ({ id: k * 10 + i, k, t: k ? kata(t) : t, cs: cut(k ? kata(s) : s), tip: tip && (k ? kata(tip) : tip) })));
const kn = () => (my().kn ||= {}), knows = c => (kn()[c] || 0) >= 2, K = c => C().kana[hira(c)] || {};
const done = s => s.cs.filter(knows).length;
const BASE = [0, 1].map(k => SETS.filter(s => s.k === k).flatMap(s => s.cs));
setKana(() => { const [a, b] = BASE.map(cs => cs.filter(knows).length); return a + b ? `平假名認得 ${a}／${BASE[0].length}，片假名 ${b}／${BASE[1].length}` : '考卷上沒有羅馬拼音，先練到看字就念得出來'; });

view('kanas', root => {
  const nx = SETS.find(s => done(s) < s.cs.length);
  root.innerHTML = head('看得懂假名') + `<p class="secp mn">考卷、小說、招牌上都沒有羅馬拼音。一組一組練，練到看字就念得出來。</p>
    ${nx ? `<button class="cta" data-i="${nx.id}">${done(nx) ? '接著練' : '練'}${nx.k ? '片假名' : '平假名'}：${esc(nx.t)}</button>` : ''}
    ${['平假名', '片假名'].map((t, k) => `<h2 class="sec">${t}<i>${BASE[k].filter(knows).length}／${BASE[k].length}</i></h2>${k ? '<p class="secp">外來的字用片假名寫，念法跟平假名一樣：ア 和 あ 都念 a。</p>' : ''}<div class="path kas">${SETS.filter(s => s.k === k).map(s => { const n = done(s), ok = n === s.cs.length; return `<button data-i="${s.id}" class="${ok ? 'ok' : s === nx ? 'now' : ''}"><i>${ok ? ico('ok') : ''}</i><span><b>${esc(s.t)}</b><small lang="ja">${s.cs.slice(0, 15).map(c => `<u class="${knows(c) ? 'y' : ''}">${c}</u>`).join('')}${s.cs.length > 15 ? '…' : ''}</small></span></button>`; }).join('')}</div>`).join('')}
    <button class="row1" data-all style="margin-top:20px"><span><b>五十音表</b><small>全部排在一起，點一個就念給你聽</small></span>${ico('next')}</button>`;
  root.onclick = e => { const b = e.target.closest('button'); if (b?.dataset.i) go('kanab', { i: +b.dataset.i }); else if (b?.hasAttribute('data-all')) go('kana'); };
});

// 會念的詞：看得到摸得到的那 581 個，加上上課教過的。只挑這一組以前的假名拼得出來的
let W = null;
function wordsFor(s) {
  W ||= [...new Map((C().things || []).map(x => ({ t: bare('ja', x.t), k: kanaOf(x.t).replace(/\s/g, ''), zh: x.zh, r: x.r, a: x.a })).filter(x => x.k.length > 1 && x.k.length < 7).map(x => [x.k, x])).values()];
  const pre = new Set(SETS.filter(y => y.k === s.k && y.id <= s.id).flatMap(y => y.cs)), own = new Set(s.cs), ok = s.k ? /^[ァ-ヶー]+$/ : /^[ぁ-ゖー]+$/;
  return W.map(x => ({ ...x, k: s.k ? x.t : hira(x.k) })).filter(x => ok.test(x.k) && (s.k || !/[ァ-ヶー]/.test(x.t))).filter(x => { const cs = cut(x.k).filter(c => !/[っッー]/.test(c)); return cs.every(c => pre.has(c)) && cs.some(c => own.has(c)); });
}
// 選錯的那三個：先放長得像的，再放同一組的
function near(c, s) {
  const L = LIKE.filter(g => g.includes(c[0])).flatMap(g => [...g]).filter(x => x !== c[0]).map(x => x + c.slice(1)), r = K(c).r, u = [...new Set([...shuffle(L), ...shuffle(s.cs)])].filter(x => x !== c && K(x).r && K(x).r !== r);
  const seen = new Set();
  return u.filter(x => !seen.has(K(x).r) && seen.add(K(x).r)).slice(0, 3);
}

view('kanab', (root, { i }) => {
  const s = SETS.find(x => x.id === i), bar = n => `<div class="hd"><button class="ic" data-back aria-label="離開">${ico('x')}</button><div class="bar"><i style="width:${n}%"></i></div><span class="ic"></span></div>`;
  root.classList.add('full', 'ls');
  (async () => {
    // 先看一看
    root.innerHTML = bar(0) + '<div class="box"></div>';
    const big = s.cs.length > 15, d = scr($('.box', root), big ? '先看一看，點一個就念給你聽' : '先看一看，點一個就念給你聽', `${s.tip ? `<p class="note first">${esc(s.tip)}</p>` : `<p class="note">${s.k ? '片假名是從漢字拿一部分出來的' : '平假名是從漢字變來的'}，下面寫的就是那個漢字。</p>`}<div class="kag${big ? ' sm' : ''}">${s.cs.map(c => `<button data-c="${c}" class="${knows(c) ? 'y' : ''}"><b lang="ja">${c}</b><small>${K(c).r || ''}</small>${!s.tip && ORI[c] ? `<em>${ORI[c]}</em>` : ''}</button>`).join('')}</div>`, `<div class="stack"><button class="cta" data-a="go">看好了，考考我</button></div>`, 'exam');
    preload(s.cs.slice(0, 12).map(c => url(K(c).a)));
    d.addEventListener('click', e => { const b = e.target.closest('[data-c]'); if (b) { play(url(K(b.dataset.c).a)); b.classList.add('at'); wait(500).then(() => b.classList.remove('at')); } });
    if (await choose(d) === null) return;
    // 出題：還不認得的先來，每個假名看字、聽聲音輪流；最後再看幾個詞
    const need = [...shuffle(s.cs.filter(c => !knows(c))), ...shuffle(s.cs.filter(knows))].slice(0, 9), ws = shuffle(wordsFor(s)).slice(0, 4), miss = new Set();
    const Q = [...need.map((c, n) => ({ k: n % 3 === 2 ? 'ear' : 'see', c })), ...ws.map(w => ({ k: 'word', w }))];
    let right = 0, total = 0;
    for (let n = 0; n < Q.length; n++) {
      const q = Q[n], r = await quiz($('.box', root), q);
      $('.bar i', root).style.width = `${100 * (n + 1) / Q.length}%`;
      if (r === null) return;
      if (q.again) continue;
      total++;
      if (r) right++; else if (q.c) { miss.add(q.c); Q.splice(Math.min(Q.length, n + 4), 0, { ...q, k: 'see', again: true }); }      // 錯的隔幾題再考一次
    }
    const nx = SETS[SETS.indexOf(s) + 1], n = done(s);
    root.innerHTML = bar(100) + `<div class="scr in"><div class="res"><div class="kou on"></div><h1>${right === total ? `${total} 題全對` : `${total} 題，對了 ${right} 題`}</h1><p>這一組認得 ${n}／${s.cs.length} 個。${n < s.cs.length ? '同一個對兩次才算認得，再練一次就更穩。' : '全部認得了。'}</p></div>
      ${miss.size ? `<h2 class="sec">這幾個再看一眼</h2><div class="kag">${[...miss].map(c => `<button data-c="${c}"><b lang="ja">${c}</b><small>${K(c).r}</small>${ORI[c] ? `<em>${ORI[c]}</em>` : ''}</button>`).join('')}</div>` : ''}
      <div class="foot stick"><div class="stack"><button class="cta" data-a="${n < s.cs.length ? 'more' : 'next'}">${n < s.cs.length ? '再練一次' : nx ? `下一組：${esc(nx.t)}` : '回去'}</button>${n < s.cs.length && nx ? `<button class="sub" data-a="next">下一組：${esc(nx.t)}</button>` : ''}<button class="lk" data-a="up">先到這裡</button></div></div></div>`;
    root.addEventListener('click', e => { const b = e.target.closest('[data-c]'); if (b) play(url(K(b.dataset.c).a)); });
    const a = await choose(root);
    if (a === 'more') go('kanab', { i }, { replace: true }); else if (a === 'next' && nx) go('kanab', { i: nx.id }, { replace: true }); else if (a) back();
  })();

  async function quiz(box, q) {
    const see = q.k === 'see', word = q.k === 'word', ans = word ? q.w.zh : q.c;
    const o = shuffle(word ? [q.w, ...shuffle(wordsFor(s).filter(x => x.zh !== q.w.zh && x.k !== q.w.k)).slice(0, 3)] : [q.c, ...near(q.c, s)]);
    expect(String(o.findIndex(x => word ? x === q.w : x === q.c)));
    const d = scr(box, word ? '這是什麼？' : see ? '這個念什麼？' : '聽到的是哪一個？', `${q.k === 'ear' ? `<button class="wave" data-re aria-label="再放一次">${ico('play')}</button>` : `<p class="kbig${word ? ' w' : ''}" lang="ja" style="--n:${word ? q.w.k.length : 1}">${word ? q.w.k : q.c}</p>`}<div class="opts two ka">${o.map((x, j) => `<button data-a="${j}">${word ? esc(x.zh) : see ? K(x).r : `<b lang="ja">${x}</b>`}</button>`).join('')}</div><p class="note kw"></p>`, '<div class="stack"><button class="lk" data-a="skip">跳過</button></div>', 'exam');
    const say = () => word ? speak({ a: q.w.a }, { v: 0 }) : play(url(K(q.c).a), { rate: st().set.rate });
    if (q.k === 'ear') { $('.wave', d).onclick = say; wait(300).then(() => { if (d.isConnected) say(); }); }
    const a = await choose(d);
    if (a === null) return null;
    const x = o[+a], ok = word ? x === q.w : x === q.c, bs = [...d.querySelectorAll('.ka button')];
    bs.forEach((b, j) => { b.disabled = true; b.className = (word ? o[j] === q.w : o[j] === q.c) ? 'yes' : j === +a ? 'nope' : ''; });
    if (!word) { kn()[q.c] = ok ? (q.again ? 1 : (kn()[q.c] || 0) + 1) : 0; } else if (ok) cut(q.w.k).forEach(c => { if (K(c).r && !/[っッー]/.test(c)) kn()[c] = Math.max(1, kn()[c] || 0); });
    save();
    setTag(d, ok ? '對了' : a === 'skip' ? '是這個' : '不是這個', ok ? 'g' : '');
    $('.kw', d).innerHTML = word ? `<b lang="ja">${q.w.k}</b>　${esc(q.w.r)}　${esc(ans)}` : `<b lang="ja">${q.c}</b> 念 ${K(q.c).r}${!ok && x && K(x).r ? `，<b lang="ja">${x}</b> 念 ${K(x).r}` : ''}`;
    setFoot(d, '<div class="stack"><button class="cta" data-a="next">下一個</button></div>');
    say();
    return await choose(d) === null ? null : ok;
  }
});
