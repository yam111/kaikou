# 語音辨識第一次要下載：網路很慢、沒網路、下載到一半關掉、換語言、離線再打開，畫面和收音都要對。
# python test/get.py [shot]　　shot＝截圖
import json, os, re, sys, time
import shot
from shot import App
from hear import MIC
from walk import lay

RATE = [0]                                                                # 一秒給幾 MB，0＝不限
GOT = []                                                                  # 伺服器給過哪幾塊


class Slow(shot.H):
    def copyfile(self, src, out):
        if '/ear/' not in self.path or '.bin' not in self.path:
            return super().copyfile(src, out)
        GOT.append(self.path.split('/')[-1].split('?')[0])
        while True:
            b = src.read(65536)
            if not b:
                return
            try:
                out.write(b)
            except OSError:
                return                                                     # 那邊不要了
            if RATE[0]:
                time.sleep(len(b) / 1e6 / RATE[0] * 2)                     # 同時抓兩塊，各分一半


shot.H = Slow
pic = 'shot' in sys.argv
bad = []


def ok(t, x, more=''):
    print('✓' if x else '✗', t, more, flush=True)
    if not x:
        bad.append(t)


def text(a, sel):
    n = a.p.locator(sel)
    return re.sub(r'\s+', ' ', n.first.inner_text()).strip() if n.count() and n.first.is_visible() else ''


def ear(a):
    return a.p.evaluate("import('./js/ear.js').then(E => ({ ...E.EAR }))")


def ready(a, sec=90, want='ok'):
    for _ in range(sec * 5):
        if ear(a)['s'] == want:
            return a.p.wait_for_timeout(300)
        a.p.wait_for_timeout(200)
    raise SystemExit('等不到 %s：%s' % (want, ear(a)))


def to_say(a, no=101, sel='.lamp'):
    """進第一課，一路按到要他開口的地方"""
    if no:
        a.p.evaluate("kk.go('lesson',{no:%d})" % no)
    for _ in range(80):
        a.p.wait_for_timeout(300)
        got = a.p.evaluate("""sel => { const v = s => [...document.querySelectorAll(s)].filter(e => e.offsetParent && !e.disabled), l = v(sel)[0];
          if (l && !l.classList.contains('rest')) return true;
          if (v('.bank')[0]) return '排';
          const o = v('.opts [data-a],.pick [data-a]').find(e => e.dataset.a === window.__ok || e.innerText.trim() === window.__ok), c = o || v('.foot .cta')[0];
          c?.click(); return false; }""", sel)
        if got == '排':
            lay(a.p, True)
        elif got:
            return True
    return False


