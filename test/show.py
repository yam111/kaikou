# 聽短劇：每一集從封面走到聽完，再跟著演一次，隔天複習。
#   python test/show.py ja|en[:701-703] [quiet]      quiet＝跟著演的時候不出聲（用點的排）
# 看這些：
#   整集放到完：中文字幕、誰在講話亮誰，每一句都要跟得上聲音；停、接著聽、倒回去、慢一點都有用；放完停在那裡
#   先猜的兩題不說對錯；每一種講法都有兩種念法可以比；考的時候選錯了可以再選
#   每一頁、每一題的每個字，點下去都有中文，中文不會跑到畫面外面
#   聽到一半離開：聲音要停、再回來停在同一步；聽完的記錄；講法排進複習，隔天考得到
#   每種手機大小都裝得下，標點不會自己掉到下一行開頭
import collections, sys
QUIET = 'quiet' in sys.argv
from shot import App
from fit import SIZES
from story import LOOK, TAP
from walk import EAR, FAST, RATE, walk
sys.stdout.reconfigure(encoding='utf-8')
EL = "(()=>{const P=HTMLMediaElement.prototype,f=P.play;P.play=function(){window.__el=this;return f.apply(this,arguments)}})();"      # 抓住播放器：看它停了沒、現在第幾秒
# 每次字幕或亮的人換了，就記下來：[字幕, 誰亮著, 第幾秒]
LOG = """() => { window.__cap = []; window.__mo?.disconnect(); (window.__mo = new MutationObserver(() => {
  const c = document.querySelector('.tvs .cap'); if (!c) return;
  const x = [c.innerText.replace(/\\s+/g, ''), [...document.querySelectorAll('.fc.on')].map(e => e.dataset.w).join(), window.__el?.currentTime || 0], y = window.__cap[window.__cap.length - 1];
  if (!y || y[0] !== x[0] || y[1] !== x[1]) window.__cap.push(x);
})).observe(document.body, { subtree: true, childList: true, attributes: true, attributeFilter: ['class'] });
  window.__gap = []; let a = 0; const me = window.__lg = (window.__lg || 0) + 1;      // 瀏覽器自己頓住、兩格之間聲音跑掉一大段的地方（六倍快的時候常有，那一段不能怪字幕）
  const f = () => { if (me !== window.__lg) return; const b = window.__el?.currentTime || 0; if (b - a > .45) window.__gap.push([a, b]); a = b; requestAnimationFrame(f); }; f(); }"""


