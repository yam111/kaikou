# 右上角的「出聲／不出聲」：按一下，正在等他念的那一步馬上跟著換；麥克風正在聽、打不開的時候也一樣。用法：python test/mode.py ja|en
import json, sys
from shot import App
from walk import EAR, FAST, RATE, sheet
sys.stdout.reconfigure(encoding='utf-8')
lang, got, bad = sys.argv[1], [], 0
# window.__dead：麥克風開著一直聽、沒有結果
MIC = "window.__ear=()=>window.__dead?new Promise(()=>{}):new Promise(r=>setTimeout(()=>r([window.__ok||'']),60));"


def ok(t, x):
    global bad
    bad += not x
    print('✓' if x else '✗', t)


a = App(lang, ear=FAST + EAR + RATE + MIC, state={'v': 1, 'lang': lang, 'set': {}, 'seen': {'hi': 1, 'how': 1, 'mic': 1, 'sc': 9}})
p = a.p
text = lambda q: p.evaluate("q=>(document.querySelector(q)?.innerText||'').replace(/\\s+/g,' ')", q)
lamp, said = (lambda: p.locator('.foot .lamp').count() == 1), (lambda: p.locator('.foot [data-a=said],.foot .bank').count() == 1)      # 不出聲：先看的那一頁是一顆大按鈕，自己講的是用點的
saved = lambda: p.evaluate("new Promise(r=>setTimeout(()=>r(JSON.parse(localStorage.KK1).set.quiet),250))")


def shot(n):
    p.wait_for_timeout(300); a.shot('md_' + n); got.append('md_' + n)


def step(kind, at=0):
    """直接開到第 1 課（或有那種步驟的課）的某一步"""
    p.evaluate("""async([k,n])=>{const m=await import('./js/steps.js');for(const l of kk.C().zero){const i=m.zeroSteps(l).findIndex(x=>x.k===k);if(i<1)continue;kk.my().lv[l.no]={at:i};kk.go('lesson',{no:l.no});return}}""", [kind, at])
    p.wait_for_timeout(500)                                                # 剛換頁 0.35 秒內點的不算
    a.tap('.foot .cta', 900)


# 封面
p.evaluate("kk.go('lesson',{no:101})"); p.wait_for_timeout(300)
ok('封面右上角有「%s」' % text('.mode'), text('.mode') == '出聲')
a.tap('.mode', 150)
ok('按一下變「%s」，上面跳出：%s' % (text('.mode'), text('#toast')), text('.mode') == '不出聲' and '再按一次' in text('#toast'))
ok('有記住', saved() is True)
a.tap('.mode', 150)
ok('再按一下換回來，也記住了', text('.mode') == '出聲' and saved() is False)

# 每一種要開口的步驟：換過去、換回來、還能接著念
for kind in ('block', 'join', 'swap', 'talk'):
    step(kind)
    if kind == 'talk':
        a.tap('.foot .cta', 700)
        for _ in range(40):                                                # 對方先講的，等到換他
            if lamp():
                break
            p.wait_for_timeout(200)
    was = text('.tag')
    ok('%s：原本是麥克風' % kind, lamp())
    a.tap('.mode', 250)
    ok('%s：按右上角，馬上變成「%s」，還在同一步' % (kind, text('.foot .cta')), said() and not lamp() and p.locator('.ls').count() == 1)
    shot(kind + '_不出聲')
    a.tap('.mode', 250)
    ok('%s：再按，麥克風回來' % kind, lamp() and not said())
    a.tap('.lamp', 900)
    ok('%s：接著念，停在結果' % kind, p.locator('.foot [data-a=again]').count() == 1)
    a.tap('.mode', 250)
    ok('%s：停在結果的時候按，結果還在' % kind, p.locator('.foot [data-a=next]').count() == 1)
    a.tap('.foot [data-a=next]', 900)
    ok('%s：往下之後就是不出聲' % kind, not lamp())
    a.tap('.mode', 250)

# 麥克風正在聽的時候按
step('block')
p.evaluate('window.__dead=1')
a.tap('.lamp', 500)
ok('麥克風正在聽', p.evaluate("document.querySelector('.lamp').dataset.s") != 'idle')
a.tap('.mode', 300)
ok('聽到一半按右上角：不聽了，變成「%s」' % text('.foot .cta'), said())
p.evaluate('window.__dead=0')
a.tap('.mode', 300); a.tap('.lamp', 900)
ok('換回來還能念', p.locator('.foot [data-a=again]').count() == 1)
# 再念一次念到一半按
p.evaluate('window.__dead=1')
a.tap('.foot [data-a=again]', 600)
ok('按了再念一次，直接開始聽', p.evaluate("document.querySelector('.lamp')?.dataset.s") not in (None, 'idle'))
a.tap('.mode', 400)
ok('再念到一半按右上角：回到剛剛的結果', p.locator('.foot [data-a=next]').count() == 1 and not lamp())
a.tap('.mode', 300)

