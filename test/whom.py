# 「這一句能對誰講」：每一句他要講的都有標、要換一句的找得到換成哪一句（有聲音、有讀音）；點開、放聲音、關掉，課可以照樣上完。
# 用法：python test/whom.py [ja|en]
import json, os, sys
from shot import App, ROOT
from walk import EAR, FAST, walk
sys.stdout.reconfigure(encoding='utf-8')
bad = []


def no(m):
    bad.append(m)
    print('  ✗', m)


def every(lang):
    """資料：該標的都標了，換的那句都在"""
    d = json.load(open(os.path.join(ROOT, 'data', lang + '.json'), encoding='utf-8'))
    packs, n = [(d['zero'] + d['man'], d['levels'], d['boss'])], [0] * 5
    for i in '23':
        f = os.path.join(ROOT, 'data', lang + i + '.json')
        if os.path.exists(f):
            e = json.load(open(f, encoding='utf-8'))
            packs.append(([], e['levels'], e['boss']))
    bare = lambda t: ''.join(c for c in __import__('re').sub(r'\[[^\]]+\]' if lang == 'ja' else r'[<>]', '', t) if c not in ('<>\u3000 ' if lang == 'ja' else ''))
    for zs, ls, boss in packs:
        xs = [(z['no'], x) for z in zs for s in z['steps'] + z.get('more', []) for x in ([s] if s.get('k') in ('join', 'swap', 'recall', 'versus', 'pick') else [x for x in s.get('lines', []) if x['who'] == 'me'])]
        xs += [(l['no'], x) for l in ls for x in [s for k in l['say'] for s in k['s']] + (l.get('tell') or {'pts': []})['pts'] + [a for t in l['sim']['turns'] for a in t['ans']]]
        for k, x in xs:
            u = x.get('u', 0)
            n[u] += 1
            if not u:
                no('%s %s 沒標：%s' % (lang, k, x['t']))
            elif u > 1:
                b = boss.get(bare(x['t']))
                if not b or not b['why'] or (u == 3) == bool(b.get('t')):
                    no('%s %s 找不到換成哪一句：%s' % (lang, k, x['t']))
                elif b.get('t') and (not b['zh'] or lang == 'ja' and not b.get('r') or not all(os.path.exists(os.path.join(ROOT, 'audio', lang, a + '.mp3')) for a in b['a'])):
                    no('%s 換的那句少了讀音或聲音：%s' % (lang, b['t']))
    print(lang, '對誰都可以 %d、要換一句 %d、先不要對他們講 %d、只對朋友 %d、沒標 %d' % (n[1], n[2], n[3], n[4], n[0]))


for lang in [x for x in sys.argv[1:] if x in ('ja', 'en')] or ['ja', 'en']:
    every(lang)
    for quiet in (False, True):
        a = App(lang, ear=FAST + EAR, state={'v': 1, 'lang': lang, 'set': {'quiet': quiet}, 'seen': {'hi': 1, 'how': 1}})
        p = a.p
        p.evaluate("document.head.insertAdjacentHTML('beforeend','<style>*{animation-duration:.01s!important;transition:none!important}</style>')")
        seen = [0, 0, 0]

        def look():
            """每一頁：有要換一句的就點開看，關掉之後還在同一頁"""
            if p.locator('.mid>p.whom').count():
                seen[0] += 1
            b = p.locator('.mid>button.whom')
            if not b.count():
                return
            seen[1] += 1
            was = p.evaluate("document.querySelector('.scr .mid').innerText")
            b.first.tap(timeout=2000)
            p.wait_for_timeout(120)
            r = p.evaluate("(()=>{const s=document.querySelector('#sheet');return{on:s.classList.contains('on'),h:s.querySelector('h2')?.innerText||'',fo:s.querySelector('.fo')?.innerText||'',ro:!!s.querySelector('.ro'),note:s.querySelector('.note')?.innerText||'',play:!!s.querySelector('[data-play]')}})()")
            if not (r['on'] and r['h'] and r['fo'] and r['note'] and r['play'] and (lang == 'en' or r['ro'])):
                no('%s 點開的內容不對：%s' % (lang, r))
            p.locator('#sheet [data-play]').tap(timeout=2000)
            p.wait_for_timeout(120)
            p.locator('#sheet [data-close]').last.tap(timeout=2000)
            p.wait_for_timeout(120)
            if p.evaluate("document.querySelector('#sheet').classList.contains('on')"):
                no('%s 關不掉' % lang)
            elif p.evaluate("document.querySelector('.scr .mid').innerText") != was:
                no('%s 關掉之後不是原來那一頁：%s' % (lang, was[:60]))
        # 挑兩課和一個句型是有「要換一句」的，再挑一個句型是整段都對誰講都可以的
        go = p.evaluate("""() => {
          const d = kk.C(), z = [...d.zero, ...d.man].filter(l => l.steps.some(s => ['join', 'swap', 'recall'].includes(s.k) && s.u > 1)).map(l => ['lesson', { no: l.no }]);
          const s = d.levels.flatMap(l => l.say.map((k, i) => [k.s.filter(x => x.u > 1).length, ['part', { no: l.no, p: 's' + i }]])).filter(x => x[0] > 1).sort((a, b) => b[0] - a[0]).map(x => x[1]);
          const y = d.levels.flatMap(l => l.say.map((k, i) => [k.s.slice(0, 5).every(x => x.u === 1), ['part', { no: l.no, p: 's' + i }]])).find(x => x[0])[1];      // 整段都是對誰講都可以的
          return [z[0], z[z.length - 1], s[0], y];
        }""")
        for v, o in go:
            p.evaluate('([v,o])=>kk.go(v,o)', [v, o])
            _, n = walk(a, '', shots=False, limit=260, look=look)
            k = p.locator('.mine .whom').count()
            seen[2] += k
            if not p.locator('.res').count():
                no('%s %s 沒有上完' % (lang, o))
            elif not k:
                no('%s %s 上完的清單沒有標' % (lang, o))
        print(lang, '不出聲' if quiet else '出聲', '走了 %s，看到「對誰講都可以」%d 頁、點開 %d 次、清單上 %d 句' % ([o.get('p', '') and '%d %s' % (o['no'], o['p']) or o['no'] for _, o in go], *seen), a.err[:3])
        if not seen[0] or not seen[1]:
            no('%s 沒看到標示' % lang)
        bad += a.err
        a.close()
print('✗ %d 個問題' % len(bad) if bad else '✓ 能對誰講：都標了、點得開、課照樣上得完')
sys.exit(bool(bad))
