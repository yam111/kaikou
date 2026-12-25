# 產生 sw.js：版本號＝所有要離線用的檔案算出來的指紋，內容有變手機才會換新版。commit 前由 pre-commit 自動跑。
import glob, hashlib, json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
files = ['index.html', 'manifest.webmanifest', 'credits.html'] + sorted(f.replace('\\', '/') for p in ('css/*.css', 'js/*.js', 'data/*.json', 'icons/*.png', 'sfx/*.mp3') for f in glob.glob(p))
files = [f for f in files if os.path.exists(f)]
h = hashlib.sha1()
for f in files:
    b = open(f, 'rb').read()
    h.update(f.encode() + (b if f.endswith(('.png', '.mp3')) else b.replace(b'\r\n', b'\n')))
SW = """// 這個檔由 tools/release.py 產生，不要手改。
// 程式和課文跟著版本走；聲音檔的檔名就是內容的指紋，抓過一次就一直留著，改版不用重抓。
const V = 'kk-%s', AUDIO = 'kk-audio';
const SHELL = %s;
self.addEventListener('install', e => e.waitUntil(caches.open(V).then(c => c.addAll(SHELL.map(u => new Request(u, { cache: 'reload' })))).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith('kk-') && k !== V && k !== AUDIO).map(k => caches.delete(k)))).then(() => self.clients.claim())));
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  if (u.pathname.includes('/audio/')) {
    e.respondWith(caches.open(AUDIO).then(async c => {
      const hit = await c.match(e.request);
      if (hit) return hit;
      const r = await fetch(e.request);
      if (r.status === 200) c.put(e.request, r.clone()).catch(() => {});
      return r;
    }));
    return;
  }
  e.respondWith(caches.open(V).then(c => c.match(e.request, { ignoreSearch: true })).then(r => r || fetch(e.request)));
});
""" % (h.hexdigest()[:10], json.dumps(['./'] + files, ensure_ascii=False))
old = open('sw.js', encoding='utf-8').read() if os.path.exists('sw.js') else ''
if old != SW:
    open('sw.js', 'w', encoding='utf-8', newline='\n').write(SW)
print('sw.js 版本 %s、%d 個檔' % (h.hexdigest()[:10], len(files)))
