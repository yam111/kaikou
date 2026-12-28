# 在背景題庫還沒開始下載時切換語言。各下載一次，核對 URL、讀取的題庫和目前停留的畫面。
import sys
from shot import App

sys.stdout.reconfigure(encoding='utf-8')
ids = {'ja': ['n3', 'n4', 'n5'], 'en': ['g1', 'g2']}
for start, end in [('en', 'ja'), ('ja', 'en')]:
    # 故意讓第一門課的故事停在半路，等使用者切到另一門課後再放行。
    hold = """
    window.__ear=()=>new Promise(()=>{});
    const originalFetch=window.fetch;
    window.__data=[];
    window.fetch=async function(url,...args){
      if(typeof url==='string' && url.startsWith('data/')){
        window.__data.push(url);
        if(url==='data/START_s.json')await new Promise(resolve=>{window.__resume=resolve});
      }
      return originalFetch.call(this,url,...args);
    };
    """.replace('START', start)
    state = {'v': 1, 'lang': 'ja', 'seen': {'how': 1}, 'set': {'quiet': True}}
    a = App(ear=hold, state=state)
    p = a.p
    p.set_default_timeout(12000)
    try:
        a.tap('[data-l="%s"]' % start)
        p.wait_for_selector('[data-a=go]')
        a.tap('[data-back]')
        p.wait_for_function('!!window.__resume')
        a.tap('.seg [data-lang="%s"]' % end)
        p.wait_for_function('l=>kk.C()?.lang===l', arg=end)
        p.evaluate('window.__resume()')
        a.tap('[data-tab="replies"]')
        a.tap('[data-case="343"]')
        p.wait_for_selector('[data-text]')
        p.wait_for_function("n=>Object.keys(kk.C().xs).length===n", arg=len(ids[end]))
        assert p.evaluate('document.body.dataset.v') == 'reply'
        assert p.evaluate('Object.keys(kk.C().xs).sort()') == ids[end]
        files = p.evaluate('window.__data.filter(s=>/_[ng][0-9]+[.]json$/.test(s))')
        assert sorted(files) == sorted('data/%s_%s.json' % (l, k) for l in ids for k in ids[l]), files
        assert not a.err, a.err
        a.tap('[data-back]')
        a.tap('[data-back]')
        a.tap('.seg [data-lang="%s"]' % start)
        assert p.evaluate('Object.keys(kk.C().xs).sort()') == ids[start]
        print(start, '切到', end, '再切回，兩套題庫都正確，沒有中斷練習')
    finally:
        a.close()
