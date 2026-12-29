# 練口說：分頁、上完課的情境、練一輪，每一段情境都從頭講到尾，看會不會卡住。
# 用法：python test/talk.py ja|en [shots]    shots：順便截圖拼成總覽
import sys
from shot import App
from walk import walk, sheet, FAST, EAR, RATE
sys.stdout.reconfigure(encoding='utf-8')
lang, pic = sys.argv[1], 'shots' in sys.argv
bad = 0


def ok(what, yes, more=''):
    global bad
    bad += not yes
    print('%s %s %s' % ('✓' if yes else '✗', what, '' if yes else more), flush=True)


def state(ends, **more):
    return {'v': 1, 'lang': lang, 'set': {'zi': True}, 'seen': {'hi': 1, 'how': 1, 'mic': 1}, lang: {'lv': {str(n): {'end': 1} for n in ends}, 'item': {}, 'mine': [], **more}}


txt = lambda a, sel: a.p.evaluate("s=>[...document.querySelectorAll(s)].map(e=>e.innerText.trim()).join('｜')", sel)
names = []


def shot(a, n):
    if pic:
        a.shot('talk_%s_%s' % (lang, n))
        names.append('talk_%s_%s' % (lang, n))


# 一課都還沒上：說清楚要先上第 1 課，按了就去
a = App(lang, ear=FAST + EAR + RATE, state=state([]))
a.tap('#nav [data-n=talk]')
ok('還沒上課：先請他上第 1 課', '第 1 課' in txt(a, '.none'), txt(a, '.pg'))
ok('首頁還沒有「練口說」那一列', a.p.evaluate("(kk.go('home'),!document.querySelector('.row1[data-tab=talk]'))"))
shot(a, 'none')
a.tap('#nav [data-n=talk]')
a.tap('.none .cta')
ok('按了就去第 1 課', a.p.evaluate("document.body.dataset.v") == 'lesson')
a.close()

# 上完第 1 課 → 再練 2 個情境 → 下一課
a = App(lang, ear=FAST + EAR + RATE, state=state([]))
a.p.evaluate("kk.go('lesson',{no:101})")
walk(a, '', shots=False)
ok('上完課：第一顆是「再練情境」，第二顆是下一課', '情境' in txt(a, '.foot .cta') and '下一課' in txt(a, '.foot .sub'), txt(a, '.foot'))
shot(a, 'end')
a.tap('.foot .cta')
g, n = walk(a, 'talk_%s_m' % lang, shots=pic)
names += g
ok('兩段情境走得完', '都講完了' in txt(a, '.res h1'), txt(a, '.res'))
ok('有寫開口幾次、平均發音參考', '開口' in txt(a, '.res p') and '平均發音參考' in txt(a, '.res p'), txt(a, '.res p'))
ok('兩段都記下來了', a.p.evaluate("JSON.stringify(kk.my().did)") == '{"101:0":1,"101:1":1}', a.p.evaluate("JSON.stringify(kk.my().did)"))
a.tap('.foot .cta')
ok('接著上第 2 課', a.p.evaluate("document.body.dataset.v") == 'lesson' and '第 2 課' in txt(a, '.tag'), txt(a, '.pg'))
a.p.evaluate("kk.go('talk')")
a.p.wait_for_timeout(400)
ok('分頁：練過 2／2 段', '2／2' in txt(a, '.sec'), txt(a, '.sec'))
shot(a, 'tab1')
a.close()

# 練一輪：上過 1 課、6 課、全部都上過加場合
for ends in ([101], list(range(101, 107)), list(range(101, 121)) + [1, 2, 3, 9, 10]):
    a = App(lang, ear=FAST + EAR + RATE, state=state(ends))
    a.p.evaluate("kk.go('talk')")
    a.p.wait_for_timeout(400)
    if len(ends) == 6:
        shot(a, 'tab6')
    seen = []
    for r in range(2):
        a.tap('.hero .cta' if not r else '.foot .cta')
        tags = []
        g, n = walk(a, 'talk_%s_d%d' % (lang, len(ends)), shots=pic and len(ends) == 6 and not r, look=lambda: tags.append(txt(a, '.ls .tag')), limit=260)
        names += g
        q = {t for t in tags if t.startswith('快問快答')}
        m = {t for t in tags if t.startswith('情境')}
        seen.append(a.p.evaluate("kk.my().qa.slice(0,5).join()"))
        ok('上過 %d 個：第 %d 輪 %d 題快問快答、%d 段情境，走得完' % (len(ends), r + 1, len(q), len(m)), a.p.locator('.res').count() == 1 and len(m) == 2 and len(q) >= (2 if len(ends) == 1 else 5), str(tags))
    if len(ends) > 1:
        ok('兩輪問的不一樣', not set(seen[0].split(',')) & set(seen[1].split(',')), str(seen))
    ok('沒有錯誤', not a.err, a.err[:3])
    a.close()

# 每一段情境都走一遍
a = App(lang, ear=FAST + EAR, state=state(range(101, 121)))
a.p.evaluate("document.head.insertAdjacentHTML('beforeend','<style>*{animation-duration:.01s!important;transition:none!important}</style>')")
L = a.p.evaluate("kk.C().zero.flatMap(l=>(l.more||[]).map((s,i)=>[l.no,i,s.title]))")
ok('每課都有兩段', len(L) == 40, len(L))
for no, i, t in L:
    a.p.evaluate("([no,i])=>kk.go('more',{no,i})", [no, i])
    _, n = walk(a, '', shots=False)
    if not a.p.locator('.res').count() or a.err:
        ok('第 %d 課「%s」' % (no - 100, t), False, a.err[:3])
        a.err.clear()
ok('四十段都練過，記下來了', a.p.evaluate("Object.keys(kk.my().did).length") == 40)
a.p.evaluate("kk.go('talk')")
a.p.wait_for_timeout(400)
ok('分頁：練過 40／40 段', '40／40' in txt(a, '.sec'), txt(a, '.sec'))
a.tap('[data-scene]')
a.p.wait_for_timeout(500)
ok('「更長的」帶他到首頁的 30 個場合', a.p.evaluate("(()=>{const r=document.querySelector('#scene').getBoundingClientRect();return r.top>=0&&r.top<innerHeight*.6})()"))
a.close()
print('全部過' if not bad else '✗ %d 項沒過' % bad)
if pic:
    print(sheet(names, 'talk_' + lang, cols=8, w=260))
