# 讀故事：每一話從封面走到讀完，再把故事講一遍。
#   python test/story.py ja|en[:601-603] [quiet]      quiet＝講一遍的時候不出聲（用點的排）
# 看這些：
#   每一頁、每一題的每個字，點下去都有中文，中文不會跑到畫面外面，下面那條寫的是同一句的中文
#   念完停在那一頁，不自己翻頁；選錯了找得出故事裡那一句；選對了停住
#   上一頁、下一頁、讀到一半離開再回來、讀完的記錄、講過的句子排進複習
#   每種手機大小都裝得下，標點不會自己掉到下一行開頭
import collections, re, sys
QUIET = 'quiet' in sys.argv
from shot import App
from fit import SIZES
from walk import EAR, FAST, RATE, walk
sys.stdout.reconfigure(encoding='utf-8')
LOOK = """() => new Promise(ok => requestAnimationFrame(() => requestAnimationFrame(() => {
  const d = document.querySelector('.ls .scr') || document.querySelector('.pg'), R = e => e.getBoundingClientRect(), out = [], see = e => e.offsetParent && R(e).width;
  const stick = d.querySelector('.stick'), m = d.querySelector('.mid'), f = d.querySelector('.foot');
  if (m && f && !stick) {
    const over = Math.round(m.scrollHeight - m.clientHeight);
    if (over > 6) out.push([d.classList.contains('more') || over - m.scrollTop <= 6 ? '要捲' : '切掉', over]);
    if (R(f).bottom > innerHeight + 1) out.push(['底部掉出畫面', Math.round(R(f).bottom - innerHeight)]);
    if (R(f).top < R(m).bottom - 1) out.push(['底部蓋到中間', Math.round(R(m).bottom - R(f).top)]);
    if (d.classList.contains('tale') && m.clientHeight < innerHeight * (innerHeight < 500 ? .34 : .4)) out.push(['故事只剩', m.clientHeight]);
  }
  const wide = [...d.querySelectorAll('*')].find(e => { const r = R(e); return r.width && (r.right > innerWidth + 1 || r.left < -1); });
  if (wide) out.push(['左右超出', wide.className || wide.tagName]);
  const cut = [...d.querySelectorAll('button:not(.ns),.slip,.keep,.proof,.pick1 p')].find(e => see(e) && (e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 1));
  if (cut) out.push(['裝不下字', cut.innerText.replace(/\\s+/g, ' ')]);
  const low = [...d.querySelectorAll('.foot button')].find(e => see(e) && (R(e).height < 38 || (!stick && R(e).bottom > innerHeight + 1)));
  if (low) out.push(['按不到', low.innerText]);
  // 標點自己掉到下一行開頭
  const blk = new Map(), w = document.createTreeWalker(d, NodeFilter.SHOW_TEXT);
  for (let n; n = w.nextNode();) {
    const p = n.parentElement;
    if (!n.data.trim() || !see(p) || p.closest('rt')) continue;
    let b = p;
    while (/^inline/.test(getComputedStyle(b).display) || b.tagName === 'RUBY') b = b.parentElement;
    if (!blk.has(b)) blk.set(b, []);
    blk.get(b).push(n);
  }
  for (const ns of blk.values()) {
    let was = null;
    for (const n of ns) for (let i = 0; i < n.data.length; i++) {
      if (/\\s/.test(n.data[i])) continue;
      const bad = /[，。、！？；：」』）,.!?]/.test(n.data[i]);
      if (!bad && !/[，。、！？；：」』）,.!?]/.test(n.data[i + 1] || ',')) { was = null; continue; }
      const r = document.createRange();
      r.setStart(n, i); r.setEnd(n, i + 1);
      const c = r.getBoundingClientRect();
      if (bad && was && c.width && c.top > was.top + was.height * .6 && c.left < was.left && !document.elementFromPoint(c.left - 9, (c.top + c.bottom) / 2)?.closest('.bl,.ns')) { out.push(['標點掉到下一行', n.data.slice(Math.max(0, i - 8), i + 2)]); break; }
      was = c.width ? c : was;
    }
  }
  ok([(d.querySelector('.tag,h1')?.innerText || '').replace(/\\s+/g, ' '), out]);
})))"""
# 點每一個字：沒有中文的、跑到畫面外面的、下面那條寫錯句子的
TAP = """(pick) => {
  const d = document.querySelector('.ls .scr'), tip = document.querySelector('#tip'), bad = [];
  let n = 0;
  for (const w of d.querySelectorAll('.fo .w')) {
    if (w.closest('[data-a]')) continue;                                   // 選項裡的字不查
    const ln = w.closest('.ln');
    document.body.click();                                                 // 先收起來：同一塊再點一次是關掉
    w.scrollIntoView({ block: 'center' });
    w.click();
    n++;
    const b = tip.querySelector('b')?.innerText || '', z = tip.classList.contains('on') ? tip.innerText.replace(b, '').trim() : '', r = tip.getBoundingClientRect();
    if (!z) bad.push('沒有中文：' + w.innerText);
    else if (r.left < 0 || r.right > innerWidth + 1 || r.top < 0 || r.bottom > innerHeight) bad.push('中文跑出去：' + w.innerText);
    if (!w.dataset.z) bad.push('沒有查好：' + w.innerText);
    if (pick && document.querySelector('.pick1 p')?.innerText.trim() !== ln.querySelector('.zh')?.textContent.trim()) bad.push('下面寫的不是這一句：' + ln.innerText);
  }
  return [n, bad];
}"""


