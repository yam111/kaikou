# 產生 sw.js：版本號＝所有要離線用的檔案算出來的指紋，內容有變手機才會換新版。commit 前由 pre-commit 自動跑。
import glob, hashlib, json, os, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
# 每一頁的名字不能重複：後面那個會蓋掉前面那個，按下去就跑錯頁（考日檢和練口說都叫 drill，錯過一次）
page = [(n, f) for f in sorted(glob.glob('js/*.js')) for n in re.findall(r"^\s*view\('([^']+)'", open(f, encoding='utf-8').read(), re.M)]
twice = {n: [f for m, f in page if m == n] for n, _ in page if [m for m, _ in page].count(n) > 1}
if twice:
    raise SystemExit('✗ 兩頁用了同一個名字：%s' % twice)
lost = {n: f for f in glob.glob('js/*.js') if 'ills' not in f for n in re.findall(r"\bgo\('([^']+)'", open(f, encoding='utf-8').read()) if n not in {m for m, _ in page}}
if lost:
    raise SystemExit('✗ 要去的那一頁不存在：%s' % lost)
files = ['index.html', 'manifest.webmanifest', 'credits.html', 'ear/ort.js', 'ear/ja.json', 'ear/en.json'] + sorted(f.replace('\\', '/') for p in ('css/*.css', 'js/*.js', 'data/*.json', 'icons/*.png', 'sfx/*.mp3') for f in glob.glob(p))
files = [f for f in files if os.path.exists(f)]
later = [f for f in files if re.search(r'data/(ja|en)(\d|_[stx])\.json$|css/signs2\.css$', f)]      # 進階的場合、故事、短劇、考日檢：不跟著一起裝，用到才抓，抓過就留著
h = hashlib.sha1()
for f in files:
    b = open(f, 'rb').read()
    h.update(f.encode() + (b if f.endswith(('.png', '.mp3')) else b.replace(b'\r\n', b'\n')))
SW = """// 這個檔由 tools/release.py 產生，不要手改。
// 程式和課文跟著版本走；聲音和插圖的檔名就是內容的指紋，抓過一次就一直留著，改版不用重抓。
const V = 'kk-%s', AUDIO = 'kk-audio';
const SHELL = %s;
const LATER = %s;
self.addEventListener('install', e => e.waitUntil(caches.open(V).then(c => c.addAll(SHELL.map(u => new Request(u, { cache: 'reload' })))).then(() => self.skipWaiting())));
// 換上新版：開著的畫面先問一聲。會回話的自己找時機換（上課上到一半不打斷），不會回話的是很舊的版本，直接幫它換。
self.addEventListener('activate', e => e.waitUntil((async () => {
  const old = (await caches.keys()).filter(k => k.startsWith('kk-') && k !== V && k !== AUDIO);
  await Promise.all(old.map(k => caches.delete(k)));
  await self.clients.claim();
  if (!old.length) return;
  for (const c of await self.clients.matchAll({ type: 'window' })) {
    const ok = await new Promise(r => { const m = new MessageChannel(); m.port1.onmessage = () => r(true); setTimeout(() => r(false), 1500); c.postMessage('kk-new', [m.port2]); });
    if (!ok) c.navigate(c.url).catch(() => {});                            // 不能等它：這裡還沒結束，新畫面的請求會一直排隊
  }
})()));
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  if (/\\/ear\\/.+\\.bin$/.test(u.pathname)) return;                        // 語音辨識的模型很大，ear-work.js 自己存（在 ear-1 那一格）
  if (/\\/(audio|img)\\//.test(u.pathname)) {
    e.respondWith(caches.open(AUDIO).then(async c => {
      const hit = await c.match(e.request);
      if (hit) return hit;
      const r = await fetch(e.request);
      if (r.status === 200) c.put(e.request, r.clone()).catch(() => {});
      return r;
    }));
    return;
  }
  e.respondWith(caches.open(V).then(async c => {
    const hit = await c.match(e.request, { ignoreSearch: true });
    if (hit) return hit;
    if (!LATER.some(f => u.pathname.endsWith('/' + f))) return fetch(e.request);
    const r = await fetch(e.request, { cache: 'no-cache' });               // 進階的場合：第一次用到才抓，抓過就留著，沒網路也能上
    if (r.status === 200) c.put(e.request, r.clone()).catch(() => {});
    return r;
  }));
});
""" % (h.hexdigest()[:10], json.dumps(['./'] + [f for f in files if f not in later], ensure_ascii=False), json.dumps(later, ensure_ascii=False))
old = open('sw.js', encoding='utf-8').read() if os.path.exists('sw.js') else ''
if old != SW:
    open('sw.js', 'w', encoding='utf-8', newline='\n').write(SW)
print('sw.js 版本 %s、%d 個檔' % (h.hexdigest()[:10], len(files)))
