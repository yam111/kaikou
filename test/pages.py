# 看首頁、第一次打開、場合這些頁面。用法：python test/pages.py ja
import sys
from shot import App, OUT
from walk import sheet, EAR
sys.stdout.reconfigure(encoding='utf-8')
lang = sys.argv[1]
a = App(lang, ear=EAR, state={'v': 1, 'lang': 'ja', 'set': {}})
p, got = a.p, []


def s(n, full=False):
    p.wait_for_timeout(420)
    a.shot('pg_' + n, full)
    got.append('pg_' + n)


s('hello')
a.tap('.pick2 [data-l="%s"]' % lang, 900)
s('first')
print('第一次按完在哪頁：', p.evaluate('document.body.dataset.v'))
p.go_back()
p.wait_for_timeout(500)
print('按返回後在哪頁：', p.evaluate('document.body.dataset.v'))
s('home')
p.evaluate("document.querySelector('#view').scrollTop=99999")
s('home2')
a.tap('[data-g="2"]')
s('group')
a.tap('.path [data-no]')
s('level')
a.tap('.cta')
s('part')
p.go_back(); p.wait_for_timeout(400)
p.go_back(); p.wait_for_timeout(400)
p.go_back(); p.wait_for_timeout(400)
a.tap('[data-n="review"]')
s('review')
a.tap('[data-n="pocket"]')
s('pocket')
a.tap('[data-n="home"]')
a.tap('[data-set-open]')
s('set')
print(a.err, sheet(got, 'pages_' + lang, 5, 380))
a.close()
