# 到處按一遍：從四個分頁和幾個入口出發，看得到的每一種按鈕各按一次，再到按完的那一頁把每一種各按一次。
#   python test/roam.py ja|en [幾層]
# 看這些：按了有沒有錯、會不會跑出空白頁、會不會按了一點反應都沒有。
# （考日檢那頁跟練口說用了同一個名字，「練一輪」按下去是空白的，那次的測試都沒按到那顆）
import collections, sys
from shot import App
from walk import EAR, FAST, RATE
sys.stdout.reconfigure(encoding='utf-8')
lang, deep = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 2
ja = lang == 'ja'
# 上過幾課、有幾句到期、認過幾個字：每一種按鈕都會出現
S = {'v': 1, 'lang': lang, 'set': {'quiet': True}, 'seen': {'hi': 1, 'how': 1, 'mic': 1, 'ka': 1}, lang: {
    'lv': {str(n): {'end': 1, 'at': 1} for n in (101, 102, 103, 1, 2, 601, 613, 701, 401, 501)}, 'item': {'z:101:1:0': {'s': 1, 'due': 5, 'n': 1}, 'z:101:2:0': {'s': 1, 'due': 5, 'n': 1, 'q': 1}}, 'mine': [],
    **({'wd': {'これ': [2, 9], 'それ': [2, 9]}, 'kn': {'あ': 2}} if ja else {})}}
START = ['home', 'talk', 'review', 'pocket', 'exhome', 'words'] + (['kanas'] if ja else [])
# 一顆按鈕是哪一種：它的樣子＋按下去靠的是哪個 data-；同一種只按第一顆
KIND = """() => { const out = [], seen = new Set(), see = e => e.offsetParent && e.getBoundingClientRect().width;
  document.querySelectorAll('#view button,#view a[href^="#"],#nav button').forEach((b, i) => { if (!see(b) || b.disabled) return;
    const k = [b.closest('#nav') ? 'nav' : '', b.className.replace(/\\b(ok|now|on|half)\\b/g, '').trim(), [...b.attributes].filter(a => a.name.startsWith('data-')).map(a => a.name + (['data-a', 'data-n', 'data-tab'].includes(a.name) ? '=' + a.value : '')).join(' ')].join('|');
    if (seen.has(k)) return; seen.add(k); b.dataset.roam = k; out.push([k, b.innerText.replace(/\\s+/g, ' ').slice(0, 24)]); });
  return out; }"""
NOW = "()=>{const v=document.querySelector('#view .pg'),s=document.querySelector('#sheet');return [document.body.dataset.v,(v?.innerText||'').trim().length+(v?.querySelectorAll('svg,img').length||0),s?.classList.contains('on')?s.innerText.length:0,v?.innerHTML.length||0,document.querySelector('#toast')?.className||'']}"
bad, seen, n = [], set(), 0
a = App(lang, ear=FAST + EAR + RATE, state=S)
p = a.p


def fresh(way):
    """回到乾淨的樣子，照走過的路再走一次。走不到是 False"""
    p.evaluate("()=>{document.querySelector('#sheet.on [data-close]')?.click()}")
    p.evaluate("n=>kk.go(n)", way[0])
    p.wait_for_timeout(420)
    for k in way[1:]:
        p.evaluate(KIND)
        b = p.locator('[data-roam="%s"]' % k.replace('"', '\\"'))
        if not b.count():
            return False
        b.first.evaluate("b=>b.click()")
        p.wait_for_timeout(480)
    return True


todo = collections.deque([[s] for s in START])
while todo:
    way = todo.popleft()
    if not fresh(way):
        continue
    here = p.evaluate(NOW)[0]
    ks = p.evaluate(KIND)
    for k, txt in ks:
        if (here, k) in seen or k.startswith('nav') and len(way) > 1:
            continue
        seen.add((here, k))
        if not fresh(way):
            break
        was, e0 = p.evaluate(NOW), len(a.err)
        p.evaluate(KIND)
        b = p.locator('[data-roam="%s"]' % k.replace('"', '\\"'))
        if not b.count():
            continue
        n += 1
        b.first.evaluate("b=>b.click()")
        p.wait_for_timeout(700)
        now, err = p.evaluate(NOW), [x for x in a.err[e0:] if 'favicon' not in x]
        if err or now[1] < 8 and not now[2]:
            bad.append([here, txt, err[:1] or '空白頁', now[0]])
            a.shot('roam_%s_%d' % (lang, len(bad)))
            print('✗', ' → '.join(way), '按', txt or k, '｜', err[:1] or '空白頁', now, flush=True)
        if now[0] != here and len(way) < deep:
            todo.append(way + [k])
a.close()
print(lang, '按了', n, '種按鈕，到過', len({h for h, _ in seen}), '種頁面：', ' '.join(sorted({h for h, _ in seen})), '｜', '有 %d 個不對' % len(bad) if bad else '全部沒問題')
