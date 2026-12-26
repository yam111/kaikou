# 一個場合從頭到尾：幾個句型 → 聽懂對方 → （進階的）把一件事講清楚 → 真的講一次 → 結果，再看複習、查句子。
#   python test/flow.py ja 11 [quiet|wrong]     每個畫面截圖，拼成總覽圖
#   python test/flow.py all [quiet] ja:1-10     只看會不會卡住、有沒有錯（聲音六倍快）。進階的場合是 ja:201-245、ja:301-345
import json, os, sys
from shot import App
from walk import EAR, FAST, RATE, press, sheet, walk
sys.stdout.reconfigure(encoding='utf-8')


def sim(a, L, name='', shots=True, mode=''):
    """跟對方真的講一次：照任務回答。回傳截圖名單"""
    p, got, last, junk = a.p, [], '', {}
    plain = lambda t: p.evaluate("async([l,t])=>(await import('./js/match.js')).plain(l,t)", [a.lang, t])
    for i in range(700):
        p.wait_for_timeout(200)
        html = p.evaluate("(()=>{const e=document.querySelector('.foot');return e?e.innerText.replace(/\\s+/g,' '):''})()")
        if p.locator('.res').count():
            return got
        if shots and html != last and '在說話' not in html:
            a.shot('%s_%02d' % (name, len(got)))
            got.append('%s_%02d' % (name, len(got)))
        last = html
        s = p.evaluate("""(() => {
          const v = s => [...document.querySelectorAll(s)].filter(e => e.offsetParent && !e.disabled);
          const o = v('.foot .opts [data-a]');
          if (document.querySelector('.foot .opts .yes')) { const c = v('.foot .cta')[0]; window.__hit = c; return [c ? '按' : '等']; }
          if (o.length) { const k = o[0].dataset.a.startsWith('k:'); return [k ? '點回答' : '考聽力', window.__turn, o.map(b => b.dataset.a), window.__info]; }
          const c = v('.foot .two [data-a=next]')[0] || v('.foot .cta')[0];      // 他講完停住：一律往下
          if (c) { window.__hit = c; return ['按', c.innerText]; }
          const l = v('.lamp')[0];
          return l && l.dataset.s === 'idle' ? ['講', window.__turn] : ['等'];
        })()""")
        if s[0] == '考聽力':
            p.evaluate("o=>{window.__hit=[...document.querySelectorAll('.foot .opts [data-a]')].find(b=>b.innerText.trim()===o)}", s[3])
            press(p, s[0])
        elif s[0] in ('講', '點回答'):
            t = next(x for x in L['sim']['turns'] if x['id'] == s[1]['id'])
            x = next((x for x in t['ans'] if x['k'] == s[1].get('want')), t['ans'][-1])
            if s[0] == '點回答':
                p.evaluate("k=>{window.__hit=[...document.querySelectorAll('.foot .opts [data-a]')].find(b=>b.dataset.a==='k:'+k)}", x['k'])
                press(p, s[0])
                continue
            n = junk.get(t['id'], 0)
            junk[t['id']] = n + 1
            say = plain(x['t'])
            if mode == 'wrong' and n < 2:
                say = ('もう一度お願いします' if a.lang == 'ja' else 'Sorry, can you say that again?') if not n else ('えっと' if a.lang == 'ja' else 'umm')
            p.evaluate("t=>{window.__ok=t;window.__miss=0;window.__hit=document.querySelector('.lamp')}", say)
            press(p, s[0])
        elif s[0] == '按':
            press(p, s[0])
    print('  ✗ 對話走不完：', last[:200])
    return got


def scene(a, no, name='', shots=True, mode=''):
    """一個場合：每一段都上完。回傳 (截圖, 有沒有走到結果頁)"""
    p, got = a.p, []
    L = next(l for l in a.data['levels'] if l['no'] == no)
    for part in [*('s%d' % i for i in range(len(L['say']))), 'hear'] + (['tell'] if L.get('tell') else []):
        p.evaluate("([no,p])=>kk.go('part',{no,p})", [no, part])
        g, n = walk(a, '%s%s' % (name, part), shots=shots, limit=260, miss=(3, 4, 8, 9, 10) if mode == 'wrong' else ())
        got += g
    p.evaluate("no=>kk.go('sim',{no})", no)
    p.wait_for_timeout(300)
    got += sim(a, L, name + 'sim', shots, mode)
    ok = p.locator('.res h1').count()
    return got, p.locator('.res h1').inner_text() if ok else ''


def app(lang, mode='', fast=False):
    a = App(lang, ear=(FAST if fast else '') + EAR + RATE, state={'v': 1, 'lang': lang, 'set': {'quiet': mode == 'quiet'}, 'seen': {'hi': 1, 'how': 1}})
    a.lang, a.data = lang, json.load(open('data/%s.json' % lang, encoding='utf-8'))
    for n in (2, 3):                                                       # 進階的場合另外打包，App 要用到才抓：測的時候先抓好
        if os.path.exists('data/%s%d.json' % (lang, n)):
            a.data['levels'] += json.load(open('data/%s%d.json' % (lang, n), encoding='utf-8'))['levels']
    a.p.evaluate("import('./js/ui.js').then(m=>m.later())")
    if fast:
        a.p.evaluate("document.head.insertAdjacentHTML('beforeend','<style>*{animation-duration:.01s!important;transition:none!important}</style>')")
    return a


def main():
    if sys.argv[1] == 'all':
        mode = 'quiet' if 'quiet' in sys.argv else ''
        for arg in [x for x in sys.argv[2:] if x != 'quiet'] or ['ja', 'en']:
            lang, _, part = arg.partition(':')
            lo, _, hi = (part or '0-999').partition('-')
            a = app(lang, mode, fast=True)
            for l in a.data['levels']:
                if int(lo) <= l['no'] <= int(hi):
                    r = scene(a, l['no'], shots=False, mode=mode)[1]
                    print(lang, l['no'], '不出聲' if mode else '', l['title'], '｜', r or '✗ 沒走到結果頁', a.err[:3] or '', flush=True)
                    a.err.clear()
            a.close()
    else:
        lang, no, mode = sys.argv[1], int(sys.argv[2]), (sys.argv + [''])[3]
        a = app(lang, mode)
        p = a.p
        got, r = scene(a, no, 'fl_', mode=mode)
        S = lambda n, full=False: (p.wait_for_timeout(500), a.shot('fl_' + n, full), got.append('fl_' + n))
        print('結果：', r, '｜', p.locator('.res p').first.inner_text())
        S('結果')
        p.evaluate("no=>kk.go('level',{no})", no); S('場合')
        p.evaluate("()=>{const m=kk.my().item;for(const k in m)m[k].due=1;kk.go('review')}"); S('複習')
        a.tap('[data-go]'); S('複習_題目')
        p.evaluate("()=>kk.go('pocket')"); p.locator('.find').fill('收據' if lang == 'ja' else '袋子'); S('查句子')
        for v in ('rescue', 'mine', 'nums') + (('things', 'kana') if lang == 'ja' else ()):
            p.evaluate("v=>kk.go(v)", v); S(v)
        print(len(got), '個畫面', a.err[:5] or '沒有錯誤', sheet(got, 'flow_%s%d%s' % (lang, no, mode), 9, 240))
        a.close()


if __name__ == '__main__':
    main()
