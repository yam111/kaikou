# 考日檢：一種一種練、模擬考、成績，還有看得懂假名。
#   python test/exam.py drill [題型…]   每一種從說明頁走到結果頁：第一題答錯、第二題跳過、其他答對
#   python test/exam.py mock [第幾回]   三段走完：中間離開再回來、留幾題沒寫、時間到了、成績跟自己算的一樣
#   python test/exam.py kana [第幾組…]  假名一組練完，記錄對不對
#   python test/exam.py words [組的代號…]  會考的字：每一組的每個字點開看例句；挑幾組從先看一遍走到結果（答錯一題、看答案一題）、記錄和複習對不對
#   （什麼都不寫＝全部）
# 看這些：每一頁六種手機大小都裝得下、標點不掉到下一行；聽力放完、放的時候哪一句亮；對完答案每個字點下去都有中文；記錄存得對
import collections, json, sys
from shot import App
from fit import SIZES
from story import LOOK, TAP
from walk import FAST
sys.stdout.reconfigure(encoding='utf-8')
EL = "(()=>{const P=HTMLMediaElement.prototype,f=P.play;P.play=function(){window.__el=this;return f.apply(this,arguments)}})();"
bad, roll, tot, seen = collections.Counter(), collections.Counter(), 0, set()


class T:
    def __init__(self, state=None, size=None):
        self.a = App('ja', ear=FAST + EL + 'window.__ear=()=>new Promise(()=>{});', state=state or {'v': 1, 'lang': 'ja', 'set': {'quiet': True}, 'seen': {'hi': 1, 'how': 1, 'ka': 1}})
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


def drill(kinds):
    t = T()
    t.p.evaluate("kk.go('jlpt')")
    t.idle("!!document.querySelector('.bk.ex')", 9000)
    t.look()
    X = t.p.evaluate("(()=>{const x=kk.C().x;return {kinds:x.kinds.map(k=>[k.k,k.name,k.r,!!k.ex,k.sec]),secs:x.secs}})()")
    for k, name, r, ex, sec in X['kinds']:
        if kinds and k not in kinds:
            continue
        t.at = k
        t.p.evaluate("k=>kk.go('jdrill',{k})", k)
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
            t.no('沒有示範的題目') if k not in ('tanbun', 'yomu1', 'yomu2', 'joho') else None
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
                    miss = [w for w in (['先聽問題', '現在在講話', '問題再講一次'] if k in ('kadai', 'point') else ['選項1', '選項2', '選項3'] + (['先聽情況'] if k == 'hatsuwa' else [])) if w not in s]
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
        q = t.p.evaluate("k=>{const q=kk.my().ex.q;return Object.entries(q).filter(([i])=>i.split('-')[0]===k).map(([i,o])=>[o.n,o.r])}", k)
        if len(q) != n - (n > 1) or sum(1 - r for _, r in q) != 1:
            t.no('記錄不對', q)
        t.tap('[data-look]', 500)                                          # 這次錯的：點進去看得到說明
        t.look()
        if not t.p.locator('.opts .yes').count():
            t.no('錯的那一題看不到答案')
        t.tap('[data-a=next]', 600)
        if not t.p.locator('.res').count() and t.p.evaluate("document.body.dataset.v") != 'jdrill':
            t.no('看完沒有回來')
        print('ja', k, name, '｜', h, flush=True)
    t.p.evaluate("kk.go('home')")
    t.p.wait_for_timeout(500)
    print('首頁那一列：', t.p.evaluate("document.querySelector('[data-jlpt]')?.innerText.replace(/\\s+/g,' ')"))
    t.close()


