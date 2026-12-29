# 進階「聽完怎麼回」。python test/replies.py ja|en。語音辨識結果用模擬的，按鈕、語音播放和排句子走正式程式。
import sys
from shot import App
from walk import EAR, FAST, RATE

sys.stdout.reconfigure(encoding='utf-8')
lang = sys.argv[1]
other = 'ja' if lang == 'en' else 'en'
old = {'lv': {'101': {'end': 1}, '102': {'at': 4}}, 'mine': ['1:0:0'], 'item': {'z:101:0': {'s': 1, 'due': 123456, 'n': 1}}}
a = App(lang, ear=EAR + FAST + RATE, state={'v': 1, 'lang': lang, 'set': {'quiet': True}, 'seen': {'hi': 1, 'how': 1, 'mic': 1}, lang: old})
p = a.p
p.set_default_timeout(6500)
p.set_viewport_size({'width': 390, 'height': 664})


def tap(sel):
    p.locator(sel).first.tap()
    p.wait_for_timeout(440)


def current():
    return p.evaluate("""async()=>{const {cur}=await import('./js/nav.js'),{sets}=await import('./js/reply-sets.js');
      const {no,id}=cur().p, t=sets.find(s=>s.no===no).turns.find(t=>t[0]===id);
      return [no+'/'+id, [...document.querySelectorAll('.opts button')].findIndex(b=>b.textContent===t[2])]}""")


def check_screen():
    assert p.evaluate("""()=>document.body.scrollWidth<=innerWidth+1 &&
      [...document.querySelectorAll('.opts button,.foot .lrow button,.foot .cta')].every(b=>b.getBoundingClientRect().bottom<=innerHeight+1)""")


try:
    tap('[data-to="more"]')
    tap('[data-tab="replies"]')
    tap('[data-case="317"]')
    p.wait_for_selector('[data-text]')
    counts = p.evaluate("""async()=> {
        const {sets,lines}=await import('./js/reply-sets.js'),{pieces}=await import('./js/tiles.js'),{taught}=await import('./js/ui.js');
        const ids=new Set(), d=kk.C(); let count=0;
        for(const s of sets) {
          const l=d.by[s.no];
          if(s.turns.length!==3||new Set(s.turns.map(t=>t[2])).size!==3) throw Error('選項重複 '+s.no);
          for(const t of s.turns){
            const k=s.no+'/'+t[0],{prompts,answer}=lines(l,t);
            if(ids.has(k)||!prompts.length||!t[3]) throw Error('題目資料有誤 '+k);
            ids.add(k);
            for(const x of [answer,...prompts]) if(!x.t||!x.zh||!x.a.length||(kk.st().lang==='ja'&&!x.r)) throw Error('缺句子 '+k);
            count+=prompts.length;
            const q=pieces(answer,{own:taught(999,l.word),dict:d.common});
            if(!q.want.length||q.want.flatMap(t=>t.k).join(' ')!==q.seqs[0].join(' ')) throw Error('拼不回原句 '+k);
          }
        }
        return [sets.length,ids.size,count];
    }""")
    print(lang, '場合、題目、對方的說法', counts, flush=True)
    assert counts[0:2] == [12, 36]
    key, ix = current()
    assert ix >= 0
    tap('[data-play]')
    tap('[data-slow]')
    tap('[data-text]')
    assert p.locator('[data-transcript]').is_visible()
    check_screen()
    tap('[data-text]')
    assert not p.locator('[data-transcript]').is_visible()
    tap('.opts [data-a="%d"]' % ((ix + 1) % 3))
    assert '選錯了' in p.locator('.tag').inner_text() and not p.locator('[data-a="say"]').count()
    tap('[data-a="show"]')
    assert '你選了' in p.locator('.mid').inner_text()
    tap('[data-a="again"]')
    assert current()[0] == key
    tap('.opts [data-a="%d"]' % ((current()[1] + 1) % 3))
    tap('[data-a="show"]')
    tap('[data-a="say"]')
    check_screen()
    for i in p.evaluate('window.__put'):
        p.locator('.bank [data-t="%d"]' % i).tap()
    tap('[data-a="check"]')
    p.wait_for_selector('.rated [data-a="next"]')
    assert not p.evaluate('!!kk.my().replies')
    tap('[data-a="next"]')
    assert '排句子' in p.locator('.res').inner_text()
    assert not p.evaluate('k=>kk.my().replies[k].ok', key)
    tap('[data-a="next"]')
    key2, _ = current()
    assert key.split('/')[0] == key2.split('/')[0] and key != key2
    tap('[data-back]')
    tap('[data-retry]')
    assert current()[0] == key
    tap('.opts [data-a="%d"]' % current()[1])
    assert '選對了' in p.locator('.tag').inner_text()
    tap('[data-a="say"]')
    tap('[data-mode]')
    tap('.lamp')
    p.wait_for_selector('.rated [data-a="next"]')
    p.wait_for_timeout(600)
    assert p.locator('.rated [data-a="again"]').is_visible()
    tap('.rated [data-a="next"]')
    assert '口說' in p.locator('.res').inner_text()
    assert p.evaluate('k=>kk.my().replies[k].ok', key)
    tap('[data-a="up"]')
    assert not p.locator('[data-retry]').count()
    p.reload()
    p.wait_for_selector('[data-tab="replies"]')
    assert '1／36' in p.locator('[data-tab="replies"]').inner_text()
    saved = p.evaluate('JSON.parse(localStorage.KK1)')
    assert saved[lang]['replies'][key]['ok'] and 'replies' not in saved[other]
    assert all(saved[lang][k] == v for k, v in old.items())
    assert not a.err, a.err
    print(lang, '答錯與重試、提示、換題、排句、模擬口說、兩語獨立及原進度保留均通過')
finally:
    if a.err:
        print(a.err[:3])
    a.close()
