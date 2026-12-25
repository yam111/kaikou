// 這個檔由 tools/release.py 產生，不要手改。
// 程式和課文跟著版本走；聲音檔的檔名就是內容的指紋，抓過一次就一直留著，改版不用重抓。
const V = 'kk-0773d2e968', AUDIO = 'kk-audio';
const SHELL = ["./", "index.html", "manifest.webmanifest", "credits.html", "css/app.css", "css/signs.css", "data/en.json", "data/ja.json", "icons/180.png", "icons/192.png", "icons/512.png", "js/app.js", "js/ear.js", "js/lesson.js", "js/match.js", "js/nav.js", "js/path.js", "js/pics.js", "js/pocket.js", "js/sim.js", "js/stage.js", "js/steps.js", "js/store.js", "js/text.js", "js/ui.js", "js/voice.js", "sfx/on.mp3"];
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
