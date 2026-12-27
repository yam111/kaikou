# 聲音第一次沒抓到（伺服器剛好在忙、訊號閃一下）：會自己再抓一次；真的抓不到就說一聲、畫面照樣往下。
# python test/again.py　　蘋果核心：KK_WEBKIT=1
import sys
from shot import App
sys.stdout.reconfigure(encoding='utf-8')
bad = 0


def ok(t, x, more=''):
    global bad
    bad += not x
    print('✓' if x else '✗', t, more, flush=True)


PLAY = '''async u => { const V = await import('./js/voice.js'); let n = 0; const f = () => n++; addEventListener('kk-silent', f);
  const t = performance.now(), r = await Promise.race([V.play(u), new Promise(f => setTimeout(() => f('沒有回來'), 15000))]); removeEventListener('kk-silent', f); return [r, n, Math.round(performance.now() - t)]; }'''
CASES = [  # 名稱, 第幾次給什麼（最後一個一直重複）, 播得出來嗎, 說幾次抓不到, 要抓幾次
    ('第一次 503、第二次好了', [503, 200], True, 0, 2),
    ('第一次斷線、第二次好了', [0, 200], True, 0, 2),
    ('一直 503', [503], False, 1, 2),
    ('一直斷線', [0], False, 1, 2),
    ('沒有這個檔（404）', [404], False, 1, 1),
    ('一次就好', [200], True, 0, 1)]


def give(seq, n):
    def h(r):
        x = seq[min(n[0], len(seq) - 1)]
        n[0] += 1
        r.abort() if x == 0 else r.continue_() if x == 200 else r.fulfill(status=x, body='')
    return h


a = App('ja')
a.p.locator('body').click(position={'x': 5, 'y': 5})                       # 手指點過一次才准播
a.p.wait_for_timeout(300)
urls = a.p.evaluate("import('./js/ui.js').then(u => u.C().zero[0].steps.filter(s => s.k === 'block').map(s => s.a[0]).slice(0, 9))")
urls = [u if '/' in u else 'audio/ja/%s.mp3' % u for u in urls]
urls = list(dict.fromkeys(urls))
while len(urls) <= len(CASES):                                             # 方塊不夠就再拿後面的課
    more = a.p.evaluate("n => import('./js/ui.js').then(u => u.C().zero[n].steps.filter(s => s.k === 'block').map(s => s.a[0]))", len(urls) // 3 + 1)
    urls = list(dict.fromkeys(urls + ['audio/ja/%s.mp3' % u for u in more]))
can = a.p.evaluate(PLAY, urls.pop())[0]                                    # 這台電腦上的蘋果核心放不出 mp3：那就只看抓了幾次、有沒有說一聲
if can is not True:
    print('　這個核心在這台電腦上放不出聲音，只看抓幾次')
for (name, seq, good, say, want), u in zip(CASES, urls):
    n = [0]
    pat = '**/' + u.split('/')[-1] + '*'
    a.p.route(pat, give(seq, n))
    r, silent, ms = a.p.evaluate(PLAY, u)
    a.p.unroute(pat)
    ok(name, r is (good and can is True) and silent == say and n[0] == want, '抓 %d 次、播 %s、說抓不到 %d 次、%d 毫秒' % (n[0], r, silent, ms))
    if not good:                                                           # 沒播成的不能記著，訊號回來再按就要有聲音
        r, silent, ms = a.p.evaluate(PLAY, u)
        ok('　網路回來再按一次有聲音', r is (can is True) and silent == 0)
a.close()

# 真的上一課：每個聲音第一次都給 503，照樣聽得到、沒有「抓不到」的提示
a = App('ja'); seen = {}


def first503(r):
    k = r.request.url
    seen[k] = seen.get(k, 0) + 1
    r.fulfill(status=503, body='') if seen[k] == 1 else r.continue_()


a.p.route('**/audio/**', first503)
a.p.evaluate("()=>{kk.st().seen.hi=1;kk.st().seen.how=1;window.__sil=0;addEventListener('kk-silent',()=>window.__sil++)}")
a.p.evaluate("()=>kk.go('lesson',{no:101})"); a.p.wait_for_timeout(500)
a.p.locator('[data-a=go]').click(); a.p.wait_for_timeout(5000)
ok('上課時每個聲音第一次都失敗，照樣聽得到', a.p.evaluate('window.__sil') == 0 and any(v > 1 for v in seen.values()), '抓過 %d 個、再抓一次的 %d 個' % (len(seen), sum(v > 1 for v in seen.values())))
e = [x for x in a.err if '503' not in x and '404' not in x and 'Failed to load resource' not in x]
ok('沒有別的錯誤', not e, str(e[:3]) if e else '')
a.close()
print('全部通過' if not bad else '有 %d 個沒過' % bad)
sys.exit(bool(bad))
