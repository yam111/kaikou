# 手機上裝著舊版，換成新版會怎樣。用法：python test/upgrade.py [舊版的 git 名字，預設 origin/master]
#   1 舊版開過、有進度 → 新版上線 → 再打開一次：要自己換成新畫面、進度還在
#   2 新版上課上到一半，又有更新 → 不能打斷；回到首頁才換
import functools, http.server, io, json, os, re, shutil, socketserver, subprocess, sys, tarfile, threading
from playwright.sync_api import sync_playwright
sys.stdout.reconfigure(encoding='utf-8')
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP = 'C:/tmp/kaikou/up/'
REV = (sys.argv + ['origin/master'])[1]


def tree(name, rev=None):
    """把一個版本放到暫存資料夾；聲音、插圖和語音辨識的模型都從專案裡拿"""
    d = TMP + name
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    if rev:
        b = subprocess.run(['git', 'archive', rev, '--', 'index.html', 'manifest.webmanifest', 'credits.html', 'sw.js', 'css', 'js', 'data', 'icons', 'sfx'], cwd=ROOT, capture_output=True, check=True).stdout
        tarfile.open(fileobj=io.BytesIO(b)).extractall(d, filter='data')
    else:
        for x in ('css', 'js', 'data', 'icons', 'sfx'):
            shutil.copytree(os.path.join(ROOT, x), d + '/' + x)
        for x in ('index.html', 'manifest.webmanifest', 'credits.html', 'sw.js'):
            shutil.copy(os.path.join(ROOT, x), d)
    return d


now = {'d': ''}


class H(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, '.js': 'text/javascript', '.webmanifest': 'application/manifest+json', '.mp3': 'audio/mpeg', '.json': 'application/json'}

    def translate_path(self, path):
        self.directory = ROOT if '/audio/' in path or '/ear/' in path or '/img/' in path else now['d']
        return super().translate_path(path)

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def log_message(self, *a): pass


s = socketserver.ThreadingTCPServer(('127.0.0.1', 0), H)
s.daemon_threads = True
threading.Thread(target=s.serve_forever, daemon=True).start()
url = 'http://127.0.0.1:%d/' % s.server_address[1]
old, new = tree('old', REV), tree('new')
open(new + '/css/app.css', 'a', encoding='utf-8').write('\nbody{--new:1}\n')                    # 記號：畫面上真的是新版
newer = tree('newer')                                                     # 再下一版：只改一個字，版本號跟著變
p = newer + '/css/app.css'
open(p, 'a', encoding='utf-8').write('\nbody{--newer:1}\n')
t = open(newer + '/sw.js', encoding='utf-8').read()
open(newer + '/sw.js', 'w', encoding='utf-8').write(re.sub(r"kk-[0-9a-f]{10}", 'kk-ffffffffff', t))
fails = 0


def ok(t, x):
    global fails
    fails += not x
    print('✓' if x else '✗', t)


with sync_playwright() as pw:
    kit = pw.webkit if os.environ.get('KK_WEBKIT') else pw.chromium
    b = kit.launch(**({} if os.environ.get('KK_WEBKIT') else {'args': ['--autoplay-policy=no-user-gesture-required', '--mute-audio']}))
    c = b.new_context(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
    pg = c.new_page()
    err = []
    pg.on('pageerror', lambda e: err.append(str(e)))
    now['d'] = old
    pg.goto(url)
    pg.wait_for_selector('.pg')
    pg.wait_for_function("navigator.serviceWorker.controller || navigator.serviceWorker.ready.then(()=>true)", timeout=30000)
    pg.wait_for_timeout(1500)
    pg.evaluate("(()=>{kk.my().lv[11]={seen:1,tries:2,pass:1};kk.my().item['s:11:0']={s:1,due:1,n:1}})()")     # 離開時它自己會存
    pg.goto('about:blank')
    pg.goto(url)
    pg.wait_for_selector('.pg')
    pg.wait_for_timeout(800)
    was = pg.evaluate("document.body.dataset.v")
    print('舊版打開是', was, '頁，由背景程式管：', pg.evaluate('!!navigator.serviceWorker.controller'))
    now['d'] = new                                                        # 新版上線
    pg.goto('about:blank')
    pg.goto(url)                                                          # 他再打開一次
    pg.wait_for_selector('.pg')
    first = pg.evaluate("document.body.dataset.v")
    want, got = re.search(r'kk-[0-9a-f]{10}', open(new + '/sw.js', encoding='utf-8').read()).group(), False
    for _ in range(200):                                                  # 開著不動，等它自己換：舊的離線檔清掉、畫面重新整理過
        try:
            if pg.evaluate("v=>caches.keys().then(k=>k.includes(v)&&k.filter(x=>x.startsWith('kk-')&&x!=='kk-audio').length===1&&performance.now()>1500&&!!getComputedStyle(document.body).getPropertyValue('--new')&&!!window.kk?.C?.()?.zero&&!!document.querySelector('.hi,.hero')&&import('./js/ear.js').then(E=>!!E.EAR))", want):
                got = True
                break
        except Exception:
            pass                                                          # 正在重新整理
        pg.wait_for_timeout(200)
    ok('再打開一次，先看到 %s，會自己換成新畫面（%s）' % (first, pg.evaluate("document.body.dataset.v")), got)
    if got:
        pg.wait_for_timeout(600)
        pg.screenshot(path='C:/tmp/kaikou/shots/upgrade.png')
        ok('舊的進度還在', pg.evaluate("JSON.parse(localStorage.KK1).ja.lv[11]?.pass") == 1)
        # 上課上到一半有更新
        pg.evaluate("(kk.st().seen.hi=1,0)")
        pg.goto('about:blank'); pg.goto(url); pg.wait_for_selector('.hero')
        pg.evaluate("window.__same=1;kk.go('lesson',{no:101})")
        pg.wait_for_selector('.ls')
        for _ in range(150):                                              # 等語音辨識的模型下載好
            if pg.evaluate("import('./js/ear.js').then(E=>E.EAR.s)") in ('ok', 'none'):
                break
            pg.wait_for_timeout(200)
        n = pg.evaluate("caches.open('ear-1').then(c=>c.keys()).then(k=>k.length)")
        now['d'] = newer
        pg.evaluate("navigator.serviceWorker.getRegistration().then(r=>r.update())")
        pg.wait_for_timeout(6000)
        ok('更新下載好了', 'kk-ffffffffff' in pg.evaluate("caches.keys()"))
        ok('上課上到一半有更新，沒有被打斷', pg.evaluate("window.__same===1 && !!document.querySelector('.ls')"))
        pg.evaluate("kk.back()")
        pg.wait_for_function("!window.__same && document.querySelector('.hero') && getComputedStyle(document.body).getPropertyValue('--newer')", timeout=15000)
        ok('回到首頁就換好了', True)
        m = pg.evaluate("caches.open('ear-1').then(c=>c.keys()).then(k=>k.length)")
        ok('語音辨識的模型留著，不用重抓（%d 塊）' % m, m == n == (0 if os.environ.get('KK_WEBKIT') else 7))     # Windows 的 Safari 核心沒有 Web Audio，不會下載
        n = pg.evaluate("performance.now()")
        pg.wait_for_timeout(2500)
        ok('不會一直重新整理', pg.evaluate("performance.now()") > n + 2000)
    ok('沒有錯誤 %s' % err[:3], not err)
    b.close()
print('全部過' if not fails else '%d 項沒過' % fails)
sys.exit(1 if fails else 0)