# 麥克風打不開（拿掉假的收音，走真的那條路；背景瀏覽器沒有麥克風，一定打不開）：先不用麥克風 → 右上角也跟著變，按一下就換回來
p.evaluate("window.__dead=0;window.__ear0=window.__ear;window.__ear=null;import('./js/ear.js').then(E=>E.warm(kk.st().lang))")
p.wait_for_function("import('./js/ear.js').then(E=>E.EAR.s==='ok')", timeout=60000)
step('block')
a.tap('.lamp', 2500)
ok('麥克風打不開，有「先不用麥克風」', p.locator('[data-a=nomic]').count() == 1)
a.tap('[data-a=nomic]', 400)
ok('按了就能接著上，右上角是「%s」' % text('.mode'), said() and text('.mode') == '不出聲')
ok('這個只管這一次，沒有存起來', saved() is False)
p.evaluate('window.__ear=window.__ear0')
a.tap('.mode', 300); a.tap('.lamp', 900)
ok('按右上角，麥克風又能用了', p.locator('.foot [data-a=again]').count() == 1)

# 場合：麥克風 ↔ 點選回答
L = next(l for l in json.load(open('data/%s.json' % lang, encoding='utf-8'))['levels'] if l['no'] == 11)
p.evaluate("kk.go('sim',{no:11})"); p.wait_for_timeout(500)
ok('場合右上角也有「%s」' % text('.mode'), text('.mode') == '出聲')
a.tap('.foot .cta', 300)
for _ in range(60):
    if lamp():
        break
    p.wait_for_timeout(200)
a.tap('.mode', 300)
ok('場合：變成點選回答（%d 句）' % p.locator('.foot .opts button').count(), p.locator('.foot .opts button').count() > 0 and not lamp())
shot('場合_不出聲')
a.tap('.mode', 300)
ok('場合：換回麥克風', lamp())
a.tap('.mode', 500)                                                      # 剛換上來 0.35 秒內點的不算
a.tap('.foot .opts [data-a="k:%s"]' % (p.evaluate('window.__turn.want') or p.evaluate("document.querySelector('.foot .opts button').dataset.a.slice(2)")), 600)
ok('場合：點了回答，停住等他按「%s」' % text('.foot .cta'), text('.foot .cta') == '繼續' and p.locator('.bub.me').count() == 1)
shot('場合_點完')
a.tap('.mode', 200)

# 小螢幕：對話停住的時候，兩顆按鈕都看得到
p.set_viewport_size({'width': 320, 'height': 568})
a.tap('.foot .cta', 300)
for _ in range(60):
    if lamp():
        break
    p.wait_for_timeout(200)
w = p.evaluate('window.__turn')
t = next(t for t in L['sim']['turns'] if t['id'] == w['id'])
x = next((x for x in t['ans'] if x['k'] == w.get('want')), t['ans'][-1])
p.evaluate("async([l,t])=>{window.__ok=(await import('./js/match.js')).plain(l,t);window.__pts=.45}", [lang, x['t']])
shot('小_換你')
a.tap('.lamp', 900)
shot('小_講完')
ok('小螢幕：再念一次、繼續都在畫面裡，沒有超出去', p.evaluate("[...document.querySelectorAll('.foot [data-a],.mode,.eye')].every(e=>{const r=e.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&r.bottom<=innerHeight&&r.width>60})") and p.locator('.foot [data-a=again]').count() == 1)
step('block'); a.tap('.lamp', 900)
shot('小_念完')
ok('小螢幕：上課念完也一樣', p.evaluate("[...document.querySelectorAll('.foot [data-a],.mode')].every(e=>{const r=e.getBoundingClientRect();return r.left>=0&&r.right<=innerWidth&&r.bottom<=innerHeight})"))
p.set_viewport_size({'width': 390, 'height': 844})

# 關掉再打開：記得他上次選的
a.tap('.mode', 300); saved()
p.reload(); p.wait_for_selector('.pg'); p.wait_for_timeout(500)
p.evaluate("kk.go('lesson',{no:101})"); p.wait_for_timeout(300)
ok('關掉再打開，還是「%s」' % text('.mode'), text('.mode') == '不出聲')
ok('沒有錯誤 %s' % a.err[:3], not a.err)
print(sheet(got, 'mode_' + lang, 5, 300))
a.close()
print('全部過' if not bad else '%d 項沒過' % bad)
sys.exit(1 if bad else 0)
