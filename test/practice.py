# 練習時的停頓、連續誤判、重聽、手動提示。在背景瀏覽器用測試進度，不碰使用者存檔。
import os, sys
from shot import App, OUT
from walk import FAST, RATE

EAR = """
window.__attempts=0; window.__plays=[]; window.__text = null;
window.__ear=()=>new Promise(r=>{
  window.__attempts++;
  if(window.__text!=='等')setTimeout(()=>r([window.__text??window.__ok]),60);
});
const play=HTMLMediaElement.prototype.play;
HTMLMediaElement.prototype.play=function(){if(this.src.startsWith('blob:'))__plays.push([this.src,this.playbackRate]);return play.call(this);};
"""
START = """async ([kind,quiet,hands,manual])=>{
  const m=await import('./js/lesson.js'),u=await import('./js/ui.js');
  u.hush();
  Object.assign(kk.st().set,{quiet,hands,manual});
  document.querySelector('#nav').hidden=true;
  document.querySelector('.pg').remove();
  const r=document.createElement('div');r.className='pg';document.querySelector('#view').append(r);
  const l=kk.C().zero[0], c={own:u.taught(999,l.word),dict:kk.C().common,no:101,who:'店員'};
  const lines=l.steps.find(x=>x.k==='talk').lines, a=lines.filter(x=>x.who==='npc'), b=lines.find(x=>x.who==='me');
  let s={...l.steps.find(x=>x.k==='join'),k:kind};
  if(kind==='talk') s={k:'talk',quick:true,lines:[...a.slice(0,2),b,a[0]]};
  if(kind==='quiz') s=kk.C().zero.flatMap(z=>z.steps).find(x=>x.k==='quiz');
  window.__out='練習中'; m.runSteps(r,[s],c).then(v=>{if(r.isConnected)window.__out='完成'});
}"""


def exercise(a):
    p = a.p
    def start(kind='talk', quiet=False, hands=False, manual=False):
        p.evaluate(START, [kind, quiet, hands, manual])
        p.wait_for_timeout(460)
    def wait(s):
        p.wait_for_selector(s, timeout=10000)
        p.wait_for_timeout(420)
    def snap(n):
        if os.environ.get('KK_SHOTS'):
            p.screenshot(path=OUT + 'practice_' + n + '.png', scale='css')
    return start, wait, snap