def ep(no):
    """故事 601～612 叫「話」，文章 613～624 叫「篇」，都從 1 數起"""
    return (no - 612, '篇') if no > 612 else (no - 600, '話')


def main():
    tot, bad, roll = 0, collections.Counter(), collections.Counter()
    for arg in [x for x in sys.argv[1:] if x != 'quiet'] or ['ja', 'en']:
        lang, _, part = arg.partition(':')
        lo, _, hi = (part or '601-699').partition('-')
        a = App(lang, ear=FAST + EAR + RATE, state={'v': 1, 'lang': lang, 'set': {'zi': True, 'quiet': QUIET}, 'seen': {'hi': 1, 'how': 1, 'mic': 1}})
        p, at, seen = a.p, '', set()
        p.evaluate("document.head.insertAdjacentHTML('beforeend','<style>*{animation-duration:.01s!important;transition:none!important;scroll-behavior:auto!important}</style>')")

        def no_(what, x=''):
            bad[what] += 1
            n = 'story_%s_%d' % (at.replace(' ', ''), sum(bad.values()))
            a.shot(n)
            print('✗', at, what, x, n, flush=True)

        def look():
            nonlocal tot
            tot += 1
            for w, h in SIZES:
                p.set_viewport_size({'width': w, 'height': h})
                t, out = p.evaluate(LOOK)
                for k, v in out:
                    if k == '要捲':
                        roll['%dx%d' % (w, h)] += 1
                    elif (at, t, k, w, h) not in seen:
                        seen.add((at, t, k, w, h))
                        no_('%dx%d %s' % (w, h, k), '%s｜%s' % (v, t))
            p.set_viewport_size({'width': SIZES[0][0], 'height': SIZES[0][1]})

        def tap(sel, ms=420):
            p.locator(sel).first.tap(timeout=5000)
            p.wait_for_timeout(ms)

        def idle(sel, ms=15000):
            """等聲音念完"""
            for _ in range(ms // 100):
                if p.evaluate(sel):
                    return True
                p.wait_for_timeout(100)

        p.set_viewport_size({'width': SIZES[0][0], 'height': SIZES[0][1]})
        books = p.evaluate("kk.C().story.map((b,i)=>[i,b.list.map(e=>e.no)])")
        if not p.locator('[data-book]').count():
            at = lang; no_('首頁沒有讀故事')
        for i, nos in books:
            nos = [n for n in nos if int(lo) <= n <= int(hi or lo)]
            for no in nos:
                at = '%s%d' % (lang, no)
                p.evaluate('kk.go("tale",{no:%d})' % no)
                p.wait_for_selector('.cov [data-a=go]', timeout=20000)
                p.wait_for_timeout(400)                                    # 剛換上來 0.35 秒內點的不算
                s = p.evaluate("(()=>{const s=kk.C().sby[%d];return {p:s.pages.map(g=>g.x.map(x=>x.t)),q:s.asks.map(q=>[q.opts[0].t||q.opts[0].zh,q.at,!!q.t]),n:s.new.length,say:s.say.map(x=>x.t)}})()" % no)
                look()
                r = p.evaluate(TAP, False)
                if r[1]:
                    no_('封面的字', r[1][:3])
                tap('.cov [data-a=go]')
                if p.locator('.nw').count() != s['n']:
                    no_('先認的字少了')
                look()
                if not idle("document.querySelector('.nw.on')===null&&!!document.querySelector('.nw')", 12000):
                    no_('先認的字念不完')
                tap('.foot [data-a=next]')
                words = 0
                for k, xs in enumerate(s['p']):
                    if p.locator('.tale .sn').count() != len(xs):
                        no_('第 %d 頁句數不對' % (k + 1), [p.locator('.tale .sn').count(), len(xs)])
                    look()
                    if not idle("(b=>b&&/再聽一次/.test(b.innerText))(document.querySelector('[data-c=play]'))", 40000):      # 自動念到完
                        no_('第 %d 頁沒有念完' % (k + 1), p.evaluate("document.querySelector('[data-c=play]')?.innerText"))
                    p.wait_for_timeout(700)
                    if p.evaluate("document.querySelectorAll('.tale .sn').length") != len(xs):
                        no_('念完自己跳走了')
                    n, r = p.evaluate(TAP, True)
                    words += n
                    if r:
                        no_('第 %d 頁點字' % (k + 1), r[:4])
                    look()                                                 # 下面多一排的樣子
                    if not k % 2:
                        tap('[data-c=zh]', 120)
                        if p.evaluate("[...document.querySelectorAll('.sn .zh')].some(e=>!e.offsetParent)"):
                            no_('看中文沒有全部出來')
                        look()
                        tap('[data-c=zh]', 120)
                    if k == 1:                                             # 翻回去、再翻回來；離開再進來，要停在同一頁
                        tap('.foot [data-a=prev]')
                        if p.locator('.tale .sn').count() != len(s['p'][0]):
                            no_('上一頁沒有回去')
                        tap('.foot [data-a=next]')
                        p.evaluate("kk.go('home')")
                        p.wait_for_timeout(200)
                        p.evaluate('kk.go("book",{i:%d})' % i)
                        p.wait_for_timeout(250)
                        t = p.evaluate("document.querySelector('.bk .cta').innerText")
                        if '接著讀第 %d %s' % ep(no) not in t:
                            no_('目錄沒有寫接著讀', t)
                        tap('.bk .cta', 600)
                        t = p.evaluate("document.querySelector('.cov .cta')?.innerText")
                        if t != '接著上次讀':
                            no_('封面沒有寫接著上次讀', t)
                        tap('.cov [data-a=go]')
                        if p.locator('.tale .sn').count() != len(xs) or p.evaluate("document.querySelector('.sn .w')?.dataset.w") != next(w for x in xs for w in x.split() if re.search(r'\w', w)):      # ★★★ 那一行沒有字可以點
                            no_('沒有回到讀到的那一頁')
                    tap('.foot [data-a=next]')
                for k, (ok, (pg, sn), fo) in enumerate(s['q']):
                    if p.locator('.askp .pick button').count() != 3:
                        no_('第 %d 題選項不對' % (k + 1), p.locator('.askp .pick button').count())
                        break
                    look()
                    if fo:
                        tap('[data-a=zh]', 150)
                        look()
                    if k % 2 == 0:                                         # 先選錯的，兩個都按過
                        for _ in range(2):
                            tap('.pick button:not([data-a=ok]):not(.nope)', 450)
                        t = p.evaluate("[...document.querySelectorAll('.hintp .w')].map(w=>w.dataset.w).join(' ')")
                        want = [w for w in s['p'][pg][sn].replace('<', '').replace('>', '').split() if any(c.isalnum() for c in w)]
                        if t.split() != want:
                            no_('選錯了找到的不是那一句', [t, want])
                        look()
                    tap('.pick [data-a=ok]', 500)
                    t = p.evaluate("[document.querySelector('.tag')?.innerText,document.querySelector('.opts .yes')?.innerText]")
                    if t[0] != ('是這個' if k % 2 == 0 else '答對了') or not t[1]:
                        no_('選對了沒有停在結果', t)
                    look()
                    p.wait_for_timeout(500)
                    n, r = p.evaluate(TAP, False)
                    if r:
                        no_('第 %d 題點字' % (k + 1), r[:3])
                    if not p.locator('.opts .yes').count():
                        no_('選對了自己跳走')
                    tap('.foot [data-a=next]')
                look()                                                     # 記住這件事
                r = p.evaluate(TAP, False)
                if r[1]:
                    no_('記住這件事的字', r[1][:3])
                tap('.foot [data-a=next]')
                t = p.evaluate("document.querySelector('.res')?.innerText.replace(/\\s+/g,' ')") or ''
                if '第 %d %s讀完了' % ep(no) not in t:
                    no_('沒有到讀完那一頁', t)
                look()
                if p.evaluate('!kk.my().lv[%d]?.end||kk.my().lv[%d].at!==undefined' % (no, no)):
                    no_('讀完沒有記下來')
                p.locator('[data-a=tell]').first.tap()
                p.wait_for_timeout(300)
                _, n = walk(a, '', shots=False, limit=160, look=look)
                t = p.evaluate("[!!kk.my().lv[%d].told,Object.keys(kk.my().item).filter(k=>k.startsWith('r:%d:')).length,document.querySelectorAll('.mine .it').length]" % (no, no))
                if t != [True, len(s['say']), len(s['say'])]:
                    no_('講完沒有記下來', t)
                print(at, '不出聲' if QUIET else '', len(s['p']), '頁、', words, '個字、', len(s['q']), '題、講', len(s['say']), '句', n, '個畫面', t0(p), a.err[:3], flush=True)
                if a.err:
                    bad['頁面錯誤'] += 1
                a.err.clear()
            at = lang
            p.evaluate('kk.go("book",{i:%d})' % i)
            p.wait_for_timeout(300)
            look()
            print(lang, '目錄：', p.evaluate("document.querySelector('.bk .cta').innerText"), '｜打勾', p.locator('.eps .ok').count())
            p.evaluate("kk.go('home')")
            p.wait_for_timeout(300)
            print(lang, '首頁那一列：', p.evaluate("document.querySelector('[data-book]')?.innerText.replace(/\\s+/g,' ')"))
            # 明天的複習：考得到剛剛講過的句子
            p.evaluate("(()=>{for(const [k,v] of Object.entries(kk.my().item))if(k.startsWith('r:'))v.due=1})()")
            p.evaluate("kk.go('review')")
            p.wait_for_timeout(400)
            print(lang, '複習：', p.evaluate("document.querySelector('.pg').innerText.replace(/\\s+/g,' ').slice(0,90)"))
        a.close()
    print('%d 個畫面 × %d 種大小' % (tot, len(SIZES)), '｜要捲的：', dict(roll) or '沒有', '｜', dict(bad) or '全部沒問題')
    sys.exit(1 if bad else 0)


def t0(p):
    return p.evaluate("(()=>{const r=document.querySelector('.res');return r?r.innerText.replace(/\\s+/g,' ').slice(0,40):''})()")


if __name__ == '__main__':
    main()
