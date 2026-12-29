# 進階場合的「把這件事講清楚」：各種講法都走一遍。
#   python test/tell.py ja 231 [shot]      截圖拼成總覽圖
#   python test/tell.py all [ja|en|ja:201-222]   每個進階場合都走，只看有沒有錯
import sys
from shot import App, data
from walk import FAST, RATE, lay, press, sheet, walk
sys.stdout.reconfigure(encoding='utf-8')
EAR = "window.__say=[];window.__ear=()=>new Promise(r=>setTimeout(()=>r(window.__say.length?[window.__say.shift()]:[window.__ok||'']),60));"
# 假的分數：講的是課文裡的句子就給 95 分，亂講的給 10 分
RATE2 = "window.__rate=(o,al)=>{const ph=o.phs?.[0],N=s=>s.replace(/\\[[^\\]]*\\]|[\\s、。，．,.?!？！]/g,'').toLowerCase(),t=N(al[0]||'');if(!ph||!t)return{};const v=(o.wants||[]).some(w=>N(w).includes(t)||t.includes(N(w)))?.95:.1,n=ph[ph.length-1][0]+1,u=Array.from({length:n},(_,k)=>{const q=ph.find(x=>x[0]===k);return q?[v,q[1].split('|')[0],'',v]:null});return{pro:{i:0,u,all:v},clip:'sfx/on.mp3'}};"


def app(lang, quiet=False, fast=False):
    a = App(lang, ear=(FAST if fast else '') + EAR + RATE2, state={'v': 1, 'lang': lang, 'set': {'quiet': quiet}, 'seen': {'hi': 1, 'how': 1, 'mic': 1}})
    a.lang = lang
    a.L = {l['no']: l for l in data(lang)['levels'] if l['no'] > 200}
    if fast:
        a.p.evaluate("document.head.insertAdjacentHTML('beforeend','<style>*{animation-duration:.01s!important;transition:none!important}</style>')")
    return a


def foot(p):
    return p.evaluate("(()=>{const e=document.querySelector('.foot');return e?e.innerText.replace(/\\s+/g,' '):''})()")