def dialog(a):
    p, tap = a.p, a.tap
    start, wait, snap = exercise(a)
    p.set_viewport_size({'width': 390, 'height': 664})
    start()
    wait('[data-a=next]')
    assert p.locator('.npc').count() == 1
    tap('[data-a=next]')
    wait('.lamp')
    assert p.locator('.npc').count() == 2
    snap('開口')
    def plays():
        return p.evaluate('__plays')
    first, second = plays()[-2:]
    assert first[0] != second[0]
    tap('.npc .mean')
    assert plays()[-1] == first
    tap('.npc [data-line=slow]')
    again = plays()[-1]
    assert again[0] == first[0] and again[1] < first[1]
    p.evaluate("window.__text='等'")
    tap('.lamp')
    assert p.locator('.lamp[data-s=live]').count()
    p.evaluate("""()=>{const b=document.querySelectorAll('.npc [data-line=all]');b[0].click();setTimeout(()=>b[1].click(),70);}""")
    wait('.lamp[data-s=idle]')
    assert '暫停' in p.inner_text('.heard') and plays()[-1] == second
    assert p.evaluate('__attempts') == 1
    print('✓ 連續台詞分開聽、點譯文、慢聽、快速切換、收音中重聽會先停麥克風')
    for text in ['', 'um', 'banana telephone', 'banana telephone', 'banana telephone', 'banana telephone']:
        p.evaluate('s=>{window.__text=s;window.__pts=.15}', text)
        tap('.lamp', 520)
        assert not p.locator('.hintbox,.bub.me,.sc').count()
        assert p.locator('.lamp[data-s=idle]').count()
    assert 'banana' in p.inner_text('.heard')
    tap('.heard .take')
    assert p.locator('.lamp[data-s=idle]').count()
    snap('沒聽清楚')
    tap('[data-a=hint]')
    assert not p.locator('.hintbox .cp:not(.off)').count()
    tap('.lamp')
    assert not p.locator('.hintbox .cp:not(.off)').count()
    tap('[data-a=hint]')
    assert p.locator('.hintbox .cp:not(.off)').count()
    p.evaluate("window.__pts=.8;window.__text=null")
    tap('.lamp', 650)
    wait('.sc')
    snap('對話結果')
    tap('.bub.me [data-line=all]')
    me = plays()[-1]
    tap('.npc [data-line=all]')
    assert plays()[-1] == first and me[0] not in (first[0], second[0])
    assert p.locator('.bub').count() == 3 and p.locator('.sc').count()
    print('✓ 沒聲音、想詞、多次判錯不亮答案。按提示再按看答案才出現，答完可重聽雙方')
    start(quiet=True)
    wait('[data-a=next]')
    tap('[data-a=next]')
    wait('.bank')
    tap('.bank .tl')
    words = p.inner_text('.tray')
    tap('.npc [data-line=all]')
    assert plays()[-1] == first and p.inner_text('.tray') == words
    snap('排句')
    print('✓ 排到一半聽舊句子，保留已排的詞')
    p.evaluate("window.__text='banana telephone';window.__pts=.15")
    prev = p.evaluate('__attempts')
    start('recall', hands=True)
    wait('.lamp[data-s=idle]')
    assert p.evaluate('__attempts') == prev + 1
    for _ in range(3):
        tap('.lamp', 500)
        assert not p.locator('.cps,.sc').count()
    tap('[data-a=hint]')
    tap('.lamp')
    assert not p.locator('.cp:not(.off),.sc').count()
    p.evaluate("window.__text='等'")
    start('recall', manual=True)
    tap('.lamp')
    assert '再按一下送出' in p.inner_text('.lamphint')
    tap('.lamp')
    assert '沒聽到' in p.inner_text('.heard') and not p.locator('.cps').count()
    print('✓ 自動開麥失敗會等人按、單句回想不偷提示、手動收音有明確送出說明')


def feedback(a):
    p, tap = a.p, a.tap
    start, wait, snap = exercise(a)
    p.set_viewport_size({'width': 402, 'height': 778})
    p.evaluate("window.__pts=.80;window.__text=null")
    start('recall')
    tap('.lamp')
    wait('.sc.pass')
    assert '講對了' in p.inner_text('.sc') and '辨識成' in p.inner_text('.sc')
    assert '%' not in p.inner_text('.sc') and p.locator('.sc [data-score]').count()
    assert p.evaluate("getComputedStyle(document.querySelector('.sc .ring')).animationName") == 'answerIn'
    assert p.evaluate("""()=>{const u=document.querySelector('.rated .fo u.unclear');
        return u && getComputedStyle(u).fontSize===getComputedStyle(u.parentNode).fontSize}""")
    snap('句子對了')
    tap('[data-score]')
    assert '發音參考 80%' in p.inner_text('#sheet') and '取平均' in p.inner_text('#sheet')
    snap('發音參考')
    tap('#sheet [data-close]')
    assert p.locator('.sc.pass').count() and p.evaluate("__out==='練習中'")
    print('✓ 句子對了、發音參考 80% 分開，關掉說明還在同一句')
    p.evaluate("window.__pts=.16;window.__text='banana telephone'")
    tap('[data-a=again]', 600)
    wait('.sc.retry')
    assert '沒聽清楚' in p.inner_text('.sc') and 'banana telephone' in p.inner_text('.sc')
    assert not p.locator('.sc [data-score]').count()
    snap('跟讀誤判')
    p.evaluate("window.__pts=.95;window.__text=null")
    tap('[data-a=again]', 600)
    wait('.sc.pass')
    for w, h in [(390, 664), (402, 714), (402, 778)]:
        p.set_viewport_size({'width': w, 'height': h})
        p.wait_for_timeout(180)
        assert p.evaluate("""() => [...document.querySelectorAll('.sc, .cmp button, .two button, [data-score]')].every(b=>{
          const r=b.getBoundingClientRect(); return r.top>=0 && r.bottom<=innerHeight+1 && r.left>=0 && r.right<=innerWidth+1;
        })"""), (w,h)
    print('✓ 誤聽不給錯誤分數，可重錄，三種手機大小的結果和按鈕都能看見')
    p.set_viewport_size({'width': 390, 'height': 664})
    start('quiz')
    p.wait_for_timeout(450)
    opts = p.locator('.opts button').all_inner_texts()
    good = opts.index(p.evaluate('window.__ok'))
    tap('.opts [data-a="%d"]' % ((good + 1) % len(opts)))
    assert '選錯' in p.inner_text('.tag.missed') and p.locator('.nope').count()
    assert not p.locator('.yes').count()
    snap('選錯')
    p.emulate_media(reduced_motion='reduce')
    tap('.opts [data-a="%d"]' % good)
    assert '對了' in p.inner_text('.tag.g') and p.locator('.tag.marked svg').count()
    assert p.evaluate("getComputedStyle(document.querySelector('.tag.g svg')).animationName") == 'none'
    snap('重選正確')
    print('✓ 選錯有叉和文字，重選正確有勾，開啟減少動態效果時不晃動')


