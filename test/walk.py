# 用手機尺寸把一課從頭上到尾，每個畫面截一張，拼成總覽圖。用法：python test/walk.py ja 101 [wrong|quiet|hands|weak|old|twice]
#   old：前面的課都上過了；twice：每次「下一步」都連點兩下，看有沒有整頁被跳過
import json, math, os, sys
from PIL import Image
from shot import App, OUT

# 聲音放六倍快；可以只走一段：python test/walk.py all [quiet] ja:101-110
FAST = "(()=>{const P=HTMLMediaElement.prototype,d=Object.getOwnPropertyDescriptor(P,'playbackRate');Object.defineProperty(P,'playbackRate',{get(){return d.get.call(this)},set(v){d.set.call(this,Math.min(16,v*6))}})})();"
# 假的打分數：平常每個音都準；window.__pts 設成 0～1 就會有那麼準，最後一格特別差
RATE = "window.__rate=(o,al)=>{const ph=o.phs?.[0];if(!ph||!al.length)return{};const p=window.__pts??.97,n=ph[ph.length-1][0]+1,u=Array.from({length:n},(_,k)=>{const q=ph.find(x=>x[0]===k);if(!q)return null;const v=p>.9?p:k===n-1?.1:Math.min(1,p+(k%3-1)*.15);return[v,q[1].split('|')[0],'',v]});return{pro:{i:0,u,all:p},clip:'sfx/on.mp3'}};"
EAR = "window.__miss=0;window.__ear=()=>new Promise(r=>setTimeout(()=>r(window.__miss-->0?['えっと']:[window.__ok||'']),60));"


