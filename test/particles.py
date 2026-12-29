# 助詞與時態練習。檢查每一格在日文和讀音都蓋得住，答錯、顯示、跳過都可以自己選。
from shot import App, OUT
from walk import FAST, EAR

GAPS = """async()=>{
 const {sets,gapStep,gaps}=await import('./js/particles.js');
 const {zeroSteps}=await import('./js/steps.js'),{resumeAt}=await import('./js/usage.js');
 let count=0;
 for(const e of sets.flatMap(s=>s[1])){
    const s=gapStep(e);if(!s?.items[0].a.length)throw Error(e[1]);
    const x=s.items[0];
    for(let i=0;i<s.slots.length;i++){
      const [t,r,n]=gaps(x,s.slots,i);
      if(n!==s.slots.length||!t.includes('＿')||!r.includes('＿')||(/mashita|masen/.test(r)&&i+1<=n))throw Error([e[1],i,t,r]);
      count++;
    }
    if(gaps(x,s.slots,s.slots.length)[1]!==x.r)throw Error('讀音');
    const steps=zeroSteps(kk.C().zby[e[0]]);
    if(steps.filter(z=>z.k==='gapJa').length!==1)throw Error('沒有排入課堂 '+e[0]);
    const seen=z=>!['usage','gapJa'].includes(z.k)&&!z.trial;
    steps.filter(seen).forEach((z,i)=>{if(steps.slice(resumeAt({at:i},steps)).find(seen)!==z)throw Error('課堂進度')});
 }
 return count;
}"""


def run(a):
    p,tap = a.p,a.tap
    p.set_viewport_size({'width': 402, 'height': 778})
    print('✓ 字、音同步問，保留課程接續位置，共',p.evaluate(GAPS),'格')
    p.screenshot(path=OUT + 'newDaily.png', scale='css')
    tap('[data-rules]')
    p.screenshot(path=OUT + 'rules.png', scale='css')
    tap('[data-set="1"]')
    tap('.gapPick [data-a="に"]')
    assert p.locator('.gapPick .nope').count() and not p.locator('[data-play]').count()
    p.screenshot(path=OUT + 'gap1.png', scale='css')
    tap('.gapPick [data-a=ok]')
    assert '填下一格' in p.inner_text('.foot') and not p.locator('.gapPick').count()
    tap('[data-a=next]')
    assert 'ます' not in p.inner_text('.gapLine') and 'masu' not in p.inner_text('.gapLine')
    tap('[data-a=ok]')
    tap('[data-slow]')
    assert p.locator('.gapLine').count()
    tap('[data-a=next]')
    tap('[data-a=show]')
    tap('[data-a=next]')
    tap('[data-a=skip]')
    for i in range(2):
        tap('[data-a=ok]')
        tap('[data-a=next]')
    assert '3 句' in p.inner_text('.res')
    tap('[data-a=again]')
    assert '１' not in p.inner_text('.tag') and p.locator('.gapPick').count()
    assert not p.evaluate("kk.my().lv[115]?.end")
    print('✓ 失誤仍可重試，手動填下一格、看解答、重聽、跳過、只重練卡住的三句')


if __name__ == '__main__':
    a=App('ja', ear=FAST + EAR, state={'v': 1,'lang':'ja','seen':{'hi':1,'how':1,'mic':1,'sc':9}})
    try:
        run(a)
        assert not a.err, a.err
    finally:
        a.close()
