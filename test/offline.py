# 離線測試：開一次 → 進一關（聲音會先抓好）→ 斷網 → 重新打開 → 還能看課、放聲音。用法：python test/offline.py [網址]
import sys
from shot import App, serve
from playwright.sync_api import sync_playwright
sys.stdout.reconfigure(encoding='utf-8')
s, url = (None, sys.argv[1]) if len(sys.argv) > 1 else serve()
url = url.split('?')[0]
pw = sync_playwright().start()
b = pw.chromium.launch(args=['--autoplay-policy=no-user-gesture-required', '--mute-audio'])
c = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
p = c.new_page(); err = []
p.on('pageerror', lambda e: err.append('頁面錯誤：' + str(e)))
p.goto(url); p.wait_for_selector('.sg', timeout=20000)
p.evaluate("()=>navigator.serviceWorker.ready.then(()=>1)"); p.wait_for_timeout(800)
p.reload(); p.wait_for_selector('.sg')                                # 第二次打開才由離線檔接手
print('離線檔接手：', p.evaluate("()=>!!navigator.serviceWorker.controller"))
p.evaluate("()=>window.kk.go('level',{no:1})"); p.wait_for_timeout(4000)
n = p.evaluate("()=>caches.open('kk-audio').then(c=>c.keys()).then(k=>k.length)")
print('先抓好的聲音 %d 個' % n)
c.set_offline(True)
p.reload(); p.wait_for_selector('.sg', timeout=8000)
print('斷網後打開：', p.evaluate("()=>document.querySelectorAll('.sg').length"), '塊招牌')
p.evaluate("()=>window.kk.go('learn',{no:1})"); p.wait_for_timeout(600)
print('斷網後放第一句：', p.evaluate("async()=>{const u=await import('./js/ui.js');return u.speak(u.C().by[1].say[0].s[0])}"))
print('作者名單頁：', p.evaluate("()=>fetch('credits.html').then(r=>r.status)"))
print('\n'.join(err) or '沒有錯誤')
b.close(); pw.stop()
if s: s.shutdown()
