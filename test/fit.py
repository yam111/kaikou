# 每一課、每個場合的每一個畫面，在各種手機大小都裝得下：東西不能被切掉、被底下的按鈕蓋到、掉到畫面外面。
#   python test/fit.py ja:101-110 [ja:s1-10 ja:s201-245 ja:m101-120 ja:q …]     從零開始的課；s＝場合裡教句子、聽力、講清楚的段落；m＝課後多練的情境；q＝練一輪（快問快答）
#   最前面加 quiet＝不出聲（用點的把句子排出來）
#   裝不下的截圖成 fit_*.png
#   裝不下、可是有「往下滑，還有」的提示可以捲：只數有幾個，不算錯。超出 6 以內只是下緣的留白
import collections, sys
QUIET = sys.argv[1:2] == ['quiet'] and sys.argv.pop(1)
from shot import App, OUT
from walk import EAR, FAST, RATE, walk
sys.stdout.reconfigure(encoding='utf-8')
# 他的手機（iPhone 17）加到主畫面、Safari 開；再來是小一點、舊一點的手機
SIZES = [(402, 778), (402, 714), (402, 660), (390, 664), (375, 553), (320, 454)]
LOOK = """() => new Promise(ok => requestAnimationFrame(() => requestAnimationFrame(() => {
  const d = document.querySelector('.ls .scr');
  if (!d || d.querySelector('.stick')) return ok(null);
  const R = e => e.getBoundingClientRect(), m = d.querySelector('.mid,.chat'), f = d.querySelector('.foot'), out = [], chat = m.classList.contains('chat');
  const over = Math.round(m.scrollHeight - m.clientHeight), more = d.classList.contains('more');
  if (!chat && over > 6) out.push([more ? '要捲' : '切掉', over]);
  if (chat && m.clientHeight < (!d.querySelector('.bank') ? 90 : innerHeight < 500 ? 20 : 70)) out.push(['對話只剩', Math.round(m.clientHeight)]);      // 用點的排句子：看得到對方說的那一行就好（可以捲，也有「再聽」）；很小很矮的留給可以點的
  if (R(f).bottom > innerHeight + 1) out.push(['底部掉出畫面', Math.round(R(f).bottom - innerHeight)]);
  if (R(f).top < R(m).bottom - 1) out.push(['底部蓋到中間', Math.round(R(m).bottom - R(f).top)]);
  const wide = [...d.querySelectorAll('.mid *,.foot *')].find(e => { const r = R(e); return r.width && (r.right > innerWidth + 1 || r.left < -1); });
  if (wide) out.push(['左右超出', wide.className || wide.tagName]);
  const cut = [...d.querySelectorAll('.gc,.kc,.cp,.cta,.sub,.opts button,.hb button,.tl')].find(e => e.offsetParent && (e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 1));
  if (cut) out.push(['格子裝不下字', cut.innerText.replace(/\\s+/g, ' ')]);
  const low = [...d.querySelectorAll('.foot .tl,.foot [data-a]')].find(e => e.offsetParent && (R(e).bottom > innerHeight + 1 || R(e).height < 38));
  if (low) out.push(['按不到', low.innerText.replace(/\\s+/g, ' ')]);
  if (d.querySelector('.tray') && !chat && m.clientHeight < 40) out.push(['中文看不到', Math.round(m.clientHeight)]);
  ok([d.querySelector('.tag').innerText.replace(/\\s+/g, ' '), d.className.replace('scr in', '').trim(), out]);
})))"""


def main():
    n, seen, bad, roll = 0, set(), collections.Counter(), collections.Counter()
    for arg in sys.argv[1:] or ['ja:101-120', 'en:101-120', 'ja:s1-30', 'en:s1-30']:
        lang, _, part = arg.partition(':')
        sc, how = part.startswith('s'), part[0] if part[0] in 'smq' else ''
        lo, _, hi = (part.lstrip('smq') or '101-105').partition('-')          # q 沒寫就練 5 輪
        a = App(lang, ear=FAST + EAR + RATE + 'window.__bad=1;', state={'v': 1, 'lang': lang, 'set': {'zi': True, 'quiet': bool(QUIET)}, 'seen': {'hi': 1, 'how': 1, 'mic': 1}, **({lang: {'lv': {str(n): {'end': 1} for n in range(101, 121)}, 'item': {}, 'mine': []}} if how in ('m', 'q') else {})})
        p, at = a.p, ['']
        p.evaluate("document.head.insertAdjacentHTML('beforeend','<style>*{animation-duration:.01s!important;transition:none!important}</style>')")

        def look():
            nonlocal n
            n += 1
            for w, h in SIZES:
                p.set_viewport_size({'width': w, 'height': h})
                r = p.evaluate(LOOK)
                for k, v in r[2] if r else ():
                    if k == '要捲':
                        roll['%dx%d' % (w, h)] += 1
                        if w < 390:                                        # 現在的手機要捲的才列出來看
                            continue
                    else:
                        bad['%dx%d %s' % (w, h, k)] += 1
                    key = (at[0], r[0], w, h, k)
                    if key not in seen:
                        seen.add(key)
                        name = 'fit_%s_%d_%d' % (at[0], len(seen), h)
                        a.shot(name)
                        print('～' if k == '要捲' else '✗', at[0], '%dx%d' % (w, h), k, v, '｜', r[0], r[1], name, flush=True)
            p.set_viewport_size({'width': SIZES[0][0], 'height': SIZES[0][1]})

        p.set_viewport_size({'width': SIZES[0][0], 'height': SIZES[0][1]})
        p.evaluate("import('./js/ui.js').then(m=>m.later())")
        for l in p.evaluate('sc=>(sc?kk.C().levels:[...kk.C().zero,...kk.C().man]).map(l=>[l.no,l.say?.length||0,!!l.tell])', sc):
            if not int(lo) <= l[0] <= int(hi or lo):
                continue
            for q in ['s%d' % i for i in range(l[1])] + ['hear'] + ['tell'] * l[2] if sc else ['']:
                at[0] = '%s%d%s' % (lang, l[0], q)
                p.evaluate('([no,p,h])=>p?kk.go("part",{no,p}):kk.go(h==="m"?"more":h==="q"?"drill":"lesson",{no})', [l[0], q, how])
                walk(a, '', shots=False, limit=300, look=look)
                p.evaluate("kk.go('home')")
                p.wait_for_timeout(250)
        print(lang, part, '看完', a.err[:3], flush=True)
        a.close()
    print('%d 個畫面 × %d 種大小' % (n, len(SIZES)), '｜要捲的：', dict(roll) or '沒有', '｜', dict(bad) or '全部裝得下')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
