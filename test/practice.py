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


if __name__ == '__main__':
    a = App('en', ear=EAR + FAST + RATE, state={'v': 1, 'lang': 'en', 'seen': {'hi': 1, 'how': 1, 'mic': 1, 'sc': 9}})
    try:
        dialog(a)
        assert not a.err, a.err
    except BaseException:
        print(a.err[:2], a.p.locator('.pg').first.inner_text(timeout=2000)[-400:])
        raise
    finally:
        a.close()