def until(p, f, what, ms=15000):
    for _ in range(ms // 100):
        if p.evaluate(f):
            return True
        p.wait_for_timeout(100)
    raise SystemExit('✗ 等不到：%s ｜ %s' % (what, foot(p)))


IDLE = "document.querySelector('.tellbox .todo')&&document.querySelector('.lamp')?.dataset.s==='idle'"
END = "!!document.querySelector('.tellbox .cmp [data-a=all]')"


def click(p, sel):
    p.wait_for_timeout(400)
    p.locator(sel).last.tap(timeout=4000)


def start(a, no):
    """直接打開複習用的「講清楚」那一步（跟上課最後一步同一個）"""
    a.p.evaluate("kk.go('home')")
    a.p.wait_for_timeout(300)                                              # 回首頁會倒退瀏覽紀錄，等它倒完再往前，不然會退出去
    a.p.evaluate("no=>{const m=kk.my();m.item={['v:'+no]:{s:0,due:1,n:0}};kk.go('exam')}", no)
    until(a.p, "!!document.querySelector('.tellbox .foot .cta')", '開始')
    click(a.p, '.tellbox .foot .cta')


def talk(p, say):
    until(p, IDLE, '換他講')
    p.evaluate("s=>{window.__say=[s]}", say)
    click(p, '.lamp')
    p.wait_for_timeout(500)


def state(p):
    return p.evaluate("[...document.querySelectorAll('.todo p')].map(e=>e.className||'-').join(' ')")


def one(a, no, shots):
    p, l, got, bad = a.p, a.L[no], [], []
    plain = lambda t: p.evaluate("async([l,t])=>(await import('./js/match.js')).plain(l,t)", [a.lang, t])
    S = [plain(x['t']) for x in l['tell']['pts']]
    N, sep = len(S), '' if a.lang == 'ja' else ' '
    snap = lambda n: shots and (p.wait_for_timeout(450), a.shot('tl_' + n), got.append('tl_' + n))
    want = lambda ok, what: ok or bad.append(what)
    # 1. 一點一點講，每一點都停住等他
    start(a, no)
    for i, s in enumerate(S):
        until(p, IDLE, '換他講')
        if i == 0:
            snap('1換他講')
        talk(p, s)
        if i < N - 1:
            until(p, IDLE, '講完第 %d 點停住' % (i + 1))
            want(state(p).count('ok') == i + 1, '講了 %d 點，打勾的是 %s' % (i + 1, state(p)))
            if i == 0:
                snap('2講到一點')
    until(p, END, '全部講到')
    want('都是你自己講的' in foot(p), '一點一點講完的結語：' + foot(p))
    snap('3都講到了')
    # 2. 再講一次：一口氣講完
    click(p, '[data-a=again]')
    talk(p, sep.join(S))
    until(p, END, '一口氣講完')
    want('一口氣' in foot(p), '一口氣講完的結語：' + foot(p))
    snap('4一口氣')
    click(p, '[data-a=all]')
    p.wait_for_timeout(900)
    # 3. 讓對方問、聽不懂、提示、看答案、跳過
    click(p, '[data-a=again]')
    until(p, IDLE, '換他講')
    click(p, '[data-a=ask]')
    until(p, IDLE, '對方問完')
    want('在問你這一點' in foot(p), '對方問的時候：' + foot(p))
    snap('5對方問')
    talk(p, 'もう一度お願いします' if a.lang == 'ja' else 'Sorry, can you say that again?')
    until(p, IDLE, '對方再講一次')
    had = state(p).count('ok')                                                # 有的場合本來就有一點是「請他後面的再講一次」，那一點打勾是對的
    want(had == 0 or any('もう一度' in s or 'again' in s for s in S), '說聽不懂卻打勾了')
    talk(p, 'えっと、なんだっけ' if a.lang == 'ja' else 'Umm, let me think.')      # 自言自語：不算講到，也不算講錯
    until(p, IDLE, '還在想')
    want(state(p).count('ok') == had and '慢慢想' in foot(p) and '沒聽懂' not in foot(p), '還在想的時候：' + foot(p) + state(p))
    for k in range(3):
        talk(p, 'あのー天気がどうかな' if a.lang == 'ja' else 'umm banana telephone')
    until(p, IDLE, '三次沒聽懂')
    want('沒聽清楚' in foot(p) and not p.locator('.hintbox').count(), '答錯不自動給提示：' + foot(p))
    click(p, '[data-a=hint]')
    want(not p.locator('.hintbox .cp:not(.off)').count(), '只給提示')
    click(p, '[data-a=hint]')
    want(p.locator('.hintbox .cp:not(.off)').count() > 0, '自己按了才給答案')
    snap('6自己看答案')
    talk(p, S[0])
    until(p, IDLE, '看著答案講對')
    click(p, '.mn [data-a=n0]')                                              # 再念一次剛剛那句
    p.wait_for_timeout(700)
    until(p, IDLE, '再念完回來')
    click(p, '[data-a=ask]')
    until(p, IDLE, '問第二點')
    click(p, '[data-a=skip]')
    if N > 2:
        until(p, IDLE, '跳過第二點')
        want(state(p).startswith('ok skip'), '跳過之後：' + state(p))
        snap('7跳過')
        talk(p, sep.join(S[2:]))
    until(p, END, '講完')
    want('看了答案' in foot(p) and '跳過' in foot(p), '結語：' + foot(p))
    snap('8講完')
    click(p, '[data-a=next]')
    until(p, "!!document.querySelector('.res')", '複習完')
    # 4. 換成不出聲：一點一點排
    p.evaluate("()=>{kk.st().set.quiet=true}")
    start(a, no)
    for i in range(N):
        until(p, "!!document.querySelector('.bank .tl')", '排第 %d 點' % (i + 1))
        if i == 0:
            snap('9不出聲')
        lay(p, True)
        until(p, "!!document.querySelector('.foot .two [data-a=next]')", '排對了')
        if i == 0:
            snap('9排對了')
        click(p, '.foot .two [data-a=next]')
    until(p, END, '排完')
    snap('9排完')
    click(p, '[data-a=next]')
    until(p, "!!document.querySelector('.res')", '不出聲複習完')
    p.evaluate("()=>{kk.st().set.quiet=false}")
    return got, bad


if __name__ == '__main__':
    if sys.argv[1] == 'all':
        n = 0
        for arg in sys.argv[2:] or ['ja', 'en']:
            lang, _, part = arg.partition(':')
            lo, _, hi = (part or '201-999').partition('-')
            a = app(lang, fast=True)
            a.p.evaluate("import('./js/ui.js').then(m=>m.later())")
            for no in [n for n in sorted(a.L) if int(lo) <= n <= int(hi or lo)]:
                _, bad = one(a, no, False)
                n += len(bad) + len(a.err)
                print(lang, no, a.L[no]['title'], '✗ %s' % bad if bad else 'ok', a.err[:3] or '', flush=True)
                a.err.clear()
            a.close()
        sys.exit(1 if n else 0)
    lang, no = sys.argv[1], int(sys.argv[2])
    a = app(lang)
    a.p.evaluate("import('./js/ui.js').then(m=>m.later())")
    got, bad = one(a, no, 'shot' in sys.argv)
    print('✗ %s' % bad if bad else '✓ 講清楚的各種走法都對', a.err[:4] or '沒有錯誤', sheet(got, 'tell_%s%d' % (lang, no), 5, 330) if got else '')
    a.close()
