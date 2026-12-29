# 兩語完整題庫、舊進度接續、按錯後能重試、預習／複習與造句
import sys
from shot import App, OUT
from walk import FAST, EAR, RATE

CHECK = """async () => {
 const {zeroSteps,reviewStep}=await import('./js/steps.js'), {resumeAt,ruleStep,challenge}=await import('./js/usage.js');
 const {plain}=await import('./js/match.js');
 const check=(ok,no,reason)=>{if(!ok)throw Error(no+' '+reason)};
 let total=0;
 for(const l of kk.C().zero){
   const {no}=l, s=zeroSteps(l), base=s.filter(x=>!['usage','gapJa'].includes(x.k)&&!x.trial);
   const i=s.findIndex(x=>x.k==='usage'&&!x.extra), r=s[i], j=s.findIndex(x=>x.trial), v=s[j];
   check(i>=0 && j>i && j<s.findIndex(x=>x.k==='talk') && s[i+1].t===r.example.t,no,'課程順序');
   check(v.a.length && v.zh && v.cue && v.t && !v.rid && !v.hint,no,'自己講');
   check(r.q[2][3]!==r.q[3][3] && r.q[2][0]!==r.q[3][0],no,'對照題');
   const rev=reviewStep('u:'+no), b=challenge(l,true);
   check(rev.review && rev.answer!==r.answer && b.a.length && b.t!==v.t,no,'回想題');
   check(base.filter(x=>x.rid).every((x,n)=>x.rid==='z:'+no+':'+n),no,'舊複習編號');
   for(let n=0;n<base.length;n++){
      const k=resumeAt({at:n},s);
      check(s.slice(k).find(x=>!['usage','gapJa'].includes(x.k)&&!x.trial)===base[n],no,'舊進度');
      check(resumeAt({at:n,guided:true},s)===n,no,'新進度');
   }
   total++;
 }
 return total;
}"""
SHOW = """async ([no,review,extra])=>{
 const {runSteps}=await import('./js/lesson.js'),{ruleStep,challenge}=await import('./js/usage.js');
 const u=await import('./js/ui.js');
 u.hush();
 const l=kk.C().zby[no],r=ruleStep(l,review,extra),root=document.createElement('div');
 document.querySelector('#nav').hidden=true;
 document.querySelector('#view').replaceChildren(root);
 root.className='pg';
 window.__results=[];
 runSteps(root,review?[r]:[r,challenge(l)],{no,own:u.taught(no),dict:kk.C().dict,done:(s,v)=>__results.push(v)});
}"""


def check(a, lang):
    p = a.p
    assert p.evaluate(CHECK) == 20
    print('✓ 二十課全部對應到錄音、造句、換題複習，舊進度和句子編號不變')
    no = 115 if lang == 'ja' else 117
    p.set_viewport_size({'width': 390, 'height': 664})
    p.evaluate(SHOW, [no, False, False])
    p.wait_for_timeout(500)
    p.screenshot(path=OUT + 'use_' + lang + '.png', scale='css')
    assert not p.evaluate("document.querySelector('.useStep').scrollWidth > innerWidth")
    a.tap('.foot .cta')
    a.tap('[data-a=try]')
    assert '重選' in p.inner_text('.tag') and p.inner_text('.useReply') and p.evaluate('__results') == []
    a.tap('[data-why]')
    assert p.locator('#sheet.on .useNote').count()
    a.tap('#sheet [data-close]')
    a.tap('[data-a=ok]')
    assert '選對了' in p.inner_text('.tag') and p.evaluate('__results') == []
    a.tap('.foot .cta')
    assert not p.locator('.cp:not(.off)').count() and p.locator('.lamp').count()
    p.screenshot(path=OUT + 'create_' + lang + '.png', scale='css')
    a.tap('.lamp', 750)
    p.wait_for_selector('.sc.pass', timeout=4000)
    assert p.evaluate('__results') == ['miss']
    print('✓ 選錯說明剛選的用法，查看說明、重選、停在結果、自己講換過的句子')


def review(a, lang):
    p = a.p
    no = 115 if lang == 'ja' else 117
    p.set_viewport_size({'width': 402, 'height': 714})
    p.evaluate(SHOW, [no, True, False])
    p.wait_for_timeout(460)
    assert not p.locator('.useNote:visible').count()
    a.tap('[data-a=ok]')
    a.tap('.foot .cta')
    assert p.locator('.lamp').count() and not p.locator('.cp').count()
    a.tap('.lamp', 800)
    a.tap('[data-a=next]')
    assert p.evaluate('__results') == ['ok']
    print('✓ 隔天先回想另一題，接著換句子自己說，完成後才算通過')


if __name__ == '__main__':
    lang = sys.argv[1]
    a = App(lang, ear=FAST + EAR + RATE, state={'v': 1, 'lang': lang, 'seen': {'hi': 1, 'how': 1, 'mic': 1, 'sc': 9}})
    try:
        if 'review' not in sys.argv:
            check(a, lang)
        review(a, lang)
        assert not a.err, a.err
    except BaseException:
        print(a.err[:2], a.p.locator('.pg').first.inner_text(timeout=2000)[-350:])
        raise
    finally:
        a.close()
