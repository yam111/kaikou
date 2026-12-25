# 把一關從頭走到尾：換著講、聽懂對方、上場（真的照示範句「講」）、結果、複習、隨身、設定。
import json, sys
from shot import App
sys.stdout.reconfigure(encoding='utf-8')
lang = sys.argv[1] if len(sys.argv) > 1 else 'ja'
no = sys.argv[2] if len(sys.argv) > 2 else '11'
EAR = "window.__say=[];window.__ear=()=>new Promise(r=>{const t=setInterval(()=>{if(window.__say.length){clearInterval(t);r(window.__say.shift())}},40)});"
a = App(lang, ear=EAR)
p = a.p
say = lambda t: p.evaluate("t=>window.__say.push(t)", t)
plain = lambda t: p.evaluate("async([l,t])=>(await import('./js/match.js')).plain(l,t)", [lang, t])
data = json.load(open('data/%s.json' % lang, encoding='utf-8'))
L = next(l for l in data['levels'] if str(l['no']) == no)
S = lambda n: a.shot('%s_%s' % (lang, n))
view = lambda: p.evaluate("()=>document.body.dataset.v")
by_cue = lambda: next(s for k in L['say'] for s in k['s'] if s['cue'] == p.locator('.cue').inner_text())

p.evaluate("no=>window.kk.go('level',{no})", int(no)); p.wait_for_timeout(500)
p.evaluate("no=>window.kk.go('drill',{no})", int(no)); p.wait_for_timeout(600)
S('4換著講_題目')
say(plain(by_cue()['t'])); p.wait_for_timeout(1400); S('5換著講_講對')
p.wait_for_function("()=>document.querySelector('.cue')", timeout=9000)
print('講對會自動下一句')
t = plain(by_cue()['t']); say(t[:max(2, len(t) // 3)]); p.wait_for_timeout(700); S('6換著講_講錯')
p.evaluate("()=>window.kk.back()"); p.wait_for_timeout(500)
p.evaluate("no=>window.kk.go('hear',{no})", int(no)); p.wait_for_timeout(1300); S('7聽懂')
a.tap('.opts button', 700); S('8聽懂_答案')
p.evaluate("()=>window.kk.back()"); p.wait_for_timeout(500)
# 上場：有任務照任務講，沒任務挑最後一個回答
p.evaluate("no=>window.kk.go('sim',{no})", int(no)); p.wait_for_timeout(500); S('9上場_開始')
a.tap('[data-a=start]', 1200); S('10上場_對方在講')
seen, n = set(), 0
for _ in range(400):
    if view() == 'result':
        break
    st = p.evaluate("()=>({lamp:document.querySelector('.lamp')?.dataset.s,cur:window.__turn||null,opts:[...document.querySelectorAll('.opts button[data-a]')].map(b=>b.textContent)})")
    if st['opts'] and any(t['q'] and p.locator('.say1', has_text=t['q']).count() for t in L['sim']['turns'] if t['q']):
        if 'quiz' not in seen:
            seen.add('quiz'); S('12上場_聽資訊')
        info = p.evaluate("()=>window.__info")
        p.locator('.opts button[data-a]', has_text=info).first.click(); p.wait_for_timeout(900); continue
    if st['lamp'] == 'live':
        tid = p.evaluate("()=>window.__turn")
        if not tid:
            p.wait_for_timeout(100); continue
        t = next(x for x in L['sim']['turns'] if x['id'] == tid['id'])
        ans = next((x for x in t['ans'] if x['k'] == tid['want']), t['ans'][-1])
        if n == 1 and 'rep' not in seen:
            seen.add('rep'); S('11上場_換他講')
            say('もう一度お願いします' if lang == 'ja' else 'Sorry, can you say that again?'); p.wait_for_timeout(600); continue
        n += 1
        say(plain(ans['t'])); p.wait_for_timeout(500); continue
    p.wait_for_timeout(120)
p.wait_for_timeout(1700); S('13結果'); print('上場結果：', p.locator('.res h1').inner_text(), '｜', p.locator('.res p').inner_text())
a.tap('details summary'); a.shot('%s_14結果_對話' % lang, full=True)
p.evaluate("()=>window.kk.go('street')"); p.wait_for_timeout(600); S('15街_亮了')
# 隨身
p.evaluate("()=>window.kk.go('pocket')"); p.wait_for_timeout(400); S('16隨身')
p.locator('.find').fill('收據' if lang == 'ja' else '袋子'); p.wait_for_timeout(300); S('17隨身_查')
p.evaluate("()=>window.kk.go('nums')"); p.wait_for_timeout(300); a.tap('[data-a="*"]', 500)
for d in '128': a.tap('[data-a="%s"]' % d, 80)
S('18聽數字'); a.tap('[data-a=ok]', 500); a.tap('[data-a="1"]', 80); a.tap('[data-a=ok]', 700); S('19聽數字_答案')
p.evaluate("()=>window.kk.back()"); p.wait_for_timeout(400)
if lang == 'ja':
    p.evaluate("()=>window.kk.go('kana')"); p.wait_for_timeout(400); S('20五十音')
    p.evaluate("()=>window.kk.back()"); p.wait_for_timeout(400)
# 複習：把到期日往前調
p.evaluate("()=>{const m=window.kk.my().item;for(const k in m)m[k].due=1;window.kk.go('review')}"); p.wait_for_timeout(500); S('21複習')
a.tap('[data-start]', 900); S('22複習_題目')
p.evaluate("()=>window.kk.go('street')"); p.wait_for_timeout(500)
a.tap('[data-set-open]', 500); S('23設定')
print('\n'.join(a.err) or '沒有錯誤')
a.close()