def scene(a):
    p, tap = a.p, a.tap
    _, wait, snap = exercise(a)
    p.set_viewport_size({'width': 402, 'height': 714})
    p.evaluate("kk.st().set.sub=false;kk.go('sim',{no:14})")
    wait('[data-a=start]')
    tap('[data-a=start]')
    wait('.lamp')
    assert p.locator('.npc .cover').first.is_visible()
    tap('.npc [data-line=slow]')
    assert not p.locator('.npc .txt').first.is_visible()
    tap('.npc .cover')
    assert p.locator('.npc .txt').first.is_visible()
    for s in ['um','banana telephone','banana telephone','banana telephone','banana telephone']:
        p.evaluate("s=>{window.__text=s;window.__pts=.12}", s)
        tap('.lamp', 500)
        assert p.locator('.lamp[data-s=idle]').count() and not p.locator('.hintbox,.bub.me').count()
    print('✓ 藏字時慢聽不會掀開字幕，連續判錯仍留在同一輪')
    right, wrong = p.evaluate("""async()=>{
        const a=kk.C().by[14].sim.turns.find(x=>x.id===__turn.id).ans, m=await import('./js/match.js');
        return [true,false].map(r=>m.plain('en',a.find(b=>(b.k===__turn.want)===r).t));
    }""")
    p.evaluate("s=>{window.__text=s;window.__pts=.96}", wrong)
    tap('.lamp')
    wait('.sc.retry')
    assert '意思不一樣' in p.inner_text('.sc') and '%' not in p.inner_text('.sc')
    snap('情境答錯')
    p.evaluate("s=>{window.__text=s;window.__pts=.8}", right)
    tap('[data-a=again]')
    wait('.sc.pass')
    assert p.locator('.bub.me').count() == 1
    assert p.evaluate("document.querySelector('.me')._line.k===__turn.want")
    snap('情境講對')
    tap('[data-a=next]')
    p.wait_for_selector('.foot .cta,.opts button')
    if p.locator('.foot .cta').count():
        p.wait_for_timeout(400)
        tap('.foot .cta')
    wait('.opts button')
    opts = p.locator('.opts button').all_inner_texts()
    good = opts.index(p.evaluate('__info'))
    tap('.opts [data-a="%d"]' % ((good+1) % len(opts)))
    assert not p.locator('.opts .yes').count() and p.locator('[data-a=show]').count()
    tap('.opts [data-a="%d"]' % good)
    assert '答對了' in p.inner_text('.turn small') and p.locator('[data-a=go]').count()
    print('✓ 說成另一個意思不會看高分就算對，重講後同一句更新，選錯可自行重選')


if __name__ == '__main__':
    a = App('en', ear=EAR + FAST + RATE, state={'v': 1, 'lang': 'en', 'seen': {'hi': 1, 'how': 1, 'mic': 1, 'sc': 9}})
    try:
        {'dialog': dialog, 'feedback': feedback, 'scene': scene}[sys.argv[1] if len(sys.argv)>1 else 'dialog'](a)
        assert not a.err, a.err
    except BaseException:
        print(a.err[:2], a.p.locator('.pg').first.inner_text(timeout=2000)[-400:])
        raise
    finally:
        a.close()