def sheet(names, out, cols=6, w=300):
    ims = [Image.open(OUT + n + '.png').convert('RGB') for n in names]
    h = int(w * ims[0].height / ims[0].width)
    W = Image.new('RGB', (cols * (w + 10) + 10, math.ceil(len(ims) / cols) * (h + 10) + 10), '#666')
    for i, im in enumerate(ims):
        W.paste(im.resize((w, h), Image.LANCZOS), (10 + i % cols * (w + 10), 10 + i // cols * (h + 10)))
    W.save(OUT + out + '.png')
    return OUT + out + '.png'


def press(p, what=''):
    """用真的手指點 window.__hit。程式自己的 click() 跟真的點不一樣：真的點，同一下會傳給剛換上去的下一頁（「上完了」曾經整頁被跳過）"""
    if 'twice' in sys.argv and what.startswith('按'):
        b = p.evaluate("(()=>{const r=window.__hit?.getBoundingClientRect();return r&&[r.x+r.width/2,r.y+r.height/2]})()")
        if b:
            p.touchscreen.tap(*b); p.wait_for_timeout(150); p.touchscreen.tap(*b)
        return
    try:
        p.evaluate_handle('window.__hit').as_element().tap(timeout=1500)
    except Exception as e:                                                  # 正在換頁、還在動：下一圈再點
        if 'Timeout' not in str(e) and 'not attached' not in str(e) and 'NoneType' not in str(e):
            print('  ✗ 點不到', what, str(e)[:160].replace('\n', ' '))


def lay(p, check=False):
    """不出聲：照順序把一塊一塊點上去。check：接著按「對答案」"""
    for t in p.evaluate("window.__put.filter(i=>!document.querySelector(`.tray [data-t='${i}']`))"):
        try:
            p.locator('.bank [data-t="%d"]' % t).tap(timeout=1500)
        except Exception as e:
            print('  ✗ 點不到第 %d 塊' % t, str(e)[:160].replace('\n', ' '))
    if check:
        p.wait_for_timeout(380)                                            # 剛換上來 0.35 秒內點的不算
        p.locator('[data-a=check]').tap(timeout=2000)


def walk(a, name, shots=True, miss=(), limit=140, look=None, end='.res'):
    """一路按最該按的那顆，直到出現結果頁（end）。look：每換一個畫面就叫它看一次。回傳 (截圖名單, 走了幾個畫面)"""
    got, last, p = [], '', a.p
    for i in range(limit):
        p.wait_for_timeout(330)
        html = p.evaluate("(()=>{const e=document.querySelector('.ls')||document.querySelector('.pg');return e?e.innerText.replace(/\\s+/g,' '):''})()")
        if shots and html != last:
            n = '%s_%02d' % (name, len(got))
            a.shot(n)
            got.append(n)
        if look and html != last:
            look()
        last = html
        if p.locator(end).count():
            return got, i
        if i in miss:
            p.evaluate('window.__miss=1')
        st = p.evaluate("""(() => {
          const v = s => [...document.querySelectorAll(s)].filter(e => e.offsetParent && !e.disabled);
          if (document.querySelector('.yes')) return '等';
          const ok = window.__ok, o = v('.opts [data-a]').find(e => e.innerText.trim() === ok) || v('.pick [data-a]').find(e => e.dataset.a === ok || e.innerText.trim() === ok);
          const x = window.__bad && (v('.foot [data-a=zh]')[0] || v('.pick.say [data-a]').find(e => e.dataset.a !== ok));      // 怎麼講才禮貌：先看中文、每一句錯的都按過，再按對的
          if (x && v('.pick.say')[0]) { window.__hit = x; return '選錯的'; }
          if (o) { window.__hit = o; return '選 ' + ok; }
          if (v('.opts [data-a],.pick [data-a]').length) return '選項裡沒有正確答案：' + ok;
          if (v('.bank')[0]) {                                             // 不出聲：照順序點，再按對答案
            if (window.__put.some(i => !document.querySelector(`.tray [data-t="${i}"]`))) return '排';
            window.__hit = v('[data-a=check]')[0];
            return '按 對答案';
          }
          const c = v('.foot .two [data-a=next]')[0] || v('.foot .cta')[0];      // 念完的結果：一律往下（不準的時候，亮的是「再念一次」）
          if (c) { window.__hit = c; return '按 ' + c.innerText; }
          const l = v('.lamp')[0];
          if (l && l.dataset.s === 'idle' && !(window.__hands && !l.dataset.hold)) { window.__hit = l; return '講 ' + ok; }
          return '等';
        })()""")
        if '沒有正確答案' in st:
            print('  ✗', st)
        elif st == '排':
            lay(p)
        elif st != '等':
            press(p, st)
    print('  ✗ 走了 %d 步還沒完：%s' % (limit, last[:200]))
    return got, limit


if __name__ == '__main__' and sys.argv[1] == 'all':                       # 每一課都從頭走到尾，只看會不會卡住、有沒有錯
    sys.stdout.reconfigure(encoding='utf-8')
    quiet = 'quiet' in sys.argv
    for arg in [x for x in sys.argv[2:] if x != 'quiet'] or ['ja', 'en']:
        lang, _, part = arg.partition(':')
        lo, _, hi = (part or '0-999').partition('-')
        a = App(lang, ear=FAST + EAR, state={'v': 1, 'lang': lang, 'set': {'zi': True, 'quiet': quiet}, 'seen': {'hi': 1, 'how': 1}})
        a.p.evaluate("document.head.insertAdjacentHTML('beforeend','<style>*{animation-duration:.01s!important;transition:none!important}</style>')")
        for no in [n for n in a.p.evaluate('[...kk.C().zero,...kk.C().man].map(l=>l.no)') if int(lo) <= n <= int(hi)]:
            a.p.evaluate('kk.go("lesson",{no:%d})' % no)
            _, n = walk(a, '', shots=False, limit=260)
            print(lang, no, '不出聲' if quiet else '', '畫面', n, '會講', a.p.locator('.mine .it').count(), '句', a.err[:3], flush=True)
            a.err.clear()
        print(lang, '首頁：', a.p.evaluate("(kk.go('home'),document.querySelector('.hero h2')?.innerText)"), '｜上完', a.p.evaluate("Object.values(kk.my().lv).filter(v=>v.end).length"), '課、待複習', a.p.evaluate("Object.keys(kk.my().item).length"))
        a.close()
elif __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    lang, no, mode = sys.argv[1], int(sys.argv[2]), (sys.argv + [''])[3]
    st = {'v': 1, 'lang': lang, 'set': {'quiet': mode == 'quiet', 'hands': mode == 'hands'}, 'seen': {'hi': 1}}      # hands：麥克風自己打開
    if mode == 'old':
        st[lang] = {'lv': {str(n): {'end': 1} for n in range(101, no)}, 'item': {'z:%d:0' % n: {'s': 0, 'due': 9e15, 'n': 0} for n in range(101, no)}, 'mine': []}
    a = App(lang, ear=EAR + RATE + ('window.__bad=1;' if mode == 'wrong' else '') + ('window.__hands=1;' if mode == 'hands' else '') + ('window.__pts=.6;' if mode == 'weak' else ''), state=st)
    if mode == 'twice':                                                    # 記下每一頁停了多久
        a.p.evaluate("(()=>{window.__pg=[];new MutationObserver(m=>{for(const x of m)for(const n of x.addedNodes)if(n.classList?.contains('scr'))window.__pg.push([performance.now()|0,n.querySelector('.foot .cta')?(n.querySelector('.mid')||n).innerText.replace(/\\s+/g,' ').slice(0,30):''])}).observe(document.body,{childList:true,subtree:true})})()")
    a.p.evaluate('kk.go("lesson",{no:%d})' % no)
    g, n = walk(a, '%s%d%s' % (lang, no, mode), miss=(4, 5, 9, 10, 11, 14) if mode == 'wrong' else ())
    if mode == 'twice':
        r = a.p.evaluate("window.__pg.map((x,i,A)=>[x[1],i+1<A.length?A[i+1][0]-x[0]:9999]).filter(x=>x[0]&&x[1]<330)")
        print('✗ 連點兩下，這幾頁沒停住：%s' % r if r else '✓ 連點兩下不會跳過一頁')
    print(len(g), '個畫面', a.err[:5], sheet(g, 'all_%s%d%s' % (lang, no, mode)))
    a.close()
