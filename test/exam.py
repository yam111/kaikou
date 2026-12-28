# 考日檢、考英檢：一種一種練、模擬考、成績，還有看得懂假名。
#   python test/exam.py [n5|n4|n3|g1|g2] …    哪一級（不寫＝n5）
#   python test/exam.py drill [題型…]   每一種從說明頁走到結果頁：第一題答錯、第二題跳過、其他答對；寫的和說的走 hand()
#   python test/exam.py mock [第幾回]   一段一段走完：中間離開再回來、留幾題沒寫、時間到了、成績跟自己算的一樣
#   python test/exam.py talk [第幾回]   英檢的寫作和口說模擬考：走完，總分照公式
#   python test/exam.py kana [第幾組…]  假名一組練完，記錄對不對
#   python test/exam.py words [組的代號…]  會考的字：每一組的每個字點開看例句；挑幾組從先看一遍走到結果（答錯一題、看答案一題）、記錄和複習對不對
#   （什麼都不寫＝全部）
# 看這些：每一頁六種手機大小都裝得下、標點不掉到下一行；聽力放完、放的時候哪一句亮；對完答案每個字點下去都有中文；記錄存得對
import collections, json, re, sys
from shot import App
from fit import SIZES
from story import LOOK, TAP
from walk import FAST
sys.stdout.reconfigure(encoding='utf-8')
EL = "(()=>{const P=HTMLMediaElement.prototype,f=P.play;P.play=function(){window.__el=this;return f.apply(this,arguments)}})();"
bad, roll, tot, seen = collections.Counter(), collections.Counter(), 0, set()
LV = next((a for a in sys.argv[1:] if a in ('n5', 'n4', 'n3', 'g1', 'g2')), 'n5')
LANG, XS = 'ja' if LV[0] == 'n' else 'en', "kk.C().xs['%s']" % LV
KEY = lambda no, part=0: no if LV == 'n5' else '%s-%d-%d' % (LV, no, part)                         # 模擬考記在哪一格
QUIET = {'v': 1, 'lang': LANG, 'set': {'quiet': True}, 'seen': {'hi': 1, 'how': 1, 'ka': 1, 'mic': 1, 'sc': 9}}
DEAF, HEAR = 'window.__ear=()=>new Promise(()=>{});', "window.__ear=()=>new Promise(r=>setTimeout(()=>r([typeof window.__ok==='string'?window.__ok:(window.__ok?.say||'')]),60));"
WRITE, SAY = (('trans', 'comp'), ('aloud2', 'reply', 'reply2', 'photo')) if LV == 'g2' else (('rewrite', 'combine', 'order', 'essay'), ('repeat', 'aloud1', 'aloud2', 'reply'))


