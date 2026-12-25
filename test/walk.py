# 用手機尺寸把一課從頭上到尾，每個畫面截一張，拼成總覽圖。用法：python test/walk.py ja 101 [wrong|quiet|hands]
import json, math, os, sys
from PIL import Image
from shot import App, OUT

# 聲音放六倍快；可以只走一段：python test/walk.py all ja:101-110
FAST = "(()=>{const P=HTMLMediaElement.prototype,d=Object.getOwnPropertyDescriptor(P,'playbackRate');Object.defineProperty(P,'playbackRate',{get(){return d.get.call(this)},set(v){d.set.call(this,Math.min(16,v*6))}})})();"
EAR = "window.__miss=0;window.__ear=()=>new Promise(r=>setTimeout(()=>r(window.__miss-->0?['えっと']:[window.__ok||'']),60));"


def sheet(names, out, cols=6, w=300):
    ims = [Image.open(OUT + n + '.png').convert('RGB') for n in names]
    h = int(w * ims[0].height / ims[0].width)
    W = Image.new('RGB', (cols * (w + 10) + 10, math.ceil(len(ims) / cols) * (h + 10) + 10), '#666')
    for i, im in enumerate(ims):
        W.paste(im.resize((w, h), Image.LANCZOS), (10 + i % cols * (w + 10), 10 + i // cols * (h + 10)))
    W.save(OUT + out + '.png')
    return OUT + out + '.png'


def walk(a, name, shots=True, miss=(), limit=140):
    """一路按最該按的那顆，直到出現結果頁。回傳 (截圖名單, 走了幾個畫面)"""
    got, last, p = [], '', a.p
    for i in range(limit):
        p.wait_for_timeout(330)
        html = p.evaluate("(()=>{const e=document.querySelector('.ls')||document.querySelector('.pg');return e?e.innerText.replace(/\\s+/g,' '):''})()")
        if shots and html != last:
            n = '%s_%02d' % (name, len(got))
            a.shot(n)
            got.append(n)
        last = html
        if p.locator('.res').count():
            return got, i
        if i in miss:
            p.evaluate('window.__miss=1')
        st = p.evaluate("""(() => {
          const v = s => [...document.querySelectorAll(s)].filter(e => e.offsetParent && !e.disabled);
          if (document.querySelector('.yes')) return '等';
          const ok = window.__ok, o = v('.opts [data-a]').find(e => e.innerText.trim() === ok) || v('.pick [data-a]').find(e => e.dataset.a === ok || e.innerText.trim() === ok);
          if (o) { o.click(); return '選 ' + ok; }
          if (v('.opts [data-a],.pick [data-a]').length) return '選項裡沒有正確答案：' + ok;
          const c = v('.foot .cta')[0];
          if (c) { c.click(); return '按 ' + c.innerText; }
          const l = v('.lamp')[0];
          if (l && l.dataset.s === 'idle' && !(window.__hands && !l.dataset.hold)) { l.click(); return '講 ' + ok; }
          return '等';
        })()""")
        if '沒有正確答案' in st:
            print('  ✗', st)
    print('  ✗ 走了 %d 步還沒完：%s' % (limit, last[:200]))
    return got, limit


if __name__ == '__main__' and sys.argv[1] == 'all':                       # 每一課都從頭走到尾，只看會不會卡住、有沒有錯
    sys.stdout.reconfigure(encoding='utf-8')
    for arg in sys.argv[2:] or ['ja', 'en']:
        lang, _, part = arg.partition(':')
        lo, _, hi = (part or '0-999').partition('-')
        a = App(lang, ear=FAST + EAR, state={'v': 1, 'lang': lang, 'set': {'zi': True}, 'seen': {'hi': 1, 'how': 1}})
        a.p.evaluate("document.head.insertAdjacentHTML('beforeend','<style>*{animation-duration:.01s!important;transition:none!important}</style>')")
        for no in [n for n in a.p.evaluate('kk.C().zero.map(l=>l.no)') if int(lo) <= n <= int(hi)]:
            a.p.evaluate('kk.go("lesson",{no:%d})' % no)
            _, n = walk(a, '', shots=False, limit=260)
            print(lang, no, '畫面', n, '會講', a.p.locator('.mine .it').count(), '句', a.err[:3], flush=True)
            a.err.clear()
        print(lang, '首頁：', a.p.evaluate("(kk.go('home'),document.querySelector('.hero h2')?.innerText)"), '｜上完', a.p.evaluate("Object.values(kk.my().lv).filter(v=>v.end).length"), '課、待複習', a.p.evaluate("Object.keys(kk.my().item).length"))
        a.close()
elif __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    lang, no, mode = sys.argv[1], int(sys.argv[2]), (sys.argv + [''])[3]
    st = {'v': 1, 'lang': lang, 'set': {'quiet': mode == 'quiet', 'hands': mode == 'hands'}, 'seen': {'hi': 1}}      # hands：麥克風自己打開
    a = App(lang, ear=EAR + ('window.__hands=1;' if mode == 'hands' else ''), state=st)
    a.p.evaluate('kk.go("lesson",{no:%d})' % no)
    g, n = walk(a, '%s%d%s' % (lang, no, mode), miss=(4, 5, 9, 10, 11, 14) if mode == 'wrong' else ())
    print(len(g), '個畫面', a.err[:5], sheet(g, 'all_%s%d%s' % (lang, no, mode)))
    a.close()