def main():
    d = json.load(open('data/ja.json', encoding='utf-8'))
    m = {}
    for l in d['zero'] + d['man']:
        for s in l['steps']:
            for x in s.get('lines') or s.get('items') or [s]:
                if x.get('t') and x.get('a'):
                    m.setdefault(re.sub(r'\[[^\]]*\]|[<>]|\s', '', x['t']), x['a'][0])
    say = 'window.__map=%s;window.__say=()=>window.__map[window.__ok]&&"audio/ja/"+window.__map[window.__ok]+".mp3";' % json.dumps(m)
    st = {'v': 1, 'lang': 'ja', 'seen': {'hi': 1}}

    print('—— 網路很慢 ——')
    RATE[0] = 1.5
    a = App('ja', ear=MIC + say, state=st)
    a.p.wait_for_timeout(2500)
    t = text(a, '.earbar')
    ok('首頁看得到下載進度', '下載中' in t and '61 MB' in t, t)
    if pic:
        a.shot('get_1')
    ok('走到第一次開口的地方', to_say(a))
    a.p.locator('.lamp').last.click()
    a.p.wait_for_timeout(500)
    ok('按燈說下載到哪', '下載中' in text(a, '.lamphint'), text(a, '.lamphint'))
    ok('可以先不用麥克風', '先不用麥克風' in text(a, '.heard'), text(a, '.heard'))
    if pic:
        a.shot('get_2')
    a.p.locator('.lamp').last.click()                                      # 等不及又按一次：不能說沒聽到聲音
    a.p.wait_for_timeout(300)
    ok('再按一次不會亂講話', '沒聽到' not in text(a, '.heard') and '下載中' in text(a, '.lamphint'), text(a, '.heard'))
    RATE[0] = 0
    ready(a)
    a.p.wait_for_timeout(700)
    ok('下載好自己開始聽', a.p.evaluate('window.__mics') == 1, '開麥克風 %d 次' % a.p.evaluate('window.__mics'))
    for _ in range(100):
        a.p.wait_for_timeout(200)
        if a.p.evaluate("!!localStorage.KKEAR"):
            break
    r = a.p.evaluate("JSON.parse(localStorage.KKEAR)[0]")
    ok('而且聽對了', r.get('fit') and r['fit'][0] <= 3, json.dumps([r.get('want'), r.get('alts'), r.get('fit'), r.get('err')], ensure_ascii=False))
    ok('沒有錯誤', not a.err, a.err[:3])
    n = len(GOT)

    print('—— 再打開一次（已經下載過）——')
    a.p.reload()
    ready(a, 30)
    ok('不用再下載', len(GOT) == n, '又抓了 %d 塊' % (len(GOT) - n))
    ok('首頁不顯示下載', text(a, '.earbar') == '', text(a, '.earbar'))

    print('—— 換英文、下載到一半換回日文 ——')
    RATE[0] = 8
    a.p.locator('[data-lang=en]').click()
    a.p.wait_for_timeout(4000)
    e = ear(a)
    ok('開始下載英文', e['s'] == 'get' and e['lang'] == 'en' and e['p'] > 0, json.dumps(e, ensure_ascii=False)[:120])
    if pic:
        a.shot('get_3')
    a.p.locator('[data-lang=ja]').click()
    ready(a, 30)
    ok('日文馬上能用', ear(a)['lang'] == 'ja')
    had = [x for x in GOT[n:] if x.startswith('en-')]
    RATE[0] = 0
    a.p.locator('[data-lang=en]').click()
    ready(a, 60)
    ok('英文接著抓好', ear(a)['lang'] == 'en', '前後共抓 %d 塊（英文 5 塊）' % len([x for x in GOT[n:] if x.startswith('en-')]))
    a.p.locator('[data-lang=ja]').click()
    ready(a, 30)

    print('—— 沒網路再打開 ——')
    a.err.clear()
    a.c.route('**/ear/*.bin', lambda r: r.abort())
    a.p.reload()
    ready(a, 30)
    ok('沒網路也能聽', True)
    a.close()

    print('—— 第一次就沒網路 ——')
    a = App('ja', ear=MIC + say, state=st)
    a.c.route('**/ear/*.bin', lambda r: r.abort())
    a.p.evaluate("caches.delete('ear-1')")
    a.p.reload()
    ready(a, 30, 'bad')
    t = text(a, '.earbar')
    ok('首頁說清楚', '還沒下載好' in t, t)
    if pic:
        a.shot('get_4')
    to_say(a)
    a.p.locator('.lamp').last.click()
    a.p.wait_for_timeout(9000)
    ok('上課時也說清楚', '還沒下載好' in text(a, '.heard'), text(a, '.heard'))
    if pic:
        a.shot('get_5')
    a.p.locator('[data-a=nomic]').click()
    a.p.wait_for_timeout(1200)
    ok('先不用麥克風：改成看著念、再用點的', a.p.locator('[data-a=said]').count() > 0)
    a.c.unroute('**/ear/*.bin')
    a.p.evaluate("dispatchEvent(new Event('online'))")                     # 網路回來了
    ready(a, 60)
    a.p.locator('[data-a=said]').last.click()
    a.p.wait_for_timeout(400)
    to_say(a, 0)
    ok('下載好了又會用麥克風', a.p.locator('.lamp:visible').count() > 0)
    a.close()
    print('全部照預期' if not bad else '不對：' + '、'.join(bad))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
