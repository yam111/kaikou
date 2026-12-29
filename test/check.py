# 課程安排：開頭先講舊的、上到一半先休息再接著上、先考一考。用法：python test/check.py ja|en（截圖拼成 check_ja.png）
import sys
from shot import App
from walk import EAR, FAST, RATE, lay, sheet
sys.stdout.reconfigure(encoding='utf-8')
lang, got, bad = sys.argv[1], [], 0


def ok(t, x):
    global bad
    bad += not x
    print('✓' if x else '✗', t)


def app(done=0, **set_):
    st = {'v': 1, 'lang': lang, 'set': set_, 'seen': {'hi': 1, 'how': 1, 'mic': 1, 'sc': 9}}
    if done:
        st[lang] = {'lv': {str(100 + n): {'end': 1} for n in range(1, done + 1)}, 'item': {'z:%d:0' % (100 + n): {'s': 0, 'due': 9e15, 'n': 0} for n in range(1, done + 1)}, 'mine': []}
    return App(lang, ear=FAST + EAR + RATE, state=st)


def shot(a, n):
    a.p.wait_for_timeout(400)
    a.shot('ck_' + n)
    got.append('ck_' + n)


ends = lambda p: p.evaluate("Object.entries(kk.my().lv).filter(([k,v])=>v.end).map(([k])=>k-100).sort((a,b)=>a-b)")
text = lambda p, q: p.evaluate("q=>document.querySelector(q)?.innerText||''", q)

# 第一次用：第 1 課的封面就看得到
a = app()
p = a.p
p.evaluate('kk.go("lesson",{no:101})')
shot(a, '第一課')
ok('第一次用，第 1 課封面有「先考一考」', '先考一考' in text(p, '.foot'))
a.tap('[data-a=check]')
ok('按了就到考一考', '會的就不用再上' in text(p, '.mid'))
a.tap('.foot .cta'); a.tap('[data-a=skip]'); a.tap('[data-a=skip]'); a.tap('[data-a=skip]', 700)
shot(a, '都不會')
ok('連續三句不會就停，一課都沒打勾：%s' % text(p, '.res h1'), ends(p) == [] and '從頭開始' in text(p, '.res h1'))
a.tap('.foot .cta', 700)
ok('接著上第 1 課', '第 1 課' in text(p, '.tag'))
err = a.err[:]
a.close()

# 上過 5 課：開頭先講舊的、停一下、休息再回來、考一考
a = app(5)
p = a.p
p.evaluate('kk.go("lesson",{no:106})')
shot(a, '封面')
ok('封面有說開頭先講幾句：%s' % text(p, '.mid .note'), '4 句' in text(p, '.mid .note'))
a.tap('.foot .cta')
ok('第一句是舊的：%s' % text(p, '.tag').replace('\u3000', ' '), '先講之前學的' in text(p, '.tag'))
p.go_back(); p.wait_for_timeout(400)
p.evaluate('kk.go("lesson",{no:106})'); p.wait_for_timeout(400)
a.tap('[data-a=new]')
ok('選「直接上新的」就沒有舊的：%s' % text(p, '.tag'), '之前學的' not in text(p, '.tag'))
p.go_back(); p.wait_for_timeout(400)
at = p.evaluate("(async()=>(await import('./js/steps.js')).zeroSteps(kk.C().zby[106]).findIndex(x=>x.k==='pause'))()")
p.evaluate('n=>{kk.my().lv[106]={at:n}}', at)
p.evaluate('kk.go("lesson",{no:106})'); p.wait_for_timeout(400)
a.tap('.foot .cta', 700)
shot(a, '停一下')
ok('停一下，列出 %d 樣剛剛學的' % p.locator('.rows .it').count(), '停一下' in text(p, '.tag') and p.locator('.rows .it').count() > 1)
a.tap('[data-a=rest]', 700)
ok('先休息：回到首頁，首頁寫「%s」' % text(p, '.hero .cta'), p.evaluate('document.body.dataset.v') == 'home' and '接著上次上' in text(p, '.hero .cta'))
a.tap('.hero .cta', 600); a.tap('.foot .cta', 700)
ok('接著上，回到剛剛停的地方', '停一下' in text(p, '.tag'))
a.tap('.foot .cta', 700)
ok('按繼續就往下', '停一下' not in text(p, '.tag'))
p.go_back(); p.wait_for_timeout(500)
a.tap('[data-check]', 600); a.tap('.foot .cta', 600)
shot(a, '考')
a.tap('.lamp', 900)
shot(a, '講對')
ok('講對了', '講對了' in text(p, '.tag'))
a.tap('.foot .cta', 600)
p.evaluate('window.__miss=1;window.__pts=.3')
a.tap('.lamp', 900)
shot(a, '講不一樣')
ok('沒聽清楚，先停住，不顯示答案', p.locator('.lamp').count() == 1 and not p.locator('[data-a=yes]').count())
a.tap('[data-a=show]', 600)
ok('沒聽出來，可以自己說會不會', p.locator('[data-a=yes]').count() == 1 and p.locator('[data-a=no]').count() == 1)
a.tap('[data-a=yes]', 600)
for _ in range(3):
    a.tap('[data-a=skip]', 600)
shot(a, '考完')
ok('會的兩課打勾了：%s' % text(p, '.res h1'), ends(p) == [1, 2, 3, 4, 5, 6, 7] and '有 2 課' in text(p, '.res h1'))
ok('下一課是第 8 課：%s' % text(p, '.foot .cta'), '第 8 課' in text(p, '.foot .cta'))
a.tap('.foot .cta', 700)
shot(a, '第八課')
ok('考過的課，之後開頭也會再叫他講', '4 句' in text(p, '.mid .note'))
err += a.err
a.close()

# 不出聲也能考
a = app(18, quiet=True)
p = a.p
ok('剩兩課就不用考了', p.locator('[data-check]').count() == 0)
p.evaluate('kk.go("check")'); p.wait_for_timeout(500)
a.tap('.foot .cta', 500); shot(a, '不出聲')
lay(p, True); p.wait_for_timeout(600); a.tap('.foot .cta', 600)
lay(p, True); p.wait_for_timeout(600); a.tap('.foot .cta', 800)
shot(a, '全會')
ok('全部都會：%s' % text(p, '.res p'), len(ends(p)) == 20 and '場合' in text(p, '.foot .cta'))
a.tap('.foot .cta', 700)
ok('回到首頁', p.evaluate('document.body.dataset.v') == 'home')
p.evaluate('kk.go("check")'); p.wait_for_timeout(600)
ok('都會了還跑來考：直接回首頁', p.evaluate('document.body.dataset.v') == 'home')
err += a.err
a.close()
ok('沒有錯誤 %s' % err[:3], not err)
print(sheet(got, 'check_' + lang, 6, 320))
print('全部過' if not bad else '%d 項沒過' % bad)
sys.exit(1 if bad else 0)
