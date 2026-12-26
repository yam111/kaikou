# 離線測試：開一次 → 上一課（聲音會先抓好、語音辨識下載好）→ 斷網 → 重新打開 → 還能上課、放聲音、聽他講話。用法：python test/offline.py [網址]
import sys
from hear import MIC
from shot import serve
from playwright.sync_api import sync_playwright
sys.stdout.reconfigure(encoding='utf-8')
s, url = (None, sys.argv[1]) if len(sys.argv) > 1 else serve()
url = url.split('?')[0]
pw = sync_playwright().start()
b = pw.chromium.launch(args=['--autoplay-policy=no-user-gesture-required', '--mute-audio'])
c = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
p = c.new_page(); err = []; bad = 0
p.add_init_script(MIC)
p.on('pageerror', lambda e: err.append('頁面錯誤：' + str(e)))


def ok(t, x):
    global bad
    bad += not x
    print('✓' if x else '✗', t)


p.goto(url); p.wait_for_selector('.pick2', timeout=20000)
p.evaluate("()=>navigator.serviceWorker.ready.then(()=>1)"); p.wait_for_timeout(800)
p.evaluate("()=>{kk.st().seen.hi=1;kk.st().seen.how=1}")
p.reload(); p.wait_for_selector('.hero')                               # 第二次打開才由離線檔接手
ok('離線檔接手', p.evaluate("()=>!!navigator.serviceWorker.controller"))
p.evaluate("()=>kk.go('lesson',{no:101})"); p.wait_for_timeout(500)
p.locator('[data-a=go]').click(); p.wait_for_timeout(4000)
n = p.evaluate("()=>caches.open('kk-audio').then(c=>c.keys()).then(k=>k.length)")
ok('上課時先抓好聲音 %d 個' % n, n > 5)
for _ in range(600):                                                      # 語音辨識下載好（線上版要抓 60 MB）
    e = p.evaluate("import('./js/ear.js').then(E=>({...E.EAR}))")
    if e['s'] == 'ok':
        break
    p.wait_for_timeout(500)
ok('語音辨識下載好了，花 %.1f 秒' % (e.get('get', 0) / 1000), e['s'] == 'ok')
hear = '''async()=>{const E=await import('./js/ear.js'),u=await import('./js/ui.js');for(let i=0;i<100&&E.EAR.s!=='ok';i++)await new Promise(r=>setTimeout(r,200));
  const x=u.C().zero[0].steps.find(s=>s.k==='block');window.__say='audio/ja/'+x.a[0]+'.mp3';const r=await E.listen({lang:'ja',wants:[x.t]}).result;return[r.fit?.[0],r.alts,r.err||'']}'''
r = p.evaluate(hear)
ok('聽得到講話 %s' % r, r[0] is not None and r[0] <= 3)
c.set_offline(True)
p.reload(); p.wait_for_selector('.hero', timeout=8000)
ok('斷網後打開，看得到 %d 課' % p.locator('.path [data-z]').count(), p.locator('.path [data-z]').count() == 20)
ok('斷網後放得出聲音', p.evaluate("async()=>{const u=await import('./js/ui.js');return await u.speak(u.C().zero[0].steps.find(s=>s.k==='block'))!==false}"))
r = p.evaluate(hear)
ok('斷網後聽得到講話 %s' % r, r[0] is not None and r[0] <= 3)
p.evaluate("()=>kk.go('lesson',{no:101})"); p.wait_for_timeout(500); p.locator('[data-a=go]').click(); p.wait_for_timeout(900)
ok('斷網後上過的課看得到圖', p.evaluate("()=>[...document.querySelectorAll('.ill img')].some(i=>i.naturalWidth>0)||!!document.querySelector('.ill .fr')"))
p.evaluate("()=>kk.go('level',{no:11})"); p.wait_for_timeout(400)
ok('斷網後場合頁打得開', p.locator('.path [data-p]').count() == 5)
ok('作者名單頁', p.evaluate("()=>fetch('credits.html').then(r=>r.status)") == 200)
ok('沒有錯誤 %s' % err[:3], not err)
b.close(); pw.stop()
if s: s.shutdown()
sys.exit(1 if bad else 0)