class T:
    def __init__(self, state=None, ear=DEAF):
        self.a = App(LANG, ear=FAST + EL + ear, state=state or QUIET)
        self.p, self.at = self.a.p, ''
        self.p.evaluate("document.head.insertAdjacentHTML('beforeend','<style>*{animation-duration:.01s!important;transition:none!important;scroll-behavior:auto!important}</style>')")
        self.p.set_viewport_size({'width': SIZES[0][0], 'height': SIZES[0][1]})

    def no(self, what, x=''):
        bad[what] += 1
        n = 'exam_%s_%d' % (self.at.replace(' ', '').replace('/', ''), sum(bad.values()))
        self.a.shot(n)
        print('✗', self.at, what, x, n, flush=True)

    def look(self):
        global tot
        tot += 1
        for w, h in SIZES:
            self.p.set_viewport_size({'width': w, 'height': h})
            t, out = self.p.evaluate(LOOK)
            for k, v in out:
                if k == '要捲':
                    roll['%dx%d' % (w, h)] += 1
                elif (self.at, t, k, w, h) not in seen:
                    seen.add((self.at, t, k, w, h))
                    self.no('%dx%d %s' % (w, h, k), '%s｜%s' % (v, t))
        self.p.set_viewport_size({'width': SIZES[0][0], 'height': SIZES[0][1]})

    def tap(self, sel, ms=420, n=0):
        self.p.locator(sel).nth(n).tap(timeout=6000)
        self.p.wait_for_timeout(ms)

    def idle(self, js, ms=15000):
        for _ in range(ms // 100):
            if self.p.evaluate(js):
                return True
            self.p.wait_for_timeout(100)

    def words(self, what):
        n, r = self.p.evaluate(TAP, False)
        if r or not n:
            self.no(what + '點字', r[:4] or '一個字都沒有')
        self.p.evaluate("document.body.click()")

    def heard(self):
        """聽力：自己開始放、放到最後停住。回傳放的時候寫過哪些字、亮過哪幾顆"""
        self.p.evaluate("""() => { window.__s = new Set(); (window.__mo = new MutationObserver(() => { const t = document.querySelector('.exs')?.innerText; if (t) window.__s.add(t); document.querySelectorAll('.opts .say').forEach(e => window.__s.add('選項' + e.innerText.trim()[0])); })).observe(document.querySelector('.box'), { subtree: true, childList: true, characterData: true, attributes: true }); }""")
        if not self.idle("!!document.querySelector('.wave.on')||!!(window.__el&&!window.__el.paused)", 6000):
            self.no('聽力沒有自己放')
        if not self.idle("!!window.__el&&window.__el.paused&&!document.querySelector('.wave.on')", 40000):
            self.no('聽力放不完')
        return self.p.evaluate("(()=>{window.__mo.disconnect();return [...window.__s]})()")

    def home(self):
        self.p.evaluate("lv=>kk.go('exhome',{lv})", LV)
        self.idle("!!document.querySelector('[data-m]')", 9000)
        self.p.wait_for_timeout(420)

    def close(self):
        e = [x for x in self.a.err if 'favicon' not in x]
        if e:
            self.no('網頁有錯', e[:3])
        self.a.close()


def pick(t, ok, wrong=False):
    """照答案選；wrong：第一小題故意選錯。回傳選完對幾題"""
    if 'seq' in ok:
        s = ok['seq'] if not wrong else [ok['seq'][3], *ok['seq'][:3]]
        for i in s:
            t.tap('[data-p="%d"]' % i, 90)
        return ok
    for j, i in enumerate(ok['a']):
        n = t.p.locator('#view [data-o^="%d-"]' % j).count()      # 示範題關掉以後還留在 #sheet 裡，不要算進來
        t.tap('#view [data-o="%d-%d"]' % (j, (i + 1) % n if wrong and j == 0 else i), 160)


# 聽力放的時候要寫出來的：現在放到哪裡
HEARD = {'gaiyo': ['先聽情況', '現在在講話', '現在問問題', '選項1', '選項2', '選項3', '選項4'], 'kadai': ['先聽問題', '現在在講話', '問題再講一次'], 'point': ['先聽問題', '現在在講話', '問題再講一次'], 'hatsuwa': ['選項1', '選項2', '選項3', '先聽情況'], 'pic': ['先聽問題', '選項A', '選項B', '選項C'] + ['選項D'] * (LV == 'g2'), 'qa': [], 'conv': ['現在在講話'], 'mono': ['現在在講話', '現在問問題'], 'talk': ['先聽問題']}


def lay(t):
    """不出聲：照順序把塊點上去、按對答案"""
    t.idle("!!document.querySelector('.bank .tl')&&!!window.__put", 5000)
    t.look()
    for i in t.p.evaluate('window.__put'):
        t.p.locator('.bank [data-t="%d"]' % i).tap(timeout=4000)
        t.p.wait_for_timeout(40)
    t.p.wait_for_timeout(380)
    t.p.evaluate('window.__put=null')                                     # 下一句排好以前不要拿到這一句的
    t.tap('[data-a=check]', 500)


def hand(t, k, name):
    """寫的、說的：第一題寫錯（說的跳過）、第二題用點的，其他打字打對；說的不出聲先走一遍，再換成開口走一遍"""
    p, loud, n = t.p, t.p.evaluate("!kk.st().set.quiet"), 0
    t.tap('[data-a=go]')
    while p.locator('.res').count() == 0:
        n += 1
        if n > 90:
            t.no('走不到結果頁'); break
        if k == 'trans':                                                   # 一句一句：第一句寫錯、第二句用點的，其他寫對
            ok = p.evaluate('window.__ok')['ans']
            for i, x in enumerate(ok):
                t.look()
                if i == 1:
                    t.tap('[data-a=tap]'); lay(t); t.look(); t.tap('.foot [data-a=next]', 450)
                    if p.locator('#view textarea').count():
                        t.no('選了用點的，下一句又變回打字')
                    t.tap('[data-a=type]'); continue
                e = p.locator('#view textarea')
                e.fill(x if i else 'xx yy'); p.wait_for_timeout(80); t.tap('[data-a=ok]', 600); t.look()
                tag = p.evaluate("document.querySelector('.tag')?.innerText")
                if tag != ('對了' if i else '跟範例不一樣'):
                    t.no('對不對寫錯', [tag, x])
                if not i:
                    t.words('答案頁'); t.tap('[data-a=again]')
                    if p.locator('#view textarea').input_value() != 'xx yy':
                        t.no('再寫一次，剛剛寫的不見了')
                    p.locator('#view textarea').fill('xx yy'); t.tap('[data-a=ok]', 600); t.tap('[data-a=mine]', 400)
                    if '照你說的' not in p.evaluate("document.querySelector('.tag').innerText"):
                        t.no('按「我寫的也對」沒有反應')
                t.tap('.foot [data-a=next]')
            t.look(); t.words('整段'); t.tap('[data-lv="4"]', 200); t.look()
        elif k in ('essay', 'comp'):
            t.look(); t.tap('[data-a=go]'); t.look()
            if k == 'comp':
                t.tap('[data-hp]', 300); t.look()
            e = p.locator('#view textarea')
            e.fill('i went to the beach. We had fun and we eat ice cream'); p.wait_for_timeout(100)
            t.tap('[data-a=ok]', 600); t.look()
            c = p.evaluate("[...document.querySelectorAll('.chk p')].map(e=>e.className+e.innerText)")
            if not any(x[0] == 'n' and '再多寫' in x for x in c) or not any('標點' in x or '句點' in x for x in c if x[0] == 'n') or not any('大寫' in x for x in c if x[0] == 'n'):
                t.no('看不出寫太少、沒句點、沒大寫', c)
            t.tap('[data-a=again]')
            e.fill(p.evaluate('window.__ok').get('ans')); p.wait_for_timeout(100)
            t.tap('[data-a=ok]', 600)
            c = p.evaluate("[...document.querySelectorAll('.chk p.n')].map(e=>e.innerText)")
            if c:
                t.no('範文自己都過不了檢查', c)
            t.tap('[data-lv="4"]', 200); t.look(); t.words('範文')
        elif k in WRITE:
            ok = p.evaluate('window.__ok'); t.look()
            if k == 'order' or n == 2:
                if k != 'order':
                    t.tap('[data-a=tap]')
                lay(t)
            else:
                e = p.locator('#view textarea')
                e.fill(ok['mid'] if n > 1 else 'xx yy'); p.wait_for_timeout(80)
                t.tap('[data-a=ok]', 600)
            tag = p.evaluate("document.querySelector('.tag')?.innerText")
            if (tag == '對了') != (n > 1 or k == 'order'):
                t.no('對不對寫錯', [tag, ok])
            t.look()
            if n == 1 and k != 'order':
                t.words('答案頁'); t.tap('[data-a=again]')
                if p.locator('#view textarea').input_value() != 'xx yy':
                    t.no('再寫一次，剛剛寫的不見了')
                p.locator('#view textarea').fill('xx yy'); t.tap('[data-a=ok]', 600); t.tap('[data-a=mine]', 400)
                if '照你說的' not in p.evaluate("document.querySelector('.tag').innerText"):
                    t.no('按「我寫的也對」沒有反應')
        elif p.locator('.foot [data-a=go]').count():                       # 念一段：開頭先看一遍、最後整段念一次
            t.look(); t.tap('.foot [data-a=go]', 700)
            if p.locator('.foot [data-a=ok]').count():
                t.look(); t.tap('.foot [data-a=ok]', 600)
            continue
        elif not p.locator('[data-done]').count():
            say(t) if loud else lay(t)
            t.look()
        if n == 2 and k in ('rewrite', 'combine'):
            t.tap('[data-a=next]', 450)
            if p.locator('#view textarea').count():
                t.no('選了用點的，下一題又變回打字')
            p.evaluate("kk.st().set.tap=false"); t.tap('[data-a=type]') if p.locator('[data-a=type]').count() else None
            continue
        if p.locator('.res').count() == 0:
            t.tap('.foot [data-a=next]' if p.locator('.foot [data-a=next]').count() else '.foot .cta', 500)
    t.look()
    print(LANG, k, name, '出聲' if loud else '', '｜', p.evaluate("document.querySelector('.res h1')?.innerText"), n, flush=True)


def say(t):
    """開口：放完兩次、按麥克風、講完看結果"""
    p = t.p
    t.look()
    t.tap('.foot .lamp', 700)
    if not t.idle("!!document.querySelector('.foot [data-a=next],.foot .cta:not([hidden])')", 9000):
        t.no('講完沒有結果', p.evaluate("document.querySelector('.foot')?.innerText"))


def drill(kinds, state=None, ear=DEAF):
    t = T(state, ear)
    t.home()
    t.look()
    X = t.p.evaluate("(()=>{const x=%s;return {kinds:x.kinds.map(k=>[k.k,k.name,k.r,!!k.ex,k.sec]),secs:x.secs}})()" % XS)
    for k, name, r, ex, sec in X['kinds']:
        if kinds and k not in kinds:
            continue
        t.at = k
        t.p.evaluate("([k,lv])=>kk.go('jdrill',{k,lv})", [k, LV])
        t.idle("!!document.querySelector('.excov')")
        t.p.wait_for_timeout(420)                                          # 剛換頁的點擊不算
        t.look()
        if ex:
            t.tap('[data-a=ex]', 500)
            if t.p.locator('#sheet .exs1').count() != 1:
                t.no('示範那一題打不開')
            t.p.evaluate("document.querySelector('#sheet [data-close]').click()")
            t.p.wait_for_timeout(400)
        else:
            t.no('沒有示範的題目') if k not in ('tanbun', 'yomu1', 'yomu2', 'yomu3', 'joho') else None
        if k in WRITE + SAY:
            hand(t, k, name); continue
        t.tap('[data-a=go]')
        want = got = n = 0
        while t.p.locator('.res').count() == 0:
            n += 1
            if n > 20:
                t.no('走不到結果頁'); break
            ok, ear = t.p.evaluate('window.__ok'), t.p.locator('.ear').count()
            if ear:
                s = t.heard()
                if n == 1:
                    miss = [w for w in HEARD.get(k, ['選項1', '選項2', '選項3']) if w not in s]
                    if miss:
                        t.no('放的時候沒有寫', [miss, s])
            t.look()
            if n == 2:
                t.tap('[data-a=skip]')
                continue
            m = len(ok.get('a', [1]))
            pick(t, ok, n == 1)
            if 'seq' in ok:
                t.look()
                t.tap('[data-a=ok]')
            if not t.idle("!!document.querySelector('.exb[data-done] , .scr [data-a=next]')", 4000):
                t.no('選完沒有對答案'); break
            want += m
            got += m - (n == 1)
            tag = t.p.evaluate("document.querySelector('.tag').innerText")
            right = ('答對了' if m == 1 else '%d 題都對' % m) if n > 1 else ('不是這個' if m == 1 else '%d 題，對了 %d 題' % (m, m - 1))
            if tag != right:
                t.no('對不對寫錯', [tag, right, ok])
            t.look()
            t.words('答案頁')
            if t.p.locator('#view [data-zh]').count():
                t.tap('#view [data-zh]', 200)
                t.look()
            t.tap('[data-a=next]')
        t.look()
        h = t.p.evaluate("document.querySelector('.res h1')?.innerText")
        if h != ('%d 題，對了 %d 題' % (want, got)):
            t.no('結果寫錯', [h, want, got])
        q = t.p.evaluate("k=>{const q=kk.my().ex.q;return Object.entries(q).filter(([i])=>i.replace(/^[a-z]\\d-/,'').split('-')[0]===k).map(([i,o])=>[o.n,o.r])}", k)
        if len(q) != n - (n > 1) or sum(1 - r for _, r in q) != 1:
            t.no('記錄不對', q)
        t.tap('[data-look]', 500)                                          # 這次錯的：點進去看得到說明
        t.look()
        if not t.p.locator('.opts .yes').count():
            t.no('錯的那一題看不到答案')
        t.tap('[data-a=next]', 600)
        if not t.p.locator('.res').count() and t.p.evaluate("document.body.dataset.v") != 'jdrill':
            t.no('看完沒有回來')
        print(LANG, k, name, '｜', h, flush=True)
    t.p.evaluate("kk.go('home')")
    t.p.wait_for_timeout(500)
    print('首頁那一列：', t.p.evaluate("document.querySelector('[data-ex=%s]')?.innerText.replace(/\\s+/g,' ')" % LV))
    t.close()


def mock(no):
    t = T()
    t.at = '模擬%d' % (no + 1)
    t.home()
    cell = '[data-m="%d"][data-p="0"]' % no
    t.tap(cell, 700)
    right, total = collections.Counter(), collections.Counter()
    SEC = t.p.evaluate("(()=>{const x=%s;return x.kinds.map(k=>x.secs[k.sec]).filter((s,i,l)=>l.indexOf(s)===i&&!s.say&&!/寫作/.test(s.name)).length})()" % XS)
    for sec in range(SEC):
        t.look()
        t.tap('[data-a=go]', 600)
        P = t.p.evaluate("([no,sec])=>{const x=%s;return x.kinds.filter(k=>k.sec===sec).flatMap(k=>x.mock[no][k.k].map(i=>[k.k,i]))}" % XS, [no, sec])
        blank = 2 if sec == 0 else -1                                      # 第一段的第三題先不寫
        for n, (k, i) in enumerate(P):
            t.at = '模擬%d 段%d 題%d %s' % (no + 1, sec + 1, n + 1, k)
            ok = t.p.evaluate('window.__ok')
            m = len(ok.get('a', [1]))
            total[k] += m
            if t.p.locator('.ear').count():
                if n < 2:
                    t.heard()
                    if '放完了' not in (t.p.evaluate("document.querySelector('.exs')?.innerText") or ''):
                        t.no('放完了沒有寫')
                else:
                    t.p.wait_for_timeout(250)
            if n < 4 or k in ('tanbun', 'yomu2', 'yomu3', 'joho', 'hatsuwa', 'cloze', 'read'):
                t.look()
            wrong = n % 3 == 1
            if n != blank:
                pick(t, ok, wrong)
                right[k] += m - wrong if 'seq' not in ok else (0 if wrong else 1)
            if sec == 0 and n == 4:                                        # 寫到一半離開，回來要在同一題、寫過的還在
                l = t.p.evaluate("no=>kk.my().ex.m[no].left[0]", KEY(no))
                t.p.evaluate("kk.back()")
                t.p.wait_for_timeout(1800)
                if t.p.evaluate("no=>kk.my().ex.m[no].left[0]", KEY(no)) < l - 1:
                    t.no('離開以後時間還在走')
                t.tap(cell, 700)
                b = t.p.evaluate("document.querySelector('[data-a=go]').innerText")
                if '接著寫' not in b:
                    t.no('回來沒有接著寫', b)
                t.tap('[data-a=go]', 600)
                if t.p.evaluate("document.querySelector('.tm small').innerText") != '第 %d 題' % (n + 1) or not t.p.locator('.opts .sel').count():
                    t.no('回來不在同一題、或寫過的不見了')
            if sec == 0 and n == 6:                                        # 時間到：說一聲，還可以寫完
                t.p.evaluate("no=>{kk.my().ex.m[no].left[0]=1}", KEY(no))
                if not t.idle("document.querySelector('#sheet.on')?.innerText.includes('時間到了')", 5000):
                    t.no('時間到了沒有說')
                else:
                    t.look()
                    t.p.evaluate("document.querySelector('#sheet [data-close]').click()")
                    t.p.wait_for_timeout(500)
            t.tap('.foot [data-a=next]', 350)
        if blank >= 0:                                                     # 有一題沒寫：先列出來，點了就過去
            s = t.p.evaluate("document.querySelector('#sheet.on')?.innerText") or ''
            if '還有 1 題沒寫' not in s:
                t.no('沒寫的沒有列出來', s[:60])
            else:
                t.tap('.exgrid [data-j="%d"]' % blank, 700)
                k, i = P[blank]
                if t.p.evaluate("document.querySelector('.tm small').innerText") != '第 %d 題' % (blank + 1):
                    t.no('點了沒有過去')
                pick(t, t.p.evaluate('window.__ok'))
                right[k] += 1
                t.tap('[data-sheet]', 500)
                t.look()
                t.tap('[data-j=end]', 700)
        t.p.wait_for_timeout(500)
    t.at = '成績'
    t.idle("document.body.dataset.v==='marks'", 5000)
    t.look()
    got = t.p.evaluate("(()=>[...document.querySelectorAll('.sec3')].map(e=>[e.childNodes[0].data,e.querySelector('i').innerText]))()")
    K = t.p.evaluate("%s.kinds.map(k=>[k.k,k.name])" % XS)
    if LV == 'n3':
        sections = ('yomi kaki bun onaji youho bunpo narabe tanbun', 'yomu1 yomu2 yomu3 joho', 'kadai point gaiyo hatsuwa sokuji')
        expected = ['%d 題對 %d 題' % (n, sum(right[k] for k in keys.split())) for n, keys in zip((57, 16, 28), sections)]
        shown = t.p.locator('.exm small').all_inner_texts()
        if shown != expected or len(got) != 17 or sum(total.values()) != 101:
            t.no('分項題數或得分不對', [shown, expected, len(got), sum(total.values())])
        if t.p.locator('.res h1').inner_text() != '101 題，對了 %d 題' % sum(right.values()):
            t.no('日檢總題數或得分不對', sum(right.values()))
    for (k, name), (a, b) in zip(K, got):
        if a != name or b != '%d／%d' % (right[k], total[k]):
            t.no('成績算錯', [k, b, right[k], total[k]])
    print('模擬考', no + 1, t.p.evaluate("document.querySelector('.res').innerText.replace(/\\s+/g,' ')"), sum(right.values()), sum(total.values()))
    t.p.evaluate("document.querySelector('.exgrid .bad')?.click()")
    t.p.wait_for_timeout(600)
    t.look()
    if not t.p.locator('.opts .nope').count():
        t.no('成績頁點錯的那一題，看不到自己選了什麼')
    t.close()


def kana(sets):
    t = T()
    t.p.evaluate("kk.go('kanas')")
    t.p.wait_for_timeout(500)
    t.look()
    for i in sets:
        t.at = '假名%d' % i
        for r in range(2):                                                 # 同一組練兩次：同一個對兩次才算認得
            t.p.evaluate("i=>kk.go('kanab',{i})", i)
            t.p.wait_for_timeout(500)
            if r == 0:
                t.look()
                t.tap('.kag button', 200)
            t.tap('[data-a=go]')
            n = 0
            while t.p.locator('.res').count() == 0 and n < 40:
                n += 1
                if n < 14 and r == 0:
                    t.look()
                t.tap('.ka [data-a="%s"]' % t.p.evaluate('window.__ok'))
                if t.p.evaluate("document.querySelector('.tag').innerText") != '對了':
                    t.no('照答案選，沒有說對')
                if n < 14 and r == 0:
                    t.look()
                t.tap('[data-a=next]')
            t.look()
        print('假名', i, t.p.evaluate("document.querySelector('.res').innerText.replace(/\\s+/g,' ')"))
        t.p.evaluate("kk.back()")
        t.p.wait_for_timeout(300)
    print(t.p.evaluate("Object.entries(kk.my().kn).filter(x=>x[1]>1).length"), '個認得')
    t.close()



ROWS = "()=>{document.querySelectorAll('#view .wr').forEach(b=>b.click());document.querySelectorAll('#view .wm').forEach(m=>{m.hidden=!m.innerHTML});return [document.querySelectorAll('#view .wr').length,document.querySelectorAll('#view .wm .wx').length]}"
# 選項：每個字都湊得到三個錯的，中文、念法、寫法都不一樣
PICKS = """async () => {
  const { others } = await import('./js/words.js'), out = [], S = kk.C().xs[LV].words, yomi = t => t.replace(/[^ \\[\\]]+?\\[([^\\]]+)\\]/g, '$1'), zs = z => z.split(/[、（）]/).filter(Boolean);
  for (const s of S) for (let i = 0; i < s.ws.length; i++) for (let r = 0; r < 3; r++) {
    const w = s.ws[i], ws = s.ws.slice(i - i % 8, i - i % 8 + 8), o = others(w, ws), all = [w, ...o];
    if (o.length < 3 || new Set(all.map(x => x.zh)).size < 4 || new Set(all.map(x => x.t)).size < 4 || o.some(x => zs(x.zh).some(z => zs(w.zh).includes(z)))) out.push([w.i, ...o.map(x => x.i + x.zh)]);
  }
  return out;
}"""


def words(ids):
    t = T()
    wd = lambda: t.p.evaluate("kk.my().wd||{}")
    t.home()
    t.tap('[data-words]', 500)
    t.at = '會考的字'
    t.look()
    r = t.p.evaluate(PICKS.replace("xs[LV]", "xs['%s']" % LV))
    if r:
        t.no('湊不到選項、或有兩個答案都對', r[:6])
    S = t.p.evaluate("%s.words.map(s=>[s.id,s.t,s.ws.length,s.ws.filter(w=>w.x).length])" % XS)
    for i, name, n, ex in S:
        t.at = '單字 ' + name
        t.p.evaluate("([id,lv])=>kk.go('wset',{id,lv})", [i, LV])
        t.p.wait_for_timeout(450)
        a, b = t.p.evaluate(ROWS)
        if (a, b) != (n, ex):
            t.no('字數或例句數不對', [a, n, b, ex])
        t.look()
        m, bad1 = t.p.evaluate("""() => { const tip = document.querySelector('#tip'), bad = []; let n = 0;
          for (const w of document.querySelectorAll('#view .wx .w')) { n++; document.body.click(); w.click(); const r = tip.getBoundingClientRect(); if (!tip.classList.contains('on') || !/[一-鿿]|(^|\\n)(KTV|i)$/.test(tip.innerText.trim()) || r.left < 0 || r.right > innerWidth + 1) bad.push(w.innerText + '→' + tip.innerText); }
          document.body.click(); return [n, bad]; }""")
        if ex and (bad1 or not m):
            t.no('例句點字', bad1[:4] or '一個字都沒有')
        k = t.p.evaluate("[...document.querySelectorAll('#view .wx')].filter(x=>x.querySelectorAll('.key').length!==1).map(x=>x.innerText.slice(0,30))")
        if k:
            t.no('例句裡沒有剛好亮一塊', k[:4])
        t.p.evaluate("kk.back()")
        t.p.wait_for_timeout(250)
    print('會考的字', len(S), '組', sum(s[2] for s in S), '個，每一組都看過', flush=True)
    for i, name, n, ex in S:
        if i not in (ids or {'n5': '0AWV', 'n4': 'AQT', 'n3': 'ABC', 'g1': ('g000', 'g040', 'g079'), 'g2': ('h000', 'h115', 'h231')}[LV]):
            continue
        t.at = '認字 ' + name
        for r in range(2):                                                 # 一組走兩輪：第一輪每一頁都看，答錯一題、看答案一題
            was = wd()
            t.p.evaluate("([id,lv])=>kk.go('wquiz',{id,lv})", [i, LV])
            t.p.wait_for_timeout(450)
            if r == 0:
                t.look()
                t.tap('.wr[data-i="1"]', 300)
                t.look()
                t.tap('[data-all]', 600)
                if t.p.evaluate("document.querySelector('[data-all]').innerText") != '停':
                    t.no('從頭念一次：按了沒有開始')
                t.tap('[data-all]', 700)
                if t.p.evaluate("document.querySelector('[data-all]').innerText") == '停':
                    t.no('從頭念一次：按停沒有停')
            t.tap('[data-a=go]')
            c = want = got = 0
            seen, kinds = [], set()
            while t.p.locator('.res').count() == 0 and c < 60:
                c += 1
                ok, tag, o = t.p.evaluate("[window.__ok, document.querySelector('.tag').innerText, [...document.querySelectorAll('.wo button')].map(b=>b.innerText.trim())]")
                kinds.add(tag)
                if len(o) != 4 or len(set(o)) != 4 or not o[int(ok)]:
                    t.no('選項不對', o)
                if r == 0:
                    t.look()
                miss = r == 0 and c in (2, 5)
                again = c > 2 and r == 0 and False
                t.tap('[data-a=skip]' if miss and c == 5 else '.wo [data-a="%d"]' % ((int(ok) + 1) % 4 if miss else int(ok)))
                a = t.p.evaluate("[document.querySelector('.tag').innerText, document.querySelectorAll('.wo .yes').length, document.querySelectorAll('.wo .nope').length, !!document.querySelector('.wt b')]")
                if a != (['不是這個', 1, 1, True] if miss and c == 2 else ['是這個', 1, 0, True] if miss else ['對了', 1, 0, True]):
                    t.no('答完寫錯', a)
                if r == 0:
                    t.look()
                    if t.p.locator('.wx').count():
                        t.words('例句')
                t.tap('.foot [data-a=next]')
            t.look()
            h, now = t.p.evaluate("document.querySelector('.res h1')?.innerText"), wd()
            new = [k for k in now if now[k] != was.get(k)]
            good = sum(now[k][0] > 1 for k in new)
            p = t.p.evaluate("document.querySelector('.res p')?.innerText")
            if '這 %d 個，會了 %d 個' % (len(new), good) not in p:
                t.no('結果寫錯', [p, len(new), good])
            if r == 0 and ('對了' not in h or good < len(new) - 2 or good == len(new) and c < len(new) + 2):
                t.no('錯的沒有再考一次，或記錄不對', [h, good, len(new), c])
            if r and h != '%d 題全對' % c:
                t.no('全部答對，結果沒有寫全對', [h, c])
            t.p.evaluate("kk.back()")
            t.p.wait_for_timeout(300)
        print('認字', name, h, '｜', p.replace('\n', ' '), sorted(kinds), flush=True)
    # 快忘的：把三個排到昨天，複習的時候忘掉一個
    ks = [k for k, v in wd().items() if v[0] > 1][:3]
    t.at = '複習單字'
    t.p.evaluate("ks=>{ks.forEach(k=>{kk.my().wd[k]=[2,Date.now()-864e5]})}", ks)
    t.p.evaluate("kk.go('review')")
    t.p.wait_for_timeout(500)
    t.look()
    if '3 個快忘了' not in t.p.evaluate("document.querySelector('#view').innerText"):
        t.no('複習那一頁沒有寫單字')
    t.p.evaluate("lv=>kk.go('words',{lv})", LV)
    t.p.wait_for_timeout(450)
    t.look()
    t.tap('[data-rev]', 600)
    for c in range(8):
        if t.p.locator('.res').count():
            break
        ok = int(t.p.evaluate('window.__ok'))
        t.tap('.wo [data-a="%d"]' % ((ok + 1) % 4 if c == 0 else ok))
        t.tap('.foot [data-a=next]')
    t.look()
    p, now = t.p.evaluate("document.querySelector('.res p')?.innerText"), wd()
    if '3 個裡，2 個還記得' not in (p or '') or sorted(now[k][0] for k in ks) != [1, 3, 3]:
        t.no('複習完記錄不對', [p, [now[k] for k in ks]])
    if not all(2.9 < (now[k][1] / 1000 - t.p.evaluate('Date.now()') / 1000) / 86400 < 10.1 for k in ks if now[k][0] == 3):
        t.no('下次什麼時候考排錯了', [now[k] for k in ks])
    print('複習', p)
    if LV[0] == 'g':                                                       # 先考一考：對的算會了，十天後再考；錯的才留下來認
        i, t.at, was = S[1][0], '先考一考', wd()
        t.p.evaluate("([id,lv])=>kk.go('wquiz',{id,lv,pre:1})", [i, LV]); t.p.wait_for_timeout(450)
        if t.p.locator('[data-a=go]').count():
            t.look(); t.tap('[data-a=go]')
        c = 0
        while not t.p.locator('.res').count() and c < 60:
            ok = int(t.p.evaluate('window.__ok')); c += 1
            t.tap('.wo [data-a="%d"]' % ((ok + 1) % 4 if c == 1 else ok))
            if t.p.locator('.foot [data-a=next]').count():
                t.tap('.foot [data-a=next]')
        t.look(); now = wd(); new = [k for k in now if now[k] != was.get(k)]; days = [(now[k][1] - t.p.evaluate('Date.now()')) / 864e5 for k in new if now[k][0] > 1]
        if c != S[1][2] or len(days) != c - 1 or not all(9 < d < 11 for d in days):
            t.no('先考一考的記錄不對', [c, len(new), days[:3]])
        print('先考一考', c, '題 ｜', t.p.evaluate("document.querySelector('.res').innerText.replace(/\\s+/g,' ')"))
    t.close()


def write2(t, no):
    """中級的寫作：翻譯先空著、作文寫到一半離開再回來、從「還沒寫的」那張表回去寫。回傳總分應該是幾分"""
    p, cell = t.p, '[data-m="%d"][data-p="1"]' % no
    t.home(); t.tap(cell, 700); t.at = '寫作模擬'; t.look(); t.tap('[data-a=go]', 600)
    want = p.evaluate("no=>{const x=%s,m=x.mock[no];return [x.items[m.trans[0]].x.map(s=>s.t).join(' '),x.items[m.comp[0]].x.map(s=>s.t).join(' ')]}" % XS, no)
    t.look(); t.tap('.foot [data-a=next]', 350); t.look()
    p.locator('#view textarea').fill(want[1]); p.wait_for_timeout(80); t.look()
    p.evaluate("kk.back()"); p.wait_for_timeout(700); t.tap(cell, 700); t.tap('[data-a=go]', 600)
    if p.locator('#view textarea').input_value() != want[1]:
        t.no('回來，寫過的不見了')
    t.tap('.foot [data-a=next]', 350)
    if '還有 1 題沒寫' not in (p.evaluate("document.querySelector('#sheet.on')?.innerText") or ''):
        t.no('沒寫的沒有列出來')
    t.tap('.exgrid [data-j="0"]', 700); p.locator('#view textarea').fill(want[0]); p.wait_for_timeout(80); t.look()
    t.tap('[data-sheet]', 500); t.tap('[data-j=end]', 800)
    t.at = '寫作成績'; t.idle("document.body.dataset.v==='marks'", 5000); p.wait_for_timeout(400); t.look()
    if p.locator('.es .mine2.diff').count():
        t.no('整段照範例寫，還是說不一樣', p.evaluate("document.querySelector('.es .mine2.diff').innerText"))
    p.evaluate("document.querySelectorAll('.es [data-lv=\"4\"]').forEach(b=>b.click())"); p.wait_for_timeout(300)
    got = p.evaluate("document.querySelector('#view .res').innerText.replace(/\\s+/g,' ')")
    if '大約 80 分' not in got:
        t.no('寫作總分不對', got)
    t.look(); print('寫作模擬考', no + 1, got, flush=True)


def write1(t, no):
    p, cell = t.p, '[data-m="%d"][data-p="1"]' % no
    t.home(); t.tap(cell, 700); t.at = '寫作模擬'; t.look(); t.tap('[data-a=go]', 600)
    P = p.evaluate("no=>{const x=%s;return x.kinds.filter(k=>['rewrite','combine','order','essay'].includes(k.k)).flatMap(k=>x.mock[no][k.k].map(i=>[k.k,i]))}" % XS, no)
    want, tap = 0, False
    for n, (k, i) in enumerate(P):
        t.at = '寫作模擬 第%d題 %s' % (n + 1, k)
        ok = p.evaluate('window.__ok'); t.look()
        if k == 'essay':
            p.locator('#view textarea').fill(ok['ans'])
        elif n == 1:
            p.locator('#view textarea').fill('xx')
        elif n == 2:
            pass                                                           # 空著
        elif k == 'order' or n == 3:
            if k != 'order':
                t.tap('[data-sw]')
            for b in p.evaluate("(()=>{const x=%s.items['%s'];return x.k==='order'?x.seqs[0]:x.bits.map((_,i)=>i)})()" % (XS, i)):
                t.tap('.tr2 .bank [data-b="%d"]' % b, 60)
            want += 2; t.look()
            if k != 'order':
                t.tap('[data-sw]')
        else:
            p.locator('#view textarea').fill(ok['mid']); want += 2
        p.wait_for_timeout(60)
        if n == 4:
            p.evaluate("kk.back()"); p.wait_for_timeout(700); t.tap(cell, 700); t.tap('[data-a=go]', 600)
            if p.locator('#view textarea').input_value() != ok['mid']:
                t.no('回來，寫過的不見了')
        t.tap('.foot [data-a=next]', 350)
    s = p.evaluate("document.querySelector('#sheet.on')?.innerText") or ''
    if '還有 1 題沒寫' not in s:
        t.no('沒寫的沒有列出來', s[:60])
    t.tap('[data-j=end]', 800)
    t.at = '寫作成績'; t.idle("document.body.dataset.v==='marks'", 5000); p.wait_for_timeout(400); t.look()
    p.evaluate("document.querySelectorAll('.es [data-lv=\"4\"]').forEach(b=>b.click())"); p.wait_for_timeout(300)
    got, right = [p.evaluate("document.querySelector('#view .res').innerText.replace(/\\s+/g,' ')")], '大約 %d 分' % int((want / 30 + .8) * 50 + .5)
    if right not in got[0]:
        t.no('寫作總分不對', [got, right, want])
    t.look(); print('寫作模擬考', no + 1, got[0], len(P), '題', flush=True)


def talk(no):
    """寫作＋口說的模擬考：寫的錯一題、空一題；說的跳過一題；中間離開再回來；總分照官網公式"""
    t = T(ear=HEAR)
    p, marks = t.p, "document.body.dataset.v==='marks'"
    txt = lambda: p.evaluate("document.querySelector('.tot')?.innerText")
    (write2 if LV == 'g2' else write1)(t, no)
    t.home(); t.tap('[data-m="%d"][data-p="2"]' % no, 700); t.at = '口說模擬'; t.look(); t.tap('[data-a=go]', 700)
    if '要開口' not in p.evaluate("document.querySelector('#view').innerText"):
        t.no('不出聲沒有先說')
    t.look(); t.tap('[data-a=on]', 700)
    c = 0
    while p.evaluate('document.body.dataset.v') != 'marks' and c < 90:
        c += 1
        if p.locator('[data-a=go]').count():
            t.look(); t.tap('[data-a=go]', 500); continue
        if p.locator('.foot [data-a=next]').count():
            t.look(); t.tap('.foot [data-a=next]', 500); continue
        if p.locator('.foot .cta').count() and not p.locator('.foot .lamp').count():
            t.look(); t.tap('.foot .cta', 500); continue
        if c in (4, 5):
            t.look()
        if c > 6 and not p.evaluate('window.__skip'):
            p.evaluate('window.__skip=1'); t.tap('[data-a=skip]', 500); continue
        if p.locator('.foot .lamp').count() and (lambda h: '開始講' not in h or h.startswith('按一下'))(p.evaluate("document.querySelector('.lamphint')?.innerText") or ''):      # 看圖那題要自己按，別的放完就錄
            t.tap('.foot .lamp', 300)
        if not t.idle("!!document.querySelector('.foot [data-a=next]')||document.body.dataset.v==='marks'", 30000):
            t.no('錄不起來', p.evaluate("document.querySelector('.foot')?.innerText")); break
    t.at = '口說成績'; t.idle(marks, 5000); p.wait_for_timeout(500); t.look()
    if txt() != '考完了':
        t.no('還沒打級分就有總分', txt())
    p.evaluate("document.querySelectorAll('.lvs[data-w] [data-lv=\"4\"]').forEach(b=>b.click())"); p.wait_for_timeout(300)
    if txt() != '大約 80 分':
        t.no('口說總分不對', txt())
    t.look(); print('口說模擬考', no + 1, txt(), c, '步')
    t.close()


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if x != LV]
    if not a or a[0] == 'drill':
        drill(a[1:])
    if (not a or a[0] == 'loud') and LV[0] == 'g':                           # 說的四種，換成開口再走一遍
        drill(a[1:] or list(SAY), {**QUIET, 'set': {'quiet': False}}, HEAR)
    if (not a or a[0] == 'talk') and LV[0] == 'g':
        talk(int(a[1]) - 1 if len(a) > 1 else 0)
    if not a or a[0] == 'mock':
        mock(int(a[1]) - 1 if len(a) > 1 else 0)
    if not a and LV == 'n5' or a and a[0] == 'kana':
        kana([int(x) for x in a[1:]] or [0, 6, 14])
    if not a or a[0] == 'words':
        words(a[1:])
    print(tot, '個畫面 × 6 種大小 ｜要捲的：', dict(roll), '｜', dict(bad) or '全部沒問題')
