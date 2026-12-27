# 在背景瀏覽器（看不到視窗）用手機尺寸打開 App，照步驟點、截圖。用法：python test/shot.py [ja|en]
import http.server, json, os, socketserver, sys, threading, functools
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = 'C:/tmp/kaikou/shots/'


class H(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, '.js': 'text/javascript', '.webmanifest': 'application/manifest+json', '.mp3': 'audio/mpeg', '.json': 'application/json'}

    def log_message(self, *a): pass

    def do_GET(self):
        # KK_SLOW=4：假裝手機很慢，每聽一次多花 4 倍時間（看收音會不會因為慢就提早收掉）
        n = os.environ.get('KK_SLOW')
        if not n or not self.path.split('?')[0].endswith('/js/ear-work.js'):
            return super().do_GET()
        s = open(ROOT + '/js/ear-work.js', encoding='utf-8').read()
        assert 'understand, level' in s
        s = s.replace('understand, level', 'understand as und_, level', 1) + '\nasync function understand(...a) { const t = performance.now(), r = await und_(...a); await new Promise(f => setTimeout(f, (performance.now() - t) * %s)); return r; }\n' % float(n)
        b = s.encode('utf-8')
        self.send_response(200)
        self.send_header('Content-Type', 'text/javascript')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)


def serve():
    while True:
        s = socketserver.ThreadingTCPServer(('127.0.0.1', 0), functools.partial(H, directory=ROOT))
        if s.server_address[1] > 10100:                                    # 瀏覽器會擋一些小號碼（像 6665），抽到就換一個
            break
        s.server_close()
    s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, 'http://127.0.0.1:%d/?nosw' % s.server_address[1]


def data(lang):
    """課文資料：進階的場合另外打包（data/ja2.json、ja3.json），併成一份"""
    d = json.load(open('data/%s.json' % lang, encoding='utf-8'))
    for n in '23':
        f = 'data/%s%s.json' % (lang, n)
        d['levels'] += json.load(open(f, encoding='utf-8'))['levels'] if os.path.exists(f) else []
    return d


# Windows 上的蘋果核心不能解 mp3（真的 iPhone 可以）：換成假的播放器，長度照檔案裡寫的算、快慢照 App 設的（沒有另外加快的測試就放五倍快），畫面的流程一樣走得完
FAKE = r"""(() => {
  const P = HTMLMediaElement.prototype, S = new WeakMap();
  const s = e => { let x = S.get(e); if (!x) S.set(e, x = { src: '', at: 0, on: 0, t: 0, dur: .5, rate: 1, slow: 1, end: false, ready: Promise.resolve() }); return x; };
  const v = x => x.rate >= 4 ? x.rate : x.rate * 5;
  const now = x => Math.min(x.dur, x.at + (x.on ? (performance.now() - x.t) / 1000 * v(x) : 0));
  const go = (e, x) => { clearTimeout(x.h); x.t = performance.now(); x.on = 1; x.end = false; x.h = setTimeout(() => { if (!x.on) return; x.at = x.dur; x.on = 0; x.end = true; e.dispatchEvent(new Event('ended')); }, (x.dur - x.at) * 1000 / v(x)); };
  // mp3 幾秒：檔頭有寫幾格就照格數，沒寫就照位元率
  const secs = b => {
    let i = b[0] === 73 && b[1] === 68 && b[2] === 51 ? 10 + (b[6] << 21 | b[7] << 14 | b[8] << 7 | b[9]) : 0;
    while (i < b.length - 4 && !(b[i] === 255 && (b[i + 1] & 224) === 224)) i++;
    const one = (b[i + 1] >> 3 & 3) === 3, two = (b[i + 1] >> 3 & 3) === 2, hz = [44100, 48000, 32000][b[i + 2] >> 2 & 3] / (one ? 1 : two ? 2 : 4);
    const k = (one ? [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320] : [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160])[b[i + 2] >> 4];
    for (let j = i; j < i + 60 && j < b.length - 12; j++) { const w = String.fromCharCode(b[j], b[j + 1], b[j + 2], b[j + 3]); if ((w === 'Xing' || w === 'Info') && b[j + 7] & 1) return (b[j + 8] << 24 | b[j + 9] << 16 | b[j + 10] << 8 | b[j + 11]) * (one ? 1152 : 576) / hz; }
    return k ? (b.length - i) * 8 / k / 1000 : b.length / 6000;
  };
  const def = (k, get, set) => Object.defineProperty(P, k, { configurable: true, get() { return get(s(this), this); }, set(v) { set?.(s(this), v, this); } });
  def('src', x => x.src, (x, v, e) => { clearTimeout(x.h); clearTimeout(x.p); x.src = v; x.at = x.on = 0; x.end = false; x.rate = x.slow; x.ready = fetch(v).then(r => r.arrayBuffer()).then(b => { x.dur = Math.max(.3, secs(new Uint8Array(b))); setTimeout(() => e.dispatchEvent(new Event('loadedmetadata')), 0); }).catch(() => {}); });      // 換檔案：還沒送出去的「停了」通知就不送了，跟真的瀏覽器一樣
  def('currentTime', now, (x, v, e) => { x.at = v; if (x.on) go(e, x); });
  def('playbackRate', x => x.rate, (x, v, e) => { x.at = now(x); x.rate = v; if (x.on) go(e, x); });
  def('defaultPlaybackRate', x => x.slow, (x, v) => { x.slow = v; });
  def('duration', x => x.dur);
  def('paused', x => !x.on);
  def('ended', x => x.end);
  P.play = function () { const x = s(this); return x.ready.then(() => { if (x.at >= x.dur) x.at = 0; go(this, x); }); };
  P.pause = function () { const x = s(this); if (!x.on) return; x.at = now(x); x.on = 0; clearTimeout(x.h); x.p = setTimeout(() => this.dispatchEvent(new Event('pause')), 0); };
})();"""


