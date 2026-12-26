# 有沒有哪裡會自己往下跳：每個畫面放著不碰，畫面動了就算錯。每次講完也都按一次「再念一次」，要能再講、再停住。
#   python test/still.py ja 101 [quiet]        一課
#   python test/still.py ja scene 11 [quiet]   一個場合
# 存檔用第一版留下來的樣子（那時候「自動」預設是開的，手機裡會一直留著）
import sys
from shot import App, data
from walk import EAR, FAST, RATE, lay, press, sheet
sys.stdout.reconfigure(encoding='utf-8')
WAIT = 3200                                                                # 放著多久（聲音六倍快，以前最久 1.6 秒就跳）
# 現在這個畫面是哪一個：換了一頁、多了一句話、按鈕換了，都算動了
SIG = """(()=>{const r=document.querySelector('.ls')||document.querySelector('.pg');if(!r)return null;const s=r.querySelector('.scr');if(s&&!s._id)s._id=(window.__sid=(window.__sid||0)+1);
  const f=r.querySelector('.foot'),b=f?[...f.querySelectorAll('[data-a],.lamp')].filter(e=>e.offsetParent):[];
  return {id:s?._id+'|'+r.querySelectorAll('.bub').length+'|'+b.map(e=>e.dataset.a||'燈').join(','),rest:b.length>0&&!r.querySelector('.lamp:not([data-s=idle])'),what:(r.querySelector('.tag')?.innerText||'')+'／'+(f?.innerText||'').replace(/\\s+/g,' ').slice(0,40),res:!!r.querySelector('.res')}})()"""
HIT = """(() => {
  const v = s => [...document.querySelectorAll(s)].filter(e => e.offsetParent && !e.disabled), ok = window.__ok;
  const yes = document.querySelector('.foot .opts .yes');
  if (!yes) {
    const k = v('.foot .opts [data-a^="k:"]')[0]; if (k) { window.__hit = k; return '選一句回答'; }
    const i = window.__info && v('.foot .opts [data-a]').find(e => e.innerText.trim() === window.__info); if (i) { window.__hit = i; return '選 ' + window.__info; }
    const o = v('.opts [data-a]').find(e => e.innerText.trim() === ok) || v('.pick [data-a]').find(e => e.dataset.a === ok || e.innerText.trim() === ok);
    if (o) { window.__hit = o; return '選 ' + ok; }
  }
  if (v('.bank')[0]) return '排';
  const c = v('.foot .two [data-a=next]')[0] || v('.foot .cta')[0]; if (c) { window.__hit = c; return '按 ' + c.innerText; }
  const l = v('.lamp')[0]; if (l && l.dataset.s === 'idle') { window.__hit = l; return '講'; }
  return '';
})()"""


def rest(p, ms=20000):
    for _ in range(ms // 100):
        s = p.evaluate(SIG)
        if s and (s['rest'] or s['res']):
            p.wait_for_timeout(120)
            if p.evaluate(SIG)['id'] == s['id']:
                return s
        p.wait_for_timeout(100)
    return p.evaluate(SIG)


def go(a, name, level=None):
    """走到結果頁。回傳 (自己跳的, 停下來幾次, 再念一次幾次, 截圖)"""
    p, bad, stops, more, done, got = a.p, [], 0, 0, set(), []
    for _ in range(400):
        s = rest(p)
        if s['res']:
            return bad, stops, more, got
        p.wait_for_timeout(WAIT)
        t = p.evaluate(SIG)
        stops += 1
        if t['id'] != s['id']:
            bad.append('%s → %s' % (s['what'], t['what']))
            continue                                                       # 它自己跳了：從新的畫面接著看
        again = p.locator('.foot [data-a=again]')
        if again.count() and s['id'] not in done:                          # 停在結果：再念一次，要能再講、再停在結果
            n = '%s_%02d' % (name, len(got)); a.shot(n); got.append(n)
            done.add(s['id'])
            p.evaluate("window.__hit=document.querySelector('.foot [data-a=again]')")
            press(p)
            more += 1
            if p.evaluate("document.querySelector('.mode')?.getAttribute('aria-pressed')") == 'true':      # 不出聲：再排（選）一次，排完停在結果
                p.wait_for_timeout(500)
                if p.locator('.bank').count():
                    lay(p, True)
                else:
                    p.locator('.foot .opts [data-a^="k:"]').first.tap()
                p.wait_for_timeout(420)
                done.add(rest(p)['id'])
                if not p.locator('.foot [data-a=next]').count():
                    bad.append('再排一次之後沒有停在結果：' + s['what'])
                continue
            u = rest(p)
            if u['id'] != s['id']:
                bad.append('再念一次之後沒有停回結果：%s → %s' % (s['what'], u['what']))
            continue
        if level:                                                          # 場合：照任務回答
            w = p.evaluate('window.__turn')
            x = w and next((t for t in level['sim']['turns'] if t['id'] == w['id']), None)
            if x:
                y = next((y for y in x['ans'] if y['k'] == w.get('want')), x['ans'][-1])
                p.evaluate("async([l,t])=>{window.__ok=(await import('./js/match.js')).plain(l,t)}", [a.lang, y['t']])
        w = p.evaluate(HIT)
        if not w:
            bad.append('不知道要按哪裡：' + s['what']); return bad, stops, more, got
        n0 = p.locator('.talkbox .bub.me').count()
        lay(p, True) if w == '排' else press(p, w)
        p.wait_for_timeout(420)
        if p.locator('.talkbox').count() and w[0] in '講選排':      # 對話裡輪到他講：講完要停在他那一句，對方不能自己接著講
            u = rest(p)
            if p.locator('.talkbox .bub.me').count() > n0 and not (p.locator('.foot [data-a=next]').count() and p.evaluate("[...document.querySelectorAll('.talkbox .bub')].pop().classList.contains('me')")):
                bad.append('他講完沒有停，直接跑到：' + u['what'])
    return bad + ['走不完'], stops, more, got


if __name__ == '__main__':
    lang, quiet = sys.argv[1], 'quiet' in sys.argv
    scene = sys.argv[2] == 'scene'
    no = int(sys.argv[3] if scene else sys.argv[2])
    old = {'v': 1, 'lang': lang, 'set': {'kana': True, 'roma': True, 'rate': 1, 'quiet': quiet, 'auto': True}, 'ja': {'lv': {}, 'item': {}, 'mine': []}, 'en': {'lv': {}, 'item': {}, 'mine': []}, 'talk': {}, 'seen': {'hi': 1, 'how': 1}}
    a = App(lang, ear=FAST + EAR + RATE, state=old)
    a.lang = lang
    L = None
    if scene:
        L = next(l for l in data(lang)['levels'] if l['no'] == no)
        a.p.evaluate("import('./js/ui.js').then(m=>m.later())")
        a.p.evaluate("no=>kk.go('sim',{no})", no)
    else:
        a.p.evaluate("no=>kk.go('lesson',{no})", no)
    bad, stops, more, got = go(a, 'st_%s%s%d%s' % (lang, 'sc' if scene else '', no, 'q' if quiet else ''), L)
    for b in bad:
        print('  ✗ 自己動了：', b)
    print(lang, '場合' if scene else '課', no, '不出聲' if quiet else '', '停下來 %d 次、再念一次 %d 次、自己往下跳 %d 次' % (stops, more, len(bad)), a.err[:3] or '')
    if got:
        print(sheet(got, 'still_%s%s%d%s' % (lang, 'sc' if scene else '', no, 'q' if quiet else '')))
    a.close()
    sys.exit(1 if bad or a.err else 0)
