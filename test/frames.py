# 所有場合的講法比較、未先示範的題目與手機實際操作
import sys
from shot import App, OUT
from walk import FAST, EAR, RATE, lay

CHECK = """async () => {
  const u=await import('./js/ui.js'), {frameSteps}=await import('./js/steps.js');
  await u.later();
  const cases=[];
  let n=0, count=0;
  for(const l of u.C().levels) for(let i=0;i<l.say.length;i++){
    const steps=frameSteps(l,i), f=steps[0], first=steps.filter(s=>s.rid), h=steps.find(s=>s.trial);
    if(f.k!=='frame'||f.items.length!==2||!f.items.every(x=>x.t.includes('<')&&x.zh&&x.a.length)||!h?.cue||!h.a?.length||
       !h.zh||first.some(x=>x.t===h.t)||first.filter(x=>x.k!=='recall').length!==5)throw Error(l.no+'/'+i);
    n++;
    if(f.note)count++;
    cases.push([l.no,i,f.items.reduce((a,x)=>a+x.t.length+x.zh.length,0)+f.note.length]);
  }
  window.__case=cases.filter(a=>a[0]>=300).sort((a,b)=>b[2]-a[2])[0];
  return [u.C().levels.length,n,count,window.__case];
}"""


def check(a, lang):
    p = a.p
    p.set_viewport_size({'width': 390, 'height': 664})
    result = p.evaluate(CHECK)
    print(lang, '場合、句型、補充文法、進階長句', result)
    assert result[0] == 120 and result[1] > 300
    p.evaluate("kk.go('part',{no:__case[0],p:'s'+__case[1]})")
    p.wait_for_timeout(510)
    a.tap('[data-a=go]', 670)
    assert p.locator('.frameStudy .it').count() == 2
    assert p.locator('.frameStudy .sl').count() >= 2
    assert p.evaluate("document.querySelector('.frameStudy .mid').scrollWidth<=innerWidth")
    p.screenshot(path=OUT + 'pair_' + lang + '.png', scale='css')
    a.tap('.frameStudy [data-play]')
    a.tap('.frameStudy [data-slow]')
    assert p.locator('.frameStudy').count()
    a.tap('.foot .cta')
    assert p.locator('.lamp,[data-a=said]').count()
    p.evaluate("""async()=>{const u=await import('./js/ui.js'), {frameSteps}=await import('./js/steps.js'),m=await import('./js/lesson.js');
      u.hush();
      const l=kk.C().by[__case[0]],s=frameSteps(l,__case[1]).find(x=>x.trial);
      const root=document.createElement('div');document.querySelector('#view').replaceChildren(root);root.className='pg';
      window.__result=null;m.runSteps(root,[s],{own:u.taught(999,l.word),dict:u.C().common,no:l.no,done:(s,r)=>window.__result=r});
    }""")
    p.wait_for_timeout(490)
    if lang == 'ja':
        a.tap('.lamp', 800)
        p.wait_for_selector('.sc.pass', timeout=4000)
    else:
        lay(p, check=True)
        p.wait_for_selector('.sc.pass', timeout=4000)
        p.wait_for_timeout(500)
    a.tap('[data-a=next]')
    assert p.evaluate('__result') == 'ok', p.evaluate('__result')
    print('✓ 進階兩句可播放和慢聽，留到最後的新情境能作答、回饋和繼續')


if __name__ == '__main__':
    lang = sys.argv[1]
    a = App(lang, ear=EAR + FAST + RATE, state={'v': 1, 'lang': lang, 'set': {'quiet': lang == 'en'}, 'seen': {'hi': 1, 'how': 1, 'mic': 1, 'sc': 9}})
    try:
        check(a, lang)
        assert not a.err, a.err
    except BaseException:
        print(a.err[:2], a.p.locator('.pg').first.inner_text(timeout=2000)[:370])
        raise
    finally:
        a.close()
