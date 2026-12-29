// 這個檔由 tools/release.py 產生，不要手改。
// 程式和課文跟著版本走；聲音和插圖的檔名就是內容的指紋，抓過一次就一直留著，改版不用重抓。
const V = 'kk-084ba066a3', AUDIO = 'kk-audio';
const SHELL = ["./", "index.html", "manifest.webmanifest", "credits.html", "ear/ort.js", "ear/ja.json", "ear/en.json", "css/app.css", "css/signs.css", "data/en.json", "data/ja.json", "icons/180.png", "icons/192.png", "icons/512.png", "js/app.js", "js/ear-work.js", "js/ear.js", "js/exam.js", "js/excard.js", "js/excompose.js", "js/exsay.js", "js/exwrite.js", "js/fit.js", "js/hear.js", "js/ill.js", "js/ills.js", "js/ja-diff.js", "js/kana.js", "js/lesson.js", "js/match.js", "js/mic-tap.js", "js/mic.js", "js/nav.js", "js/particles.js", "js/path.js", "js/patterns.js", "js/phones.js", "js/pics.js", "js/plan.js", "js/pocket.js", "js/rate.js", "js/reply-sets.js", "js/reply.js", "js/say.js", "js/show.js", "js/sim.js", "js/slips.js", "js/stage.js", "js/steps.js", "js/store.js", "js/story.js", "js/talk.js", "js/text.js", "js/tiles.js", "js/ui.js", "js/usage-data.js", "js/usage.js", "js/voice.js", "js/words.js", "sfx/on.mp3"];
const LATER = ["css/signs2.css", "data/en2.json", "data/en3.json", "data/en_g1.json", "data/en_g2.json", "data/en_s.json", "data/en_t.json", "data/ja2.json", "data/ja3.json", "data/ja_n3.json", "data/ja_n4.json", "data/ja_n5.json", "data/ja_s.json", "data/ja_t.json"];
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
  if (/\/ear\/.+\.bin$/.test(u.pathname)) return;                        // 語音辨識的模型很大，ear-work.js 自己存（在 ear-1 那一格）
  if (/\/(audio|img)\//.test(u.pathname)) {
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