def mock(no):
    t = T()
    t.at = '模擬%d' % (no + 1)
    t.p.evaluate("kk.go('jlpt')")
    t.idle("!!document.querySelector('.bk.ex')", 9000)
    t.tap('[data-m="%d"]' % no, 700)
    right, total = collections.Counter(), collections.Counter()
    for sec in range(3):
        t.look()
        t.tap('[data-a=go]', 600)
        P = t.p.evaluate("([no,sec])=>{const x=kk.C().x;return x.kinds.filter(k=>k.sec===sec).flatMap(k=>x.mock[no][k.k].map(i=>[k.k,i]))}", [no, sec])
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
            if n < 4 or k in ('tanbun', 'yomu2', 'joho', 'hatsuwa'):
                t.look()
            wrong = n % 3 == 1
            if n != blank:
                pick(t, ok, wrong)
                right[k] += m - wrong if 'seq' not in ok else (0 if wrong else 1)
            if sec == 0 and n == 4:                                        # 寫到一半離開，回來要在同一題、寫過的還在
                l = t.p.evaluate("no=>kk.my().ex.m[no].left[0]", no)
                t.p.evaluate("kk.back()")
                t.p.wait_for_timeout(1800)
                if t.p.evaluate("no=>kk.my().ex.m[no].left[0]", no) < l - 1:
                    t.no('離開以後時間還在走')
                t.tap('[data-m="%d"]' % no, 700)
                b = t.p.evaluate("document.querySelector('[data-a=go]').innerText")
                if '接著寫' not in b:
                    t.no('回來沒有接著寫', b)
                t.tap('[data-a=go]', 600)
                if t.p.evaluate("document.querySelector('.tm small').innerText") != '第 %d 題' % (n + 1) or not t.p.locator('.opts .sel').count():
                    t.no('回來不在同一題、或寫過的不見了')
            if sec == 0 and n == 6:                                        # 時間到：說一聲，還可以寫完
                t.p.evaluate("no=>{kk.my().ex.m[no].left[0]=1}", no)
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
    K = t.p.evaluate("kk.C().x.kinds.map(k=>[k.k,k.name])")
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
  const { others } = await import('./js/words.js'), out = [], S = kk.C().x.words, yomi = t => t.replace(/[^ \\[\\]]+?\\[([^\\]]+)\\]/g, '$1'), zs = z => z.split(/[、（）]/).filter(Boolean);
  for (const s of S) for (let i = 0; i < s.ws.length; i++) for (let r = 0; r < 3; r++) {
    const w = s.ws[i], ws = s.ws.slice(i - i % 8, i - i % 8 + 8), o = others(w, ws), all = [w, ...o];
    if (o.length < 3 || new Set(all.map(x => x.zh)).size < 4 || new Set(all.map(x => x.t)).size < 4 || o.some(x => zs(x.zh).some(z => zs(w.zh).includes(z)))) out.push([w.i, ...o.map(x => x.i + x.zh)]);
  }
  return out;
}"""


def words(ids):
    t = T()
    wd = lambda: t.p.evaluate("kk.my().wd||{}")
    t.p.evaluate("kk.go('jlpt')")
    t.idle("!!document.querySelector('.bk.ex')", 9000)
    t.p.wait_for_timeout(420)
    t.tap('[data-words]', 500)
    t.at = '會考的字'
    t.look()
    r = t.p.evaluate(PICKS)
    if r:
        t.no('湊不到選項、或有兩個答案都對', r[:6])
    S = t.p.evaluate("kk.C().x.words.map(s=>[s.id,s.t,s.ws.length,s.ws.filter(w=>w.x).length])")
    for i, name, n, ex in S:
        t.at = '單字 ' + name
        t.p.evaluate("id=>kk.go('wset',{id})", i)
        t.p.wait_for_timeout(450)
        a, b = t.p.evaluate(ROWS)
        if (a, b) != (n, ex):
            t.no('字數或例句數不對', [a, n, b, ex])
        t.look()
        m, bad1 = t.p.evaluate("""() => { const tip = document.querySelector('#tip'), bad = []; let n = 0;
          for (const w of document.querySelectorAll('#view .wx .w')) { n++; w.click(); const r = tip.getBoundingClientRect(); if (!tip.classList.contains('on') || !/[一-鿿]/.test(tip.innerText) || r.left < 0 || r.right > innerWidth + 1) bad.push(w.innerText + '→' + tip.innerText); }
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
        if ids and i not in ids or not ids and i not in '0AWV':
            continue
        t.at = '認字 ' + name
        for r in range(2):                                                 # 一組走兩輪：第一輪每一頁都看，答錯一題、看答案一題
            was = wd()
            t.p.evaluate("id=>kk.go('wquiz',{id})", i)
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
    t.p.evaluate("kk.go('words')")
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
    t.close()


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or a[0] == 'drill':
        drill(a[1:])
    if not a or a[0] == 'mock':
        mock(int(a[1]) - 1 if len(a) > 1 else 0)
    if not a or a[0] == 'kana':
        kana([int(x) for x in a[1:]] or [0, 6, 14])
    if not a or a[0] == 'words':
        words(a[1:])
    print(tot, '個畫面 × 6 種大小 ｜要捲的：', dict(roll), '｜', dict(bad) or '全部沒問題')