class App:
    def __init__(self, lang='ja', ear=None, quiet=False, state=None):
        # KK_URL＝改測線上版；KK_WEBKIT=1＝用 Safari 的核心（iPhone 用的那種）
        self.s, self.url = serve()
        self.url = os.environ.get('KK_URL') or self.url
        self.pw = sync_playwright().start()
        self.b = self.pw.webkit.launch() if os.environ.get('KK_WEBKIT') else self.pw.chromium.launch(args=['--autoplay-policy=no-user-gesture-required', '--mute-audio'])
        self.c = self.b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True, user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Mobile/15E148 Safari/604.1')
        self.p = self.c.new_page()
        self.err = []
        self.p.on('pageerror', lambda e: self.err.append('頁面錯誤：' + str(e)))
        self.p.on('console', lambda m: self.err.append('主控台：' + m.text) if m.type == 'error' else None)
        self.p.on('response', lambda r: self.err.append('抓不到 %s %s' % (r.status, r.url)) if r.status >= 400 else None)
        import json
        st = state or {'v': 1, 'lang': lang, 'set': {'quiet': quiet}}
        if os.environ.get('KK_WEBKIT') and os.name == 'nt':
            self.p.add_init_script(FAKE)
        self.p.add_init_script("if(!localStorage.KK1)localStorage.KK1=%s;%s" % (json.dumps(json.dumps(st)), ear or 'window.__ear=()=>new Promise(()=>{});'))
        self.p.goto(self.url)
        try:
            self.p.wait_for_selector('.pg', timeout=8000)
        except Exception:
            print('打不開：', self.err)
            raise
        self.p.wait_for_timeout(500)

    def shot(self, n, full=False):
        if full:
            h = self.p.evaluate("document.querySelector('#view').scrollHeight")
            self.p.set_viewport_size({'width': 390, 'height': min(max(844, h), 6000)})
            self.p.wait_for_timeout(250)
        self.p.screenshot(path=OUT + n + '.png')
        if full:
            self.p.set_viewport_size({'width': 390, 'height': 844})

    def tap(self, sel, wait=450):
        self.p.locator(sel).first.click(timeout=5000)
        self.p.wait_for_timeout(wait)

    def close(self):
        self.b.close(); self.pw.stop(); self.s.shutdown()


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    lang = sys.argv[1] if len(sys.argv) > 1 else 'ja'
    a = App(lang)
    a.shot(lang + '_1街')
    a.tap('.sg[data-no="11"]')
    a.shot(lang + '_2關')
    a.tap('[data-to=learn]')
    a.shot(lang + '_3骨架', full=True)
    print('\n'.join(a.err) or '沒有錯誤')
    a.close()