def main():
    tot, bad, roll = 0, collections.Counter(), collections.Counter()
    for arg in [x for x in sys.argv[1:] if x != 'quiet'] or ['ja', 'en']:
        lang, _, part = arg.partition(':')
        lo, _, hi = (part or '701-799').partition('-')
        a = App(lang, ear=FAST + EAR + RATE + EL, state={'v': 1, 'lang': lang, 'set': {'zi': True, 'quiet': QUIET}, 'seen': {'hi': 1, 'how': 1, 'mic': 1}})
        p, at, seen = a.p, '', set()
        p.evaluate("document.head.insertAdjacentHTML('beforeend','<style>*{animation-duration:.01s!important;transition:none!important;scroll-behavior:auto!important}</style>')")

        def no_(what, x=''):
            bad[what] += 1
            n = 'show_%s_%d' % (at.replace(' ', ''), sum(bad.values()))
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
            for _ in range(ms // 100):
                if p.evaluate(sel):
                    return True
                p.wait_for_timeout(100)

        def words(what, pick=False, least=1):
            n, r = p.evaluate(TAP, pick)
            if r or n < least:
                no_(what + '點字', r[:4] or '一個字都沒有')
            return n

        def until(sel, cond, ms=420):
            """按到有反應為止：電腦忙的時候，畫面剛換上來那一下點不到"""
            for _ in range(5):
                tap(sel, ms)
                if p.evaluate(cond):
                    return True

        def hush(what):
            p.wait_for_timeout(250)
            if p.evaluate('window.__el&&!window.__el.paused'):
                no_(what + '聲音還在放')

        PL = "(document.querySelector('[data-c=play]')?.innerText||'')"

        def watch(s, n):
            """不看字聽一次"""
            if p.locator('.tvs').count() != 1:
                return no_('沒有播放畫面')
            look()
            tap('.foot [data-a=on]', 100)
            p.evaluate(LOG)
            tap('[data-c=zh]', 10)
            p.evaluate("window.__gap?.push([0, window.__el?.currentTime || 0])")      # 測試自己按開字幕之前，本來就沒有字
            if not idle(PL + ".includes('先停')", 9000):
                no_('按了開始沒有播', p.evaluate(PL))
            look()
            if n == 1:                                                     # 停、接著聽、倒回去、慢一點
                tap('[data-c=play]', 200)
                hush('按了先停')
                t = p.evaluate("[%s,window.__el.currentTime]" % PL)
                if '接著聽' not in t[0]:
                    no_('停了，按鈕沒有變成接著聽', t)
                tap('[data-c=play]', 60)
                b = p.evaluate('window.__el.currentTime')
                if b < t[1] - .4:
                    no_('接著聽跳回前面了', [t[1], b])
                for _ in range(100):
                    if p.evaluate('window.__el.currentTime') > s['tl'][3][0] + .3:
                        break
                    p.wait_for_timeout(30)
                b = p.evaluate("(()=>{const t=window.__el.currentTime;document.querySelector('[data-c=back]').click();return t})()")
                p.wait_for_timeout(60)
                c = p.evaluate('window.__el.currentTime')
                if not c < b:
                    no_('倒回去沒有往前', [b, c])
                p.evaluate("document.querySelector('[data-c=slow]').click()")
                p.wait_for_timeout(200)
                r = p.evaluate("[window.__el.defaultPlaybackRate,document.querySelector('[data-c=slow]').getAttribute('aria-pressed')]")
                if r[1] != 'true' or r[0] > .8:
                    no_('慢一點沒有用', r)
                p.evaluate("document.querySelector('[data-c=slow]').click()")
            if not idle(PL + ".includes('再聽一次')", 110000):
                no_('整集沒有放完', p.evaluate(PL))
            got, i, miss, late, gap = p.evaluate('window.__cap'), 0, [], [], p.evaluate('window.__gap')
            if n == 2:                                                     # 這次是從頭一口氣放完的：每一句都要出來過
                for k, (z, w, t0, t1) in enumerate(s['x']):
                    j = next((j for j in range(i, len(got)) if got[j][0] == z and got[j][1] == w), None)
                    if j is None:
                        if not any(a <= t0 + .1 and t1 - .1 <= b for a, b in gap):
                            miss.append(z)
                        continue
                    i = j
                    if not t0 - .15 <= got[j][2] <= max([t0 + .75] + [b + .3 for a, b in gap if a <= t0 + .1 and t0 <= b]):      # 六倍快，一格大約 0.1 秒
                        late.append([z, round(t0, 2), round(got[j][2], 2)])
                if miss:
                    no_('字幕、亮的人漏了', miss[:4])
                if late:
                    no_('字幕跟聲音對不上', late[:4])
            p.wait_for_timeout(600)
            t = p.evaluate("[document.querySelector('.cap')?.innerText,document.querySelectorAll('.fc.on').length]")
            if t != ['聽完了', 0]:
                no_('放完了畫面不對', t)
            look()
            hush('放完了')
            tap('.foot [data-a=next]')

        p.set_viewport_size({'width': SIZES[0][0], 'height': SIZES[0][1]})
        nos = [n for n in p.evaluate("kk.C().show.flatMap(b=>b.list.map(e=>e.no))") if int(lo) <= n <= int(hi or lo)]
        if not p.locator('[data-show]').count():
            at = lang; no_('首頁沒有聽短劇')
        for no in nos:
            at = '%s%d' % (lang, no)
            p.evaluate('kk.go("play",{no:%d})' % no)
            p.wait_for_selector('.cov [data-a=go]', timeout=20000)
            p.wait_for_timeout(400)
            s = p.evaluate("""(()=>{const s=kk.C().sby[%d];return {p:s.pages.map(g=>g.x.filter(x=>x.t&&!x.paper).map(x=>x.t)),all:s.pages.map(g=>g.x.length),q:s.asks.map(q=>[q.opts[0].t||q.opts[0].zh,q.at,!!q.t,!!q.first]),n:s.new.length,
              f:s.fast.map(f=>[f.ex.length,!!f.full]),me:s.me,hot:s.me.map(w=>s.pages.some(g=>g.x.some(x=>x.who===w&&x.u>1))),tl:s.mix.tl,x:s.mix.tl.map(([a,b,i,k])=>{const x=s.pages[i].x[k];return [x.zh.replace(/\\s+/g,''),x.who||'',a,b]})}})()""" % no)
            look()
            words('封面')
            tap('.cov [data-a=go]')
            if p.locator('.nw').count() != s['n']:
                no_('先認的字少了')
            look()
            idle("document.querySelector('.nw.on')===null&&!!document.querySelector('.nw')", 12000)
            tap('.foot [data-a=next]')
            watch(s, 1)
            first = [q for q in s['q'] if q[3]]
            for k, q in enumerate(first):                                  # 先猜：不說對錯
                look()
                if k == 1:
                    tap('.foot [data-a=prev]')
                    if '1／' not in p.locator('.tag').first.inner_text():
                        no_('回上一題沒有回去')
                    tap('.pick .dk'); tap('.foot [data-a=next]')
                    tap('.pick button:has-text("%s")' % q[0])
                else:
                    tap('.pick [data-a="0"]')
                t = p.evaluate("[document.querySelector('.tag').innerText,document.querySelectorAll('.pick button:not(:disabled)').length,document.querySelectorAll('.pick .my').length,!!document.querySelector('.yes,.nope')]")
                if '等一下就知道' not in t[0] or t[1:] != [0, 1, False]:
                    no_('先猜的那一題', t)
                look()
                tap('.foot [data-a=next]')
            for i, (n, full) in enumerate(s['f']):                         # 一種講法：介紹一頁，再考兩句
                look()
                if p.locator('.vr').count() != 1 + full:
                    no_('兩種念法少了', p.locator('.vr').count())
                if not p.evaluate("document.querySelector('.nt').innerText.trim().length>5&&document.querySelector('.whom').innerText.length>3"):
                    no_('說明或能對誰講是空的')
                if not idle("!document.querySelector('.vr.on')&&window.__el.paused", 12000):
                    no_('兩種念法沒有念完')
                p.wait_for_timeout(500)
                if p.locator('.vr').count() != 1 + full:
                    no_('念完自己跳走了')
                tap('.foot [data-a=next]')
                for k in range(1, n):
                    look()
                    ok = p.evaluate("window.__ok")
                    if (i + k) % 2:                                        # 先選錯的
                        j = p.evaluate("[...document.querySelectorAll('.opts [data-a]')].findIndex(b=>b.innerText.trim()!==window.__ok)")
                        if not until('.opts [data-a="%d"]' % j, "document.querySelectorAll('.opts .nope').length===1") or p.locator('.vs').count():
                            no_('選錯了沒有讓他再選')
                    p.wait_for_timeout(400)
                    j = p.evaluate("[...document.querySelectorAll('.opts [data-a]')].findIndex(b=>b.innerText.trim()===window.__ok)")
                    if not until('.opts [data-a="%d"]' % j, "!!document.querySelector('.vs')"):
                        no_('選對了沒有反應', [ok, j, p.evaluate("document.querySelector('.scr').innerText.replace(/\\s+/g,' ').slice(0,120)")])
                        break
                    t = p.evaluate("[document.querySelector('.tag').innerText,document.querySelector('.mean').innerText.trim(),document.querySelectorAll('.vr').length]")
                    if t != ['是這個意思' if (i + k) % 2 else '聽對了', ok, 1 + full]:
                        no_('答完的畫面不對', [t, ok])
                    look()
                    words('考的那一句')
                    tap('.foot [data-a=next]')
            n_ = 0
            for k, xs in enumerate(s['p']):                                # 看著字聽：一頁一頁
                if p.locator('.tale .sn').count() != s['all'][k]:
                    no_('第 %d 頁句數不對' % (k + 1), [p.locator('.tale .sn').count(), s['all'][k]])
                look()
                if not idle("(b=>b&&/再聽一次/.test(b.innerText))(document.querySelector('[data-c=play]'))", 40000):
                    no_('第 %d 頁沒有念完' % (k + 1), p.evaluate(PL))
                p.wait_for_timeout(600)
                if p.locator('.tale .sn').count() != s['all'][k]:
                    no_('念完自己跳走了')
                n_ += words('第 %d 頁' % (k + 1), True)
                look()
                if k == 1:                                                 # 念到一半離開：聲音停；再進來停在同一頁
                    p.evaluate("document.querySelector('[data-c=play]').click()")
                    p.wait_for_timeout(150)
                    p.evaluate("kk.go('home')")
                    hush('離開了')
                    p.evaluate('kk.go("show",{i:0})')
                    p.wait_for_timeout(300)
                    look()
                    t = p.evaluate("document.querySelector('.bk .cta').innerText")
                    if '接著聽第 %d 集' % (no % 100) not in t:
                        no_('目錄沒有寫接著聽', t)
                    tap('.bk .cta', 600)
                    t = p.evaluate("document.querySelector('.cov .cta')?.innerText")
                    if t != '接著上次':
                        no_('封面沒有寫接著上次', t)
                    tap('.cov [data-a=go]')
                    if p.locator('.tale .sn').count() != s['all'][k] or p.evaluate("document.querySelector('.sn .w')?.dataset.w") != xs[0].replace('<', '').replace('>', '').split()[0]:
                        no_('沒有回到聽到的那一頁')
                tap('.foot [data-a=next]')
            watch(s, 2)
            for k, (ok, (pg, sn), fo, _) in enumerate(s['q']):
                if p.locator('.askp .pick button').count() != 3:
                    no_('第 %d 題選項不對' % (k + 1), p.locator('.askp .pick button').count())
                    break
                look()
                if k % 2:                                                  # 先選錯的，兩個都按過：找得出劇本裡那一句
                    for _ in range(2):
                        tap('.pick button:not([data-a=ok]):not(.nope)', 450)
                    if not p.locator('.hintp .w').count():
                        no_('選錯了沒有找出那一句')
                    look()
                tap('.pick [data-a=ok]', 500)
                t = p.evaluate("[document.querySelector('.tag')?.innerText,document.querySelector('.opts .yes')?.innerText]")
                if t[0] != ('是這個' if k % 2 else '答對了') or not t[1]:
                    no_('選對了沒有停在結果', t)
                look()
                words('第 %d 題' % (k + 1))
                tap('.foot [data-a=next]')
            look()
            words('記住這件事')
            tap('.foot [data-a=next]')
            t = p.evaluate("document.querySelector('.res')?.innerText.replace(/\\s+/g,' ')") or ''
            if '第 %d 集聽完了' % (no % 100) not in t or '同樣這 2 題' not in t:
                no_('沒有到聽完那一頁', t)
            look()
            r = p.evaluate("[!!kk.my().lv[%d]?.end,kk.my().lv[%d].at===undefined,Object.keys(kk.my().item).filter(k=>k.startsWith('f:%d:')).length]" % (no, no, no))
            if r != [True, True, len(s['f'])]:
                no_('聽完沒有記下來', r)
            t9 = t
            tap('[data-a=act]', 500)                                       # 跟著演：每一集換一個人
            if p.locator('.opts.who button').count() != len(s['me']):
                no_('可以演的人不對')
            look()
            tap('.opts.who [data-a="%d"]' % (no % len(s['me'])), 500)
            hot = set()

            def who():                                                     # 他講完的每一句，下面都寫能對誰講；每一種點開一次，看對別人要換哪一句
                look()
                t = p.evaluate("[...document.querySelectorAll('.bub.me')].map(b=>b.querySelector('.whom')?.innerText.trim()||'')")
                if '' in t:
                    no_('有一句沒寫能對誰講', t)
                if t and t[-1] not in hot and p.locator('.foot .two').count() and p.locator('.bub.me').last.locator('button.whom').count():
                    hot.add(t[-1])
                    p.locator('.bub.me').last.locator('button.whom').tap()
                    p.wait_for_timeout(350)
                    h = p.evaluate("[document.querySelector('#sheet h2')?.innerText,!!document.querySelector('#sheet .it .fo'),document.querySelector('#sheet .note')?.innerText.length>4]")
                    if not h[0] or not all(h):
                        no_('能對誰講點不開', h)
                    p.locator('#sheet [data-close]').first.tap()
                    p.wait_for_timeout(350)
            _, n = walk(a, '', shots=False, limit=260, look=who, end='h1.big:has-text("你演完")')
            if bool(hot) != s['hot'][no % len(s['me'])]:
                no_('要對別人換一句的沒有標出來', [len(hot), s['hot']])
            if not p.evaluate("!!kk.my().lv[%d].told" % no) or not p.locator('h1.big:has-text("你演完")').count():
                no_('演完沒有記下來')
            look()
            print(at, '不出聲' if QUIET else '', len(s['x']), '句、點得到', n_, '個字、', len(s['q']), '題、跟著演', n, '個畫面｜', t9[:60], a.err[:3], flush=True)
            if a.err:
                bad['頁面錯誤'] += 1
            a.err.clear()
        at = lang
        p.evaluate('kk.go("show",{i:0})')
        p.wait_for_timeout(300)
        look()
        print(lang, '目錄：', p.evaluate("document.querySelector('.bk .cta').innerText"), '｜打勾', p.locator('.eps .ok').count())
        p.evaluate("kk.go('home')")
        p.wait_for_timeout(300)
        print(lang, '首頁那一列：', p.evaluate("document.querySelector('[data-show]')?.innerText.replace(/\\s+/g,' ')"))
        # 明天的複習：聽一次、選意思
        p.evaluate("(()=>{for(const [k,v] of Object.entries(kk.my().item))if(k.startsWith('f:'))v.due=1})()")
        p.evaluate("kk.go('review')")
        p.wait_for_timeout(400)
        print(lang, '複習：', p.evaluate("document.querySelector('.pg').innerText.replace(/\\s+/g,' ').slice(0,110)"))
        at = lang + '複習'
        look()
        tap('.pg .cta', 600)
        for i in range(60):
            if p.locator('.res').count():
                break
            if p.locator('.opts [data-a]').count() and not p.locator('.vs').count():
                look()
                p.evaluate("[...document.querySelectorAll('.opts [data-a]')].find(b=>b.innerText.trim()===window.__ok)?.click()")
                p.wait_for_timeout(420)
            elif p.locator('.vs').count():
                look()
                words('考的那一句')
                tap('.foot [data-a=next]')
            elif p.locator('.foot .cta').count():
                tap('.foot .cta')
            else:
                p.wait_for_timeout(200)
        else:
            no_('複習走不完', p.evaluate("document.querySelector('.ls')?.innerText.slice(0,80)"))
        look()
        print(lang, '複習完：', p.evaluate("document.querySelector('.res')?.innerText.replace(/\\s+/g,' ').slice(0,80)"), a.err[:3])
        a.close()
    print('%d 個畫面 × %d 種大小' % (tot, len(SIZES)), '｜要捲的：', dict(roll) or '沒有', '｜', dict(bad) or '全部沒問題')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
